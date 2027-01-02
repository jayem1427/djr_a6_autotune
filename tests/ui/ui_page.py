"""Runs the page the app ships (server/static) in node with jsdom, a simulated
browser page, against a scripted server. Skipped without jsdom, which is not one
of the project's own packages:

    cd web && npm install --no-save jsdom      (or DJR_JSDOM=<a node_modules folder>)

It tests the built bundle: run `npm run build` after a change in web/src.
"""
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

import pytest

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
STATIC = ROOT / "djr_a6_autotune" / "server" / "static"
JSDOM = Path(os.environ.get("DJR_JSDOM") or ROOT / "web" / "node_modules")
NODE = shutil.which("node")

needs_page = pytest.mark.skipif(not NODE or not (JSDOM / "jsdom").is_dir(),
                                reason="needs node 22 and jsdom (cd web && npm install --no-save jsdom)")

LIB = r"""
const arm = (f, ...n) => { for (const x of n) { const a = f.ax(x); a.armed = a.enabled = true; } };
// writes the page sent, in order, without /api/
const posts = (f, re = /./) => f.calls.filter((c) => c.method !== 'GET' && re.test(c.path)).map((c) => c.path.replace('/api/', ''));
const tunePage = async (f, armed = [], o = {}) => { arm(f, ...armed);
  const p = await openPage({ fake: f, hash: '#/tune', ...o }); await p.until(() => p.q('.al')); await sleep(40); return p; };
const jogKey = (p, n, dir) => p.qa('#axrow-' + n + ' .jk')[dir < 0 ? 0 : 1];
"""


def page(js, token="T", timeout=60):
    """Runs a scenario (the body of an async function) and returns what it returned."""
    with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
        json.dump({"jsdom": str(JSDOM), "static": str(STATIC), "token": token, "js": LIB + js}, f)
    try:
        r = subprocess.run([NODE, "--no-warnings", str(HERE / "page.mjs"), f.name], capture_output=True, text=True, timeout=timeout)
    finally:
        os.unlink(f.name)
    line = next((x for x in r.stdout.splitlines()[::-1] if x.startswith("RESULT ")), None)
    assert line, f"the page gave no result\n{r.stdout[-2000:]}\n{r.stderr[-2000:]}"
    out = json.loads(line[7:])
    assert out["ok"], out["error"] + "\npage errors: " + "\n".join(out["errors"][:5])
    return out.get("value")
