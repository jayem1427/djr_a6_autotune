/* SPDX-License-Identifier: GPL-3.0-or-later
 * EtherCAT transport on SOEM v2 (ecx_context API).
 *
 * Bring-up order (rd_open):
 *   start():  ecx_init, ecx_config_init (slaves to PREOP), per drive: startup
 *             SDOs, PDO mapping, CSP; ecx_config_map_group (no state change),
 *             ecx_configdc (propagation delays, clock offsets).
 *   -- the cyclic thread starts exchanging process data here --
 *   go_op():  wait until the host loop is phase locked to the reference
 *             clock, activate SYNC0 on each drive, SAFEOP, OP, then switch
 *             the mailboxes to SOEM's cyclic handler.
 *
 * Distributed clocks: the first DC slave is the reference clock. SOEM adds a
 * FRMW datagram to every process-data frame, which copies the reference time
 * to the other slaves; each frame also returns that time (ctx->DCtime). The
 * cyclic thread shifts its own wake-up time to keep the frame at a fixed
 * phase of that clock. The host clock is never written to the slaves while
 * running.
 *
 * Mailbox / SDO: always SOEM's direct mode. ecx_SDOread/ecx_SDOwrite send
 * the request, poll the drive's mailbox status and fetch the reply with
 * their own datagrams, in the thread that called rd_sdo_read/rd_sdo_write
 * (one at a time, rd_bus.sdo_mutex). SOEM's port lets that run next to the
 * cyclic process data: every datagram has its own frame index and receive
 * buffer, and the port mutexes use priority inheritance and are only held
 * around a non-blocking recv().
 *
 * The cyclic thread calls ecx_send_processdata() and
 * ecx_receive_processdata(rx_timeout_us <= 200 us) and nothing else. It
 * never sends a mailbox datagram and never waits for one, so a lost SDO
 * request or reply (2 ms frame timeout per attempt in SOEM, then the
 * repeat-request sequence, 700 ms in all) costs the caller of
 * rd_sdo_read/write time and nothing else. SOEM v2's queued mailbox mode
 * (ecx_slavembxcyclic + ecx_mbxhandler) is deliberately not used: its
 * handler does those same blocking waits from whichever thread runs it, and
 * it needs a third FMMU in every drive for the mailbox status byte.
 * tests/core/test_emu_bus.py drops mailbox frames on an emulated bus during
 * a move to hold this.
 */
#include "rd_internal.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "soem/soem.h"

#define RD_IOMAP_BYTES (128 * 1024) /* > EC_MAXLRWDATA * EC_MAXIOSEGMENTS: SOEM cannot overrun it */
#define RD_SOEM_TAG "soem v2.0.1"
/* Default mailbox sync manager flags, private to SOEM's ec_config.c */
#define RD_MBXSM0_FLAGS 0x00010026u
#define RD_MBXSM1_FLAGS 0x00010022u

typedef struct soem_t {
    rd_transport base;
    ecx_contextt *ctx;
    uint8_t *iomap;
    int nic_open;
    int sent;        /* a process-data frame is on the wire */
    int frame_ok;
    int64_t cycle_ns;
    int rx_timeout_us;
    int state_timeout_us;
    int dc_enable;
    /* Drive power from I/O module outputs (issue #31). power_mode: the
     * drives were added after the outputs came on. The modules that answered
     * first are SOEM group 0 and stay in OP the whole time; everything added
     * is group 1 and gets its own state changes. */
    int power_mode;
    int n_groups;      /* groups with process data sent each cycle: 1 or 2 */
    int first_group;   /* the group whose frame carries the DC datagram: sent first */
    int n_pw;
    uint8_t *pw_byte[RD_MAX_POWER_OUTPUTS];
    uint8_t pw_mask[RD_MAX_POWER_OUTPUTS];
    /* Keeper: cycles group 0 with the power bits on until the RT thread
     * takes over (its first rx stops it). */
    rd_thread keeper;
    int keeper_running;
    int keeper_expected;
    rd_atomic64 keeper_stop;
    rd_atomic64 keeper_wkc;
    rd_atomic64 keeper_frames;
    int rt_priority;   /* the keeper runs real-time like the cycle thread: it alone feeds the modules' watchdogs */
    int powered;       /* the power outputs were switched on: on destroy, wait for the drives to go */
    int n_modules;     /* slaves that answered before the power outputs came on */
} soem_t;

const char *rd_soem_version(void) { return RD_SOEM_TAG; }

/* ---- helpers ----------------------------------------------------------- */
static const char *state_name(int st)
{
    switch (st & 0x0F) {
    case EC_STATE_INIT: return "INIT";
    case EC_STATE_PRE_OP: return "PREOP";
    case EC_STATE_BOOT: return "BOOT";
    case EC_STATE_SAFE_OP: return "SAFEOP";
    case EC_STATE_OPERATIONAL: return "OP";
    default: return "?";
    }
}

/* "slave 1 SAFEOP+ERR (0x001A Synchronization error); ..." for every slave not in `want`. */
static void describe_states(soem_t *T, int want, char *msg, size_t len)
{
    int i;
    size_t n = 0;
    msg[0] = 0;
    (void)ecx_readstate(T->ctx);
    for (i = 1; i <= T->ctx->slavecount && n + 1 < len; i++) {
        ec_slavet *s = &T->ctx->slavelist[i];
        if ((s->state & 0x0F) == want && !(s->state & EC_STATE_ERROR)) continue;
        n += (size_t)snprintf(msg + n, len - n, "%sslave %d %s%s (AL 0x%04X %s)", n ? "; " : "", i - 1,
                              state_name(s->state), (s->state & EC_STATE_ERROR) ? "+ERR" : "", s->ALstatuscode,
                              ec_ALstatuscode2string(s->ALstatuscode));
        if (n >= len) break;
    }
}

static void drain_errors(soem_t *T, int slave1, char *msg, size_t len)
{
    ec_errort e;
    msg[0] = 0;
    while (ecx_poperror(T->ctx, &e)) {
        if (e.Slave != slave1 || msg[0]) continue; /* keep the first one for this slave */
        if (e.Etype == EC_ERR_TYPE_SDO_ERROR)
            snprintf(msg, len, "%s (abort 0x%08X)", ec_sdoerror2string((uint32)e.AbortCode), (unsigned)e.AbortCode);
        else if (e.Etype == EC_ERR_TYPE_PACKET_ERROR)
            snprintf(msg, len, "mailbox packet error %d", (int)e.ErrorCode);
        else if (e.Etype == EC_ERR_TYPE_MBX_ERROR)
            snprintf(msg, len, "mailbox error 0x%04X", (unsigned)e.ErrorCode);
        else
            snprintf(msg, len, "error type %d", (int)e.Etype);
    }
}

/* ---- SDO ---------------------------------------------------------------- */
static int soem_sdo_write(rd_transport *tr, int pos, uint16_t idx, uint8_t sub, const void *data, int size)
{
    soem_t *T = (soem_t *)tr;
    char why[160];
    int wkc;
    if (pos < 0 || pos >= T->ctx->slavecount) {
        rd_set_error("slave %d is not on this bus (%d slaves)", pos, T->ctx->slavecount);
        return RD_ERR_ARG;
    }
    drain_errors(T, 0, why, sizeof why);
    wkc = ecx_SDOwrite(T->ctx, (uint16)(pos + 1), idx, sub, FALSE, size, data, EC_TIMEOUTRXM);
    if (wkc <= 0) {
        drain_errors(T, pos + 1, why, sizeof why);
        rd_set_error("slave %d: SDO write 0x%04X:%02X failed: %s", pos, idx, sub, why[0] ? why : "no answer");
        return RD_ERR_SDO;
    }
    return RD_OK;
}

static int soem_sdo_read(rd_transport *tr, int pos, uint16_t idx, uint8_t sub, void *buf, int *size)
{
    soem_t *T = (soem_t *)tr;
    char why[160];
    int wkc, sz = *size;
    if (pos < 0 || pos >= T->ctx->slavecount) {
        rd_set_error("slave %d is not on this bus (%d slaves)", pos, T->ctx->slavecount);
        return RD_ERR_ARG;
    }
    drain_errors(T, 0, why, sizeof why);
    wkc = ecx_SDOread(T->ctx, (uint16)(pos + 1), idx, sub, FALSE, &sz, buf, EC_TIMEOUTRXM);
    if (wkc <= 0) {
        drain_errors(T, pos + 1, why, sizeof why);
        rd_set_error("slave %d: SDO read 0x%04X:%02X failed: %s", pos, idx, sub, why[0] ? why : "no answer");
        return RD_ERR_SDO;
    }
    if (sz < 0 || sz > *size) {
        rd_set_error("slave %d: SDO read 0x%04X:%02X returned %d bytes, buffer has %d", pos, idx, sub, sz, *size);
        return RD_ERR_SDO;
    }
    *size = sz;
    return RD_OK;
}

/* ---- bring-up ----------------------------------------------------------- */
static int soem_open_nic(soem_t *T, const char *ifname)
{
    if (ecx_init(T->ctx, ifname) <= 0) {
        rd_set_error("could not open network interface '%s' for EtherCAT. On Linux this needs CAP_NET_RAW and CAP_NET_ADMIN "
                     "(see docs/PERMISSIONS.md); on Windows it needs Npcap",
                     ifname);
        return RD_ERR_IO;
    }
    T->nic_open = 1;
    return RD_OK;
}


/* ---- drive power from I/O module outputs (issue #31) --------------------
 *
 * A machine whose drives get their power through a contactor switched by an
 * EtherCAT output (EK1100 + EL2004 ahead of the drives): at start only the
 * modules answer. rd_open then
 *   1. maps what is there (group 0), starts the keeper thread, which sends
 *      group 0's process data every cycle with the power bits set, and takes
 *      those modules to OP: the outputs switch on;
 *   2. counts the slaves (BRD) until more appear and the count holds still
 *      for power_settle_ms;
 *   3. adds the new slaves one by one with the per-slave half of
 *      ecx_config_init and no broadcast at all (a broadcast AL or FMMU/SM
 *      reset would take the modules out of OP, and the outputs and the drives
 *      with them), as group 1, and takes them to PREOP;
 *   4. carries on as usual for the drives, with group 1's own state changes.
 * The keeper stops when the RT thread's first cycle starts; from then on the
 * RT thread sends both groups and writes the power bits (rt_io_outputs). */

static void keeper_fn(void *arg)
{
    soem_t *T = (soem_t *)arg;
    int64_t next = rd_now_ns();
    if (T->rt_priority > 0) {
        char note[200];
        (void)rd_thread_make_realtime(T->rt_priority, -1, note, sizeof note); /* best effort, as the cycle thread */
    }
    while (!rd_atomic_load(&T->keeper_stop)) {
        int i, w;
        /* Written between this thread's own receive and send: nothing else
         * touches group 0's outputs while the keeper runs. */
        for (i = 0; i < T->n_pw; i++) *T->pw_byte[i] |= T->pw_mask[i];
        if (ecx_send_processdata_group(T->ctx, 0) > 0) {
            w = ecx_receive_processdata_group(T->ctx, 0, T->rx_timeout_us);
            rd_atomic_store(&T->keeper_wkc, w);
            rd_atomic_add(&T->keeper_frames, 1);
        }
        next += T->cycle_ns;
        if (rd_now_ns() > next + 10 * T->cycle_ns) next = rd_now_ns();
        rd_sleep_until_ns(next);
    }
}

static void keeper_stop(soem_t *T)
{
    if (!T->keeper_running) return;
    rd_atomic_store(&T->keeper_stop, 1);
    rd_thread_join(&T->keeper);
    T->keeper_running = 0;
}

/* Where each power output is in the process image. The slaves must be mapped. */
static int resolve_power_bits(soem_t *T, const rd_open_options *o)
{
    ecx_contextt *ctx = T->ctx;
    int i;
    T->n_pw = 0;
    for (i = 0; i < o->n_power_outputs; i++) {
        int pos = o->power_outputs[i].position, bit = o->power_outputs[i].bit, abs_bit;
        ec_slavet *s;
        if (pos >= ctx->slavecount) {
            rd_set_error("drive power output: slave %d is not on the bus (%d slaves answer)", pos, ctx->slavecount);
            return RD_ERR_ARG;
        }
        s = &ctx->slavelist[pos + 1];
        if (!s->outputs || bit >= (int)s->Obits) {
            rd_set_error("drive power output: slave %d (%s) has %d outputs, bit %d asked", pos, s->name, (int)s->Obits,
                         bit);
            return RD_ERR_ARG;
        }
        abs_bit = s->Ostartbit + bit;
        T->pw_byte[T->n_pw] = s->outputs + (abs_bit >> 3);
        T->pw_mask[T->n_pw] = (uint8_t)(1u << (abs_bit & 7));
        T->n_pw++;
    }
    return RD_OK;
}

static int wkc_of_group(const ecx_contextt *ctx, int g)
{
    return ctx->grouplist[g].outputsWKC * 2 + ctx->grouplist[g].inputsWKC;
}

/* A servo drive, not an I/O module (issue #31): a CoE slave whose 0x1000
 * device type says CiA402, or whose device type cannot be read (benefit of
 * the doubt goes to "drive": its outputs are never switchable). Slave i is
 * 1-based and at least in PREOP. */
static int slave_is_drive(soem_t *T, int i)
{
    const ec_slavet *s = &T->ctx->slavelist[i];
    uint32 dt = 0;
    int sz = (int)sizeof dt;
    if (!(s->mbx_proto & ECT_MBXPROT_COE)) return 0;
    if (ecx_SDOread(T->ctx, (uint16)i, 0x1000, 0, FALSE, &sz, &dt, EC_TIMEOUTRXM) > 0 && sz == 4)
        return (etohl(dt) & 0xFFFFu) == 402u;
    return 1;
}

/* Every slave of group g to `state`, one by one (no broadcast). */
static int request_state_group(soem_t *T, int g, int state, const char *name)
{
    ecx_contextt *ctx = T->ctx;
    char msg[400];
    int i;
    for (i = 1; i <= ctx->slavecount; i++) {
        if (ctx->slavelist[i].group != g) continue;
        ctx->slavelist[i].state = (uint16)state;
        (void)ecx_writestate(ctx, (uint16)i);
    }
    for (i = 1; i <= ctx->slavecount; i++) {
        if (ctx->slavelist[i].group != g) continue;
        if (ecx_statecheck(ctx, (uint16)i, (uint16)state, T->state_timeout_us) != state) {
            describe_states(T, state, msg, sizeof msg);
            rd_set_error("not every slave reached %s: %s", name, msg[0] ? msg : "timeout");
            return RD_ERR_IO;
        }
    }
    (void)ecx_readstate(ctx);
    return RD_OK;
}

/* Step 1: the modules that answer now (all of them, group 0) to OP with the
 * power outputs on. */
static int power_up_modules(soem_t *T, const rd_open_options *o)
{
    ecx_contextt *ctx = T->ctx;
    char msg[400];
    int used, i;
    int64_t deadline;
    if (ecx_statecheck(ctx, 0, EC_STATE_PRE_OP, T->state_timeout_us) != EC_STATE_PRE_OP) {
        describe_states(T, EC_STATE_PRE_OP, msg, sizeof msg);
        rd_set_error("not every I/O module reached PREOP: %s", msg);
        return RD_ERR_IO;
    }
    (void)ecx_readstate(ctx);
    /* Only I/O modules may run here: SOEM's group 0 maps every slave, and a
     * drive taken to OP without its SYNC0 setup fails (AL 0x0030). */
    for (i = 1; i <= ctx->slavecount; i++) {
        if (slave_is_drive(T, i)) {
            rd_set_error("drive at bus position %d answers before the drive power output is switched on: every "
                         "drive must be powered by the output, or none (then leave the drive power output out)",
                         i - 1);
            return RD_ERR_UNSUPPORTED;
        }
        ctx->slavelist[i].group = 0;
    }
    T->n_modules = ctx->slavecount;
    ctx->manualstatechange = 1;
    used = ecx_config_map_group(ctx, T->iomap, 0);
    if (used < 0 || used > RD_IOMAP_BYTES / 2) {
        rd_set_error("I/O module process data mapping failed (%d bytes)", used);
        return RD_ERR_IO;
    }
    if (resolve_power_bits(T, o) != RD_OK) return RD_ERR_ARG;
    T->keeper_expected = wkc_of_group(ctx, 0);
    rd_atomic_store(&T->keeper_stop, 0);
    rd_atomic_store(&T->keeper_wkc, 0);
    rd_atomic_store(&T->keeper_frames, 0);
    if (rd_thread_start(&T->keeper, keeper_fn, T) != 0) {
        rd_set_error("could not start the I/O keeper thread");
        return RD_ERR_IO;
    }
    T->keeper_running = 1;
    T->powered = 1;
    if (request_state_group(T, 0, EC_STATE_SAFE_OP, "SAFEOP (I/O modules)") != RD_OK) return RD_ERR_IO;
    if (request_state_group(T, 0, EC_STATE_OPERATIONAL, "OP (I/O modules)") != RD_OK) return RD_ERR_IO;
    (void)msg;
    /* Process data must flow with the right working counter before the
     * wait starts: otherwise the outputs are not on. */
    deadline = rd_now_ns() + 1000000000LL;
    while (rd_atomic_load(&T->keeper_wkc) != T->keeper_expected) {
        if (rd_now_ns() > deadline) {
            rd_set_error("I/O modules in OP but their process data does not come back (working counter %d, "
                         "expected %d)",
                         (int)rd_atomic_load(&T->keeper_wkc), T->keeper_expected);
            return RD_ERR_IO;
        }
        rd_sleep_us(1000);
    }
    return RD_OK;
}

/* Step 2: wait for more slaves. Returns the new count in *n_out. */
static int wait_for_slaves(soem_t *T, const rd_open_options *o, int before, int *n_out)
{
    ecx_contextt *ctx = T->ctx;
    int64_t start = rd_now_ns(), deadline = start + (int64_t)o->power_wait_ms * 1000000LL, since = start;
    int64_t settle = (int64_t)o->power_settle_ms * 1000000LL;
    int last = before, bad = 0;
    for (;;) {
        uint16 w = 0;
        int n = ecx_BRD(&ctx->port, 0x0000, ECT_REG_TYPE, sizeof w, &w, EC_TIMEOUTSAFE);
        int64_t now = rd_now_ns();
        if (rd_atomic_load(&T->keeper_wkc) != T->keeper_expected) {
            if (++bad >= 20) { /* about a second */
                rd_set_error("the I/O modules stopped exchanging process data while waiting for the drives "
                             "(working counter %d, expected %d)",
                             (int)rd_atomic_load(&T->keeper_wkc), T->keeper_expected);
                return RD_ERR_IO;
            }
        } else {
            bad = 0;
        }
        if (n > 0 && n != last) {
            last = n;
            since = now;
        }
        if (last > before && now - since >= settle) break;
        if (now > deadline) {
            if (last > before) break; /* still changing, but they are there */
            {
                char what[160];
                size_t k = 0;
                int i;
                what[0] = 0;
                for (i = 0; i < o->n_power_outputs && k + 1 < sizeof what; i++)
                    k += (size_t)snprintf(what + k, sizeof what - k, "%sslave %d output %d", i ? ", " : "",
                                          o->power_outputs[i].position, o->power_outputs[i].bit);
                rd_set_error("no more slaves appeared within %d ms of switching on %s (%d slaves answer): "
                             "check the contactor and the drive power",
                             o->power_wait_ms, what, before);
            }
            return RD_ERR_TIMEOUT;
        }
        rd_sleep_us(50000);
    }
    if (last >= EC_MAXSLAVE) last = EC_MAXSLAVE - 1;
    *n_out = last;
    return RD_OK;
}

/* DL status -> topology (links) and active ports, as ecx_config_init does. */
static void read_topology(ecx_contextt *ctx, int slave)
{
    uint16 topology = etohs(ecx_FPRDw(&ctx->port, ctx->slavelist[slave].configadr, ECT_REG_DLSTAT, EC_TIMEOUTRET3));
    uint8 h = 0, b = 0;
    if ((topology & 0x0300) == 0x0200) h++, b |= 0x01;
    if ((topology & 0x0c00) == 0x0800) h++, b |= 0x02;
    if ((topology & 0x3000) == 0x2000) h++, b |= 0x04;
    if ((topology & 0xc000) == 0x8000) h++, b |= 0x08;
    ctx->slavelist[slave].topology = h;
    ctx->slavelist[slave].activeports = b;
}

/* Step 3: slaves before+1 .. n, one at a time, without a broadcast. The
 * per-slave half of SOEM v2.0.1's ecx_config_init (ec_config.c); every
 * register ecx_set_slaves_to_default writes by broadcast is written to this
 * slave alone. They end in PREOP, in group 1. */
static int attach_slaves(soem_t *T, int before, int n)
{
    ecx_contextt *ctx = T->ctx;
    uint8 zbuf[64];
    char msg[400];
    int slave;
    memset(zbuf, 0, sizeof zbuf);
    for (slave = before + 1; slave <= n; slave++) {
        ec_slavet *s = &ctx->slavelist[slave];
        uint16 ADPh = (uint16)(1 - slave), configadr, estat, w;
        int16 aliasadr;
        uint8 b;
        uint32 eedat;
        int nSM, SMc;
        uint16 ssigen;
        {
            /* The new slaves must come after the running ones in bus order
             * (a plain line). Behind a junction a powered branch can come
             * first: then this position is a running module, which the
             * writes below would take out of OP, power output included. */
            uint16 sta = 0;
            if (ecx_APRD(&ctx->port, ADPh, ECT_REG_STADR, sizeof sta, &sta, EC_TIMEOUTRET3) > 0) {
                sta = etohs(sta);
                if (sta >= EC_NODEOFFSET + 1 && sta <= EC_NODEOFFSET + before) {
                    rd_set_error("bus position %d is a module that already runs (station 0x%04X): the powered "
                                 "slaves are not all behind the modules in bus order (a junction?). Not supported.",
                                 slave - 1, (unsigned)sta);
                    return RD_ERR_UNSUPPORTED;
                }
            }
        }
        memset(s, 0, sizeof *s);
        b = 0;
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DLPORT, sizeof b, &b, EC_TIMEOUTRET3);
        w = htoes(0x0004);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_IRQMASK, sizeof w, &w, EC_TIMEOUTRET3);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_RXERR, 8, zbuf, EC_TIMEOUTRET3);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_FMMU0, 16 * 3, zbuf, EC_TIMEOUTRET3);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_SM0, 8 * 4, zbuf, EC_TIMEOUTRET3);
        b = 0;
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DCSYNCACT, sizeof b, &b, EC_TIMEOUTRET3);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DCSYSTIME, 4, zbuf, EC_TIMEOUTRET3);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DCSYSOFFSET, 12, zbuf, EC_TIMEOUTRET3);
        w = htoes(0x1000);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DCSPEEDCNT, sizeof w, &w, EC_TIMEOUTRET3);
        w = htoes(0x0c04);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DCTIMEFILT, sizeof w, &w, EC_TIMEOUTRET3);
        b = 0;
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_DLALIAS, sizeof b, &b, EC_TIMEOUTRET3);
        w = htoes(EC_STATE_INIT | EC_STATE_ACK);
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_ALCTL, sizeof w, &w, EC_TIMEOUTRET3);
        b = 2;
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_EEPCFG, sizeof b, &b, EC_TIMEOUTRET3);
        b = 0;
        (void)ecx_APWR(&ctx->port, ADPh, ECT_REG_EEPCFG, sizeof b, &b, EC_TIMEOUTRET3);

        s->Itype = etohs(ecx_APRDw(&ctx->port, ADPh, ECT_REG_PDICTL, EC_TIMEOUTRET3));
        (void)ecx_APWRw(&ctx->port, ADPh, ECT_REG_STADR, htoes((uint16)(slave + EC_NODEOFFSET)), EC_TIMEOUTRET3);
        (void)ecx_APWRw(&ctx->port, ADPh, ECT_REG_DLCTL, htoes(0), EC_TIMEOUTRET3); /* pass all frames */
        configadr = etohs(ecx_APRDw(&ctx->port, ADPh, ECT_REG_STADR, EC_TIMEOUTRET3));
        if (configadr != (uint16)(slave + EC_NODEOFFSET)) {
            rd_set_error("new slave at position %d did not take its station address (read 0x%04X)", slave - 1,
                         (unsigned)configadr);
            return RD_ERR_IO;
        }
        s->configadr = configadr;
        ctx->slavecount = slave; /* from here SOEM may address it */
        aliasadr = 0;
        (void)ecx_FPRD(&ctx->port, configadr, ECT_REG_ALIAS, sizeof aliasadr, &aliasadr, EC_TIMEOUTRET3);
        s->aliasadr = etohs(aliasadr);
        estat = 0;
        (void)ecx_FPRD(&ctx->port, configadr, ECT_REG_EEPSTAT, sizeof estat, &estat, EC_TIMEOUTRET3);
        if (etohs(estat) & EC_ESTAT_R64) s->eep_8byte = 1;
        s->eep_man = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_MANUF, EC_TIMEOUTEEP);
        s->eep_id = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_ID, EC_TIMEOUTEEP);
        s->eep_rev = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_REV, EC_TIMEOUTEEP);
        s->eep_ser = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_SER, EC_TIMEOUTEEP);
        eedat = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_RXMBXADR, EC_TIMEOUTEEP);
        s->mbx_wo = (uint16)LO_WORD(eedat);
        s->mbx_l = (uint16)HI_WORD(eedat);
        if (s->mbx_l > 0) {
            eedat = ecx_readeeprom(ctx, (uint16)slave, ECT_SII_TXMBXADR, EC_TIMEOUTEEP);
            s->mbx_ro = (uint16)LO_WORD(eedat);
            s->mbx_rl = (uint16)HI_WORD(eedat);
            if (s->mbx_rl == 0) s->mbx_rl = s->mbx_l;
            s->mbx_proto = (uint16)ecx_readeeprom(ctx, (uint16)slave, ECT_SII_MBXPROTO, EC_TIMEOUTEEP);
            if (s->mbx_l < EC_MBX_MINSIZE || s->mbx_l > EC_MAXMBX || s->mbx_rl < EC_MBX_MINSIZE || s->mbx_rl > EC_MAXMBX) {
                s->mbx_l = 0;
                s->mbx_rl = 0;
                s->mbx_proto = 0;
            }
        }
        s->hasdc = (etohs(ecx_FPRDw(&ctx->port, configadr, ECT_REG_ESCSUP, EC_TIMEOUTRET3)) & 0x04) ? TRUE : FALSE;
        s->ptype = LO_BYTE(etohs(ecx_FPRDw(&ctx->port, configadr, ECT_REG_PORTDES, EC_TIMEOUTRET3)));
        (void)ecx_statecheck(ctx, (uint16)slave, EC_STATE_INIT, EC_TIMEOUTSTATE);
        if (s->mbx_l > 0) {
            s->SMtype[0] = 1;
            s->SMtype[1] = 2;
            s->SMtype[2] = 3;
            s->SMtype[3] = 4;
            s->SM[0].StartAddr = htoes(s->mbx_wo);
            s->SM[0].SMlength = htoes(s->mbx_l);
            s->SM[0].SMflags = htoel(RD_MBXSM0_FLAGS);
            s->SM[1].StartAddr = htoes(s->mbx_ro);
            s->SM[1].SMlength = htoes(s->mbx_rl);
            s->SM[1].SMflags = htoel(RD_MBXSM1_FLAGS);
        }
        ssigen = (uint16)ecx_siifind(ctx, (uint16)slave, ECT_SII_GENERAL);
        if (ssigen) {
            s->CoEdetails = ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x07);
            s->FoEdetails = ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x08);
            s->EoEdetails = ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x09);
            s->SoEdetails = ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x0a);
            if ((ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x0d) & 0x02) > 0) {
                s->blockLRW = 1;
                ctx->slavelist[0].blockLRW++;
            }
            s->Ebuscurrent = ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x0e);
            s->Ebuscurrent += ecx_siigetbyte(ctx, (uint16)slave, ssigen + 0x0f) << 8;
            ctx->slavelist[0].Ebuscurrent += s->Ebuscurrent;
        }
        if (ecx_siifind(ctx, (uint16)slave, ECT_SII_STRING) > 0)
            ecx_siistring(ctx, s->name, (uint16)slave, 1);
        else
            snprintf(s->name, EC_MAXNAME, "? M:%8.8x I:%8.8x", (unsigned)s->eep_man, (unsigned)s->eep_id);
        nSM = ecx_siiSM(ctx, (uint16)slave, &ctx->eepSM);
        if (nSM > 0) {
            s->SM[0].StartAddr = htoes(ctx->eepSM.PhStart);
            s->SM[0].SMlength = htoes(ctx->eepSM.Plength);
            s->SM[0].SMflags = htoel((ctx->eepSM.Creg) + (ctx->eepSM.Activate << 16));
            SMc = 1;
            while (SMc < EC_MAXSM && ecx_siiSMnext(ctx, (uint16)slave, &ctx->eepSM, (uint16)SMc)) {
                s->SM[SMc].StartAddr = htoes(ctx->eepSM.PhStart);
                s->SM[SMc].SMlength = htoes(ctx->eepSM.Plength);
                s->SM[SMc].SMflags = htoel((ctx->eepSM.Creg) + (ctx->eepSM.Activate << 16));
                SMc++;
            }
        }
        if (ecx_siiFMMU(ctx, (uint16)slave, &ctx->eepFMMU)) {
            if (ctx->eepFMMU.FMMU0 != 0xff) s->FMMU0func = ctx->eepFMMU.FMMU0;
            if (ctx->eepFMMU.FMMU1 != 0xff) s->FMMU1func = ctx->eepFMMU.FMMU1;
            if (ctx->eepFMMU.FMMU2 != 0xff) s->FMMU2func = ctx->eepFMMU.FMMU2;
            if (ctx->eepFMMU.FMMU3 != 0xff) s->FMMU3func = ctx->eepFMMU.FMMU3;
        }
        if (s->mbx_l > 0) {
            if (s->SM[0].StartAddr == 0x0000) {
                s->SM[0].StartAddr = htoes(0x1000);
                s->SM[0].SMlength = htoes(0x0080);
                s->SM[0].SMflags = htoel(RD_MBXSM0_FLAGS);
                s->SMtype[0] = 1;
            }
            if (s->SM[1].StartAddr == 0x0000) {
                s->SM[1].StartAddr = htoes(0x1080);
                s->SM[1].SMlength = htoes(0x0080);
                s->SM[1].SMflags = htoel(RD_MBXSM1_FLAGS);
                s->SMtype[1] = 2;
            }
            (void)ecx_FPWR(&ctx->port, configadr, ECT_REG_SM0, sizeof(ec_smt) * 2, &s->SM[0], EC_TIMEOUTRET3);
        }
        (void)ecx_eeprom2pdi(ctx, (uint16)slave);
        s->group = 1;
    }
    /* Links changed where the line grew: read every slave's again, then find
     * the new slaves' parents (ecx_configdc needs both). */
    for (slave = 1; slave <= n; slave++) read_topology(ctx, slave);
    for (slave = before + 1; slave <= n; slave++) {
        int16 topoc = 0, slavec = (int16)(slave - 1);
        ctx->slavelist[slave].parent = 0;
        if (slave == 1) continue;
        do {
            uint8 topology = ctx->slavelist[slavec].topology;
            if (topology == 1) topoc--;
            if (topology == 3) topoc++;
            if (topology == 4) topoc += 2;
            if ((topoc >= 0 && topology > 1) || slavec == 1) {
                ctx->slavelist[slave].parent = (uint16)slavec;
                slavec = 1;
            }
            slavec--;
        } while (slavec > 0);
    }
    for (slave = before + 1; slave <= n; slave++)
        (void)ecx_FPWRw(&ctx->port, ctx->slavelist[slave].configadr, ECT_REG_ALCTL,
                        htoes(EC_STATE_PRE_OP | EC_STATE_ACK), EC_TIMEOUTRET3);
    for (slave = before + 1; slave <= n; slave++) {
        if (ecx_statecheck(ctx, (uint16)slave, EC_STATE_PRE_OP, T->state_timeout_us) != EC_STATE_PRE_OP) {
            describe_states(T, EC_STATE_PRE_OP, msg, sizeof msg);
            rd_set_error("a slave that appeared after the power output came on did not reach PREOP: %s", msg);
            return RD_ERR_IO;
        }
    }
    return RD_OK;
}

/* Steps 1 to 3. On return every slave is in ctx->slavelist, the modules that
 * answered first in OP (group 0, the keeper sending), the rest in PREOP
 * (group 1). *before is how many answered first. */
static int power_and_attach(soem_t *T, const rd_open_options *o, int *before)
{
    int n = 0, rc;
    *before = T->ctx->slavecount;
    if ((rc = power_up_modules(T, o)) != RD_OK) return rc;
    if ((rc = wait_for_slaves(T, o, *before, &n)) != RD_OK) return rc;
    return attach_slaves(T, *before, n);
}

/* Every slave that is not a configured drive: where its bits are. */
static int build_io_table(soem_t *T, rd_bus *bus, const rd_open_options *o)
{
    ecx_contextt *ctx = T->ctx;
    int i, k;
    bus->n_io = 0;
    for (i = 1; i <= ctx->slavecount; i++) {
        ec_slavet *s = &ctx->slavelist[i];
        rd_io *io;
        if (bus->pos_to_idx[i - 1] >= 0) continue;
        /* A drive that is not an axis is not an I/O module: its process
         * data hold a controlword (review of issue #31). */
        if (slave_is_drive(T, i)) continue;
        if (bus->n_io >= RD_MAX_IO) break;
        io = &bus->io[bus->n_io++];
        memset(io, 0, sizeof *io);
        io->position = i - 1;
        if (s->outputs && s->Obits > 0) {
            io->out = s->outputs;
            io->out_bit0 = s->Ostartbit;
            io->out_bits = s->Obits;
        }
        if (s->inputs && s->Ibits > 0) {
            io->in = s->inputs;
            io->in_bit0 = s->Istartbit;
            io->in_bits = s->Ibits;
        }
    }
    for (k = 0; k < o->n_power_outputs; k++) {
        const rd_io_bit *p = &o->power_outputs[k];
        rd_io *io = NULL;
        for (i = 0; i < bus->n_io; i++)
            if (bus->io[i].position == p->position) io = &bus->io[i];
        if (!io) {
            rd_set_error("drive power output: slave %d is not an I/O module on this bus (%d slaves)", p->position,
                         ctx->slavecount);
            return RD_ERR_ARG;
        }
        if (p->bit >= io->out_bits || p->bit > 31) {
            rd_set_error("drive power output: slave %d (%s) has %d outputs, bit %d asked", p->position,
                         ctx->slavelist[p->position + 1].name, io->out_bits, p->bit);
            return RD_ERR_ARG;
        }
        io->power_mask |= 1u << p->bit;
    }
    return RD_OK;
}

/* Identity, mailbox, device type and process data size of slave i (1-based). */
static void slave_info(soem_t *T, int i, rd_slave_info *out)
{
    const ec_slavet *s = &T->ctx->slavelist[i];
    memset(out, 0, sizeof *out);
    out->position = i - 1;
    out->vendor_id = s->eep_man;
    out->product_code = s->eep_id;
    out->revision = s->eep_rev;
    out->serial = s->eep_ser;
    out->has_dc = s->hasdc ? 1 : 0;
    out->al_state = s->state;
    snprintf(out->name, sizeof out->name, "%s", s->name);
    /* Couplers and I/O terminals (EK1100, EL2004 ...) share the bus with the
     * drives: tell them apart by the CoE mailbox and the 0x1000 device type,
     * so only CiA402 drives are offered as axes (issue #31). Read only. */
    out->has_coe = (s->mbx_proto & ECT_MBXPROT_COE) ? 1 : 0;
    if (out->has_coe && (s->state & 0x0F) >= EC_STATE_PRE_OP) {
        uint32 dt = 0;
        int sz = (int)sizeof dt;
        if (ecx_SDOread(T->ctx, (uint16)i, 0x1000, 0, FALSE, &sz, &dt, EC_TIMEOUTRXM) > 0 && sz == 4)
            out->device_type = (uint32_t)etohl(dt);
    }
    out->out_bits = s->Obits;
    out->in_bits = s->Ibits;
}

static int soem_start(rd_transport *tr, rd_bus *bus)
{
    soem_t *T = (soem_t *)tr;
    ecx_contextt *ctx = T->ctx;
    const rd_open_options *o = &bus->opt;
    char msg[400];
    int i, rc, used, before = 0, missing = -1, present = -1;
    uint8 dgroup;

    if ((rc = soem_open_nic(T, bus->ifname)) != RD_OK) return rc;
    if (ecx_config_init(ctx) <= 0 || ctx->slavecount <= 0) {
        rd_set_error("no EtherCAT slaves found on '%s' (cable, drive power, right network port?)", bus->ifname);
        return RD_ERR_IO;
    }
    for (i = 0; i < bus->n_slaves; i++) {
        if (bus->slaves[i].position >= ctx->slavecount) missing = bus->slaves[i].position;
        else present = bus->slaves[i].position;
    }
    if (missing < 0 && o->n_power_outputs > 0) {
        /* Every drive answers although the power outputs are off (the
         * modules were just reset). Either the drives have their own control
         * supply (they stay), or they run down on their DC link after the
         * last session: then configuring them now would fail half way. Watch
         * for a moment; if they go, wait until they are gone and power them
         * up properly. */
        int first = ctx->slavecount, n0 = ctx->slavecount, dropped = 0;
        int64_t t_end = rd_now_ns() + 3000000000LL;
        for (i = 0; i < bus->n_slaves; i++)
            if (bus->slaves[i].position < first) first = bus->slaves[i].position;
        while (rd_now_ns() < t_end) {
            uint16 w = 0;
            int n = ecx_BRD(&ctx->port, 0x0000, ECT_REG_TYPE, sizeof w, &w, EC_TIMEOUTSAFE);
            if (n >= 0 && n < n0) {
                dropped = 1;
                if (n <= first) break;
                t_end = rd_now_ns() + 10000000000LL; /* they are going: give them time */
            }
            rd_sleep_us(50000);
        }
        if (dropped) {
            if (ecx_config_init(ctx) <= 0 || ctx->slavecount <= 0) {
                rd_set_error("no EtherCAT slaves found on '%s' after the drives powered down", bus->ifname);
                return RD_ERR_IO;
            }
            missing = present = -1;
            for (i = 0; i < bus->n_slaves; i++) {
                if (bus->slaves[i].position >= ctx->slavecount) missing = bus->slaves[i].position;
                else present = bus->slaves[i].position;
            }
        }
    }
    if (missing >= 0 && o->n_power_outputs > 0) {
        /* The drives are behind the power output: switch it on first. */
        if (present >= 0) {
            rd_set_error("drive %d answers before the drive power output is switched on, drive %d does not: "
                         "every configured drive must be powered by the output, or none",
                         present, missing);
            return RD_ERR_ARG;
        }
        if ((rc = power_and_attach(T, o, &before)) != RD_OK) return rc;
        T->power_mode = 1;
    } else if (ecx_statecheck(ctx, 0, EC_STATE_PRE_OP, T->state_timeout_us) != EC_STATE_PRE_OP) {
        describe_states(T, EC_STATE_PRE_OP, msg, sizeof msg);
        rd_set_error("not every slave reached PREOP: %s", msg);
        return RD_ERR_IO;
    }
    tr->n_bus_slaves = ctx->slavecount;
    /* The group check above only updates SOEM's record of "slave 0" (the
     * whole bus). SOEM refuses to send a mailbox to a slave whose own
     * recorded state is below PREOP, so every SDO below would fail with
     * "no answer" without this. */
    (void)ecx_readstate(ctx);
    for (i = 0; i < bus->n_slaves; i++) {
        int pos = bus->slaves[i].position;
        ec_slavet *s;
        if (pos >= ctx->slavecount) {
            rd_set_error("slave %d is configured but the bus has only %d slaves", pos, ctx->slavecount);
            return RD_ERR_ARG;
        }
        s = &ctx->slavelist[pos + 1];
        if (!(s->mbx_proto & ECT_MBXPROT_COE)) {
            rd_set_error("slave %d (%s) has no CoE mailbox: not a CiA402 drive", pos, s->name);
            return RD_ERR_UNSUPPORTED;
        }
        {
            /* An I/O terminal with a mailbox (a TwinSAFE or analog terminal)
             * must never get a drive's PDO mapping written to it (issue #31).
             * No answer keeps the benefit of the doubt, as in the scan. */
            uint32 dt = 0;
            int sz = (int)sizeof dt;
            if (ecx_SDOread(ctx, (uint16)(pos + 1), 0x1000, 0, FALSE, &sz, &dt, EC_TIMEOUTRXM) > 0 && sz == 4 &&
                (etohl(dt) & 0xFFFFu) != 402u) {
                rd_set_error("slave %d (%s) has device type 0x%08X: not a CiA402 drive", pos, s->name,
                             (unsigned)etohl(dt));
                return RD_ERR_UNSUPPORTED;
            }
        }
        if ((rc = rd_configure_drive(tr, &bus->cfg[i], s->eep_man, s->eep_id)) != RD_OK) return rc;
    }

    /* Map process data but leave the state changes to go_op(). */
    ctx->manualstatechange = 1;
    if (T->power_mode) {
        /* Group 0 (the modules, running) keeps its mapping; the new slaves
         * get theirs in group 1, logical addresses from 1 << 16, image in the
         * second half of iomap. */
        used = ecx_config_map_group(ctx, T->iomap + RD_IOMAP_BYTES / 2, 1);
        if (used <= 0 || used > RD_IOMAP_BYTES / 2) {
            rd_set_error("process data mapping failed (%d bytes)", used);
            return RD_ERR_IO;
        }
        T->n_groups = 2;
    } else {
        used = ecx_config_map_group(ctx, T->iomap, 0);
        if (used <= 0 || used > RD_IOMAP_BYTES) {
            rd_set_error("process data mapping failed (%d bytes)", used);
            return RD_ERR_IO;
        }
        T->n_groups = 1;
    }
    for (i = 0; i < bus->n_slaves; i++) {
        rd_slave *rs = &bus->slaves[i];
        ec_slavet *s = &ctx->slavelist[rs->position + 1];
        if ((int)s->Obytes != rs->lay.out_bytes || (int)s->Ibytes != rs->lay.in_bytes || s->Ostartbit != 0 ||
            s->Istartbit != 0 || !s->outputs || !s->inputs) {
            rd_set_error("slave %d did not take the PDO mapping: it reports %u output / %u input bytes, the "
                         "configuration needs %d / %d",
                         rs->position, (unsigned)s->Obytes, (unsigned)s->Ibytes, rs->lay.out_bytes, rs->lay.in_bytes);
            return RD_ERR_IO;
        }
        rs->out = s->outputs;
        rs->in = s->inputs;
        memset(rs->out, 0, (size_t)rs->lay.out_bytes);
    }
    if ((rc = build_io_table(T, bus, o)) != RD_OK) return rc;
    tr->expected_wkc = wkc_of_group(ctx, 0) + (T->n_groups > 1 ? wkc_of_group(ctx, 1) : 0);

    tr->has_dc = 0;
    T->first_group = 0;
    if (T->dc_enable) {
        if (ecx_configdc(ctx) && ctx->slavelist[0].hasdc) {
            tr->has_dc = 1;
            for (i = 0; i < bus->n_slaves; i++) {
                if (!ctx->slavelist[bus->slaves[i].position + 1].hasdc) {
                    rd_set_error("slave %d has no distributed clock but DC is enabled", bus->slaves[i].position);
                    return RD_ERR_UNSUPPORTED;
                }
            }
            /* The reference clock's group carries the DC datagram. SOEM's
             * receive assigns (not adds) the working counter of the frame
             * with that datagram, so that frame must come back first. */
            dgroup = ctx->slavelist[ctx->slavelist[0].DCnext].group;
            T->first_group = T->n_groups > 1 ? dgroup : 0;
            if (T->n_groups > 1) ctx->grouplist[1 - dgroup].hasdc = FALSE;
        } else {
            rd_set_error("no slave with a distributed clock found, and DC is enabled (dc_enable = 0 runs free)");
            return RD_ERR_UNSUPPORTED;
        }
    }
    (void)before;
    return RD_OK;
}

static int soem_request_state(soem_t *T, int state, const char *name)
{
    ecx_contextt *ctx = T->ctx;
    char msg[400];
    ctx->slavelist[0].state = (uint16)state;
    if (ecx_writestate(ctx, 0) <= 0) {
        rd_set_error("could not request %s (no answer from the bus)", name);
        return RD_ERR_IO;
    }
    if (ecx_statecheck(ctx, 0, (uint16)state, T->state_timeout_us) != state) {
        describe_states(T, state, msg, sizeof msg);
        rd_set_error("not every slave reached %s: %s", name, msg[0] ? msg : "timeout");
        return RD_ERR_IO;
    }
    (void)ecx_readstate(ctx); /* keep SOEM's per-slave state record current */
    return RD_OK;
}

/* Group 1 only (power mode): one slave at a time, the modules stay in OP. */
static int request_state_group1(soem_t *T, int state, const char *name)
{
    return request_state_group(T, 1, state, name);
}

static int soem_go_op(rd_transport *tr, rd_bus *bus)
{
    soem_t *T = (soem_t *)tr;
    ecx_contextt *ctx = T->ctx;
    int i, rc;

    if (tr->has_dc) {
        /* Frames (with the reference clock datagram) are already cycling.
         * First get the host loop onto the reference clock, then start SYNC0
         * so the drives see it at a steady phase from the first pulse. */
        if ((rc = rd_wait_dc_lock(bus)) != RD_OK) return rc;
        /* Every DC slave on the bus gets SYNC0, also drives that are not in
         * the setup: the whole bus goes to SAFEOP and OP together, and a
         * drive in DC mode refuses SAFEOP without SYNC0 (AL 0x0030). Drives
         * that are not configured keep their own PDO mapping and only ever
         * see zeros (controlword 0: disabled). In power mode the modules
         * already in OP are left as they run. */
        for (i = 1; i <= ctx->slavecount; i++) {
            int32_t shift = 300000;
            int k;
            if (!ctx->slavelist[i].hasdc) continue;
            if (T->power_mode && ctx->slavelist[i].group != 1) continue;
            for (k = 0; k < bus->n_slaves; k++)
                if (bus->slaves[k].position == i - 1) shift = bus->cfg[k].dc_sync0_shift_ns;
            ecx_dcsync0(ctx, (uint16)i, TRUE, (uint32)T->cycle_ns, shift);
        }
        rd_sleep_us(200000); /* SYNC0 starts 100 ms after activation (SOEM SyncDelay) */
    }
    if (T->power_mode) {
        if ((rc = request_state_group1(T, EC_STATE_SAFE_OP, "SAFEOP")) != RD_OK) return rc;
        rd_sleep_us(100000);
        return request_state_group1(T, EC_STATE_OPERATIONAL, "OP");
    }
    if ((rc = soem_request_state(T, EC_STATE_SAFE_OP, "SAFEOP")) != RD_OK) return rc;
    /* Inputs are valid from SAFEOP: let the command settle on the actual position. */
    rd_sleep_us(100000);
    if ((rc = soem_request_state(T, EC_STATE_OPERATIONAL, "OP")) != RD_OK) return rc;
    return RD_OK;
}

static void soem_leave_op(rd_transport *tr, rd_bus *bus)
{
    soem_t *T = (soem_t *)tr;
    ecx_contextt *ctx = T->ctx;
    if (!T->nic_open || ctx->slavecount <= 0) return;
    /* PREOP while frames still flow, so no drive sees its process data stop
     * while in OP. No SDO may run across the state change. */
    rd_mutex_lock(&bus->sdo_mutex);
    if (T->power_mode) {
        /* Drives first, while they still have power; then the modules, which
         * switches the drive power off. */
        int i;
        for (i = 1; i <= ctx->slavecount; i++)
            if (ctx->slavelist[i].group == 1) {
                ctx->slavelist[i].state = EC_STATE_PRE_OP;
                (void)ecx_writestate(ctx, (uint16)i);
            }
        for (i = 1; i <= ctx->slavecount; i++)
            if (ctx->slavelist[i].group == 1) (void)ecx_statecheck(ctx, (uint16)i, EC_STATE_PRE_OP, 500000);
    }
    ctx->slavelist[0].state = EC_STATE_SAFE_OP;
    (void)ecx_writestate(ctx, 0);
    (void)ecx_statecheck(ctx, 0, EC_STATE_SAFE_OP, 500000);
    ctx->slavelist[0].state = EC_STATE_PRE_OP;
    (void)ecx_writestate(ctx, 0);
    (void)ecx_statecheck(ctx, 0, EC_STATE_PRE_OP, 1000000);
    rd_mutex_unlock(&bus->sdo_mutex);
}

static void soem_destroy(rd_transport *tr)
{
    soem_t *T = (soem_t *)tr;
    keeper_stop(T);
    if (T->ctx) {
        if (T->nic_open) {
            if (T->ctx->slavecount > 0) {
                int i;
                for (i = 1; i <= T->ctx->slavecount; i++)
                    if (T->ctx->slavelist[i].DCactive) ecx_dcsync0(T->ctx, (uint16)i, FALSE, 0, 0);
                T->ctx->slavelist[0].state = EC_STATE_INIT;
                (void)ecx_writestate(T->ctx, 0);
                (void)ecx_statecheck(T->ctx, 0, EC_STATE_INIT, 500000);
            }
            if (T->powered) {
                /* The power outputs are off (modules in INIT). Drives can run
                 * on their DC link for seconds: wait until they are gone, so
                 * the next open finds them missing and powers them up again
                 * instead of configuring drives that are browning out. */
                int64_t deadline = rd_now_ns() + 10000000000LL;
                int noframe = 0;
                while (rd_now_ns() < deadline) {
                    uint16 w = 0;
                    int n = ecx_BRD(&T->ctx->port, 0x0000, ECT_REG_TYPE, sizeof w, &w, EC_TIMEOUTSAFE);
                    if (n >= 0 && n <= T->n_modules) break;
                    if (n < 0 && ++noframe >= 3) break; /* no bus at all (cable out): nothing to wait for */
                    rd_sleep_us(100000);
                }
            }
            ecx_close(T->ctx);
        }
        free(T->ctx);
    }
    free(T->iomap);
    free(T);
}

static void soem_diagnose(rd_transport *tr, char *msg, size_t len)
{
    soem_t *T = (soem_t *)tr;
    describe_states(T, EC_STATE_OPERATIONAL, msg, len);
}

/* ---- cyclic ------------------------------------------------------------- */
static int soem_rx(rd_transport *tr, int *wkc)
{
    soem_t *T = (soem_t *)tr;
    int w;
    if (T->keeper_running) {
        /* First RT cycle: the keeper hands group 0 over (at most one of its
         * cycles). This cycle's tx sends everything, power bits included. */
        keeper_stop(T);
        return 0;
    }
    if (!T->sent) return 0;
    /* One call takes every frame sent, of both groups (the group argument is
     * not used by SOEM's receive). */
    w = ecx_receive_processdata(T->ctx, T->rx_timeout_us);
    T->frame_ok = (w > EC_NOFRAME);
    *wkc = w;
    return T->frame_ok;
}

static void soem_tx(rd_transport *tr)
{
    soem_t *T = (soem_t *)tr;
    if (T->n_groups > 1) {
        int a = ecx_send_processdata_group(T->ctx, (uint8)T->first_group) > 0;
        int b = ecx_send_processdata_group(T->ctx, (uint8)(1 - T->first_group)) > 0;
        T->sent = a || b;
        return;
    }
    T->sent = ecx_send_processdata(T->ctx) > 0;
}

static int soem_dc_time(rd_transport *tr, int64_t *t)
{
    soem_t *T = (soem_t *)tr;
    if (!T->frame_ok) return 0;
    *t = (int64_t)T->ctx->DCtime;
    return *t != 0;
}

static const rd_transport_ops g_soem_ops = {
    soem_destroy, soem_start, soem_go_op,   soem_leave_op, soem_sdo_read, soem_sdo_write, soem_diagnose,
    soem_rx,      soem_tx,    soem_dc_time, NULL,          NULL,
};

static soem_t *soem_alloc(const rd_open_options *opt)
{
    soem_t *T = (soem_t *)calloc(1, sizeof *T);
    if (!T) return NULL;
    T->ctx = (ecx_contextt *)calloc(1, sizeof *T->ctx);
    T->iomap = (uint8_t *)calloc(1, RD_IOMAP_BYTES);
    if (!T->ctx || !T->iomap) {
        free(T->ctx);
        free(T->iomap);
        free(T);
        return NULL;
    }
    T->base.ops = &g_soem_ops;
    T->cycle_ns = (int64_t)opt->cycle_us * 1000;
    T->rx_timeout_us = opt->cycle_us / 5;
    if (T->rx_timeout_us > 200) T->rx_timeout_us = 200;
    if (T->rx_timeout_us < 20) T->rx_timeout_us = 20;
    T->state_timeout_us = opt->state_timeout_ms * 1000;
    T->dc_enable = opt->dc_enable;
    T->rt_priority = opt->rt_priority;
    return T;
}

rd_transport *rd_soem_create(const char *ifname, const rd_open_options *opt)
{
    soem_t *T = soem_alloc(opt);
    (void)ifname;
    if (!T) {
        rd_set_error("out of memory");
        return NULL;
    }
    return &T->base;
}

/* ---- scan / adapters ----------------------------------------------------- */
int rd_soem_scan(const char *ifname, rd_slave_info *out, int max)
{
    rd_open_options o;
    soem_t *T;
    int i, n;
    rd_default_options(&o);
    T = soem_alloc(&o);
    if (!T) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    if (soem_open_nic(T, ifname) != RD_OK) {
        soem_destroy(&T->base);
        return RD_ERR_IO;
    }
    if (ecx_config_init(T->ctx) <= 0 || T->ctx->slavecount <= 0) {
        T->ctx->slavecount = 0;
        soem_destroy(&T->base);
        return 0; /* an empty bus is not an error for a scan */
    }
    (void)ecx_statecheck(T->ctx, 0, EC_STATE_PRE_OP, 2000000);
    (void)ecx_readstate(T->ctx);
    /* Mapping (SM/FMMU registers, PDO assignment read by SDO) gives the size
     * of each module's I/O. No state change, nothing written by SDO. */
    T->ctx->manualstatechange = 1;
    (void)ecx_config_map_group(T->ctx, T->iomap, 0);
    n = T->ctx->slavecount;
    for (i = 0; i < n && i < max; i++) slave_info(T, i + 1, &out[i]);
    soem_destroy(&T->base); /* back to INIT, closes the socket */
    return n < max ? n : max;
}

int rd_soem_scan_powered(const char *ifname, const rd_open_options *opt, rd_slave_info *out, int max)
{
    soem_t *T = soem_alloc(opt);
    int i, n, before = 0, rc;
    if (!T) {
        rd_set_error("out of memory");
        return RD_ERR_NOMEM;
    }
    if (soem_open_nic(T, ifname) != RD_OK) {
        soem_destroy(&T->base);
        return RD_ERR_IO;
    }
    if (ecx_config_init(T->ctx) <= 0 || T->ctx->slavecount <= 0) {
        T->ctx->slavecount = 0;
        soem_destroy(&T->base);
        rd_set_error("no EtherCAT slaves found on '%s': the module with the drive power output must answer",
                     ifname);
        return RD_ERR_IO;
    }
    (void)ecx_statecheck(T->ctx, 0, EC_STATE_PRE_OP, 2000000);
    (void)ecx_readstate(T->ctx);
    for (i = 1; i <= T->ctx->slavecount; i++) {
        if (slave_is_drive(T, i)) {
            /* Drives already answer (powered some other way, or still up
             * from the last session): a plain scan, the outputs stay off. */
            T->ctx->manualstatechange = 1;
            (void)ecx_config_map_group(T->ctx, T->iomap, 0);
            n = T->ctx->slavecount;
            for (i = 0; i < n && i < max; i++) slave_info(T, i + 1, &out[i]);
            soem_destroy(&T->base);
            return n < max ? n : max;
        }
    }
    if ((rc = power_and_attach(T, opt, &before)) != RD_OK) {
        soem_destroy(&T->base);
        return rc;
    }
    T->ctx->manualstatechange = 1;
    (void)ecx_config_map_group(T->ctx, T->iomap + RD_IOMAP_BYTES / 2, 1);
    (void)ecx_readstate(T->ctx);
    n = T->ctx->slavecount;
    for (i = 0; i < n && i < max; i++) slave_info(T, i + 1, &out[i]);
    soem_destroy(&T->base); /* keeper stops, everything to INIT: the power outputs switch off */
    return n < max ? n : max;
}

int rd_soem_list(rd_interface_info *out, int max)
{
    ec_adaptert *head = ec_find_adapters(), *a;
    int n = 0;
    for (a = head; a && n < max; a = a->next) {
        if (strcmp(a->name, "lo") == 0) continue;
        memset(&out[n], 0, sizeof out[n]);
        snprintf(out[n].name, sizeof out[n].name, "%s", a->name);
        snprintf(out[n].description, sizeof out[n].description, "%s", a->desc);
#if defined(__linux__)
        {
            char path[200];
            FILE *f;
            snprintf(path, sizeof path, "/sys/class/net/%s/address", a->name);
            f = fopen(path, "r");
            if (f) {
                if (fgets(out[n].mac, sizeof out[n].mac, f)) out[n].mac[strcspn(out[n].mac, "\r\n")] = 0;
                else out[n].mac[0] = 0;
                fclose(f);
            }
        }
#endif
        n++;
    }
    ec_free_adapters(head);
    return n;
}
