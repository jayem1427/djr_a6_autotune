#!/bin/sh
# DJR A6 Autotune run 20261210_004846_X (improved)
# Re-applies the tuned gains with the IgH EtherCAT master's command line tool,
# for a machine that normally runs LinuxCNC. The drives already hold these
# values after the run; use this to copy the tune to a spare drive or to put
# it back later. Run it with LinuxCNC's machine power OFF (drives disabled).
# Do NOT put these objects into ethercat-conf.xml: start-up SDOs overwrite
# bench tuning on every launch.
set -e

# Axis X (slave 0, StepperOnline A6-EC)
ethercat download -p 0 -t uint16 0x2000 0x07 100  # C00.06 load inertia ratio = 100 %
ethercat download -p 0 -t uint16 0x2001 0x03 300  # C01.02 1st speed integral time = 3 ms
ethercat download -p 0 -t uint16 0x2000 0x05 0  # C00.04 auto-tuning mode = 0
ethercat download -p 0 -t uint16 0x2001 0x49 1000  # C01.48 3rd notch depth = 100 %
ethercat download -p 0 -t uint16 0x2001 0x47 8000  # C01.46 3rd notch frequency = 8000 Hz
ethercat download -p 0 -t uint16 0x2001 0x48 0  # C01.47 3rd notch width = 0 %
ethercat download -p 0 -t uint16 0x2001 0x01 2500  # C01.00 1st position loop gain = 250 rad/s
ethercat download -p 0 -t uint16 0x2001 0x16 1250  # C01.15 speed FF filter = 1250 Hz
ethercat download -p 0 -t uint16 0x2001 0x15 1000  # C01.14 speed FF percent = 100 %
ethercat download -p 0 -t uint16 0x2001 0x14 1  # C01.13 speed FF source = 1
ethercat download -p 0 -t uint16 0x2001 0x02 1200  # C01.01 1st speed loop gain = 120 Hz
ethercat download -p 0 -t uint16 0x2001 0x18 0  # C01.17 torque FF percent = 0 %
ethercat download -p 0 -t uint16 0x2001 0x04 720  # C01.03 1st torque filter = 720 Hz
