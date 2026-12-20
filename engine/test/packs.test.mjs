// Integration: public sample packs through the /gh/ proxy (served here from loopback), the sound
// list, and the live controls.
import test from 'node:test';
import assert from 'node:assert/strict';
import fs from 'node:fs';
import http from 'node:http';
import path from 'node:path';
import { startServer } from '../src/server.mjs';
import { DATA_DIR } from '../src/static.mjs';
import { PUBLIC_PACKS, selectPacks, packBase } from '../src/packs.mjs';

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

const pack = { id: 'fake', repo: `ec-test/pack-${process.pid}`, ref: 'abc123' };
const cacheDir = path.join(DATA_DIR, 'cache', 'gh', 'ec-test', `pack-${process.pid}`);
let upstream;
let server;
const asked = [];

test.before(async () => {
  // Stands for raw.githubusercontent.com: a map whose `_base` points elsewhere, one new sound and
  // one name the default palette already has.
  upstream = http.createServer((req, res) => {
    asked.push(req.url);
    const root = `/${pack.repo}/${pack.ref}/`;
    if (req.url === `${root}strudel.json`) return res.end(JSON.stringify({ _base: 'https://example.invalid/', ecblip: ['hits/a.wav', 'hits/b.wav'], bd: ['hits/a.wav'] }));
    if (req.url === `${root}hits/a.wav` || req.url === `${root}hits/b.wav`) return res.end(sineWav());
    res.writeHead(404).end();
  });
  await new Promise((done) => upstream.listen(0, '127.0.0.1', done));
  pack.upstream = `http://127.0.0.1:${upstream.address().port}/`;
  server = await startServer({ port: 0, pages: 1, publicPacks: [pack] });
});
test.after(async () => {
  await server?.close();
  upstream?.close();
  fs.rmSync(cacheDir, { recursive: true, force: true });
  try {
    fs.rmdirSync(path.dirname(cacheDir)); // the test owner's folder, once no other run uses it
  } catch {}
});

test('public pack: its sounds are known and audible, and come through the proxy', async () => {
  assert.deepEqual(server.engine.packs, [{ id: 'fake', added: 1, kept: 1 }]);
  const ev = await server.engine.events('$: s("ecblip*4").n("0 1")', { cycles: 1 });
  assert.equal(ev.ok, true, ev.error);
  assert.deepEqual(ev.unknownSounds, []);
  const r = await server.engine.render('setcpm(60)\n$: s("ecblip*4")', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.failedEvents, 0, JSON.stringify(r.failures));
  const wav = Buffer.from(r.wavBase64, 'base64');
  let peak = 0;
  for (let i = 44; i < wav.length; i += 2) peak = Math.max(peak, Math.abs(wav.readInt16LE(i)));
  assert.ok(peak > 1000, `peak ${peak}`);
  assert.ok(fs.existsSync(path.join(cacheDir, pack.ref, 'hits', 'a.wav')), 'the sample is cached');
});

test('public pack: a name the palette already has keeps its sound', async () => {
  const { sounds } = await (await fetch(`${server.origin}/sounds`)).json();
  const blip = sounds.find((s) => s.name === 'ecblip');
  assert.deepEqual({ kind: blip.kind, n: blip.n, tag: blip.tag }, { kind: 'sample', n: 2, tag: 'pack:fake' });
  const bd = sounds.find((s) => s.name === 'bd');
  assert.notEqual(bd.tag, 'pack:fake');
  assert.ok(sounds.some((s) => s.name === 'sawtooth' && s.kind === 'synth'));
});

test('proxy: only the pinned commit of a loaded pack is fetched', async () => {
  const before = asked.length;
  assert.equal((await fetch(`${server.origin}/gh/someone/else/main/strudel.json`)).status, 404);
  assert.equal((await fetch(`${server.origin}/gh/${pack.repo}/other-commit/strudel.json`)).status, 404);
  assert.equal((await fetch(`${server.origin}/gh/${pack.repo}/${pack.ref}/..%2F..%2Fsecret`)).status, 400);
  assert.equal(asked.length, before, 'nothing reached the upstream');
  assert.equal((await fetch(`${server.origin}/gh/${pack.repo}/${pack.ref}/missing.wav`)).status, 404);
});

test('packs: the registry and its choice', () => {
  assert.ok(selectPacks('').every((p) => p.default) && selectPacks('').length > 0);
  assert.deepEqual(selectPacks('none'), []);
  assert.equal(selectPacks('all').length, PUBLIC_PACKS.length);
  assert.deepEqual(selectPacks('sa-pad,dirt').map((p) => p.id), ['sa-pad', 'dirt']);
  assert.throws(() => selectPacks('nope'), /no pack "nope"/);
  for (const p of PUBLIC_PACKS) {
    assert.match(p.ref, /^[0-9a-f]{40}$/, `${p.id} is pinned to a commit`);
    assert.equal(packBase(p), `/gh/${p.repo}/${p.ref}/`);
    assert.ok(p.license && p.about, `${p.id} says what it is and under which terms`);
  }
  assert.throws(() => packBase({ id: 'x', repo: '../etc', ref: 'main' }), /bad repository|owner\/name/);
});

test('an engine that /health reports is ready for every request', async () => {
  // A client waits for `engine` in /health and asks for /sounds at once (evercycle.evolve does).
  const probe = http.createServer();
  await new Promise((done) => probe.listen(0, '127.0.0.1', done));
  const port = probe.address().port;
  await new Promise((done) => probe.close(done));
  const starting = startServer({ port, pages: 1, publicPacks: [] });
  try {
    let health;
    for (let i = 0; i < 600 && !health?.engine; i++) {
      health = await fetch(`http://127.0.0.1:${port}/health`).then((r) => r.json()).catch(() => undefined);
      if (!health?.engine) await new Promise((done) => setTimeout(done, 25));
    }
    assert.ok(health?.engine, 'the engine came up');
    const { sounds } = await (await fetch(`http://127.0.0.1:${port}/sounds`)).json();
    assert.ok(Array.isArray(sounds) && sounds.length === health.engine.sounds, 'the sound list is there as soon as the engine is');
    assert.deepEqual(health.engine.packs, []);
  } finally {
    await (await starting).close();
  }
});

test('live controls: set, read, remove', async () => {
  const post = (body) => fetch(`${server.origin}/live/control`, { method: 'POST', headers: { 'content-type': 'application/json' }, body: JSON.stringify(body) }).then((r) => r.json());
  const set = await post({ style: 'acid trance', change: 0.2, 'Bad Name': 1, nested: { a: 1 }, energy: 'x'.repeat(900) });
  assert.deepEqual(set.controls, { style: 'acid trance', change: 0.2, energy: 'x'.repeat(500) });
  const state = await (await fetch(`${server.origin}/live/state`)).json();
  assert.deepEqual(state.controls, set.controls);
  assert.equal(state.controlSeq, 1);
  const cleared = await post({ style: null, energy: '' });
  assert.deepEqual(cleared.controls, { change: 0.2 });
  assert.equal((await post({})).controlSeq, 2, 'nothing changed, nothing announced');
});
