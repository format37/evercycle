# First evaluation (20 December 2026)

Everything here was measured on the RTX 4090 in the session of 19-20 December. Editors compared:

| Name | What it is |
|---|---|
| static | the seed program, never edited |
| rule | the rule-based editor (`propose.RuleProposer`): preset drum patterns, parameter nudges, mini-notation mutations |
| fim5m | strudel-fim-5m, a 5.5M-parameter autoregressive fill-in-the-middle model, untuned |
| zero-shot | Stable-DiffCoder-8B-Base as released |
| SFT | Stable-DiffCoder-8B-Base + LoRA, 75 minutes on Strudel-Synth (`models/diffcoder-sft`) |
| SFT + ranked | the SFT adapter after one reward-ranked round (`models/diffcoder-ranked`) |

## Summary

- **The fine-tuned model is a valid and fast editor.** On the bench 97% of its fills are valid
  (untuned 45%, rule editor 95.5%, reference 100%), at 0.9 s per candidate. In sessions 97% of its
  candidates pass every gate, against 78% for the rule editor and 58% for the untuned model.
- **On the held-out judges its sessions are the best of the six editors**: Audiobox content
  enjoyment 6.38 and production quality 7.82, against 6.14 and 7.58 for the rule editor and 5.91
  and 7.76 for the seed left alone. It is the best or second best in each of the three styles.
- **The reward-ranked round made the music worse by the held-out judge** (enjoyment 6.38 -> 5.83,
  lower in all three styles) while the reward of accepted edits went up slightly; on the bench it
  lost two points of validity (97.1% -> 95.1%). `models/diffcoder-sft` stays the editor;
  `models/diffcoder-ranked` is kept for the record.
- **The reward does not agree with the held-out aesthetics judge**, which explains the previous
  point and is the main thing to fix next. The untuned model has the highest style term of the
  reward (0.91) and the lowest enjoyment (5.51).
- Three seeds per editor, one judge family, no human listening: these are first numbers.

## Bench: one layer removed, 300 held-out programs

Columns as in [bakeoff.md](bakeoff.md). Four candidates per item unless noted.

| Model | Valid | All gates | Evaluates | Unknown sound | No audible change | Distinct | Reward | p50 s | p95 s | Valid distinct / s | VRAM GB |
|---|---|---|---|---|---|---|---|---|---|---|---|
| reference layer put back (1 candidate) | 100.0% | 99.3% | 100.0% | 0.0% | 0.0% | 100.0% | 0.981 | | | | |
| rule | 95.5% | 94.5% | 99.9% | 2.1% | 1.9% | 100.0% | 0.973 | 0.00 | 0.00 | | 0 |
| **SFT** (Stable-DiffCoder + LoRA, repair) | **97.1%** | **96.5%** | 99.9% | 1.2% | 1.4% | 93.2% | 0.976 | 0.89 | 1.77 | **0.92** | 16.8 |
| SFT + ranked | 95.1% | 94.6% | 99.6% | 1.3% | 3.0% | 92.7% | 0.975 | 0.92 | 2.02 | 0.85 | 16.8 |
| open-dcoder-0.5B, fine-tuned, repair | 87.4% | 86.9% | 95.1% | 2.7% | 3.9% | 96.3% | 0.973 | 0.83 | 2.25 | 0.80 | 1.4 |
| fim5m | 44.8% | 44.5% | 51.6% | 5.2% | 1.4% | 98.8% | 0.968 | 0.93 | 4.37 | 0.30 | <0.1 |
| zero-shot (Stable-DiffCoder, 60 items x 2) | 45.0% | 42.5% | 78.3% | 28.3% | 2.5% | 98.3% | 0.970 | 4.28 | 5.61 | 0.10 | 15.8 |
| DreamOn-v0-7B, untuned (30 items x 2) | 23.3% | 23.3% | 78.3% | 31.7% | 23.3% | 91.7% | 0.968 | 10.57 | 19.60 | 0.02 | 15.6 |
| open-dcoder-0.5B, untuned, 24 steps | 9.2% | 8.9% | 30.3% | 14.4% | 4.2% | 98.1% | 0.965 | 0.37 | 0.45 | 0.20 | 2.9 |

- **Before and after supervised fine-tuning**: 45.0% -> 97.1% valid, 28.3% -> 1.2% unknown
  sounds, 4.28 s -> 0.89 s per candidate, 0.10 -> 0.92 valid distinct candidates per second. The
  tuned model is above the rule editor on validity and gives nine times the untuned model's
  throughput.
- **Before and after the reward-ranked round**: 97.1% -> 95.1% valid, twice as many fills that
  change nothing audible (1.4% -> 3.0%), reward unchanged (0.976, 0.975). No gain.
- **The small model** reaches 87% valid at the same speed in under 3 GB against 17 GB. It was
  trained once over the corpus before the corpus was cleaned of programs with unplayable events,
  and is not at the 90% target.
- **The reward does not separate valid candidates**: every row sits between 0.965 and 0.981.
- Timing is wall time per candidate with the model alone on the GPU, except the two small-model
  rows and fim5m, which shared the CPU with scoring jobs.

## Sessions: 20 minutes of music per seed, unattended

`python -m evercycle.evalrun sessions`: 80 steps of 8 cycles (40 for the untuned model), six
candidates asked per step, the best three or four heard, three seeds, one style per seed (techno,
electro, drum and bass, each from its seed program in `examples/seeds/`). The reward used CLAP
(`laion/larger_clap_music_and_speech`) for the style term and for distances; Audiobox Aesthetics and
`laion/clap-htsat-unfused` only listened. All numbers are means over steps of what was playing.

| Editor | Steps | Candidates passing gates | Steps with an accepted edit | Reward of accepted edits | Propose p50 s | Propose p95 s | Distinct states | Code chars start -> end | Layers at end | Energy error |
|---|---|---|---|---|---|---|---|---|---|---|
| static | 240 | | 0% | | | | 1.3% | 508 -> 508 | 5.0 | 0.210 |
| rule | 240 | 77.5% | 76.2% | 0.927 | 0.00 | 0.01 | 75.8% | 508 -> 940 | 9.0 | 0.102 |
| fim5m | 240 | 49.3% | 55.4% | 0.933 | 3.81 | 10.26 | 55.8% | 508 -> 668 | 8.7 | 0.118 |
| zero-shot | 120 | 58.4% | 55.0% | 0.927 | 7.84 | 8.36 | 55.8% | 508 -> 724 | 7.0 | 0.155 |
| SFT | 240 | 97.0% | 65.8% | 0.889 | 5.18 | 14.54 | 66.2% | 508 -> 1069 | 10.0 | 0.148 |
| SFT + ranked | 240 | 99.0% | 65.8% | 0.898 | 4.08 | 8.44 | 66.2% | 508 -> 1135 | 10.0 | 0.149 |

| Editor | Audiobox enjoyment (held out) | Audiobox production quality (held out) | Audiobox complexity (held out) | Style similarity, second CLAP (held out) | Style term of the reward | Notes in session key |
|---|---|---|---|---|---|---|
| static | 5.91 | 7.76 | 4.85 | 0.512 | 0.707 | 100.0% |
| rule | 6.14 | 7.58 | 5.03 | 0.494 | 0.859 | 100.0% |
| fim5m | 6.09 | 7.64 | 4.80 | 0.474 | 0.860 | 89.1% |
| zero-shot | 5.51 | 7.29 | 4.46 | 0.528 | 0.911 | 93.8% |
| **SFT** | **6.38** | **7.82** | 4.85 | 0.496 | 0.799 | 96.0% |
| SFT + ranked | 5.83 | 7.62 | 4.56 | 0.476 | 0.788 | 97.3% |

Audiobox enjoyment by style (the corpus sample used for calibration has a median of 6.55):

| Editor | techno | electro | drum and bass |
|---|---|---|---|
| static | 6.42 | 5.67 | 5.65 |
| rule | 6.79 | 6.01 | 5.61 |
| fim5m | 5.90 | 6.19 | 6.18 |
| **SFT** | **7.03** | 6.15 | 5.95 |
| SFT + ranked | 5.87 | 5.83 | 5.77 |

Reading the tables:

- **Validity.** The model editors' failures before tuning are syntax and invented sounds; after
  tuning almost nothing fails. Nearly all of the rule editor's failures (172 of 193) are layers
  added beyond the ten-layer limit; the model-backed controller stops proposing those.
- **Speed.** Proposal time is for all candidates of a step. The SFT and fim5m sessions shared
  the machine with other jobs of this session, which stretched their tails; the realtime run
  below is the clean measurement.
- **Growth.** Every editor grows the program; both tuned models end at the ten-layer limit in
  every session. The conductor's energy arc is followed best by the rule editor (error 0.10) and
  worse by the tuned models (0.15): at the limit they can only vary.
- **Key.** The tuned models stay in the session key (96-97% of sounding note time); the SFT drum
  and bass session is the exception at 88%. fim5m drifts (89%).
- **Style.** The second CLAP's similarity to the style prompt is highest for the static seed and
  the untuned model and does not rank the editors the way Audiobox does. The corpus has almost no
  examples of the target styles, so the tuned model's own taste is general pop and electronic;
  what keeps a session in style is its seed.

## Realtime: 30 minutes unattended with the SFT editor

`evercycle jam --editor diffcoder:models/diffcoder-sft --style techno --critics --minutes 30`,
nothing else running on the GPU or CPU.

| | |
|---|---|
| Steps | 116 (one every 8 cycles, 15.5 s at 124 bpm) |
| Accepted edits | 51: 13 layers added, 9 dropped, 7 rewritten, 22 varied |
| Step time | 5.2 s median, 9.7 s at the 95th percentile, 10.6 s worst |
| Proposal time (all candidates) | 4.3 s median, 8.3 s at the 95th percentile |
| Missed deadlines | 0 |
| Candidates passing gates | 99.2%, leaving out layers proposed at the ten-layer limit (the controller no longer proposes those) |
| Distinct program states | 52 |
| Program size | 566 -> 996 characters, 5 -> 9 layers |
| Notes in session key | never under 98.2% |
| Audiobox enjoyment (held out) | 6.37 mean |
| VRAM | 17 GB editor + 2.5 GB critics |

Audio of ten of its states, eight cycles each: `runs/realtime-sft-techno/reel.wav`
(`evercycle reel <run>` makes one for any logged session).

## The reward against the held-out judge

Every candidate heard in the rollouts (`runs/roll1-*`, `runs/realtime-sft-techno`) carries its
reward terms and the held-out scores: 1,357 candidates in six sessions with the SFT editor. Rank
correlation with Audiobox content enjoyment, within a session:

| Session | Candidates | Reward | Style term | Second CLAP | Technical quality term |
|---|---|---|---|---|---|
| drum and bass | 227 | -0.18 | +0.05 | -0.07 | -0.01 |
| electro | 227 | -0.36 | -0.24 | -0.34 | +0.19 |
| hard industrial techno | 220 | -0.44 | -0.58 | +0.02 | +0.39 |
| kraftwerk | 221 | +0.18 | +0.41 | +0.08 | -0.01 |
| techno | 203 | +0.22 | +0.21 | -0.04 | +0.54 |
| techno, realtime | 259 | -0.20 | -0.20 | +0.18 | +0.33 |

Within a step, the candidate the reward chose had the best enjoyment score of the candidates heard
in 29.9% of 254 steps; choosing at random would give 29.3%.

What this means:

- The reward is a set of sanity bands plus a style similarity. It keeps sessions valid, in key,
  level and moving, and it does not measure whether an edit sounds better. Nothing in it was
  expected to track enjoyment, and it does not. The one term with a mostly positive correlation
  is the technical quality of the mix.
- Text-audio similarity is a weak style judge here: prompts differ in how similar they are to
  music in general, and a drum and bass session that lost its kick and snare kept a style term of
  1.0 while enjoyment fell from 5.7 to 4.0. The controller now protects the only kick layer.
- A ranked round selects the reward's favourites, so it moved the model toward what the reward
  likes (reward of accepted edits 0.889 -> 0.898, gate pass 97% -> 99%) and away from what the
  held-out judge likes. With 524 examples and 20 minutes of training the effect was already
  visible in every style.
- Which judge is right is not known. Audiobox was validated on text-to-music output, not on
  synthesised loops; the published correlation with expert ratings is weak (docs/research.md,
  section 5). The human labels of kickoff.md step 1 decide this, and the logged rollouts can be
  re-ranked with any reward afterwards without generating anything again.


## How the bench and the gates were fixed

The first bench run put the removed layer back as a ceiling and only 64% passed the gates, so a
target of "90% gate pass" could not be met by anything. Causes, all fixed before any number in this
document was measured:

- **Offline renders dropped every event with reverb or delay.** `renderPatternAudio` in the
  published @strudel/webaudio 1.4.0 uses a second, bundled copy of superdough's output module with
  its own audio context, so reverb and delay sends failed to connect and the event was skipped.
  10% of corpus programs rendered to silence and most were missing layers. The engine now renders
  with the one real superdough (`engine/src/page/entry.mjs`, regression tests in
  `engine/test/engine.test.mjs`). The "silence gate rejects sparse patterns" debt in the old
  kickoff was this bug: with it fixed, 0.4% of corpus programs fail that gate.
- **The clipping gate was a guess.** 0.2% of samples at full scale rejects 24% of corpus programs.
  It now sits at the corpus 95th percentile (2.35%), and the quality term penalises the range
  below. All bands and gates come from `src/evercycle/calibration.json`, written by
  `python -m evercycle.calibrate` from 500 rendered corpus programs.
- **7% of corpus programs contain events the synth refuses** (chord names used as notes,
  non-finite parameters). The engine's event query reports them (`invalidEvents`); they fail a gate
  and are excluded from training data.
- **The bench only holds programs whose own layer passes every gate**, so a pass rate is a
  statement about the fill. "Valid" means: evaluates, known sounds, playable events, an audible
  change, event rate and size limits. "All gates" adds the level gates (quiet, clipping).
- Reward renders are 22.05 kHz: rendering time is about proportional to sample rate once reverb is
  really rendered (a dense corpus program takes 2-5 s at 44.1 kHz).

## What was not done

- No human listening. Nobody has heard these sessions except through the judges below; the
  ~200 Good/Bad labels that decide which judge to trust are the first step of kickoff.md.
- No learned preference model (MuQ-Eval, CMI-RM) and no Gemini rubric judge: only Audiobox
  Aesthetics and a second CLAP are held out.
- Sessions are 80 steps (20 minutes of music) in rollout mode, three seeds, one style per seed
  (techno, electro, drum and bass); the zero-shot row has 40 steps per seed. No one-hour runs, no
  FAD or KAD, no blind A/B.
- Edit pairs (stage B) and policy-gradient RL on the small model were not built.

## The Astra loop: thirteen examples (20 December 2026, afternoon)

`python -m evercycle.evolve` (design.md, "A second generator"): GPT-6.3 Astra writes an opening
program, then at each step four edits of the program that plays; the engine checks and renders
them; Astra hears the playing version and the candidates and one is kept. Two runs: `first`, the
ten built-in briefs with three steps each (techno, trance, house, drum and bass, electro and edm,
then four of them again in another mood), and `genres`, one example in each style Alex added the
same afternoon: ambient and lo-fi with two steps (the day's budget was nearly spent), synthwave
with three (after Alex raised it). To listen: `runs/evolve/first/index.html` and
`runs/evolve/genres/index.html` (the last version of each example, every version in order, and
every candidate of every step with what Astra said about it).

**Alex listened on the evening of 20 December: "yes, sounds good". The one weak point: the music
an example starts with has almost no updates until its end** ("How far an example moves", below).
Everything else below is either the engine's verdict or Astra's opinion of its own work.

| | `first` | `genres` |
|---|---|---|
| Examples that finished | 10 of 10 | 3 of 3 |
| Openings the engine accepted as first written | 10 of 10 | 3 of 3 |
| Edits that passed the engine and every gate | 120 of 120 | 28 of 28 |
| Heard candidates Astra called better / the same / worse than the playing version | 68 / 45 / 7 | 12 / 13 / 3 |
| Kept edits it called better | 30 of 30 | 7 of 7 |
| Kept candidate was played 1st / 2nd / 3rd / 4th | 6 / 7 / 9 / 8 | 0 / 3 / 2 / 2 |
| Cost | 3.26 USD, 0.33 an example | 0.87 USD |
| Time for one example | 172 to 283 s, three at a time | 128 to 208 s, one at a time |

What the engine says:
- **Every program was valid**: 14 openings and 160 edits, counting the one-example smoke run; no repair call
  and no rejected edit. The diffusion editor reaches 96.5% of fills on the bench after fine-tuning.
- The programs use what the corpus lacks: amplitude and filter envelopes on every synth layer,
  slow LFOs on filters, sidechain ducking between orbits, FM, tempo-synced delays, patterns of
  velocity. Layers at the end: 4 to 6. Tempo sits in each style's range (122 to 172 bpm; 68 for
  ambient, 78 for lo-fi, 102 for synthwave). The lo-fi example plays samples of the new packs (`crate_bd`,
  `crate_sd`, `garden_sd`, `hh27`); the ambient one has no drum layer.
- **All ten of `first` are in F or F sharp** (F minor four times, F sharp minor three, F phrygian
  twice, F dorian once), although no brief named a key; of the three new styles lo-fi is in F minor
  and synthwave in F sharp minor, and only ambient left (D dorian). Left to itself the writer has
  one favourite tonic. A brief can carry `"key"`, and `run` has `--key`.

What Astra's own numbers say about Astra as a listener:
- **Its absolute scores do not add up over steps.** Each of the 24 versions that were scored twice
  got a higher or equal overall score as a candidate than one step later as the playing version:
  in `first`, 8 as a candidate and then 7 in 16 of 20 cases, 6 in two and 8 in two. An opening is
  scored 7 and a last version 8 or 9 in every example, and the same step up would be read off a
  set that never improved. The verdict against the playing version, heard in the same call, is
  the usable signal; "overall 7 to 8.5" is not a measure of progress.
- Its scores sit in two values: 110 of 120 candidates in `first` got 7 or 8 overall.
- **No sign of a favourite position**: the kept candidate was the first, second, third or fourth
  played 6, 7, 9 and 8 times.
- **It does not agree with the reward.** The reward's best candidate of a step was the kept one in
  10 of 30 steps of `first`, where chance is 7.5. The reward scored every heard candidate between
  0.89 and 1.00 (kickoff.md, finding 4).

The direction (script entries that stand for the player's controls):
- **Instruction**: in the nine steps that had one, the kept candidate had the highest `follows`
  score of its step (once all four were tied), and `follows` separated candidates as far as 2
  against 9 or 10. By Astra's descriptions the kept edits did what was asked: a string pad added
  with the drums untouched; an acid line given more resonance and envelope; a kick thinned to
  downbeats for a breakdown; alternate bars of a break chopped differently.
- **Energy**: asked to go from 0.44 to 0.3 with "thin the drums out", the measured energy of the
  kept candidate fell to 0.34. Asked to go from 0.58 to 0.8 with "lift it: brighter and fuller",
  it rose to 0.60 and 0.61 in two steps: half of the measure is event density, and edits of one
  layer hardly move it.
- **Size of an edit**: at `change` 0.15 the share of changed lines was 0.06 on average, at the
  default 0.35 it was 0.17.

How far an example moves (measured after Alex's remark, on the clips of the thirteen examples,
with the audio descriptor the reward uses for transitions, `audio.describe`, cosine distance):

| | |
|---|---|
| One kept step, median of 37 | 0.004 |
| Opening to last version, median of 13 examples | 0.024 |
| Smallest and largest opening-to-end distance | 0.002 (trance, `change` 0.15) and 0.080 (trance, "lift it") |
| Openings of two different examples, median of 78 pairs | 0.127 |
| Lines of code changed from opening to end, median | 39% |
| Opening layers never touched | 35 of 51 |
| Kept edits: one layer rewritten / a layer added / a layer removed | 25 / 12 / 0 |
| Candidates that touched more than one layer | 0 of 148 |
| Next kept edit on the same layer as the one before / on another | 8 / 16 |
| The same in the three Switch Angel sessions (36 pairs of edits) | 28 / 8 |

The code changes and the sound hardly does: the edits refine what is there (an envelope, a
velocity pattern, a filter range) and a new layer comes in quietly. The reward would not have
objected either: its transition term gives full marks from a distance of 0.0006. What follows
from this is step 0 of kickoff.md.

What was not done: no step-by-step labels by a person (whether the kept candidate is the one Alex
would keep); Audiobox and the second CLAP were not run on these
clips (the GPU was in use); no example ran longer than three steps; one seed of the play order
per example; `--live` was not run against the API (its parts were: the controls in the page and
the server, and the loop reading them in tests); the live controls were exercised from the player page and from a script, not by a
person steering a set.
