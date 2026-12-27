"""feedback.py: marks on a run and the limits they give, on the recorded mill runs."""

import copy
import json
from pathlib import Path

import pytest

from djr_a6_autotune import feedback
from djr_a6_autotune.engine.config import LEGACY_PROFILES, OneClickConfig, settings_for
from djr_a6_autotune.feedback import FeedbackError, limits_from_feedback

FIXTURES = Path(__file__).resolve().parents[1] / "fixtures" / "feedback"


def load(name):
    return json.loads((FIXTURES / f"{name}.json").read_text())


@pytest.fixture()
def balanced():
    return load("20261209_022318_Y")  # rang audibly, every step read "stable"


@pytest.fixture()
def conservative():
    return load("20261209_022645_Y")


def mark(step, kind="ringing", severity="slight", axis="Y"):
    return {"axis": axis, "step": step, "kind": kind, "severity": severity}


def step_of(run, label):
    return next(m["step"] for m in run["measurements"] if m["label"] == label)


def test_worked_example_slight_ringing_on_the_179_hz_step(balanced):
    n = step_of(balanced, "speed_178.8hz")
    assert n == 12  # the number of 12_speed_178.8hz.csv
    r = limits_from_feedback(balanced, [mark(n)])
    assert r["usable"] and r["step"] == 12 and not r["blind"]
    # Rule A: the speed gain of the step before
    assert r["options"]["speed_gain_max_hz"] == 143.0
    # Rule B: 0.8 x 1.388 % = 1.11 %, as an absolute limit
    assert r["baseline_noise_pct"] == pytest.approx(0.255, abs=0.002)
    assert r["noise_limit_pct"] == pytest.approx(1.11, abs=0.005)
    assert r["options"]["rest_noise_max_pct"] == pytest.approx(1.11, abs=0.005)
    assert set(r["options"]) == {"speed_gain_max_hz", "rest_noise_max_pct"}
    texts = [x["text"] for x in r["reasons"]]
    assert texts[0] == "Speed gain max 143 Hz, step 12 marked"
    assert "1.11 %" in texts[1] and "step 12" in texts[1]
    # preview: the best old step under both limits is the 143 Hz step, 3.9 um
    assert r["preview"]["step"] == 11
    assert r["preview"]["ferr_rms"] * 1000 == pytest.approx(3.88, abs=0.02)
    assert "Estimate" in r["preview"]["text"] and "0.75" in r["preview"]["text"]


def test_bad_backs_off_by_the_profile_margin(balanced):
    r = limits_from_feedback(balanced, [mark(12, severity="bad")])
    assert r["options"]["speed_gain_max_hz"] == pytest.approx(0.55 * 178.8, abs=0.01)
    assert "bad" in r["reasons"][0]["text"]
    slight = limits_from_feedback(balanced, [mark(12)])
    assert r["options"]["speed_gain_max_hz"] < slight["options"]["speed_gain_max_hz"]


def test_limits_only_tighten(balanced, conservative):
    for run in (balanced, conservative):
        caps = settings_for(run["request"].get("options"), run["profile"])  # old runs name a profile
        for m in run["measurements"]:
            r = limits_from_feedback(run, [mark(m["step"])])
            for option, value in r["options"].items():
                if option == "rest_noise_max_pct":
                    assert value > 0  # the tuner takes the lower of it and the profile's limit
                    continue
                allowed = caps[option]
                assert value <= allowed, (m["label"], option)


def test_mark_on_the_position_ladder(balanced):
    n = step_of(balanced, "pos_268.7rads")  # where the 350 Hz line appeared
    r = limits_from_feedback(balanced, [mark(n)])
    assert r["options"]["pos_gain_max_rad_s"] == 223.9
    # 0.8 x 2.93 % is looser than balanced's 1.5 % floor: sent anyway, the tuner keeps the lower one
    assert r["options"]["rest_noise_max_pct"] == pytest.approx(0.8 * 2.93, abs=0.02)
    assert any("run limit was 1.50 %" in t for t in r["notes"])
    assert r["preview"]["label"] == "pos_223.9rads"


def test_two_marks_on_two_ladders(balanced):
    r = limits_from_feedback(balanced, [mark(19), mark(12)])
    assert r["options"]["speed_gain_max_hz"] == 143.0
    assert r["options"]["pos_gain_max_rad_s"] == 223.9
    assert r["step"] == 12
    assert r["noise_limit_pct"] == pytest.approx(1.11, abs=0.005)  # the tighter of the two


def test_neighbouring_marks_walk_back_to_the_last_unmarked_step(balanced):
    r = limits_from_feedback(balanced, [mark(12), mark(11)])
    assert r["options"]["speed_gain_max_hz"] == 114.4


def test_mark_on_the_baseline_gives_no_limit(balanced):
    r = limits_from_feedback(balanced, [mark(step_of(balanced, "baseline_2"))])
    assert not r["usable"] and r["options"] == {} and r["preview"] is None
    assert "is the original gains" in r["notes"][0]


def test_mark_on_the_first_ladder_step_is_blind_and_holds_the_start_gain(balanced):
    n = step_of(balanced, "speed_46.9hz")
    r = limits_from_feedback(balanced, [mark(n)])
    assert r["blind"] and r["options"] == {"speed_gain_max_hz": 37.5}
    assert any("not in the torque signal" in t for t in r["notes"])


def test_mark_on_a_feedforward_or_verify_step_holds_each_gain_below_its_last_raise(balanced):
    for label in ("ff_143.8pct", "verify"):
        r = limits_from_feedback(balanced, [mark(step_of(balanced, label))])
        # speed last raised at step 13 (200 Hz), position at 21 (386.9), the filter to 636 Hz at 22
        assert r["options"]["speed_gain_max_hz"] == 178.8
        assert r["options"]["pos_gain_max_rad_s"] == 322.4
        assert r["options"]["speed_ff_filter_max_hz"] == 318.0
        note = next(t for t in r["notes"] if "raised no loop gain" in t)
        assert "step 13" in note and "step 21" in note and "step 22" in note


def test_feedforward_filter_step_caps_the_filter(balanced):
    n = step_of(balanced, "sff_filter_636hz")
    r = limits_from_feedback(balanced, [mark(n)])
    assert r["options"]["speed_ff_filter_max_hz"] == 318.0


def test_fine_louder_than_a_marked_step_drops_the_noise_limit(balanced):
    # step 13 (200 Hz) measured 1.48 %, louder than step 12 that rang: noise does not tell them apart
    r = limits_from_feedback(balanced, [mark(12), mark(13, kind="fine")])
    assert r["noise_limit_pct"] is None and "rest_noise_max_pct" not in r["options"]
    assert any("no noise limit" in t for t in r["notes"])
    assert r["options"]["speed_gain_max_hz"] == 143.0  # the earlier, marked step still decides the gain
    assert any("before it is marked as a problem" in t for t in r["notes"])
    only_fine = limits_from_feedback(balanced, [mark(13, kind="fine")])
    assert not only_fine["usable"] and only_fine["step"] is None


def test_conservative_run_marked_on_its_last_position_step(conservative):
    n = step_of(conservative, "pos_207.8rads")
    r = limits_from_feedback(conservative, [mark(n)])
    assert r["options"]["pos_gain_max_rad_s"] == 186.6
    assert r["noise_limit_pct"] == pytest.approx(0.8 * 0.704, abs=0.005)  # under conservative's 0.9 %
    assert r["options"]["rest_noise_max_pct"] == pytest.approx(0.563, abs=0.005)


def test_run_without_rest_noise_falls_back_to_the_ceiling(balanced):
    run = copy.deepcopy(balanced)
    for m in run["measurements"]:
        m["metrics"].pop("rest_noise_pct")
    r = limits_from_feedback(run, [mark(12)])
    assert r["options"] == {"speed_gain_max_hz": 143.0}
    assert any("No torque noise reading" in t for t in r["notes"])
    assert r["preview"]["step"] == 11


def test_a_tighter_option_of_the_run_itself_is_respected(balanced):
    run = copy.deepcopy(balanced)
    run["request"]["options"] = {"speed_gain_max_hz": 120.0}
    r = limits_from_feedback(run, [mark(12)])  # 143 Hz is above what that run was allowed
    # Still sent, at the run's own cap: the next run may use another ceiling.
    assert r["options"]["speed_gain_max_hz"] == 120.0
    assert any("run limit is 120" in t for t in r["notes"])


def test_the_noise_limit_does_not_move_with_the_next_baseline(balanced):
    from djr_a6_autotune.engine.tuner import OneClickTuner

    r = limits_from_feedback(balanced, [mark(12)])
    cfg = OneClickConfig(axis="Y", **{**LEGACY_PROFILES["balanced"], **r["options"]})
    engine = OneClickTuner.__new__(OneClickTuner)
    engine.cfg = cfg
    for next_base in (0.1, 0.255, 0.6):
        engine._rest_noise_ref = next_base
        assert engine._rest_noise_limit() == pytest.approx(1.11, abs=0.005), next_base
    engine._rest_noise_ref = 0.1
    cfg.rest_noise_max_pct = 5.0  # looser than the profile: the profile's own limit stays
    assert engine._rest_noise_limit() == pytest.approx(1.5)


def test_marks_are_validated(balanced):
    ok = feedback.clean_mark(balanced, {"axis": "Y", "step": 12, "note": "  started here\n"})
    assert ok["label"] == "speed_178.8hz" and ok["kind"] == "ringing" and ok["severity"] == "slight"
    assert ok["note"] == "started here" and ok["source"] == "ui" and ok["t"]
    assert feedback.clean_mark(balanced, {"axis": "Y", "step": 12, "kind": "fine", "severity": "bad"})["severity"] == "slight"
    assert feedback.clean_mark(balanced, {"axis": "Y", "step": 12}, "mcp")["source"] == "mcp"
    for bad in (
        {"axis": "X", "step": 12},
        {"axis": "Y", "step": 99},
        {"axis": "Y", "step": True},
        {"axis": "Y", "step": "12"},
        {"axis": "Y", "step": 12, "kind": "loud"},
        {"axis": "Y", "step": 12, "severity": "awful"},
        {"axis": "Y", "step": 12, "note": "x" * 281},
        {"axis": "Y", "step": 12, "note": 5},
        "step 12",
    ):
        with pytest.raises(FeedbackError):
            feedback.clean_mark(balanced, bad)
    with pytest.raises(FeedbackError):
        feedback.clean_mark(balanced, {"axis": "Y", "step": 12}, "web")


def test_marks_file_round_trip_and_one_mark_per_step(tmp_path, balanced):
    assert feedback.load_marks(str(tmp_path)) == []
    marks = feedback.put_mark([], feedback.clean_mark(balanced, mark(12)))
    marks = feedback.put_mark(marks, feedback.clean_mark(balanced, mark(12, severity="bad")))
    marks = feedback.put_mark(marks, feedback.clean_mark(balanced, mark(6, kind="fine")))
    assert [(m["step"], m["severity"]) for m in marks] == [(6, "slight"), (12, "bad")]
    feedback.save_marks(str(tmp_path), marks)
    assert feedback.load_marks(str(tmp_path)) == marks
    assert feedback.drop_mark(marks, "Y", 12) == marks[:1]
    (tmp_path / feedback.FILE_NAME).write_text("not json")
    assert feedback.load_marks(str(tmp_path)) == []


def test_step_numbers_come_from_the_capture_files_or_the_order():
    ms = [{"axis": "X", "label": l} for l in ("warmup_1", "baseline", "speed_37.5hz", "speed_37.5hz", "verify")]
    files = {"X": ["01_sweep.csv", "02_warmup_1.csv", "03_baseline.csv", "04_speed_37.5hz.csv",
                   "05_speed_37.5hz.csv", "06_verify.csv", "journal.md"]}
    assert [m["step"] for m in feedback.assign_steps(copy.deepcopy(ms), files)] == [2, 3, 4, 5, 6]
    assert [m["step"] for m in feedback.assign_steps(copy.deepcopy(ms))] == [1, 2, 3, 4, 5]
    stored = copy.deepcopy(ms)
    stored[0]["step"], stored[1]["step"] = 2, 3  # newer runs carry the number; the rest follow on
    assert [m["step"] for m in feedback.assign_steps(stored)] == [2, 3, 4, 5, 6]
    two = [{"axis": "X", "label": "a"}, {"axis": "Y", "label": "a"}, {"axis": "X", "label": "b"}]
    assert [m["step"] for m in feedback.assign_steps(two)] == [1, 1, 2]


def test_a_row_without_a_capture_file_gets_no_step_and_shifts_nothing(balanced):
    ms = [{"axis": "X", "label": l} for l in ("a", "b", "c")]
    files = {"X": ["01_a.csv", "02_c.csv"]}  # b was never saved
    assert [m["step"] for m in feedback.assign_steps(ms, files)] == [1, None, 2]
    run = copy.deepcopy(balanced)
    rows = [m for m in run["measurements"] if m["axis"] == "Y"]
    rows[3]["step"] = None  # a row with no number of its own
    keep = [m["step"] for m in rows]
    assert feedback.steps_of(run, "Y")[4]["step"] == keep[4]  # not renumbered
    r = limits_from_feedback(run, [mark(12)])
    assert r["options"]["speed_gain_max_hz"] == 143.0
