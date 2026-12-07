# Test fixture: a real LinuxCNC config

A snapshot (2026-12-07) of the Lemontart EtherCAT mill's LinuxCNC config, from
<https://github.com/jayem1427/lemontart_lcnc_config>: the INI, the HAL files it
loads, and `ethercat-conf.xml`. The LinuxCNC import tests read it
(`tests/service/test_linuxcnc_import.py`, `tests/service/test_cli.py`).

Nothing here is used by the app itself. Do not edit these files to make a test
pass: they stand in for a config the importer has never seen.
