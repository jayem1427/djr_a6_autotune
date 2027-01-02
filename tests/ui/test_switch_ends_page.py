"""The Machine page never saves a limit switch as certain at an end that nobody set."""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from ui_page import needs_page, page  # noqa: E402

from djr_a6_autotune.server.app import setup_from_dict  # noqa: E402
from djr_a6_autotune.service import settle_sides  # noqa: E402

pytestmark = needs_page

MACHINE = """
const sw = (side, side_dir = 1) => ({ bit: 2, active_high: true, side, label: '', source_slave: null, side_dir });
const machine = async (axes) => {
  const f = new Fake(); f.setup.axes = axes; f.setup.interface = f.state.interface = 'sim://a6x4'; f.state.sim = true;
  f.state.axes = axes.map((a) => axis(a.name, a.slave));
  f.on('PUT', /setup/, (c) => ({ setup: c.body, warnings: [] }));
  const p = await openPage({ fake: f, hash: '#/setup' }); await sleep(60);
  p.more = async (i) => { const b = p.qa('button').filter((b) => /^(More|Less)/.test(b.textContent.trim())); if (/^More/.test(b[i].textContent.trim())) { await p.click(b[i]); await sleep(30); } };
  p.select = async (label, value) => { const el = p.qa('label.field').find((l) => l.textContent.includes(label)).querySelector('select'); el.value = value; p.fire(el, 'change'); await sleep(20); };
  p.save = async () => { await p.click(/^Save/); await sleep(80);
    const go = p.qa('dialog[open] button').filter((b) => !/cancel|close|back/i.test(b.textContent)); if (go.length) { await p.click(go.at(-1)); await sleep(150); }
    return f.calls.filter((c) => c.method === 'PUT').at(-1).body; };
  return p; };
"""


def settled(body):
    """(name, drive, side) of every switch as the service takes what the page sent."""
    setup = setup_from_dict(body)
    settle_sides(setup)
    return [(a.name, d, li.side + (", for sure" if li.side == "both" and li.side_dir else "")) for a in setup.axes
            for d, ins in [(a.slave, a.limit_inputs)] + [(f.slave, f.limit_inputs) for f in a.followers] for li in ins]


GANTRY = "axisSetup('X', 0, { racking_limit: 0.2, followers: [{ slave: 1, direction: -1, limit_inputs: [sw('neg', -1)] }] })"


def test_a_split_gantry_keeps_its_switch_and_loses_the_end_when_reversed():
    body = page(MACHINE + "const p = await machine([%s]); await p.click(/^Split/); await sleep(40); return await p.save();" % GANTRY)
    assert settled(body) == [("Y", 1, "pos")]  # the same switch, on an axis that now runs the other way
    body = page(MACHINE + """const p = await machine([%s]); await p.click(/^Split/); await sleep(40);
      await p.more(1); await p.click('Reversed'); await sleep(20); return await p.save();""" % GANTRY)
    assert settled(body) == [("Y", 1, "both")]


@pytest.mark.parametrize("then,side", [("", "both"), ("await p.click('Normal');", "neg"), ("await p.select('Stops', 'neg');", "neg"),
                                       ("await p.select('Stops', 'both');", "both, for sure")],
                         ids=["reversed", "and back", "and the end set again", "and both ends chosen"])
def test_a_direction_changed_on_the_page(then, side):
    body = page(MACHINE + """const p = await machine([axisSetup('X', 0, { limit_inputs: [sw('neg')] })]);
      await p.more(0); await p.click('Reversed'); await sleep(20); %s await sleep(20); return await p.save();""" % then)
    assert settled(body) == [("X", 0, side)]


def test_the_end_of_a_second_drives_switch_can_be_set():
    body = page(MACHINE + """const p = await machine([axisSetup('X', 0, { racking_limit: 0.2, followers: [{ slave: 1, direction: -1, limit_inputs: [sw('both', -1)] }] })]);
      await p.more(0); await p.select('Input 3', 'pos'); return await p.save();""")
    assert settled(body) == [("X", 1, "pos")]


@pytest.mark.parametrize("turn,side", [("", "neg"), ("await p.more(1); await p.click('Reversed');", "both")], ids=["as it was", "turned first"])
def test_joining_two_drives_carries_the_ends_over(turn, side):
    body = page(MACHINE + """const p = await machine([axisSetup('X', 0), axisSetup('Y', 1, { limit_inputs: [sw('neg')] })]);
      %s await sleep(20); await p.click('Join two drives'); await sleep(30); await p.click(/^Join drives/); await sleep(30); return await p.save();""" % turn)
    assert settled(body) == [("X", 1, side)]


def test_joining_keeps_a_switch_that_is_wired_to_another_drive():
    body = page(MACHINE + """const far = { ...sw('pos'), source_slave: 3 };
      const p = await machine([axisSetup('X', 0), axisSetup('Y', 1, { limit_inputs: [far, { ...sw('neg'), bit: 1, source_slave: 1 }] })]);
      await p.click('Join two drives'); await sleep(30); await p.click(/^Join drives/); await sleep(30); return await p.save();""")
    assert [(li["bit"], li["side"], li["source_slave"]) for li in body["axes"][0]["followers"][0]["limit_inputs"]] == [(2, "pos", 3), (1, "neg", None)]
