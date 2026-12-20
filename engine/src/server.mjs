// evercycle engine server (loopback only).
//   POST /check | /events | /render   {code, ...options}   -> JSON result
//   POST /live/code {code, quantize}                        -> push code to connected players
//   POST /live/control {name: value, ...}                   -> set live controls (null removes one)
//   GET  /live/state                                        -> last position reported by a player, and the controls
//   WS   /live                                              -> player channel (code and controls out; position, feedback, controls in)
//   GET  /sounds                                            -> every sound the pages can play: name, kind, samples, pack
//   GET  /player.html, /cdn/*, /sf/*, /gh/*, /health, /prelude, /packs.json, /packs/N/* (EC_PRELUDE, EC_PACKS, EC_PUBLIC_PACKS)
import http from 'node:http';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { WebSocketServer } from 'ws';
import { Engine } from './engine.mjs';
import { serveStatic, serveProxy, serveExtras, DATA_DIR, PROJECT_DIR, PRELUDE, PACKS } from './static.mjs';
import { selectPacks } from './packs.mjs';

const RUNS_DIR = process.env.EC_RUNS || path.join(PROJECT_DIR, 'runs');

function readJson(req, limit = 1_000_000) {
  return new Promise((resolve, reject) => {
    let size = 0;
    const chunks = [];
    req.on('data', (c) => {
      size += c.length;
      if (size > limit) {
        reject(Object.assign(new Error('body too large'), { status: 413 }));
        req.destroy();
      } else chunks.push(c);
    });
    req.on('end', () => {
      try {
        resolve(JSON.parse(Buffer.concat(chunks).toString('utf8') || '{}'));
      } catch {
        reject(Object.assign(new Error('invalid JSON'), { status: 400 }));
      }
    });
    req.on('error', reject);
  });
}

function send(res, status, body) {
  const data = JSON.stringify(body);
  res.writeHead(status, { 'content-type': 'application/json', 'cache-control': 'no-store' });
  res.end(data);
}

// Only loopback pages may talk to the API: reject browser requests coming from other origins.
function sameOrigin(req, origin) {
  const o = req.headers.origin;
  return !o || o === origin || o === origin.replace('127.0.0.1', 'localhost');
}

// Live controls are what a listener sets while the music plays (docs/kickoff.md, step 2): the
// style text, an instruction, how much may change in one step. The server only keeps the latest
// values and hands them to whoever asks; the generator decides what each one means.
const CONTROL_NAME = /^[a-z][a-z0-9_]{0,31}$/;
function setControls(controls, values) {
  if (!values || typeof values !== 'object' || Array.isArray(values)) return false;
  let changed = false;
  for (const [name, value] of Object.entries(values)) {
    if (!CONTROL_NAME.test(name)) continue;
    let next;
    if (value === null || value === '') {
      if (name in controls) changed = delete controls[name];
      continue;
    } else if ((typeof value === 'number' && Number.isFinite(value)) || typeof value === 'boolean') next = value;
    else if (typeof value === 'string') next = value.slice(0, 500);
    else continue;
    if (controls[name] === next || (!(name in controls) && Object.keys(controls).length >= 32)) continue;
    controls[name] = next;
    changed = true;
  }
  return changed;
}

export async function startServer({ port = 8765, pages = 2, withEngine = true, soundfonts = true, prelude = PRELUDE, packs = PACKS, publicPacks = selectPacks() } = {}) {
  const live = { clients: new Set(), code: undefined, position: undefined, seq: 0, controls: {}, controlSeq: 0 };
  let engine;
  let origin;
  const tellControls = () => {
    live.controlSeq++;
    const msg = JSON.stringify({ type: 'controls', controls: live.controls, seq: live.controlSeq });
    for (const ws of live.clients) ws.readyState === 1 && ws.send(msg);
  };

  const server = http.createServer(async (req, res) => {
    try {
      const url = new URL(req.url, 'http://127.0.0.1');
      const p = url.pathname;
      if (req.method === 'GET') {
        if (p === '/health') return send(res, 200, { ok: true, engine: engine?.info, stats: engine?.stats, players: live.clients.size });
        if (p === '/live/state')
          return send(res, 200, { ok: true, players: live.clients.size, position: live.position, seq: live.seq, code: live.code, controls: live.controls, controlSeq: live.controlSeq });
        if (p === '/sounds') return engine ? send(res, 200, { ok: true, sounds: await engine.sounds() }) : send(res, 503, { ok: false, error: 'engine disabled' });
        if (await serveStatic(req, res, p)) return;
        if (await serveExtras(req, res, p, { prelude, packs, publicPacks })) return;
        if (await serveProxy(req, res, p, { publicPacks })) return;
        return send(res, 404, { ok: false, error: 'not found' });
      }
      if (req.method !== 'POST') return send(res, 405, { ok: false, error: 'method not allowed' });
      if (!sameOrigin(req, origin)) return send(res, 403, { ok: false, error: 'cross-origin request refused' });
      const body = await readJson(req);
      if (p === '/live/code') {
        if (typeof body.code !== 'string') return send(res, 400, { ok: false, error: 'code required' });
        live.code = body.code;
        live.seq++;
        const msg = JSON.stringify({ type: 'code', code: body.code, quantize: body.quantize ?? 4, seq: live.seq, meta: body.meta });
        for (const ws of live.clients) ws.readyState === 1 && ws.send(msg);
        return send(res, 200, { ok: true, seq: live.seq, players: live.clients.size });
      }
      if (p === '/live/control') {
        if (setControls(live.controls, body)) tellControls();
        return send(res, 200, { ok: true, controls: live.controls, controlSeq: live.controlSeq });
      }
      if (p === '/check' || p === '/events' || p === '/render') {
        if (!engine) return send(res, 503, { ok: false, error: 'engine disabled' });
        const { code, out, ...options } = body;
        if (typeof code !== 'string') return send(res, 400, { ok: false, error: 'code required' });
        const result = await engine[p.slice(1)](code, options);
        if (p === '/render' && result.ok && out) {
          // Write the WAV next to the other run artefacts instead of shipping base64 back.
          const file = path.resolve(RUNS_DIR, String(out));
          if (!file.startsWith(RUNS_DIR + path.sep) || !file.endsWith('.wav')) return send(res, 400, { ok: false, error: 'out must be a .wav path inside runs/' });
          await fsp.mkdir(path.dirname(file), { recursive: true });
          await fsp.writeFile(file, Buffer.from(result.wavBase64, 'base64'));
          delete result.wavBase64;
          result.path = file;
        }
        return send(res, 200, result);
      }
      return send(res, 404, { ok: false, error: 'not found' });
    } catch (err) {
      send(res, err.status || 500, { ok: false, error: String(err.message || err) });
    }
  });

  const wss = new WebSocketServer({ noServer: true });
  server.on('upgrade', (req, socket, head) => {
    if (new URL(req.url, 'http://x').pathname !== '/live' || !sameOrigin(req, origin)) return socket.destroy();
    wss.handleUpgrade(req, socket, head, (ws) => {
      live.clients.add(ws);
      if (live.code) ws.send(JSON.stringify({ type: 'code', code: live.code, quantize: 0, seq: live.seq }));
      ws.send(JSON.stringify({ type: 'controls', controls: live.controls, seq: live.controlSeq }));
      ws.on('message', async (raw) => {
        let msg;
        try {
          msg = JSON.parse(String(raw).slice(0, 100_000));
        } catch {
          return;
        }
        if (msg.type === 'position') live.position = { ...msg, at: Date.now() };
        if (msg.type === 'control' && setControls(live.controls, msg.values)) tellControls();
        if (msg.type === 'feedback' || msg.type === 'error') {
          const line = JSON.stringify({ t: new Date().toISOString(), seq: msg.seq, type: msg.type, value: msg.value, error: msg.error, code: live.code });
          await fsp.mkdir(RUNS_DIR, { recursive: true });
          await fsp.appendFile(path.join(RUNS_DIR, 'feedback.jsonl'), line + '\n');
        }
      });
      ws.on('close', () => live.clients.delete(ws));
    });
  });

  await new Promise((resolve, reject) => server.once('error', reject).listen(port, '127.0.0.1', resolve));
  origin = `http://127.0.0.1:${server.address().port}`;
  if (withEngine) {
    engine = new Engine({ origin, pages, soundfonts, timeoutMs: Number(process.env.EC_TIMEOUT_MS) || undefined });
    await engine.start();
  }
  return {
    origin,
    engine,
    live,
    async close() {
      for (const ws of live.clients) ws.terminate();
      await engine?.stop();
      await new Promise((r) => server.close(r));
    },
  };
}

if (import.meta.url === `file://${process.argv[1]}`) {
  const port = Number(process.env.EC_PORT || 8765);
  const pages = Number(process.env.EC_PAGES || 2);
  const s = await startServer({ port, pages });
  console.log(`evercycle engine on ${s.origin}  (player: ${s.origin}/player.html)`);
  console.log(`engine: ${JSON.stringify(s.engine.info)}  cache: ${path.join(DATA_DIR, 'cache')}`);
  for (const pack of s.engine.packs) console.log(`pack ${pack.id}: ${pack.error ? `not loaded (${pack.error})` : `${pack.added} sounds`}${pack.kept ? `, ${pack.kept} names already taken` : ''}`);
  const bye = async () => {
    await s.close();
    process.exit(0);
  };
  process.on('SIGINT', bye);
  process.on('SIGTERM', bye);
}
