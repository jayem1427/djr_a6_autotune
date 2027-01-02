/* SPDX-License-Identifier: GPL-3.0-or-later
 * The cyclic thread: timing, CiA402 state machine, trajectory playback,
 * safety checks and capture. Nothing in this file allocates, takes a
 * blocking lock or calls stdio. */
#include "rd_internal.h"

#include <math.h>
#include <string.h>

#define RESET_LOW_CYCLES 3   /* controlword 0x0000 before the fault-reset edge */
#define RESET_HIGH_CYCLES 40 /* controlword 0x0080 held at most this long */
#define DC_PGAIN 0.01
#define DC_IGAIN 0.00002

/* CiA402 states decoded from the statusword */
enum { ST_NOT_READY, ST_SWITCH_ON_DISABLED, ST_READY, ST_SWITCHED_ON, ST_OP_ENABLED, ST_QUICK_STOP,
       ST_FAULT_REACTION, ST_FAULT };

/* Cycles without a right working counter after which an I/O brake closes. */
#define BRAKE_PD_MISS 3
/* Drives lost this long with a stop latched: drive power outputs off until the bus closes. */
#define POWER_CUT_MS 100

static int cia_state(uint16_t sw)
{
    if ((sw & 0x4F) == 0x08) return ST_FAULT;
    if ((sw & 0x4F) == 0x0F) return ST_FAULT_REACTION;
    if ((sw & 0x4F) == 0x40) return ST_SWITCH_ON_DISABLED;
    if ((sw & 0x6F) == 0x21) return ST_READY;
    if ((sw & 0x6F) == 0x23) return ST_SWITCHED_ON;
    if ((sw & 0x6F) == 0x27) return ST_OP_ENABLED;
    if ((sw & 0x6F) == 0x07) return ST_QUICK_STOP;
    return ST_NOT_READY;
}

/* The motor may carry current: enable requested, operation enabled, quick
 * stop active or fault reaction active. */
static int rt_powered(const rd_slave *s)
{
    int st = cia_state(s->sw);
    return s->want_enable || s->qstop || st == ST_OP_ENABLED || st == ST_QUICK_STOP || st == ST_FAULT_REACTION;
}

/* Takes a drive's enable away in this cycle: called after the CiA402 pass,
 * before the outputs are written, so "enable operation" is not sent again.
 * A fault reset, quick stop or fault controlword in progress is kept. */
static void rt_force_off(rd_slave *s)
{
    s->want_enable = 0;
    /* No brake delay on a forced off: the brake output drops with the drive. */
    s->brake_released = 0;
    s->brake_engaging = 0;
    s->brake_on_cycles = 0;
    if (s->cw == 0x000F || s->cw == 0x0007) s->cw = s->cw_prev = 0x0006;
    s->tracking = (s->cw != 0x000F) && !s->op;
}

/* The other drive of a ganged one. */
static rd_slave *rt_partner(rd_bus *b, const rd_slave *s)
{
    const rd_gang *G = &b->gangs[s->gang];
    return &b->slaves[s == &b->slaves[G->a] ? G->b : G->a];
}

/* ---- stop handling ----------------------------------------------------- */

/* Every drive that is moving starts its decel ramp. The active play (if
 * any) is marked aborted and keeps capturing until the ramps are done. */
static void rt_begin_stop(rd_bus *b, const char *reason)
{
    int i;
    int64_t n100 = 100000000LL / b->cycle_ns; /* cycles in 100 ms */
    if (n100 < 1) n100 = 1;
    for (i = 0; i < b->n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        if (s->mode == RD_MODE_PLAY) {
            double a = s->stop_decel;
            if (!(a > 0.0)) {
                a = fabs(s->vel) / (double)n100;
                if (s->play_a_max > a) a = s->play_a_max;
            }
            if (!(a > 1e-9)) a = fabs(s->vel) + 1.0;
            s->stop_a = a;
            s->mode = RD_MODE_STOP;
        }
    }
    /* A ganged pair stops on one ramp (the leader's), so it stays in step. */
    for (i = 0; i < RD_MAX_GANGS; i++) {
        const rd_gang *G = &b->gangs[i];
        if (G->used && b->slaves[G->a].mode == RD_MODE_STOP && b->slaves[G->b].mode == RD_MODE_STOP)
            b->slaves[G->b].stop_a = b->slaves[G->a].stop_a;
    }
    if (b->play && !b->play->aborted) {
        rd_sb sb;
        b->play->aborted = 1;
        rd_sb_init(&sb, b->play->reason, sizeof b->play->reason);
        rd_sb_str(&sb, reason);
        if (b->play->phase != RD_PH_STOPPING && b->play->phase != RD_PH_POST_ABORT) {
            b->play->phase = RD_PH_STOPPING;
            b->play->phase_i = 0;
        }
    }
}

static void rt_latch(rd_bus *b, int code, const char *reason, int disable_after)
{
    if (disable_after) b->disable_after_stop = 1;
    if (b->stop_latched) return; /* keep the first reason */
    b->stop_latched = 1;
    b->stop_code = code;
    {
        rd_sb sb;
        rd_sb_init(&sb, b->stop_reason, sizeof b->stop_reason);
        rd_sb_str(&sb, reason);
    }
    rt_begin_stop(b, reason);
}

static void slave_error(rd_slave *s, const char *text)
{
    rd_sb sb;
    rd_sb_init(&sb, s->last_error, sizeof s->last_error);
    rd_sb_str(&sb, text);
}

/* ---- inputs ------------------------------------------------------------ */
static void rt_read_inputs(rd_bus *b, rd_slave *s)
{
    const uint8_t *in = s->in;
    const rd_layout *l = &s->lay;
    int32_t pos;
    s->sw = rd_get16(in + l->sw);
    pos = (int32_t)rd_get32(in + l->pos);
    if (l->vel >= 0) {
        s->vel_raw = (int32_t)rd_get32(in + l->vel);
        s->vel_counts_s = (double)s->vel_raw;
    } else if (s->have_inputs) {
        int32_t d = (int32_t)((uint32_t)pos - (uint32_t)s->prev_pos);
        s->vel_counts_s = (double)d * 1e9 / (double)b->cycle_ns;
    } else {
        s->vel_counts_s = 0.0;
    }
    s->tq = l->tq >= 0 ? (int16_t)rd_get16(in + l->tq) : 0;
    s->ferr_raw = l->ferr >= 0 ? (int32_t)rd_get32(in + l->ferr) : 0;
    if (l->di >= 0) {
        if (l->di_bytes == 1) s->di = in[l->di];
        else if (l->di_bytes == 2) s->di = rd_get16(in + l->di);
        else s->di = rd_get32(in + l->di);
    } else {
        s->di = 0;
    }
    s->mode_disp = l->mode_disp >= 0 ? (int)(int8_t)in[l->mode_disp] : -128;
    s->prev_pos = pos;
    s->pos = pos;
    s->have_inputs = 1;
}

/* Limit inputs, every cycle, for this drive. An input may sit on another
 * drive (lim_src): all inputs of this cycle were read before this runs, so a
 * switch wired to the X drive stops Y in the same cycle it would stop X.
 *
 * The filter is an up/down integrator: +1 per cycle the input is active, -1
 * per cycle it is not, clamped to 0..deb. The limit turns on at deb and off
 * again at 0. A contact that chatters still trips after deb net active
 * cycles, a single noise spike never does, and a limit that is on does not
 * drop out on one clean sample. */
static void rt_limits(rd_bus *b, rd_slave *s)
{
    int k, deb = b->opt.limit_debounce_cycles;
    s->limit_neg = 0;
    s->limit_pos = 0;
    for (k = 0; k < s->n_lim; k++) {
        const rd_slave *src = &b->slaves[s->lim_src[k]];
        int level = (int)((src->di >> s->lim[k].bit) & 1u);
        int act = (level == (s->lim[k].active_high ? 1 : 0));
        if (act) {
            if (s->lim_count[k] < deb) s->lim_count[k]++;
        } else if (s->lim_count[k] > 0) {
            s->lim_count[k]--;
        }
        if (s->lim_count[k] >= deb) s->lim_active[k] = 1;
        else if (s->lim_count[k] == 0) s->lim_active[k] = 0;
        if (s->lim_active[k]) {
            if (s->lim[k].side != RD_SIDE_POS) s->limit_neg = 1;
            if (s->lim[k].side != RD_SIDE_NEG) s->limit_pos = 1;
        }
    }
}

/* Is a command step of d counts forbidden by an active limit input?
 * Returns the index of the blocking input or -1. */
static int rt_limit_blocks(const rd_slave *s, double d)
{
    int k;
    if (fabs(d) < 1e-9) return -1;
    for (k = 0; k < s->n_lim; k++) {
        if (!s->lim_active[k]) continue;
        switch (s->lim[k].side) {
        case RD_SIDE_NEG:
            if (d < 0) return k;
            break;
        case RD_SIDE_POS:
            if (d > 0) return k;
            break;
        default: {
            /* "both": only a creep move that started on the switch may run,
             * and only for a bounded distance. */
            int creep = s->lim_at_start[k] && s->creep_step > 0.0 &&
                        fabs(d) <= s->creep_step * (1.0 + 1e-9) &&
                        fabs(s->cmd + d - s->play_start_cmd) <= s->creep_dist;
            if (!creep) return k;
            break;
        }
        }
    }
    return -1;
}

static void limit_reason(char *buf, size_t len, const rd_slave *s, int k)
{
    rd_sb sb;
    rd_sb_init(&sb, buf, len);
    rd_sb_str(&sb, "limit slave ");
    rd_sb_int(&sb, s->position);
    rd_sb_str(&sb, s->lim[k].side == RD_SIDE_NEG ? " neg" : s->lim[k].side == RD_SIDE_POS ? " pos" : " both");
    rd_sb_str(&sb, " (input bit ");
    rd_sb_int(&sb, s->lim[k].bit);
    if (s->lim[k].source != 0) {
        rd_sb_str(&sb, " on slave ");
        rd_sb_int(&sb, (int)s->lim[k].source - 1);
    }
    rd_sb_str(&sb, ")");
}

/* ---- stall ("obstruction") detector ------------------------------------- */

static void rt_stall_reset(rd_slave *s)
{
    s->stall_n = 0;
    s->stall_run = 0;
    s->stall_tracked = 0;
}

static void rt_stall_push(rd_slave *s)
{
    s->stall_cmd[s->stall_i] = s->cmd;
    s->stall_pos[s->stall_i] = s->pos;
    s->stall_tq[s->stall_i] = s->tq;
    s->stall_i = (s->stall_i + 1) % RD_STALL_HIST;
    if (s->stall_n < RD_STALL_HIST) s->stall_n++;
}

/* Displacement of the command (dc) and of the measured position (da) over
 * the last n cycles, and whether the torque looks like an axis pushing
 * against something: one sign over the whole stretch and not falling. An
 * oscillating axis reverses its torque inside the window. Returns 0 when
 * the history is shorter than n. Works on displacements, so it does not
 * depend on the drive's velocity units or on the sign of 0x60F4. */
static int rt_stall_window(const rd_slave *s, int n, double *dc, double *da, int *pushing)
{
    int i0 = (s->stall_i - 1 + RD_STALL_HIST) % RD_STALL_HIST;
    int iw = (i0 - n + RD_STALL_HIST) % RD_STALL_HIST;
    *dc = *da = 0.0;
    *pushing = 1;
    if (s->stall_n <= n) return 0;
    *dc = s->stall_cmd[i0] - s->stall_cmd[iw];
    *da = (double)(int32_t)((uint32_t)s->stall_pos[i0] - (uint32_t)s->stall_pos[iw]);
    if (s->lay.tq >= 0) {
        int pos = 0, neg = 0, now = s->stall_tq[i0], old = s->stall_tq[iw], k;
        for (k = 0; k <= n; k++) {
            int t = s->stall_tq[(i0 - k + RD_STALL_HIST) % RD_STALL_HIST];
            if (t > s->stall_tq_floor) pos = 1;
            if (t < -s->stall_tq_floor) neg = 1;
        }
        if (now < 0) now = -now;
        if (old < 0) old = -old;
        if ((pos && neg) || now <= s->stall_tq_floor || now * 10 < old * 9) *pushing = 0;
    }
    return 1;
}

/* One sample per cycle while a trajectory plays. Updates stall_run (cycles
 * the axis has now been stalled) and stall_tracked. */
static void rt_stall_sample(rd_slave *s, double *dc_out, double *da_out)
{
    double dc, da, adc;
    int pushing;
    rt_stall_push(s);
    if (!rt_stall_window(s, s->stall_w, &dc, &da, &pushing)) {
        s->stall_run = 0;
        *dc_out = *da_out = 0.0;
        return;
    }
    adc = fabs(dc);
    *dc_out = dc;
    *da_out = da;
    if (adc < s->stall_min_move) {
        /* The command is (nearly) at rest: a new stretch of motion starts
         * after this, and the axis has to show again that it follows. */
        s->stall_run = 0;
        s->stall_tracked = 0;
        return;
    }
    if (da * dc > 0.0 && fabs(da) >= 0.5 * adc) s->stall_tracked = 1;
    s->stall_run = (fabs(da) <= 0.25 * adc && pushing) ? s->stall_run + 1 : 0;
}

/* At the moment the following-error trip fires: did the axis stop dead in
 * the last few milliseconds? The full window is too slow for a fast move
 * into a stop, where the trip comes within one window of the contact. */
static int rt_stall_at_trip(const rd_slave *s, double *dc, double *da)
{
    int n = s->stall_w / 4, pushing;
    if (n < 3) n = 3;
    if (!s->stall_tracked) return 0;
    if (s->stall_run >= 3) return rt_stall_window(s, s->stall_w, dc, da, &pushing);
    if (!rt_stall_window(s, n, dc, da, &pushing)) return 0;
    return fabs(*dc) >= s->stall_min_move * (double)n / (double)s->stall_w && fabs(*da) <= 0.25 * fabs(*dc) && pushing;
}

/* After a stop, while the drive holds position: an axis that still sits away
 * from its command, does not close the gap and keeps pushing is held by
 * something. Returns 1 once that has lasted five windows (100 ms). This is
 * what catches a crash that the following-error trip stopped before the
 * detector above could tell. */
static int rt_stuck_after_stop(rd_slave *s, double *gap_out)
{
    double dc, da, gap = s->cmd - (double)s->pos, need;
    int pushing;
    need = s->ferr_trip > 0.0 ? 0.5 * s->ferr_trip : 8.0 * s->stall_min_move;
    if (need < s->stall_min_move) need = s->stall_min_move;
    *gap_out = gap;
    if (fabs(gap) < need) {
        rt_stall_reset(s);
        return 0;
    }
    rt_stall_push(s);
    if (!rt_stall_window(s, s->stall_w, &dc, &da, &pushing)) return 0;
    s->stall_run = (fabs(dc) < 1.0 && fabs(da) <= 0.1 * fabs(gap) && pushing) ? s->stall_run + 1 : 0;
    return s->stall_run >= 5 * s->stall_w;
}

/* Latch the obstruction stop. The blocked drive is disabled straight away:
 * its command is ahead of where the axis can go, and holding it would keep
 * the motor pushing at its torque limit. The other drives ramp down. */
static void rt_obstruction(rd_bus *b, rd_slave *s, double dc, double da, int with_ferr, int after_stop)
{
    char msg[RD_REASON_LEN];
    rd_sb sb;
    rd_sb_init(&sb, msg, sizeof msg);
    rd_sb_str(&sb, "obstruction slave ");
    rd_sb_int(&sb, s->position);
    if (after_stop) {
        rd_sb_str(&sb, ": the axis is held ");
        rd_sb_int(&sb, (int64_t)llrint(dc));
        rd_sb_str(&sb, " counts short of its command after the stop");
    } else {
        rd_sb_str(&sb, ": the axis stopped moving (the command went ");
        rd_sb_int(&sb, (int64_t)llrint(dc));
        rd_sb_str(&sb, " counts while it moved ");
        rd_sb_int(&sb, (int64_t)llrint(da));
    }
    if (s->lay.tq >= 0) {
        rd_sb_str(&sb, ", torque ");
        rd_sb_int(&sb, s->tq);
    }
    if (with_ferr) {
        rd_sb_str(&sb, ", following error ");
        rd_sb_int(&sb, s->ferr);
    }
    if (!after_stop) rd_sb_str(&sb, ")");
    slave_error(s, msg);
    if (b->stop_latched && b->stop_code == RD_STOP_FERR) {
        /* The following-error stop was this crash: say so, also in the
         * capture that is still being written. */
        b->stop_code = RD_STOP_OBSTRUCTION;
        rd_sb_init(&sb, b->stop_reason, sizeof b->stop_reason);
        rd_sb_str(&sb, msg);
        if (b->play && b->play->aborted) {
            rd_sb_init(&sb, b->play->reason, sizeof b->play->reason);
            rd_sb_str(&sb, msg);
        }
    }
    rt_latch(b, RD_STOP_OBSTRUCTION, msg, 0);
    s->mode = RD_MODE_HOLD;
    s->vel = 0.0;
    rt_force_off(s); /* its controlword drops in this cycle */
    rt_stall_reset(s);
    if (s->gang >= 0) rt_force_off(rt_partner(b, s)); /* the other side must not keep pushing the frame */
}

/* ---- CiA402 ------------------------------------------------------------ */
/* A drive fault latches a stop only if something was, or recently was, on
 * or moving: a drive powered (rt_powered), a stop ramp or play running, or
 * any of that in the last ACTIVE_HOLD_NS. The hold covers a fault that shows
 * a few cycles after a drive was switched off (a parameter write cycles the
 * drive off and on). */
#define ACTIVE_HOLD_NS 2000000000LL
static int rt_bus_was_active(const rd_bus *b)
{
    if (b->last_active_cycle < 0) return 0;
    return (b->cycle_count - b->last_active_cycle) * b->cycle_ns <= ACTIVE_HOLD_NS;
}

static void rt_note_activity(rd_bus *b)
{
    int i, active = b->play != NULL;
    for (i = 0; i < b->n_slaves && !active; i++) {
        const rd_slave *s = &b->slaves[i];
        /* rt_powered reads this cycle's statusword: the drive's own quick
         * stop and fault reaction count too. s->op is last cycle's view. */
        if (rt_powered(s) || s->op || s->mode != RD_MODE_HOLD) active = 1;
    }
    if (active) b->last_active_cycle = b->cycle_count;
}


/* The other drive of a gang is asked to be on and can take "enable
 * operation" now: switched on in CSP, or already enabled. */
static int rt_partner_ready(rd_bus *b, const rd_slave *s)
{
    const rd_slave *o = rt_partner(b, s);
    int st = cia_state(o->sw);
    if (!o->want_enable || o->fault || o->qstop || o->reset_cycles > 0) return 0;
    if (st == ST_OP_ENABLED) return 1;
    return st == ST_SWITCHED_ON && (o->lay.mode_disp < 0 || o->mode_disp == 8);
}

static void rt_cia402(rd_bus *b, rd_slave *s)
{
    int st = cia_state(s->sw);
    uint16_t cw;
    char msg[RD_REASON_LEN];
    rd_sb sb;

    s->fault = (s->sw & 0x0008) != 0;
    s->op = (st == ST_OP_ENABLED);

    if (s->fault && !s->fault_prev) {
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "drive fault slave ");
        rd_sb_int(&sb, s->position);
        rd_sb_str(&sb, " (statusword 0x");
        rd_sb_hex(&sb, s->sw, 4);
        rd_sb_str(&sb, ")");
        slave_error(s, msg);
        s->want_enable = 0;
        if (rt_bus_was_active(b)) {
            rt_latch(b, RD_STOP_DRIVE_FAULT, msg, 0);
        } else {
            /* Every drive is off and has been for a while: nothing can move,
             * so this is not a stop. Typical cases: a fault the drive kept
             * from the last master (an A6 keeps a sync alarm, 0x8700, after
             * the bus was stopped), or the short sync alarm some drives show
             * while the bus comes up. The drive stays in fault until a reset
             * (rd_fault_reset, which arming does) and cannot be enabled
             * before that. */
            s->fault_quiet = 1;
        }
    }
    if (!s->fault && s->fault_prev && s->fault_quiet) {
        /* It cleared by itself (or was reset): drop the message it left. */
        if (strncmp(s->last_error, "drive fault slave ", 18) == 0) s->last_error[0] = 0;
        s->fault_quiet = 0;
    }
    s->fault_prev = s->fault;

    if (s->was_op && !s->op && s->want_enable && !s->fault && !s->qstop) {
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "slave ");
        rd_sb_int(&sb, s->position);
        rd_sb_str(&sb, " left operation enabled on its own (statusword 0x");
        rd_sb_hex(&sb, s->sw, 4);
        rd_sb_str(&sb, ")");
        slave_error(s, msg);
        s->want_enable = 0;
        rt_latch(b, RD_STOP_DRIVE_DISABLED, msg, 0);
    }

    if (s->qstop) {
        /* Quick stop until the drive reports it is no longer enabled. */
        cw = 0x0002;
        s->want_enable = 0;
        if (!s->op && st != ST_QUICK_STOP) {
            s->qstop = 0;
            cw = 0x0006;
        }
    } else if (s->reset_cycles > 0) {
        cw = (s->reset_cycles <= RESET_HIGH_CYCLES) ? 0x0080 : 0x0000;
        s->reset_cycles--;
        if (cw == 0x0080 && !s->fault) s->reset_cycles = 0;
    } else if (s->fault || st == ST_FAULT_REACTION) {
        cw = 0x0000;
        s->want_enable = 0;
    } else if (!s->want_enable) {
        cw = 0x0006; /* shutdown: the drive's own 0x605B ramp / brake sequence */
        if (s->brake_io >= 0 && s->op) {
            /* A brake on an I/O output: close it first, keep holding the
             * position until it has closed, then switch off. brake_engaging
             * also runs when the brake closed earlier while the drive kept
             * holding (a latched stop); a forced off clears it. */
            if (s->brake_released) {
                s->brake_released = 0;
                s->brake_on_cycles = 0;
                s->brake_engaging = s->brake_engage_cycles;
            }
            if (s->brake_engaging > 0 && s->cw_prev == 0x000F) {
                s->brake_engaging--;
                cw = 0x000F;
            } else {
                s->brake_engaging = 0;
            }
        } else {
            s->brake_engaging = 0;
        }
    } else {
        switch (st) {
        case ST_SWITCH_ON_DISABLED: cw = 0x0006; break;
        case ST_READY: cw = 0x0007; break;
        case ST_SWITCHED_ON:
            if (s->lay.mode_disp >= 0 && s->mode_disp != 8) {
                cw = 0x0007; /* not in CSP yet: do not enable */
                rd_sb_init(&sb, msg, sizeof msg);
                rd_sb_str(&sb, "drive is not in CSP (0x6061 = ");
                rd_sb_int(&sb, s->mode_disp);
                rd_sb_str(&sb, ")");
                slave_error(s, msg);
            } else if (s->gang >= 0 && !rt_partner_ready(b, s)) {
                cw = 0x0007; /* a ganged pair gets "enable operation" in the same cycle, or not at all */
            } else {
                cw = 0x000F;
            }
            break;
        case ST_OP_ENABLED: cw = 0x000F; break;
        case ST_QUICK_STOP:
            cw = 0x0006;
            s->want_enable = 0;
            slave_error(s, "drive is in quick stop");
            break;
        default: cw = 0x0006; break;
        }
    }

    /* Command handling around enable. While the drive is off the command
     * follows the actual position. On the cycle the core first sends
     * "enable operation" the command is latched to the position read in
     * this cycle, and from then on it is only changed by playback. Feedback
     * is never copied into the command of an enabled drive. */
    s->tracking = (cw != 0x000F) && !s->op;
    if (s->tracking || (cw == 0x000F && s->cw_prev != 0x000F && !s->op)) {
        s->cmd = (double)s->pos;
        s->vel = 0.0;
        if (s->mode != RD_MODE_HOLD) s->mode = RD_MODE_HOLD;
    }
    if (s->op && cw == 0x000F) s->was_op = 1;
    if (!s->op) s->was_op = 0;
    s->cw_prev = cw;
    s->cw = cw;

    /* Brake output: open only after brake_release_ms of operation enabled,
     * asked for, with no quick stop or fault. Anything else closes it. */
    if (s->brake_io >= 0) {
        /* The drive's state must be known: the working counter right this
         * cycle or lost for at most BRAKE_PD_MISS cycles, whatever
         * wkc_error_limit says. When the drives drop off the bus (their
         * contactor fell out) the modules may still be there, and a brake
         * left open would let a vertical axis fall. No stop latched: after a
         * stop the brake stays closed until the stop is cleared. */
        if (s->op && cw == 0x000F && s->want_enable && !s->qstop && !s->fault && b->wkc_ok) {
            /* Release time counts only cycles with fresh inputs, and never
             * while a stop is latched. An open brake stays open through the
             * stop ramp (closing it there drags the axis against it); it
             * closes before the drive switches off, as on any disable. */
            if (!s->brake_released && b->pd_fresh && !b->stop_latched &&
                ++s->brake_on_cycles >= s->brake_release_cycles)
                s->brake_released = 1;
            if (s->brake_released) s->brake_engaging = 0;
        } else {
            if (s->brake_released && s->op && cw == 0x000F && !s->fault)
                s->brake_engaging = s->brake_engage_cycles; /* still holding: a switch-off waits for the brake */
            else if (s->want_enable && s->brake_engaging > 0)
                s->brake_engaging--;
            s->brake_released = 0;
            s->brake_on_cycles = 0;
        }
    }
}

/* Enabled as far as motion is concerned: operation enabled, asked to be, and
 * its brake (if on an I/O output) open. */
static int rt_ready_to_move(const rd_slave *s)
{
    return s->op && s->cw == 0x000F && s->want_enable && (s->brake_io < 0 || s->brake_released);
}

/* ---- I/O modules --------------------------------------------------------- */
void rd_io_write_bits(rd_io *io, uint32_t value)
{
    int k, n = io->out_bits < 32 ? io->out_bits : 32;
    if (!io->out) return;
    for (k = 0; k < n; k++) {
        int b = io->out_bit0 + k;
        uint8_t m = (uint8_t)(1u << (b & 7));
        if (value & (1u << k)) io->out[b >> 3] |= m;
        else io->out[b >> 3] &= (uint8_t)~m;
    }
}

uint32_t rd_io_read_bits(const rd_io *io)
{
    int k, n = io->in_bits < 32 ? io->in_bits : 32;
    uint32_t v = 0;
    if (!io->in) return 0;
    for (k = 0; k < n; k++) {
        int b = io->in_bit0 + k;
        if (io->in[b >> 3] & (1u << (b & 7))) v |= 1u << k;
    }
    return v;
}

static int rt_has_power_outputs(const rd_bus *b)
{
    int k;
    for (k = 0; k < b->n_io; k++)
        if (b->io[k].power_mask) return 1;
    return 0;
}

static void rt_io_outputs(rd_bus *b)
{
    int k, i;
    for (k = 0; k < b->n_io; k++) {
        rd_io *io = &b->io[k];
        uint32_t fixed = io->power_mask | io->brake_mask;
        /* Spare outputs switched from the app are off while a stop is
         * latched; rd_clear_stop clears them, so none comes back on by
         * itself (a spindle enable, a valve). */
        uint32_t user = b->stop_latched ? 0u : (uint32_t)rd_atomic_load(&io->user);
        uint32_t power = b->power_cut ? 0u : io->power_mask;
        uint32_t v = (user & ~fixed) | power;
        for (i = 0; i < b->n_slaves; i++) {
            const rd_slave *s = &b->slaves[i];
            if (s->brake_io == k && s->brake_released) v |= 1u << s->brake_bit;
        }
        rd_io_write_bits(io, v);
        io->out_now = v;
    }
}

/* ---- ganged axes ------------------------------------------------------- */

/* Before the CiA402 pass: a pair asked to be on must both be asked. */
static void rt_gang_sync(rd_bus *b)
{
    int g;
    for (g = 0; g < RD_MAX_GANGS; g++) {
        const rd_gang *G = &b->gangs[g];
        if (G->used && b->slaves[G->a].want_enable != b->slaves[G->b].want_enable)
            b->slaves[G->a].want_enable = b->slaves[G->b].want_enable = 0;
    }
}

static void gang_msg(char *msg, int n, const char *what, const rd_slave *sa, const rd_slave *sb)
{
    rd_sb sb2;
    rd_sb_init(&sb2, msg, (size_t)n);
    rd_sb_str(&sb2, what);
    rd_sb_int(&sb2, sa->position);
    rd_sb_str(&sb2, "/");
    rd_sb_int(&sb2, sb->position);
}

/* Writes text to a drive's last_error, after what is there already (the
 * first cause stays first). */
static void slave_error_add(rd_slave *s, const char *text)
{
    size_t len = strlen(s->last_error);
    rd_sb sb;
    if (len == 0) {
        slave_error(s, text);
        return;
    }
    if (len + 3 >= sizeof s->last_error) return;
    rd_sb_init(&sb, s->last_error + len, sizeof s->last_error - len);
    rd_sb_str(&sb, "; ");
    rd_sb_str(&sb, text);
}

/* Runs after the CiA402 pass, every cycle.
 *  - The two drives of a gang are powered together or not at all: when one
 *    lost its enable request this cycle (fault, left "operation enabled" on
 *    its own), the other loses it in the same cycle.
 *  - Watchdog: one side enabled without the other for 50 ms switches both
 *    off and latches RD_STOP_DRIVE_DISABLED.
 *  - Racking against the reference taken at rd_set_gang / rd_gang_rebase,
 *    every cycle. While either side is powered, |racking| > limit latches
 *    RD_STOP_RACKING (or is recorded when another stop is latched), and both
 *    are switched off once at rest; above 2x the limit at once.
 *  - drop_pending (racking, quick stop): both off after 200 ms at rest. */
static void rt_gangs(rd_bus *b, int in_op)
{
    int g;
    int alone_max = (int)(50000000LL / b->cycle_ns);
    int settle = (int)(200000000LL / b->cycle_ns) + 1;
    char msg[RD_REASON_LEN];
    if (alone_max < 1) alone_max = 1;
    for (g = 0; g < RD_MAX_GANGS; g++) {
        rd_gang *G = &b->gangs[g];
        rd_slave *sa, *sb;
        int on_a, on_b, powered;
        double r;
        if (!G->used) continue;
        sa = &b->slaves[G->a];
        sb = &b->slaves[G->b];
        if (in_op && sa->want_enable != sb->want_enable)
            rt_force_off(sa->want_enable ? sa : sb); /* the one still asked to be on, in this cycle */

        on_a = in_op && sa->op && sa->cw == 0x000F;
        on_b = in_op && sb->op && sb->cw == 0x000F;
        if (on_a != on_b) {
            if (++G->alone_cycles > alone_max) {
                rd_sb sb2;
                rd_sb_init(&sb2, msg, sizeof msg);
                rd_sb_str(&sb2, "slave ");
                rd_sb_int(&sb2, (on_a ? sa : sb)->position);
                rd_sb_str(&sb2, " was enabled without slave ");
                rd_sb_int(&sb2, (on_a ? sb : sa)->position);
                rd_sb_str(&sb2, " (the other drive of its ganged axis) for 50 ms");
                if (!b->stop_latched) {
                    slave_error(sa, msg);
                    slave_error(sb, msg);
                }
                rt_force_off(sa);
                rt_force_off(sb);
                rt_latch(b, RD_STOP_DRIVE_DISABLED, msg, 0);
                G->alone_cycles = 0;
            }
        } else {
            G->alone_cycles = 0;
        }

        powered = in_op && (rt_powered(sa) || rt_powered(sb));
        if (!G->latched && sa->have_inputs && sb->have_inputs && !powered) {
            G->off_a = sa->pos; /* rd_set_gang ran before the first inputs */
            G->off_b = sb->pos;
            G->latched = 1;
            G->peak = 0.0;
        }
        if (!G->latched || !sa->have_inputs || !sb->have_inputs) {
            G->racking = 0.0;
            continue;
        }
        {
            /* wrap-safe 32-bit differences */
            double da = (double)(int32_t)((uint32_t)sa->pos - (uint32_t)G->off_a);
            double db = (double)(int32_t)((uint32_t)sb->pos - (uint32_t)G->off_b);
            r = da - (double)G->sign * db;
        }
        G->racking = r;
        if (!powered) {
            G->over = 0;
            G->drop_pending = 0;
            G->drop_settle = 0;
            continue;
        }
        if (fabs(r) > G->peak) G->peak = fabs(r);
        if (fabs(r) > G->limit) {
            if (!G->over) {
                rd_sb sb2;
                gang_msg(msg, (int)sizeof msg, "racking slave ", sa, sb);
                rd_sb_init(&sb2, msg + strlen(msg), sizeof msg - strlen(msg));
                rd_sb_str(&sb2, ": the two sides are ");
                rd_sb_int(&sb2, (int64_t)llrint(r));
                rd_sb_str(&sb2, " counts apart, limit ");
                rd_sb_int(&sb2, (int64_t)llrint(G->limit));
                if (!b->stop_latched) {
                    slave_error(sa, msg);
                    slave_error(sb, msg);
                } else {
                    slave_error_add(sa, msg);
                    slave_error_add(sb, msg);
                }
                rt_latch(b, RD_STOP_RACKING, msg, 0); /* keeps an earlier stop's code */
                G->over = 1;
            }
            if (!G->drop_pending) G->drop_settle = 0;
            G->drop_pending = 1;
            if (fabs(r) > 2.0 * G->limit) { /* the frame is being twisted: no time to wait for rest */
                rt_force_off(sa);
                rt_force_off(sb);
            }
        }
        if (G->drop_pending) {
            if (sa->mode == RD_MODE_HOLD && sb->mode == RD_MODE_HOLD) {
                if (++G->drop_settle >= settle) {
                    rt_force_off(sa);
                    rt_force_off(sb);
                    G->drop_pending = 0;
                    G->drop_settle = 0;
                }
            } else {
                G->drop_settle = 0;
            }
        }
    }
}

/* One stop-ramp step for a ganged pair: the leader's speed is ramped down
 * once and the follower gets sign times the same step. The step is cut
 * short where either drive would cross its soft limit, so the two never
 * part. */
static void rt_gang_stop_ramp(rd_slave *a, rd_slave *f, int sign)
{
    double v = a->vel, acc = a->stop_a, room = HUGE_VAL, dir, fdir;
    int end = 0;
    if (fabs(v) <= acc) v = 0.0;
    else v -= (v > 0 ? acc : -acc);
    if (v != 0.0) {
        dir = v > 0 ? 1.0 : -1.0;
        fdir = dir * (double)sign;
        if (dir > 0 && a->has_max) room = fmin(room, a->soft_max - a->cmd);
        if (dir < 0 && a->has_min) room = fmin(room, a->cmd - a->soft_min);
        if (fdir > 0 && f->has_max) room = fmin(room, f->soft_max - f->cmd);
        if (fdir < 0 && f->has_min) room = fmin(room, f->cmd - f->soft_min);
        if (room < 0.0) room = 0.0; /* already at or past a limit: do not move on */
        if (fabs(v) >= room) {
            v = dir * room;
            end = 1;
        }
    }
    a->cmd += v;
    f->cmd += (double)sign * v;
    a->vel = v;
    f->vel = (double)sign * v;
    if (v == 0.0 || end) {
        a->vel = f->vel = 0.0;
        a->mode = f->mode = RD_MODE_HOLD;
    }
}

/* ---- playback ---------------------------------------------------------- */
static void rt_play_finish(rd_bus *b)
{
    rd_playrec *p = b->play;
    int i;
    for (i = 0; i < p->n_traj; i++) {
        rd_slave *s = &b->slaves[p->traj_slave[i]];
        if (s->mode == RD_MODE_PLAY) {
            s->mode = RD_MODE_HOLD;
            s->vel = 0.0;
        }
    }
    b->play = NULL;
    rd_atomic_store(&p->state, RD_PLAY_DONE); /* from here the API side owns it */
}

/* One trajectory sample for one drive. Returns 0 if a check stopped it.
 * With commit 0 it only checks: a cycle is checked for every drive before
 * any of them steps, so a refusal on one leaves all of them on the same
 * sample (a ganged pair must not end up one sample apart). */
static int rt_play_sample(rd_bus *b, rd_slave *s, double nw, int commit)
{
    double d = nw - s->cmd;
    char msg[RD_REASON_LEN];
    rd_sb sb;
    int k;

    if (!s->op || s->cw != 0x000F) {
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "slave ");
        rd_sb_int(&sb, s->position);
        rd_sb_str(&sb, " is not enabled during playback");
        rt_latch(b, RD_STOP_DRIVE_DISABLED, msg, 0);
        return 0;
    }
    if ((s->has_min && nw < s->soft_min) || (s->has_max && nw > s->soft_max)) {
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "soft limit slave ");
        rd_sb_int(&sb, s->position);
        rt_latch(b, RD_STOP_SOFT_LIMIT, msg, 0);
        return 0;
    }
    if (s->max_step > 0.0 && fabs(d) > s->max_step + 1.0) {
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "command step too large on slave ");
        rd_sb_int(&sb, s->position);
        rt_latch(b, RD_STOP_INTERNAL, msg, 0);
        return 0;
    }
    k = rt_limit_blocks(s, d);
    if (k >= 0) {
        limit_reason(msg, sizeof msg, s, k);
        slave_error(s, msg);
        rt_latch(b, RD_STOP_LIMIT, msg, 0);
        return 0;
    }
    if (!commit) return 1;
    s->vel = d;
    s->cmd = nw;
    return 1;
}

/* Advances the active play by one cycle. Returns 1 if this cycle belongs
 * to the capture. */
static int rt_play_step(rd_bus *b)
{
    rd_playrec *p = b->play;
    int i;
    for (;;) {
        switch (p->phase) {
        case RD_PH_PRE:
            if (p->phase_i < p->pre_n) {
                p->phase_i++;
                return 1;
            }
            p->phase = RD_PH_RUN;
            p->phase_i = 0;
            break;
        case RD_PH_RUN:
            if (p->phase_i < p->run_n) {
                int64_t k = p->phase_i;
                int pass;
                for (pass = 0; pass < 2 && p->phase == RD_PH_RUN; pass++) { /* check all, then step all */
                    for (i = 0; i < p->n_traj; i++) {
                        rd_slave *s = &b->slaves[p->traj_slave[i]];
                        if (s->mode != RD_MODE_PLAY) continue;
                        if (k < p->len[i]) {
                            double nw = p->traj[i][k];
                            if (p->mirror[i]) /* ganged follower: the leader's motion from its own start */
                                nw = p->mirror_base[i] + (double)p->mirror_sign[i] * (nw - p->traj[i][0]);
                            if (!rt_play_sample(b, s, nw, pass)) break; /* latched: phase is STOPPING now */
                        } else if (pass) {
                            s->vel = 0.0; /* shorter trajectory: hold its last sample */
                        }
                    }
                }
                if (p->phase == RD_PH_RUN) p->phase_i++;
                return 1;
            }
            for (i = 0; i < p->n_traj; i++) {
                rd_slave *s = &b->slaves[p->traj_slave[i]];
                if (s->mode == RD_MODE_PLAY) {
                    s->mode = RD_MODE_HOLD;
                    s->vel = 0.0;
                }
            }
            p->phase = RD_PH_POST;
            p->phase_i = 0;
            break;
        case RD_PH_STOPPING: {
            int moving = 0;
            for (i = 0; i < b->n_slaves; i++)
                if (b->slaves[i].mode == RD_MODE_STOP) moving = 1;
            if (moving) return 1;
            p->phase = RD_PH_POST_ABORT;
            p->phase_i = 0;
            break;
        }
        case RD_PH_POST:
        case RD_PH_POST_ABORT:
        default:
            if (p->phase_i < p->post_n) {
                p->phase_i++;
                return 1;
            }
            rt_play_finish(b);
            return 0;
        }
    }
}

static void rt_stop_ramp(rd_slave *s)
{
    double v = s->vel, a = s->stop_a, nw;
    if (fabs(v) <= a) v = 0.0;
    else v -= (v > 0 ? a : -a);
    nw = s->cmd + v;
    if (s->has_min && v < 0 && nw < s->soft_min) {
        nw = s->cmd < s->soft_min ? s->cmd : s->soft_min;
        v = 0.0;
    }
    if (s->has_max && v > 0 && nw > s->soft_max) {
        nw = s->cmd > s->soft_max ? s->cmd : s->soft_max;
        v = 0.0;
    }
    s->vel = (v == 0.0) ? 0.0 : nw - s->cmd;
    s->cmd = nw;
    if (v == 0.0) s->mode = RD_MODE_HOLD;
}

static void rt_capture_row(rd_bus *b)
{
    rd_playrec *p = b->play;
    int64_t r = rd_atomic_load(&p->rows);
    int i;
    if (r >= p->capacity) {
        /* Only possible when a stop ramp outlasts the margin: end the capture
         * here, the ramps carry on without it. */
        rt_play_finish(b);
        return;
    }
    for (i = 0; i < p->n_cap; i++) {
        const rd_slave *s = &b->slaves[p->cap_slave[i]];
        p->c_cmd[i][r] = s->cmd;
        p->c_pos[i][r] = s->pos;
        p->c_vel[i][r] = (float)s->vel_counts_s;
        p->c_tq[i][r] = s->tq;
        p->c_ferr[i][r] = s->ferr;
        p->c_di[i][r] = s->di;
    }
    if (r == 0) p->first_cycle = b->cycle_count;
    p->last_cycle = b->cycle_count;
    rd_atomic_store(&p->rows, r + 1);
}

/* ---- commands ---------------------------------------------------------- */
static void cmd_fail(rd_cmd *c, int code, const char *a, int64_t n, const char *z)
{
    rd_sb sb;
    c->result = code;
    rd_sb_init(&sb, c->err, sizeof c->err);
    rd_sb_str(&sb, a);
    if (n >= 0) rd_sb_int(&sb, n);
    if (z) rd_sb_str(&sb, z);
}

static int any_busy(const rd_bus *b)
{
    int i;
    for (i = 0; i < b->n_slaves; i++)
        if (b->slaves[i].mode != RD_MODE_HOLD) return 1;
    return 0;
}

static void rt_play_start(rd_bus *b, rd_cmd *c)
{
    rd_playrec *p = c->play;
    int i, k;
    if (b->play) {
        cmd_fail(c, RD_ERR_STATE, "another move or capture is running", -1, NULL);
        return;
    }
    if (p->n_traj > 0) {
        if (b->stop_latched) {
            cmd_fail(c, RD_ERR_STOPPED, "stop latched: ", -1, b->stop_reason);
            return;
        }
        if (!rd_atomic_load(&b->in_op) || !b->wkc_ok) {
            cmd_fail(c, RD_ERR_IO, "bus is not operational", -1, NULL);
            return;
        }
        if (any_busy(b)) {
            cmd_fail(c, RD_ERR_STATE, "a drive is still moving", -1, NULL);
            return;
        }
    }
    /* Ganged axes, against the RT thread's own table: a follower only ever
     * moves as the mirror of its leader, and a leader never without it. */
    for (i = 0; i < p->n_traj; i++) {
        const rd_slave *s = &b->slaves[p->traj_slave[i]];
        const rd_gang *G = s->gang >= 0 ? &b->gangs[s->gang] : NULL;
        if (p->mirror[i]) {
            int li = p->mirror[i] - 1;
            if (!G || s->gang_leader || li < 0 || li >= p->n_traj || p->mirror[li] ||
                p->traj_slave[li] != G->a || p->mirror_sign[i] != G->sign || p->len[i] != p->len[li]) {
                cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position, ": the ganged axis changed, try again");
                return;
            }
        } else if (G && !s->gang_leader) {
            cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position,
                     " is the second drive of a ganged axis: play its leader");
            return;
        } else if (G) {
            int have = 0;
            for (k = 0; k < p->n_traj; k++)
                if (p->mirror[k] == i + 1 && p->traj_slave[k] == G->b) have = 1;
            if (!have) {
                cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position, ": the ganged axis changed, try again");
                return;
            }
        }
    }
    for (i = 0; i < p->n_traj; i++) {
        const rd_slave *s = &b->slaves[p->traj_slave[i]];
        double first = p->traj[i][0];
        if (!s->op || s->cw != 0x000F) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is not enabled");
            return;
        }
        if (!rt_ready_to_move(s)) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, ": brake not released yet");
            return;
        }
        if (p->mirror[i]) {
            /* Starts from where it is; the whole mirrored range must be inside
             * its own soft limits. */
            double e0 = s->cmd + (double)p->mirror_sign[i] * (p->t_min[i] - first);
            double e1 = s->cmd + (double)p->mirror_sign[i] * (p->t_max[i] - first);
            double lo = e0 < e1 ? e0 : e1, hi = e0 < e1 ? e1 : e0;
            if ((s->has_min && lo < s->soft_min) || (s->has_max && hi > s->soft_max)) {
                cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position,
                         " (second drive of a ganged axis): the move leaves its soft limits");
                return;
            }
            p->mirror_base[i] = s->cmd;
            continue;
        }
        if (fabs(first - s->cmd) > 1.0 + 1e-6) {
            cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position,
                     ": first trajectory sample is more than 1 count from the current command");
            return;
        }
    }
    /* Limit inputs: the first real step must be allowed. */
    for (i = 0; i < p->n_traj; i++) {
        rd_slave *s = &b->slaves[p->traj_slave[i]];
        double d = 0.0, prev = s->cmd;
        int64_t j;
        for (k = 0; k < s->n_lim; k++) s->lim_at_start[k] = s->lim_active[k];
        s->play_start_cmd = s->cmd;
        if (p->mirror[i]) prev = p->traj[i][0];
        for (j = 0; j < p->len[i] && j < 4096; j++) {
            d = p->traj[i][j] - prev;
            if (fabs(d) >= 1e-9) break;
            prev = p->traj[i][j];
        }
        if (p->mirror[i]) d *= (double)p->mirror_sign[i];
        k = rt_limit_blocks(s, d);
        if (k < 0) {
            /* On a both-sided input the whole move must be a creep move, not
             * just its first step: refuse now instead of tripping mid-move. */
            int m;
            for (m = 0; m < s->n_lim; m++) {
                if (s->lim_active[m] && s->lim[m].side == RD_SIDE_BOTH &&
                    p->v_max[i] > s->creep_step * (1.0 + 1e-9)) {
                    k = m;
                    break;
                }
            }
        }
        if (k >= 0) {
            limit_reason(c->err, sizeof c->err, s, k);
            c->result = RD_ERR_REFUSED;
            return;
        }
    }
    for (i = 0; i < p->n_traj; i++) {
        rd_slave *s = &b->slaves[p->traj_slave[i]];
        s->mode = RD_MODE_PLAY;
        s->vel = 0.0;
        s->play_a_max = p->a_max[i];
        rt_stall_reset(s);
    }
    p->phase = RD_PH_PRE;
    p->phase_i = 0;
    p->aborted = 0;
    p->first_cycle = p->last_cycle = b->cycle_count;
    rd_atomic_store(&p->rows, 0);
    rd_atomic_store(&p->state, RD_PLAY_ACTIVE);
    b->play = p;
    c->result = RD_OK;
}

static void rt_handle_cmd(rd_bus *b, rd_cmd *c)
{
    rd_slave *s = NULL;
    int k;
    c->result = RD_OK;
    c->err[0] = 0;
    if (c->type != RD_CMD_TRANSPORT && c->type != RD_CMD_STOP_ALL && c->type != RD_CMD_CLEAR_STOP &&
        c->type != RD_CMD_RESET_STATS &&
        c->type != RD_CMD_PLAY_START && c->type != RD_CMD_PLAY_ABORT) {
        if (c->slave < 0 || c->slave >= b->n_slaves) {
            cmd_fail(c, RD_ERR_ARG, "unknown slave", -1, NULL);
            return;
        }
        s = &b->slaves[c->slave];
    }
    switch (c->type) {
    case RD_CMD_ENABLE:
        if (b->opt.no_enable) {
            cmd_fail(c, RD_ERR_REFUSED, "this bus was opened as a bus check: drives cannot be enabled", -1, NULL);
        } else if (!rd_atomic_load(&b->in_op) || !b->wkc_ok) {
            cmd_fail(c, RD_ERR_IO, "bus is not operational", -1, NULL);
        } else if (b->stop_latched) {
            cmd_fail(c, RD_ERR_STOPPED, "stop latched: ", -1, b->stop_reason);
        } else if (s->fault) {
            cmd_fail(c, RD_ERR_FAULT, "slave ", s->position, " is in fault: reset it first");
        } else if (s->gang >= 0 && !s->gang_leader) {
            cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position,
                     " is the second drive of a ganged axis: enable its leader, both come up together");
        } else if (s->gang >= 0 && b->slaves[b->gangs[s->gang].b].fault) {
            cmd_fail(c, RD_ERR_FAULT, "slave ", b->slaves[b->gangs[s->gang].b].position,
                     " (second drive of the ganged axis) is in fault: reset it first");
        } else if (s->gang >= 0 && !b->gangs[s->gang].latched) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position,
                     ": no racking reference yet (no position from both drives), try again");
        } else if (s->gang >= 0 && fabs(b->gangs[s->gang].racking) > b->gangs[s->gang].limit) {
            const rd_gang *G = &b->gangs[s->gang];
            rd_sb sb;
            gang_msg(c->err, (int)sizeof c->err, "ganged axis ", s, &b->slaves[G->b]);
            rd_sb_init(&sb, c->err + strlen(c->err), sizeof c->err - strlen(c->err));
            rd_sb_str(&sb, " is racked: the two sides are ");
            rd_sb_int(&sb, (int64_t)llrint(G->racking));
            rd_sb_str(&sb, " counts apart, limit ");
            rd_sb_int(&sb, (int64_t)llrint(G->limit));
            rd_sb_str(&sb, ". Square the axis, then rd_gang_rebase");
            c->result = RD_ERR_REFUSED;
        } else {
            s->last_error[0] = 0;
            s->want_enable = 1;
            if (s->gang >= 0) {
                rd_gang *G = &b->gangs[s->gang];
                rd_slave *o = &b->slaves[G->b];
                o->last_error[0] = 0;
                o->want_enable = 1;
                G->peak = 0.0;
                G->over = 0;
                G->drop_pending = 0;
                G->drop_settle = 0;
                G->alone_cycles = 0;
            }
        }
        break;
    case RD_CMD_DISABLE: {
        rd_slave *o = NULL;
        if (s->gang >= 0) o = &b->slaves[s->gang_leader ? b->gangs[s->gang].b : b->gangs[s->gang].a];
        if (s->mode != RD_MODE_HOLD || (o && o->mode != RD_MODE_HOLD)) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is moving: stop first");
        } else {
            s->want_enable = 0;
            if (o) o->want_enable = 0; /* a ganged pair goes off in the same cycle */
        }
        break;
    }
    case RD_CMD_FAULT_RESET:
        if (s->op || s->mode != RD_MODE_HOLD) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is enabled: disable it first");
        } else {
            s->want_enable = 0;
            s->last_error[0] = 0;
            s->fault_quiet = 0;
            if (s->fault) s->reset_cycles = RESET_LOW_CYCLES + RESET_HIGH_CYCLES;
        }
        break;
    case RD_CMD_QUICK_STOP: {
        char msg[RD_REASON_LEN];
        rd_sb sb;
        rd_sb_init(&sb, msg, sizeof msg);
        rd_sb_str(&sb, "quick stop slave ");
        rd_sb_int(&sb, s->position);
        if (s->gang >= 0) {
            /* Not the drives' own quick stop: each would brake on its own ramp
             * and rack the frame. Both ramp down on the core's common ramp,
             * hold 200 ms, then go off together (rt_gangs). */
            rd_gang *G = &b->gangs[s->gang];
            rd_slave *sa = &b->slaves[G->a], *sb2 = &b->slaves[G->b];
            rt_latch(b, RD_STOP_USER, msg, 0);
            if (!sa->op && !sb2->op) {
                sa->want_enable = sb2->want_enable = 0; /* not up yet: nothing to ramp */
            } else {
                if (!G->drop_pending) G->drop_settle = 0;
                G->drop_pending = 1;
            }
            break;
        }
        s->qstop = 1;
        s->want_enable = 0;
        s->mode = RD_MODE_HOLD; /* the drive brakes on its own; the command follows once it is off */
        s->vel = 0.0;
        rt_latch(b, RD_STOP_USER, msg, 0);
        break;
    }
    case RD_CMD_SET_GANG: {
        rd_slave *f;
        rd_gang *G;
        if (c->i[0] < 0 || c->i[0] >= b->n_slaves || c->i[0] == c->slave || c->i[2] < 0 || c->i[2] >= RD_MAX_GANGS ||
            b->gangs[c->i[2]].used) {
            cmd_fail(c, RD_ERR_ARG, "bad gang", -1, NULL);
            break;
        }
        f = &b->slaves[c->i[0]];
        if (s->gang >= 0 || f->gang >= 0) {
            cmd_fail(c, RD_ERR_STATE, "slave ", (s->gang >= 0 ? s : f)->position, " is already part of a ganged axis");
        } else if (s->op || f->op || s->want_enable || f->want_enable || s->mode != RD_MODE_HOLD ||
                   f->mode != RD_MODE_HOLD) {
            cmd_fail(c, RD_ERR_STATE, "slave ", (s->op || s->want_enable || s->mode != RD_MODE_HOLD ? s : f)->position,
                     " is enabled: disable both drives before ganging them");
        } else {
            G = &b->gangs[c->i[2]];
            memset(G, 0, sizeof *G);
            G->a = c->slave;
            G->b = c->i[0];
            G->sign = c->i[1] < 0 ? -1 : 1;
            G->limit = c->d[0];
            if (s->have_inputs && f->have_inputs) { /* the racking reference: where both are now */
                G->off_a = s->pos;
                G->off_b = f->pos;
                G->latched = 1;
            }
            G->used = 1;
            s->gang = f->gang = c->i[2];
            s->gang_leader = 1;
            f->gang_leader = 0;
        }
        break;
    }
    case RD_CMD_CLEAR_GANG: {
        rd_gang *G;
        rd_slave *f;
        if (s->gang < 0 || !s->gang_leader || s->gang != c->i[2]) {
            cmd_fail(c, RD_ERR_ARG, "slave ", s->position, " does not lead a ganged axis");
            break;
        }
        G = &b->gangs[s->gang];
        f = &b->slaves[G->b];
        if (s->op || f->op || s->want_enable || f->want_enable || s->mode != RD_MODE_HOLD || f->mode != RD_MODE_HOLD) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, ": disable the ganged axis before splitting it");
        } else {
            G->used = 0;
            s->gang = f->gang = -1;
            s->gang_leader = f->gang_leader = 0;
        }
        break;
    }
    case RD_CMD_SET_RACKING: {
        rd_gang *G;
        if (s->gang < 0 || !s->gang_leader || s->gang != c->i[2]) {
            cmd_fail(c, RD_ERR_ARG, "slave ", s->position, " does not lead a ganged axis");
            break;
        }
        G = &b->gangs[s->gang];
        if (!(c->d[0] > 0.0) || c->d[0] > RD_MAX_RACKING_COUNTS)
            cmd_fail(c, RD_ERR_ARG, "racking limit out of range", -1, NULL);
        else if (s->mode != RD_MODE_HOLD || b->slaves[G->b].mode != RD_MODE_HOLD)
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is moving");
        else if (c->d[0] > G->limit && b->stop_latched && b->stop_code == RD_STOP_RACKING)
            cmd_fail(c, RD_ERR_REFUSED, "slave ", s->position,
                     ": a racking stop is latched, the limit cannot be loosened until it is cleared");
        else G->limit = c->d[0];
        break;
    }
    case RD_CMD_GANG_REBASE: {
        rd_gang *G;
        rd_slave *f;
        if (s->gang < 0 || !s->gang_leader || s->gang != c->i[2]) {
            cmd_fail(c, RD_ERR_ARG, "slave ", s->position, " does not lead a ganged axis");
            break;
        }
        G = &b->gangs[s->gang];
        f = &b->slaves[G->b];
        if (rt_powered(s) || rt_powered(f) || s->op || f->op || s->mode != RD_MODE_HOLD || f->mode != RD_MODE_HOLD) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, ": disable the ganged axis before rebasing it");
        } else if (!s->have_inputs || !f->have_inputs) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, ": no position from both drives yet");
        } else {
            G->off_a = s->pos;
            G->off_b = f->pos;
            G->latched = 1;
            G->racking = 0.0;
            G->peak = 0.0;
            G->over = 0;
        }
        break;
    }
    case RD_CMD_STOP_ALL:
        rt_latch(b, RD_STOP_USER, c->text[0] ? c->text : "user", 0);
        break;
    case RD_CMD_CLEAR_STOP:
        if (any_busy(b)) {
            cmd_fail(c, RD_ERR_STATE, "still stopping", -1, NULL);
        } else if (b->power_cut) {
            cmd_fail(c, RD_ERR_STATE, "drive power is off after the drives were lost: disconnect and connect again", -1, NULL);
        } else if (rd_atomic_load(&b->in_op) && !b->wkc_ok) {
            cmd_fail(c, RD_ERR_IO, "bus is not operational", -1, NULL);
        } else {
            b->stop_latched = 0;
            b->stop_code = RD_STOP_NONE;
            b->stop_reason[0] = 0;
            b->disable_after_stop = 0;
        }
        break;
    case RD_CMD_SET_SOFT:
        if (s->mode != RD_MODE_HOLD) {
            cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is moving");
        } else {
            s->has_min = c->i[0];
            s->soft_min = c->d[0];
            s->has_max = c->i[1];
            s->soft_max = c->d[1];
        }
        break;
    case RD_CMD_SET_LIMITS:
        s->n_lim = c->i[0];
        for (k = 0; k < s->n_lim; k++) {
            s->lim[k] = c->limits[k];
            s->lim_src[k] = c->limit_src[k];
            s->lim_count[k] = 0;
            s->lim_active[k] = 0;
            s->lim_at_start[k] = 0;
        }
        break;
    case RD_CMD_SET_FERR: s->ferr_trip = c->d[0]; break;
    case RD_CMD_SET_MAX_STEP:
        if (s->mode != RD_MODE_HOLD) cmd_fail(c, RD_ERR_STATE, "slave ", s->position, " is moving");
        else s->max_step = c->d[0];
        break;
    case RD_CMD_SET_DECEL: s->stop_decel = c->d[0]; break;
    case RD_CMD_SET_CREEP:
        s->creep_step = c->d[0];
        s->creep_dist = c->d[1];
        break;
    case RD_CMD_SET_STALL:
        if (c->i[0] > 0) s->stall_w = c->i[0];
        if (c->i[1] > 0) s->stall_hold = c->i[1];
        s->stall_min_move = c->d[0];
        rt_stall_reset(s);
        break;
    case RD_CMD_PLAY_START: rt_play_start(b, c); break;
    case RD_CMD_PLAY_ABORT:
        if (b->play && b->play == c->play) {
            if (b->play->n_traj == 0) {
                b->play->aborted = 1;
                {
                    rd_sb sb;
                    rd_sb_init(&sb, b->play->reason, sizeof b->play->reason);
                    rd_sb_str(&sb, c->text[0] ? c->text : "user");
                }
                rt_play_finish(b);
            } else {
                rt_begin_stop(b, c->text[0] ? c->text : "user");
            }
        }
        break;
    case RD_CMD_RESET_STATS:
        memset(b->jb, 0, sizeof b->jb);
        b->jb_i = 0;
        b->jitter_max_ever_us = 0.0;
        b->overruns = 0;
        b->wkc_errors = 0;
        break;
    case RD_CMD_TRANSPORT:
        if (b->tr->ops->rt_cmd) b->tr->ops->rt_cmd(b->tr, c);
        else cmd_fail(c, RD_ERR_UNSUPPORTED, "simulator only", -1, NULL);
        break;
    default: cmd_fail(c, RD_ERR_ARG, "unknown command", -1, NULL); break;
    }
}

/* ---- snapshot ---------------------------------------------------------- */
static void rt_publish(rd_bus *b, int64_t now)
{
    rd_bus_snapshot *o;
    int i, k;
    double mx = 0, ss = 0, ex = 0, dcx = 0;
    int64_t n = 0;
    if (!rd_mutex_trylock(&b->snap_mutex)) return; /* a reader is copying: next cycle */
    o = &b->snap;
    o->open = 1;
    o->in_op = rd_atomic_load(&b->in_op) ? 1 : 0;
    o->sim = b->tr->is_sim;
    o->cycle_us = (int32_t)(b->cycle_ns / 1000);
    o->cycle_count = b->cycle_count;
    o->wkc_ok = b->wkc_ok;
    o->wkc = b->wkc;
    o->wkc_expected = b->tr->expected_wkc;
    o->rt_scheduled = b->rt_scheduled;
    o->memory_locked = b->memory_locked;
    o->dc_active = b->dc_valid;
    o->wkc_errors = b->wkc_errors;
    o->overruns = b->overruns;
    for (k = 0; k < RD_JITTER_BLOCKS; k++) {
        if (b->jb[k].max_us > mx) mx = b->jb[k].max_us;
        if (b->jb[k].exec_max_us > ex) ex = b->jb[k].exec_max_us;
        if (b->jb[k].dc_max_ns > dcx) dcx = b->jb[k].dc_max_ns;
        ss += b->jb[k].sumsq;
        n += b->jb[k].n;
    }
    o->jitter_us_max = mx;
    o->jitter_us_rms = n > 0 ? sqrt(ss / (double)n) : 0.0;
    o->jitter_us_max_ever = b->jitter_max_ever_us;
    o->exec_us_max = ex;
    o->dc_error_ns = b->dc_error_ns;
    o->dc_error_ns_max = dcx;
    o->no_enable = b->opt.no_enable ? 1 : 0;
    o->limit_debounce_cycles = b->opt.limit_debounce_cycles;
    o->stop_latched = b->stop_latched;
    o->stop_code = b->stop_code;
    o->play_active = b->play != NULL;
    o->n_axes = b->n_slaves;
    o->heartbeat_age_ms = (now - rd_atomic_load(&b->last_hb_ns)) / 1000000;
    memcpy(o->stop_reason, b->stop_reason, sizeof o->stop_reason);
    memcpy(o->rt_note, b->rt_note, sizeof o->rt_note);
    for (i = 0; i < b->n_slaves; i++) {
        const rd_slave *s = &b->slaves[i];
        rd_axis_snapshot *a = &o->axes[i];
        a->position = s->position;
        /* The drive's last known state, also while frames are lost: the
         * service must not take a drive that may still be on for an off one
         * (a short glitch, STOP during the outage). */
        a->enabled = rt_ready_to_move(s);
        a->brake_released = s->brake_released;
        a->fault = s->fault;
        a->busy = s->mode != RD_MODE_HOLD;
        a->tracking = s->tracking;
        a->limit_neg = s->limit_neg;
        a->limit_pos = s->limit_pos;
        a->modes_display = s->mode_disp;
        a->statusword = s->sw;
        a->controlword = s->cw;
        a->di_word = s->di;
        a->pos_counts = s->pos;
        a->torque_raw = s->tq;
        a->ferr_counts = s->ferr;
        a->cmd_counts = s->cmd;
        a->vel_counts_s = s->vel_counts_s;
        memcpy(a->last_error, s->last_error, sizeof a->last_error);
    }
    o->n_io = b->n_io;
    for (i = 0; i < b->n_io; i++) {
        const rd_io *io = &b->io[i];
        rd_io_status *st = &o->io[i];
        st->position = io->position;
        st->out_bits = io->out_bits;
        st->in_bits = io->in_bits;
        st->outputs = io->out_now;
        st->inputs = io->in_now;
        st->power_mask = io->power_mask;
        st->brake_mask = io->brake_mask;
        st->user_mask = (uint32_t)rd_atomic_load(&io->user);
    }
    memcpy(b->gang_snap, b->gangs, sizeof b->gang_snap);
    rd_mutex_unlock(&b->snap_mutex);
}

/* ---- one cycle --------------------------------------------------------- */
static void rt_cycle(rd_bus *b, int64_t now)
{
    rd_transport *tr = b->tr;
    int in_op = rd_atomic_load(&b->in_op) != 0;
    int wkc = 0, frame, i, consume = 0, moving;
    int64_t seq;
    char msg[RD_REASON_LEN];
    rd_sb sb;

    b->cycle_count++;

    /* 1. inputs of the frame sent last cycle */
    frame = tr->ops->rx(tr, &wkc);
    b->wkc = wkc;
    if (frame) rd_atomic_add(&b->good_cycles, 1);
    else rd_atomic_store(&b->good_cycles, 0);
    b->pd_fresh = in_op && frame && wkc == tr->expected_wkc;
    if (in_op) {
        if (frame && wkc == tr->expected_wkc) {
            b->wkc_ok = 1;
            b->wkc_bad_run = 0;
        } else {
            b->wkc_errors++;
            b->wkc_bad_run++;
            /* With a brake on an I/O output, lost drives must close it
             * within BRAKE_PD_MISS cycles: the comms stop latches by then. */
            if (b->wkc_bad_run >= b->opt.wkc_error_limit ||
                (b->has_io_brake && b->wkc_bad_run >= BRAKE_PD_MISS)) {
                if (b->wkc_ok) rd_atomic_store(&b->diag_request, 1);
                b->wkc_ok = 0;
                rd_sb_init(&sb, msg, sizeof msg);
                rd_sb_str(&sb, "EtherCAT working counter lost (got ");
                rd_sb_int(&sb, frame ? wkc : -1);
                rd_sb_str(&sb, ", expected ");
                rd_sb_int(&sb, tr->expected_wkc);
                rd_sb_str(&sb, ")");
                rt_latch(b, RD_STOP_COMMS, msg, 0);
            }
            /* Drives still gone POWER_CUT_MS after a stop latched: their
             * power outputs go off for good (see power_cut). */
            if (b->stop_latched && !b->power_cut && rt_has_power_outputs(b) &&
                (int64_t)b->wkc_bad_run * b->cycle_ns >= (int64_t)POWER_CUT_MS * 1000000)
                b->power_cut = 1;
        }
    } else {
        b->wkc_ok = frame ? 1 : 0;
    }
    if (frame && (!in_op || wkc == tr->expected_wkc)) {
        for (i = 0; i < b->n_slaves; i++) rt_read_inputs(b, &b->slaves[i]);
        for (i = 0; i < b->n_io; i++) b->io[i].in_now = rd_io_read_bits(&b->io[i]);
    }

    /* 2. host loop follows the reference clock (never the other way round) */
    if (b->opt.dc_enable && tr->has_dc && tr->ops->dc_time) {
        int64_t t;
        if (frame && tr->ops->dc_time(tr, &t)) {
            int64_t delta = t % b->cycle_ns;
            double lim = (double)b->cycle_ns / 50.0 / DC_IGAIN;
            double toff, cap = (double)b->cycle_ns / 20.0;
            if (delta < 0) delta += b->cycle_ns;
            if (delta > b->cycle_ns / 2) delta -= b->cycle_ns;
            b->dc_error_ns = (double)(-delta);
            b->dc_integral += b->dc_error_ns;
            if (b->dc_integral > lim) b->dc_integral = lim;
            if (b->dc_integral < -lim) b->dc_integral = -lim;
            toff = b->dc_error_ns * DC_PGAIN + b->dc_integral * DC_IGAIN;
            if (toff > cap) toff = cap;
            if (toff < -cap) toff = -cap;
            b->dc_toff_ns = (int64_t)toff;
            b->dc_valid = 1;
            rd_atomic_store(&b->dc_err_ns, delta < 0 ? -delta : delta);
            rd_atomic_add(&b->dc_samples, 1);
        }
    }

    /* 3. one command from the API side */
    seq = rd_atomic_load(&b->cmd_seq);
    if (seq != rd_atomic_load(&b->ack_seq)) {
        rt_handle_cmd(b, &b->cmd);
        rd_atomic_store(&b->ack_seq, seq);
    }

    /* 4. limit inputs, heartbeat, drive state */
    for (i = 0; i < b->n_slaves; i++) rt_limits(b, &b->slaves[i]);
    if (in_op) {
        int powered = 0;
        for (i = 0; i < b->n_slaves; i++)
            if (b->slaves[i].want_enable || b->slaves[i].op) powered = 1;
        if (powered && now - rd_atomic_load(&b->last_hb_ns) > (int64_t)b->opt.heartbeat_timeout_ms * 1000000LL &&
            now > rd_atomic_load(&b->sdo_grace_ns))
            rt_latch(b, RD_STOP_HEARTBEAT, "host heartbeat lost", 1);
        if (b->opt.no_enable)
            for (i = 0; i < b->n_slaves; i++) b->slaves[i].want_enable = 0;
        rt_gang_sync(b);
        rt_note_activity(b);
        for (i = 0; i < b->n_slaves; i++) rt_cia402(b, &b->slaves[i]);
    } else {
        for (i = 0; i < b->n_slaves; i++) {
            rd_slave *s = &b->slaves[i];
            s->cw = s->cw_prev = 0x0000;
            s->tracking = 1;
            s->cmd = (double)s->pos;
            s->vel = 0.0;
            s->op = 0;
            s->brake_released = 0;
            s->brake_on_cycles = 0;
            s->brake_engaging = 0;
        }
    }
    rt_gangs(b, in_op);

    /* 5. motion */
    if (b->play) consume = rt_play_step(b);
    moving = 0;
    {
        unsigned char ramped[RD_MAX_SLAVES];
        memset(ramped, 0, sizeof ramped);
        for (i = 0; i < RD_MAX_GANGS; i++) {
            const rd_gang *G = &b->gangs[i];
            if (G->used && b->slaves[G->a].mode == RD_MODE_STOP && b->slaves[G->b].mode == RD_MODE_STOP) {
                rt_gang_stop_ramp(&b->slaves[G->a], &b->slaves[G->b], G->sign);
                ramped[G->a] = ramped[G->b] = 1;
            }
        }
        for (i = 0; i < b->n_slaves; i++)
            if (b->slaves[i].mode == RD_MODE_STOP && !ramped[i]) rt_stop_ramp(&b->slaves[i]);
    }
    for (i = 0; i < b->n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        if (s->mode != RD_MODE_HOLD) moving = 1;
        else s->vel = 0.0;
    }
    if (b->disable_after_stop && !moving) {
        /* Hold position for 200 ms first, so the motor (which lags the
         * command) is at rest when the power stage switches off. */
        if (++b->disable_settle >= (int)(200000000LL / b->cycle_ns) + 1) {
            for (i = 0; i < b->n_slaves; i++) b->slaves[i].want_enable = 0;
            b->disable_after_stop = 0;
            b->disable_settle = 0;
        }
    } else {
        b->disable_settle = 0;
    }

    /* 6. following error (drive value if mapped, else delayed command - position) */
    for (i = 0; i < b->n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        if (s->lay.ferr >= 0) {
            s->ferr = s->ferr_raw;
        } else if (s->tracking) {
            s->ferr = 0;
        } else {
            double e = s->cmd_hist[b->opt.ferr_delay_cycles > 0 ? b->opt.ferr_delay_cycles - 1 : 0] - (double)s->pos;
            if (b->opt.ferr_delay_cycles == 0) e = s->cmd - (double)s->pos;
            if (e > 2147483647.0) e = 2147483647.0;
            if (e < -2147483647.0) e = -2147483647.0;
            s->ferr = (int32_t)lrint(e);
        }
        if (in_op && s->op && s->cw == 0x000F && s->stall_min_move > 0.0) {
            double dc = 0.0, da = 0.0;
            int over = s->ferr_trip > 0.0 && fabs((double)s->ferr) > s->ferr_trip;
            if (s->mode == RD_MODE_PLAY) {
                rt_stall_sample(s, &dc, &da);
                /* Stalled for the hold time, or stopped dead at the moment
                 * the following-error trip fires: a blocked axis, not a
                 * tuning result. */
                if ((s->stall_tracked && s->stall_run >= s->stall_hold) || (over && rt_stall_at_trip(s, &dc, &da))) {
                    rt_obstruction(b, s, dc, da, over, 0);
                    continue;
                }
            } else if (s->mode == RD_MODE_HOLD && b->stop_latched && b->stop_code != RD_STOP_OBSTRUCTION &&
                       b->stop_code != RD_STOP_HEARTBEAT) {
                if (rt_stuck_after_stop(s, &dc)) {
                    rt_obstruction(b, s, dc, 0.0, 0, 1);
                    continue;
                }
            } else if (s->stall_n) {
                rt_stall_reset(s);
            }
        } else if (s->stall_n) {
            rt_stall_reset(s);
        }
        if (in_op && s->op && s->cw == 0x000F && s->ferr_trip > 0.0 && fabs((double)s->ferr) > s->ferr_trip) {
            rd_sb_init(&sb, msg, sizeof msg);
            rd_sb_str(&sb, "following error slave ");
            rd_sb_int(&sb, s->position);
            rd_sb_str(&sb, " (");
            rd_sb_int(&sb, s->ferr);
            rd_sb_str(&sb, " counts)");
            if (!b->stop_latched) slave_error(s, msg);
            rt_latch(b, RD_STOP_FERR, msg, 0);
        }
    }

    /* 7. outputs */
    for (i = 0; i < b->n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        double c = s->cmd;
        int k;
        if (c > 2147483647.0) c = 2147483647.0;
        if (c < -2147483648.0) c = -2147483648.0;
        rd_put16(s->out + s->lay.cw, s->cw);
        rd_put32(s->out + s->lay.target, (uint32_t)(int32_t)lrint(c));
        if (s->lay.mode >= 0) s->out[s->lay.mode] = 8; /* CSP */
        if (s->lay.tq_off >= 0) rd_put16(s->out + s->lay.tq_off, 0);
        for (k = RD_CMD_HIST - 1; k > 0; k--) s->cmd_hist[k] = s->cmd_hist[k - 1];
        s->cmd_hist[0] = s->cmd;
    }
    rt_io_outputs(b); /* every cycle, also before OP: the drive power must stay on */
    tr->ops->tx(tr);

    /* 8. capture, snapshot. No mailbox (SDO) work here, ever: a mailbox
     * datagram is a send-and-wait that takes a 2 ms frame timeout when its
     * reply is lost. SDOs run in the thread that asked for them. */
    if (consume && b->play) rt_capture_row(b);
    rt_publish(b, now);
}

void rd_rt_thread(void *arg)
{
    rd_bus *b = (rd_bus *)arg;
    int64_t next, now, late, end;
    int fast_capable = b->tr->is_sim && b->opt.sim_fast;

    b->rt_scheduled = rd_thread_make_realtime(b->opt.rt_priority, b->opt.cpu_affinity, b->rt_note, sizeof b->rt_note);
    b->jb_len = 1000000000LL / b->cycle_ns;
    if (b->jb_len < 1) b->jb_len = 1;
    rd_atomic_store(&b->thread_alive, 1);

    next = rd_now_ns() + b->cycle_ns;
    while (!rd_atomic_load(&b->thread_stop)) {
        rd_jitter_block *jb;
        if (fast_capable && b->play) {
            now = rd_now_ns();
            next = now;
            late = 0;
        } else {
            rd_sleep_until_ns(next);
            now = rd_now_ns();
            late = now - next;
            if (late > b->cycle_ns) { /* missed a whole period: do not burst to catch up */
                b->overruns++;
                next = now;
            }
        }
        rt_cycle(b, now);
        end = rd_now_ns();

        jb = &b->jb[b->jb_i];
        {
            double us = (double)(late < 0 ? -late : late) / 1000.0;
            double ex = (double)(end - now) / 1000.0;
            if (us > jb->max_us) jb->max_us = us;
            if (us > b->jitter_max_ever_us) b->jitter_max_ever_us = us;
            if (ex > jb->exec_max_us) jb->exec_max_us = ex;
            if (b->dc_valid && fabs(b->dc_error_ns) > jb->dc_max_ns) jb->dc_max_ns = fabs(b->dc_error_ns);
            jb->sumsq += us * us;
            if (++jb->n >= b->jb_len) {
                b->jb_i = (b->jb_i + 1) % RD_JITTER_BLOCKS;
                memset(&b->jb[b->jb_i], 0, sizeof b->jb[0]);
            }
        }
        next += b->cycle_ns + b->dc_toff_ns;
    }
    rd_atomic_store(&b->thread_alive, 0);
}
