// Bundle the browser runtime (Strudel + our EC API) into one file. Run: node build.mjs
import { build } from 'esbuild';
import { fileURLToPath } from 'node:url';
import path from 'node:path';

const here = path.dirname(fileURLToPath(import.meta.url));
await build({
  entryPoints: [path.join(here, 'src/page/entry.mjs')],
  bundle: true,
  format: 'iife',
  platform: 'browser',
  target: 'chrome120',
  outfile: path.join(here, 'dist/strudel-bundle.js'),
  logLevel: 'info',
  legalComments: 'linked',
});
