// Pool of headless Chrome pages that evaluate, query and render Strudel code.
// Pages can only resolve loopback, so generated code cannot reach the network or the host.
import { chromium } from 'playwright-core';
import fs from 'node:fs';
import { guard, allowedGlobals } from './guard.mjs';

const CHROME_CANDIDATES = [
  process.env.EC_CHROME,
  '/usr/bin/google-chrome',
  '/usr/bin/chromium-browser',
  '/usr/bin/chromium',
  '/snap/bin/chromium',
].filter(Boolean);

export class Engine {
  /**
   * @param {object} o
   * @param {string} o.origin loopback origin serving worker.html, e.g. http://127.0.0.1:8765
   * @param {number} [o.pages] parallel worker pages
   * @param {number} [o.timeoutMs] watchdog for one call
   */
  constructor({ origin, pages = 2, timeoutMs = 20_000, soundfonts = true }) {
    this.origin = origin;
    this.size = pages;
    this.timeoutMs = timeoutMs || 20_000;
    this.soundfonts = soundfonts;
    this.idle = [];
    this.waiters = [];
    this.globals = undefined;
    this.stats = { calls: 0, guardRejects: 0, timeouts: 0, respawns: 0 };
  }

  async start() {
    const executablePath = CHROME_CANDIDATES.find((p) => fs.existsSync(p));
    if (!executablePath) throw new Error('no Chrome/Chromium found; set EC_CHROME');
    this.browser = await chromium.launch({
      executablePath,
      headless: true,
      args: [
        '--autoplay-policy=no-user-gesture-required',
        '--disable-dev-shm-usage',
        // Lock the pages to loopback: every other hostname fails to resolve.
        '--host-resolver-rules=MAP * ~NOTFOUND, EXCLUDE 127.0.0.1, EXCLUDE localhost',
      ],
    });
    const pages = await Promise.all(Array.from({ length: this.size }, () => this.#spawn()));
    this.idle.push(...pages);
    const names = await pages[0].evaluate(() => window.EC.scopeNames());
    this.globals = allowedGlobals(names);
    const info = await pages[0].evaluate(() => ({ sounds: window.EC.soundNames().length }));
    info.scope = names.length;
    info.chrome = executablePath;
    this.packs = pages[0].__init.packs || []; // what each sample pack added, or why it did not load
    info.packs = this.packs.filter((p) => !p.error).map((p) => p.id);
    this.soundList = await pages[0].evaluate(() => window.EC.soundList());
    // Last: /health shows `info` and clients take it as the sign that the engine is ready.
    this.info = info;
    return this.info;
  }

  async #spawn() {
    const page = await this.browser.newPage();
    page.on('console', () => {}); // Strudel logs every eval; keep our stdout clean
    await page.goto(`${this.origin}/worker.html`, { waitUntil: 'load' });
    const init = await page.evaluate((soundfonts) => window.EC.init({ soundfonts }), this.soundfonts);
    page.__init = init;
    return page;
  }

  async #acquire() {
    if (this.idle.length) return this.idle.pop();
    return new Promise((resolve) => this.waiters.push(resolve));
  }

  #release(page) {
    const next = this.waiters.shift();
    if (next) next(page);
    else this.idle.push(page);
  }

  async #call(method, code, options) {
    this.stats.calls++;
    const g = guard(code, this.globals);
    if (!g.ok) {
      this.stats.guardRejects++;
      return g;
    }
    let page = await this.#acquire();
    let timer;
    try {
      const result = await Promise.race([
        page.evaluate(([m, c, o]) => window.EC[m](c, o), [method, code, options]),
        new Promise((_, reject) => {
          timer = setTimeout(() => reject(new Error('timeout')), this.timeoutMs);
        }),
      ]);
      if (result && result.ok === false && !result.stage) result.stage = 'eval';
      if (result && result.ok) result.labels = g.labels;
      return result;
    } catch (err) {
      // A hung or crashed page is thrown away and replaced.
      const timedOut = err.message === 'timeout';
      if (timedOut) this.stats.timeouts++;
      this.stats.respawns++;
      page.close({ runBeforeUnload: false }).catch(() => {});
      page = await this.#spawn();
      return { ok: false, stage: timedOut ? 'timeout' : 'crash', error: timedOut ? `no result within ${this.timeoutMs} ms` : String(err.message || err) };
    } finally {
      clearTimeout(timer);
      this.#release(page);
    }
  }

  /** Static guard + evaluation. */
  check(code) {
    return this.#call('check', code, {});
  }
  /** Guard, evaluate, and query events for `cycles` cycles without audio. */
  events(code, options = {}) {
    return this.#call('events', code, options);
  }
  /** Guard, evaluate, and render audio offline; result carries wavBase64 (16-bit stereo). */
  render(code, options = {}) {
    return this.#call('render', code, options);
  }

  /** Every sound a page can play: [{name, kind, n, pack}]. The same on every page. */
  sounds() {
    return this.soundList;
  }

  async stop() {
    await this.browser?.close().catch(() => {});
  }
}
