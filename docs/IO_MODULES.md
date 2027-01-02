# I/O modules on the bus (Beckhoff and similar)

Issue #31. Many machines put EtherCAT I/O ahead of the drives: an EK1100
coupler, an EL2004 output terminal, an EL1088 input terminal, an EL1904
safety terminal, and only then the servo drives. Often the drives have no
power at all until one of those outputs closes a contactor. The app handles
that line as follows. Tested on the simulator and on an EtherCAT slave
emulator only: **no real Beckhoff hardware yet.**

## What the scan shows

Every slave is listed in bus order. A slave is a **drive** when it has a CoE
mailbox and its object 0x1000 (device type) says CiA402 (low 16 bits = 402).
A CoE slave whose 0x1000 cannot be read is also treated as a drive, so its
outputs are never switchable. Everything else is an **I/O module**: it is
never offered as an axis, never gets a drive's PDO mapping, and keeps its own
process data. A drive that no axis uses is not an I/O module either: it is
mapped, but nothing can be written to it.

## Drive power output

When the drives sit behind a contactor, the first scan finds only the modules.
The Machine screen then shows **Drive power**: pick the module and output that
closes the contactor, tick **At the machine** (real hardware only), and press
**Switch on and scan**. Connect then:

1. brings the modules that answer to OP and keeps their process data flowing
   (a keeper thread, real-time like the cycle thread),
2. switches the output on,
3. waits until the drives appear and the slave count holds still
   (`power_wait_ms`, default 20 s; `power_settle_ms`, default 1.5 s),
4. adds the drives one by one **without** the usual broadcast reset, which
   would take the modules out of OP and drop the contactor again,
5. configures the drives and takes them to OP as usual. The drives stay
   switched off until an axis is armed.

The output stays on while connected and goes off at disconnect; close then
waits (up to 10 s) until the drives have gone, so the next connect starts
clean. If the drives still answer at connect (running down on their DC link),
connect watches for 3 s and waits for them to go before powering them again.

The setting is saved per network card (`power_outputs` in the setup, at most
8). On real hardware, saving or connecting with drive power outputs that are
not yet saved for that card needs the at-the-machine tick: the output could
be anything on the machine.

**Drives lost while connected** (E-stop opens the contactor, a cable is
pulled): a stop latches at once. Once the drives have been gone for 100 ms
the drive power outputs go **off and stay off** until disconnect, so
releasing the E-stop does not power the drives again by itself. **Clear
stop** then answers "drive power is off after the drives were lost:
disconnect and connect again". A frame glitch shorter than 100 ms keeps the
power on, so the drives ramp down under control. The core only sees lost
drives, not the E-stop itself: an E-stop released so fast that the drives
never left the bus (still running on their DC link) leaves the power on.

Not supported (refused with a message): some drives powered by the output and
others always on; new slaves that come up **ahead** of running modules in bus
order (a junction such as an EK1122 with the drives on a branch).

## Bus layout check

Axes are tied to bus positions. Take a terminal out of the chain (or add one
ahead of the drives) and every drive behind it moves: the Z axis would then
switch on another drive and open the Z brake while the real Z motor is off.
So each good connect records the bus (name, vendor, product code and serial
of each device), and the next connect compares it, from position 0 up to the
highest position the setup uses (axes, second drives, power and brake
outputs). Devices added after that position do not count.

On a difference connect is refused and the Machine screen shows **Bus layout
changed** with each changed position. Check each axis against the new
layout (reassign the drives if they moved), tick **At the machine** (real
hardware), and press **Connect with this layout**: the new layout is then
recorded. With drive power outputs, the modules up to the power and brake
outputs are compared first with nothing switched on, so a power output never
comes on at a position that now holds another module; the drives are
compared after that, in a second step.

The record is written by the app only (`bus_layout` in the setup file; a
PUT or connect body cannot set it). The API answers 409 with
`"code": "bus_layout_changed"`, `changes` and `layout_token`; connect again
with `"accept_bus_layout": "<layout_token>"` (and `"at_machine": true` on
real hardware). The token covers the layout that was shown: a bus changed
again in between is refused again.

Limits: a setup saved by an earlier version has no record, so its first
connect records without comparing: connect once with the bus wired as set
up. Two drives of the same model swapped in the cabling are only seen when
the drives report a serial number (to be checked on a real A6-EC).

## Brake output

A holding brake released by a module output rather than by the drive: axis
row, **More**, **Brake output**. The core switches it:

- **on** only once the drive is enabled and holding, with fresh process data,
  for the release time (default 200 ms) before motion may start,
- **off** before the drive switches off, which keeps holding for the engage
  time (default 200 ms). Disarm and STOP go this way,
- **off at once** on a drive fault, a forced off, or lost process data (3
  cycles; with a brake output the comms stop latches within 3 cycles whatever
  `wkc_error_limit` says),
- never **on** again while a stop is latched. An open brake stays open through
  the stop ramp and closes before the drive switches off.

Times 0 to 2000 ms (0 = 200 ms). A brake output makes STOP switch a vertical
axis off (like the "brake, off on STOP" tick). Not allowed on a ganged axis.

## Spare outputs and inputs

Connected, the Machine screen lists each I/O module with its outputs (with
their role: drive power, axis brake) and inputs, live. Spare outputs switch
with **At the machine** ticked. They go off while a stop is latched and stay
off after it is cleared. Drive power and brake outputs cannot be switched by
hand. Server: `GET /api/io`, `POST /api/io/set {position, bit, on,
at_machine}`; state events carry `io`.

## Simulator

`sim://a6x4?io=3&power=1` (Machine screen, simulator choice **I/O**): an
EK1100-like coupler (0), an EL2004-like 4-output terminal (1), an EL1088-like
8-input terminal (2), then four drives that answer only while output 0 of
module 1 is on. The simulator lets a connect with drive power outputs through
when the drives already answer; the real core refuses the mixed case.

## Command line and API

- `POST /api/scan {interface, power_outputs: [{position, bit}], at_machine}`
- setup fields: `power_outputs: [{position, bit, label}]`; per axis
  `brake_output: {position, bit, label} | null`, `brake_release_ms`,
  `brake_engage_ms`. A connect or save body that leaves them out keeps the
  saved ones (brakes matched by drive).
- C API: `rd_scan_powered`, `rd_open_options.power_outputs`,
  `rd_slave_config.brake_output`, `rd_io_list`, `rd_io_set` (ABI 5).
