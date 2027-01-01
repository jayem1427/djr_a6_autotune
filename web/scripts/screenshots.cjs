// Drives the UI and saves one PNG per screen and viewport.
//
// Two passes. The replay pass runs on ReplayService: tuning runs recorded on
// a real mill (djr_a6_autotune/replay_data). It takes every screen those
// recordings have data for: drive parameters, the tune run, the run history.
// The simulator pass runs on DemoService and takes the rest: scan, set up, jog,
// limits, the parameter write dialog, the rigidity readout and Compare. The
// app pass runs the real service on its simulated drives, for fast capture.
//
//   npm run build && npm run screenshots            -> ../docs/screenshots/
//   node scripts/screenshots.cjs --out .shots       -> scratch folder
//   node scripts/screenshots.cjs --only tune        -> just the names containing "tune"
//
// Needs Playwright with Chromium, and Python with the djr_a6_autotune package deps.
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const os = require('os');
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const OUT = path.resolve(opt('--out', path.join(__dirname, '..', '..', 'docs', 'screenshots')));
const ONLY = opt('--only', '');
const ROOT = path.resolve(__dirname, '..', '..');
const VIEWPORTS = [{ w: 1920, h: 1080 }, { w: 1366, h: 768 }].filter((v) => !opt('--width') || String(v.w) === opt('--width'));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Tune: open an axis in the position panel, arm it, hold + for `hold` x 0.1 s
// (a jog away from the arm point), and set its zero there. Setting the zero ticks it.
async function position(page, axis, hold = 0) {
  await page.locator(`#axrow-${axis}`).click();
  const arm = page.getByRole('button', { name: `Arm ${axis}`, exact: true });
  if (await arm.count()) { await arm.click(); await sleep(900); }
  if (hold) {
    await page.getByRole('group', { name: 'Jog mode, every axis' }).getByRole('button', { name: 'Hold', exact: true }).click();
    const b = await page.getByRole('button', { name: `Hold to jog ${axis} positive` }).boundingBox();
    await page.mouse.move(b.x + b.width / 2, b.y + b.height / 2);
    await page.mouse.down(); await sleep(hold * 100); await page.mouse.up(); await sleep(600);
  }
  await page.getByRole('button', { name: 'Set zero here' }).click();
  await sleep(500);
}

// Apply changes? at the end of a run that wrote gains (issue #18): keep them all.
async function answerApply(page) {
  const b = page.getByRole('button', { name: /^(Apply to|Put previous gains back)/ });
  if (await b.count()) { await b.first().click(); await sleep(600); }
}

// Shots the replay pass owns. The simulator pass still walks these screens, to reach the later ones.
const FROM_REPLAY = new Set(['06-params', '08a-tune-arm', '08-tune-setup', '09-tune-confirm', '10-tune-running',
  '10b-tune-ladder-keyboard', '11-tune-finished', '12-runs']);

// The server never serves its session token; a browser pairs with the code it
// prints. Pair once per server and give every page that token for its tab.
let pairedToken = null;
async function pairedContext(browser, opts) {
  const ctx = await browser.newContext(opts);
  if (pairedToken) await ctx.addInitScript((t) => sessionStorage.setItem('djr-token', t), pairedToken);
  return ctx;
}

async function withServer(port, fn, module = 'demo') {
  const argv = module === 'app' ? ['-m', 'djr_a6_autotune.cli', 'serve', '--sim', '--no-window', '--port', String(port)]
    : ['-m', `djr_a6_autotune.server.${module}`, '--no-window', '--port', String(port), '--step', '0.3'];
  const home = fs.mkdtempSync(path.join(os.tmpdir(), 'djr-shots-'));
  const py = spawn('python3', argv, { cwd: ROOT, stdio: 'pipe', env: { ...process.env, DJR_A6_AUTOTUNE_HOME: home } });
  let err = '';
  let out = '';
  py.stderr.on('data', (d) => (err += d));
  py.stdout.on('data', (d) => (out += d));
  try {
    for (let i = 0; i < 60; i++) {
      try { if ((await fetch(`http://127.0.0.1:${port}/api/status`)).ok && /pairing code: (\S+)/.test(out)) break; } catch { /* not up yet */ }
      await sleep(250);
      if (i === 59) throw new Error('server did not start: ' + err);
    }
    const code = out.match(/pairing code: (\S+)/)[1];
    const paired = await fetch(`http://127.0.0.1:${port}/api/pair`, {
      method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }),
    });
    pairedToken = (await paired.json()).token;
    await fn(`http://127.0.0.1:${port}`);
  } finally { py.kill(); await sleep(300); fs.rmSync(home, { recursive: true, force: true }); }
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  let port = 8790;
  for (const vp of VIEWPORTS) {
    await withServer(port++, async (base) => {
      const ctx = await pairedContext(browser, { viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
      const page = await ctx.newPage();
      const problems = [];
      page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()); });
      page.on('pageerror', (e) => problems.push(String(e)));
      const shot = async (name) => {
        if (FROM_REPLAY.has(name) || (ONLY && !name.includes(ONLY))) return;
        await sleep(350);
        const file = path.join(OUT, `${name}-${vp.w}.png`);
        await page.screenshot({ path: file });
        const over = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
        console.log(`${path.basename(file)}${over ? '   !! horizontal overflow' : ''}`);
      };
      const go = async (id) => { await page.goto(`${base}/#/${id}`); await sleep(250); };
      const click = (name, o = {}) => page.getByRole('button', { name, ...o }).first().click();

      // 0. First open: one thing to do
      await page.goto(base + '/');
      await page.getByRole('button', { name: 'Scan for drives' }).waitFor();
      await shot('00-start');

      // 1. Scan: tries each interface, stops at the one with drives
      // (one of them unknown), connects, and shows the axes on the same screen
      await click('Scan for drives');
      await page.getByRole('heading', { name: 'Machine' }).waitFor();
      await sleep(600);
      await shot('01-machine');
      await page.locator('summary', { hasText: 'Machine and bus' }).click();
      await shot('01b-machine-bus');
      await page.locator('summary', { hasText: 'Machine and bus' }).click();

      // 2. The simulator, connected: one plain way in, the SIMULATOR ribbon while it is open
      await click('Disconnect');
      await click('New scan');
      await shot('00b-start-after-disconnect');
      await click('Try the simulator');
      await page.getByRole('heading', { name: 'Machine' }).waitFor();
      await sleep(600);
      await shot('03-setup');

      // 3. Machine: Save and open Tune goes on to Tune (no warnings to read first, issue #21)
      await click('Save and open Tune');
      await page.getByRole('heading', { name: 'Tune' }).waitFor();
      await go('setup');
      await page.getByRole('heading', { name: 'Machine' }).waitFor();
      // one axis open with everything else: limit switches, speeds, test move
      await page.getByRole('button', { name: /^More/ }).first().click();
      await page.locator('summary', { hasText: 'Speed and acceleration' }).click();
      await shot('03c-setup-more');
      await page.getByRole('button', { name: /^More/ }).first().click();
      // a change the bus has to be reopened for: the prompt, then back out
      await page.locator('summary', { hasText: 'Machine and bus' }).click();
      await page.getByLabel('Bus cycle').selectOption('2000');
      await click('Save and open Tune');
      await page.getByText('Takes effect only when the bus is reopened').waitFor();
      await shot('03b-setup-reconnect');
      await click('Back');
      await click('Discard');
      await sleep(300);

      // 4. Jog: arm all, move X, run a test move
      await go('jog');
      await click('Arm all');
      await sleep(500);
      const pick = (group, value) => page.getByRole('group', { name: group }).getByRole('button', { name: value, exact: true }).click();
      await pick('X jog mode', '1 mm');
      await pick('X jog speed', 'Fast');
      await pick('Y jog mode', '1 mm');
      await page.getByRole('button', { name: 'Jog X positive by 1 mm' }).click();
      await sleep(800);
      await page.getByRole('button', { name: 'Jog Y positive by 1 mm' }).click();
      await pick('Axis to watch', 'X');
      await click('Run test move, X');
      await page.locator('.res').waitFor({ timeout: 15000 });
      await sleep(400);
      await shot('04-jog');

      // 5. Limits: press a switch, which latches a stop
      await go('limits');
      await sleep(2500);
      await click('Press Y end stops');
      await page.getByText('Stop latched').first().waitFor();
      await sleep(400);
      await shot('05-limits');
      await click('Release Y end stops');
      await click('Clear stop');
      await sleep(300);

      // 6. Drive parameters: two edits pending
      await go('params');
      await page.locator('#p-C01\\.01').waitFor();
      await page.locator('#p-C01\\.01').fill('45');
      await page.locator('#p-C01\\.00').fill('110');
      await shot('06-params');
      await click('Write…');
      await shot('07-params-confirm');
      await click('Back');
      await click('Discard');

      // 7. Tune: set up, confirm, run, finish
      await go('tune');
      await go('jog'); await click('Disarm all'); await sleep(400);
      // the rigidity readout, a developer tool: the drive has to be off
      await go('params');
      await page.locator('summary', { hasText: 'Developer tools' }).click();
      await click('Read presets…');
      await page.getByRole('dialog').getByRole('button', { name: 'Read presets', exact: true }).click();
      await page.getByRole('heading', { name: 'Rigidity presets, X' }).waitFor({ timeout: 60000 });
      await shot('13-rigidity-readout');
      await go('tune');
      for (const n of ['Z', 'A']) await page.getByLabel(`Tune ${n}`).uncheck();
      await position(page, 'X', 12);
      await shot('08a-tune-arm');
      await position(page, 'Y', 0);
      await sleep(500);
      await shot('08-tune-setup');
      await page.getByText('At the machine').click();
      await shot('09-tune-confirm');
      await click('Start run');
      await page.getByText('Notch 3', { exact: false }).first().waitFor({ timeout: 60000 }).catch(() => {});
      await page.waitForFunction(() => /notch|Position gain\s*\d/.test(document.querySelector('.timeline')?.textContent ?? '') &&
        document.querySelector('li.now')?.textContent?.includes('Position'), null, { timeout: 60000 }).catch(() => {});
      await sleep(900);
      await shot('10-tune-running');
      // the ladder from the keyboard: focus it and step back one
      await page.getByRole('listbox').focus();
      await page.keyboard.press('ArrowLeft');
      await shot('10b-tune-ladder-keyboard');
      await page.getByText(/^Run (complete|ended)/).waitFor({ timeout: 120000 });
      await sleep(500);
      await shot('11-tune-finished');
      // Apply changes? with Y unticked: the previous gains go back on Y
      const yTick = page.getByRole('group', { name: 'Drives to apply the new gains to' }).getByRole('checkbox').nth(1);
      if (await yTick.count()) { await yTick.uncheck(); await shot('11a-tune-apply-choice'); await yTick.check(); }
      await answerApply(page);
      await shot('11d-tune-applied');

      // 7b. Compare: the old gains against the new ones, back to back
      await page.getByRole('link', { name: 'Compare with previous' }).click();
      await page.getByText('Compare plan: X, 2 sets').waitFor();
      await page.getByLabel('Name for the gains').fill('Balanced tune');
      await shot('13-compare-setup');
      await click('Run compare');
      await page.getByText('At the machine').click();
      await click('Start motion');
      await page.getByRole('button', { name: 'Write to drive' }).first().waitFor({ timeout: 120000 });
      await page.locator('.result').scrollIntoViewIfNeeded();
      await page.evaluate(() => document.querySelector('.result')?.scrollIntoView({ block: 'start' }));
      await sleep(600);
      await shot('14-compare-result');

      // 7c. Engine compare: tune with each from the same start, then judge
      await page.evaluate(() => window.scrollTo(0, 0));
      await click('Tuning engines');
      await page.getByText('Gain ladder, notch', { exact: false }).first().click().catch(() => {});
      await page.getByText(/Compare plan: X, \d engines?/).waitFor();
      await sleep(400);
      await shot('15-engines-setup');
      await click('Run engine compare');
      await page.getByText('At the machine').click();
      await click('Start motion');
      await page.getByText('Run records in History').waitFor({ timeout: 120000 });
      await page.evaluate(() => document.querySelector('.result')?.scrollIntoView({ block: 'start' }));
      await sleep(600);
      await shot('16-engines-result');

      // 7d. Circle: X and Y together, live following error of each beside the polar plot (issue #17)
      await go('tune');
      if (await page.getByRole('button', { name: 'New run' }).count()) await click('New run');
      await page.getByRole('button', { name: 'Circle' }).click().catch(() => {});
      await page.getByText('Match lags').click().catch(() => {});
      await sleep(800);
      await shot('18a-circle-setup');
      await page.getByText('At the machine').click();
      await click('Start run');
      await page.locator('.errs canvas').waitFor({ timeout: 20000 });
      await sleep(6000);
      await shot('18b-circle-running');
      await page.getByText(/^Run (complete|ended)/).waitFor({ timeout: 180000 });
      await sleep(600);
      await shot('18c-circle-finished');
      await answerApply(page);
      await click('New run');

      // 8. Runs
      await go('runs');
      await page.getByRole('heading', { name: 'History' }).waitFor();
      await sleep(500);
      await shot('12-runs');

      if (problems.length) console.log('console problems:', [...new Set(problems)].slice(0, 8));
      await ctx.close();
    });
  }
  for (const vp of VIEWPORTS) await withServer(port++, (base) => replayPass(browser, base, vp), 'replay');
  for (const vp of VIEWPORTS) await withServer(port++, (base) => appPass(browser, base, vp), 'app');
  await browser.close();
}

// The screens that recordings from a real mill can fill.
async function replayPass(browser, base, vp) {
  const ctx = await pairedContext(browser, { viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  const problems = [];
  page.on('console', (m) => { if (m.type() === 'error') problems.push(m.text()); });
  page.on('pageerror', (e) => problems.push(String(e)));
  const shot = async (name) => {
    if (ONLY && !name.includes(ONLY)) return;
    await sleep(350);
    const file = path.join(OUT, `${name}-${vp.w}.png`);
    await page.screenshot({ path: file });
    const over = await page.evaluate(() => document.documentElement.scrollWidth > window.innerWidth);
    console.log(`${path.basename(file)}${over ? '   !! horizontal overflow' : ''}`);
  };
  const go = async (id) => { await page.goto(`${base}/#/${id}`); await sleep(250); };
  const click = (name, o = {}) => page.getByRole('button', { name, ...o }).first().click();
  const finished = async () => { await page.getByText(/^Run (complete|ended)/).waitFor({ timeout: 120000 }); await sleep(500); };
  const start = async () => {
    await page.getByText('At the machine').click();
  };

  // The replay bus: the three drives of the mill the runs were recorded on
  await page.goto(base + '/');
  await click('Scan for drives');
  await page.waitForURL(/#\/(setup|tune)/); // connected, and moved on by itself
  await go('setup');
  await page.getByRole('heading', { name: 'Machine' }).waitFor();
  await sleep(600);
  await shot('20-replay-connect');

  // Drive parameters as read from the X drive before its run
  await go('params');
  await page.locator('#p-C01\\.01').waitFor();
  await shot('06-params');

  // Tune X then Y: the two runs of 2026-11-27
  await go('tune');
  await position(page, 'X', 0);
  await shot('08a-tune-arm');
  await position(page, 'Y', 0);
  await sleep(500);
  await shot('08-tune-setup');
  await start();
  await shot('09-tune-confirm');
  await click('Start run');
  await page.waitForFunction(() => document.querySelector('li.now')?.textContent?.includes('Position'), null, { timeout: 60000 });
  await sleep(1000);
  await page.getByRole('group', { name: 'Mark step as ringing' }).waitFor();
  await shot('10-tune-running');
  await page.getByRole('listbox').focus();
  await page.keyboard.press('ArrowLeft');
  await shot('10b-tune-ladder-keyboard');
  await finished();
  await shot('11-tune-finished');
  await page.locator('summary', { hasText: 'Gains and measurements' }).click();
  await shot('11b-tune-finished-details');
  await answerApply(page);
  await click('New run');

  // Z on its own: the run whose result was later undone by ear
  await go('jog'); await click('Disarm all'); await sleep(400);
  await go('tune');
  await page.getByLabel('Tune X').uncheck();
  await page.getByLabel('Tune Y').uncheck();
  await position(page, 'Z', 0);
  await sleep(300);
  await start();
  await click('Start run');
  await finished();
  await shot('11c-tune-finished-z');
  await answerApply(page);
  await click('New run');

  // History: the runs just replayed, then the recorded ones as they were filed
  await go('runs');
  await page.getByText('Measurements').waitFor();
  await sleep(500);
  await shot('12-runs');
  for (const [name, id] of [
    ['12b-runs-x-recorded', '20261127-233356-X'],     // X, improved 65 %
    ['12c-runs-z-reverted', '20261127-233710-Z'],     // Z, engine put the old gains back
    ['12d-runs-y-fault', '20261127-232720-Y'],        // Y, drive faulted on the first step
    ['12e-runs-x-july', '20260712-172935-X'],         // X in July, engine v1.0, high-frequency noise
  ]) {
    await go(`runs/${id}`);
    await page.getByText(id).first().waitFor();
    await page.getByText('Measurements').waitFor();
    await sleep(500);
    await shot(name);
  }

  if (problems.length) console.log('replay console problems:', [...new Set(problems)].slice(0, 8));
  await ctx.close();
}

// Fast capture needs the real service: the demo has no bus to reopen.
async function appPass(browser, base, vp) {
  const ctx = await pairedContext(browser, { viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
  const page = await ctx.newPage();
  if (ONLY && !'17-fast-capture'.includes(ONLY)) return ctx.close();
  await page.goto(base + '/');
  await page.getByRole('button', { name: /Try the simulator|Scan for drives/ }).last().click();
  await page.waitForURL(/#\/(setup|tune)/);
  await page.goto(`${base}/#/params`);
  await page.locator('summary', { hasText: 'Developer tools' }).click();
  await page.getByRole('button', { name: 'Open fast capture' }).click();
  await page.getByText('At the machine').click();
  await page.getByRole('button', { name: 'Start capture' }).click();
  await page.getByText('Missed frames').waitFor({ timeout: 120000 });
  await sleep(600);
  const file = path.join(OUT, `17-fast-capture-${vp.w}.png`);
  await page.screenshot({ path: file });
  console.log(path.basename(file));
  await ctx.close();
}

main().catch((e) => { console.error(e); process.exit(1); });
