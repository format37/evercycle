#!/usr/bin/env node
// Run many programs through the engine.
//   node src/batch.mjs <dir|file.jsonl> [--op check|events|render] [--limit N] [--pages N] [--cycles N]
//                      [--out results.jsonl] [--wav-dir DIR] [--seed N]
// Input: a directory of .js/.strudel files, or JSONL with {id, code}. Output: one JSON line per program.
import fs from 'node:fs';
import path from 'node:path';
import { startServer } from './server.mjs';

const args = process.argv.slice(2);
const src = args[0];
const opt = { op: 'events', pages: '4', cycles: '4' };
for (let i = 1; i < args.length; i += 2) opt[args[i].replace(/^--/, '')] = args[i + 1];
if (!src) {
  console.error('usage: batch.mjs <dir|file.jsonl> [--op check|events|render] [--limit N] [--pages N] [--cycles N] [--out file] [--wav-dir DIR]');
  process.exit(2);
}

let items;
if (fs.statSync(src).isDirectory()) {
  items = fs.readdirSync(src).filter((f) => /\.(js|mjs|strudel|txt)$/.test(f)).sort().map((f) => ({ id: f.replace(/\.[^.]+$/, ''), file: path.join(src, f) }));
} else {
  items = fs.readFileSync(src, 'utf8').split('\n').filter(Boolean).map((l) => JSON.parse(l));
}
if (opt.seed !== undefined) {
  // deterministic shuffle so --limit takes a random sample
  let s = Number(opt.seed) || 1;
  const rnd = () => ((s = (s * 1664525 + 1013904223) >>> 0) / 2 ** 32);
  for (let i = items.length - 1; i > 0; i--) {
    const j = Math.floor(rnd() * (i + 1));
    [items[i], items[j]] = [items[j], items[i]];
  }
}
if (opt.limit) items = items.slice(0, Number(opt.limit));

const out = opt.out ? fs.createWriteStream(opt.out) : process.stdout;
const server = await startServer({ port: 0, pages: Number(opt.pages) });
const tally = { total: 0, ok: 0, stages: {}, errors: {} };
const t0 = Date.now();
let next = 0;
async function worker() {
  while (next < items.length) {
    const item = items[next++];
    const code = item.code ?? fs.readFileSync(item.file, 'utf8');
    const r = await server.engine[opt.op](code, { cycles: Number(opt.cycles) });
    tally.total++;
    if (r.ok) tally.ok++;
    else {
      tally.stages[r.stage] = (tally.stages[r.stage] || 0) + 1;
      const key = String(r.error).replace(/\(line \d+\)/, '').replace(/\d+/g, 'N').slice(0, 70);
      tally.errors[key] = (tally.errors[key] || 0) + 1;
    }
    if (opt.op === 'render' && r.ok) {
      if (opt['wav-dir']) {
        fs.mkdirSync(opt['wav-dir'], { recursive: true });
        r.path = path.join(opt['wav-dir'], `${item.id}.wav`);
        fs.writeFileSync(r.path, Buffer.from(r.wavBase64, 'base64'));
      }
      delete r.wavBase64;
    }
    if (opt.op === 'events' && r.ok && opt.haps !== 'full') {
      r.count = r.haps.length;
      delete r.haps;
    }
    out.write(JSON.stringify({ id: item.id, ...r }) + '\n');
  }
}
await Promise.all(Array.from({ length: Number(opt.pages) }, worker));
const secs = (Date.now() - t0) / 1000;
const top = Object.entries(tally.errors).sort((a, b) => b[1] - a[1]).slice(0, 12);
console.error(JSON.stringify({ op: opt.op, total: tally.total, ok: tally.ok, okRate: +(tally.ok / tally.total).toFixed(4), stages: tally.stages, seconds: +secs.toFixed(1), perSecond: +(tally.total / secs).toFixed(1), engine: server.engine.stats, topErrors: top }, null, 1));
if (opt.out) await new Promise((r) => out.end(r));
await server.close();
