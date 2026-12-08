"""The engine-against-engine bench (djr_a6_autotune/bench.py) on the C simulator."""

from __future__ import annotations

from djr_a6_autotune import bench


def test_bench_runs_two_engines_on_one_plant_and_judges_both():
    plant = next(p for p in bench.PLANTS if p.name == "factory")
    report = bench.run_bench(["ladder", "ladder_notch_limit"], [plant], probes=False, log=lambda *_: None)
    rows = report["rows"]
    assert [r["algorithm"] for r in rows] == ["ladder", "ladder_notch_limit"]
    for r in rows:
        assert "error" not in r, r.get("error")
        assert r["status"] in ("improved", "margin_limited", "no_change")
        for key in ("in_sample", "held_out"):
            assert r[key]["stable"] and r[key]["score"] > 0
        # every engine started from the same drive
        assert r["start"] == rows[0]["start"]
    assert report["verdicts"][0]["in_sample"] in ("ladder", "ladder_notch_limit")
    text = bench.to_markdown(report)
    assert "### factory" in text and "ladder_notch_limit" in text
