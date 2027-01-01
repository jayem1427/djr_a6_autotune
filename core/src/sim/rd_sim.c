/* SPDX-License-Identifier: GPL-3.0-or-later
 * Simulated bus of StepperOnline A6-EC drives ("sim://a6xN").
 *
 * Only the transport is replaced: the cyclic thread, CiA402 handling,
 * playback, safety checks and capture are the real ones. Each simulated
 * drive has
 *   - an object dictionary that answers SDOs (identity, PDO mapping, the
 *     C00/C01 gain objects, 0x6060/61/65/66/72, the DI word 0x2040:05),
 *   - a CiA402 state machine with a following-error fault (like Er47.0),
 *   - a cascaded position P / velocity PI loop computed from the gain
 *     objects at 8 kHz, with torque filter, five notches, torque limit and
 *     a current-loop lag,
 *   - a two-mass plant (motor + load on a compliant coupling) with friction,
 *     optional gravity load and a 17-bit encoder.
 * "sim://gantry" is four such drives where drives 0 and 1 are the two ends
 * of one beam: their loads are joined by a twist spring and damper, and a
 * carriage position shifts load from one end to the other.
 * See docs/CORE.md for the model and its parameters.
 */
#include "../rd_internal.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#define SIM_MAX_DRIVES 16
#define SIM_OD_MAX 240
#define SIM_MAP_MAX RD_MAX_PDO_ENTRIES
#define SIM_SWITCHES 8
#define CPR 131072.0
#define TWO_PI 6.283185307179586
#define K_CNT (CPR / TWO_PI) /* counts per rad */
#define PLANT_SUBSTEPS 4
#define WALL_STIFFNESS 10.0 /* hard stop stiffness, times the coupling stiffness */

#define F_RO 1
#define F_SIGNED 2
#define F_RXMAP 4
#define F_TXMAP 8
#define F_RANGE 16

typedef struct sim_od {
    uint16_t idx;
    uint8_t sub;
    uint8_t size;
    uint8_t flags;
    int64_t val;
    int64_t lo, hi;
} sim_od;

typedef struct sim_biquad { int on; double b0, b1, b2, a1, a2, z1, z2; } sim_biquad;

typedef struct sim_switch { int used, bit, level; double lo, hi; } sim_switch;

enum { S_SOD, S_RTSO, S_SO, S_OE, S_QSA, S_FAULT };

typedef struct sim_drive {
    sim_od od[SIM_OD_MAX];
    int n_od;
    int dirty; /* gains changed: recompute coefficients */
    sim_od *e_cw, *e_sw, *e_target, *e_pos, *e_vel, *e_tq, *e_ferr, *e_di, *e_mode, *e_mode_disp, *e_6065,
        *e_6066, *e_6072, *e_err, *e_tqoff, *e_demand, *e_errreg, *e_vcode;
    struct { sim_od *e; int bytes; } rxmap[SIM_MAP_MAX], txmap[SIM_MAP_MAX];
    int n_rxmap, n_txmap, out_bytes, in_bytes;
    uint8_t out[128], in[128];

    /* plant parameters (rd_sim_set_param) */
    double acc_rated;    /* rad/s^2 the bare motor gets from 100 % torque */
    double load_ratio;   /* load inertia / motor inertia */
    double resonance_hz; /* two-mass resonance */
    double zeta;         /* damping ratio of the coupling */
    double viscous;      /* torque fraction per rad/s, on the load */
    double coulomb;      /* torque fraction, on the load */
    double gravity;      /* torque fraction pulling the load negative */
    double brake;        /* 1 = holding brake while the drive is off */
    const uint8_t *ext_brake; /* brake on an I/O output (EL2004 byte): closed while that bit is 0 */
    uint8_t ext_brake_mask;
    double enc_noise;    /* counts of dither before quantisation */
    double speed_noise;  /* rad/s rms on the speed feedback */
    double torque_noise; /* torque fraction rms */
    double current_bw_hz;
    double servo_on_ms;
    double switch_on_ms; /* delay from "switch on" to the switched-on state (0) */
    double qstop_decel;  /* counts/s^2 */
    double wall_pos, wall_neg; /* hard stops for the load, counts (rd_sim_set_param "wall_pos"/"wall_neg") */
    int has_wall_pos, has_wall_neg;
    double load_scale;   /* gantry: this side's share of the load, 1 = as load_ratio says */
    /* derived */
    double jm, jl, ks, cs;
    /* per-cycle scratch (drive_begin .. drive_end) */
    int powered, csp;
    double vff_counts, aff_rad, t_motor, pos_meas_d;
    /* plant state */
    double thm, wm, thl, wl;
    /* loop state */
    int state, enable_wait, switch_on_wait;
    int fault_clear_cycles; /* > 0: the fault clears by itself after this many cycles (opfault=) */
    uint16_t cw, cw_prev;
    double target_prev, target_cur, demand, qs_vel;
    double xi, w_fb, tq_lpf, tq_cur, tq_delay, vff_f, tff_f, vff_prev;
    double ferr_time_s;
    sim_biquad notch[5];
    /* cached gains */
    double kp, kv, ki, a_tf, a_wfb, a_cur, a_vff, a_tff, vff_gain, tff_gain, tlim;
    int32_t pos_meas;
    uint32_t rng;
    uint32_t di_base;
    sim_switch sw[SIM_SWITCHES];
} sim_drive;

/* I/O modules ahead of the drives (sim://a6xN?io=K, issue #31): position
 * 0 an EK1100-like coupler, 1 an EL2004-like 4-output terminal, 2 an
 * EL1088-like 8-input terminal. With power=1 the drives only answer when
 * output 0 of the EL2004 is held on (rd_open_options.power_outputs). */
#define SIM_MAX_IO 3
static const struct {
    const char *name;
    uint32_t product;
    int out_bits, in_bits;
} SIM_IO[SIM_MAX_IO] = {
    {"EK1100 (simulated)", 0x044C2C52u, 0, 0},
    {"EL2004 (simulated)", 0x07D43052u, 4, 0},
    {"EL1088 (simulated)", 0x04403052u, 0, 8},
};

typedef struct sim_t {
    rd_transport base;
    int n;
    int n_io;        /* I/O modules at positions 0 .. n_io-1; drive i is at n_io + i */
    int power;       /* drives need EL2004 output 0 */
    uint8_t io_out[SIM_MAX_IO], io_in[SIM_MAX_IO];
    sim_drive *d;
    int64_t cycle_ns;
    double cycle_s, dt_sub;
    int n_sub;
    int in_op;
    int opfault_ms; /* opfault=N: every drive enters OP with sync alarm 0x8700; N > 0 clears after N ms, N < 0 stays */
    int drop, dropped_last, frame_pending;
    int dc;
    int64_t dc_t0, dc_latched;
    double noise_scale;
    /* sim://gantry: drives 0 and 1 are the two ends of one beam */
    int gantry;
    double twist_k;      /* torque fraction per rad of twist between the two loads */
    double twist_c;      /* torque fraction per rad/s */
    double carriage_pos; /* 0 = all of the carriage on drive 0's end, 1 = on drive 1's, 0.5 = centred */
} sim_t;

#define GANTRY_NAME "sim://gantry"
#define GANTRY_DRIVES 4
#define GANTRY_CARRIAGE_SHARE 0.5 /* part of each side's load that rides on the carriage */
#define GANTRY_TWIST_HZ 90.0      /* default twist resonance, drives off, carriage centred */
#define GANTRY_TWIST_ZETA 0.03

static int is_gantry(const char *ifname)
{
    size_t n = strlen(GANTRY_NAME);
    return strncmp(ifname, GANTRY_NAME, n) == 0 && (ifname[n] == 0 || ifname[n] == '?');
}

/* ---- URL --------------------------------------------------------------- */
int rd_sim_url_flag(const char *ifname, const char *key, int dflt)
{
    const char *q = strchr(ifname, '?');
    size_t kl = strlen(key);
    while (q && *q) {
        q++;
        if (strncmp(q, key, kl) == 0 && q[kl] == '=') return atoi(q + kl + 1);
        q = strchr(q, '&');
    }
    return dflt;
}

int rd_sim_parse(const char *ifname, int *n_drives)
{
    int n = 0;
    const char *p;
    if (is_gantry(ifname)) {
        *n_drives = GANTRY_DRIVES;
        return RD_OK;
    }
    if (strncmp(ifname, "sim://a6x", 9) != 0) {
        rd_set_error("unknown simulator '%s' (use sim://a6xN, N = 1..%d, or " GANTRY_NAME ")", ifname,
                     SIM_MAX_DRIVES);
        return RD_ERR_ARG;
    }
    p = ifname + 9;
    while (*p >= '0' && *p <= '9' && n < 1000) n = n * 10 + (*p++ - '0');
    if (n < 1 || n > SIM_MAX_DRIVES || (*p && *p != '?')) {
        rd_set_error("unknown simulator '%s' (use sim://a6xN, N = 1..%d)", ifname, SIM_MAX_DRIVES);
        return RD_ERR_ARG;
    }
    *n_drives = n;
    return RD_OK;
}

static int sim_n_io(const char *ifname)
{
    int k = rd_sim_url_flag(ifname, "io", 0);
    if (k < 0) k = 0;
    if (k > SIM_MAX_IO) k = SIM_MAX_IO;
    /* power needs the output terminal */
    if (rd_sim_url_flag(ifname, "power", 0) && k < 2) k = 2;
    return k;
}

static int sim_power_on(const char *ifname, const rd_open_options *opt)
{
    int i;
    if (!rd_sim_url_flag(ifname, "power", 0)) return 1;
    for (i = 0; opt && i < opt->n_power_outputs; i++)
        if (opt->power_outputs[i].position == 1 && opt->power_outputs[i].bit == 0) return 1;
    return 0;
}

static int sim_scan_common(const char *ifname, const rd_open_options *opt, rd_slave_info *out, int max)
{
    int n, i, k, m = 0;
    if (rd_sim_parse(ifname, &n) != RD_OK) return RD_ERR_ARG;
    k = sim_n_io(ifname);
    for (i = 0; i < k && m < max; i++, m++) {
        memset(&out[m], 0, sizeof out[m]);
        out[m].position = m;
        out[m].vendor_id = 0x00000002u;
        out[m].product_code = SIM_IO[i].product;
        out[m].revision = 0x00100000u;
        out[m].al_state = 2;
        out[m].out_bits = SIM_IO[i].out_bits;
        out[m].in_bits = SIM_IO[i].in_bits;
        snprintf(out[m].name, sizeof out[m].name, "%s", SIM_IO[i].name);
    }
    if (!sim_power_on(ifname, opt)) return m; /* the drives have no power: the line ends here */
    for (i = 0; i < n && m < max; i++, m++) {
        memset(&out[m], 0, sizeof out[m]);
        out[m].position = m;
        out[m].vendor_id = 0x00400000u;
        out[m].product_code = 0x00000715u;
        out[m].revision = 0x00010000u;
        out[m].serial = 0x51A60000u + (uint32_t)i;
        out[m].has_dc = 1;
        out[m].al_state = 2;
        out[m].has_coe = 1;
        out[m].device_type = 0x00020192u;
        snprintf(out[m].name, sizeof out[m].name, "A6-EC servo (simulated)");
    }
    return m;
}

int rd_sim_scan(const char *ifname, rd_slave_info *out, int max) { return sim_scan_common(ifname, NULL, out, max); }

int rd_sim_scan_powered(const char *ifname, const rd_open_options *opt, rd_slave_info *out, int max)
{
    int i;
    if (rd_sim_url_flag(ifname, "power", 0)) {
        int found = 0;
        for (i = 0; i < opt->n_power_outputs; i++) {
            const rd_io_bit *p = &opt->power_outputs[i];
            if (p->position >= sim_n_io(ifname) || p->bit >= SIM_IO[p->position].out_bits) {
                rd_set_error("drive power output: slave %d has %d outputs, bit %d asked", p->position,
                             p->position < sim_n_io(ifname) ? SIM_IO[p->position].out_bits : 0, p->bit);
                return RD_ERR_ARG;
            }
            if (p->position == 1 && p->bit == 0) found = 1;
        }
        if (!found) {
            rd_set_error("no more slaves appeared within %d ms of switching on the power outputs: check the "
                         "contactor and the drive power",
                         opt->power_wait_ms);
            return RD_ERR_TIMEOUT;
        }
    }
    return sim_scan_common(ifname, opt, out, max);
}

/* ---- object dictionary ------------------------------------------------- */
static sim_od *od_find(sim_drive *d, uint16_t idx, uint8_t sub)
{
    int i;
    for (i = 0; i < d->n_od; i++)
        if (d->od[i].idx == idx && d->od[i].sub == sub) return &d->od[i];
    return NULL;
}

static sim_od *od_add(sim_drive *d, uint16_t idx, uint8_t sub, int size, int flags, int64_t val)
{
    sim_od *e;
    if (d->n_od >= SIM_OD_MAX) return NULL;
    e = &d->od[d->n_od++];
    e->idx = idx;
    e->sub = sub;
    e->size = (uint8_t)size;
    e->flags = (uint8_t)flags;
    e->val = val;
    e->lo = e->hi = 0;
    return e;
}

static void od_range(sim_drive *d, uint16_t idx, uint8_t sub, int64_t lo, int64_t hi)
{
    sim_od *e = od_find(d, idx, sub);
    if (e) {
        e->flags |= F_RANGE;
        e->lo = lo;
        e->hi = hi;
    }
}

static void od_build(sim_drive *d, int index)
{
    int i;
    d->n_od = 0;
    od_add(d, 0x1000, 0, 4, F_RO, 0x00020192);
    d->e_errreg = od_add(d, 0x1001, 0, 1, F_RO, 0);
    od_add(d, 0x1018, 0, 1, F_RO, 4);
    od_add(d, 0x1018, 1, 4, F_RO, 0x00400000);
    od_add(d, 0x1018, 2, 4, F_RO, 0x00000715);
    od_add(d, 0x1018, 3, 4, F_RO, 0x00010000);
    od_add(d, 0x1018, 4, 4, F_RO, 0x51A60000 + index);
    /* PDO mapping and assignment */
    od_add(d, 0x1600, 0, 1, 0, 0);
    for (i = 1; i <= SIM_MAP_MAX; i++) od_add(d, 0x1600, (uint8_t)i, 4, 0, 0);
    od_add(d, 0x1A00, 0, 1, 0, 0);
    for (i = 1; i <= SIM_MAP_MAX; i++) od_add(d, 0x1A00, (uint8_t)i, 4, 0, 0);
    od_add(d, 0x1C12, 0, 1, 0, 0);
    od_add(d, 0x1C12, 1, 2, 0, 0x1600);
    od_add(d, 0x1C13, 0, 1, 0, 0);
    od_add(d, 0x1C13, 1, 2, 0, 0x1A00);
    /* Sync manager 2 and 3 parameters: sync types (free run, SM event, DC
     * SYNC0) and the minimum cycle in ns. 250 us is the manual's figure for
     * the A6-EC. */
    for (i = 0x1C32; i <= 0x1C33; i++) {
        od_add(d, (uint16_t)i, 0, 1, F_RO, 5);
        od_add(d, (uint16_t)i, 4, 2, F_RO, 0x0007);
        od_add(d, (uint16_t)i, 5, 4, F_RO, 250000);
    }
    /* C00: rigidity */
    od_add(d, 0x2000, 0x05, 2, 0, 0);    /* C00.04 tuning mode: manual */
    od_add(d, 0x2000, 0x06, 2, 0, 12);   /* C00.05 stiffness level */
    od_add(d, 0x2000, 0x07, 2, 0, 100);  /* C00.06 inertia ratio, % */
    /* C01: gains (raw units as on the drive) */
    od_add(d, 0x2001, 0x01, 2, 0, 300);  /* C01.00 position gain, 0.1 rad/s */
    od_add(d, 0x2001, 0x02, 2, 0, 200);  /* C01.01 speed gain, 0.1 Hz */
    od_add(d, 0x2001, 0x03, 2, 0, 3184); /* C01.02 speed integral, 0.01 ms */
    od_add(d, 0x2001, 0x04, 2, 0, 600);  /* C01.03 torque filter, Hz */
    od_add(d, 0x2001, 0x09, 2, 0, 560);  /* 2nd gain set: stored, not used by the model */
    od_add(d, 0x2001, 0x0A, 2, 0, 350);
    od_add(d, 0x2001, 0x0B, 2, 0, 2274);
    od_add(d, 0x2001, 0x0C, 2, 0, 280);
    od_add(d, 0x2001, 0x11, 2, 0, 0);    /* C01.10 speed feedback filter select */
    od_add(d, 0x2001, 0x12, 2, 0, 8000); /* C01.11 speed feedback LPF, Hz */
    od_add(d, 0x2001, 0x14, 2, 0, 0);    /* C01.13 speed FF source */
    od_add(d, 0x2001, 0x15, 2, 0, 0);    /* C01.14 speed FF, 0.1 % */
    od_add(d, 0x2001, 0x16, 2, 0, 318);  /* C01.15 speed FF filter, Hz */
    od_add(d, 0x2001, 0x17, 2, 0, 0);    /* C01.16 torque FF source */
    od_add(d, 0x2001, 0x18, 2, 0, 0);    /* C01.17 torque FF, 0.1 % */
    od_add(d, 0x2001, 0x19, 2, 0, 318);  /* C01.18 torque FF filter, Hz */
    od_add(d, 0x2001, 0x1C, 2, 0, 1000); /* C01.1B PDFF: stored, not modelled */
    od_add(d, 0x2001, 0x1D, 2, 0, 0);    /* C01.1C damping: stored, not modelled */
    od_add(d, 0x2001, 0x31, 2, 0, 0);    /* adaptive notch: stored, not modelled */
    od_add(d, 0x2001, 0x32, 2, 0, 0);
    od_add(d, 0x2001, 0x33, 2, F_RO, 8000);
    od_add(d, 0x2001, 0x34, 2, F_RO, 0);
    od_add(d, 0x2001, 0x39, 2, 0, 0);    /* gain switching: stored, not modelled */
    od_add(d, 0x2001, 0x3A, 2, 0, 50);
    od_add(d, 0x2001, 0x3B, 2, 0, 10);
    od_add(d, 0x2001, 0x3C, 2, 0, 10);
    for (i = 0; i < 5; i++) {
        od_add(d, 0x2001, (uint8_t)(0x41 + 3 * i), 2, 0, 8000); /* notch frequency, Hz (8000 = off) */
        od_add(d, 0x2001, (uint8_t)(0x42 + 3 * i), 2, 0, 0);    /* width, 0.1 % */
        od_add(d, 0x2001, (uint8_t)(0x43 + 3 * i), 2, 0, 1000); /* depth, 0.1 % (1000 = no cut) */
        od_range(d, 0x2001, (uint8_t)(0x41 + 3 * i), 10, 8000);
        od_range(d, 0x2001, (uint8_t)(0x42 + 3 * i), 0, 4000);
        od_range(d, 0x2001, (uint8_t)(0x43 + 3 * i), 10, 1000);
    }
    od_range(d, 0x2000, 0x05, 0, 2);
    od_range(d, 0x2000, 0x06, 1, 31);
    od_range(d, 0x2000, 0x07, 0, 12000);
    od_range(d, 0x2001, 0x01, 1, 20000);
    od_range(d, 0x2001, 0x02, 1, 20000);
    od_range(d, 0x2001, 0x03, 15, 51200);
    od_range(d, 0x2001, 0x04, 5, 16000);
    od_range(d, 0x2001, 0x12, 5, 16000);
    od_range(d, 0x2001, 0x15, 0, 5000);
    od_range(d, 0x2001, 0x18, 0, 5000);
    for (i = 1; i <= 0x14; i++) od_add(d, 0x2004, (uint8_t)i, 2, 0, 0); /* DI function / logic */
    od_add(d, 0x2013, 0x0B, 2, 0, 1); /* C13.10: store SDO writes */
    d->e_di = od_add(d, 0x2040, 0x05, 2, F_TXMAP, 0);
    /* CiA402 */
    d->e_err = od_add(d, 0x603F, 0, 2, F_RO | F_TXMAP, 0);
    d->e_vcode = od_add(d, 0x203F, 0, 2, F_RO, 0); /* the A6's own code for the last fault */
    d->e_cw = od_add(d, 0x6040, 0, 2, F_RXMAP, 0);
    d->e_sw = od_add(d, 0x6041, 0, 2, F_RO | F_TXMAP, 0);
    d->e_mode = od_add(d, 0x6060, 0, 1, F_SIGNED | F_RXMAP, 0);
    d->e_mode_disp = od_add(d, 0x6061, 0, 1, F_SIGNED | F_RO | F_TXMAP, 0);
    d->e_demand = od_add(d, 0x6062, 0, 4, F_SIGNED | F_RO | F_TXMAP, 0);
    d->e_pos = od_add(d, 0x6064, 0, 4, F_SIGNED | F_RO | F_TXMAP, 0);
    d->e_6065 = od_add(d, 0x6065, 0, 4, 0, 393216); /* following error window, counts (3 rev) */
    d->e_6066 = od_add(d, 0x6066, 0, 2, 0, 0);      /* following error time, ms */
    d->e_vel = od_add(d, 0x606C, 0, 4, F_SIGNED | F_RO | F_TXMAP, 0);
    d->e_6072 = od_add(d, 0x6072, 0, 2, F_RXMAP, 3000); /* max torque, 0.1 % */
    od_range(d, 0x6072, 0, 0, 3000);
    d->e_tq = od_add(d, 0x6077, 0, 2, F_SIGNED | F_RO | F_TXMAP, 0);
    d->e_target = od_add(d, 0x607A, 0, 4, F_SIGNED | F_RXMAP, 0);
    od_add(d, 0x607C, 0, 4, F_SIGNED | F_RXMAP, 0);  /* homing objects: mappable, ignored */
    od_add(d, 0x6098, 0, 1, F_SIGNED | F_RXMAP, 0);
    od_add(d, 0x6099, 0, 1, F_RO, 2);
    od_add(d, 0x6099, 1, 4, F_RXMAP, 0);
    od_add(d, 0x6099, 2, 4, F_RXMAP, 0);
    od_add(d, 0x609A, 0, 4, F_RXMAP, 0);
    d->e_tqoff = od_add(d, 0x60B2, 0, 2, F_SIGNED | F_RXMAP, 0);
    od_add(d, 0x60E6, 0, 1, F_RXMAP, 0);
    d->e_ferr = od_add(d, 0x60F4, 0, 4, F_SIGNED | F_RO | F_TXMAP, 0);
    od_add(d, 0x60FD, 0, 4, F_RO | F_TXMAP, 0);
    od_add(d, 0x6502, 0, 4, F_RO, 0x00000080);
}

static int64_t le_load(const uint8_t *p, int size, int is_signed)
{
    uint64_t u = 0;
    int i;
    for (i = 0; i < size; i++) u |= (uint64_t)p[i] << (8 * i);
    if (is_signed && size < 8 && (u & ((uint64_t)1 << (8 * size - 1)))) u |= ~(uint64_t)0 << (8 * size);
    return (int64_t)u;
}

static void le_store(uint8_t *p, int size, int64_t v)
{
    int i;
    for (i = 0; i < size; i++) p[i] = (uint8_t)((uint64_t)v >> (8 * i));
}

/* Stand-in for the drive's own rigidity table. The values are INVENTED (the
 * real table has not been read out yet); the same rules as
 * djr_a6_autotune/rigidity.py sim_preset_raw, which follow the A6 factory
 * defaults: 1st set kp = 1.5 fv, Ti = 4/(2 pi fv), filter = 10 fv; 2nd set
 * (fv x 1.75) kp = 1.6 fv, Ti = 5/(2 pi fv), filter = 8 fv. Standard mode
 * (C00.04 = 1) fills the 1st set, positioning mode (2) both. */
static void rigidity_set(sim_drive *d, uint8_t first_sub, double fv, double kp, double ti, double filt)
{
    double ti_raw = floor(ti * 1000.0 / (6.283185307179586 * fv) * 100.0 + 0.5);
    double f_raw = floor(filt * fv + 0.5);
    if (ti_raw < 15) ti_raw = 15;
    if (ti_raw > 51200) ti_raw = 51200;
    if (f_raw < 5) f_raw = 5;
    if (f_raw > 16000) f_raw = 16000;
    od_find(d, 0x2001, first_sub)->val = (int64_t)floor(kp * fv * 10.0 + 0.5);
    od_find(d, 0x2001, (uint8_t)(first_sub + 1))->val = (int64_t)floor(fv * 10.0 + 0.5);
    od_find(d, 0x2001, (uint8_t)(first_sub + 2))->val = (int64_t)ti_raw;
    od_find(d, 0x2001, (uint8_t)(first_sub + 3))->val = (int64_t)f_raw;
}

static void rigidity_apply(sim_drive *d)
{
    int64_t mode = od_find(d, 0x2000, 0x05)->val;
    double fv1, fv2;
    if (mode != 1 && mode != 2) return;
    fv1 = floor(20.0 * pow(1.15, (double)od_find(d, 0x2000, 0x06)->val - 12.0) * 10.0 + 0.5) / 10.0;
    fv2 = floor(1.75 * fv1 * 10.0 + 0.5) / 10.0;
    rigidity_set(d, 0x01, fv1, 1.5, 4.0, 10.0);
    if (mode == 2) rigidity_set(d, 0x09, fv2, 1.6, 5.0, 8.0);
}

/* Returns RD_OK or RD_ERR_SDO with *abort set. No stdio: also runs in the RT thread. */
static int od_write(sim_drive *d, uint16_t idx, uint8_t sub, const uint8_t *data, int size, uint32_t *abort_code)
{
    sim_od *e = od_find(d, idx, sub);
    int64_t v;
    if (!e) { *abort_code = od_find(d, idx, 0) ? 0x06090011u : 0x06020000u; return RD_ERR_SDO; }
    if (e->flags & F_RO) { *abort_code = 0x06010002u; return RD_ERR_SDO; }
    if (size != e->size) { *abort_code = 0x06070010u; return RD_ERR_SDO; }
    v = le_load(data, size, (e->flags & F_SIGNED) != 0);
    if ((e->flags & F_RANGE) && (v < e->lo || v > e->hi)) { *abort_code = 0x06090030u; return RD_ERR_SDO; }
    if ((idx == 0x1600 || idx == 0x1A00) && sub > 0 && v != 0) {
        /* a mapping entry must name a mappable object of the right size */
        sim_od *t = od_find(d, (uint16_t)((uint64_t)v >> 16), (uint8_t)((uint64_t)v >> 8));
        int need = idx == 0x1600 ? F_RXMAP : F_TXMAP;
        if (!t) { *abort_code = 0x06020000u; return RD_ERR_SDO; }
        if (!(t->flags & need) || (int)((uint64_t)v & 0xFF) != t->size * 8) {
            *abort_code = 0x06040041u;
            return RD_ERR_SDO;
        }
    }
    if ((idx == 0x1600 || idx == 0x1A00) && sub == 0 && v > SIM_MAP_MAX) { *abort_code = 0x06090030u; return RD_ERR_SDO; }
    if (idx == 0x2040 && sub == 0x05) d->di_base = (uint32_t)v & 0xFFFFu;
    e->val = v;
    if (idx == 0x2000 && (sub == 0x05 || sub == 0x06)) rigidity_apply(d);
    if (idx == 0x2000 || idx == 0x2001 || idx == 0x6072) d->dirty = 1;
    return RD_OK;
}

static int od_read(sim_drive *d, uint16_t idx, uint8_t sub, uint8_t *buf, int *size, uint32_t *abort_code)
{
    sim_od *e = od_find(d, idx, sub);
    if (!e) { *abort_code = od_find(d, idx, 0) ? 0x06090011u : 0x06020000u; return RD_ERR_SDO; }
    if (*size < e->size) { *abort_code = 0x06070010u; return RD_ERR_SDO; }
    le_store(buf, e->size, e->val);
    *size = e->size;
    return RD_OK;
}

static const char *abort_text(uint32_t code)
{
    switch (code) {
    case 0x06020000u: return "object does not exist";
    case 0x06090011u: return "subindex does not exist";
    case 0x06010002u: return "object is read only";
    case 0x06070010u: return "data type or length does not match";
    case 0x06090030u: return "value out of range";
    case 0x06040041u: return "object cannot be mapped to the PDO";
    default: return "abort";
    }
}

/* ---- gains -> coefficients -------------------------------------------- */
static double od_val(sim_drive *d, uint16_t idx, uint8_t sub)
{
    sim_od *e = od_find(d, idx, sub);
    return e ? (double)e->val : 0.0;
}

static double lpf_alpha(double fc_hz, double dt)
{
    if (!(fc_hz > 0.0)) return 1.0;
    return 1.0 - exp(-TWO_PI * fc_hz * dt);
}

static void plant_derive(sim_drive *d)
{
    double wr = TWO_PI * d->resonance_hz, jeq;
    if (d->acc_rated < 100.0) d->acc_rated = 100.0;
    if (d->load_ratio < 0.05) d->load_ratio = 0.05;
    if (d->resonance_hz < 20.0) d->resonance_hz = 20.0;
    if (d->resonance_hz > 3000.0) d->resonance_hz = 3000.0;
    wr = TWO_PI * d->resonance_hz;
    d->jm = 1.0 / d->acc_rated;
    d->jl = d->jm * d->load_ratio;
    jeq = d->jm * d->jl / (d->jm + d->jl);
    d->ks = wr * wr * jeq;
    d->cs = 2.0 * d->zeta * wr * jeq;
    /* Gantry: the coupling stays what it is, the load on it changes with
     * where the carriage sits. */
    if (d->load_scale != 1.0) d->jl *= d->load_scale;
}

/* sim://gantry: split the carriage's share of the load between the two ends. */
static void gantry_derive(sim_t *S)
{
    double c = S->carriage_pos;
    if (!S->gantry) return;
    if (c < 0.0) c = 0.0;
    if (c > 1.0) c = 1.0;
    S->carriage_pos = c;
    S->d[0].load_scale = 1.0 + GANTRY_CARRIAGE_SHARE * (1.0 - 2.0 * c);
    S->d[1].load_scale = 1.0 - GANTRY_CARRIAGE_SHARE * (1.0 - 2.0 * c);
    plant_derive(&S->d[0]);
    plant_derive(&S->d[1]);
}

/* Twist resonance with the drives off: the two ends (motor + load each)
 * swinging against each other on the twist spring. */
static double gantry_twist_hz(const sim_t *S)
{
    double j0 = S->d[0].jm + S->d[0].jl, j1 = S->d[1].jm + S->d[1].jl;
    return sqrt(S->twist_k * (j0 + j1) / (j0 * j1)) / TWO_PI;
}

static void gains_update(sim_t *S, sim_drive *d)
{
    double dt = S->dt_sub, j_assumed, fb;
    int i;
    d->dirty = 0;
    j_assumed = d->jm * (1.0 + od_val(d, 0x2000, 0x07) / 100.0);
    d->kp = od_val(d, 0x2001, 0x01) * 0.1;                      /* 1/s */
    d->kv = TWO_PI * od_val(d, 0x2001, 0x02) * 0.1 * j_assumed; /* torque per rad/s */
    {
        double ti = od_val(d, 0x2001, 0x03) * 1e-5; /* s */
        d->ki = (ti > 0.0 && ti < 0.5119) ? 1.0 / ti : 0.0;
    }
    d->a_tf = lpf_alpha(od_val(d, 0x2001, 0x04), dt);
    fb = od_val(d, 0x2001, 0x12);
    if (fb >= 8000.0 || fb <= 0.0) fb = 2500.0; /* drive's own speed observer bandwidth */
    d->a_wfb = lpf_alpha(fb, dt);
    d->a_cur = lpf_alpha(d->current_bw_hz, dt);
    d->a_vff = lpf_alpha(od_val(d, 0x2001, 0x16), dt);
    d->a_tff = lpf_alpha(od_val(d, 0x2001, 0x19), dt);
    d->vff_gain = od_val(d, 0x2001, 0x14) != 0.0 ? od_val(d, 0x2001, 0x15) * 0.001 : 0.0;
    d->tff_gain = od_val(d, 0x2001, 0x17) != 0.0 ? od_val(d, 0x2001, 0x18) * 0.001 * j_assumed : 0.0;
    d->tlim = (double)d->e_6072->val * 0.001;
    for (i = 0; i < 5; i++) {
        sim_biquad *n = &d->notch[i];
        double f0 = od_val(d, 0x2001, (uint8_t)(0x41 + 3 * i));
        double width = od_val(d, 0x2001, (uint8_t)(0x42 + 3 * i)) * 0.1;  /* % */
        double depth = od_val(d, 0x2001, (uint8_t)(0x43 + 3 * i)) * 0.001; /* gain at the centre */
        int on = f0 < 7999.0 && f0 < 0.45 / dt && depth < 0.9995;
        if (on) {
            double q = 1.0 / (0.2 + width / 100.0);
            double k = tan(TWO_PI * f0 * dt / 2.0);
            double ik2 = 1.0 / (k * k), a0 = ik2 + 1.0 / (q * k) + 1.0;
            n->b0 = (ik2 + depth / (q * k) + 1.0) / a0;
            n->b1 = 2.0 * (1.0 - ik2) / a0;
            n->b2 = (ik2 - depth / (q * k) + 1.0) / a0;
            n->a1 = n->b1;
            n->a2 = (ik2 - 1.0 / (q * k) + 1.0) / a0;
            if (!n->on) n->z1 = n->z2 = 0.0;
        }
        n->on = on;
    }
}

/* ---- noise ------------------------------------------------------------- */
static double rnd_uniform(sim_drive *d) /* -1..1 */
{
    uint32_t x = d->rng;
    x ^= x << 13;
    x ^= x >> 17;
    x ^= x << 5;
    d->rng = x;
    return (double)x / 2147483648.0 - 1.0;
}

static double rnd_gauss(sim_drive *d) /* about unit variance */
{
    return rnd_uniform(d) + rnd_uniform(d) + rnd_uniform(d);
}

/* ---- drive ------------------------------------------------------------- */
static void drive_init(sim_t *S, sim_drive *d, int index)
{
    /* The resonances sit where a motor-side loop with this much delay runs
     * out of phase (600 Hz and up): raising the speed gain makes the axis
     * ring just above its resonance, and a notch there buys back gain. They
     * are above the 500 Hz Nyquist of a 1 ms capture, so the ring aliases
     * there (like the real Z whine the first tuner could not hear). Softer
     * resonances (300-450 Hz) are damped by the speed loop in this model. */
    static const double res[4] = {700.0, 900.0, 760.0, 1100.0};
    static const double ratio[4] = {1.6, 2.4, 1.2, 0.6};
    memset(d, 0, sizeof *d);
    od_build(d, index);
    d->load_scale = 1.0;
    d->acc_rated = 25000.0;
    d->load_ratio = ratio[index % 4] * (1.0 + 0.07 * (index / 4));
    d->resonance_hz = res[index % 4] * (1.0 + 0.05 * (index / 4));
    d->zeta = 0.03;
    d->viscous = 6.0e-5;
    d->coulomb = 0.02;
    d->gravity = (index % 4 == 2) ? 0.15 : 0.0; /* third axis is the vertical one */
    d->brake = (index % 4 == 2) ? 1.0 : 0.0;
    d->enc_noise = 0.5 * S->noise_scale;
    d->speed_noise = 0.02 * S->noise_scale;
    d->torque_noise = 0.002 * S->noise_scale;
    d->current_bw_hz = 1500.0;
    d->servo_on_ms = 8.0;
    d->qstop_decel = 4.0e7;
    d->rng = 0x9E3779B9u ^ (uint32_t)(index * 2654435761u + 12345u);
    d->state = S_SOD;
    plant_derive(d);
    gains_update(S, d);
}

static void drive_fault(sim_drive *d, uint16_t code)
{
    d->state = S_FAULT;
    d->e_err->val = code;
    d->e_errreg->val = 0x21;
    /* 0x203F: only the pair seen on a real A6 (sync alarm at bus start-up) */
    d->e_vcode->val = code == 0x8700 ? 0x0C11 : 0;
    d->fault_clear_cycles = 0;
}

static void loops_reset(sim_drive *d)
{
    int i;
    d->xi = 0.0;
    d->tq_lpf = d->tq_cur = d->tq_delay = 0.0;
    d->vff_f = d->tff_f = d->vff_prev = 0.0;
    d->w_fb = d->wm;
    d->ferr_time_s = 0.0;
    for (i = 0; i < 5; i++) d->notch[i].z1 = d->notch[i].z2 = 0.0;
}

static void drive_state(sim_t *S, sim_drive *d)
{
    uint16_t cw = d->cw;
    int reset_edge = (cw & 0x80) && !(d->cw_prev & 0x80);
    d->cw_prev = cw;
    if (!S->in_op) {
        if (d->state != S_FAULT) d->state = S_SOD;
        return;
    }
    switch (d->state) {
    case S_SOD:
        if ((cw & 0x87) == 0x06) d->state = S_RTSO;
        break;
    case S_RTSO:
        if ((cw & 0x82) == 0x00) d->state = S_SOD;
        else if ((cw & 0x8F) == 0x07 || (cw & 0x8F) == 0x0F) {
            if (++d->switch_on_wait * S->cycle_s * 1000.0 >= d->switch_on_ms) {
                d->state = S_SO;
                d->switch_on_wait = 0;
            }
        } else {
            d->switch_on_wait = 0;
        }
        break;
    case S_SO:
        if ((cw & 0x82) == 0x00) {
            d->state = S_SOD;
        } else if ((cw & 0x8F) == 0x0F) {
            if (++d->enable_wait * S->cycle_s * 1000.0 >= d->servo_on_ms) {
                d->state = S_OE;
                d->enable_wait = 0;
                loops_reset(d);
                /* CSP: the drive takes whatever 0x607A holds right now */
                d->target_cur = d->target_prev = d->demand = (double)(int32_t)d->e_target->val;
            }
        } else {
            d->enable_wait = 0;
            if ((cw & 0x87) == 0x06) d->state = S_RTSO;
        }
        break;
    case S_OE:
        if ((cw & 0x82) == 0x00) d->state = S_SOD;
        else if ((cw & 0x86) == 0x02) {
            d->state = S_QSA;
            d->qs_vel = (d->target_cur - d->target_prev) / S->cycle_s;
        } else if ((cw & 0x87) == 0x06) d->state = S_RTSO;
        else if ((cw & 0x8F) == 0x07) d->state = S_SO;
        break;
    case S_QSA:
        if ((cw & 0x82) == 0x00 || d->qs_vel == 0.0) d->state = S_SOD;
        break;
    case S_FAULT:
    default:
        if (reset_edge || (d->fault_clear_cycles > 0 && --d->fault_clear_cycles == 0)) {
            d->state = S_SOD;
            d->e_err->val = 0;
            d->e_errreg->val = 0;
            d->e_vcode->val = 0;
            d->fault_clear_cycles = 0;
        }
        break;
    }
}

static uint16_t drive_statusword(const sim_drive *d)
{
    uint16_t sw = 0x0210; /* voltage enabled + remote */
    switch (d->state) {
    case S_SOD: sw |= 0x0040; break;
    case S_RTSO: sw |= 0x0021; break;
    case S_SO: sw |= 0x0023; break;
    case S_OE: sw |= 0x0027 | (d->e_mode_disp->val == 8 ? 0x1000 : 0); break;
    case S_QSA: sw |= 0x0007; break;
    default: sw |= 0x0008; break;
    }
    return sw;
}

/* One bus cycle of one drive, in three parts so that the plants of coupled
 * drives (sim://gantry) can be stepped together: drive_begin, then per
 * loop sub-step drive_control + PLANT_SUBSTEPS x plant_step + drive_sub_end,
 * then drive_end. For independent drives the arithmetic and its order per
 * drive are the same as when this was one function. */
static void drive_begin(sim_t *S, sim_drive *d, int fresh)
{
    if (d->dirty) gains_update(S, d);
    if (fresh) d->cw = (uint16_t)d->e_cw->val;
    if (d->e_mode->val == 8) d->e_mode_disp->val = 8;
    else if (d->e_mode->val != 0) d->e_mode_disp->val = d->e_mode->val;
    d->csp = d->e_mode_disp->val == 8;
    drive_state(S, d);
    d->powered = d->state == S_OE || d->state == S_QSA;
    d->vff_counts = 0.0;
    d->aff_rad = 0.0;

    if (d->state == S_OE && d->csp) {
        d->target_prev = d->target_cur;
        if (fresh) d->target_cur = (double)(int32_t)d->e_target->val;
        d->vff_counts = (d->target_cur - d->target_prev) / S->cycle_s;
        d->aff_rad = (d->vff_counts - d->vff_prev) / S->cycle_s / K_CNT;
        d->vff_prev = d->vff_counts;
    } else {
        d->vff_prev = 0.0;
    }
}

/* The drive's loops for sub-step j: sets d->t_motor and d->pos_meas_d. */
static void drive_control(sim_t *S, sim_drive *d, int j)
{
    int k;
    double dt = S->dt_sub;
    double t_motor = 0.0;
    double pos_cont = d->thm * K_CNT + d->enc_noise * rnd_uniform(d);
    double pos_meas = floor(pos_cont);
    if (d->powered) {
        double e_p, w_ref, e_v, t, t_pi, t_sat;
        if (d->state == S_OE) {
            if (d->csp) d->demand = d->target_prev + (d->target_cur - d->target_prev) * (double)(j + 1) / S->n_sub;
        } else { /* quick stop: ramp the demand to rest */
            double dv = d->qstop_decel * dt;
            if (fabs(d->qs_vel) <= dv) d->qs_vel = 0.0;
            else d->qs_vel -= d->qs_vel > 0 ? dv : -dv;
            d->demand += d->qs_vel * dt;
            d->vff_counts = d->qs_vel;
            d->aff_rad = 0.0;
        }
        e_p = (d->demand - pos_meas) / K_CNT;
        d->vff_f += d->a_vff * (d->vff_counts / K_CNT - d->vff_f);
        d->tff_f += d->a_tff * (d->aff_rad - d->tff_f);
        w_ref = d->kp * e_p + d->vff_gain * d->vff_f;
        d->w_fb += d->a_wfb * (d->wm + d->speed_noise * rnd_gauss(d) - d->w_fb);
        e_v = w_ref - d->w_fb;
        t_pi = d->kv * (e_v + d->xi);
        /* anti-windup: stop integrating into the torque limit */
        if (!(fabs(t_pi) >= d->tlim && e_v * t_pi > 0.0)) d->xi += e_v * d->ki * dt;
        t = t_pi + d->tff_gain * d->tff_f + (double)(int16_t)d->e_tqoff->val * 0.001;
        for (k = 0; k < 5; k++) {
            sim_biquad *n = &d->notch[k];
            if (n->on) {
                double y = n->b0 * t + n->z1;
                n->z1 = n->b1 * t - n->a1 * y + n->z2;
                n->z2 = n->b2 * t - n->a2 * y;
                t = y;
            }
        }
        d->tq_lpf += d->a_tf * (t - d->tq_lpf);
        t_sat = d->tq_lpf;
        if (t_sat > d->tlim) t_sat = d->tlim;
        if (t_sat < -d->tlim) t_sat = -d->tlim;
        /* one sample of computation delay, then the current loop */
        d->tq_cur += d->a_cur * (d->tq_delay - d->tq_cur);
        d->tq_delay = t_sat;
        t_motor = d->tq_cur + d->torque_noise * rnd_gauss(d);
    } else {
        d->demand = pos_meas;
        d->tq_cur = d->tq_delay = d->tq_lpf = 0.0;
        d->w_fb += d->a_wfb * (d->wm - d->w_fb);
    }
    d->t_motor = t_motor;
    d->pos_meas_d = pos_meas;
}

static int drive_braked(const sim_drive *d)
{
    if (d->ext_brake) return !(*d->ext_brake & d->ext_brake_mask);
    return !d->powered && d->brake != 0.0;
}

/* One plant step of dtp. coupled = 0 leaves the load equation exactly as it
 * is for an independent drive; t_ext is the torque from the other end of a
 * gantry beam. */
static void plant_step(sim_drive *d, double dtp, int coupled, double t_ext)
{
    double ts = d->ks * (d->thm - d->thl) + d->cs * (d->wm - d->wl);
    double fr = d->viscous * d->wl + d->coulomb * tanh(d->wl / 0.05);
    double tw = 0.0;
    /* Hard stop: a spring ten times stiffer than the coupling,
     * critically damped, that only pushes back. */
    if (d->has_wall_pos && d->thl * K_CNT > d->wall_pos) {
        tw = -WALL_STIFFNESS * d->ks * (d->thl - d->wall_pos / K_CNT);
        if (d->wl > 0.0) tw -= 2.0 * sqrt(WALL_STIFFNESS * d->ks * d->jl) * d->wl;
    } else if (d->has_wall_neg && d->thl * K_CNT < d->wall_neg) {
        tw = -WALL_STIFFNESS * d->ks * (d->thl - d->wall_neg / K_CNT);
        if (d->wl < 0.0) tw -= 2.0 * sqrt(WALL_STIFFNESS * d->ks * d->jl) * d->wl;
    }
    d->wm += dtp * (d->t_motor - ts) / d->jm;
    if (coupled) d->wl += dtp * (ts - fr - d->gravity + tw + t_ext) / d->jl;
    else d->wl += dtp * (ts - fr - d->gravity + tw) / d->jl;
    d->thm += dtp * d->wm;
    d->thl += dtp * d->wl;
}

static void drive_sub_end(sim_drive *d) { d->pos_meas = (int32_t)(int64_t)d->pos_meas_d; }

static void drive_end(sim_t *S, sim_drive *d)
{
    int k;
    /* following-error supervision, like the A6's Er47.0 */
    if (d->state == S_OE) {
        double fe = fabs(d->demand - (double)d->pos_meas);
        uint32_t win = (uint32_t)d->e_6065->val;
        if (win != 0xFFFFFFFFu && fe > (double)win) {
            d->ferr_time_s += S->cycle_s;
            if (d->ferr_time_s * 1000.0 >= (double)d->e_6066->val) drive_fault(d, 0x8611);
        } else {
            d->ferr_time_s = 0.0;
        }
    }

    /* digital inputs from the simulated switches (load position) */
    {
        uint32_t di = d->di_base;
        double pl = d->thl * K_CNT;
        uint32_t used = 0, in_any = 0, lvl = 0;
        /* Several switches may share a bit (a chattering contact, two
         * switches in series): the bit is at its "inside" level when the
         * load is inside any of them. */
        for (k = 0; k < SIM_SWITCHES; k++) {
            const sim_switch *w = &d->sw[k];
            if (!w->used) continue;
            used |= 1u << w->bit;
            if (w->level) lvl |= 1u << w->bit;
            else lvl &= ~(1u << w->bit);
            if (pl >= w->lo && pl <= w->hi) in_any |= 1u << w->bit;
        }
        di = (di & ~used) | (used & ~(in_any ^ lvl));
        d->e_di->val = di & 0xFFFFu;
    }

    {
        double fe = d->demand - (double)d->pos_meas, tq = d->tq_cur * 1000.0, v = d->w_fb * K_CNT;
        if (fe > 2147483647.0) fe = 2147483647.0;
        if (fe < -2147483647.0) fe = -2147483647.0;
        if (tq > 32767.0) tq = 32767.0;
        if (tq < -32767.0) tq = -32767.0;
        if (v > 2147483647.0) v = 2147483647.0;
        if (v < -2147483647.0) v = -2147483647.0;
        d->e_pos->val = d->pos_meas;
        d->e_demand->val = (int32_t)lrint(d->demand > 2147483647.0 ? 2147483647.0
                                                                    : d->demand < -2147483647.0 ? -2147483647.0 : d->demand);
        d->e_ferr->val = (int32_t)lrint(fe);
        d->e_tq->val = (int16_t)lrint(tq);
        d->e_vel->val = (int32_t)lrint(v);
        d->e_sw->val = drive_statusword(d);
    }
}

/* An independent drive: one whole bus cycle. */
static void drive_cycle(sim_t *S, sim_drive *d, int fresh)
{
    int j, k;
    double dtp = S->dt_sub / PLANT_SUBSTEPS;
    drive_begin(S, d, fresh);
    for (j = 0; j < S->n_sub; j++) {
        drive_control(S, d, j);
        if (drive_braked(d)) {
            d->wm = d->wl = 0.0; /* holding brake */
        } else {
            for (k = 0; k < PLANT_SUBSTEPS; k++) plant_step(d, dtp, 0, 0.0);
        }
        drive_sub_end(d);
    }
    drive_end(S, d);
}

/* The two ends of the gantry beam: same as two drive_cycle calls, but the
 * plants are stepped together with the twist torque between the loads. */
static void gantry_cycle(sim_t *S, int fresh)
{
    sim_drive *a = &S->d[0], *b = &S->d[1];
    int j, k;
    double dtp = S->dt_sub / PLANT_SUBSTEPS;
    drive_begin(S, a, fresh);
    drive_begin(S, b, fresh);
    for (j = 0; j < S->n_sub; j++) {
        int ba, bb;
        drive_control(S, a, j);
        drive_control(S, b, j);
        ba = drive_braked(a);
        bb = drive_braked(b);
        if (ba) a->wm = a->wl = 0.0;
        if (bb) b->wm = b->wl = 0.0;
        for (k = 0; k < PLANT_SUBSTEPS; k++) {
            /* torque on end a from the beam; end b gets the opposite */
            double tt = -S->twist_k * (a->thl - b->thl) - S->twist_c * (a->wl - b->wl);
            if (!ba) plant_step(a, dtp, 1, tt);
            if (!bb) plant_step(b, dtp, 1, -tt);
        }
        drive_sub_end(a);
        drive_sub_end(b);
    }
    drive_end(S, a);
    drive_end(S, b);
}

/* ---- PDO images -------------------------------------------------------- */
static int map_resolve(sim_drive *d)
{
    int i, n;
    d->n_rxmap = d->n_txmap = 0;
    d->out_bytes = d->in_bytes = 0;
    if (od_find(d, 0x1C12, 0)->val == 1 && od_find(d, 0x1C12, 1)->val == 0x1600) {
        n = (int)od_find(d, 0x1600, 0)->val;
        for (i = 1; i <= n && i <= SIM_MAP_MAX; i++) {
            uint32_t v = (uint32_t)od_find(d, 0x1600, (uint8_t)i)->val;
            sim_od *t = od_find(d, (uint16_t)(v >> 16), (uint8_t)(v >> 8));
            if (!t) return -1;
            d->rxmap[d->n_rxmap].e = t;
            d->rxmap[d->n_rxmap++].bytes = t->size;
            d->out_bytes += t->size;
        }
    }
    if (od_find(d, 0x1C13, 0)->val == 1 && od_find(d, 0x1C13, 1)->val == 0x1A00) {
        n = (int)od_find(d, 0x1A00, 0)->val;
        for (i = 1; i <= n && i <= SIM_MAP_MAX; i++) {
            uint32_t v = (uint32_t)od_find(d, 0x1A00, (uint8_t)i)->val;
            sim_od *t = od_find(d, (uint16_t)(v >> 16), (uint8_t)(v >> 8));
            if (!t) return -1;
            d->txmap[d->n_txmap].e = t;
            d->txmap[d->n_txmap++].bytes = t->size;
            d->in_bytes += t->size;
        }
    }
    if (d->out_bytes > (int)sizeof d->out || d->in_bytes > (int)sizeof d->in) return -1;
    return 0;
}

static void pdo_unpack(sim_drive *d)
{
    int i, off = 0;
    for (i = 0; i < d->n_rxmap; i++) {
        sim_od *e = d->rxmap[i].e;
        int64_t v = le_load(d->out + off, e->size, (e->flags & F_SIGNED) != 0);
        if (e->val != v) {
            e->val = v;
            if (e->idx == 0x6072) d->dirty = 1;
        }
        off += e->size;
    }
}

static void pdo_pack(sim_drive *d)
{
    int i, off = 0;
    for (i = 0; i < d->n_txmap; i++) {
        le_store(d->in + off, d->txmap[i].e->size, d->txmap[i].e->val);
        off += d->txmap[i].e->size;
    }
}

/* ---- transport ops ----------------------------------------------------- */
static void sim_destroy(rd_transport *tr)
{
    sim_t *S = (sim_t *)tr;
    free(S->d);
    free(S);
}

/* The drive at bus position pos, NULL (with the error set) for an I/O module or no slave. */
static sim_drive *sim_drive_at(sim_t *S, int pos)
{
    if (pos >= 0 && pos < S->n_io) {
        rd_set_error("slave %d is an I/O module (%s), not a drive", pos, SIM_IO[pos].name);
        return NULL;
    }
    if (pos < S->n_io || pos >= S->n_io + S->n) {
        rd_set_error("slave %d is not on this bus (%d simulated drives)", pos, S->n);
        return NULL;
    }
    return &S->d[pos - S->n_io];
}

static int sim_sdo_write(rd_transport *tr, int pos, uint16_t idx, uint8_t sub, const void *data, int size)
{
    sim_t *S = (sim_t *)tr;
    uint32_t ab = 0;
    sim_drive *d = sim_drive_at(S, pos);
    if (!d) return RD_ERR_ARG;
    if (od_write(d, idx, sub, (const uint8_t *)data, size, &ab) != RD_OK) {
        rd_set_error("slave %d: SDO write 0x%04X:%02X failed: %s (abort 0x%08X)", pos, idx, sub, abort_text(ab), ab);
        return RD_ERR_SDO;
    }
    return RD_OK;
}

static int sim_sdo_read(rd_transport *tr, int pos, uint16_t idx, uint8_t sub, void *buf, int *size)
{
    sim_t *S = (sim_t *)tr;
    uint32_t ab = 0;
    sim_drive *d = sim_drive_at(S, pos);
    if (!d) return RD_ERR_ARG;
    if (od_read(d, idx, sub, (uint8_t *)buf, size, &ab) != RD_OK) {
        rd_set_error("slave %d: SDO read 0x%04X:%02X failed: %s (abort 0x%08X)", pos, idx, sub, abort_text(ab), ab);
        return RD_ERR_SDO;
    }
    return RD_OK;
}

static int sim_start(rd_transport *tr, rd_bus *bus)
{
    sim_t *S = (sim_t *)tr;
    int i, k, rc;
    if (S->power && !sim_power_on(bus->ifname, &bus->opt)) {
        rd_set_error("no more slaves appeared within %d ms of switching on the power outputs (%d slaves answer): "
                     "check the contactor and the drive power",
                     bus->opt.power_wait_ms, S->n_io);
        return RD_ERR_TIMEOUT;
    }
    for (i = 0; i < bus->n_slaves; i++) {
        rd_slave *s = &bus->slaves[i];
        sim_drive *d = sim_drive_at(S, s->position);
        if (!d) return RD_ERR_ARG;
        if ((rc = rd_configure_drive(tr, &bus->cfg[i], 0x00400000u, 0x00000715u)) != RD_OK) return rc;
        if (map_resolve(d) != 0 || d->out_bytes != s->lay.out_bytes || d->in_bytes != s->lay.in_bytes) {
            rd_set_error("slave %d: PDO mapping mismatch (drive %d/%d bytes, expected %d/%d)", s->position,
                         d->out_bytes, d->in_bytes, s->lay.out_bytes, s->lay.in_bytes);
            return RD_ERR_IO;
        }
        s->out = d->out;
        s->in = d->in;
        pdo_pack(d);
    }
    /* I/O table: the modules, and the drives nobody configured are not
     * listed (a real bus would list them; the simulator has none). */
    bus->n_io = 0;
    for (k = 0; k < S->n_io; k++) {
        rd_io *io = &bus->io[bus->n_io++];
        memset(io, 0, sizeof *io);
        io->position = k;
        if (SIM_IO[k].out_bits) {
            io->out = &S->io_out[k];
            io->out_bits = SIM_IO[k].out_bits;
        }
        if (SIM_IO[k].in_bits) {
            io->in = &S->io_in[k];
            io->in_bits = SIM_IO[k].in_bits;
        }
    }
    for (k = 0; k < bus->opt.n_power_outputs; k++) {
        const rd_io_bit *p = &bus->opt.power_outputs[k];
        if (p->position >= S->n_io || p->bit >= SIM_IO[p->position].out_bits) {
            rd_set_error("drive power output: slave %d is not an I/O module with an output %d on this bus",
                         p->position, p->bit);
            return RD_ERR_ARG;
        }
        bus->io[p->position].power_mask |= 1u << p->bit;
    }
    /* A brake on an EL2004 output holds the simulated load while that output is off. */
    for (i = 0; i < bus->n_slaves; i++) {
        const rd_slave_config *c = &bus->cfg[i];
        sim_drive *d = sim_drive_at(S, bus->slaves[i].position);
        if (!c->brake_enable || !d) continue;
        if (c->brake_output.position >= 0 && c->brake_output.position < S->n_io &&
            c->brake_output.bit < SIM_IO[c->brake_output.position].out_bits) {
            d->ext_brake = &S->io_out[c->brake_output.position];
            d->ext_brake_mask = (uint8_t)(1u << c->brake_output.bit);
        }
    }
    return RD_OK;
}

static int sim_go_op(rd_transport *tr, rd_bus *bus)
{
    sim_t *S = (sim_t *)tr;
    if (S->dc) {
        /* Same wait as on a real bus: the host loop must be phase locked to
         * the (simulated) reference clock before going to OP. */
        int rc = rd_wait_dc_lock(bus);
        if (rc != RD_OK) return rc;
    }
    {
        rd_cmd c;
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_TRANSPORT;
        c.i[0] = RD_SIM_DROP;
        c.i[1] = -2; /* enter OP, executed by the RT thread */
        return rd_bus_cmd(bus, &c);
    }
}

static void sim_leave_op(rd_transport *tr, rd_bus *bus)
{
    rd_cmd c;
    (void)tr;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_TRANSPORT;
    c.i[0] = RD_SIM_DROP;
    c.i[1] = -1; /* leave OP, executed by the RT thread */
    (void)rd_bus_cmd(bus, &c);
}

static int sim_rx(rd_transport *tr, int *wkc)
{
    sim_t *S = (sim_t *)tr;
    if (!S->frame_pending) return 0;
    *wkc = S->dropped_last ? 0 : tr->expected_wkc;
    return 1;
}

static void sim_tx(rd_transport *tr)
{
    sim_t *S = (sim_t *)tr;
    int i, fresh = 1;
    if (S->drop > 0) {
        S->drop--;
        fresh = 0;
    }
    if (S->gantry) {
        if (fresh) {
            pdo_unpack(&S->d[0]);
            pdo_unpack(&S->d[1]);
        }
        gantry_cycle(S, fresh);
        if (fresh) {
            pdo_pack(&S->d[0]);
            pdo_pack(&S->d[1]);
        }
    }
    for (i = S->gantry ? 2 : 0; i < S->n; i++) {
        sim_drive *d = &S->d[i];
        if (fresh) pdo_unpack(d);
        drive_cycle(S, d, fresh);
        if (fresh) pdo_pack(d);
    }
    S->dropped_last = !fresh;
    S->frame_pending = 1;
    if (S->dc) {
        /* reference clock = host clock running 40 ppm fast with an offset */
        int64_t t = rd_now_ns() - S->dc_t0;
        S->dc_latched = t + t / 25000 + 137000;
    }
}

static int sim_dc_time(rd_transport *tr, int64_t *t)
{
    sim_t *S = (sim_t *)tr;
    if (!S->dc || S->dropped_last) return 0;
    *t = S->dc_latched;
    return 1;
}

static const struct { const char *name; size_t off; int derive; } g_params[] = {
    {"acc_rated", offsetof(sim_drive, acc_rated), 1},
    {"load_ratio", offsetof(sim_drive, load_ratio), 1},
    {"resonance_hz", offsetof(sim_drive, resonance_hz), 1},
    {"zeta", offsetof(sim_drive, zeta), 1},
    {"viscous", offsetof(sim_drive, viscous), 0},
    {"coulomb", offsetof(sim_drive, coulomb), 0},
    {"gravity", offsetof(sim_drive, gravity), 0},
    {"brake", offsetof(sim_drive, brake), 0},
    {"enc_noise", offsetof(sim_drive, enc_noise), 0},
    {"speed_noise", offsetof(sim_drive, speed_noise), 0},
    {"torque_noise", offsetof(sim_drive, torque_noise), 0},
    {"current_bw_hz", offsetof(sim_drive, current_bw_hz), 1},
    {"servo_on_ms", offsetof(sim_drive, servo_on_ms), 0},
    {"switch_on_ms", offsetof(sim_drive, switch_on_ms), 0},
    {"qstop_decel", offsetof(sim_drive, qstop_decel), 0},
};

static void fail(rd_cmd *c, int code, const char *text, uint32_t ab)
{
    rd_sb sb;
    c->result = code;
    rd_sb_init(&sb, c->err, sizeof c->err);
    rd_sb_str(&sb, text);
    if (ab) {
        rd_sb_str(&sb, " (abort 0x");
        rd_sb_hex(&sb, ab, 8);
        rd_sb_str(&sb, ")");
    }
}

static void sdo_fail(rd_cmd *c, const char *what, uint32_t ab)
{
    rd_sb sb;
    c->result = RD_ERR_SDO;
    rd_sb_init(&sb, c->err, sizeof c->err);
    rd_sb_str(&sb, "slave ");
    rd_sb_int(&sb, c->slave);
    rd_sb_str(&sb, ": SDO ");
    rd_sb_str(&sb, what);
    rd_sb_str(&sb, " 0x");
    rd_sb_hex(&sb, (uint32_t)c->i[1], 4);
    rd_sb_str(&sb, ":");
    rd_sb_hex(&sb, (uint32_t)c->i[2], 2);
    rd_sb_str(&sb, " failed: ");
    rd_sb_str(&sb, abort_text(ab));
    rd_sb_str(&sb, " (abort 0x");
    rd_sb_hex(&sb, ab, 8);
    rd_sb_str(&sb, ")");
}

static void sim_rt_cmd(rd_transport *tr, rd_cmd *c)
{
    sim_t *S = (sim_t *)tr;
    sim_drive *d = NULL;
    uint32_t ab = 0;
    size_t k;
    c->result = RD_OK;
    if (c->i[0] != RD_SIM_DROP) {
        if (c->i[0] == RD_SIM_SET_PARAM && c->slave >= 0 && c->slave < S->n_io && strcmp(c->text, "inputs") == 0) {
            S->io_in[c->slave] = (uint8_t)c->d[0]; /* the EL1088's inputs */
            return;
        }
        if (c->slave < S->n_io || c->slave >= S->n_io + S->n) {
            fail(c, RD_ERR_ARG, "no such simulated drive", 0);
            return;
        }
        d = &S->d[c->slave - S->n_io];
    }
    switch (c->i[0]) {
    case RD_SIM_SDO_READ:
        if (od_read(d, (uint16_t)c->i[1], (uint8_t)c->i[2], c->data, &c->size, &ab) != RD_OK)
            sdo_fail(c, "read", ab);
        break;
    case RD_SIM_SDO_WRITE:
        if (od_write(d, (uint16_t)c->i[1], (uint8_t)c->i[2], c->data, c->size, &ab) != RD_OK)
            sdo_fail(c, "write", ab);
        break;
    case RD_SIM_SET_SWITCH:
        if (c->i[1] < 0 || c->i[1] >= SIM_SWITCHES || c->i[2] < 0 || c->i[2] > 15 || !(c->d[0] <= c->d[1])) {
            fail(c, RD_ERR_ARG, "bad switch (slot 0..7, bit 0..15, lo <= hi)", 0);
        } else {
            sim_switch *w = &d->sw[c->i[1]];
            w->used = 1;
            w->bit = c->i[2];
            w->level = c->i[3];
            w->lo = c->d[0];
            w->hi = c->d[1];
        }
        break;
    case RD_SIM_CLEAR_SWITCHES:
        memset(d->sw, 0, sizeof d->sw);
        break;
    case RD_SIM_SET_PARAM:
    case RD_SIM_GET_PARAM:
        for (k = 0; k < sizeof g_params / sizeof g_params[0]; k++) {
            if (strcmp(g_params[k].name, c->text) == 0) {
                double *p = (double *)(void *)((char *)d + g_params[k].off);
                if (c->i[0] == RD_SIM_GET_PARAM) {
                    c->d[0] = *p;
                } else if (!isfinite(c->d[0]) || c->d[0] < 0.0) {
                    fail(c, RD_ERR_ARG, "bad value", 0);
                } else {
                    *p = c->d[0];
                    if (g_params[k].derive) {
                        plant_derive(d);
                        d->dirty = 1;
                    }
                    if (S->gantry && c->slave < 2 && g_params[k].derive) {
                        /* the two ends of the beam are one machine: keep them alike */
                        sim_drive *o = &S->d[1 - c->slave];
                        *(double *)(void *)((char *)o + g_params[k].off) = *p;
                        plant_derive(o);
                        o->dirty = 1;
                    }
                }
                return;
            }
        }
        if (strcmp(c->text, "wall_pos") == 0 || strcmp(c->text, "wall_neg") == 0) {
            /* A hard stop at this load position (counts). "wall_off" removes both. */
            int pos = c->text[5] == 'p';
            if (c->i[0] == RD_SIM_GET_PARAM) {
                c->d[0] = pos ? d->wall_pos : d->wall_neg;
            } else if (!isfinite(c->d[0])) {
                fail(c, RD_ERR_ARG, "bad value", 0);
            } else if (pos) {
                d->wall_pos = c->d[0];
                d->has_wall_pos = 1;
            } else {
                d->wall_neg = c->d[0];
                d->has_wall_neg = 1;
            }
            return;
        }
        if (strcmp(c->text, "wall_off") == 0) {
            if (c->i[0] == RD_SIM_GET_PARAM) c->d[0] = (d->has_wall_pos || d->has_wall_neg) ? 0.0 : 1.0;
            else d->has_wall_pos = d->has_wall_neg = 0;
            return;
        }
        if (strcmp(c->text, "fault") == 0) {
            /* Set: the drive faults now with this error code (0 = 0xFF00). Get: 1 while in fault. */
            if (c->i[0] == RD_SIM_GET_PARAM) c->d[0] = d->state == S_FAULT ? 1.0 : 0.0;
            else drive_fault(d, (uint16_t)(c->d[0] >= 1.0 && c->d[0] <= 65535.0 ? c->d[0] : 0xFF00));
            return;
        }
        if (strcmp(c->text, "twist_stiffness") == 0 || strcmp(c->text, "twist_damping") == 0 ||
            strcmp(c->text, "carriage_pos") == 0 || strcmp(c->text, "twist_hz") == 0) {
            double *p = c->text[0] == 'c' ? &S->carriage_pos : c->text[6] == 's' ? &S->twist_k : &S->twist_c;
            if (!S->gantry) {
                fail(c, RD_ERR_ARG, "this parameter needs " GANTRY_NAME, 0);
            } else if (c->text[6] == 'h') { /* twist_hz: read only, what the stiffness and loads give */
                if (c->i[0] == RD_SIM_GET_PARAM) c->d[0] = gantry_twist_hz(S);
                else fail(c, RD_ERR_ARG, "twist_hz is read only: set twist_stiffness", 0);
            } else if (c->i[0] == RD_SIM_GET_PARAM) {
                c->d[0] = *p;
            } else if (!isfinite(c->d[0]) || c->d[0] < 0.0 || (c->text[0] == 'c' && c->d[0] > 1.0)) {
                fail(c, RD_ERR_ARG, "bad value", 0);
            } else {
                *p = c->d[0];
                if (c->text[0] == 'c') gantry_derive(S);
            }
            return;
        }
        if (strcmp(c->text, "push") == 0) {
            /* A hand push (set only, drive off): moves the load and motor by this
             * many counts. On the gantry, drives 0 and 1 are one beam: both ends
             * move, as when the beam itself is pushed. */
            int g = S->gantry && c->slave < 2, j;
            if (c->i[0] == RD_SIM_GET_PARAM) {
                c->d[0] = 0.0;
            } else if (!isfinite(c->d[0])) {
                fail(c, RD_ERR_ARG, "bad value", 0);
            } else if (d->state == S_OE || d->state == S_QSA ||
                       (g && (S->d[1 - c->slave].state == S_OE || S->d[1 - c->slave].state == S_QSA))) {
                fail(c, RD_ERR_STATE, "drive is enabled", 0);
            } else {
                for (j = 0; j < (g ? 2 : 1); j++) {
                    sim_drive *e = g ? &S->d[j] : d;
                    e->thm += c->d[0] / K_CNT;
                    e->thl += c->d[0] / K_CNT;
                    e->wm = e->wl = 0.0;
                }
            }
            return;
        }
        if (strcmp(c->text, "position") == 0) { /* read back / place the axis (drive off only) */
            if (c->i[0] == RD_SIM_GET_PARAM) {
                c->d[0] = d->thl * K_CNT;
            } else if (d->state == S_OE || d->state == S_QSA) {
                fail(c, RD_ERR_STATE, "drive is enabled", 0);
            } else {
                d->thm = d->thl = c->d[0] / K_CNT;
                d->wm = d->wl = 0.0;
            }
            return;
        }
        fail(c, RD_ERR_ARG, "unknown simulator parameter", 0);
        break;
    case RD_SIM_DROP:
        if (c->i[1] == -1) {
            S->in_op = 0;
        } else if (c->i[1] == -2) {
            int j;
            S->in_op = 1;
            for (j = 0; j < S->n && S->opfault_ms != 0; j++) {
                drive_fault(&S->d[j], 0x8700);
                if (S->opfault_ms > 0)
                    S->d[j].fault_clear_cycles = (int)((int64_t)S->opfault_ms * 1000000LL / S->cycle_ns) + 1;
            }
        }
        else S->drop = c->i[1] > 0 ? c->i[1] : 0;
        break;
    default: fail(c, RD_ERR_ARG, "unknown simulator command", 0); break;
    }
}

static void sim_diagnose(rd_transport *tr, char *msg, size_t len)
{
    (void)tr;
    snprintf(msg, len, "simulated frame loss");
}

static const rd_transport_ops g_sim_ops = {
    sim_destroy, sim_start, sim_go_op, sim_leave_op, sim_sdo_read, sim_sdo_write, sim_diagnose,
    sim_rx,      sim_tx,    sim_dc_time, NULL,       sim_rt_cmd,
};

rd_transport *rd_sim_create(const char *ifname, const rd_open_options *opt)
{
    sim_t *S;
    int n, i;
    if (rd_sim_parse(ifname, &n) != RD_OK) return NULL;
    S = (sim_t *)calloc(1, sizeof *S);
    if (!S) {
        rd_set_error("out of memory");
        return NULL;
    }
    S->d = (sim_drive *)calloc((size_t)n, sizeof *S->d);
    if (!S->d) {
        free(S);
        rd_set_error("out of memory");
        return NULL;
    }
    S->base.ops = &g_sim_ops;
    S->base.is_sim = 1;
    S->base.sdo_in_rt = 1;
    S->base.expected_wkc = 3 * n;
    S->n_io = sim_n_io(ifname);
    S->power = rd_sim_url_flag(ifname, "power", 0) != 0;
    S->base.n_bus_slaves = S->n_io + n;
    S->n = n;
    S->cycle_ns = (int64_t)opt->cycle_us * 1000;
    S->cycle_s = (double)S->cycle_ns * 1e-9;
    S->n_sub = (int)((opt->cycle_us + 62) / 125);
    if (S->n_sub < 1) S->n_sub = 1;
    S->dt_sub = S->cycle_s / S->n_sub;
    S->noise_scale = rd_sim_url_flag(ifname, "noise", 1) ? 1.0 : 0.0;
    S->opfault_ms = rd_sim_url_flag(ifname, "opfault", 0);
    S->dc = opt->dc_enable && !opt->sim_fast && rd_sim_url_flag(ifname, "dc", 1);
    S->base.has_dc = S->dc;
    S->dc_t0 = rd_now_ns();
    for (i = 0; i < n; i++) drive_init(S, &S->d[i], i);
    if (is_gantry(ifname)) {
        /* Drive 1 is the other end of drive 0's beam: the same motor, screw
         * and load, so equal gains track equally. Its noise stays its own. */
        sim_drive *a = &S->d[0], *b = &S->d[1];
        double j_end;
        S->gantry = 1;
        b->load_ratio = a->load_ratio;
        b->resonance_hz = a->resonance_hz;
        S->carriage_pos = 0.5;
        gantry_derive(S);
        j_end = a->jm + a->jl;
        S->twist_k = (TWO_PI * GANTRY_TWIST_HZ) * (TWO_PI * GANTRY_TWIST_HZ) * j_end / 2.0;
        S->twist_c = GANTRY_TWIST_ZETA * (TWO_PI * GANTRY_TWIST_HZ) * j_end;
        gains_update(S, a);
        gains_update(S, b);
    }
    return &S->base;
}
