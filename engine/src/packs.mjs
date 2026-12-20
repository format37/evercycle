// Public sample packs added to the default palette (docs/kickoff.md, step 4).
// Each is a GitHub repository with a strudel.json sample map, the form that strudel.cc loads with
// `samples('github:owner/repo')`. Generated code cannot call `samples`, so the engine loads them.
// A pack is pinned to one commit: its map and files are fetched through the proxy (/gh/, see
// static.mjs) only under that commit's path and kept in data/cache/gh/, so a render does not
// change when the repository does.
//
// A pack never replaces a sound the default palette already has (`bd`, `hh`, `metal`, ...), and
// of two packs the one listed first keeps a shared name: programs that played before a pack was
// added still sound the same.
//
// EC_PUBLIC_PACKS chooses: unset is every pack marked `default`, "all" every pack, "none" none, or
// a list of ids separated by commas.
export const GITHUB_RAW = 'https://raw.githubusercontent.com/';

export const PUBLIC_PACKS = [
  {
    id: 'dirt', repo: 'tidalcycles/Dirt-Samples', ref: 'c74fc80f8db8038f6a33648ffef5ac00a07ad402', default: true,
    license: 'none stated; the sample set of TidalCycles and SuperDirt, of mixed origin',
    about: 'the full Dirt-Samples set (strudel.cc preloads ten of its folders): drum hits, 808 and 909 kits, breaks, basses, stabs, rave and jungle sounds',
  },
  {
    id: 'clean-breaks', repo: 'yaxu/clean-breaks', ref: 'df569e8de311c8f042f6e53f89d08c6162d32c9b', default: true,
    license: 'none stated', about: 'classic breakbeats as loops, one or two bars each',
  },
  {
    id: 'sa-breaks', repo: 'switchangel/breaks', ref: '13784b105c6f55eb20653a510f70e6df1f1b6e32', default: true,
    license: 'Unlicense (public domain)', about: "Switch Angel's five two-bar breaks",
  },
  {
    id: 'sa-pad', repo: 'switchangel/pad', ref: '4f1b7bbddc72556a4246cc24e5ef282812f44d80', default: true,
    license: 'Unlicense (public domain)', about: "Switch Angel's five pad recordings",
  },
  {
    id: 'crate', repo: 'eddyflux/crate', ref: '11c0a953128f2026b0c1c477188c49311de1bbf5', default: true,
    license: 'none stated', about: 'drum and percussion hits (crate_bd, crate_sd, crate_hh, ...)',
  },
  {
    id: 'garden', repo: 'mot4i/garden', ref: 'e1e1ad2bdb2b09106d3bdd8e076f862c39e9ef13', default: true,
    license: 'free to use, share and adapt with credit (README)', about: 'drum hits re-amped through analog gear (garden_bd, ...), loops, strings, fx',
  },
  {
    id: 'fox', repo: 'Bubobubobubobubo/Dough-Fox', ref: 'bfcd9f8ba2f60dfe762e6fb5e60f668461de275c', default: true,
    license: 'none stated; the default samples of FoxDot', about: 'drum hits, kicks of several characters, stabs, noises',
  },
  {
    id: 'amen', repo: 'Bubobubobubobubo/Dough-Amen', ref: '7e218a9ac0207c075a3b02ebafa619279829e50c', default: true,
    license: 'none stated', about: 'three amen breaks cut into single hits',
  },
  {
    // Samples lifted from records, shared by their compiler "for educational purposes only": not loaded unless asked for.
    id: 'blu-mar-ten', repo: 'sonidosingapura/blu-mar-ten', ref: 'f8213979b79b7001e09f163802afe29e5b5429b7', default: false,
    license: 'educational use only (README); taken from jungle records of 1989 to 1999',
    about: 'jungle and drum and bass: basses, breaks, pads, riffs, fx, vocals',
  },
];

const ID = /^[\w.-]+$/;

/** The packs an engine loads: `choice` is EC_PUBLIC_PACKS (see above). Unknown ids are an error. */
export function selectPacks(choice = process.env.EC_PUBLIC_PACKS, all = PUBLIC_PACKS) {
  const text = (choice ?? '').trim();
  if (!text) return all.filter((p) => p.default);
  if (text === 'none' || text === '0') return [];
  if (text === 'all') return [...all];
  return text.split(',').map((id) => {
    const pack = all.find((p) => p.id === id.trim());
    if (!pack) throw new Error(`EC_PUBLIC_PACKS: no pack "${id.trim()}" (known: ${all.map((p) => p.id).join(', ')})`);
    return pack;
  });
}

/** The loopback path a pack is served under, e.g. /gh/yaxu/clean-breaks/<commit>/ */
export function packBase(pack) {
  for (const part of [...String(pack.repo).split('/'), String(pack.ref)]) {
    if (!ID.test(part) || part === '.' || part === '..') throw new Error(`pack ${pack.id}: bad repository or commit`);
  }
  if (String(pack.repo).split('/').length !== 2) throw new Error(`pack ${pack.id}: repo must be owner/name`);
  return `/gh/${pack.repo}/${pack.ref}/`;
}
