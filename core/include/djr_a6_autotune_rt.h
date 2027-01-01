/* SPDX-License-Identifier: GPL-3.0-or-later
 *
 * DJR A6 Autotune real-time core: flat C ABI.
 *
 * One handle (rd_bus) owns an EtherCAT master (SOEM) or a simulated bus
 * ("sim://a6xN") and one cyclic thread. Everything a caller passes in or gets
 * back is plain data in the structs below, so the library can be driven from
 * ctypes. No function here may be called from a signal handler.
 *
 * Conventions
 *   - "slave" arguments are 0-based bus positions (SlaveConfig.position).
 *   - Positions are encoder counts. Commands are double (the core rounds to
 *     int32 for 0x607A). Velocities are counts/s, torque is raw 0x6077.
 *   - Functions return RD_OK (0) or a negative rd_status. After a failure,
 *     rd_last_error() returns a message for the calling thread.
 *   - All functions are safe to call from several non-real-time threads.
 */
#ifndef DJR_A6_AUTOTUNE_RT_H
#define DJR_A6_AUTOTUNE_RT_H

#include <stdint.h>

#ifdef __cplusplus
extern "C" {
#endif

#if defined(_WIN32)
#  if defined(DJR_A6_AUTOTUNE_RT_BUILD)
#    define RD_API __declspec(dllexport)
#  elif defined(DJR_A6_AUTOTUNE_RT_STATIC)
#    define RD_API
#  else
#    define RD_API __declspec(dllimport)
#  endif
#else
#  define RD_API __attribute__((visibility("default")))
#endif

#define RD_ABI_VERSION 5

#define RD_MAX_SLAVES 16       /* configured drives per bus */
#define RD_MAX_PDO_ENTRIES 24  /* per direction, per drive */
#define RD_MAX_LIMIT_INPUTS 8  /* per drive */
#define RD_MAX_GANGS 4         /* ganged axes (two drives on one machine axis) per bus */
#define RD_MAX_RACKING_COUNTS 1e7 /* largest racking limit accepted (76 turns of a 17-bit encoder) */
#define RD_MAX_STARTUP_SDO_BYTES 32
#define RD_MAX_IO 32           /* I/O modules (couplers, terminals) tracked per bus */
#define RD_MAX_POWER_OUTPUTS 8 /* outputs held on while the bus is open (drive power) */
#define RD_NAME_LEN 128
#define RD_REASON_LEN 160

typedef struct rd_bus rd_bus; /* opaque */

typedef enum rd_status {
    RD_OK = 0,
    RD_ERR_ARG = -1,         /* bad argument */
    RD_ERR_STATE = -2,       /* not possible in the current state (busy, not enabled, ...) */
    RD_ERR_TIMEOUT = -3,
    RD_ERR_IO = -4,          /* bus / adapter failure */
    RD_ERR_REFUSED = -5,     /* a safety check refused the request */
    RD_ERR_STOPPED = -6,     /* a stop is latched: rd_clear_stop() first */
    RD_ERR_NOMEM = -7,
    RD_ERR_SDO = -8,         /* SDO abort or mailbox failure */
    RD_ERR_FAULT = -9,       /* drive is in fault */
    RD_ERR_UNSUPPORTED = -10 /* not built in / not available on this bus */
} rd_status;

/* What a mapped PDO entry means to the core. Same names as contracts.py. */
typedef enum rd_role {
    RD_ROLE_NONE = 0,
    /* RxPDO (master -> drive) */
    RD_ROLE_CONTROLWORD = 1,
    RD_ROLE_TARGET_POSITION = 2,
    RD_ROLE_MODES_OF_OPERATION = 3,
    RD_ROLE_TORQUE_OFFSET = 4,
    /* TxPDO (drive -> master) */
    RD_ROLE_STATUSWORD = 16,
    RD_ROLE_POSITION_ACTUAL = 17,
    RD_ROLE_VELOCITY_ACTUAL = 18,
    RD_ROLE_TORQUE_ACTUAL = 19,
    RD_ROLE_FOLLOWING_ERROR = 20,
    RD_ROLE_DIGITAL_INPUTS = 21,
    RD_ROLE_MODES_DISPLAY = 22
} rd_role;

typedef enum rd_limit_side { RD_SIDE_NEG = 0, RD_SIDE_POS = 1, RD_SIDE_BOTH = 2 } rd_limit_side;

/* Why the core stopped everything (rd_bus_snapshot.stop_code). */
typedef enum rd_stop_code {
    RD_STOP_NONE = 0,
    RD_STOP_USER = 1,       /* rd_stop_all() */
    RD_STOP_COMMS = 2,      /* working counter / frame loss / slave left OP */
    RD_STOP_DRIVE_FAULT = 3,/* statusword bit 3 */
    RD_STOP_LIMIT = 4,      /* limit input while moving toward it */
    RD_STOP_SOFT_LIMIT = 5,
    RD_STOP_FERR = 6,       /* host following-error trip */
    RD_STOP_HEARTBEAT = 7,  /* host stopped calling rd_heartbeat(); drives get disabled */
    RD_STOP_DRIVE_DISABLED = 8, /* a drive left "operation enabled" on its own, or one side of a
                                 * ganged axis was enabled without the other for 50 ms */
    RD_STOP_INTERNAL = 9,
    RD_STOP_OBSTRUCTION = 10,/* the axis stopped moving while the command went on (hard stop, crash);
                              * that drive is disabled at once so it stops pushing */
    RD_STOP_RACKING = 11     /* the two drives of a ganged axis drifted apart (rd_set_gang) */
} rd_stop_code;

typedef struct rd_pdo_entry {
    uint16_t index;
    uint8_t subindex;
    uint8_t bits;  /* 8, 16 or 32 */
    int32_t role;  /* rd_role */
} rd_pdo_entry;

typedef struct rd_startup_sdo {
    uint16_t index;
    uint8_t subindex;
    uint8_t size; /* bytes used in data, 1..RD_MAX_STARTUP_SDO_BYTES */
    uint8_t data[RD_MAX_STARTUP_SDO_BYTES]; /* little endian, as sent */
} rd_startup_sdo;

typedef struct rd_limit_input {
    uint8_t bit;         /* bit number in the digital_inputs PDO word */
    uint8_t active_high; /* 1: input level 1 means "on the switch" */
    uint8_t side;        /* rd_limit_side */
    uint8_t source;      /* 0 = this drive's own inputs; n = the digital_inputs word of the drive at
                          * bus position n - 1 (a switch wired to another drive). That drive must be
                          * configured on this bus with digital_inputs mapped. */
} rd_limit_input;

/* One output bit of an I/O module (EL2004 ...): bus position of the module
 * and the bit number in its own output image (0 = first output). */
typedef struct rd_io_bit {
    int32_t position;
    int32_t bit;
} rd_io_bit;

typedef struct rd_slave_config {
    int32_t position; /* 0-based bus position */
    int32_t n_rx;
    int32_t n_tx;
    int32_t n_startup_sdos;
    rd_pdo_entry rx[RD_MAX_PDO_ENTRIES]; /* written to 0x1600, assigned in 0x1C12 */
    rd_pdo_entry tx[RD_MAX_PDO_ENTRIES]; /* written to 0x1A00, assigned in 0x1C13 */
    const rd_startup_sdo *startup_sdos;  /* written in PREOP, before the PDO mapping */
    int32_t dc_sync0_shift_ns;           /* SYNC0 shift after the cycle boundary */
    int32_t n_limit_inputs;
    rd_limit_input limit_inputs[RD_MAX_LIMIT_INPUTS];
    int32_t has_soft_min;
    int32_t has_soft_max;
    double soft_min_counts;
    double soft_max_counts;
    double max_step_counts;      /* max |command change| per cycle, 0 = no check */
    double ferr_trip_counts;     /* host following-error trip, 0 = off */
    double stop_decel_counts_s2; /* decel of the stop ramp, 0 = derive from the trajectory */
    /* Holding brake released by an I/O module output (issue #31). The output
     * is on only while the drive is in operation enabled, was asked to be,
     * and has been for brake_release_ms; until then the drive does not count
     * as enabled (rd_enable waits, rd_play refuses). A commanded disable turns
     * the output off first and keeps the drive holding for brake_engage_ms.
     * A stop, fault or loss of the bus turns it off at once. */
    int32_t brake_enable;        /* 1 = brake_output is this drive's brake release */
    rd_io_bit brake_output;
    int32_t brake_release_ms;    /* 0 = 200 */
    int32_t brake_engage_ms;     /* 0 = 200 */
} rd_slave_config;

typedef struct rd_open_options {
    uint32_t struct_size;         /* sizeof(rd_open_options), for ABI checking */
    int32_t cycle_us;             /* bus cycle, 250..20000 */
    int32_t rt_priority;          /* SCHED_FIFO priority 1..99, 0 = do not ask for real-time */
    int32_t cpu_affinity;         /* CPU for the cyclic thread, -1 = leave alone */
    int32_t lock_memory;          /* 1 = try mlockall */
    int32_t heartbeat_timeout_ms; /* 0 = default 500 */
    int32_t wkc_error_limit;      /* consecutive bad cycles before a comms stop, 0 = default 3 */
    int32_t limit_debounce_cycles;/* cycles a limit input must be active, 0 = from limit_debounce_us */
    int32_t ferr_delay_cycles;    /* command delay used for cmd-pos when 0x60F4 is not mapped, -1 = default 2 */
    int32_t dc_enable;            /* 1 = distributed clocks + SYNC0 (default), 0 = free run */
    int32_t dc_lock_window_ns;    /* host/reference phase error accepted before OP, 0 = default 100000 */
    int32_t dc_lock_timeout_ms;   /* 0 = default 5000 */
    int32_t state_timeout_ms;     /* SAFEOP / OP transition timeout, 0 = default 10000 */
    int32_t sim_fast;             /* sim only: run captures/moves as fast as possible */
    int32_t limit_debounce_us;    /* limit input filter time, 0 = default 5000 (at least 2 cycles) */
    int32_t no_enable;            /* 1 = bus check: go to OP and exchange data, refuse every enable */
    /* Outputs of I/O modules held on for as long as the bus is open, typically
     * the contactor that powers the drives (issue #31). When a configured
     * drive is not on the bus yet, rd_open first brings the modules that are
     * there to OP, switches these outputs on and waits up to power_wait_ms for
     * the drives to appear (the slave count steady for power_settle_ms). The
     * drives are then added without resetting the modules, so the outputs
     * stay on. rd_close switches them off (the modules leave OP). */
    int32_t n_power_outputs;
    rd_io_bit power_outputs[RD_MAX_POWER_OUTPUTS];
    int32_t power_wait_ms;        /* 0 = default 20000 */
    int32_t power_settle_ms;      /* 0 = default 1500 */
    int32_t reserved[6];
} rd_open_options;

typedef struct rd_interface_info {
    char name[RD_NAME_LEN];        /* pass to rd_open / rd_scan */
    char description[RD_NAME_LEN];
    char mac[24];
    int32_t is_sim;
} rd_interface_info;

typedef struct rd_slave_info {
    int32_t position;
    uint32_t vendor_id;
    uint32_t product_code;
    uint32_t revision;
    uint32_t serial;
    int32_t has_dc;
    int32_t al_state; /* EtherCAT AL state: 1 INIT, 2 PREOP, 3 BOOT, 4 SAFEOP, 8 OP (+0x10 = error) */
    char name[64];
    int32_t has_coe;      /* 1 = has a CoE mailbox (every CiA402 drive has one) */
    uint32_t device_type; /* 0x1000 device type, 0 = not read (no CoE or no answer);
                           * low 16 bits 402 (0x192) = CiA402 drive */
    int32_t out_bits;     /* size of its output image in bits (I/O modules), 0 = none or unknown */
    int32_t in_bits;
} rd_slave_info;

/* An I/O module on an open bus: every slave that is not a configured drive. */
typedef struct rd_io_status {
    int32_t position;
    int32_t out_bits;     /* bits in its output image (only the first 32 are reachable) */
    int32_t in_bits;
    uint32_t outputs;     /* output bits as last sent, bit 0 = first output */
    uint32_t inputs;      /* input bits as last received */
    uint32_t power_mask;  /* outputs held on (rd_open_options.power_outputs) */
    uint32_t brake_mask;  /* outputs driven by a drive's brake (rd_slave_config.brake_output) */
    uint32_t user_mask;   /* outputs set with rd_io_set */
} rd_io_status;

typedef struct rd_axis_snapshot {
    int32_t position;     /* bus position */
    int32_t enabled;      /* operation enabled and commanded by the core */
    int32_t fault;        /* statusword bit 3 */
    int32_t busy;         /* trajectory playing or stop ramp running */
    int32_t tracking;     /* 1 = drive off, command follows actual position */
    int32_t limit_neg;    /* a "neg" or "both" limit input is active */
    int32_t limit_pos;
    int32_t modes_display;/* 0x6061 if mapped, else -128 */
    uint32_t statusword;
    uint32_t controlword;
    uint32_t di_word;
    int32_t pos_counts;
    int32_t torque_raw;
    int32_t ferr_counts;  /* 0x60F4 if mapped, else delayed command - position */
    int32_t brake_released; /* 1 = its brake output is on (always 0 without one) */
    int32_t axis_reserved;
    double cmd_counts;
    double vel_counts_s;
    char last_error[RD_REASON_LEN];
} rd_axis_snapshot;

typedef struct rd_bus_snapshot {
    int32_t open;
    int32_t in_op;
    int32_t sim;
    int32_t cycle_us;
    int64_t cycle_count;
    int32_t wkc_ok;
    int32_t wkc;
    int32_t wkc_expected;
    int32_t rt_scheduled;   /* 1 = cyclic thread runs SCHED_FIFO */
    int32_t memory_locked;
    int32_t dc_active;
    int64_t wkc_errors;     /* total cycles with a bad working counter */
    int64_t overruns;       /* cycles that started more than one period late */
    double jitter_us_max;   /* wake-up lateness, last ~8 s */
    double jitter_us_rms;
    double jitter_us_max_ever;
    double exec_us_max;     /* worst time spent in one cycle, last ~8 s */
    double dc_error_ns;     /* host loop phase error to the reference clock */
    double dc_error_ns_max; /* largest |phase error|, last ~8 s */
    int32_t no_enable;      /* opened as a bus check: drives cannot be enabled */
    int32_t limit_debounce_cycles; /* filter length in use */
    int32_t stop_latched;
    int32_t stop_code;      /* rd_stop_code */
    int32_t play_active;
    int32_t n_axes;
    int64_t heartbeat_age_ms;
    char stop_reason[RD_REASON_LEN];
    char rt_note[RD_REASON_LEN]; /* why real-time setup was not complete, "" if fine */
    rd_axis_snapshot axes[RD_MAX_SLAVES];
    int32_t n_io;
    int32_t io_reserved;
    rd_io_status io[RD_MAX_IO];
} rd_bus_snapshot;

typedef enum rd_play_state { RD_PLAY_NONE = 0, RD_PLAY_ACTIVE = 1, RD_PLAY_DONE = 2 } rd_play_state;

typedef struct rd_play_status {
    int32_t state;       /* rd_play_state */
    int32_t aborted;
    int32_t n_capture_slaves;
    int32_t reserved;
    int64_t rows;        /* rows captured so far (final when state == RD_PLAY_DONE) */
    int64_t pre_rows;    /* rows before the first trajectory sample */
    int64_t run_rows;    /* length of the longest trajectory */
    int64_t post_rows;
    int64_t first_cycle; /* bus cycle_count of row 0 */
    int64_t last_cycle;  /* bus cycle_count of the last row */
    int32_t capture_slaves[RD_MAX_SLAVES];
    char abort_reason[RD_REASON_LEN];
} rd_play_status;

/* A ganged axis: two drives on one machine axis (rd_set_gang). */
typedef struct rd_gang_status {
    int32_t leader;           /* bus position of the first drive: the one every call names */
    int32_t follower;         /* bus position of the second drive */
    int32_t sign;             /* +1 / -1: follower counts move with this sign relative to the leader */
    int32_t offsets_latched;  /* 1 = the racking reference is taken (rd_set_gang / rd_gang_rebase) */
    double racking_counts;    /* (posA - offA) - sign * (posB - offB), now, powered or not */
    double racking_peak_counts; /* largest |racking| since the gang was last enabled */
    double limit_counts;
} rd_gang_status;

/* ---- library ---------------------------------------------------------- */

RD_API const char *rd_version(void);     /* "djr_a6_autotune_rt x.y.z (soem v2.0.1)" */
RD_API int rd_abi_version(void);
RD_API int rd_has_ethercat(void);        /* 0 = built sim-only */
RD_API const char *rd_last_error(void);  /* message of the last failure in this thread */
/* which: 0 rd_slave_config, 1 rd_open_options, 2 rd_bus_snapshot, 3 rd_axis_snapshot,
 * 4 rd_play_status, 5 rd_interface_info, 6 rd_slave_info, 7 rd_startup_sdo, 8 rd_limit_input,
 * 9 rd_gang_status, 10 rd_io_status */
RD_API int rd_sizeof(int which);

/* ---- discovery -------------------------------------------------------- */

/* Network adapters plus the simulator entries. Returns the number written. */
RD_API int rd_list_interfaces(rd_interface_info *out, int max);
/* Brings the slaves to PREOP, reads their identity, puts them back to INIT.
 * Never goes to OP. Returns the slave count or a negative rd_status. */
RD_API int rd_scan(const char *ifname, rd_slave_info *out, int max);
/* rd_scan with the drive power on: brings the modules that answer to OP,
 * switches opt->power_outputs on, waits for more slaves to appear (as
 * rd_open does), lists every slave, then takes the bus back to INIT, which
 * switches the outputs off again. opt may be NULL or have no power outputs:
 * then it is rd_scan. */
RD_API int rd_scan_powered(const char *ifname, const rd_open_options *opt, rd_slave_info *out, int max);
/* Is another EtherCAT master (IgH / LinuxCNC) holding the bus? Returns 1 and
 * fills msg with what was found and how to release it, 0 when clear.
 * rd_scan and rd_open call this themselves and fail with RD_ERR_REFUSED.
 * ifname may be NULL or "" to check the machine as a whole. Linux only
 * (always 0 elsewhere and for "sim://"). */
RD_API int rd_master_conflict(const char *ifname, char *msg, int len);

/* ---- lifetime --------------------------------------------------------- */

RD_API void rd_default_options(rd_open_options *opt);
/* Configures the drives (PDO mapping, startup SDOs, CSP), starts the cyclic
 * thread and brings the bus to OP. NULL on failure (see rd_last_error). */
RD_API rd_bus *rd_open(const char *ifname, const rd_slave_config *slaves, int n_slaves,
                       const rd_open_options *opt);
/* Stops motion, disables every drive, leaves OP, stops the thread, frees. */
RD_API void rd_close(rd_bus *bus);

RD_API int rd_snapshot(rd_bus *bus, rd_bus_snapshot *out);
RD_API int rd_heartbeat(rd_bus *bus);
/* Zeroes the timing statistics (jitter, execution time, DC phase error,
 * overruns, working counter errors) so the next snapshots describe only what
 * happens from now on, not the bring-up. */
RD_API int rd_reset_stats(rd_bus *bus);

/* ---- SDO (non-real-time thread, any time after rd_open) --------------- */

/* *size: in = buffer capacity, out = bytes read. */
RD_API int rd_sdo_read(rd_bus *bus, int slave, uint16_t index, uint8_t subindex, void *buf, int *size);
RD_API int rd_sdo_write(rd_bus *bus, int slave, uint16_t index, uint8_t subindex, const void *data,
                        int size);

/* ---- drive state ------------------------------------------------------ */

/* Blocks until "operation enabled" or fails. The command is latched to the
 * actual position before the drive is enabled and held afterwards. */
RD_API int rd_enable(rd_bus *bus, int slave, int timeout_ms);
RD_API int rd_disable(rd_bus *bus, int slave, int timeout_ms);
RD_API int rd_fault_reset(rd_bus *bus, int slave, int timeout_ms);
/* CiA402 quick stop (controlword 0x0002): the drive brakes with its own ramp
 * and ends disabled. Latches a user stop. */
RD_API int rd_quick_stop(rd_bus *bus, int slave);
/* Controlled stop of everything, latched. */
RD_API int rd_stop_all(rd_bus *bus, const char *reason);
RD_API int rd_clear_stop(rd_bus *bus);

/* ---- limits ----------------------------------------------------------- */

RD_API int rd_set_soft_limits(rd_bus *bus, int slave, int has_min, double min_counts, int has_max,
                              double max_counts);
RD_API int rd_set_limit_inputs(rd_bus *bus, int slave, const rd_limit_input *inputs, int n);
RD_API int rd_set_ferr_trip(rd_bus *bus, int slave, double counts);
RD_API int rd_set_max_step(rd_bus *bus, int slave, double counts_per_cycle);
RD_API int rd_set_stop_decel(rd_bus *bus, int slave, double counts_s2);
/* Lets a move start while a "both" limit input is active, to drive off the
 * switch: every step must be <= step_counts and the move trips again when it
 * has travelled max_distance_counts with the input still active. 0/0 = never. */
RD_API int rd_set_limit_creep(rd_bus *bus, int slave, double step_counts, double max_distance_counts);

/* Stall ("obstruction") detector, per drive. During a move the core compares
 * how far the command and the measured position went over the last window_us.
 * Once the axis has followed the command in the current stretch of motion, it
 * counts as stalled while the command still moves at least min_move_counts
 * per window, the position moves less than a quarter of that, and the torque
 * (when mapped) keeps one sign without falling. Stalled for hold_us: every
 * drive stops, the stalled one is disabled, and RD_STOP_OBSTRUCTION is
 * latched. A following-error trip that happens while stalled is reported as
 * an obstruction too. An oscillating (badly tuned) axis reverses its torque
 * and keeps moving, so it never matches. A move that starts already against
 * a stop is not classified: the following-error trip catches it.
 * Defaults: 20000 us, 10000 us, 32 counts. min_move_counts = 0 switches the
 * detector off for that drive; window_us / hold_us = 0 keep the default. */
RD_API int rd_set_stall(rd_bus *bus, int slave, int window_us, int hold_us, double min_move_counts);

/* ---- ganged axes ------------------------------------------------------ */

/* Ties two drives into one machine axis. From then on, until rd_clear_gang:
 *   - rd_enable(leader) enables both or neither; rd_enable(follower) is refused.
 *     Neither drive is sent "enable operation" until both are switched on and
 *     in CSP; then both get it in the same cycle. One side enabled alone for
 *     more than 50 ms switches both off and latches RD_STOP_DRIVE_DISABLED.
 *   - rd_disable / rd_quick_stop on either drive acts on both in the same
 *     cycle. A quick stop of a gang is the core's own stop ramp for both
 *     (one ramp, in step), then both are switched off after 200 ms at rest.
 *   - rd_play takes a trajectory for the leader only. The follower plays its
 *     mirror, target_B[k] = cmdB_at_start + sign * (traj[k] - traj[0]), with
 *     every per-sample check. A play that names the follower is refused.
 *   - racking = (posA - offA) - sign * (posB - offB). The reference offA/offB
 *     is the position of both drives when rd_set_gang ran (both off) and is
 *     kept across disable and enable; rd_gang_rebase takes it again.
 *     rd_enable is refused (RD_ERR_REFUSED) while |racking| > limit.
 *   - While either drive is powered (enable requested, operation enabled,
 *     quick stop active or fault reaction) |racking| > limit latches
 *     RD_STOP_RACKING (or, when another stop is latched already, is written to
 *     both drives' last_error): both ramp down together, hold 200 ms and are
 *     switched off. Above 2x the limit both are switched off at once.
 *   - A stop ramps both drives on one ramp, the leader's, clamped so that
 *     neither crosses its soft limit: the pair always stays in step.
 *   - When one drive faults, leaves "operation enabled" on its own or is
 *     disabled by the stall detector, the other is switched off in the same
 *     cycle.
 *   - SDO writes are not gated: rd_sdo_write to either drive goes through.
 * follower_sign is +1 or -1. Both drives must be disabled and at rest, and in
 * no other gang. 0 < racking_limit_counts <= RD_MAX_RACKING_COUNTS. */
RD_API int rd_set_gang(rd_bus *bus, int leader, int follower, int follower_sign, double racking_limit_counts);
/* Both drives disabled. */
RD_API int rd_clear_gang(rd_bus *bus, int leader);
/* Allowed while enabled and holding, refused while the gang moves. Loosening
 * it is refused while a RD_STOP_RACKING stop is latched. */
RD_API int rd_set_racking_limit(rd_bus *bus, int leader, double racking_limit_counts);
/* Takes the racking reference again from where both drives are now: racking
 * becomes 0. Both drives must be off and at rest. Use it after squaring the
 * axis by hand, or after homing both sides. */
RD_API int rd_gang_rebase(rd_bus *bus, int leader);
RD_API int rd_gang_status_get(rd_bus *bus, int leader, rd_gang_status *out);
/* Every registered gang. Returns the number written. */
RD_API int rd_gang_list(rd_bus *bus, rd_gang_status *out, int max);

/* ---- I/O modules ------------------------------------------------------ */

/* Couplers and I/O terminals on the bus (every slave that is not a
 * configured drive). Returns the number written. */
RD_API int rd_io_list(rd_bus *bus, rd_io_status *out, int max);
/* Switches one output of an I/O module. Refused for a drive-power output or a
 * brake output: those belong to the core. */
RD_API int rd_io_set(rd_bus *bus, int position, int bit, int value);

/* ---- motion + capture ------------------------------------------------- */

/* Starts n trajectories on the same cycle. traj[i] holds lens[i] absolute
 * targets, one per cycle, for drive slaves[i]. Captures capture_slaves
 * (NULL/0 = every configured drive) from pre_s before the first sample to
 * post_s after the last. The data is copied; the caller may free it at once.
 * n = 0 is a capture at rest of pre_s + post_s seconds. For a ganged axis name
 * the leader only: the follower moves with it and is added to the capture. */
RD_API int rd_play(rd_bus *bus, const int32_t *slaves, const double *const *traj, const int64_t *lens,
                   int n, double pre_s, double post_s, const int32_t *capture_slaves, int n_capture,
                   int64_t *play_id);
RD_API int rd_play_status_get(rd_bus *bus, int64_t play_id, rd_play_status *out);
/* RD_OK when done, RD_ERR_TIMEOUT when still running after timeout_ms. */
RD_API int rd_play_wait(rd_bus *bus, int64_t play_id, int timeout_ms);
/* Controlled decel ramp, then hold. Does not latch a stop. */
RD_API int rd_play_abort(rd_bus *bus, int64_t play_id, const char *reason);
/* Copies the capture of one drive. Any output pointer may be NULL. Each
 * array needs room for `capacity` values; returns the row count. */
RD_API int64_t rd_play_read(rd_bus *bus, int64_t play_id, int slave, double *cmd, double *pos,
                            double *vel, double *torque, double *ferr, uint32_t *di, int64_t capacity);
RD_API int rd_play_free(rd_bus *bus, int64_t play_id);

/* ---- simulator only --------------------------------------------------- */

/* Places a switch on DI `bit` of a simulated drive: the input reads
 * active_level while lo_counts <= position <= hi_counts. slot 0..7. */
RD_API int rd_sim_set_limit_switch(rd_bus *bus, int slave, int slot, int bit, double lo_counts,
                                   double hi_counts, int active_level);
RD_API int rd_sim_clear_limit_switches(rd_bus *bus, int slave);
/* Plant parameters by name, see docs/CORE.md ("Simulator"). "sim://gantry"
 * is four drives of which 0 and 1 are the two ends of one beam. slave -1,
 * "play_start_gap_ms" (tests only): rd_play pauses this long between its
 * gang check and the start. */
RD_API int rd_sim_set_param(rd_bus *bus, int slave, const char *name, double value);
RD_API int rd_sim_get_param(rd_bus *bus, int slave, const char *name, double *value);
/* Drops the next `cycles` frames (working counter 0), to test comms loss. */
RD_API int rd_sim_drop_frames(rd_bus *bus, int cycles);

#ifdef __cplusplus
}
#endif

#endif /* DJR_A6_AUTOTUNE_RT_H */
