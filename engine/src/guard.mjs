// Static gate for model-written Strudel code. It runs before anything is evaluated and
// keeps candidates inside the pattern DSL: no loops, no assignments, no reach into the page.
// It is defence in depth, not the security boundary; that is the locked-down browser page.
import { parse } from 'acorn';

const ALLOWED_NODES = new Set([
  'Program', 'ExpressionStatement', 'LabeledStatement', 'VariableDeclaration', 'VariableDeclarator',
  'CallExpression', 'MemberExpression', 'Identifier', 'Literal', 'TemplateLiteral', 'TemplateElement',
  'ArrowFunctionExpression', 'ArrayExpression', 'ObjectExpression', 'Property', 'UnaryExpression',
  'BinaryExpression', 'LogicalExpression', 'ConditionalExpression', 'SpreadElement', 'BlockStatement',
  'ReturnStatement', 'ChainExpression', 'EmptyStatement',
]);

const FORBIDDEN_NAMES = new Set([
  'constructor', 'prototype', '__proto__', '__defineGetter__', '__defineSetter__', '__lookupGetter__',
  '__lookupSetter__', 'window', 'globalThis', 'self', 'document', 'top', 'parent', 'frames', 'eval',
  'Function', 'fetch', 'XMLHttpRequest', 'WebSocket', 'EventSource', 'Worker', 'SharedWorker', 'navigator',
  'location', 'localStorage', 'sessionStorage', 'indexedDB', 'caches', 'cookie', 'postMessage',
  'setTimeout', 'setInterval', 'requestAnimationFrame', 'queueMicrotask', 'importScripts', 'process',
  'require', 'module', 'Reflect', 'Proxy', 'EC',
]);

// Names Strudel puts in scope that reach outside the pattern language (I/O, engine plumbing,
// redefining the language). Generated code may not call them.
const DENIED_SCOPE = [
  /^(evaluate|evalScope|strudelScope|transpiler|repl|webaudioRepl|webaudioOutput|superdough|superdoughTrigger)$/,
  /^(samples|soundMap|tables|aliasBank|getSound|loadBuffer|loadSoundfont|setSoundfontUrl|soundfontList)$/,
  /^(register|registerControl|registerSound|registerSynthSounds|registerZZFXSounds|registerSoundfonts)$/,
  /^(registerWorklet|registerSampleSource|registerWidgetType|registerLanguage)$/,
  /^(renderPatternAudio|initAudio|initAudioOnFirstClick|logger|errorLogger|setLogger)$/,
  /AudioContext|AudioController|Worklet|^set(Time|ClockTime|IsStarted|Pattern|ScheduleFunc|CpsFunc|Trigger)$/,
  /^(connectToDestination|getDestination|getAudioDevices|setDefaultAudioContext|resetGlobalEffects|resetLoadedSounds)$/,
  /^(midi|osc|serial|csound|speak|hydra|initHydra|getDrawContext|cleanupDraw|loadCsound|loadOrc|mqtt|gamepad)/i,
];

export function allowedGlobals(scopeNames) {
  const ok = new Set(['Math', 'undefined', 'NaN', 'Infinity']);
  for (const name of scopeNames) {
    if (FORBIDDEN_NAMES.has(name)) continue;
    if (DENIED_SCOPE.some((re) => re.test(name))) continue;
    ok.add(name);
  }
  return ok;
}

export const LIMITS = { maxChars: 6000, maxLines: 160, maxStringLength: 600, maxNumber: 1e6, maxDepth: 60 };

class Reject extends Error {}

/**
 * @param {string} code
 * @param {Set<string>} [globals] names from allowedGlobals(); omit to skip the free-identifier check
 * @returns {{ok: true, labels: string[]} | {ok: false, stage: 'guard', error: string}}
 */
export function guard(code, globals, limits = LIMITS) {
  try {
    if (typeof code !== 'string' || !code.trim()) throw new Reject('empty code');
    if (code.length > limits.maxChars) throw new Reject(`code longer than ${limits.maxChars} chars`);
    if (code.split('\n').length > limits.maxLines) throw new Reject(`more than ${limits.maxLines} lines`);
    let ast;
    try {
      ast = parse(code, { ecmaVersion: 2022, sourceType: 'script', locations: true });
    } catch (err) {
      throw new Reject(`syntax: ${err.message}`);
    }
    const declared = new Set();
    const labels = [];
    const collect = (node) => {
      if (!node || typeof node.type !== 'string') return;
      if (node.type === 'VariableDeclarator') {
        if (node.id.type !== 'Identifier') throw new Reject(at(node, 'destructuring is not allowed'));
        declared.add(node.id.name);
      }
      if (node.type === 'ArrowFunctionExpression') {
        for (const p of node.params) {
          if (p.type !== 'Identifier') throw new Reject(at(node, 'only plain arrow parameters are allowed'));
          declared.add(p.name);
        }
      }
      each(node, collect);
    };
    collect(ast);

    // Every call of a chain (`s("bd").gain(1).room(1)`) is two levels deeper than the one after it, so
    // a long chain meets the depth limit without any nesting: say which of the two it was.
    const chained = (node) => {
      let n = 0;
      for (let c = node; c?.type === 'CallExpression'; c = c.callee.type === 'MemberExpression' ? c.callee.object : null) n++;
      return n;
    };
    let longest = 0;
    const visit = (node, parent, key, depth) => {
      if (!node || typeof node.type !== 'string') return;
      if (parent.type === 'Program') longest = 0;
      if (node.type === 'CallExpression' && key !== 'object') longest = Math.max(longest, chained(node));
      if (depth > limits.maxDepth)
        throw new Reject(at(node, longest * 2 > limits.maxDepth * 0.7
          ? `${longest} calls chained in one layer are too many, about ${limits.maxDepth / 2 - 1} fit: replace or remove calls in it, or edit another layer`
          : 'expression nested too deeply'));
      if (!ALLOWED_NODES.has(node.type)) throw new Reject(at(node, `${node.type} is not allowed`));
      switch (node.type) {
        case 'LabeledStatement':
          if (parent.type !== 'Program') throw new Reject(at(node, 'labels only at top level'));
          labels.push(node.label.name);
          visit(node.body, node, 'body', depth + 1);
          return; // the label itself is not a variable reference
        case 'VariableDeclaration':
          if (parent.type !== 'Program' && parent.type !== 'BlockStatement')
            throw new Reject(at(node, 'misplaced declaration'));
          break;
        case 'BlockStatement':
          if (parent.type !== 'ArrowFunctionExpression') throw new Reject(at(node, 'block not allowed here'));
          break;
        case 'ArrowFunctionExpression':
          if (node.async) throw new Reject(at(node, 'async is not allowed'));
          break;
        case 'TemplateLiteral':
          if (node.expressions.length) throw new Reject(at(node, 'template interpolation is not allowed'));
          break;
        case 'Literal':
          if (node.regex || typeof node.value === 'bigint') throw new Reject(at(node, 'literal kind not allowed'));
          if (typeof node.value === 'string' && node.value.length > limits.maxStringLength)
            throw new Reject(at(node, `string longer than ${limits.maxStringLength}`));
          if (typeof node.value === 'number' && Math.abs(node.value) > limits.maxNumber)
            throw new Reject(at(node, `number larger than ${limits.maxNumber}`));
          break;
        case 'MemberExpression':
          if (node.computed) {
            const p = node.property;
            if (!(p.type === 'Literal' && typeof p.value === 'number'))
              throw new Reject(at(node, 'computed member access is not allowed'));
          } else if (FORBIDDEN_NAMES.has(node.property.name)) {
            throw new Reject(at(node, `.${node.property.name} is not allowed`));
          }
          visit(node.object, node, 'object', depth + 1);
          if (node.computed) visit(node.property, node, 'property', depth + 1);
          return;
        case 'Property':
          if (node.computed || node.kind !== 'init' || node.method)
            throw new Reject(at(node, 'only plain object properties are allowed'));
          if (node.key.type === 'Identifier' && FORBIDDEN_NAMES.has(node.key.name))
            throw new Reject(at(node, `key ${node.key.name} is not allowed`));
          visit(node.value, node, 'value', depth + 1);
          return;
        case 'VariableDeclarator':
          if (FORBIDDEN_NAMES.has(node.id.name)) throw new Reject(at(node, `${node.id.name} is not allowed`));
          if (node.init) visit(node.init, node, 'init', depth + 1);
          return;
        case 'Identifier': {
          const isParam = parent.type === 'ArrowFunctionExpression' && key === 'params';
          if (FORBIDDEN_NAMES.has(node.name)) throw new Reject(at(node, `${node.name} is not allowed`));
          if (!isParam && globals && !declared.has(node.name) && !globals.has(node.name))
            throw new Reject(at(node, `unknown name ${node.name}`));
          return;
        }
      }
      each(node, (child, childKey) => visit(child, node, childKey, depth + 1));
    };
    visit(ast, { type: 'Root' }, 'root', 0);
    return { ok: true, labels };
  } catch (err) {
    if (err instanceof Reject) return { ok: false, stage: 'guard', error: err.message };
    throw err;
  }
}

function each(node, fn) {
  for (const key of Object.keys(node)) {
    if (key === 'loc' || key === 'start' || key === 'end' || key === 'type') continue;
    const value = node[key];
    if (Array.isArray(value)) value.forEach((v) => v && typeof v.type === 'string' && fn(v, key));
    else if (value && typeof value.type === 'string') fn(value, key);
  }
}

function at(node, message) {
  return `${message} (line ${node.loc?.start.line ?? '?'})`;
}
