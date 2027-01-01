/* SPDX-License-Identifier: GPL-3.0-or-later
 * Test-only emulated EtherCAT segment: N CiA402 drives (or a mixed line of
 * Beckhoff-style I/O terminals and drives, rd_emu_layout) behind one fake
 * network socket. See rd_esc_emu.c. Not part of libdjr_a6_autotune_rt. */
#ifndef RD_ESC_EMU_H
#define RD_ESC_EMU_H

#include <stdint.h>

#define RD_EMU_MAX_SLAVES 16

typedef struct rd_emu_stats {
    int64_t frames;             /* frames the master sent */
    int64_t dropped_frames;     /* frames the emulator swallowed on request */
    int64_t pd_frames;          /* frames carrying process data (LRW/LRD/LWR) */
    int64_t pd_gap_max_ns;      /* longest time between two process-data frames with every drive in OP */
    int64_t pd_late;            /* such gaps longer than 1.5 x the SYNC0 cycle */
    int64_t mbx_datagrams;      /* mailbox writes, mailbox reads, repeat requests and mailbox status reads */
    int64_t mbx_from_pd_thread; /* of those, how many came from the thread that sends process data */
    int64_t sdo_requests;       /* CoE SDO requests the drives processed */
    int64_t sdo_repeats;        /* replies sent again after a repeat request */
    int64_t wd_trips;           /* drives that left OP because process data stopped */
    int64_t pd_thread_id;       /* kernel thread id of the process-data sender, 0 = none yet */
    int32_t n_slaves;
    int32_t socket_open;
    int32_t al_state[RD_EMU_MAX_SLAVES];  /* AL status incl. the error bit 0x10 */
    int32_t al_code[RD_EMU_MAX_SLAVES];   /* AL status code */
    int32_t cia_state[RD_EMU_MAX_SLAVES]; /* 0 switch on disabled, 1 ready, 2 switched on, 3 operation enabled, 4 fault */
    int32_t controlword[RD_EMU_MAX_SLAVES];
    int32_t target[RD_EMU_MAX_SLAVES];
    int32_t position[RD_EMU_MAX_SLAVES];
    int32_t sync0_active[RD_EMU_MAX_SLAVES];
    int32_t sync0_cycle_ns[RD_EMU_MAX_SLAVES];
    int32_t sync0_shift_ns[RD_EMU_MAX_SLAVES]; /* SYNC0 start time modulo its cycle */
    int32_t max_target_step[RD_EMU_MAX_SLAVES]; /* largest |target change| between two frames while enabled */
    int32_t enables[RD_EMU_MAX_SLAVES];   /* times the drive entered operation enabled */
    int32_t present;                      /* slaves answering frames now (power gating, rd_emu_set power_*) */
    int32_t io_out[RD_EMU_MAX_SLAVES];    /* output byte a do4 terminal drives (0 outside OP), 0 for other kinds */
} rd_emu_stats;

enum { RD_EMU_DROP_PD = 0, RD_EMU_DROP_MBX_REPLY = 1, RD_EMU_DROP_MBX_REQUEST = 2 };

#define RD_EMU_API __attribute__((visibility("default")))

/* Back to defaults: n_slaves drives, no faults. Call before opening "emu0". */
RD_EMU_API void rd_emu_reset(int n_slaves);
/* Back to defaults with a mixed line, one kind per slave in bus order,
 * comma separated: drive, coupler (EK1100), do4 (EL2004), di8 (EL1088),
 * coeio (EL1904-like CoE terminal without process data). Like rd_emu_reset it
 * takes effect at the next socket open, and resets every option, so call it
 * first. Returns 0, or -1 for an unknown kind or too many slaves. */
RD_EMU_API int rd_emu_layout(const char *spec);
/* slave -1 = all. Names: fmmu_count, ignore_pdo_remap, refuse_safeop,
 * require_sync0, watchdog_ms, di, position, fault, sdo_silent_index,
 * clear_stats. Bus-wide (slave ignored): power_slave (a do4 slave, -1 = no
 * gating), power_bit (0..3), power_from (first slave behind the contactor),
 * boot_ms (time from power to answering frames). Returns 0, or -1 for an
 * unknown name or a bad power option. */
RD_EMU_API int rd_emu_set(int slave, const char *name, int64_t value);
/* Lose the next `count` frames of one kind (RD_EMU_DROP_*). */
RD_EMU_API void rd_emu_drop(int kind, int count);
RD_EMU_API void rd_emu_get_stats(rd_emu_stats *out);
RD_EMU_API int rd_emu_stats_size(void);

#endif
