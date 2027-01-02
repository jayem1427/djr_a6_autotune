// How this page gets the session token that every write needs (docs/PERMISSIONS.md).
// The server never serves it in the page or on a GET, so another program on
// this PC cannot read it with one request:
// - the app's own window asks Python for it through pywebview's bridge;
// - a browser trades the pairing code printed where the app was started
//   (POST /api/pair) and keeps the token for this tab only.

const KEY = 'djr-token';

type PyApi = { session_token?: () => Promise<unknown> };
const pyApi = (): PyApi | undefined => (window as unknown as { pywebview?: { api?: PyApi } }).pywebview?.api;

async function askWindow(): Promise<string | null> {
  const get = async () => {
    try {
      const t = await pyApi()?.session_token?.();
      return typeof t === 'string' && t ? t : null;
    } catch {
      return null;
    }
  };
  if (pyApi()?.session_token) return get();
  // pywebview adds its bridge after the page loads and then fires this event.
  return new Promise((resolve) => {
    const timer = setTimeout(() => resolve(null), 2000);
    window.addEventListener('pywebviewready', async () => { clearTimeout(timer); resolve(await get()); }, { once: true });
  });
}

// Started at load, so it is settled before the first click.
const fromWindow = askWindow();

let token: string | null = (() => { try { return sessionStorage.getItem(KEY); } catch { return null; } })();
fromWindow.then((w) => { token ??= w; });

/** The token if this page has one already. Never waits and never asks. */
export const tokenNow = (): string | null => token;

class Pairing {
  private open = $state(false);
  error = $state('');
  busy = $state(false);
  private waiters: Array<{ ok: (t: string) => void; fail: (e: Error) => void }> = [];

  get asking(): boolean { return this.open; }
  set asking(v: boolean) {
    if (v) this.open = true;
    else if (this.open) this.cancel();
  }

  ask(): Promise<string> {
    this.error = '';
    this.open = true;
    return new Promise((ok, fail) => this.waiters.push({ ok, fail }));
  }

  async submit(code: string): Promise<void> {
    this.busy = true;
    this.error = '';
    try {
      const resp = await fetch('/api/pair', {
        method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ code }),
      });
      let data: { token?: string; error?: string } = {};
      try { data = await resp.json(); } catch { /* not JSON */ }
      if (!resp.ok || !data.token) {
        this.error = data.error ?? `Pairing refused (${resp.status})`;
        return;
      }
      token = data.token;
      try { sessionStorage.setItem(KEY, token); } catch { /* private mode: this page only */ }
      this.open = false;
      for (const w of this.waiters.splice(0)) w.ok(token);
    } catch {
      this.error = 'No answer from the DJR A6 Autotune server.';
    } finally {
      this.busy = false;
    }
  }

  cancel(): void {
    this.open = false;
    for (const w of this.waiters.splice(0)) w.fail(new Error('Browser not paired: nothing sent. Pairing code: in the terminal where the app was started.'));
  }
}

export const pairing = new Pairing();

export async function sessionToken(): Promise<string> {
  if (token) return token;
  const w = await fromWindow;
  if (w) {
    token = w;
    return w;
  }
  return pairing.ask();
}

/** The server refused the token (the app was restarted): ask again next time. */
export function forgetToken(): void {
  token = null;
  try { sessionStorage.removeItem(KEY); } catch { /* nothing kept */ }
}
