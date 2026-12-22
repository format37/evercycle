import test from 'node:test';
import assert from 'node:assert/strict';
import { guard, allowedGlobals } from '../src/guard.mjs';

const globals = allowedGlobals(['s', 'note', 'n', 'stack', 'sine', 'setcpm', 'samples', 'evaluate', 'getAudioContext', 'register']);

test('accepts ordinary layered Strudel', () => {
  const r = guard('setcpm(130/4)\n$: s("bd*4").bank("RolandTR909")\nbass: note("c2 eb2").s("sawtooth").lpf(sine.range(200, 2000).slow(8))', globals);
  assert.equal(r.ok, true);
  assert.deepEqual(r.labels, ['$', 'bass']);
});

test('accepts locals and arrow callbacks', () => {
  assert.equal(guard('const x = n("0 2 4")\n$: x.off(1/8, p => p.add(7))', globals).ok, true);
});

test('a chain that is too long is called that, and nesting is called nesting', () => {
  const chain = guard('$: note("c2")\n$: s("bd")' + '.gain(1)'.repeat(35), globals);
  assert.match(chain.error, /36 calls chained in one layer are too many, about 29 fit: replace or remove/);
  assert.equal(guard('$: s("bd")' + '.gain(1)'.repeat(26), globals).ok, true);
  const nested = guard('$: ' + 'stack('.repeat(70) + 's("bd")' + ')'.repeat(70), globals);
  assert.equal(nested.ok, false);
  assert.match(nested.error, /nested too deeply/);
});

for (const [name, code] of [
  ['loops', 'while(true){}'],
  ['network', 'fetch("http://example.com")'],
  ['constructor escape', '$: s("bd").constructor.constructor("return 1")()'],
  ['computed access', '$: s("bd")["constructor"]'],
  ['dynamic import', 'import("fs")'],
  ['assignment', 'x = 3'],
  ['template interpolation', '$: s(`bd ${1}`)'],
  ['sample loading', 'samples("github:someone/pack")'],
  ['engine plumbing', 'getAudioContext()'],
  ['redefining the language', 'register("x", (p) => p)'],
  ['unknown free name', '$: mystery("bd")'],
  ['syntax error', '$: s("bd*4"'],
  ['function declaration', 'function f(){ return 1 }'],
  ['new', 'new Worker("x")'],
]) {
  test(`rejects ${name}`, () => {
    const r = guard(code, globals);
    assert.equal(r.ok, false, JSON.stringify(r));
    assert.equal(r.stage, 'guard');
  });
}

test('rejects oversized input', () => {
  assert.equal(guard('$: s("bd")\n'.repeat(400), globals).ok, false);
  assert.equal(guard(`$: s("${'bd '.repeat(400)}")`, globals).ok, false);
});
