// Browser-side Strudel runtime shared by the headless worker page and the live player.
// Bundled by build.mjs into dist/strudel-bundle.js and exposed as window.EC.
// Everything a model writes is evaluated HERE, inside the browser sandbox, never in Node.
import * as core from '@strudel/core';
import * as mini from '@strudel/mini';
import * as tonal from '@strudel/tonal';
import * as edo from '@strudel/edo';
import * as webaudio from '@strudel/webaudio';
import { transpiler } from '@strudel/transpiler';
import { registerSoundfonts, setSoundfontUrl } from '@strudel/soundfonts';
import { DIRT_SUBSET } from './dirt-subset.mjs';

const { Pattern, evalScope, strudelScope, silence, valueToMidi } = core;
const { webaudioRepl, registerSynthSounds, registerZZFXSounds, samples, aliasBank, soundMap } = webaudio;

// Sample maps and audio come through the engine's caching proxy (/cdn -> strudel.b-cdn.net,
// /sf -> the soundfont host), so pages only ever talk to loopback and renders work offline
// once a sound has been fetched.
// The palette is the default one of strudel.cc (website/src/repl/prebake.mjs), minus user uploads.
async function loadDefaultSounds({ soundfonts = true, cdn = `${location.origin}/cdn`, sf = `${location.origin}/sf` } = {}) {
  const CDN = cdn;
  if (soundfonts) setSoundfontUrl(sf);
  const jobs = [
    registerSynthSounds(),
    registerZZFXSounds(),
    samples(`${CDN}/piano.json`, `${CDN}/piano/`, { prebake: true }),
    samples(`${CDN}/vcsl.json`, `${CDN}/VCSL/`, { prebake: true }),
    samples(`${CDN}/tidal-drum-machines.json`, `${CDN}/tidal-drum-machines/machines/`, {
      prebake: true,
      tag: 'drum-machines',
    }),
    samples(`${CDN}/uzu-drumkit.json`, `${CDN}/uzu-drumkit/`, { prebake: true, tag: 'drum-machines' }),
    samples(`${CDN}/uzu-wavetables.json`, `${CDN}/uzu-wavetables/`, { prebake: true }),
    samples(`${CDN}/mridangam.json`, `${CDN}/mrid/`, { prebake: true, tag: 'drum-machines' }),
    samples(DIRT_SUBSET, `${CDN}/Dirt-Samples/`, { prebake: true }),
  ];
  if (soundfonts) jobs.push(registerSoundfonts());
  const settled = await Promise.allSettled(jobs);
  await aliasBank(`${CDN}/tidal-drum-machines-alias.json`).catch?.(() => {});
  return settled.filter((r) => r.status === 'rejected').map((r) => String(r.reason?.message || r.reason));
}

// Visual helpers have no meaning without an editor: make them no-ops so code written
// for strudel.cc still evaluates.
const VISUALS = ['pianoroll', 'punchcard', 'scope', 'tscope', 'fscope', 'spiral', 'pitchwheel', 'spectrum', 'markcss'];
function stubVisuals() {
  for (const name of VISUALS) {
    for (const key of [name, `_${name}`]) {
      if (typeof Pattern.prototype[key] !== 'function') {
        Pattern.prototype[key] = function () {
          return this;
        };
      }
    }
  }
}

let repl;
let lastEvalError;
let initPromise;
let extraNames = [];

// The editor's slider widget does not exist without an editor. The transpiler turns
// `slider(v, min, max)` into `sliderWithID(id, v, min, max)`; both stand for the value they show.
window.sliderWithID = (id, value) => value;
window.slider = (value) => value;

// Sample packs beyond the default palette, each a strudel.json map: the public ones of
// packs.mjs (their map is fetched through the proxy; they only add names, so no sound that
// existed before is replaced) and then the local folders of EC_PACKS (which may replace any).
// Returns what each pack did: {id, added, kept} or {id, error}.
async function loadPacks() {
  const packs = await fetch(`${location.origin}/packs.json`).then((r) => (r.ok ? r.json() : [])).catch(() => []);
  const report = [];
  for (const pack of packs) {
    try {
      const source = pack.map || (await fetch(`${location.origin}${pack.mapUrl}`).then((r) => (r.ok ? r.json() : Promise.reject(new Error(`map: HTTP ${r.status}`)))));
      const taken = soundMap.get();
      const map = {};
      let kept = 0;
      for (const [name, files] of Object.entries(source)) {
        if (name === '_base') continue;
        if (pack.addOnly && taken[name.toLowerCase().replace(/\s+/g, '_')]) {
          kept++;
          continue;
        }
        const local = (f) => String(f).replace(/^\//, '');
        map[name] = Array.isArray(files) ? files.map(local) : typeof files === 'string' ? local(files) : Object.fromEntries(Object.entries(files).map(([k, f]) => [k, Array.isArray(f) ? f.map(local) : local(f)]));
      }
      await samples(map, `${location.origin}${pack.base}`, { tag: `pack:${pack.id}` });
      report.push({ id: pack.id, added: Object.keys(map).length, kept });
    } catch (err) {
      report.push({ id: pack.id, error: String(err.message || err) });
    }
  }
  return report;
}

// Page code that programs rely on (EC_PRELUDE), such as an artist's library of custom functions.
// It is evaluated like a program, once; the names it adds to the page become usable names.
async function loadPrelude() {
  const code = await fetch(`${location.origin}/prelude`).then((r) => (r.status === 200 ? r.text() : '')).catch(() => '');
  if (!code) return undefined;
  const before = new Set(Object.getOwnPropertyNames(window));
  const scopeBefore = new Set(Object.keys(strudelScope));
  lastEvalError = undefined;
  await repl.evaluate(code, false);
  extraNames = [
    ...Object.getOwnPropertyNames(window).filter((k) => !before.has(k)),
    ...Object.keys(strudelScope).filter((k) => !scopeBefore.has(k)),
  ];
  return lastEvalError ? String(lastEvalError.message || lastEvalError) : `${extraNames.length} names`;
}

function init(options = {}) {
  if (initPromise) return initPromise;
  initPromise = (async () => {
    mini.miniAllStrings();
    // Hand webaudioRepl a context of our own: when it has to create the default one it
    // registers it twice, and superdough 1.4.0 closes a context that is registered again.
    repl = webaudioRepl({
      audioContext: new AudioContext(),
      transpiler,
      onEvalError: (err) => {
        lastEvalError = err;
      },
      ...(options.repl || {}),
    });
    await evalScope(evalScope, core, mini, tonal, edo, webaudio, { hush: () => silence });
    stubVisuals();
    // The repl adds setcpm/setcps/all/each/hush to the scope on first evaluation.
    await repl.evaluate('silence', false);
    const soundErrors = options.sounds === false ? [] : await loadDefaultSounds(options);
    const packs = await loadPacks();
    const prelude = await loadPrelude();
    await repl.evaluate('silence', false); // a prelude may leave a pattern or a tempo behind
    return { sounds: Object.keys(soundMap.get()).length, scope: Object.keys(strudelScope).length, soundErrors, packs, prelude };
  })();
  return initPromise;
}

function scopeNames() {
  return [...new Set([...Object.keys(strudelScope), ...extraNames, 'slider', 'sliderWithID'])];
}

function soundNames() {
  return Object.keys(soundMap.get());
}

// What there is to play, for whoever writes programs: the kind of each sound (sample, synth,
// soundfont, ...), how many samples a name holds (`name:0` to `name:n-1`), and the pack or
// group it came with.
function soundList() {
  return Object.entries(soundMap.get()).map(([name, sound]) => {
    const data = sound.data || {};
    const files = data.samples;
    const n = Array.isArray(files) ? files.length : files && typeof files === 'object' ? Object.keys(files).length : data.fonts?.length || 1;
    return { name, kind: data.type || 'other', n, ...(data.tag ? { tag: data.tag } : {}), ...(files && !Array.isArray(files) && typeof files === 'object' ? { pitched: true } : {}) };
  });
}

async function evaluateQuiet(code) {
  lastEvalError = undefined;
  const pattern = await repl.evaluate(code, false);
  if (lastEvalError || !pattern) {
    const err = lastEvalError || new Error('evaluation produced no pattern');
    return { ok: false, error: String(err.message || err) };
  }
  return { ok: true, pattern, cps: repl.scheduler.cps };
}

async function check(code) {
  await init();
  const r = await evaluateQuiet(code);
  return r.ok ? { ok: true, cps: r.cps } : r;
}

const KEEP = new Set([
  's', 'n', 'note', 'freq', 'gain', 'velocity', 'bank', 'pan', 'cutoff', 'lpf', 'hpf', 'hcutoff', 'resonance',
  'room', 'size', 'delay', 'delaytime', 'delayfeedback', 'attack', 'decay', 'sustain', 'release', 'speed',
  'begin', 'end', 'cut', 'orbit', 'shape', 'distort', 'crush', 'coarse', 'vowel', 'legato', 'clip', 'id',
]);

function plain(value) {
  const out = {};
  if (value === null || typeof value !== 'object') return { value: typeof value === 'function' ? '[fn]' : value };
  for (const [k, v] of Object.entries(value)) {
    if (!KEEP.has(k)) continue;
    if (typeof v === 'number' || typeof v === 'string' || typeof v === 'boolean') out[k] = v;
  }
  return out;
}

function soundKey(v) {
  if (typeof v.s !== 'string') return undefined;
  const name = v.s.split(':')[0];
  return (v.bank ? `${v.bank}_${name}` : name).toLowerCase().replace(/\s+/g, '');
}

// Query the pattern without producing audio. This is the cheap gate every candidate edit goes through.
async function events(code, { cycles = 4, from = 0, maxHaps = 4096 } = {}) {
  await init();
  const r = await evaluateQuiet(code);
  if (!r.ok) return r;
  let haps;
  try {
    haps = r.pattern.queryArc(from, from + cycles, { _cps: r.cps }).filter((h) => h.hasOnset());
  } catch (err) {
    return { ok: false, error: `query: ${err.message || err}` };
  }
  if (haps.length > maxHaps) return { ok: false, error: `too many events: ${haps.length} > ${maxHaps}` };
  const known = soundMap.get();
  const unknown = new Set();
  const invalid = new Set();
  const out = [];
  for (const h of haps) {
    let v = h.value;
    const p = plain(v);
    let midi;
    // Events the synth would refuse (and leave out of the audio) can be told from their values:
    // a note that is not a note, such as a chord name, or a control that is not a finite number.
    try {
      if (v && typeof v === 'object' && (v.note !== undefined || v.freq !== undefined)) {
        if (v.note !== null && typeof v.note === 'object') throw new Error('note is an object');
        midi = valueToMidi(v);
        if (!Number.isFinite(midi)) throw new Error(`not a note: ${JSON.stringify(v.note ?? v.freq)}`);
      }
    } catch (err) {
      midi = undefined;
      invalid.add(String(err.message || err).slice(0, 60));
    }
    if (v && typeof v === 'object') {
      for (const [k, val] of Object.entries(v)) {
        if (typeof val === 'number' && !Number.isFinite(val)) invalid.add(`${k} is not a finite number`);
      }
    }
    const key = soundKey(p);
    if (key && !known[key]) unknown.add(key);
    out.push({ b: h.whole.begin.valueOf(), e: h.whole.end.valueOf(), ...p, ...(midi !== undefined ? { midi } : {}) });
  }
  out.sort((a, b) => a.b - b.b);
  return { ok: true, cps: r.cps, cycles, haps: out, unknownSounds: [...unknown], invalidEvents: [...invalid] };
}

function bytesToBase64(bytes) {
  let s = '';
  const CH = 0x8000;
  for (let i = 0; i < bytes.length; i += CH) s += String.fromCharCode.apply(null, bytes.subarray(i, i + CH));
  return btoa(s);
}

// 16-bit PCM WAV of an AudioBuffer (interleaved, clipped at full scale like any sound card).
function wavBytes(buffer, skip = 0, gain = 1, limit = false) {
  const channels = buffer.numberOfChannels;
  const frames = buffer.length - skip;
  const out = new DataView(new ArrayBuffer(44 + frames * channels * 2));
  const text = (at, str) => [...str].forEach((ch, i) => out.setUint8(at + i, ch.charCodeAt(0)));
  text(0, 'RIFF');
  out.setUint32(4, 36 + frames * channels * 2, true);
  text(8, 'WAVEfmt ');
  out.setUint32(16, 16, true);
  out.setUint16(20, 1, true);
  out.setUint16(22, channels, true);
  out.setUint32(24, buffer.sampleRate, true);
  out.setUint32(28, buffer.sampleRate * channels * 2, true);
  out.setUint16(32, channels * 2, true);
  out.setUint16(34, 16, true);
  text(36, 'data');
  out.setUint32(40, frames * channels * 2, true);
  const data = Array.from({ length: channels }, (_, c) => buffer.getChannelData(c));
  let at = 44;
  for (let i = 0; i < frames; i++) {
    for (let c = 0; c < channels; c++) {
      const x = (data[c][i + skip] || 0) * gain;
      const v = limit ? Math.tanh(x) : Math.max(-1, Math.min(1, x));
      out.setInt16(at, v < 0 ? v * 0x8000 : v * 0x7fff, true);
      at += 2;
    }
  }
  return new Uint8Array(out.buffer);
}

// Offline (faster than realtime) render. This follows Strudel's export (renderPatternAudio in
// @strudel/webaudio) but does not call it: the published build of @strudel/webaudio 1.4.0 carries
// a second copy of superdough's output module with an audio context of its own, so in an export
// every event that sends to reverb or delay fails with "cannot connect to an AudioNode belonging
// to a different audio context" and is dropped. Here the one real superdough builds the whole
// graph. The tempo is taken as constant for the rendered span.
// Two options for listening (the reward wants the clipping as it is): `normalize` turns the whole
// render down when it would clip; `limit` saturates softly instead, which keeps the balance of a
// mix that is driven far over full scale on purpose (a kick written at many times unity gain).
// The gain used and the true peak are returned either way.
async function render(code, { cycles = 4, from = 0, sampleRate = 44100, maxPolyphony = 64, normalize = false, limit = false } = {}) {
  await init();
  const r = await evaluateQuiet(code);
  if (!r.ok) return r;
  const t0 = performance.now();
  const seconds = cycles / r.cps;
  // Events start a little after time zero and that lead-in is cut from the result: sidechain
  // ducking schedules 10 ms before its event, which the audio context refuses at time zero.
  const lead = 0.1;
  const failures = [];
  const timing = {};
  let buffer;
  let events = 0;
  try {
    const live = webaudio.getAudioContext();
    if (live.state !== 'closed') await live.close();
    const ctx = new OfflineAudioContext(2, Math.max(1, Math.ceil((seconds + lead) * sampleRate)), sampleRate);
    webaudio.setAudioContext(ctx);
    webaudio.setSuperdoughAudioController(null); // superdough makes a fresh one on this context
    await webaudio.initAudio({ maxPolyphony, multiChannelOrbits: false });
    // Ascending onset order matters for controls that depend on graph state, such as `cut`.
    const haps = r.pattern
      .queryArc(from, from + cycles, { _cps: r.cps })
      .filter((h) => h.hasOnset())
      .sort((a, b) => a.whole.begin.valueOf() - b.whole.begin.valueOf());
    events = haps.length;
    for (const hap of haps) {
      try {
        hap.ensureObjectValue();
        const t = (hap.whole.begin.valueOf() - from) / r.cps + lead;
        await webaudio.superdough(hap.value, t, hap.duration / r.cps, r.cps, t); // waits for samples to load
      } catch (err) {
        failures.push(String(err.message || err));
      }
    }
    // A reverb's impulse response is generated asynchronously after the first event that uses
    // it; rendering before it exists would leave the reverb out.
    timing.schedule = Math.round(performance.now() - t0);
    const orbits = Object.values(webaudio.getSuperdoughAudioController().nodes || {});
    const deadline = performance.now() + 5000;
    while (orbits.some((o) => o.reverbNode && !o.reverbNode.buffer) && performance.now() < deadline) {
      await new Promise((done) => setTimeout(done, 5));
    }
    timing.reverb = Math.round(performance.now() - t0) - timing.schedule;
    buffer = await ctx.startRendering();
  } catch (err) {
    return { ok: false, error: `render: ${err.message || err}` };
  } finally {
    webaudio.setAudioContext(null);
    webaudio.setSuperdoughAudioController(null);
    webaudio.resetGlobalEffects();
  }
  const skip = Math.round(lead * sampleRate);
  let peak = 0;
  for (let c = 0; c < buffer.numberOfChannels; c++) {
    const d = buffer.getChannelData(c);
    for (let i = skip; i < d.length; i++) peak = Math.max(peak, Math.abs(d[i]));
  }
  const gain = normalize && peak > 0.98 ? 0.98 / peak : 1;
  return {
    ok: true,
    cps: r.cps,
    cycles,
    seconds,
    sampleRate,
    peak: +peak.toFixed(4), // of the float mix; above 1 means the 16-bit file clips unless `normalize` is set
    gain: +gain.toFixed(4),
    renderMs: Math.round(performance.now() - t0),
    timing, // ms spent scheduling events (includes loading samples) and waiting for reverb impulse responses
    events,
    // Events superdough refused (an unknown sound, a bad parameter): they are missing from the audio.
    failedEvents: failures.length,
    failures: [...new Set(failures)].slice(0, 5),
    wavBase64: bytesToBase64(wavBytes(buffer, skip, gain, limit)),
  };
}

// ---- live playback (player page only) ----
async function play(code) {
  await init();
  lastEvalError = undefined;
  const pattern = await repl.evaluate(code, true);
  if (lastEvalError || !pattern) return { ok: false, error: String(lastEvalError?.message || 'no pattern') };
  return { ok: true, cps: repl.scheduler.cps };
}
function stop() {
  repl?.stop();
}
// Must run from a user gesture in a normal browser: loads the worklets and starts the clock.
async function resume() {
  await init();
  await webaudio.initAudio();
  await webaudio.getAudioContext().resume();
}
function position() {
  if (!repl) return { started: false };
  return { started: !!repl.state.started, cycle: repl.scheduler.now(), cps: repl.scheduler.cps };
}

window.EC = { init, check, events, render, play, stop, resume, position, scopeNames, soundNames, soundList };
