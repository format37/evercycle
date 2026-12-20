#!/usr/bin/env node
// One-shot CLI around the engine:  node src/cli.mjs <check|events|render> <file|-> [--cycles N] [--out file.wav]
import fs from 'node:fs';
import { startServer } from './server.mjs';

const [cmd, file, ...rest] = process.argv.slice(2);
const opt = {};
for (let i = 0; i < rest.length; i += 2) opt[rest[i].replace(/^--/, '')] = rest[i + 1];
if (!['check', 'events', 'render'].includes(cmd) || !file) {
  console.error('usage: cli.mjs <check|events|render> <file|-> [--cycles N] [--out file.wav] [--rate HZ]');
  process.exit(2);
}
// Accept plain .js/.strudel files and Markdown files that hold the code as-is.
const code = fs.readFileSync(file === '-' ? 0 : file, 'utf8');
const s = await startServer({ port: 0, pages: 1 });
try {
  const options = {};
  if (opt.cycles) options.cycles = Number(opt.cycles);
  if (opt.rate) options.sampleRate = Number(opt.rate);
  const t0 = Date.now();
  const r = await s.engine[cmd](code, options);
  r.ms = Date.now() - t0;
  if (cmd === 'render' && r.ok) {
    const out = opt.out || 'out.wav';
    fs.writeFileSync(out, Buffer.from(r.wavBase64, 'base64'));
    delete r.wavBase64;
    r.out = out;
  }
  if (cmd === 'events' && r.ok && !opt.full) {
    r.count = r.haps.length;
    r.sample = r.haps.slice(0, 5);
    delete r.haps;
  }
  console.log(JSON.stringify(r, null, 1));
  process.exitCode = r.ok ? 0 : 1;
} finally {
  await s.close();
}
