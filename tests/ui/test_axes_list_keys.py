"""Walking the axes list with the arrow keys moves no axis."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_page import needs_page, page  # noqa: E402

pytestmark = needs_page


@pytest.mark.parametrize("step", [0, 1], ids=["hold", "1 mm"])
def test_walking_the_axes_list_with_the_down_key_moves_nothing(step):
    sent = page("""
      const f = new Fake(); const p = await tunePage(f, ['X', 'Y', 'Z']);
      if (%d) { await p.click('1'); }
      p.q('#axrow-Y').click(); p.q('#axrow-Y').focus(); await sleep(20);
      p.key('keydown', 'ArrowDown'); await sleep(60); p.key('keyup', 'ArrowDown'); await sleep(60);
      if (p.q('.row.sel').id !== 'axrow-Z') throw new Error('Z was not opened: ' + p.q('.row.sel').id);
      p.key('keydown', 'ArrowDown'); await sleep(60); p.key('keyup', 'ArrowDown'); await sleep(60);
      p.key('keydown', 'ArrowUp'); await sleep(60);
      return posts(f, /jog/);""" % step)
    assert sent == []


def test_left_and_right_still_jog_the_open_axis_from_the_list():
    sent = page("""
      const f = new Fake(); const p = await tunePage(f, ['Z']);
      p.q('#axrow-Z').click(); p.q('#axrow-Z').focus(); await sleep(20);
      p.key('keydown', 'ArrowLeft'); await sleep(60); p.key('keyup', 'ArrowLeft'); await sleep(60);
      return f.calls.filter((c) => /jog/.test(c.path) && !/keep/.test(c.path)).map((c) => [c.path, c.body?.distance]);""")
    assert sent == [["/api/axes/Z/jog", -1], ["/api/axes/Z/jog/release", None]]


def test_the_keyboard_stays_on_the_line_after_arm():
    """The Arm key is gone with the press. Without the focus on the line the next Down would jog Z."""
    out = page("""
      const f = new Fake(); const p = await tunePage(f, ['X', 'Y']);
      f.on('POST', /Z\\/arm$/, () => { arm(f, 'Z'); f.push(); return { ok: true }; });
      const b = p.qa('#axrow-Z button')[0]; b.focus(); await p.click(b); await sleep(80);
      const on = p.d.activeElement.id;
      p.key('keydown', 'ArrowDown'); await sleep(60);
      return { on, sent: posts(f, /jog/) };""")
    assert out == {"on": "axrow-Z", "sent": []}


def test_up_and_down_walk_the_list_from_a_jog_key_too():
    out = page("""
      const f = new Fake(); const p = await tunePage(f, ['X', 'Y', 'Z']);
      p.q('#axrow-Z').click(); jogKey(p, 'Z', 1).focus(); await sleep(20);
      p.key('keydown', 'ArrowUp'); await sleep(60);
      return { open: p.q('.row.sel').id, sent: posts(f, /jog/) };""")
    assert out == {"open": "axrow-Y", "sent": []}


def test_the_keyboard_stays_on_the_line_when_a_stop_takes_its_key_away():
    """STOP turns the jog keys into Arm. After "Arm all" the next Down would jog Z."""
    out = page("""
      const f = new Fake(); const p = await tunePage(f, ['X', 'Z']);
      p.q('#axrow-Z').click(); jogKey(p, 'Z', 1).focus(); await sleep(20);
      const z = f.ax('Z');
      z.armed = z.enabled = false; f.state.bus.stop_latched = true; f.push(); await sleep(60);
      const on = p.d.activeElement.id;
      z.armed = z.enabled = true; f.state.bus.stop_latched = false; f.push(); await sleep(60);
      p.key('keydown', 'ArrowDown'); await sleep(60);
      return { on, sent: posts(f, /jog/) };""")
    assert out == {"on": "axrow-Z", "sent": []}


def test_the_list_does_not_take_the_keyboard_back_from_somewhere_else():
    assert page("""
      const f = new Fake(); const p = await tunePage(f, ['X', 'Z']);
      p.q('#axrow-Z').focus(); await sleep(20); p.q('#axrow-Z').blur(); await sleep(20);
      const x = f.ax('X'); x.armed = x.enabled = false; f.push(); await sleep(60);
      return p.d.activeElement.tagName;""") == "BODY"
