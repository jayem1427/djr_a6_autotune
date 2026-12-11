// Drives the UI and saves one PNG per screen and viewport.
//
// Two passes. The replay pass runs on ReplayService: tuning runs recorded on
// a real mill (djr_a6_autotune/replay_data). It takes every screen those
// recordings have data for: drive parameters, the tune run, the run history.
// The simulator pass runs on DemoService and takes the rest: finding drives,
// set up, jog, limits, the parameter write dialog and Compare.
//
//   npm run build && npm run screenshots            -> ../docs/screenshots/
//   node scripts/screenshots.cjs --out .shots       -> scratch folder
//   node scripts/screenshots.cjs --only tune        -> just the names containing "tune"
//
// Needs Playwright with Chromium, and Python with the djr_a6_autotune package deps.
const { spawn } = require('child_process');
const path = require('path');
const fs = require('fs');
const { chromium } = require('playwright');

const args = process.argv.slice(2);
const opt = (name, dflt) => { const i = args.indexOf(name); return i >= 0 ? args[i + 1] : dflt; };
const OUT = path.resolve(opt('--out', path.join(__dirname, '..', '..', 'docs', 'screenshots')));
const ONLY = opt('--only', '');
const ROOT = path.resolve(__dirname, '..', '..');
const VIEWPORTS = [{ w: 1920, h: 1080 }, { w: 1366, h: 768 }].filter((v) => !opt('--width') || String(v.w) === opt('--width'));

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

// Shots the replay pass owns. The simulator pass still walks these screens, to reach the later ones.
const FROM_REPLAY = new Set(['06-params', '08a-tune-arm', '08-tune-setup', '09-tune-confirm', '10-tune-running',
  '10b-tune-ladder-keyboard', '11-tune-finished', '12-runs']);

async function withServer(port, fn, module = 'demo') {
  const py = spawn('python3', ['-m', `djr_a6_autotune.server.${module}`, '--no-window', '--port', String(port), '--step', '0.3'], { cwd: ROOT, stdio: 'pipe' });
  let err = '';
  py.stderr.on('data', (d) => (err += d));
  try {
    for (let i = 0; i < 60; i++) {
      try { if ((await fetch(`http://127.0.0.1:${port}/api/status`)).ok) break; } catch { /* not up yet */ }
      await sleep(250);
      if (i === 59) throw new Error('server did not start: ' + err);
    }
    await fn(`http://127.0.0.1:${port}`);
  } finally { py.kill(); }
}

async function main() {
  fs.mkdirSync(OUT, { recursive: true });
  const browser = await chromium.launch();
  let port = 8790;
  for (const vp of VIEWPORTS) {
    await withServer(port++, async (base) => {
      const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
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
      await page.getByRole('button', { name: 'Find drives' }).waitFor();
      await shot('00-start');

      // 1. Find drives: looks on each network card, stops at the one with drives
      // (one of them unknown) and connects to them in the same step
      await click('Find drives');
      await page.getByText(/Connected to \d drives/).waitFor();
      await shot('01-connect-scan');
      await click('Show hardware details');
      await shot('01b-connect-details');
      await click('Hide hardware details');

      // 2. The simulator, connected
      await click('Disconnect');
      await click('Look somewhere else');
      await click('No hardware here');
      await page.getByText('Already run this machine').waitFor(); // connected, and moved on to Set up by itself
      await go('connect');
      await page.getByText('Connected to 4 drives').waitFor();
      await sleep(600);
      await shot('02-connect');

      // 3. Set up: the import offer on a first visit, then saved so the warnings show
      await go('setup');
      await page.getByText('Already run this machine').waitFor();
      await shot('03a-setup-first');
      await page.getByLabel('Toward positive').fill('30');
      await click('Save', { exact: true });
      await page.getByText('to check').waitFor();
      await shot('03-setup');
      await page.getByLabel('Toward positive').fill('60');
      await click('Save', { exact: true });
      await sleep(300);
      // the advanced rows open in place
      await page.locator('summary', { hasText: 'Speed and acceleration' }).click();
      await shot('03c-setup-more');
      await page.locator('summary', { hasText: 'Speed and acceleration' }).click();
      // a change the bus has to be reopened for: the prompt, then back out
      await page.locator('summary', { hasText: 'Bus cycle' }).click();
      await page.getByLabel('Bus cycle').selectOption('2000');
      await click('Save', { exact: true });
      await page.getByText('needs a reconnect').first().waitFor();
      await shot('03b-setup-reconnect');
      await click('Back');
      await click('Discard changes');
      await sleep(300);

      // 4. Jog: arm all, move X, run a test move
      await go('jog');
      await click('Arm all');
      await sleep(500);
      await page.getByRole('button', { name: '10', exact: true }).click();
      await page.getByRole('button', { name: 'Fast' }).click();
      await page.getByRole('button', { name: 'Jog X positive' }).click();
      await sleep(1500);
      await page.getByRole('button', { name: 'Jog Y positive' }).click();
      await page.getByRole('button', { name: 'X', exact: true }).click();
      await click('Run test move on X');
      await page.getByText('peak').first().waitFor({ timeout: 15000 });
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
      await click('Review and write');
      await shot('07-params-confirm');
      await click('Back');

      // 7. Tune: set up, confirm, run, finish
      await go('tune');
      await go('jog'); await click('Disarm all'); await sleep(400);
      await go('tune');
      await page.getByLabel('Tune X').check();
      await sleep(300);
      await shot('08a-tune-arm');
      await page.getByLabel('Tune Y').check();
      await sleep(500);
      await shot('08-tune-setup');
      await page.getByText('I am at the machine').click();
      await shot('09-tune-confirm');
      await page.getByRole('button', { name: /^Start: .* now$/ }).click();
      await page.getByText('Notch 3', { exact: false }).first().waitFor({ timeout: 60000 }).catch(() => {});
      await page.waitForFunction(() => /notch|Position gain\s*\d/.test(document.querySelector('.timeline')?.textContent ?? '') &&
        document.querySelector('li.now')?.textContent?.includes('Position'), null, { timeout: 60000 }).catch(() => {});
      await sleep(900);
      await shot('10-tune-running');
      // the ladder from the keyboard: focus it and step back one
      await page.getByRole('listbox').focus();
      await page.keyboard.press('ArrowLeft');
      await shot('10b-tune-ladder-keyboard');
      await page.getByText('Run finished').waitFor({ timeout: 120000 });
      await sleep(500);
      await shot('11-tune-finished');

      // 7b. Compare: the old gains against the new ones, back to back
      await page.getByRole('link', { name: 'Compare with before' }).click();
      await page.getByText('Ready to compare 2 on X').waitFor();
      await page.getByLabel('Name for the gains').fill('After balanced tune');
      await shot('13-compare-setup');
      await click('Run comparison');
      await page.getByText('I am at the machine').click();
      await click('Start: X moves now');
      await page.getByRole('button', { name: 'Keep this one' }).first().waitFor({ timeout: 120000 });
      await page.locator('.result').scrollIntoViewIfNeeded();
      await page.evaluate(() => document.querySelector('.result')?.scrollIntoView({ block: 'start' }));
      await sleep(600);
      await shot('14-compare-result');

      // 7c. Engines head to head: tune with each from the same start, then judge
      await page.evaluate(() => window.scrollTo(0, 0));
      await click('Tuning engines, head to head');
      await page.getByText('Gain ladder, notch kept 4 x above', { exact: false }).first().click().catch(() => {});
      await page.getByText(/Ready: \d engines? on X/).waitFor();
      await sleep(400);
      await shot('15-engines-setup');
      await click('Run head to head');
      await page.getByText('I am at the machine').click();
      await click('Start: X moves now');
      await page.getByText('Each tune\'s full run is in History').waitFor({ timeout: 120000 });
      await page.evaluate(() => document.querySelector('.result')?.scrollIntoView({ block: 'start' }));
      await sleep(600);
      await shot('16-engines-result');

      // 8. Runs
      await go('runs');
      await page.getByText('Measurements').waitFor();
      await sleep(500);
      await shot('12-runs');

      if (problems.length) console.log('console problems:', [...new Set(problems)].slice(0, 8));
      await ctx.close();
    });
  }
  for (const vp of VIEWPORTS) await withServer(port++, (base) => replayPass(browser, base, vp), 'replay');
  await browser.close();
}

// The screens that recordings from a real mill can fill.
async function replayPass(browser, base, vp) {
  const ctx = await browser.newContext({ viewport: { width: vp.w, height: vp.h }, deviceScaleFactor: 1 });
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
  const finished = async () => { await page.getByText('Run finished').waitFor({ timeout: 120000 }); await sleep(500); };
  const start = async () => {
    await page.getByText('I am at the machine').click();
  };

  // The replay bus: the three drives of the mill the runs were recorded on
  await page.goto(base + '/');
  await click('Find drives');
  await page.waitForURL(/#\/(setup|tune)/); // connected, and moved on by itself
  await go('connect');
  await page.getByText('Connected to 3 drives').waitFor();
  await sleep(600);
  await shot('20-replay-connect');

  // Drive parameters as read from the X drive before its run
  await go('params');
  await page.locator('#p-C01\\.01').waitFor();
  await shot('06-params');

  // Tune X then Y: the two runs of 2026-11-27
  await go('tune');
  await page.getByLabel('Tune X').check();
  await sleep(300);
  await shot('08a-tune-arm');
  await page.getByLabel('Tune Y').check();
  await sleep(500);
  await shot('08-tune-setup');
  await start();
  await shot('09-tune-confirm');
  await page.getByRole('button', { name: /^Start: .* now$/ }).click();
  await page.waitForFunction(() => document.querySelector('li.now')?.textContent?.includes('Position'), null, { timeout: 60000 });
  await sleep(1000);
  await shot('10-tune-running');
  await page.getByRole('listbox').focus();
  await page.keyboard.press('ArrowLeft');
  await shot('10b-tune-ladder-keyboard');
  await finished();
  await shot('11-tune-finished');
  await page.locator('summary', { hasText: 'Every gain and measurement' }).click();
  await shot('11b-tune-finished-details');
  await click('Done');

  // Z on its own: the run whose result was later undone by ear
  await go('jog'); await click('Disarm all'); await sleep(400);
  await go('tune');
  await page.getByLabel('Tune X').uncheck();
  await page.getByLabel('Tune Y').uncheck();
  await page.getByLabel('Tune Z').check();
  await sleep(300);
  await start();
  await page.getByRole('button', { name: /^Start: .* now$/ }).click();
  await finished();
  await shot('11c-tune-finished-z');
  await click('Done');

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

main().catch((e) => { console.error(e); process.exit(1); });
