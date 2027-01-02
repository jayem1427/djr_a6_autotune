"""A held jog ends when the key is let go, whatever happened to the page meanwhile."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_page import needs_page, page  # noqa: E402

pytestmark = needs_page

KEEPS = """
// true while the page still renews a held jog: that is what keeps the axis moving
const renews = async (f) => { const n = posts(f, /keep/).length; await sleep(500); return posts(f, /keep/).length > n; };
"""


@pytest.mark.parametrize("touch", [
    "p.q('#axrow-Y').click()",                                      # open another axis
    "p.fire(jogKey(p, 'Y', 1), 'pointerdown', { pointerId: 7 })",   # press another axis' jog key
    "p.q('#axrow-Z').click()",                                      # a vertical one: other arrow keys apply there
], ids=["line", "jog key", "vertical"])
def test_arrow_jog_ends_when_another_axis_is_touched_and_the_key_let_go(touch):
    out = page(KEEPS + """
      const f = new Fake(); const p = await tunePage(f, ['X', 'Y', 'Z']);
      p.key('keydown', 'ArrowRight', p.d.body); await p.until(() => posts(f, /X\\/jog$/).length);
      const moving = await renews(f);
      %s; await sleep(30);
      p.key('keyup', 'ArrowRight', p.d.body); await sleep(60);
      return { moving, still: await renews(f), sent: posts(f, /jog/) };""" % touch)
    assert out["moving"], "the test did not start a jog"
    assert not out["still"], out["sent"]
    assert "axes/X/jog/release" in out["sent"]


def test_opening_another_axis_ends_the_jog_before_the_key_is_up():
    assert page(KEEPS + """
      const f = new Fake(); const p = await tunePage(f, ['X', 'Y']);
      p.key('keydown', 'ArrowRight', p.d.body); await p.until(() => posts(f, /X\\/jog$/).length);
      p.q('#axrow-Y').click(); await sleep(60);
      return await renews(f);""") is False


def test_a_stop_that_takes_the_held_key_away_leaves_the_jog_keys_usable():
    """STOP turns the row into "Arm": the held key is gone and never hears the release."""
    out = page(KEEPS + """
      const f = new Fake(); let on = true;
      f.on('POST', /jog\\/keep$/, () => ({ ok: on }));
      const p = await tunePage(f, ['X']);
      p.fire(jogKey(p, 'X', 1), 'pointerdown'); await p.until(() => posts(f, /keep/).length);
      on = false; const x = f.ax('X'); x.armed = x.enabled = false; f.push(); await sleep(400);
      const after = await renews(f);
      on = true; x.armed = x.enabled = true; f.push(); await sleep(30);
      const n = posts(f, /X\\/jog$/).length;
      p.fire(jogKey(p, 'X', 1), 'pointerdown'); await sleep(60); p.fire(jogKey(p, 'X', 1), 'pointerup');
      return { after, pressed: posts(f, /X\\/jog$/).length - n };""")
    assert out == {"after": False, "pressed": 1}


@pytest.mark.parametrize("gone", [
    "p.key('keydown', 'Meta', p.d.body)",       # Cmd: macOS reports no key-up of an arrow key held with it
    "p.fire(p.d.body, 'contextmenu')",          # a menu takes the key-up with it
    "p.key('keyup', '6', p.d.body)",              # an arrow of the number block, Num Lock pressed meanwhile
    "p.w.dispatchEvent(new p.w.Event('blur'))",
    "p.w.location.hash = '#/setup'",
    "Object.defineProperty(p.d, 'hidden', { value: true }); p.d.dispatchEvent(new p.w.Event('visibilitychange'))",
], ids=["Cmd", "menu", "Num Lock", "window left", "other screen", "page hidden"])
def test_an_arrow_jog_ends_when_its_key_up_could_get_lost(gone):
    assert page(KEEPS + """
      const f = new Fake(); const p = await tunePage(f, ['X']);
      p.key('keydown', 'ArrowRight', p.d.body); await p.until(() => posts(f, /X\\/jog$/).length);
      %s; await sleep(60);
      return await renews(f);""" % gone) is False


def test_a_long_press_on_a_touch_screen_goes_on_through_its_menu_event():
    assert page(KEEPS + """
      const f = new Fake(); const p = await tunePage(f, ['X']); const b = jogKey(p, 'X', 1);
      p.fire(b, 'pointerdown'); await p.until(() => posts(f, /X\\/jog$/).length);
      p.fire(b, 'contextmenu'); await sleep(60);
      return await renews(f);""") is True


@pytest.mark.parametrize("up", ["pointerup", "pointercancel"])
def test_a_pointer_let_go_anywhere_ends_its_jog(up):
    assert page(KEEPS + """
      const f = new Fake(); const p = await tunePage(f, ['X']);
      p.fire(jogKey(p, 'X', 1), 'pointerdown'); await p.until(() => posts(f, /X\\/jog$/).length);
      p.fire(p.d.body, '%s'); await sleep(60);
      return await renews(f);""" % up) is False


def test_a_key_let_go_before_the_server_answers_is_released_after_it():
    """The release overtook the jog on its way: it has to go out once more, or only the lease ends it."""
    sent = page(KEEPS + """
      const f = new Fake(); f.on('POST', /X\\/jog$/, async () => { await sleep(120); return { ok: true }; });
      const p = await tunePage(f, ['X']);
      p.key('keydown', 'ArrowRight', p.d.body); await sleep(30); p.key('keyup', 'ArrowRight', p.d.body); await sleep(250);
      return posts(f, /X\\/jog/);""")
    assert sent == ["axes/X/jog", "axes/X/jog/release", "axes/X/jog/release"]
