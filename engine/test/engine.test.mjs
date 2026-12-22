// Integration: needs Chrome and (on first run) network access to fetch the default sample maps.
import test from 'node:test';
import assert from 'node:assert/strict';
import { startServer } from '../src/server.mjs';

const CODE = 'setcpm(120/4)\n$: s("bd*4")\n$: note("c2 eb2 g2 c3").s("sawtooth").lpf(800)';
let server;
test.before(async () => {
  server = await startServer({ port: 0, pages: 1 });
});
test.after(async () => {
  await server?.close();
});

test('events: tempo, onsets and pitches', async () => {
  const r = await server.engine.events(CODE, { cycles: 2 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.cps, 0.5);
  assert.equal(r.haps.length, 16);
  assert.deepEqual(r.unknownSounds, []);
  assert.equal(r.haps.find((h) => h.note === 'c2').midi, 36);
});

test('events: flags unknown sounds', async () => {
  const r = await server.engine.events('$: s("definitely_not_a_sound*2")', { cycles: 1 });
  assert.equal(r.ok, true);
  assert.deepEqual(r.unknownSounds, ['definitely_not_a_sound']);
});

test('eval errors are reported, not thrown', async () => {
  const r = await server.engine.check('$: s("bd").notAMethod()');
  assert.equal(r.ok, false);
  assert.equal(r.stage, 'eval');
});

test('event explosion is refused', async () => {
  const r = await server.engine.events('$: s("bd*64").ply(64).fast(8)', { cycles: 4 });
  assert.equal(r.ok, false);
});

test('render: audible stereo WAV of the right length', async () => {
  const r = await server.engine.render(CODE, { cycles: 2 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.seconds, 4);
  const wav = Buffer.from(r.wavBase64, 'base64');
  assert.equal(wav.toString('ascii', 0, 4), 'RIFF');
  assert.equal(wav.readUInt16LE(22), 2);
  const frames = (wav.length - 44) / 4;
  assert.ok(frames >= 4 * 44100, `frames ${frames}`);
  let peak = 0;
  for (let i = 44; i < wav.length; i += 2) peak = Math.max(peak, Math.abs(wav.readInt16LE(i)));
  assert.ok(peak > 1000, `peak ${peak}`);
});

function pcm(result) {
  const wav = Buffer.from(result.wavBase64, 'base64');
  const out = new Int16Array((wav.length - 44) / 2);
  for (let i = 0; i < out.length; i++) out[i] = wav.readInt16LE(44 + 2 * i);
  return out;
}
const level = (x, from, to) => {
  let sum = 0;
  for (let i = Math.floor(from * x.length); i < Math.floor(to * x.length); i++) sum += Math.abs(x[i]);
  return sum / Math.max(1, Math.floor(to * x.length) - Math.floor(from * x.length));
};

// Regression: the export function of @strudel/webaudio 1.4.0 drops every event that sends to
// reverb or delay (two copies of superdough's output module in its build), so the engine has its
// own offline render. A kick on beat one of a one-second cycle leaves silence after it when dry.
test('render: reverb and delay are in the audio', async () => {
  const dry = await server.engine.render('setcpm(60)\n$: s("bd ~ ~ ~")', { cycles: 2 });
  const room = await server.engine.render('setcpm(60)\n$: s("bd ~ ~ ~").room(.9).size(4)', { cycles: 2 });
  const delay = await server.engine.render('setcpm(60)\n$: s("bd ~ ~ ~").delay(.8).delaytime(.25)', { cycles: 2 });
  for (const r of [dry, room, delay]) {
    assert.equal(r.ok, true, r.error);
    assert.equal(r.failedEvents, 0, JSON.stringify(r.failures));
  }
  assert.ok(level(pcm(dry), 0.0, 0.1) > 500, 'the dry kick is audible');
  assert.ok(level(pcm(dry), 0.4, 0.5) < 5, 'and gone before the next one');
  assert.ok(level(pcm(room), 0.0, 0.1) > 500, 'an event with reverb still plays');
  assert.ok(level(pcm(room), 0.4, 0.5) > 50, 'with a reverb tail');
  assert.ok(level(pcm(delay), 0.4, 0.5) > 50, 'and delay repeats');
});

test('render: events superdough cannot play are counted', async () => {
  const r = await server.engine.render('setcpm(60)\n$: s("definitely_not_a_sound bd")', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.equal(r.events, 2);
  assert.equal(r.failedEvents, 1);
});

test('HTTP API and cross-origin refusal', async () => {
  const post = (headers) => fetch(`${server.origin}/check`, { method: 'POST', headers: { 'content-type': 'application/json', ...headers }, body: JSON.stringify({ code: CODE }) });
  assert.equal((await (await post({})).json()).ok, true);
  assert.equal((await post({ origin: 'https://evil.example' })).status, 403);
});

test('events: values the synth would refuse are reported', async () => {
  const bad = await server.engine.events('$: note("Gm7 c3").s("sine")', { cycles: 1 });
  assert.equal(bad.ok, true, bad.error);
  assert.equal(bad.invalidEvents.length, 1, JSON.stringify(bad.invalidEvents));
  const nan = await server.engine.events('$: s("bd*2").lpf(Math.sqrt(-1))', { cycles: 1 });
  assert.deepEqual(nan.invalidEvents.length > 0, true, JSON.stringify(nan));
  const good = await server.engine.events(CODE, { cycles: 1 });
  assert.deepEqual(good.invalidEvents, []);
});

// Regression (docs/research.md, section 6): superdough draws random numbers for noise, reverb
// impulse responses and supersaw phases, so two renders of one program differed by more than a
// small edit does. The reward takes the difference between two renders for the edit.
test('render: the same program gives the same samples twice', async () => {
  const code =
    'setcpm(120/4)\n$: s("bd*4").duckorbit(2).duckdepth(0.8)\n' +
    '$: note("<[c3,eb3,g3] [bb2,d3,f3]>").s("supersaw").room(0.6).roomsize(4).orbit(2)\n' +
    '$: s("crackle*4").density(0.05)\n$: s("white*8").decay(0.05).gain(0.3)';
  const first = await server.engine.render(code, { cycles: 2, sampleRate: 22050 });
  assert.equal(first.ok, true, first.error);
  assert.equal(first.failedEvents, 0, JSON.stringify(first.failures));
  const a = pcm(first);
  const b = pcm(await server.engine.render(code, { cycles: 2, sampleRate: 22050 }));
  assert.equal(a.length, b.length);
  let worst = 0;
  for (let i = 0; i < a.length; i++) worst = Math.max(worst, Math.abs(a[i] - b[i]));
  assert.ok(level(a, 0, 1) > 300, 'the program is audible');
  assert.ok(worst <= 2, `two renders differ by up to ${worst} of 32768`); // the float sum of a chord's voices
});

// Regression: superdough times a duck with a callback of the audio clock, which an offline render
// does not wait for; the duck landed after the event, somewhere else in every render.
test('render: a duck lands on its event', async () => {
  const bass = '$: note("c3").s("sawtooth").lpf(2000).orbit(2)';
  const free = pcm(await server.engine.render(`setcpm(60)\n$: s("bd").gain(0)\n${bass}`, { cycles: 1 }));
  const ducked = pcm(await server.engine.render(`setcpm(60)\n$: s("bd").gain(0).duckorbit(2).duckdepth(1).duckattack(0.4)\n${bass}`, { cycles: 1 }));
  assert.ok(level(free, 0.02, 0.1) > 500, 'the bass plays from the start');
  assert.ok(level(ducked, 0.02, 0.1) < 0.2 * level(free, 0.02, 0.1), `ducked ${level(ducked, 0.02, 0.1)} against ${level(free, 0.02, 0.1)}`);
  assert.ok(level(ducked, 0.7, 0.9) > 0.8 * level(free, 0.7, 0.9), 'and comes back after the attack');
});

test('events: an exact fraction among the values of an event is no reason to refuse the program', async () => {
  const r = await server.engine.events('note("c3 e3").s("sawtooth").lpf(600).env("<0 0.2 0.5 1>")', { cycles: 1 });
  assert.equal(r.ok, true, r.error);
  assert.ok(r.haps.length > 0 && r.digest);
});

test('events: the digest covers the controls the listed events leave out', async () => {
  const a = await server.engine.events('$: note("c2*4").s("sawtooth").lpf(600).lpenv(2)', { cycles: 1 });
  const b = await server.engine.events('$: note("c2*4").s("sawtooth").lpf(600).lpenv(6)', { cycles: 1 });
  const again = await server.engine.events('$: note("c2*4").s("sawtooth").lpf(600).lpenv(2)   // the same', { cycles: 1 });
  assert.deepEqual(a.haps, b.haps, 'the filter envelope is not among the listed controls');
  assert.notEqual(a.digest, b.digest);
  assert.equal(a.digest, again.digest);
});
