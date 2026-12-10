#!/bin/sh
# DJR A6 Autotune run 20261209_234505_X (no_change)
# Re-applies the tuned gains with the IgH EtherCAT master's command line tool,
# for a machine that normally runs LinuxCNC. The drives already hold these
# values after the run; use this to copy the tune to a spare drive or to put
# it back later. Run it with LinuxCNC's machine power OFF (drives disabled).
# Do NOT put these objects into ethercat-conf.xml: start-up SDOs overwrite
# bench tuning on every launch.
set -e
