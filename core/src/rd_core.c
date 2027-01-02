/* SPDX-License-Identifier: GPL-3.0-or-later
 * Public API: everything here runs in non-real-time caller threads. */
#include "rd_internal.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

/* ---- library info ------------------------------------------------------ */
const char *rd_version(void)
{
#if defined(RD_WITH_SOEM)
    static char v[96];
    snprintf(v, sizeof v, "djr_a6_autotune_rt %s (%s)", RD_VERSION_STRING, rd_soem_version());
    return v;
#else
    return "djr_a6_autotune_rt " RD_VERSION_STRING " (simulator only)";
#endif
}

int rd_abi_version(void) { return RD_ABI_VERSION; }

int rd_has_ethercat(void)
{
#if defined(RD_WITH_SOEM)
    return rd_packet_driver_ready(NULL, 0);
#else
    return 0;
#endif
}

const char *rd_last_error(void) { return rd_get_error(); }

int rd_sizeof(int which)
{
    switch (which) {
    case 0: return (int)sizeof(rd_slave_config);
    case 1: return (int)sizeof(rd_open_options);
    case 2: return (int)sizeof(rd_bus_snapshot);
    case 3: return (int)sizeof(rd_axis_snapshot);
    case 4: return (int)sizeof(rd_play_status);
    case 5: return (int)sizeof(rd_interface_info);
    case 6: return (int)sizeof(rd_slave_info);
    case 7: return (int)sizeof(rd_startup_sdo);
    case 9: return (int)sizeof(rd_gang_status);
    case 8: return (int)sizeof(rd_limit_input);
    case 10: return (int)sizeof(rd_io_status);
    default: return -1;
    }
}

/* ---- one master per interface in this process -------------------------- */
#define RD_MAX_OPEN 8
static rd_atomic64 g_reg_lock;
static char g_open[RD_MAX_OPEN][RD_NAME_LEN];

static void reg_lock(void)
{
    while (rd_atomic_add(&g_reg_lock, 1) != 1) {
        rd_atomic_add(&g_reg_lock, -1);
        rd_sleep_us(200);
    }
}
static void reg_unlock(void) { rd_atomic_add(&g_reg_lock, -1); }

static int reg_claim(const char *ifname)
{
    int i, free_slot = -1, rc = RD_OK;
    if (strncmp(ifname, "sim://", 6) == 0) return RD_OK; /* any number of simulators */
    reg_lock();
    for (i = 0; i < RD_MAX_OPEN; i++) {
        if (g_open[i][0] == 0) {
            if (free_slot < 0) free_slot = i;
        } else if (strcmp(g_open[i], ifname) == 0) {
            rc = RD_ERR_STATE;
        }
    }
    if (rc == RD_OK) {
        if (free_slot < 0) rc = RD_ERR_STATE;
        else snprintf(g_open[free_slot], RD_NAME_LEN, "%s", ifname);
    }
    reg_unlock();
    if (rc != RD_OK) rd_set_error("interface %s is already open in this process", ifname);
    return rc;
}

static void reg_release(const char *ifname)
{
    int i;
    reg_lock();
    for (i = 0; i < RD_MAX_OPEN; i++)
        if (strcmp(g_open[i], ifname) == 0) g_open[i][0] = 0;
    reg_unlock();
}

/* ---- discovery --------------------------------------------------------- */
int rd_list_interfaces(rd_interface_info *out, int max)
{
    int n = 0;
    if (!out || max <= 0) return 0;
#if defined(RD_WITH_SOEM)
    if (rd_packet_driver_ready(NULL, 0)) n = rd_soem_list(out, max);
    if (n < 0) n = 0;
#endif
    if (n < max) {
        memset(&out[n], 0, sizeof out[n]);
        snprintf(out[n].name, sizeof out[n].name, "sim://a6x4");
        snprintf(out[n].description, sizeof out[n].description, "Simulator: 4 A6-EC drives (no hardware)");
        out[n].is_sim = 1;
        n++;
    }
    if (n < max) {
        memset(&out[n], 0, sizeof out[n]);
        snprintf(out[n].name, sizeof out[n].name, "sim://a6x1");
        snprintf(out[n].description, sizeof out[n].description, "Simulator: 1 A6-EC drive (no hardware)");
        out[n].is_sim = 1;
        n++;
    }
    if (n < max) {
        memset(&out[n], 0, sizeof out[n]);
        snprintf(out[n].name, sizeof out[n].name, "sim://gantry");
        snprintf(out[n].description, sizeof out[n].description,
                 "Simulator: gantry, drives 0 and 1 on one beam, plus 2 A6-EC drives (no hardware)");
        out[n].is_sim = 1;
        n++;
    }
    if (n < max) {
        /* issue #31: drives behind a contactor that an EL2004 output switches */
        memset(&out[n], 0, sizeof out[n]);
        snprintf(out[n].name, sizeof out[n].name, "sim://a6x4?io=3&power=1");
        snprintf(out[n].description, sizeof out[n].description,
                 "Simulator: 3 I/O modules, then 4 A6-EC drives powered by module 1 output 0 (no hardware)");
        out[n].is_sim = 1;
        n++;
    }
    return n;
}

int rd_master_conflict(const char *ifname, char *msg, int len)
{
    char local[1000];
    int found = rd_find_master_conflict(ifname, local, sizeof local);
    if (msg && len > 0) snprintf(msg, (size_t)len, "%s", found ? local : "");
    return found;
}

/* One master per network card. A frame from a second master on a bus that
 * LinuxCNC is running would be a command to live drives, so this is checked
 * before the adapter is opened at all. */
static int refuse_other_master(const char *ifname)
{
    char msg[1000];
    if (!rd_find_master_conflict(ifname, msg, sizeof msg)) return 0;
    rd_set_error("%s", msg);
    return 1;
}

#if defined(RD_WITH_SOEM)
static int no_packet_driver(void)
{
    char why[RD_REASON_LEN * 2];
    why[0] = 0;
    if (rd_packet_driver_ready(why, sizeof why)) return 0;
    rd_set_error("%s", why);
    return 1;
}
#endif

int rd_scan(const char *ifname, rd_slave_info *out, int max)
{
    int rc;
    if (!ifname || !out || max <= 0) {
        rd_set_error("rd_scan: bad arguments");
        return RD_ERR_ARG;
    }
    if (strncmp(ifname, "sim://", 6) == 0) return rd_sim_scan(ifname, out, max);
#if defined(RD_WITH_SOEM)
    if (no_packet_driver()) return RD_ERR_UNSUPPORTED;
    if (refuse_other_master(ifname)) return RD_ERR_REFUSED;
    if ((rc = reg_claim(ifname)) != RD_OK) return rc;
    rc = rd_soem_scan(ifname, out, max);
    reg_release(ifname);
    return rc;
#else
    (void)rc;
    rd_set_error("this build has no EtherCAT support (simulator only)");
    return RD_ERR_UNSUPPORTED;
#endif
}

static int fix_options(rd_open_options *o, const rd_open_options *in);

int rd_scan_powered(const char *ifname, const rd_open_options *opt, rd_slave_info *out, int max)
{
    rd_open_options o;
    int rc;
    if (!opt || opt->n_power_outputs == 0) return rd_scan(ifname, out, max);
    if (!ifname || !out || max <= 0) {
        rd_set_error("rd_scan_powered: bad arguments");
        return RD_ERR_ARG;
    }
    if (fix_options(&o, opt) != RD_OK) return RD_ERR_ARG;
    if (strncmp(ifname, "sim://", 6) == 0) return rd_sim_scan_powered(ifname, &o, out, max);
#if defined(RD_WITH_SOEM)
    if (no_packet_driver()) return RD_ERR_UNSUPPORTED;
    if (refuse_other_master(ifname)) return RD_ERR_REFUSED;
    if ((rc = reg_claim(ifname)) != RD_OK) return rc;
    rc = rd_soem_scan_powered(ifname, &o, out, max);
    reg_release(ifname);
    return rc;
#else
    (void)rc;
    rd_set_error("this build has no EtherCAT support (simulator only)");
    return RD_ERR_UNSUPPORTED;
#endif
}

/* ---- options ----------------------------------------------------------- */
void rd_default_options(rd_open_options *opt)
{
    if (!opt) return;
    memset(opt, 0, sizeof *opt);
    opt->struct_size = (uint32_t)sizeof *opt;
    opt->cycle_us = 1000;
    opt->rt_priority = 80;
    opt->cpu_affinity = -1;
    opt->lock_memory = 1;
    opt->heartbeat_timeout_ms = 500;
    opt->wkc_error_limit = 3;
    opt->limit_debounce_cycles = 0; /* from limit_debounce_us */
    opt->limit_debounce_us = 5000;
    opt->no_enable = 0;
    opt->ferr_delay_cycles = 2;
    opt->dc_enable = 1;
    opt->dc_lock_window_ns = 100000;
    opt->dc_lock_timeout_ms = 5000;
    opt->state_timeout_ms = 10000;
    opt->sim_fast = 0;
}

static int fix_options(rd_open_options *o, const rd_open_options *in)
{
    rd_default_options(o);
    if (in) {
        if (in->struct_size != sizeof *in) {
            rd_set_error("rd_open_options.struct_size is %u, this library expects %u (ABI mismatch)",
                         in->struct_size, (unsigned)sizeof *in);
            return RD_ERR_ARG;
        }
        *o = *in;
        if (o->heartbeat_timeout_ms <= 0) o->heartbeat_timeout_ms = 500;
        if (o->wkc_error_limit <= 0) o->wkc_error_limit = 3;
        if (o->wkc_error_limit > 1000) o->wkc_error_limit = 1000;
        if (o->limit_debounce_us <= 0) o->limit_debounce_us = 5000;
        if (o->ferr_delay_cycles < 0) o->ferr_delay_cycles = 2;
        if (o->ferr_delay_cycles > RD_CMD_HIST) o->ferr_delay_cycles = RD_CMD_HIST;
        if (o->dc_lock_window_ns <= 0) o->dc_lock_window_ns = 100000;
        if (o->dc_lock_timeout_ms <= 0) o->dc_lock_timeout_ms = 5000;
        if (o->state_timeout_ms <= 0) o->state_timeout_ms = 10000;
        if (o->power_wait_ms <= 0) o->power_wait_ms = 20000;
        if (o->power_settle_ms <= 0) o->power_settle_ms = 1500;
    } else {
        o->power_wait_ms = 20000;
        o->power_settle_ms = 1500;
    }
    if (o->n_power_outputs < 0 || o->n_power_outputs > RD_MAX_POWER_OUTPUTS) {
        rd_set_error("n_power_outputs must be 0..%d", RD_MAX_POWER_OUTPUTS);
        return RD_ERR_ARG;
    }
    {
        int i, j;
        for (i = 0; i < o->n_power_outputs; i++) {
            const rd_io_bit *p = &o->power_outputs[i];
            if (p->position < 0 || p->position >= 256 || p->bit < 0 || p->bit > 31) {
                rd_set_error("power output %d: position 0..255 and bit 0..31 (got %d, %d)", i, p->position, p->bit);
                return RD_ERR_ARG;
            }
            for (j = 0; j < i; j++)
                if (o->power_outputs[j].position == p->position && o->power_outputs[j].bit == p->bit) {
                    rd_set_error("power output slave %d bit %d given twice", p->position, p->bit);
                    return RD_ERR_ARG;
                }
        }
    }
    if (o->power_wait_ms > 120000) o->power_wait_ms = 120000;
    if (o->power_settle_ms > 30000) o->power_settle_ms = 30000;
    if (o->cycle_us < 250 || o->cycle_us > 20000) {
        rd_set_error("cycle_us must be 250..20000 (got %d)", o->cycle_us);
        return RD_ERR_ARG;
    }
    if (o->limit_debounce_cycles <= 0) {
        /* About 5 ms by default: long enough to ignore the spikes a servo
         * drive's PWM puts on a switch wire, short next to a stop ramp. */
        o->limit_debounce_cycles = (o->limit_debounce_us + o->cycle_us - 1) / o->cycle_us;
        if (o->limit_debounce_cycles < 2) o->limit_debounce_cycles = 2;
    }
    if (o->limit_debounce_cycles > 10000) o->limit_debounce_cycles = 10000;
    if (o->rt_priority < 0 || o->rt_priority > 99) {
        rd_set_error("rt_priority must be 0..99");
        return RD_ERR_ARG;
    }
    return RD_OK;
}

/* ---- command channel --------------------------------------------------- */
/* Caller holds api_mutex. */
static int send_cmd(rd_bus *b, rd_cmd *c)
{
    int64_t seq, deadline;
    if (!rd_atomic_load(&b->thread_alive)) {
        rd_set_error("the cyclic thread is not running");
        return RD_ERR_STATE;
    }
    b->cmd = *c;
    seq = rd_atomic_load(&b->cmd_seq) + 1;
    rd_atomic_store(&b->cmd_seq, seq);
    deadline = rd_now_ns() + 2000000000LL;
    while (rd_atomic_load(&b->ack_seq) != seq) {
        if (rd_now_ns() > deadline || !rd_atomic_load(&b->thread_alive)) {
            /* The slot stays owned by the RT thread until it acks. Wait it out
             * so the next command cannot overwrite a half-read one. */
            while (rd_atomic_load(&b->thread_alive) && rd_atomic_load(&b->ack_seq) != seq) rd_sleep_us(1000);
            if (rd_atomic_load(&b->ack_seq) == seq) break;
            rd_set_error("the cyclic thread did not answer");
            return RD_ERR_TIMEOUT;
        }
        rd_sleep_us(100);
    }
    *c = b->cmd;
    if (c->result != RD_OK) rd_set_error("%s", c->err[0] ? c->err : "refused");
    return c->result;
}

static int slave_index(rd_bus *b, int position)
{
    if (!b) {
        rd_set_error("bus is not open");
        return -1;
    }
    if (position < 0 || position >= 256 || b->pos_to_idx[position] < 0) {
        rd_set_error("slave %d is not configured on this bus", position);
        return -1;
    }
    return b->pos_to_idx[position];
}

static int simple_cmd(rd_bus *b, rd_cmd *c)
{
    int rc;
    rd_mutex_lock(&b->api_mutex);
    rc = send_cmd(b, c);
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_bus_cmd(rd_bus *bus, struct rd_cmd *cmd) { return simple_cmd(bus, cmd); }

/* Locked = the phase error was inside the window in at least 80 % of the
 * last 250 ms. A loop with no lock at all sits inside a +/-100 us window of
 * a 1 ms cycle 20 % of the time, so this still demands a real lock, but one
 * late wake-up (a busy PC, Windows) no longer restarts the wait. */
int rd_wait_dc_lock(rd_bus *bus)
{
    enum { WIN = 250, NEED = 200 };
    int64_t deadline = rd_now_ns() + (int64_t)bus->opt.dc_lock_timeout_ms * 1000000LL;
    unsigned char ring[WIN];
    int n = 0, at = 0, good = 0;
    memset(ring, 0, sizeof ring);
    for (;;) {
        int ok = rd_atomic_load(&bus->dc_samples) > 50 && rd_atomic_load(&bus->dc_err_ns) < bus->opt.dc_lock_window_ns;
        good += ok - ring[at];
        ring[at] = (unsigned char)ok;
        at = (at + 1) % WIN;
        if (n < WIN) n++;
        if (n == WIN && good >= NEED) return RD_OK;
        if (rd_now_ns() > deadline) {
            rd_set_error("the cyclic loop did not lock to the reference clock in %d ms (phase error %lld ns, "
                         "window %d ns, inside it %d %% of the last 250 ms). Not going to OP",
                         bus->opt.dc_lock_timeout_ms, (long long)rd_atomic_load(&bus->dc_err_ns),
                         bus->opt.dc_lock_window_ns, n ? good * 100 / n : 0);
            return RD_ERR_TIMEOUT;
        }
        rd_sleep_us(1000);
    }
}

static void free_play(rd_playrec *p)
{
    if (p) {
        free(p->block);
        free(p);
    }
}

static void bus_free(rd_bus *b)
{
    int i;
    if (!b) return;
    for (i = 0; i < RD_MAX_PLAYS; i++) free_play(b->plays[i]);
    if (b->tr) b->tr->ops->destroy(b->tr);
    rd_pm_qos_release(b->pm_qos);
    rd_mutex_destroy(&b->api_mutex);
    rd_mutex_destroy(&b->sdo_mutex);
    rd_mutex_destroy(&b->snap_mutex);
    free(b);
}

/* A time in microseconds as whole cycles of this bus, within what the
 * stall detector's history can hold. */
static int stall_cycles(const rd_bus *b, int us, int min_cycles)
{
    int64_t n = ((int64_t)us * 1000 + b->cycle_ns / 2) / b->cycle_ns;
    if (n < min_cycles) n = min_cycles;
    if (n > RD_STALL_HIST - 1) n = RD_STALL_HIST - 1;
    return (int)n;
}

/* Resolves which drive's DI word a limit input reads. Returns the internal
 * slave index or -1 (error set). */
static int limit_source(rd_bus *b, int idx, const rd_limit_input *in, int k)
{
    int src = idx, own = b->slaves[idx].position;
    if (in->bit > 31 || in->side > RD_SIDE_BOTH) {
        rd_set_error("slave %d: bad limit input %d", own, k);
        return -1;
    }
    if (in->source != 0) {
        int pos = (int)in->source - 1;
        src = b->pos_to_idx[pos];
        if (src < 0) {
            rd_set_error("slave %d: limit input %d is wired to slave %d, which is not configured on this bus. "
                         "Add that drive to the setup so the core can read its inputs",
                         own, k, pos);
            return -1;
        }
    }
    if (b->slaves[src].lay.di < 0) {
        rd_set_error("slave %d: limit input %d needs the digital_inputs object of slave %d in its TxPDO", own, k,
                     b->slaves[src].position);
        return -1;
    }
    if ((int)in->bit >= b->slaves[src].lay.di_bytes * 8) {
        rd_set_error("slave %d: limit input bit %d is outside the %d-bit digital_inputs word of slave %d", own,
                     (int)in->bit, b->slaves[src].lay.di_bytes * 8, b->slaves[src].position);
        return -1;
    }
    return src;
}

static void stop_thread(rd_bus *b)
{
    if (b->thread_started) {
        rd_atomic_store(&b->thread_stop, 1);
        rd_thread_join(&b->thread);
        b->thread_started = 0;
    }
}

rd_bus *rd_open(const char *ifname, const rd_slave_config *slaves, int n_slaves, const rd_open_options *opt)
{
    rd_bus *b;
    rd_open_options o;
    int i, j, rc, is_sim;
    int64_t deadline;

    if (!ifname || !ifname[0] || !slaves || n_slaves < 1 || n_slaves > RD_MAX_SLAVES) {
        rd_set_error("rd_open: needs an interface name and 1..%d slave configs", RD_MAX_SLAVES);
        return NULL;
    }
    if (strlen(ifname) >= RD_NAME_LEN) {
        rd_set_error("interface name too long");
        return NULL;
    }
    if (fix_options(&o, opt) != RD_OK) return NULL;
    is_sim = strncmp(ifname, "sim://", 6) == 0;
    if (is_sim && rd_sim_url_flag(ifname, "fast", 0)) o.sim_fast = 1;
#if !defined(RD_WITH_SOEM)
    if (!is_sim) {
        rd_set_error("this build has no EtherCAT support (simulator only)");
        return NULL;
    }
#endif
    for (i = 0; i < n_slaves; i++) {
        if (slaves[i].position < 0 || slaves[i].position >= 256) {
            rd_set_error("slave position %d out of range", slaves[i].position);
            return NULL;
        }
        for (j = 0; j < i; j++) {
            if (slaves[j].position == slaves[i].position) {
                rd_set_error("slave position %d configured twice", slaves[i].position);
                return NULL;
            }
        }
        if (slaves[i].n_limit_inputs < 0 || slaves[i].n_limit_inputs > RD_MAX_LIMIT_INPUTS ||
            slaves[i].n_startup_sdos < 0 || (slaves[i].n_startup_sdos > 0 && !slaves[i].startup_sdos)) {
            rd_set_error("slave %d: bad limit input or startup SDO count", slaves[i].position);
            return NULL;
        }
        for (j = 0; j < slaves[i].n_limit_inputs; j++) {
            const rd_limit_input *li = &slaves[i].limit_inputs[j];
            if (li->bit > 31 || li->side > RD_SIDE_BOTH) {
                rd_set_error("slave %d: bad limit input %d", slaves[i].position, j);
                return NULL;
            }
        }
        if (slaves[i].brake_enable &&
            (slaves[i].brake_output.position < 0 || slaves[i].brake_output.position >= 256 ||
             slaves[i].brake_output.bit < 0 || slaves[i].brake_output.bit > 31 || slaves[i].brake_release_ms < 0 ||
             slaves[i].brake_release_ms > 2000 || slaves[i].brake_engage_ms < 0 || slaves[i].brake_engage_ms > 2000)) {
            /* 2 s at most: enable, disable and close wait 3 s or more. */
            rd_set_error("slave %d: bad brake output (position 0..255, bit 0..31, times 0..2000 ms)",
                         slaves[i].position);
            return NULL;
        }
        for (j = 0; j < i && slaves[i].brake_enable; j++) {
            if (slaves[j].brake_enable && slaves[j].brake_output.position == slaves[i].brake_output.position &&
                slaves[j].brake_output.bit == slaves[i].brake_output.bit) {
                rd_set_error("slaves %d and %d name the same brake output", slaves[j].position, slaves[i].position);
                return NULL;
            }
        }
        for (j = 0; j < o.n_power_outputs && slaves[i].brake_enable; j++) {
            if (o.power_outputs[j].position == slaves[i].brake_output.position &&
                o.power_outputs[j].bit == slaves[i].brake_output.bit) {
                rd_set_error("slave %d: its brake output is also a drive power output", slaves[i].position);
                return NULL;
            }
        }
        for (j = 0; j < o.n_power_outputs; j++) {
            if (o.power_outputs[j].position == slaves[i].position) {
                rd_set_error("power output on slave %d, which is configured as a drive", slaves[i].position);
                return NULL;
            }
        }
        if (slaves[i].brake_enable) {
            int k;
            for (k = 0; k < n_slaves; k++)
                if (slaves[k].position == slaves[i].brake_output.position) {
                    rd_set_error("slave %d: brake output on slave %d, which is configured as a drive",
                                 slaves[i].position, slaves[k].position);
                    return NULL;
                }
        }
        if (slaves[i].max_step_counts < 0 || slaves[i].ferr_trip_counts < 0 || slaves[i].stop_decel_counts_s2 < 0 ||
            (slaves[i].has_soft_min && slaves[i].has_soft_max &&
             !(slaves[i].soft_min_counts <= slaves[i].soft_max_counts))) {
            rd_set_error("slave %d: bad limits", slaves[i].position);
            return NULL;
        }
    }
#if defined(RD_WITH_SOEM)
    if (!is_sim && no_packet_driver()) return NULL;
#endif
    if (!is_sim && refuse_other_master(ifname)) return NULL;
    if (reg_claim(ifname) != RD_OK) return NULL;

    b = (rd_bus *)calloc(1, sizeof *b);
    if (!b) {
        reg_release(ifname);
        rd_set_error("out of memory");
        return NULL;
    }
    b->opt = o;
    b->pm_qos = -1;
    b->cycle_ns = (int64_t)o.cycle_us * 1000;
    b->n_slaves = n_slaves;
    b->next_play_id = 1;
    b->last_active_cycle = -1;
    snprintf(b->ifname, sizeof b->ifname, "%s", ifname);
    for (i = 0; i < 256; i++) b->pos_to_idx[i] = -1;
    if (rd_mutex_init(&b->api_mutex) || rd_mutex_init(&b->sdo_mutex) || rd_mutex_init(&b->snap_mutex)) {
        /* cannot safely destroy a half-initialised set: leak the small struct */
        reg_release(ifname);
        rd_set_error("could not create mutexes");
        return NULL;
    }
    for (i = 0; i < n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        double cyc_s = (double)b->cycle_ns * 1e-9;
        b->cfg[i] = slaves[i];
        b->pos_to_idx[slaves[i].position] = i;
        s->gang = -1;
        s->position = slaves[i].position;
        if (rd_layout_build(&slaves[i], &s->lay) != RD_OK) goto fail;
        s->n_lim = slaves[i].n_limit_inputs;
        for (j = 0; j < s->n_lim; j++) {
            s->lim[j] = slaves[i].limit_inputs[j];
            s->lim_src[j] = i;
        }
        s->has_min = slaves[i].has_soft_min != 0;
        s->has_max = slaves[i].has_soft_max != 0;
        s->soft_min = slaves[i].soft_min_counts;
        s->soft_max = slaves[i].soft_max_counts;
        s->max_step = slaves[i].max_step_counts;
        s->ferr_trip = slaves[i].ferr_trip_counts;
        s->stop_decel = slaves[i].stop_decel_counts_s2 * cyc_s * cyc_s;
        s->stall_w = stall_cycles(b, 20000, 2);
        s->stall_hold = stall_cycles(b, 10000, 1);
        s->stall_min_move = 32.0;
        s->stall_tq_floor = 20; /* 2 % rated in 0x6077 units */
        s->mode_disp = -128;
        s->tracking = 1;
        s->brake_io = -1;
        b->shadow[i].has_min = s->has_min;
        b->shadow[i].has_max = s->has_max;
        b->shadow[i].soft_min = s->soft_min;
        b->shadow[i].soft_max = s->soft_max;
        b->shadow[i].max_step = s->max_step;
    }

    /* Limit inputs may sit on another drive: every layout is known now. */
    for (i = 0; i < n_slaves; i++) {
        for (j = 0; j < b->slaves[i].n_lim; j++) {
            int src = limit_source(b, i, &b->slaves[i].lim[j], j);
            if (src < 0) goto fail;
            b->slaves[i].lim_src[j] = src;
        }
    }

    if (is_sim) {
        b->tr = rd_sim_create(ifname, &o);
    } else {
#if defined(RD_WITH_SOEM)
        b->tr = rd_soem_create(ifname, &o);
#endif
    }
    if (!b->tr) goto fail;

    /* PREOP: startup SDOs, PDO mapping, CSP, process image. With drive
     * power outputs the transport may first bring the I/O modules to OP and
     * wait for the drives (rd_open_options.power_outputs). */
    if ((rc = b->tr->ops->start(b->tr, b)) != RD_OK) goto fail;
    /* The I/O table is known now: brake outputs. */
    for (i = 0; i < n_slaves; i++) {
        rd_slave *s = &b->slaves[i];
        int k, found = -1;
        if (!slaves[i].brake_enable) continue;
        for (k = 0; k < b->n_io; k++)
            if (b->io[k].position == slaves[i].brake_output.position) found = k;
        if (found < 0) {
            rd_set_error("slave %d: its brake output names slave %d, which is not an I/O module on this bus",
                         slaves[i].position, slaves[i].brake_output.position);
            goto fail;
        }
        if (slaves[i].brake_output.bit >= b->io[found].out_bits) {
            rd_set_error("slave %d: brake output bit %d, but slave %d has %d outputs", slaves[i].position,
                         slaves[i].brake_output.bit, slaves[i].brake_output.position, b->io[found].out_bits);
            goto fail;
        }
        s->brake_io = found;
        s->brake_bit = slaves[i].brake_output.bit;
        s->brake_release_cycles =
            (int)(((int64_t)(slaves[i].brake_release_ms > 0 ? slaves[i].brake_release_ms : 200) * 1000000LL +
                   b->cycle_ns - 1) / b->cycle_ns);
        s->brake_engage_cycles =
            (int)(((int64_t)(slaves[i].brake_engage_ms > 0 ? slaves[i].brake_engage_ms : 200) * 1000000LL +
                   b->cycle_ns - 1) / b->cycle_ns);
        if (s->brake_release_cycles < 1) s->brake_release_cycles = 1;
        b->io[found].brake_mask |= 1u << s->brake_bit;
        b->has_io_brake = 1;
    }
    for (i = 0; i < n_slaves; i++) {
        b->cfg[i].startup_sdos = NULL; /* caller's memory: not kept */
        b->cfg[i].n_startup_sdos = 0;
        if (!b->slaves[i].out || !b->slaves[i].in) {
            rd_set_error("internal: no process image for slave %d", b->slaves[i].position);
            goto fail;
        }
    }

    if (o.lock_memory) b->memory_locked = rd_lock_memory(b->rt_note, sizeof b->rt_note);
    b->pm_qos = rd_pm_qos_request();
    rd_atomic_store(&b->last_hb_ns, rd_now_ns());
    if (rd_thread_start(&b->thread, rd_rt_thread, b) != 0) {
        rd_set_error("could not start the cyclic thread");
        goto fail;
    }
    b->thread_started = 1;
    deadline = rd_now_ns() + 2000000000LL;
    while (!rd_atomic_load(&b->thread_alive) && rd_now_ns() < deadline) rd_sleep_us(200);

    /* DC lock, SAFEOP, OP: with process data already running. */
    if ((rc = b->tr->ops->go_op(b->tr, b)) != RD_OK) goto fail;

    /* A few clean cycles so the command already equals the actual position. */
    deadline = rd_now_ns() + 2000000000LL;
    while (rd_atomic_load(&b->good_cycles) < 20) {
        if (rd_now_ns() > deadline) {
            rd_set_error("process data did not start flowing after reaching OP");
            goto fail;
        }
        rd_sleep_us(500);
    }
    rd_atomic_store(&b->last_hb_ns, rd_now_ns());
    rd_atomic_store(&b->in_op, 1);
    rd_sleep_us((int64_t)o.cycle_us * 3);
    return b;

fail:
    if (b->thread_started) {
        if (b->tr) b->tr->ops->leave_op(b->tr, b);
        stop_thread(b);
    }
    bus_free(b);
    reg_release(ifname);
    return NULL;
}

void rd_close(rd_bus *b)
{
    rd_cmd c;
    rd_bus_snapshot *snap;
    int64_t deadline;
    int i, busy;
    char ifname[RD_NAME_LEN];
    if (!b) return;
    snap = (rd_bus_snapshot *)malloc(sizeof *snap);
    if (rd_atomic_load(&b->thread_alive)) {
        /* 1. controlled stop of anything moving */
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_STOP_ALL;
        snprintf(c.text, sizeof c.text, "close");
        (void)simple_cmd(b, &c);
        deadline = rd_now_ns() + 10000000000LL;
        do {
            busy = 0;
            if (snap && rd_snapshot(b, snap) == RD_OK) {
                for (i = 0; i < snap->n_axes; i++) busy |= snap->axes[i].busy;
                busy |= snap->play_active;
            }
            if (busy) rd_sleep_us(2000);
        } while (busy && rd_now_ns() < deadline);
        /* 2. drives off, and wait until they say so */
        for (i = 0; i < b->n_slaves; i++) {
            memset(&c, 0, sizeof c);
            c.type = RD_CMD_DISABLE;
            c.slave = i;
            (void)simple_cmd(b, &c);
        }
        deadline = rd_now_ns() + 3000000000LL;
        {
            int64_t lost_since = 0;
            do {
                busy = 0;
                if (snap && rd_snapshot(b, snap) == RD_OK) {
                    if (snap->wkc_ok) {
                        lost_since = 0;
                        for (i = 0; i < snap->n_axes; i++) busy |= (snap->axes[i].statusword & 0x6F) == 0x27;
                    } else {
                        /* Drives lost (E-stop, cable): their status words are
                         * stale. A short glitch is waited out: a drive may
                         * still be holding while its brake closes. */
                        int64_t now = rd_now_ns();
                        if (!lost_since) lost_since = now;
                        busy = now - lost_since < 100000000LL;
                    }
                }
                if (busy) rd_sleep_us(2000);
            } while (busy && rd_now_ns() < deadline);
        }
        /* 3. leave OP while frames still flow, then stop the thread */
        rd_atomic_store(&b->in_op, 0);
        b->tr->ops->leave_op(b->tr, b);
    }
    free(snap);
    stop_thread(b);
    snprintf(ifname, sizeof ifname, "%s", b->ifname);
    bus_free(b);
    reg_release(ifname);
}

/* ---- snapshot / heartbeat ---------------------------------------------- */
int rd_snapshot(rd_bus *b, rd_bus_snapshot *out)
{
    if (!b || !out) {
        rd_set_error("rd_snapshot: bad arguments");
        return RD_ERR_ARG;
    }
    if (rd_atomic_load(&b->diag_request)) {
        char msg[RD_REASON_LEN];
        msg[0] = 0;
        rd_atomic_store(&b->diag_request, 0);
        if (b->tr->ops->diagnose) {
            rd_mutex_lock(&b->sdo_mutex);
            b->tr->ops->diagnose(b->tr, msg, sizeof msg);
            rd_mutex_unlock(&b->sdo_mutex);
        }
        rd_mutex_lock(&b->snap_mutex);
        memcpy(b->diag, msg, sizeof b->diag);
        rd_mutex_unlock(&b->snap_mutex);
    }
    rd_mutex_lock(&b->snap_mutex);
    *out = b->snap;
    if (out->stop_latched && out->stop_code == RD_STOP_COMMS && b->diag[0]) {
        size_t n = strlen(out->stop_reason);
        snprintf(out->stop_reason + n, sizeof out->stop_reason - n, ": %s", b->diag);
    }
    rd_mutex_unlock(&b->snap_mutex);
    if (!rd_atomic_load(&b->thread_alive)) out->open = 0;
    return RD_OK;
}

int rd_heartbeat(rd_bus *b)
{
    if (!b) return RD_ERR_ARG;
    rd_atomic_store(&b->last_hb_ns, rd_now_ns());
    return RD_OK;
}

int rd_reset_stats(rd_bus *b)
{
    rd_cmd c;
    if (!b) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_RESET_STATS;
    return simple_cmd(b, &c);
}

/* ---- I/O modules ------------------------------------------------------- */
int rd_io_list(rd_bus *b, rd_io_status *out, int max)
{
    rd_bus_snapshot *snap;
    int i, n;
    if (!b || !out || max < 0) {
        rd_set_error("rd_io_list: bad arguments");
        return RD_ERR_ARG;
    }
    snap = (rd_bus_snapshot *)malloc(sizeof *snap);
    if (!snap) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    rd_snapshot(b, snap);
    n = snap->n_io < max ? snap->n_io : max;
    for (i = 0; i < n; i++) out[i] = snap->io[i];
    free(snap);
    return n;
}

int rd_io_set(rd_bus *b, int position, int bit, int value)
{
    int k;
    rd_io *io = NULL;
    if (!b) return RD_ERR_ARG;
    for (k = 0; k < b->n_io; k++)
        if (b->io[k].position == position) io = &b->io[k];
    if (!io) {
        rd_set_error("slave %d is not an I/O module on this bus", position);
        return RD_ERR_ARG;
    }
    if (bit < 0 || bit >= io->out_bits || bit > 31) {
        rd_set_error("slave %d has %d outputs (bit %d asked)", position, io->out_bits < 32 ? io->out_bits : 32, bit);
        return RD_ERR_ARG;
    }
    if (io->power_mask & (1u << bit)) {
        rd_set_error("slave %d output %d is the drive power output: on while connected", position, bit);
        return RD_ERR_REFUSED;
    }
    if (io->brake_mask & (1u << bit)) {
        rd_set_error("slave %d output %d is a brake output: follows its drive", position, bit);
        return RD_ERR_REFUSED;
    }
    rd_mutex_lock(&b->api_mutex);
    if (value && b->stop_latched) {
        rd_mutex_unlock(&b->api_mutex);
        rd_set_error("slave %d output %d not switched on: stop latched", position, bit);
        return RD_ERR_REFUSED;
    }
    {
        uint32_t v = (uint32_t)rd_atomic_load(&io->user);
        if (value) v |= 1u << bit;
        else v &= ~(1u << bit);
        rd_atomic_store(&io->user, (int64_t)v);
    }
    rd_mutex_unlock(&b->api_mutex);
    return RD_OK;
}

/* ---- SDO --------------------------------------------------------------- */
/* An SDO that the drive is slow to answer, or never answers, blocks its
 * caller for SOEM's mailbox timeout (700 ms), which is longer than the host
 * heartbeat timeout. The caller is not dead, it is waiting on the bus right
 * here, so the watchdog is held off for the length of one SDO, bounded: a
 * host that hangs anywhere else still trips it. */
#define RD_SDO_GRACE_NS 1500000000LL
static void sdo_begin(rd_bus *b) { rd_atomic_store(&b->sdo_grace_ns, rd_now_ns() + RD_SDO_GRACE_NS); }
static void sdo_end(rd_bus *b)
{
    rd_atomic_store(&b->last_hb_ns, rd_now_ns());
    rd_atomic_store(&b->sdo_grace_ns, 0);
}

int rd_sdo_read(rd_bus *b, int slave, uint16_t index, uint8_t sub, void *buf, int *size)
{
    int rc;
    if (!b || !buf || !size || *size <= 0) {
        rd_set_error("rd_sdo_read: bad arguments");
        return RD_ERR_ARG;
    }
    if (slave < 0 || slave >= b->tr->n_bus_slaves) {
        rd_set_error("slave %d is not on this bus (%d slaves)", slave, b->tr->n_bus_slaves);
        return RD_ERR_ARG;
    }
    if (b->tr->sdo_in_rt) {
        rd_cmd c;
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_TRANSPORT;
        c.i[0] = RD_SIM_SDO_READ;
        c.slave = slave;
        c.i[1] = index;
        c.i[2] = sub;
        c.size = *size > (int)sizeof c.data ? (int)sizeof c.data : *size;
        rc = simple_cmd(b, &c);
        if (rc == RD_OK) {
            memcpy(buf, c.data, (size_t)c.size);
            *size = c.size;
        }
        return rc;
    }
    rd_mutex_lock(&b->sdo_mutex);
    sdo_begin(b);
    rc = b->tr->ops->sdo_read(b->tr, slave, index, sub, buf, size);
    sdo_end(b);
    rd_mutex_unlock(&b->sdo_mutex);
    return rc;
}

int rd_sdo_write(rd_bus *b, int slave, uint16_t index, uint8_t sub, const void *data, int size)
{
    int rc;
    if (!b || !data || size <= 0) {
        rd_set_error("rd_sdo_write: bad arguments");
        return RD_ERR_ARG;
    }
    if (slave < 0 || slave >= b->tr->n_bus_slaves) {
        rd_set_error("slave %d is not on this bus (%d slaves)", slave, b->tr->n_bus_slaves);
        return RD_ERR_ARG;
    }
    if (b->tr->sdo_in_rt) {
        rd_cmd c;
        if (size > (int)sizeof c.data) {
            rd_set_error("SDO write of %d bytes is too large", size);
            return RD_ERR_ARG;
        }
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_TRANSPORT;
        c.i[0] = RD_SIM_SDO_WRITE;
        c.slave = slave;
        c.i[1] = index;
        c.i[2] = sub;
        c.size = size;
        memcpy(c.data, data, (size_t)size);
        return simple_cmd(b, &c);
    }
    rd_mutex_lock(&b->sdo_mutex);
    sdo_begin(b);
    rc = b->tr->ops->sdo_write(b->tr, slave, index, sub, data, size);
    sdo_end(b);
    rd_mutex_unlock(&b->sdo_mutex);
    return rc;
}

/* ---- drive state ------------------------------------------------------- */
static int axis_of(const rd_bus_snapshot *s, int idx, rd_axis_snapshot *a)
{
    if (idx < 0 || idx >= s->n_axes) return 0;
    *a = s->axes[idx];
    return 1;
}

/* The other drive of idx's gang (internal index), -1 when idx is not ganged.
 * *leader is set to 1 when idx is the leader. */
static int gang_partner_locked(rd_bus *b, int idx, int *leader)
{
    int g, out = -1;
    for (g = 0; g < RD_MAX_GANGS; g++) {
        const rd_gang *G = &b->gang_api[g];
        if (!G->used) continue;
        if (G->a == idx) {
            out = G->b;
            if (leader) *leader = 1;
        } else if (G->b == idx) {
            out = G->a;
            if (leader) *leader = 0;
        }
    }
    return out;
}

static int wait_axis(rd_bus *b, int idx, int timeout_ms, int want_fault_clear);

int rd_enable(rd_bus *b, int slave, int timeout_ms)
{
    rd_cmd c;
    rd_bus_snapshot *snap;
    rd_axis_snapshot a, a2;
    int idx = slave_index(b, slave), rc, partner, is_leader = 1;
    int64_t deadline;
    if (idx < 0) return RD_ERR_ARG;
    if (timeout_ms <= 0) timeout_ms = 5000;
    snap = (rd_bus_snapshot *)malloc(sizeof *snap);
    if (!snap) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    rd_heartbeat(b);
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_ENABLE;
    c.slave = idx;
    /* The partner is looked up and the enable sent under one lock: a gang
     * set in between would otherwise be enabled with only one side waited for. */
    rd_mutex_lock(&b->api_mutex);
    partner = gang_partner_locked(b, idx, &is_leader);
    (void)is_leader; /* the RT thread refuses an enable that names a follower */
    rc = send_cmd(b, &c);
    rd_mutex_unlock(&b->api_mutex);
    if (rc != RD_OK) {
        free(snap);
        return rc;
    }
    memset(&a, 0, sizeof a);
    memset(&a2, 0, sizeof a2);
    deadline = rd_now_ns() + (int64_t)timeout_ms * 1000000LL;
    for (;;) {
        rd_heartbeat(b); /* the caller is alive and waiting right here */
        rd_sleep_us(1000);
        if (rd_snapshot(b, snap) != RD_OK || !axis_of(snap, idx, &a) ||
            (partner >= 0 && !axis_of(snap, partner, &a2))) {
            rc = RD_ERR_STATE;
            break;
        }
        if (a.enabled && (partner < 0 || a2.enabled)) {
            rc = RD_OK;
            break;
        }
        if (partner >= 0 && a2.fault) {
            rd_set_error("slave %d (ganged with %d) went into fault while enabling (statusword 0x%04X)", a2.position,
                         slave, a2.statusword);
            rc = RD_ERR_FAULT;
            break;
        }
        if (a.fault) {
            rd_set_error("slave %d went into fault while enabling (statusword 0x%04X)", slave, a.statusword);
            rc = RD_ERR_FAULT;
            break;
        }
        if (snap->stop_latched) {
            rd_set_error("stopped while enabling slave %d: %s", slave, snap->stop_reason);
            rc = RD_ERR_STOPPED;
            break;
        }
        if (rd_now_ns() > deadline) {
            if (partner >= 0 && a.enabled) a = a2; /* the follower is the one that did not come up */
            rd_set_error("slave %d did not reach operation enabled in %d ms (statusword 0x%04X, controlword "
                         "0x%04X%s%s)",
                         a.position, timeout_ms, a.statusword, a.controlword, a.last_error[0] ? ": " : "",
                         a.last_error);
            rc = RD_ERR_TIMEOUT;
            break;
        }
    }
    if (rc != RD_OK) {
        /* Never leave a half-enabled drive behind. Keep the error text. */
        char keep[512];
        snprintf(keep, sizeof keep, "%s", rd_get_error());
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_DISABLE;
        c.slave = idx;
        (void)simple_cmd(b, &c);
        /* and wait until it is off, as rd_disable does: an enable sent while
         * the core still sees it enabled would read its switching off as
         * "left operation enabled on its own". A drive that was still coming
         * up, or whose brake was not open yet, takes a few cycles. */
        (void)wait_axis(b, idx, 1000, 0);
        if (partner >= 0) (void)wait_axis(b, partner, 1000, 0);
        rd_set_error("%s", keep);
    }
    free(snap);
    return rc;
}

static int wait_axis(rd_bus *b, int idx, int timeout_ms, int want_fault_clear)
{
    rd_bus_snapshot *snap = (rd_bus_snapshot *)malloc(sizeof *snap);
    rd_axis_snapshot a;
    int64_t deadline = rd_now_ns() + (int64_t)timeout_ms * 1000000LL;
    int rc = RD_ERR_TIMEOUT;
    if (!snap) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    memset(&a, 0, sizeof a);
    for (;;) {
        rd_sleep_us(1000);
        if (rd_snapshot(b, snap) != RD_OK || !axis_of(snap, idx, &a)) {
            rc = RD_ERR_STATE;
            break;
        }
        if (want_fault_clear ? !a.fault : ((a.statusword & 0x6F) != 0x27)) {
            rc = RD_OK;
            break;
        }
        if (rd_now_ns() > deadline) break;
    }
    if (rc == RD_ERR_TIMEOUT)
        rd_set_error(want_fault_clear ? "slave %d is still in fault after the reset (statusword 0x%04X)"
                                      : "slave %d did not leave operation enabled (statusword 0x%04X)",
                     a.position, a.statusword);
    free(snap);
    return rc;
}

int rd_disable(rd_bus *b, int slave, int timeout_ms)
{
    rd_cmd c;
    int idx = slave_index(b, slave), rc, partner;
    if (idx < 0) return RD_ERR_ARG;
    if (timeout_ms <= 0) timeout_ms = 3000;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_DISABLE;
    c.slave = idx;
    rd_mutex_lock(&b->api_mutex);
    partner = gang_partner_locked(b, idx, NULL); /* a ganged pair goes off together */
    rc = send_cmd(b, &c);
    rd_mutex_unlock(&b->api_mutex);
    if (rc != RD_OK) return rc;
    rc = wait_axis(b, idx, timeout_ms, 0);
    if (rc == RD_OK && partner >= 0) rc = wait_axis(b, partner, timeout_ms, 0);
    return rc;
}

int rd_fault_reset(rd_bus *b, int slave, int timeout_ms)
{
    rd_cmd c;
    int idx = slave_index(b, slave), rc;
    if (idx < 0) return RD_ERR_ARG;
    if (timeout_ms <= 0) timeout_ms = 2000;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_FAULT_RESET;
    c.slave = idx;
    if ((rc = simple_cmd(b, &c)) != RD_OK) return rc;
    rc = wait_axis(b, idx, timeout_ms, 1);
    return rc == RD_ERR_TIMEOUT ? RD_ERR_FAULT : rc;
}

int rd_quick_stop(rd_bus *b, int slave)
{
    rd_cmd c;
    int idx = slave_index(b, slave);
    if (idx < 0) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_QUICK_STOP;
    c.slave = idx;
    return simple_cmd(b, &c);
}

int rd_stop_all(rd_bus *b, const char *reason)
{
    rd_cmd c;
    if (!b) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_STOP_ALL;
    snprintf(c.text, sizeof c.text, "%s", reason && reason[0] ? reason : "user");
    return simple_cmd(b, &c);
}

int rd_clear_stop(rd_bus *b)
{
    rd_cmd c;
    int rc;
    if (!b) return RD_ERR_ARG;
    {
        /* Spare I/O outputs stay off after a stop: switched on again by hand. */
        int k;
        rd_mutex_lock(&b->api_mutex);
        for (k = 0; k < b->n_io; k++) rd_atomic_store(&b->io[k].user, 0);
        rd_mutex_unlock(&b->api_mutex);
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_CLEAR_STOP;
    rc = simple_cmd(b, &c);
    if (rc == RD_OK) {
        rd_mutex_lock(&b->snap_mutex);
        b->diag[0] = 0;
        rd_mutex_unlock(&b->snap_mutex);
    }
    return rc;
}

/* ---- limits ------------------------------------------------------------ */
int rd_set_soft_limits(rd_bus *b, int slave, int has_min, double min_counts, int has_max, double max_counts)
{
    rd_cmd c;
    int idx = slave_index(b, slave), rc;
    if (idx < 0) return RD_ERR_ARG;
    if ((has_min && !isfinite(min_counts)) || (has_max && !isfinite(max_counts)) ||
        (has_min && has_max && min_counts > max_counts)) {
        rd_set_error("slave %d: bad soft limits", slave);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_SET_SOFT;
    c.slave = idx;
    c.i[0] = has_min != 0;
    c.d[0] = has_min ? min_counts : 0.0;
    c.i[1] = has_max != 0;
    c.d[1] = has_max ? max_counts : 0.0;
    rd_mutex_lock(&b->api_mutex);
    rc = send_cmd(b, &c);
    if (rc == RD_OK) {
        b->shadow[idx].has_min = c.i[0];
        b->shadow[idx].soft_min = c.d[0];
        b->shadow[idx].has_max = c.i[1];
        b->shadow[idx].soft_max = c.d[1];
    }
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_set_limit_inputs(rd_bus *b, int slave, const rd_limit_input *inputs, int n)
{
    rd_cmd c;
    int idx = slave_index(b, slave), k;
    if (idx < 0) return RD_ERR_ARG;
    if (n < 0 || n > RD_MAX_LIMIT_INPUTS || (n > 0 && !inputs)) {
        rd_set_error("slave %d: 0..%d limit inputs", slave, RD_MAX_LIMIT_INPUTS);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_SET_LIMITS;
    c.slave = idx;
    c.i[0] = n;
    for (k = 0; k < n; k++) {
        int src = limit_source(b, idx, &inputs[k], k);
        if (src < 0) return RD_ERR_ARG;
        c.limits[k] = inputs[k];
        c.limit_src[k] = src;
    }
    return simple_cmd(b, &c);
}

static int set_double(rd_bus *b, int slave, int type, double v0, double v1, const char *what)
{
    rd_cmd c;
    int idx = slave_index(b, slave), rc;
    if (idx < 0) return RD_ERR_ARG;
    if (!isfinite(v0) || v0 < 0 || !isfinite(v1) || v1 < 0) {
        rd_set_error("slave %d: bad %s", slave, what);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = type;
    c.slave = idx;
    c.d[0] = v0;
    c.d[1] = v1;
    rd_mutex_lock(&b->api_mutex);
    rc = send_cmd(b, &c);
    if (rc == RD_OK && type == RD_CMD_SET_MAX_STEP) b->shadow[idx].max_step = v0;
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_set_ferr_trip(rd_bus *b, int slave, double counts)
{
    return set_double(b, slave, RD_CMD_SET_FERR, counts, 0, "following-error trip");
}

int rd_set_max_step(rd_bus *b, int slave, double counts_per_cycle)
{
    return set_double(b, slave, RD_CMD_SET_MAX_STEP, counts_per_cycle, 0, "max step");
}

int rd_set_stop_decel(rd_bus *b, int slave, double counts_s2)
{
    double cyc_s;
    if (!b) return RD_ERR_ARG;
    cyc_s = (double)b->cycle_ns * 1e-9;
    return set_double(b, slave, RD_CMD_SET_DECEL, counts_s2 * cyc_s * cyc_s, 0, "stop decel");
}

int rd_set_stall(rd_bus *b, int slave, int window_us, int hold_us, double min_move_counts)
{
    rd_cmd c;
    int idx, rc;
    if (!b) return RD_ERR_ARG;
    idx = (slave >= 0 && slave < 256) ? b->pos_to_idx[slave] : -1;
    if (idx < 0) {
        rd_set_error("slave %d is not configured on this bus", slave);
        return RD_ERR_ARG;
    }
    if (window_us < 0 || hold_us < 0 || !(min_move_counts >= 0.0) || min_move_counts > 1e12) {
        rd_set_error("slave %d: bad stall detector setting", slave);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_SET_STALL;
    c.slave = idx;
    c.i[0] = window_us > 0 ? stall_cycles(b, window_us, 2) : 0;
    c.i[1] = hold_us > 0 ? stall_cycles(b, hold_us, 1) : 0;
    c.d[0] = min_move_counts;
    rd_mutex_lock(&b->api_mutex);
    rc = send_cmd(b, &c);
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_set_limit_creep(rd_bus *b, int slave, double step_counts, double max_distance_counts)
{
    return set_double(b, slave, RD_CMD_SET_CREEP, step_counts, max_distance_counts, "creep setting");
}

/* ---- ganged axes ------------------------------------------------------- */
int rd_set_gang(rd_bus *b, int leader, int follower, int follower_sign, double racking_limit_counts)
{
    rd_cmd c;
    int a = slave_index(b, leader), f, rc, g, slot = -1;
    if (a < 0) return RD_ERR_ARG;
    f = slave_index(b, follower);
    if (f < 0) return RD_ERR_ARG;
    if (a == f) {
        rd_set_error("a gang needs two different drives (slave %d given twice)", leader);
        return RD_ERR_ARG;
    }
    if (follower_sign != 1 && follower_sign != -1) {
        rd_set_error("gang %d/%d: follower sign must be +1 or -1", leader, follower);
        return RD_ERR_ARG;
    }
    if (b->slaves[a].brake_io >= 0 || b->slaves[f].brake_io >= 0) {
        /* One side would hold through the engage time while the other
         * switches off: racking, then the enable watchdog. */
        rd_set_error("gang %d/%d: a drive of a gang cannot have a brake output", leader, follower);
        return RD_ERR_UNSUPPORTED;
    }
    if (!isfinite(racking_limit_counts) || !(racking_limit_counts > 0.0) ||
        racking_limit_counts > RD_MAX_RACKING_COUNTS) {
        rd_set_error("gang %d/%d: the racking limit must be greater than 0 and at most %.0f counts", leader, follower,
                     RD_MAX_RACKING_COUNTS);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_SET_GANG;
    c.slave = a;
    c.i[0] = f;
    c.i[1] = follower_sign;
    c.d[0] = racking_limit_counts;
    rd_mutex_lock(&b->api_mutex);
    for (g = 0; g < RD_MAX_GANGS; g++) {
        const rd_gang *G = &b->gang_api[g];
        if (!G->used) {
            if (slot < 0) slot = g;
        } else if (G->a == a || G->b == a || G->a == f || G->b == f) {
            rd_mutex_unlock(&b->api_mutex);
            rd_set_error("slave %d is already part of a ganged axis", (G->a == a || G->b == a) ? leader : follower);
            return RD_ERR_STATE;
        }
    }
    if (slot < 0) {
        rd_mutex_unlock(&b->api_mutex);
        rd_set_error("too many ganged axes (at most %d)", RD_MAX_GANGS);
        return RD_ERR_STATE;
    }
    c.i[2] = slot;
    rc = send_cmd(b, &c);
    if (rc == RD_OK) {
        rd_gang *G = &b->gang_api[slot];
        memset(G, 0, sizeof *G);
        G->used = 1;
        G->a = a;
        G->b = f;
        G->sign = follower_sign;
        G->limit = racking_limit_counts;
    }
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

/* Caller holds api_mutex. Slot of the gang led by internal index a, -1 if none. */
static int gang_slot_of_leader(rd_bus *b, int a, int position)
{
    int g;
    for (g = 0; g < RD_MAX_GANGS; g++)
        if (b->gang_api[g].used && b->gang_api[g].a == a) return g;
    rd_set_error("slave %d does not lead a ganged axis", position);
    return -1;
}

int rd_clear_gang(rd_bus *b, int leader)
{
    rd_cmd c;
    int a = slave_index(b, leader), rc, g;
    if (a < 0) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_CLEAR_GANG;
    c.slave = a;
    rd_mutex_lock(&b->api_mutex);
    g = gang_slot_of_leader(b, a, leader);
    if (g < 0) {
        rd_mutex_unlock(&b->api_mutex);
        return RD_ERR_ARG;
    }
    c.i[2] = g;
    rc = send_cmd(b, &c);
    if (rc == RD_OK) b->gang_api[g].used = 0;
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_set_racking_limit(rd_bus *b, int leader, double racking_limit_counts)
{
    rd_cmd c;
    int a = slave_index(b, leader), rc, g;
    if (a < 0) return RD_ERR_ARG;
    if (!isfinite(racking_limit_counts) || !(racking_limit_counts > 0.0) ||
        racking_limit_counts > RD_MAX_RACKING_COUNTS) {
        rd_set_error("slave %d: the racking limit must be greater than 0 and at most %.0f counts", leader,
                     RD_MAX_RACKING_COUNTS);
        return RD_ERR_ARG;
    }
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_SET_RACKING;
    c.slave = a;
    c.d[0] = racking_limit_counts;
    rd_mutex_lock(&b->api_mutex);
    g = gang_slot_of_leader(b, a, leader);
    if (g < 0) {
        rd_mutex_unlock(&b->api_mutex);
        return RD_ERR_ARG;
    }
    c.i[2] = g;
    rc = send_cmd(b, &c);
    if (rc == RD_OK) b->gang_api[g].limit = racking_limit_counts;
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int rd_gang_rebase(rd_bus *b, int leader)
{
    rd_cmd c;
    int a = slave_index(b, leader), rc, g;
    if (a < 0) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.type = RD_CMD_GANG_REBASE;
    c.slave = a;
    rd_mutex_lock(&b->api_mutex);
    g = gang_slot_of_leader(b, a, leader);
    if (g < 0) {
        rd_mutex_unlock(&b->api_mutex);
        return RD_ERR_ARG;
    }
    c.i[2] = g;
    rc = send_cmd(b, &c);
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

static void gang_fill(const rd_bus *b, const rd_gang *G, rd_gang_status *out)
{
    out->leader = b->slaves[G->a].position;
    out->follower = b->slaves[G->b].position;
    out->sign = G->sign;
    out->offsets_latched = G->latched;
    out->racking_counts = G->racking;
    out->racking_peak_counts = G->peak;
    out->limit_counts = G->limit;
}

int rd_gang_list(rd_bus *b, rd_gang_status *out, int max)
{
    int g, n = 0;
    if (!b || !out || max < 0) return RD_ERR_ARG;
    rd_mutex_lock(&b->snap_mutex);
    for (g = 0; g < RD_MAX_GANGS && n < max; g++)
        if (b->gang_snap[g].used) gang_fill(b, &b->gang_snap[g], &out[n++]);
    rd_mutex_unlock(&b->snap_mutex);
    return n;
}

int rd_gang_status_get(rd_bus *b, int leader, rd_gang_status *out)
{
    int a = slave_index(b, leader), g, found = 0;
    if (a < 0 || !out) return RD_ERR_ARG;
    memset(out, 0, sizeof *out);
    rd_mutex_lock(&b->snap_mutex);
    for (g = 0; g < RD_MAX_GANGS; g++) {
        if (b->gang_snap[g].used && b->gang_snap[g].a == a) {
            gang_fill(b, &b->gang_snap[g], out);
            found = 1;
        }
    }
    rd_mutex_unlock(&b->snap_mutex);
    if (!found) {
        rd_set_error("slave %d does not lead a ganged axis", leader);
        return RD_ERR_ARG;
    }
    return RD_OK;
}

/* ---- play / capture ---------------------------------------------------- */
static rd_playrec *find_play(rd_bus *b, int64_t id, int *slot)
{
    int i;
    for (i = 0; i < RD_MAX_PLAYS; i++) {
        if (b->plays[i] && b->plays[i]->id == id) {
            if (slot) *slot = i;
            return b->plays[i];
        }
    }
    rd_set_error("unknown play id %lld", (long long)id);
    return NULL;
}

#define ALIGN8(x) (((x) + 7u) & ~(size_t)7u)

int rd_play(rd_bus *b, const int32_t *slaves, const double *const *traj, const int64_t *lens, int n, double pre_s,
            double post_s, const int32_t *capture_slaves, int n_capture, int64_t *play_id)
{
    rd_playrec *p;
    rd_cmd c;
    int i, j, slot = -1, rc;
    int64_t run_n = 0, pre_n, post_n, margin, capacity, k;
    size_t bytes = 0, off = 0, per_row;
    double cyc_s;
    uint8_t *blk;

    if (!b || !play_id || n < 0 || n > RD_MAX_SLAVES || (n > 0 && (!slaves || !traj || !lens)) || n_capture < 0 ||
        n_capture > RD_MAX_SLAVES || (n_capture > 0 && !capture_slaves)) {
        rd_set_error("rd_play: bad arguments");
        return RD_ERR_ARG;
    }
    if (!isfinite(pre_s) || !isfinite(post_s) || pre_s < 0 || post_s < 0 || pre_s > 3600 || post_s > 3600) {
        rd_set_error("rd_play: pre_s and post_s must be 0..3600 s");
        return RD_ERR_ARG;
    }
    cyc_s = (double)b->cycle_ns * 1e-9;
    pre_n = (int64_t)llround(pre_s / cyc_s);
    post_n = (int64_t)llround(post_s / cyc_s);

    p = (rd_playrec *)calloc(1, sizeof *p);
    if (!p) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    rc = RD_ERR_ARG;
    for (i = 0; i < n; i++) {
        int idx = slave_index(b, slaves[i]);
        if (idx < 0) goto fail;
        for (j = 0; j < i; j++) {
            if (p->traj_slave[j] == idx) {
                rd_set_error("slave %d has two trajectories", slaves[i]);
                goto fail;
            }
        }
        if (!traj[i] || lens[i] < 1 || lens[i] > 100000000LL) {
            rd_set_error("slave %d: empty or oversized trajectory", slaves[i]);
            goto fail;
        }
        p->traj_slave[i] = idx;
        p->len[i] = lens[i];
        if (lens[i] > run_n) run_n = lens[i];
        bytes += ALIGN8((size_t)lens[i] * sizeof(double));
    }
    p->n_traj = n;
    /* Ganged axes: the follower of every leader in this play gets a mirror
     * entry (no array of its own), and a follower named directly is refused.
     * The RT thread checks the same again against its own gang table. */
    rd_mutex_lock(&b->api_mutex);
    for (i = 0; i < n; i++) {
        int g;
        for (g = 0; g < RD_MAX_GANGS; g++) {
            const rd_gang *G = &b->gang_api[g];
            if (!G->used) continue;
            if (G->b == p->traj_slave[i]) {
                rd_mutex_unlock(&b->api_mutex);
                rd_set_error("slave %d is the second drive of a ganged axis: play its leader, slave %d", slaves[i],
                             b->slaves[G->a].position);
                rc = RD_ERR_REFUSED;
                goto fail;
            }
            if (G->a == p->traj_slave[i]) {
                if (p->n_traj >= RD_MAX_SLAVES) {
                    rd_mutex_unlock(&b->api_mutex);
                    rd_set_error("too many drives in one play");
                    goto fail;
                }
                p->traj_slave[p->n_traj] = G->b;
                p->len[p->n_traj] = lens[i];
                p->mirror[p->n_traj] = i + 1; /* 1-based index of the leader's entry */
                p->mirror_sign[p->n_traj] = G->sign;
                p->n_traj++;
            }
        }
    }
    rd_mutex_unlock(&b->api_mutex);
    if (b->tr->is_sim && rd_atomic_load(&b->sim_play_gap_ms) > 0)
        rd_sleep_us(rd_atomic_load(&b->sim_play_gap_ms) * 1000); /* test hook, see rd_sim_set_param */
    if (n_capture == 0) {
        p->n_cap = b->n_slaves;
        for (i = 0; i < b->n_slaves; i++) p->cap_slave[i] = i;
    } else {
        for (i = 0; i < n_capture; i++) {
            int idx = slave_index(b, capture_slaves[i]);
            if (idx < 0) goto fail;
            for (j = 0; j < i; j++) {
                if (p->cap_slave[j] == idx) {
                    rd_set_error("slave %d listed twice for capture", capture_slaves[i]);
                    goto fail;
                }
            }
            p->cap_slave[i] = idx;
        }
        p->n_cap = n_capture;
        /* A captured leader brings its follower along. */
        rd_mutex_lock(&b->api_mutex);
        for (i = 0; i < n_capture; i++) {
            int g;
            for (g = 0; g < RD_MAX_GANGS; g++) {
                const rd_gang *G = &b->gang_api[g];
                int have = 0;
                if (!G->used || G->a != p->cap_slave[i]) continue;
                for (j = 0; j < p->n_cap; j++)
                    if (p->cap_slave[j] == G->b) have = 1;
                if (!have && p->n_cap < RD_MAX_SLAVES) p->cap_slave[p->n_cap++] = G->b;
            }
        }
        rd_mutex_unlock(&b->api_mutex);
    }
    if (pre_n + run_n + post_n < 1) {
        rd_set_error("nothing to play or capture");
        goto fail;
    }
    /* Room for a stop ramp plus the settle time after an abort. */
    margin = n > 0 ? (int64_t)(2.0 / cyc_s) + 16 : 0;
    capacity = pre_n + run_n + post_n + margin;
    per_row = sizeof(double) + sizeof(int32_t) + sizeof(float) + sizeof(int32_t) + sizeof(int16_t) + sizeof(uint32_t);
    if ((double)capacity * (double)per_row * (double)p->n_cap + (double)bytes > 2.0e9) {
        rd_set_error("capture too large (%lld rows x %d drives)", (long long)capacity, p->n_cap);
        rc = RD_ERR_NOMEM;
        goto fail;
    }
    for (i = 0; i < p->n_cap; i++) {
        bytes += ALIGN8((size_t)capacity * sizeof(double));
        bytes += 3 * ALIGN8((size_t)capacity * sizeof(int32_t)); /* pos, ferr, vel(float) */
        bytes += ALIGN8((size_t)capacity * sizeof(int16_t));
        bytes += ALIGN8((size_t)capacity * sizeof(uint32_t));
    }
    blk = (uint8_t *)malloc(bytes ? bytes : 8);
    if (!blk) {
        rd_set_error("out of memory for a %lld row capture", (long long)capacity);
        rc = RD_ERR_NOMEM;
        goto fail;
    }
    memset(blk, 0, bytes ? bytes : 8); /* also faults every page in before the RT thread sees it */
    p->block = blk;
    for (i = 0; i < n; i++) {
        p->traj[i] = (double *)(void *)(blk + off);
        off += ALIGN8((size_t)lens[i] * sizeof(double));
        memcpy(p->traj[i], traj[i], (size_t)lens[i] * sizeof(double));
    }
    for (i = n; i < p->n_traj; i++) p->traj[i] = p->traj[p->mirror[i] - 1];
    for (i = 0; i < p->n_cap; i++) {
        p->c_cmd[i] = (double *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(double));
        p->c_pos[i] = (int32_t *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(int32_t));
        p->c_ferr[i] = (int32_t *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(int32_t));
        p->c_vel[i] = (float *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(float));
        p->c_tq[i] = (int16_t *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(int16_t));
        p->c_di[i] = (uint32_t *)(void *)(blk + off);
        off += ALIGN8((size_t)capacity * sizeof(uint32_t));
    }
    p->pre_n = pre_n;
    p->run_n = run_n;
    p->post_n = post_n;
    p->capacity = capacity;

    rd_mutex_lock(&b->api_mutex);
    /* Whole-trajectory checks, against the limits as they are right now. */
    rc = RD_OK;
    for (i = 0; i < n && rc == RD_OK; i++) {
        const rd_shadow *sh = &b->shadow[p->traj_slave[i]];
        const double *x = p->traj[i];
        double amax = 0.0, vmax = 0.0, prev_v = 0.0;
        for (k = 0; k < p->len[i]; k++) {
            double v, a;
            if (!isfinite(x[k]) || x[k] > 2147483647.0 || x[k] < -2147483648.0) {
                rd_set_error("slave %d: sample %lld is not a valid position", slaves[i], (long long)k);
                rc = RD_ERR_REFUSED;
                break;
            }
            if ((sh->has_min && x[k] < sh->soft_min) || (sh->has_max && x[k] > sh->soft_max)) {
                rd_set_error("slave %d: sample %lld (%.1f counts) is outside the soft limits", slaves[i], (long long)k,
                             x[k]);
                rc = RD_ERR_REFUSED;
                break;
            }
            v = k > 0 ? x[k] - x[k - 1] : 0.0;
            if (sh->max_step > 0.0 && fabs(v) > sh->max_step * (1.0 + 1e-9)) {
                rd_set_error("slave %d: step of %.1f counts at sample %lld exceeds max_step_counts %.1f", slaves[i], v,
                             (long long)k, sh->max_step);
                rc = RD_ERR_REFUSED;
                break;
            }
            if (fabs(v) > vmax) vmax = fabs(v);
            a = fabs(v - prev_v);
            if (a > amax) amax = a;
            prev_v = v;
        }
        if (fabs(prev_v) > amax) amax = fabs(prev_v); /* the stop at the end of the trajectory */
        p->a_max[i] = amax;
        p->v_max[i] = vmax;
        if (rc == RD_OK) {
            double lo = x[0], hi = x[0];
            for (k = 1; k < p->len[i]; k++) {
                if (x[k] < lo) lo = x[k];
                if (x[k] > hi) hi = x[k];
            }
            p->t_min[i] = lo;
            p->t_max[i] = hi;
        }
    }
    /* Followers: same steps as their leader, against the follower's own step
     * limit. Their soft limits are checked by the RT thread at the start
     * (the follower's command is only known there) and on every sample. */
    for (i = n; i < p->n_traj && rc == RD_OK; i++) {
        int li = p->mirror[i] - 1;
        const rd_shadow *sh = &b->shadow[p->traj_slave[i]];
        p->a_max[i] = p->a_max[li];
        p->v_max[i] = p->v_max[li];
        p->t_min[i] = p->t_min[li];
        p->t_max[i] = p->t_max[li];
        if (sh->max_step > 0.0 && p->v_max[i] > sh->max_step * (1.0 + 1e-9)) {
            rd_set_error("slave %d (ganged with %d): step of %.1f counts exceeds its max_step_counts %.1f",
                         b->slaves[p->traj_slave[i]].position, slaves[li], p->v_max[i], sh->max_step);
            rc = RD_ERR_REFUSED;
        }
    }
    if (rc == RD_OK) {
        for (i = 0; i < RD_MAX_PLAYS && slot < 0; i++)
            if (!b->plays[i]) slot = i;
        if (slot < 0) { /* drop the oldest finished one */
            int64_t oldest = INT64_MAX;
            for (i = 0; i < RD_MAX_PLAYS; i++) {
                if (rd_atomic_load(&b->plays[i]->state) == RD_PLAY_DONE && b->plays[i]->id < oldest) {
                    oldest = b->plays[i]->id;
                    slot = i;
                }
            }
            if (slot >= 0) {
                free_play(b->plays[slot]);
                b->plays[slot] = NULL;
            }
        }
        if (slot < 0) {
            rd_set_error("too many captures in flight");
            rc = RD_ERR_STATE;
        }
    }
    if (rc == RD_OK) {
        p->id = b->next_play_id++;
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_PLAY_START;
        c.play = p;
        rd_atomic_store(&b->last_hb_ns, rd_now_ns());
        rc = send_cmd(b, &c);
        if (rc == RD_OK) {
            b->plays[slot] = p;
            *play_id = p->id;
        } else if (rc == RD_ERR_TIMEOUT && rd_atomic_load(&p->state) != RD_PLAY_NONE) {
            /* The RT thread took it after all: keep it so it is never freed under it. */
            b->plays[slot] = p;
            *play_id = p->id;
            rc = RD_OK;
        }
    }
    rd_mutex_unlock(&b->api_mutex);
    if (rc != RD_OK) goto fail;
    return RD_OK;

fail:
    free_play(p);
    return rc;
}

int rd_play_status_get(rd_bus *b, int64_t play_id, rd_play_status *out)
{
    rd_playrec *p;
    int i;
    if (!b || !out) return RD_ERR_ARG;
    memset(out, 0, sizeof *out);
    rd_mutex_lock(&b->api_mutex);
    p = find_play(b, play_id, NULL);
    if (!p) {
        rd_mutex_unlock(&b->api_mutex);
        return RD_ERR_ARG;
    }
    out->state = (int32_t)rd_atomic_load(&p->state);
    out->rows = rd_atomic_load(&p->rows);
    out->pre_rows = p->pre_n;
    out->run_rows = p->run_n;
    out->post_rows = p->post_n;
    out->n_capture_slaves = p->n_cap;
    for (i = 0; i < p->n_cap; i++) out->capture_slaves[i] = b->slaves[p->cap_slave[i]].position;
    if (out->state == RD_PLAY_DONE) { /* RT thread has let go: these are stable now */
        out->aborted = p->aborted;
        out->first_cycle = p->first_cycle;
        out->last_cycle = p->last_cycle;
        memcpy(out->abort_reason, p->reason, sizeof out->abort_reason);
    }
    rd_mutex_unlock(&b->api_mutex);
    return RD_OK;
}

int rd_play_wait(rd_bus *b, int64_t play_id, int timeout_ms)
{
    int64_t deadline;
    if (!b) return RD_ERR_ARG;
    deadline = rd_now_ns() + (int64_t)(timeout_ms < 0 ? 0 : timeout_ms) * 1000000LL;
    for (;;) {
        rd_playrec *p;
        int64_t st;
        rd_mutex_lock(&b->api_mutex);
        p = find_play(b, play_id, NULL);
        st = p ? rd_atomic_load(&p->state) : -1;
        rd_mutex_unlock(&b->api_mutex);
        if (st < 0) return RD_ERR_ARG;
        if (st == RD_PLAY_DONE) return RD_OK;
        if (!rd_atomic_load(&b->thread_alive)) {
            rd_set_error("the cyclic thread is not running");
            return RD_ERR_STATE;
        }
        if (rd_now_ns() >= deadline) {
            rd_set_error("still running");
            return RD_ERR_TIMEOUT;
        }
        rd_sleep_us(b->tr->is_sim && b->opt.sim_fast ? 100 : 500);
    }
}

int rd_play_abort(rd_bus *b, int64_t play_id, const char *reason)
{
    rd_cmd c;
    rd_playrec *p;
    int rc = RD_OK;
    if (!b) return RD_ERR_ARG;
    rd_mutex_lock(&b->api_mutex);
    p = find_play(b, play_id, NULL);
    if (!p) {
        rc = RD_ERR_ARG;
    } else if (rd_atomic_load(&p->state) == RD_PLAY_ACTIVE) {
        memset(&c, 0, sizeof c);
        c.type = RD_CMD_PLAY_ABORT;
        c.play = p;
        snprintf(c.text, sizeof c.text, "%s", reason && reason[0] ? reason : "user");
        rc = send_cmd(b, &c);
    }
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

int64_t rd_play_read(rd_bus *b, int64_t play_id, int slave, double *cmd, double *pos, double *vel, double *torque,
                     double *ferr, uint32_t *di, int64_t capacity)
{
    rd_playrec *p;
    int64_t rows = 0, k;
    int idx, ci = -1, i;
    if (!b || capacity < 0) return RD_ERR_ARG;
    idx = slave_index(b, slave);
    if (idx < 0) return RD_ERR_ARG;
    rd_mutex_lock(&b->api_mutex);
    p = find_play(b, play_id, NULL);
    if (!p) {
        rd_mutex_unlock(&b->api_mutex);
        return RD_ERR_ARG;
    }
    if (rd_atomic_load(&p->state) != RD_PLAY_DONE) {
        rd_mutex_unlock(&b->api_mutex);
        rd_set_error("capture is still running");
        return RD_ERR_STATE;
    }
    for (i = 0; i < p->n_cap; i++)
        if (p->cap_slave[i] == idx) ci = i;
    if (ci < 0) {
        rd_mutex_unlock(&b->api_mutex);
        rd_set_error("slave %d was not captured", slave);
        return RD_ERR_ARG;
    }
    rows = rd_atomic_load(&p->rows);
    if (rows > capacity) rows = capacity;
    if (cmd) memcpy(cmd, p->c_cmd[ci], (size_t)rows * sizeof(double));
    for (k = 0; k < rows; k++) {
        if (pos) pos[k] = (double)p->c_pos[ci][k];
        if (vel) vel[k] = (double)p->c_vel[ci][k];
        if (torque) torque[k] = (double)p->c_tq[ci][k];
        if (ferr) ferr[k] = (double)p->c_ferr[ci][k];
    }
    if (di) memcpy(di, p->c_di[ci], (size_t)rows * sizeof(uint32_t));
    rd_mutex_unlock(&b->api_mutex);
    return rows;
}

int rd_play_free(rd_bus *b, int64_t play_id)
{
    rd_playrec *p;
    int slot = -1, rc = RD_OK;
    if (!b) return RD_ERR_ARG;
    rd_mutex_lock(&b->api_mutex);
    p = find_play(b, play_id, &slot);
    if (!p) {
        rc = RD_ERR_ARG;
    } else if (rd_atomic_load(&p->state) != RD_PLAY_DONE) {
        rd_set_error("capture is still running: abort it first");
        rc = RD_ERR_STATE;
    } else {
        free_play(p);
        b->plays[slot] = NULL;
    }
    rd_mutex_unlock(&b->api_mutex);
    return rc;
}

/* ---- simulator-only calls ---------------------------------------------- */
static int sim_cmd(rd_bus *b, rd_cmd *c)
{
    if (!b) return RD_ERR_ARG;
    if (!b->tr->is_sim) {
        rd_set_error("simulator only");
        return RD_ERR_UNSUPPORTED;
    }
    c->type = RD_CMD_TRANSPORT;
    return simple_cmd(b, c);
}

int rd_sim_set_limit_switch(rd_bus *b, int slave, int slot, int bit, double lo_counts, double hi_counts,
                            int active_level)
{
    rd_cmd c;
    memset(&c, 0, sizeof c);
    c.i[0] = RD_SIM_SET_SWITCH;
    c.slave = slave;
    c.i[1] = slot;
    c.i[2] = bit;
    c.i[3] = active_level != 0;
    c.d[0] = lo_counts;
    c.d[1] = hi_counts;
    return sim_cmd(b, &c);
}

int rd_sim_clear_limit_switches(rd_bus *b, int slave)
{
    rd_cmd c;
    memset(&c, 0, sizeof c);
    c.i[0] = RD_SIM_CLEAR_SWITCHES;
    c.slave = slave;
    return sim_cmd(b, &c);
}

int rd_sim_set_param(rd_bus *b, int slave, const char *name, double value)
{
    rd_cmd c;
    if (!name) return RD_ERR_ARG;
    if (slave == -1 && b && b->tr->is_sim && strcmp(name, "play_start_gap_ms") == 0) {
        /* Test hook: rd_play pauses this long between its gang check and the
         * start, so a test can change a gang in between. */
        if (!(value >= 0.0) || value > 10000.0) {
            rd_set_error("play_start_gap_ms: 0 to 10000");
            return RD_ERR_ARG;
        }
        rd_atomic_store(&b->sim_play_gap_ms, (int64_t)value);
        return RD_OK;
    }
    memset(&c, 0, sizeof c);
    c.i[0] = RD_SIM_SET_PARAM;
    c.slave = slave;
    c.d[0] = value;
    snprintf(c.text, sizeof c.text, "%s", name);
    return sim_cmd(b, &c);
}

int rd_sim_get_param(rd_bus *b, int slave, const char *name, double *value)
{
    rd_cmd c;
    int rc;
    if (!name || !value) return RD_ERR_ARG;
    memset(&c, 0, sizeof c);
    c.i[0] = RD_SIM_GET_PARAM;
    c.slave = slave;
    snprintf(c.text, sizeof c.text, "%s", name);
    rc = sim_cmd(b, &c);
    if (rc == RD_OK) *value = c.d[0];
    return rc;
}

int rd_sim_drop_frames(rd_bus *b, int cycles)
{
    rd_cmd c;
    memset(&c, 0, sizeof c);
    c.i[0] = RD_SIM_DROP;
    c.i[1] = cycles;
    return sim_cmd(b, &c);
}
