# Feedback fixtures

Two Y runs recorded on the mill on 2026-12-09, from branch `field-data/mill-2026-12-09`
(`mill-2026-12-09/runs/<id>`): `20261209_022318_Y` (balanced, rang audibly) and
`20261209_022645_Y` (conservative).

Each file is the run's `run.json` plus its measurements in the shape `GET /api/runs/{id}`
returns. Traces and spectra are dropped. `step` is the number of the step's capture file.
The app did not store `rest_noise_pct` on that date: it was computed from each step's
1 kHz capture with `engine.tracking.rest_torque_noise`.
