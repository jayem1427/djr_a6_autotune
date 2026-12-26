"""Find two drives that share one beam (a gantry) from a push by hand.

With the drives off, pushing a gantry beam turns both motors. Their encoder
counts then change together: by about the same amount, at the same moments.
This watches the raw counts of every drive that is off and reports each such
pair, with the direction of the second drive relative to the first (+1 the
same way, -1 mirrored, as ``Follower.direction`` takes it).

It only suggests: the Machine screen offers to join the pair, the person
decides. Nothing here moves or writes anything.
"""

from __future__ import annotations

from collections import deque
from dataclasses import dataclass
from typing import Deque, Dict, Iterable, List, Optional, Tuple

WINDOW_S = 2.0  # how far back the samples reach
KEEP_S = 20.0  # a found pair stays offered this long after it last moved
MIN_SAMPLES = 2
MIN_CORR = 0.9  # increments must line up this well (|r|)
MAX_RATIO = 1.6  # and their sizes differ by at most this factor
DEFAULT_MIN_COUNTS = 2000.0  # about 0.15 mm on a 13107 counts/mm axis


@dataclass
class PairFound:
    leader: int  # the lower bus position
    follower: int
    direction: int  # +1 same count direction, -1 mirrored
    travel_counts: float  # the smaller of the two moves, counts
    last_t: float

    def as_dict(self, now: float) -> dict:
        return {
            "slaves": [self.leader, self.follower],
            "direction": self.direction,
            "age_s": round(max(0.0, now - self.last_t), 1),
        }


def _corr(a: List[float], b: List[float]) -> float:
    n = len(a)
    if n < 1:
        return 0.0
    # Increments, not means removed: a push is mostly one direction, and a
    # drive at rest has increments near 0, which must not correlate.
    saa = sum(x * x for x in a)
    sbb = sum(y * y for y in b)
    if saa <= 0.0 or sbb <= 0.0:
        return 0.0
    return sum(x * y for x, y in zip(a, b)) / (saa * sbb) ** 0.5


class GangDetector:
    """Feed it the raw counts of the drives that are off; read ``pairs``."""

    def __init__(self) -> None:
        self._hist: Dict[int, Deque[Tuple[float, float]]] = {}
        self._found: Dict[Tuple[int, int], PairFound] = {}

    def reset(self) -> None:
        self._hist.clear()
        self._found.clear()

    def feed(self, t: float, counts: Dict[int, float], min_counts: Optional[Dict[int, float]] = None) -> None:
        """One sample per drive at time ``t`` (seconds). Drives left out (on,
        armed, already ganged) lose their history, so they are never paired."""
        for s in list(self._hist):
            if s not in counts:
                del self._hist[s]
        for s, c in counts.items():
            h = self._hist.setdefault(s, deque())
            if h and t <= h[-1][0]:
                continue  # same status poll seen twice
            h.append((t, float(c)))
            while h and t - h[0][0] > WINDOW_S:
                h.popleft()
        self._check(t, min_counts or {})
        for key in [k for k, p in self._found.items() if t - p.last_t > KEEP_S]:
            del self._found[key]

    def _check(self, t: float, min_counts: Dict[int, float]) -> None:
        slaves = sorted(s for s, h in self._hist.items() if len(h) >= MIN_SAMPLES)
        moved: Dict[int, float] = {}
        for s in slaves:
            h = self._hist[s]
            vals = [c for _, c in h]
            span = max(vals) - min(vals)
            if span >= float(min_counts.get(s, DEFAULT_MIN_COUNTS)):
                moved[s] = span
        ms = sorted(moved)
        for i, a in enumerate(ms):
            for b in ms[i + 1:]:
                da, db = self._increments(a, b)
                if len(da) < 1:
                    continue
                r = _corr(da, db)
                if abs(r) < MIN_CORR:
                    continue
                big, small = max(moved[a], moved[b]), min(moved[a], moved[b])
                if small <= 0.0 or big / small > MAX_RATIO:
                    continue
                self._found[(a, b)] = PairFound(a, b, 1 if r > 0 else -1, small, t)

    def _increments(self, a: int, b: int) -> Tuple[List[float], List[float]]:
        """Increments over the times both drives were sampled."""
        ha = {round(tt, 4): c for tt, c in self._hist[a]}
        hb = {round(tt, 4): c for tt, c in self._hist[b]}
        ts = sorted(set(ha) & set(hb))
        da = [ha[t1] - ha[t0] for t0, t1 in zip(ts, ts[1:])]
        db = [hb[t1] - hb[t0] for t0, t1 in zip(ts, ts[1:])]
        return da, db

    def pairs(self, now: float, exclude: Iterable[int] = ()) -> List[dict]:
        """Pairs found, newest first. A drive in two pairs (three moved at
        once) is reported in neither: that push did not single out a beam."""
        ex = set(exclude)
        found = [p for p in self._found.values() if p.leader not in ex and p.follower not in ex]
        seen: Dict[int, int] = {}
        for p in found:
            seen[p.leader] = seen.get(p.leader, 0) + 1
            seen[p.follower] = seen.get(p.follower, 0) + 1
        found = [p for p in found if seen[p.leader] == 1 and seen[p.follower] == 1]
        return [p.as_dict(now) for p in sorted(found, key=lambda p: -p.last_t)]
