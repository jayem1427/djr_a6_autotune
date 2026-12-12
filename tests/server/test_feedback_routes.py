"""Feedback routes against DemoService, and marks on the recorded mill runs in replay."""

import pytest

from djr_a6_autotune.server.replay_service import ReplayService
from server_harness import Harness, run


def test_mark_limits_and_retune_over_http():
    async def go():
        async with Harness() as h:
            await h.connect(arm=["X"])
            run_id = (await h.post("/api/tune", {"axes": ["X"], "profile": "balanced"}))["run_id"]
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            full = await h.get(f"/api/runs/{run_id}")
            steps = [m["step"] for m in full["measurements"]]
            assert steps == list(range(1, len(steps) + 1))  # no capture files in the demo: counted in order
            assert full["feedback"] == [] and full["parent_run"] == ""
            assert (await h.get(f"/api/runs/{run_id}/feedback")) == {"marks": []}

            raised = [m for i, m in enumerate(full["measurements"]) if i and
                      m["gains"]["speed_gain_hz"] > full["measurements"][i - 1]["gains"]["speed_gain_hz"]]
            step = raised[-1]["step"]
            out = await h.post(f"/api/runs/{run_id}/feedback", {"axis": "X", "step": step, "note": "rang"})
            assert out["marks"][0]["step"] == step and out["marks"][0]["source"] == "ui"
            assert (await h.get(f"/api/runs/{run_id}"))["feedback"] == out["marks"]

            limits = await h.get(f"/api/runs/{run_id}/feedback/limits?axis=X")
            assert limits["usable"] and limits["step"] == step and "speed_gain_max_hz" in limits["options"]
            assert limits["reasons"][0]["text"].startswith("Speed gain no higher than")

            # refusals
            await h.post(f"/api/runs/{run_id}/feedback", {"axis": "X", "step": 999}, expect=400)
            await h.post(f"/api/runs/{run_id}/feedback", {"axis": "Q", "step": step}, expect=400)
            await h.post(f"/api/runs/{run_id}/feedback", {"axis": "X", "step": step, "kind": "loud"}, expect=400)
            await h.post(f"/api/runs/{run_id}/feedback", {"axis": "X", "step": step, "source": "mcp", "note": "n" * 300}, expect=400)
            await h.post(f"/api/runs/{run_id}/feedback", [1], expect=400)
            await h.post("/api/runs/nope/feedback", {"axis": "X", "step": 1}, expect=404)
            await h.get("/api/runs/nope/feedback", expect=404)
            await h.get("/api/runs/nope/feedback/limits", expect=404)
            await h.get(f"/api/runs/{run_id}/feedback/limits?axis=Q", expect=404)
            await h.call("DELETE", f"/api/runs/{run_id}/feedback/X/999", expect=404)
            await h.call("DELETE", f"/api/runs/{run_id}/feedback/X/abc", expect=400)
            # a mark from the page is always stored as "ui", whatever the body says
            again = await h.post(f"/api/runs/{run_id}/feedback", {"axis": "X", "step": step, "source": "mcp"})
            assert again["marks"][0]["source"] == "ui"

            # the re-tune is an ordinary run with extra options and a parent
            await h.post("/api/tune", {"axes": ["X"], "profile": "balanced", "options": limits["options"], "parent_run": "nope"}, expect=404)
            await h.post("/api/tune", {"axes": ["X"], "parent_run": 5}, expect=400)
            child = (await h.post("/api/tune", {"axes": ["X"], "profile": "balanced",
                                                "options": limits["options"], "parent_run": run_id}))["run_id"]
            await h.wait_status(lambda s: not s["tune"]["running"], timeout=20)
            assert (await h.get(f"/api/runs/{child}"))["parent_run"] == run_id
            listed = {r["run_id"]: r for r in await h.get("/api/runs")}
            assert listed[child]["parent_run"] == run_id

            gone = await h.call("DELETE", f"/api/runs/{run_id}/feedback/X/{step}")
            assert gone == {"marks": []}
            assert (await h.get(f"/api/runs/{run_id}/feedback/limits"))["usable"] is False
    run(go())


def test_feedback_routes_refuse_another_origin():
    async def go():
        async with Harness() as h:
            runs = await h.get("/api/runs")
            rid = runs[0]["run_id"]
            await h.post(f"/api/runs/{rid}/feedback", {"axis": "Y", "step": 1},
                         headers={"Origin": "http://evil.example"}, expect=403)
            await h.call("DELETE", f"/api/runs/{rid}/feedback/Y/1",
                         headers={"Origin": "http://evil.example"}, expect=403)
    run(go())


@pytest.fixture()
def replay():
    s = ReplayService(step_s=0.0, autostart=False)
    yield s
    s.close()


def test_replay_marks_a_recorded_step_and_previews(replay):
    x = replay.get_run("20261127-233356-X")
    labels = {m["label"]: m["step"] for m in x["measurements"]}
    assert labels["speed_150.0hz"] == 6 and labels["verify"] == 17  # 06_speed_150.0hz.csv, 17_verify.csv
    marks = replay.add_feedback("20261127-233356-X", {"axis": "X", "step": 6})
    assert marks[0]["label"] == "speed_150.0hz"
    limits = replay.feedback_limits("20261127-233356-X")
    assert limits["options"] == {"speed_gain_max_hz": 125.0}
    # that recording has no torque trace, so there is no noise limit, and it says so
    assert limits["noise_limit_pct"] is None and any("no torque noise reading" in n for n in limits["notes"])
    assert limits["preview"]["step"] == 5 and "estimate" in limits["preview"]["text"]
    assert replay.get_run("20261127-233356-X")["feedback"] == marks
    assert replay.remove_feedback("20261127-233356-X", "X", 6) == []
    with pytest.raises(KeyError):
        replay.remove_feedback("20261127-233356-X", "X", 6)
    with pytest.raises(ValueError):
        replay.add_feedback("20261127-233356-X", {"axis": "X", "step": 99})
