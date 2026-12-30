"""Run the DJR A6 Autotune UI on runs recorded on a real mill: ``python -m djr_a6_autotune.server.replay``.

``--run-dir PATH`` plays a run folder this app wrote on a machine (``events.json``,
``run.json``) at the speed it was recorded, ready at 0:00 on the Tune page.
Without it, the two runs filmed on 2026-12-30 are offered in the replay bar.
"""

from __future__ import annotations

import argparse

from .app import run
from .replay_service import ReplayService


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="DJR A6 Autotune replaying runs recorded on a mill. No motion.")
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-window", action="store_true", help="do not open a window or browser tab")
    ap.add_argument("--step", type=float, default=0.55, help="seconds per replayed tuning move (quick replay)")
    ap.add_argument("--run-dir", action="append", default=[], metavar="PATH",
                    help="run folder with events.json to play at recorded speed (repeat for more; "
                         "default: the runs filmed on 2026-12-30)")
    ap.add_argument("--speed", type=float, default=1.0, help="live replay speed, 1 = as recorded")
    args = ap.parse_args(argv)
    service = ReplayService(step_s=args.step, run_dirs=args.run_dir or None, speed=args.speed)
    try:
        run(service, host=args.host, port=args.port, open_window=not args.no_window)
    finally:
        service.close()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
