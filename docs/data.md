# Data collected, for a fine-tuning dataset

Everything the project has gathered or produced that a dataset could be built from, as of
21 Dec 2026. Each source says what it is, where it is, its size and format, where it came from,
what it can teach and what to watch. `data/` and `runs/` are gitignored: the files are on this
machine only.

Two kinds of example can be built from it:

- **Program**: a brief (style, key, tempo, energy, instruction) → a whole Strudel program.
- **Edit**: the program that plays + direction (+ the edits so far) → one edit, in the JSON the
  writer of `stream`/`evolve` returns: `{"edits": [{"note", "changes": [{"layer", "code"}]}]}`.
  The prompt is `stream.Stream._request` and the cached guide `evolve.guide()` (`GUIDE` and the
  sound palette). Training on that exact format means a tuned model drops into
  `stream --writer ollama:...` with no new code.

Preference pairs (the same program, a kept and a rejected edit) come from the Astra loop only.

## Summary

| # | Source | Where | Size | Who wrote it | Labels | Use |
|---|---|---|---|---|---|---|
| 1 | Strudel-Synth corpus | `data/strudel-synth/`, `data/corpus/programs.jsonl` | 21,174 programs (20,999 evaluate) | Claude Opus 4.6, from MIDI, never heard | measured tags | language; program writing |
| 2 | Infill bench | `data/bench/infill.jsonl` | 300 | from 1 | none | **held out: do not train** |
| 3 | Strudel docs | `data/docs/strudel/` | 54 pages, 606 functions, 1,121 chunks | Strudel authors | none | API knowledge, RAG |
| 4 | Artist sessions (Switch Angel) | `data/sessions/` | 8 sessions, 75 states | the artist, transcribed from video | none (real choices) | edits as a person makes them |
| 5 | Seeds | `examples/seeds/` | 17 programs, 9 styles | written for the project; `trance-1` by GPT-6.3 Astra | style | openings, eval seeds |
| 6 | Astra loop (`evolve`) | `runs/evolve/*/NN-style/steps.jsonl` | 22 sessions, 82 steps, 328 candidates | GPT-6.3 Astra | Astra's verdict on each candidate; one kept | edits + preference pairs |
| 7 | Astra stream (`stream`) | `runs/stream/*/steps.jsonl` | 78 unique edits (67 Astra, 11 Qwen), 3 openings | Astra, Qwen via Ollama | kept, not heard; Alex liked one session | edits in the target format |
| 8 | Local editor logs (`jam`) | `runs/roll1-*`, `runs/eval-*`, `runs/depth*`, `runs/realtime-*`, `runs/jam-*` | 3,774 steps, 11,742 candidates | rule editor, diffusion models | the reward's scores | negatives mostly; see below |
| 9 | Ranked round 1 | `data/ranked/round1.jsonl` | 524 fills | diffusion editor, ranked by the reward | reward | not recommended |
| 10 | Judge results | `runs/judge/*.jsonl` | 103 + 18 + 14 + … pairwise verdicts | Astra listening | better/same/worse with reasons | which steps were improvements |
| 11 | Player feedback | `runs/feedback.jsonl` | 37 | Alex, thumbs in the player | +1 / -1 on a program | a small human signal |
| 12 | Switch Angel library and packs | `/home/alex/projects/switchangel/` | 1 function library, 4 sample packs | the artist | none | context for her sessions |
| 13 | Strudel repo: example tracks | `data/docs/strudel-src/website/src/repl/tunes.mjs`, `test/testtunes.mjs` | 32 + 20 tunes | Strudel authors (mostly Felix Roos) | none | whole human-written pieces |
| 14 | Strudel repo: drum patterns | `data/docs/strudel-src/website/src/repl/drum_patterns.mjs` | 492 patterns | converted from tidal-drum-patterns | named by genre | rhythm vocabulary |
| 15 | Strudel repo: examples with their events | `data/docs/strudel-src/test/__snapshots__/` | 543 doc examples, 31 tunes | Strudel's test suite | the exact events each plays | code → what it plays |

Sources 3, 13, 14 and 15 come from one cloned repository, and 4 (partly) and 12 from others: the
section "Cloned repositories" lists them with their commits.

## 1. Strudel-Synth corpus

- **What**: 21,174 complete Strudel programs, mean 52 lines and 1,090 characters, most layers with
  a descriptive comment (`// bass — sludgy root notes`).
- **Where**: raw `data/strudel-synth/` (`dataset.jsonl`, `answers/NNNNNN.js`, the MIDI in the
  tarball); checked `data/corpus/programs.jsonl`.
- **Origin**: https://huggingface.co/datasets/haiyewon/Strudel-Synth, written by Claude Opus 4.6
  from MIDI files. Licence CC BY 4.0 (credit the dataset).
- **Checked fields** (`programs.jsonl`): `id`, `ok` (evaluates in our engine), `code` (normalised to
  `$:` layers when that kept the events identical), `form`, `split` (train 19,783 / val 600 /
  bench 616 / none 175), `cps`, `unknown` (sound names that do not exist), `invalid` (events the
  synth refuses), `layers`, `chars`, `sym` (bpm, key, events per second, register, …), `density`.
- **Quality**: 20,999 evaluate; 5.9% name sounds that do not exist; 6.9% have events the synth
  refuses (chord names in `note()`, non-finite values); 14,200 have three or more layers. Only 15%
  carry a genre title (31 mention techno, 9 drum and bass). The notes are right and the sound
  design is flat: it was written from MIDI and never heard (docs/kickoff.md, finding 2).
- **Use**: teaches the language and sound names. Filter on `ok`, empty `unknown` and `invalid`, and
  `split == "train"`. Good for program writing; it will not teach taste or how to edit.
- **Already used for**: the diffusion editor's SFT (`models/diffcoder-sft`, `models/dcoder-sft`).

## 2. Infill bench (held out)

- `data/bench/infill.jsonl`, 300 programs from the corpus's `bench` split with one layer removed:
  `prefix`, `target`, `suffix`, `comment`, `tags`. `infill.v1.jsonl` is the earlier version.
- **Do not train on it**, nor on corpus rows with `split == "bench"`: it is how every model so far
  was compared (docs/bakeoff.md).

## 3. Strudel documentation

- **Where**: `data/docs/strudel/` (built by `python -m evercycle.refdocs`), from the Strudel
  repository at the release the engine runs (`@strudel/core` 1.3.0, commit `ef38980`); the
  checkout is `data/docs/strudel-src/`, the raw JSDoc export `data/docs/doc.json`.
- **Contents**: `pages/` 54 website pages (workshop, learn, understand, recipes, functions,
  technical-manual) with every interactive example as a ```js block; `functions/` 606 documented
  functions (description, synonyms, parameters, examples); `chunks.jsonl` 1,121 records (`id`,
  `kind`, `title`, `url` or `source`, `text`, `commit`).
- **Licence**: AGPL-3.0-or-later, Strudel contributors. Training on it is covered by the permission
  of 20 Dec 2026 (CLAUDE.md, Rules).
- **Use**: question → answer pairs about functions, or retrieval at inference time. The examples
  are one-liners: they teach correct calls, not music. Leave out `technical-manual` (developing
  Strudel itself). Functions after core 1.3 are not in it, on purpose.

## 4. Artist sessions (Switch Angel)

- **What**: a live-coding performance as the sequence of program states the artist went through,
  each with the time and a note on the edit. The only edits in the collection that a person made.
- **Where**: `data/sessions/incoming/switchangel/` (usable: `five-notes.json` 14 states,
  `ctm.json` "Coding Trance Music" 13, `cold-machines-2.json` "Coding sentient music for cold
  machines" 15); `data/sessions/dropped/switchangel/` (5 sessions, 33 states, left out: they need
  her function library, or nothing evaluates, e.g. "Trance Voice Control Test 01"); the files as
  received in `incoming/_as-received/`; rendered audition WAVs and notes in `audition/switchangel/`.
- **Format**: `evercycle-sessions/1` (docs/session-format-prompt.md): `sessions[]` with `artist`,
  `title`, `source` (the YouTube video), `permission`, `style`, `bpm`, `key`, `setup`,
  `sample_sources`, and the states.
- **Origin**: transcribed from the artist's videos by an external agent with the prompt in
  docs/session-format-prompt.md. Permission to train: Switch Angel, 20 Dec 2026 (CLAUDE.md).
- **Caveats**: transcription can be wrong; several sounds are hers and stand-ins were used for
  audition (`tbd` → `RolandTR909_bd`, listed in the audition README); her library is in
  `/home/alex/projects/switchangel/strudel-scripts/`, and the engine loads it with `EC_PRELUDE`.
- **Use**: 42 usable edit pairs (state → next state). Few, but they show how a person works: three
  of four edits stay on the layer edited before, most edits change one modifier or one number
  (docs/kickoff.md, findings 3 and 8). Weight them up, or keep them for evaluation (`ingest --holdout`).

## 5. Seeds

- `examples/seeds/<style>-N.js`: 17 programs, one of trance and two each of ambient, drum and bass, electro, hard
  industrial techno, kraftwerk, lo-fi, synthwave and techno. Written for the project as starting
  points of the jam loop and the sweeps. Use as openings or keep as evaluation seeds. `trance-1` is the
  last version of `runs/evolve/seed-chicane` (Astra, 23 Dec 2026).

## 6. Astra loop (`evolve`)

- **What**: Astra writes an opening, then at each step four edits; every edit is rendered, Astra
  listens to all of them next to the playing version (shuffled, level-matched, without the code)
  and one is kept.
- **Where**: `runs/evolve/<batch>/<NN-style>/`: `steps.jsonl`, `state-NN.js` and `.wav` (the kept
  versions), `step-NN-cand-K.wav` (every candidate's clip), `summary.json`; `index.html` and
  `README.md` per batch. Batches: `first` (10 sessions), `genres` (3), `depth` (4), `depth-wide`
  (2), `smoke`, `20261221-011007`, `20261221-012436` (1 each).
- **Size**: 22 openings, 82 steps, 328 candidates, 318 heard: Astra called 177 better than the
  playing version, 115 the same, 26 worse.
- **Format** (a step): `direction` (style, mood, instruction, energy, change, updates), `prev_code`,
  `candidates[]` (`note`, `changes`, `code`, `failed`, `hole`, `score` (the reward), `audio`
  (measurements), `moved` (how far it moved the sound), `astra` (its scores per measure, `heard`,
  `vs_now`), `astra_score`, `chosen`), `judge` (the whole answer, with `advice` for the next edit),
  `accepted`, `code`, `note`, `usd`.
- **Who**: GPT-6.3 Astra (OpenAI API). Alex listened to `first` and `genres` and liked the music
  (docs/kickoff.md, decision 11).
- **Use**: edit examples (the kept candidate), preference pairs (kept against a candidate called
  worse or ranked lower, on the same `prev_code`), and failure examples (`failed` says what the
  engine rejected). `ingest` already turns these logs into edit pairs (`--candidates better` adds
  the preferred edits that were not kept).
- **Caveats**: Astra wrote and chose these, so its verdicts are not an independent judgement
  (decision 6); its edits never remove a layer and some sessions refine where asked to change
  (finding 14); 12 of the first 13 sessions are in F or F sharp. Cost to make more: about 0.11 to
  0.15 USD a step.

## 7. Astra stream (`stream`)

- **What**: one edit a tick, written without listening, checked by the engine and played at once.
- **Where**: `runs/stream/<time>/`: `steps.jsonl`, `state-NN.js`, `final.js`, `cylinder.js` (the
  session as one program). Sessions: `20261221-013150` "bladerunner rain", cinematic ambient at
  170 bpm (Alex liked it; resumed with "bladerunner hope. remove skyline"), its copies
  `_original` (before the resume) and `_qwen` (resumed with Qwen), `ollama-smoke`, `smoke`.
- **Size**: 78 unique edits (the copies share their first 51 versions): 67 by Astra, 11 by
  `ollama:orcarouter/Qwen4-35B-A3B-abliterated`; 3 openings.
- **Format** (a step): `t`, `step`, `note`, `direction`, `credit`, `prev_code`, `failed`,
  `accepted`, `code`, `usd`, and `writer` from 21 Dec on (absent means Astra).
- **Use**: edits in exactly the format the tuned model should write, with the direction that asked
  for them. Unlabelled: nobody heard an edit before it played, so keep only sessions a person
  liked, and deduplicate by (`prev_code`, `code`). The cheapest source to grow: about 0.016 USD an
  edit with Astra.

## 8. Local editor logs (`jam` and its evaluations)

- **What**: the endless loop with the rule editor or a diffusion model as the editor; every step
  logs all candidates with the reward's scores and the one kept.
- **Where and what**: `runs/roll1-<style>/` (5 styles, 60 steps each, the rollouts of round 1);
  `runs/eval-rule|sft|fim5m|ranked|static|zeroshot/` (one editor each, 120 to 240 steps,
  docs/eval.md); `runs/depth1/c<change>-f<focus>/` (the sweep of `change` and `focus`, 36
  sessions, 432 steps); `runs/depth2-reward|enjoy/`; `runs/realtime-*/` (30 minutes unattended);
  `runs/jam-<time>/` (live sessions, 5 to 1,290 steps).
- **Size**: 3,774 steps, 11,742 candidates in all.
- **Format** (a step): `hint`, `tags`, `target_energy`, `prev_code`, `candidates[]` (`op`, `note`,
  `code`, `hole`, `score`, `sym`, `audio`, `observed` (critics, Audiobox), `chosen`), `accepted`,
  `code`.
- **Caveats**: the reward does not tell a better edit from a worse one (finding 1) and Astra
  preferred the opening to the end of a session in 30 of 36 sweep sessions (finding 11): kept here
  does not mean good. Use as negatives, as examples of edits that fail the engine, or where a
  listener's verdict exists (source 10).

## 9. Ranked round 1

- `data/ranked/round1.jsonl`: 524 fills (`prefix`, `target`, `suffix`, `kind` layer/chain/string,
  `op` vary/add/rewrite, `reward`, `chosen`, `run`, `step`), the reward's best of the roll1
  rollouts. Training on it lowered Audiobox enjoyment in every style (finding 1). Not recommended.

## 10. Judge results

- **Where**: `runs/judge/`. `depth1-steps.jsonl` (103 kept steps of the sweep: before and after,
  Astra's `better`, `preference`, `consistent` over both orders, `votes`), `depth1-span.jsonl`
  (opening against the end), `depth1-versus.jsonl` (18 sessions against each other),
  `depth2-*.jsonl`, `steps-cold-machines.jsonl` (14 steps of an artist session),
  `first-compare.jsonl`, `first-ratings.jsonl`; `usage.jsonl` is the cost ledger, not data.
- **Use**: a listener's label on an edit someone else made: positives where `better` is the after
  version in both orders, negatives where it is the before. Small (about 150 pairs) but independent
  of who wrote the edit.

## 11. Player feedback

- `runs/feedback.jsonl`: 37 thumbs (`value` +1 or -1) that Alex gave programs in the player on
  19 Dec, with the `code`. A human label, but early programs of the rule editor only.

## 12. Switch Angel function library and sample packs

- `/home/alex/projects/switchangel/`: `strudel-scripts/` (her prebake library, which her sessions
  call), `breaks/`, `pad/`, `beginningtrance/`, `sxd/` (sample packs; `breaks` and `pad` are
  public domain and are loaded by the engine). Not training data by itself: what her sessions
  need to evaluate.

## Cloned repositories

Six git checkouts, cloned on 20 and 21 Dec 2026. Their commits are fixed here so a dataset built
from them can be rebuilt.

### The Strudel repository

`data/docs/strudel-src/`, https://codeberg.org/uzu/strudel.git at `ef38980` (4 Dec 2026, the
release of `@strudel/core` 1.3.0 and `@strudel/webaudio` 1.4.0 that the engine runs; the main
branch was at `226316f` on 19 Dec). Licence of the code and docs: AGPL-3.0-or-later. 39 MB.

| Path | What | Use |
|---|---|---|
| `website/src/pages/**/*.mdx` | the website's docs | converted: source 3 |
| `packages/*/` JSDoc comments | the function reference; `doc.json` is its export | converted: source 3 |
| `website/src/repl/tunes.mjs` | **13.** the 32 example tracks of the REPL's shuffle button, each a complete piece of 10 to 60 lines with a title | the best human-written whole pieces in the collection |
| `test/testtunes.mjs` | **13.** 20 more tunes the test suite plays, older and shorter | as above, lower quality; some use an old API (`new FeedbackDelay`) |
| `website/src/repl/drum_patterns.mjs` | **14.** 492 drum patterns (`Afro1a`, …) as `stack("[bd ~ ~ ~] ...", ...).s()` | rhythm vocabulary for drum layers; plain kits, no sound design |
| `test/__snapshots__/examples.test.mjs.snap` | **15.** every JSDoc example with the events it produces (`[ 0/1 → 1/2 | note:g ]`) | pairs of code and what it plays: teaches what a function does to time |
| `test/__snapshots__/tunes.test.mjs.snap` | **15.** the events of the test tunes | as above |
| `examples/` | small demo apps (3 tunes in `codemirror-repl/`) | little |
| `bench/`, `src-tauri/`, `tools/` | development | none |

Licences inside it differ from the repository's:

- 26 of the 32 tunes in `tunes.mjs` say `@license CC BY-NC-SA 4.0`, `@by Felix Roos`:
  non-commercial and share-alike, so a dataset or model trained on them inherits those terms.
- Several tunes are arrangements of others' compositions: "Swimming" and "Princess Zelda's
  Rescue" (Koji Kondo), "World 1-1" (Hirokazu Tanaka), "Giant Steps" (John Coltrane), "Tetris".
  Leave them out.
- The drum patterns say they come from https://github.com/lvm/tidal-drum-patterns under GPL-3.0.

The strudel.cc pattern database (the community's shared patterns), which the permission of
20 Dec also covers, is not in the repository and has not been collected.

### Switch Angel's repositories

Under `/home/alex/projects/switchangel/`, from https://github.com/switchangel/. Permission to
train on her material: 20 Dec 2026 (CLAUDE.md).

| Repository | Commit | Licence | Contents | Use |
|---|---|---|---|---|
| `strudel-scripts` | `e2564c7` (9 Dec 2026) | none stated | her function library: `prebake.strudel` (1,357 lines, about 60 functions such as `acidenv`, `o`, `pg`, `DX`), `prebake.meowmeow.js` (960), `allscripts(deprecated).js` (355) | what her sessions call: needed to evaluate them (`EC_PRELUDE`). Her idioms could be taught, but the definitions use `register` and `window`, which generated code may not; a model trained on her sessions must be given the library at run time too |
| `breaks` | `13784b1` | Unlicense | 5 two-bar breaks (wav) + `strudel.json` | loaded by the engine as `sa-breaks` |
| `pad` | `4f1b7bb` | Unlicense | 5 pad recordings + `strudel.json` | loaded as `sa-pad` |
| `beginningtrance` | `f8a811d` | none stated | vocal samples `ctvox` + `strudel.json`; the pattern itself is on her Patreon, not here | samples only |
| `sxd` | `90c76c9` | none stated | guitar samples | samples only |

Only `strudel-scripts` is text. The rest are sounds: what matters for a dataset is that their
names exist when a session that uses them is evaluated.

### Not git, also downloaded

- Strudel-Synth (source 1): a Hugging Face dataset, `data/strudel-synth/strudel_synth.tar.gz`.
- The public sample packs of `engine/src/packs.mjs` (Dirt-Samples, clean-breaks, crate, garden,
  Dough-Fox, Dough-Amen, …): fetched file by file through the engine's proxy into `data/cache/gh/`,
  each pinned to a commit with its licence stated there. Sounds, not text.

## Not data for text training

`data/cache/` (fetched samples), `data/calibration/` (measurements for the reward's scale), every
`.wav`, `models/` (weights), `runs/bakeoff/` (bench generations of the models tried, scored by the
reward; useful only to compare models).

## Before training: licences and terms

- Strudel-Synth: CC BY 4.0, and its programs are Claude Opus 4.6 outputs.
- `data/qa2/` (docs/kickoff-finetune-2.md, step 3): the questions about functions are by an OpenAI
  model (`gpt-6.1-terra`) with answers from the Strudel docs, in `questions.jsonl` alone; the edits, their notes, the base
  programs and the instructions are Qwen4's own (Apache 2.0), from `runs/harvest/h1`.
- Sources 6 and 7 (and the verdicts of 10) are OpenAI API outputs. The OpenAI
  Services Agreement (API customers, 1 Jan 2026), clause 3.3(e), forbids using output "to develop
  artificial intelligence models that compete with OpenAI's products and services" and does not
  define "compete" (read on 22 Dec 2026; docs/kickoff-finetune-2.md, step 6).
- The docs are AGPL-3.0-or-later; the project must stay AGPL-compatible (CLAUDE.md).
- Most example tracks of the Strudel repo are CC BY-NC-SA 4.0 (non-commercial, share-alike), some
  are arrangements of copyrighted music, and the drum patterns are GPL-3.0 (see "Cloned
  repositories").
- Switch Angel's `strudel-scripts`, `beginningtrance` and `sxd` state no licence; her permission
  of 20 Dec 2026 is what covers them.
- Community and artist material: permission of 20 Dec 2026 (CLAUDE.md, Rules).

## Suggested mix for a first Qwen edit model

1. Edits from 6 (kept) and 7 (liked sessions), deduplicated, in the `stream` prompt format: the
   core, a few hundred today; grow with `stream` (about 16 USD a thousand edits).
2. The 42 artist edits of 4, weighted up, or held out for evaluation.
3. A few thousand program-writing examples from 1 (filtered), so the model keeps the language
   and the sound names, and the human-written tunes of 13 (without the arrangements of others'
   music, and minding the NC-SA licence).
4. A few hundred function Q&A from 3, and code → events pairs from 15.
5. Later, preference pairs from 6 and 10 for DPO.

Hold out 2 and a few whole sessions of 6 and 7 for evaluation, and judge the tuned model by ear
and with Audiobox, not with Astra (decision 6).
