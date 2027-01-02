// Runs the page the app really ships (server/static/assets/index-*.js) in a simulated browser page (jsdom).
//   node page.mjs <job.json>     job: { jsdom, static, token, js }
// The server is scripted and lives inside the page (class Fake, p.fake). No app, no bus.
// Prints one line  RESULT {json}  with what the scenario returned.
import { createRequire } from 'node:module';
import fs from 'node:fs';
import path from 'node:path';

const job = JSON.parse(fs.readFileSync(process.argv[2], 'utf8'));
const require = createRequire(path.join(job.jsdom, 'x.js'));
const { JSDOM, VirtualConsole } = require('jsdom');
const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

const assets = path.join(job.static, 'assets');
const bundle = fs.readFileSync(path.join(assets, fs.readdirSync(assets).find((f) => /^index-.*\.js$/.test(f))), 'utf8');

// ---------------------------------------------------------------- scripted server
export function axis(name, slave, more = {}) {
  return { name, slave, unit: 'mm', armed: false, enabled: false, fault: false, pos: 0, origin: 0, cmd: 0, vel: 0, zero_set: false,
    torque_pct: 0, ferr: 0, di: [false, false, false, false, false], limits: { neg: false, pos: false }, travel: [-10, 10], busy: false, error: '',
    jog_range: [-500, 500], tunable: true, ...more };
}
export function axisSetup(name, slave, more = {}) {
  return { name, slave, unit: 'mm', counts_per_unit: 13107.2, direction: 1, travel_neg: 10, travel_pos: 10, max_vel: 200, max_accel: 2000,
    max_jerk: 50000, vertical: false, limit_inputs: [], ferr_trip: 0.5, stimulus: { stroke: 8, feed: 3000, cycles: 2 }, followers: [], ...more };
}
class Fake {
  constructor() {
    this.calls = []; this.sockets = []; this.routes = []; this.up = true;
    this.setup = { name: 'Mill', interface: 'enp3s0', cycle_us: 1000, source: 'manual', power_outputs: [],
      axes: [axisSetup('X', 0), axisSetup('Y', 1), axisSetup('Z', 2, { vertical: true }), axisSetup('A', 3, { unit: 'deg' })] };
    this.state = { type: 'state', t: 1, connected: true, sim: false, interface: 'enp3s0',
      bus: { in_op: true, cycle_us: 1000, wkc_ok: true, jitter_us_max: 5, jitter_us_rms: 1, stop_latched: false, stop_reason: '' },
      axes: [axis('X', 0), axis('Y', 1), axis('Z', 2, { vertical: true }), axis('A', 3, { unit: 'deg' })], alarms: [], tune: { running: false }, apply: null };
    // later routes win
    this.on('GET', /./, () => ({}));
    this.on('GET', /^\/api\/(algorithms|runs|interfaces|import\/linuxcnc\/configs|drive_cycles)$/, () => []);
    this.on('GET', /\/backups$/, () => []);
    this.on('GET', /\/params$/, () => ({ params: {}, schema: [] }));
    this.on('GET', /^\/api\/algorithms$/, () => [{ id: 'ladder', name: 'Ladder', summary: '' }]);
    this.on('GET', /^\/api\/learned_limits$/, () => ({ offers: [] }));
    this.on('GET', /^\/api\/proposals$/, () => ({ proposal: null }));
    this.on('GET', /^\/api\/setup/, () => this.setup);
    this.on('GET', /\/feedback$/, () => ({ marks: [] }));
    this.on('GET', /\/gains$/, () => ({ axes: [] }));
    this.on('GET', /\/start_check$/, (c) => ({ axis: c.path.split('/')[3], ok: true, checked: true, findings: [], factory: {}, gains: {} }));
    this.on('POST', /./, () => ({ ok: true }));
  }
  ax(n) { return this.state.axes.find((a) => a.name === n); }
  /** fn(call) -> answer; {status, body}; {hang:true}; {drop:true}; or a promise of one. */
  on(method, re, fn) { this.routes.unshift({ method, re, fn }); }
  async answer(method, url, body, token) {
    const call = { t: Date.now(), method, path: url, body, token };
    this.calls.push(call);
    if (!this.up) throw new TypeError('fetch failed');
    const r = this.routes.find((x) => (x.method === '*' || x.method === method) && x.re.test(url));
    const out = r ? await r.fn(call) : { status: 404, body: { error: 'no route' } };
    if (out?.hang) return new Promise(() => {});
    if (out?.drop) throw new TypeError('fetch failed');
    return out && typeof out.status === 'number' && 'body' in out ? out : { status: 200, body: out };
  }
  emit(ev) { for (const s of this.sockets) if (s.readyState === 1) s.onmessage?.({ data: JSON.stringify(ev) }); }
  push(patch = {}) { Object.assign(this.state, patch); this.state.t += 0.05; this.emit(this.state); }
  dropSockets() { for (const s of this.sockets) if (s.readyState === 1) { s.readyState = 3; s.onclose?.({}); } }
}

// ---------------------------------------------------------------- the page
const vc = new VirtualConsole();
const errors = [];
vc.on('jsdomError', (e) => { const t = String(e?.detail?.stack ?? e?.detail ?? e?.message ?? e); if (!/Not implemented/.test(t)) errors.push(t.slice(0, 400)); });
vc.on('error', (...a) => errors.push(a.map(String).join(' ').slice(0, 400)));

export async function openPage(opt = {}) {
  const fake = opt.fake ?? new Fake();
  const url = 'http://127.0.0.1:8765/' + (opt.hash ?? '');
  const dom = new JSDOM('<!doctype html><html><head></head><body><div id="app"></div></body></html>',
    { url, runScripts: 'outside-only', pretendToBeVisual: true, virtualConsole: vc });
  const w = dom.window, d = w.document;
  const draws = [];
  w.HTMLCanvasElement.prototype.getContext = function () {
    const el = this;
    return (el.__ctx ??= new Proxy({ canvas: el }, {
      get: (t, k) => (k in t ? t[k] : k === 'measureText' ? (s) => ({ width: String(s).length * 7 })
        : (...a) => { draws.push([String(k), ...a]); if (draws.length > 60000) draws.splice(0, 30000); }),
      set: (t, k, v) => { t[k] = v; return true; } }));
  };
  w.ResizeObserver = class { constructor(cb) { this.cb = cb; } observe(el) { if (el.tagName === 'CANVAS') setTimeout(() => this.cb([{ target: el, contentRect: { width: 800, height: 300 } }], this), 0); } unobserve() {} disconnect() {} };
  w.matchMedia ??= () => ({ matches: false, addEventListener() {}, removeEventListener() {} });
  w.HTMLDialogElement.prototype.showModal = function () { this.setAttribute('open', ''); };
  w.HTMLDialogElement.prototype.close = function () { if (this.hasAttribute('open')) { this.removeAttribute('open'); this.dispatchEvent(new w.Event('close')); } };
  const log = []; // every request the page sends, and its answer
  w.fetch = async (u, o = {}) => {
    const method = o.method ?? 'GET', body = o.body === undefined ? undefined : JSON.parse(o.body), p0 = String(u);
    const rec = { t: Date.now(), method, path: p0, body, token: o.headers?.['X-DJR-Token'], status: null };
    log.push(rec);
    const cut = new Promise((_, no) => o.signal?.addEventListener('abort', () => no(new w.DOMException('aborted', 'AbortError'))));
    const r = await Promise.race([fake.answer(method, p0, body, rec.token), cut]);
    rec.status = r.status; rec.answer = r.body;
    return { ok: r.status < 400, status: r.status, json: async () => JSON.parse(JSON.stringify(r.body ?? null)) };
  };
  w.WebSocket = class { static OPEN = 1;
    constructor(u) { this.url = u; this.readyState = 0; this.sent = []; fake.sockets.push(this);
      setTimeout(() => { if (!fake.up) { this.readyState = 3; this.onclose?.({}); return; } this.readyState = 1; this.onopen?.({}); if (!fake.noFirstState) this.onmessage?.({ data: JSON.stringify(fake.state) }); }, 5); }
    send(x) { this.sent.push(x); }
    close() { if (this.readyState < 2) { this.readyState = 3; setTimeout(() => this.onclose?.({}), 0); } } };
  const token = opt.token !== undefined ? opt.token : job.token;
  if (token) w.sessionStorage.setItem('djr-token', token);
  w.addEventListener('error', (e) => errors.push(String(e.error?.stack ?? e.message).slice(0, 400)));
  w.eval(bundle);

  const p = { w, d, fake, log, errors, draws, sleep, dom };
  p.q = (s) => d.querySelector(s);
  p.qa = (s) => [...d.querySelectorAll(s)];
  p.text = (s = '#app') => (d.querySelector(s)?.textContent ?? '').replace(/\s+/g, ' ').trim();
  p.find = (t, sel = 'button, a, summary, label') => p.qa(sel).find((e) => (t instanceof RegExp ? t.test(e.textContent.replace(/\s+/g, ' ').trim()) || t.test(e.getAttribute('aria-label') ?? '') : e.textContent.replace(/\s+/g, ' ').trim() === t || e.getAttribute('aria-label') === t));
  p.until = async (fn, ms = 4000, what = '') => { const end = Date.now() + ms; for (;;) { const v = await fn(); if (v) return v; if (Date.now() > end) throw new Error(`timed out: ${what || fn}\npage: ${p.text().slice(0, 900)}`); await sleep(10); } };
  p.click = async (t, sel) => { const el = typeof t === 'object' && t.nodeType ? t : await p.until(() => p.find(t, sel), 4000, `button ${t}`); if (el.disabled) throw new Error(`disabled: ${t}`);
    for (const k of ['pointerdown', 'mousedown', 'pointerup', 'mouseup']) p.fire(el, k); el.click(); await sleep(0); return el; };
  p.fire = (el, type, init = {}) => { const C = type.startsWith('pointer') || type === 'lostpointercapture' ? (w.PointerEvent ?? w.MouseEvent) : type.startsWith('key') ? w.KeyboardEvent : type.startsWith('mouse') ? w.MouseEvent : w.Event;
    const e = new C(type, { bubbles: type !== 'blur' && type !== 'focus', cancelable: true, pointerId: 1, ...init }); el.dispatchEvent(e); return e; };
  p.key = (type, key, el, init = {}) => p.fire(el ?? d.activeElement ?? d.body, type, { key, ...init });
  p.type = async (el, v) => { el.focus(); el.value = v; p.fire(el, 'input'); await sleep(0); };
  p.go = async (h) => { w.location.hash = h; await sleep(40); };
  p.sent = (re, method) => log.filter((c) => re.test(c.path) && (!method || c.method === method));
  p.close = () => { try { w.close(); } catch { /* closed */ } };
  return p;
}

const fn = new (Object.getPrototypeOf(async () => {}).constructor)('openPage', 'Fake', 'axis', 'axisSetup', 'sleep', 'errors', job.js);
let out;
process.on('unhandledRejection', (e) => errors.push('unhandled: ' + String(e?.stack ?? e).slice(0, 400)));
try { out = { ok: true, value: await fn(openPage, Fake, axis, axisSetup, sleep, errors) }; }
catch (e) { out = { ok: false, error: String(e?.stack ?? e).slice(0, 3000) }; }
out.errors = errors;
process.stdout.write('\nRESULT ' + JSON.stringify(out) + '\n', () => process.exit(0));
