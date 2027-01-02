"""A page without the session token: STOP goes out at once, nothing that moves goes out late."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_page import needs_page, page  # noqa: E402

pytestmark = needs_page


@pytest.mark.parametrize("press", ["p.q('.stop').click()", "p.key('keydown', 'Escape', p.d.body)"], ids=["STOP", "Esc"])
def test_stop_from_a_browser_that_is_not_paired_goes_out_at_once(press):
    out = page("""
      const f = new Fake(); const p = await tunePage(f, ['X'], { token: '' });
      %s; await sleep(100);
      const c = f.calls.find((c) => c.path === '/api/stop');
      return { sent: !!c, token: c?.token ?? null, asks: !!p.q('dialog[open]') };""" % press, token="")
    assert out == {"sent": True, "token": None, "asks": False}


def test_cancel_run_from_a_browser_that_is_not_paired_goes_out_at_once():
    sent = page("""
      const f = new Fake(); arm(f, 'X');
      f.state.tune = { running: true, run_id: 'r1', axis: 'X' };
      const p = await openPage({ fake: f, hash: '#/tune', token: '' });
      await sleep(100);
      f.emit({ type: 'tune.started', run_id: 'r1', request: { axes: ['X'], mode: 'sequential', dry_run: false, options: {} }, estimate_s: 60, t: 2 });
      await p.click(/^Cancel/); await sleep(100);
      return posts(f);""", token="")
    assert "tune/cancel" in sent


def test_a_jog_pressed_before_pairing_is_not_sent_when_the_code_is_typed():
    out = page("""
      const f = new Fake(); f.on('POST', /^\\/api\\/pair$/, () => ({ token: 'T2' }));
      const p = await tunePage(f, ['X'], { token: '' });
      const b = jogKey(p, 'X', 1);
      p.fire(b, 'pointerdown'); await sleep(40); p.fire(b, 'pointerup'); await p.until(() => p.q('dialog[open]'));
      await p.type(p.q('dialog[open] input'), 'ABCD-EFGH'); p.fire(p.q('dialog[open] form'), 'submit'); await sleep(150);
      const late = posts(f, /X\\/jog$/);
      p.fire(b, 'pointerdown'); await sleep(60); p.fire(b, 'pointerup');       // pressed again: now it moves
      return { late, again: posts(f, /X\\/jog$/).length };""", token="")
    assert out == {"late": [], "again": 1}


@pytest.mark.parametrize("what,path", [
    ("await p.click(p.qa('#axrow-Y button')[0]);", "axes/Y/arm"),
    ("f.state.bus.stop_latched = true; f.state.bus.stop_reason = 'user stop'; f.push(); await sleep(30); await p.click(/^Clear/);", "clear_stop"),
], ids=["Arm", "Clear stop"])
def test_what_powers_or_frees_the_machine_waits_for_a_second_press(what, path):
    out = page("""
      const f = new Fake(); f.on('POST', /^\\/api\\/pair$/, () => ({ token: 'T2' }));
      const p = await tunePage(f, ['X'], { token: '' });
      const press = async () => { %s };
      await press(); await p.until(() => p.q('dialog[open] input')); await sleep(350);
      await p.type(p.q('dialog[open] input'), 'ABCD-EFGH'); p.fire(p.q('dialog[open] form'), 'submit'); await sleep(150);
      const late = posts(f, /arm|clear/);
      await press(); await sleep(60);
      return { late, again: posts(f, /arm|clear/) };""" % what, token="")
    assert out == {"late": [], "again": [path]}


def test_what_may_go_out_after_the_code_is_typed():
    """Read from the source. A new call belongs here only if it moves and switches nothing."""
    import re
    src = (Path(__file__).resolve().parents[2] / "web" / "src" / "lib" / "api.ts").read_text(encoding="utf-8")
    calls = dict(re.findall(r"\n  (\w+): \(.*?=>\s*(.*?)(?=,\n)", src, re.S))
    assert {n for n, c in calls.items() if c.endswith("'ask')")} == {
        "importLinuxcnc", "saveBackup", "importPresets", "resetLearnedLimits", "addFeedback", "removeFeedback", "refuseProposal",
        "replayLoad", "replayPlay", "replayPause", "replaySeek", "replaySpeed"}
    assert {n for n, c in calls.items() if c.endswith("'now')")} == {"jogKeep", "jogRelease", "stop", "cancelTune"}
    assert "unpaired: Unpaired = 'press'" in src


@pytest.mark.parametrize("when", ["f.state.connected = false; f.state.axes = [];", "f.noFirstState = true;"], ids=["connecting", "before the first state"])
def test_stop_is_sent_whatever_the_page_knows(when):
    """A connect or a scan that is under way, and a page whose socket has not answered yet."""
    sent = page("""
      const f = new Fake(); %s
      const p = await openPage({ fake: f, hash: '#/tune' }); await sleep(80);
      p.q('.stop').click(); await sleep(60);
      return posts(f, /stop/);""" % when)
    assert sent == ["stop"]
