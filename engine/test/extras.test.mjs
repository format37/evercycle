// Integration: the optional prelude (an artist's library of functions) and local sample packs.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import { startServer } from '../src/server.mjs';

function sineWav(seconds = 0.2, hz = 440, sr = 22050) {
  const n = Math.round(seconds * sr);
  const b = Buffer.alloc(44 + n * 2);
  b.write('RIFF', 0);
  b.writeUInt32LE(36 + n * 2, 4);
  b.write('WAVEfmt ', 8);
  b.writeUInt32LE(16, 16);
  b.writeUInt16LE(1, 20);
  b.writeUInt16LE(1, 22);
  b.writeUInt32LE(sr, 24);
  b.writeUInt32LE(sr * 2, 28);
  b.writeUInt16LE(2, 32);
  b.writeUInt16LE(16, 34);
  b.write('data', 36);
  b.writeUInt32LE(n * 2, 40);
  for (let i = 0; i < n; i++) b.writeInt16LE(Math.round(20000 * Math.sin((2 * Math.PI * hz * i) / sr)), 44 + 2 * i);
  return b;
}

let server;
let dir;
test.before(async () => {
  dir = fs.mkdtempSync(path.join(os.tmpdir(), 'ec-extras-'));
  fs.writeFileSync(path.join(dir, 'prelude.strudel'), "register('twice', (pat) => pat.fast(2))\nwindow.half = (pat) => pat.slow(2)\n");
  fs.mkdirSync(path.join(dir, 'pack', 'blip'), { recursive: true });
  fs.writeFileSync(path.join(dir, 'pack', 'blip', 'a.wav'), sineWav());
  fs.writeFileSync(path.join(dir, 'pack', 'strudel.json'), JSON.stringify({ _base: 'https://example.invalid/pack/', blip: ['/blip/a.wav'] }));
  server = await startServer({ port: 0, pages: 1, prelude: path.join(dir, 'prelude.strudel'), packs: [path.join(dir, 'pack')] });
});
test.after(async () => {
  await server?.close();
  fs.rmSync(dir, { recursive: true, force: true });
});

test('prelude: its functions are usable and pass the guard', async () => {
  const method = await server.engine.events('$: s("bd").twice()', { cycles: 1 });
  assert.equal(method.ok, true, method.error);
  assert.equal(method.haps.length, 2);
  const global = await server.engine.events('$: half(s("bd*4"))', { cycles: 1 });
  assert.equal(global.ok, true, global.error);
  assert.equal(global.haps.length, 2);
  const still = await server.engine.check('$: s("bd").notInThePrelude()');
  assert.equal(still.ok, false);
});

test('local pack: its sounds are known and audible', async () => {
  const ev = await server.engine.events('$: s("blip*4")', { cycles: 1 });
  assert.equal(ev.ok, true, ev.error);
  assert.deepEqual(ev.unknownSounds, []);
  const r = await server.engine.render('setcpm(60)\n$: s("blip*4")', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.failedEvents, 0, JSON.stringify(r.failures));
  const wav = Buffer.from(r.wavBase64, 'base64');
  let peak = 0;
  for (let i = 44; i < wav.length; i += 2) peak = Math.max(peak, Math.abs(wav.readInt16LE(i)));
  assert.ok(peak > 1000, `peak ${peak}`);
});

test('slider stands for the value it shows', async () => {
  const r = await server.engine.events('$: s("bd").gain(slider(0.25, 0, 1))', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.haps[0].gain, 0.25);
});

test('render: ducking on the first event is not dropped', async () => {
  const r = await server.engine.render('setcpm(60)\n$: s("bd*4").duckorbit(2)\n$: note("c3").s("sawtooth").orbit(2)', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.failedEvents, 0, JSON.stringify(r.failures));
});

test('pack files cannot be read outside their folder', async () => {
  assert.equal((await fetch(`${server.origin}/packs/0/..%2Fprelude.strudel`)).status, 400);
  assert.equal((await fetch(`${server.origin}/packs/7/blip/a.wav`)).status, 400);
  assert.equal((await fetch(`${server.origin}/packs/0/blip/a.wav`)).status, 200);
});
