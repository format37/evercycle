// Loopback HTTP pieces shared by the server: static files and the caching sample proxy.
import fs from 'node:fs';
import fsp from 'node:fs/promises';
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { GITHUB_RAW, packBase } from './packs.mjs';

export const ENGINE_DIR = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
export const PROJECT_DIR = path.resolve(ENGINE_DIR, '..');
export const DATA_DIR = process.env.EC_DATA || path.join(PROJECT_DIR, 'data');

const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.mjs': 'text/javascript; charset=utf-8',
  '.json': 'application/json', '.wav': 'audio/wav', '.mp3': 'audio/mpeg', '.ogg': 'audio/ogg', '.flac': 'audio/flac',
  '.css': 'text/css; charset=utf-8', '.map': 'application/json', '.txt': 'text/plain; charset=utf-8',
};

const STATIC = {
  '/worker.html': path.join(ENGINE_DIR, 'src/page/worker.html'),
  '/player.html': path.join(ENGINE_DIR, 'src/page/player.html'),
  '/strudel-bundle.js': path.join(ENGINE_DIR, 'dist/strudel-bundle.js'),
};

export async function serveStatic(req, res, pathname) {
  const file = STATIC[pathname === '/' ? '/player.html' : pathname];
  if (!file) return false;
  try {
    const body = await fsp.readFile(file);
    res.writeHead(200, { 'content-type': MIME[path.extname(file)] || 'application/octet-stream', 'cache-control': 'no-store' });
    res.end(body);
  } catch {
    res.writeHead(404).end('not built: run `node build.mjs` in engine/');
  }
  return true;
}

// Upstreams the Strudel default sound palette lives on, and GitHub for the public sample packs
// of packs.mjs: under /gh/ only the pinned commit of a pack the engine was started with is
// fetched. Nothing else ever is.
const UPSTREAMS = {
  '/cdn/': 'https://strudel.b-cdn.net/',
  '/sf/': 'https://felixroos.github.io/webaudiofontdata/sound/',
  '/gh/': GITHUB_RAW,
};
const inflight = new Map();

export async function serveProxy(req, res, pathname, { publicPacks = [] } = {}) {
  const prefix = Object.keys(UPSTREAMS).find((p) => pathname.startsWith(p));
  if (!prefix) return false;
  let rel;
  try {
    rel = decodeURIComponent(pathname.slice(prefix.length));
  } catch {
    res.writeHead(400).end('bad path');
    return true;
  }
  if (!rel || rel.split('/').some((seg) => seg === '..' || seg === '.' || seg === '') || rel.includes('\\') || rel.includes('\0')) {
    res.writeHead(400).end('bad path');
    return true;
  }
  let upstream = UPSTREAMS[prefix];
  if (prefix === '/gh/') {
    const pack = publicPacks.find((p) => `/gh/${rel}`.startsWith(packBase(p)));
    if (!pack) {
      res.writeHead(404).end('not a path of a loaded pack');
      return true;
    }
    upstream = pack.upstream || upstream; // a test serves a pack from loopback
  }
  const cacheFile = path.join(DATA_DIR, 'cache', prefix.replaceAll('/', ''), rel);
  const type = MIME[path.extname(rel).toLowerCase()] || 'application/octet-stream';
  try {
    if (!fs.existsSync(cacheFile)) {
      if (process.env.EC_OFFLINE === '1') throw Object.assign(new Error('offline and not cached'), { status: 504 });
      if (!inflight.has(cacheFile)) {
        const url = upstream + rel.split('/').map(encodeURIComponent).join('/');
        inflight.set(
          cacheFile,
          (async () => {
            const up = await fetch(url, { signal: AbortSignal.timeout(60_000) });
            if (!up.ok) throw Object.assign(new Error(`upstream ${up.status}`), { status: up.status === 404 ? 404 : 502 });
            const buf = Buffer.from(await up.arrayBuffer());
            await fsp.mkdir(path.dirname(cacheFile), { recursive: true });
            const tmp = `${cacheFile}.${process.pid}.tmp`;
            await fsp.writeFile(tmp, buf);
            await fsp.rename(tmp, cacheFile);
          })().finally(() => inflight.delete(cacheFile)),
        );
      }
      await inflight.get(cacheFile);
    }
    const body = await fsp.readFile(cacheFile);
    res.writeHead(200, { 'content-type': type, 'cache-control': 'public, max-age=31536000, immutable' });
    res.end(body);
  } catch (err) {
    res.writeHead(err.status || 502).end(String(err.message || err));
  }
  return true;
}

// Optional extras chosen by whoever starts the engine (never by generated code):
//   EC_PRELUDE  a file of page code evaluated once after Strudel is set up, e.g. an artist's
//               "prebake" library of custom functions that their programs rely on
//   EC_PACKS    directories that each hold a strudel.json sample map and its audio files,
//               separated by ":"; served from disk, so sessions can use sounds that are not in
//               the default palette
export const PRELUDE = process.env.EC_PRELUDE || '';
export const PACKS = (process.env.EC_PACKS || '').split(':').filter(Boolean);

export async function serveExtras(req, res, pathname, { prelude = PRELUDE, packs = PACKS, publicPacks = [] } = {}) {
  if (pathname === '/prelude') {
    if (!prelude) {
      res.writeHead(204).end();
      return true;
    }
    res.writeHead(200, { 'content-type': MIME['.js'], 'cache-control': 'no-store' });
    res.end(await fsp.readFile(prelude));
    return true;
  }
  if (pathname === '/packs.json') {
    // Public packs first: the page fetches their maps itself (`mapUrl`) and lets them add names
    // only. The local folders come after and may replace any name: whoever starts the engine
    // with EC_PACKS asks for exactly those sounds.
    const list = publicPacks.map((p) => ({ id: p.id, base: packBase(p), mapUrl: packBase(p) + (p.map || 'strudel.json'), addOnly: true }));
    for (const [i, dir] of packs.entries()) {
      try {
        list.push({ id: path.basename(dir), base: `/packs/${i}/`, map: JSON.parse(await fsp.readFile(path.join(dir, 'strudel.json'), 'utf8')) });
      } catch {}
    }
    res.writeHead(200, { 'content-type': MIME['.json'], 'cache-control': 'no-store' });
    res.end(JSON.stringify(list));
    return true;
  }
  const m = /^\/packs\/(\d+)\/(.+)$/.exec(pathname);
  if (!m) return false;
  let rel;
  try {
    rel = decodeURIComponent(m[2]);
  } catch {
    rel = '';
  }
  const dir = packs[Number(m[1])];
  if (!dir || !rel || rel.split('/').some((seg) => seg === '..' || seg === '.' || seg === '') || rel.includes('\\') || rel.includes('\0')) {
    res.writeHead(400).end('bad path');
    return true;
  }
  try {
    const body = await fsp.readFile(path.join(dir, rel));
    res.writeHead(200, { 'content-type': MIME[path.extname(rel).toLowerCase()] || 'application/octet-stream', 'cache-control': 'public, max-age=3600' });
    res.end(body);
  } catch {
    res.writeHead(404).end('not found');
  }
  return true;
}
