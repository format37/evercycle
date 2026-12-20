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
with the audio descriptor the reward used for transitions at the time, cosine distance). **These
numbers are superseded**: that descriptor could not see rhythm or quiet layers, and the clips came
from renders that were not the same twice. The corrected measurement is in "Depth of a step"
below; the counts of layers and edits in this table stand.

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

## Depth of a step (20 December 2026, evening)

Step 0 of the kickoff: measure how far a step moves the sound, in both loops, then make that
depth a control. The first thing measured was the instrument.

### The instrument was wrong, twice

**The descriptor.** The reward measured a transition as the cosine distance between two vectors
of time-averaged band statistics. Known edits of the seed `techno-1.js`, each rendered and
compared with the seed (four cycles):

| Edit | First descriptor | Loudness map (now) |
|---|---|---|
| the same program again | 0.0000 | 0.0000 |
| hats gain 0.45 to 0.47; bass gain 0.6 to 0.65 | 0.0000 | 0.0000 |
| bass cutoff 600 to 650 Hz | 0.0001 | 0.0007 |
| stab reverb 0.3 to 0.6 | 0.0005 | 0.0009 |
| stab cutoff 1800 to 3000 Hz | | 0.0031 |
| bass resonance 6 to 12 | | 0.0089 |
| stab chord up a fourth | 0.0002 | 0.0097 |
| hats gain 0.45 to 0.6 | 0.0002 | 0.0126 |
| other notes in the bass line | 0.0010 | 0.0239 |
| stab layer removed | 0.0032 | 0.0247 |
| bass cutoff 600 to 1200 Hz | 0.0017 | 0.0361 |
| stab chords moved in the bar | 0.0009 | 0.0450 |
| bass decay 0.12 to 0.3 | 0.0760 | 0.0674 |
| hats layer removed | 0.0131 | 0.0740 |
| kick `bd*4` to `bd*2` | 0.0035 | 0.0836 |
| kick `bd*4` to `bd(3,8)` | 0.0011 | 0.0959 |
| bass rhythm changed | 0.0045 | 0.1099 |
| hats from the offbeat onto the beat | 0.0019 | 0.1398 |
| bass layer removed | | 0.1484 |
| hats from eighths to sixteenths | 0.0386 | 0.1604 |
| another piece (`techno-2.js`) | 0.0597 | 0.3170 |

The first descriptor put a kick pattern rewritten from four-on-the-floor to a tresillo (0.0011)
below a longer bass decay (0.076) and level with a change of reverb, and a chord moved up a
fourth at nothing. It averages over time, so it cannot see when something happens, and it works
on a linear scale of energy, so a quiet layer hardly registers. The loudness map
(`audio.profile`, design.md "Reward") compares two renders cell by cell in time and frequency on
a dB scale. Its values order these edits the way they sound.

The listening judge had called the 14 steps of Switch Angel's "cold machines" audible or not, in
both orders (`runs/judge/steps-cold-machines.jsonl`). Against those verdicts, with both
measures taken on the clips the judge heard:

| Verdict in the two orders | Steps | First descriptor | Loudness map |
|---|---|---|---|
| none / none | 3 | 0.0000, 0.0010, 0.0101 | 0.0000, 0.0043, 0.053 |
| none / subtle | 1 | 0.0133 | 0.0000 |
| clear / none | 1 | 0.0018 | 0.0099 |
| subtle / subtle | 2 | 0.0102, 0.0205 | 0.043, 0.062 |
| clear / clear | 5 | 0.0028, 0.0042, 0.0067, 0.128, 0.153 | 0.024, 0.071, 0.074, 0.155, 0.177 |
| large or clear | 2 | 0.040, 0.839 | 0.298, 0.509 |

With the first descriptor three steps the judge heard clearly in both orders (0.003 to 0.007)
lie under two it could not hear (0.010, 0.013). With the loudness map every step called clear
in both orders is at 0.024 or more and three of the four it did not hear are under 0.005; the
exception is a step that adds FM to the bass (0.053, "none" twice), where either the judge
missed it or our stand-in for the artist's wavetable sound exaggerates it. **The floor under
which a step is no step is set at 0.005.** (Those clips are from before the engine was fixed:
the step that turns sidechain ducking on, "none" twice at 0.0043 there, measures 0.27 in a render
where the duck lands on the kick. The verdicts are right about what was played to the judge.)

**The renders.** Two renders of one program were not the same audio (research.md, section 6):
random phases, noise and reverb tails, and sidechain ducks that landed late and elsewhere each
time. On the loudness map the same program differed from itself by up to 0.098 (the ambient
seed), 0.05 for a typical program with supersaws and reverb, which is the size of the steps to
be measured. After the fix every seed and every last version of the Astra loop renders to the
same samples on four engine pages at once.

Everything below was rendered again from the logged code with the fixed engine, eight cycles
at 22.05 kHz (`python -m evercycle.travel`).

### What a step moves, before any change to the loops

| | Kept steps | One kept step, median | Under the floor | Stays on the layer of the edit before | After 8 kept steps | Opening to end |
|---|---|---|---|---|---|---|
| Switch Angel, three sessions of 12 to 14 steps, each built up from one layer | 39 | 0.059 (0.057, 0.058, 0.059) | 7 | 27 of 35 | 0.33 | 0.38 (0.31 to 0.68) |
| The Astra loop, 13 examples of two or three steps | 37 | 0.044 | 3 | 8 of 24 | | 0.12 |
| The diffusion loop with the SFT editor, 9 logged sessions (`roll1-*`, `realtime-sft-techno`, `eval-sft`) | 415 | 0.036 | 14% | 42 of 406 | 0.31 | 0.37 |
| The rule editor, 3 sessions (`eval-rule`) | 183 | 0.028 | 20% | 27 of 180 | 0.33 | 0.41 |

For scale: removing one layer of a corpus program moves the sound by 0.071 at the median (10th to
90th percentile 0.011 to 0.278, 487 programs); two seed programs of one style are 0.31 apart
(8 pairs) and the openings of two different Astra examples 0.32 (78 pairs).

- **A step of either loop is smaller than a person's, by less than first measured.** The Astra
  loop's kept step is three quarters of a person's (0.044 against 0.059) and the diffusion
  loop's three fifths (0.036). The first descriptor had the Astra step at 0.004 and two pieces
  0.127 apart.
- **What Alex heard in the Astra loop's examples is mostly their length and their breadth.**
  Three steps take an example 0.12 from its opening, 38% of the way to another piece, where a
  person's session is 0.33 away after eight; and 35 of the 51 layers an example opened with
  were never touched, so the drums and the bass that carry the piece stay as they were.
- **One kept step in seven of the diffusion loop cannot be heard** (14% under the floor; 21% of
  its rewrites of a layer, 4% of the layers it adds). The reward let them through: its
  transition term gave full marks from 0.0006 of the first descriptor.
- **The diffusion loop does travel, by wandering.** After eight kept steps it is 0.31 from its
  opening, as far as another piece of the style, and no layer of any opening survived a session.
  It gets there by adding and dropping layers (163 of 415 kept steps) and by moving on after
  every edit: it stays on the layer it edited last one time in ten, a person three times in
  four.
- A person's step by kind: a rewrite of a layer 0.049 (25 steps), a layer that comes in 0.17
  (7), several layers at once 0.067 (6). Seven of the 39 are under the floor: steps that are
  the same in our render, because a wavetable sound is replaced by a stand-in or the edited
  layer is not playing yet.
- The artist sessions were rendered here with their function library and stand-in kicks
  (`travel --prelude`), not taken from the audition files, which predate the fixed engine: with
  those the three medians read 0.057, 0.110 and 0.200, the last two inflated by supersaw phases
  and by ducks that landed differently in every clip.

### The controls in the diffusion loop: one sweep

`python -m evercycle.evalrun sweep --editor diffcoder:models/diffcoder-sft --name depth1 --changes
none,0.1,0.35,0.5,0.65,0.9 --focus none,0.75 --seeds 3 --steps 12 --no-critics`: the SFT editor,
the same three seeds (techno, electro, drum and bass) under every setting, twelve steps each, six
candidates asked and three heard, the reward without learned critics. "none" is the first
controller (one layer drawn at random, one of four kinds of hole) under the new reward. Distances
are from eight-cycle renders of the logged versions (`travel runs/depth1/*`).

| `change` | `focus` | Candidates passing every gate | Steps with a kept edit | Kept steps | One kept step, median | Under the floor | Stays on the layer of the edit before | After 8 kept steps | Opening layers untouched |
|---|---|---|---|---|---|---|---|---|---|
| none | none | 96% of 111 | 86% | 31 | 0.062 | 0 | 4 of 28 | 0.28 | 2 of 15 |
| none | 0.75 | 99% of 107 | 92% | 33 | 0.055 | 0 | 12 of 30 | 0.34 | 1 of 15 |
| 0.1 | none | 99% of 101 | 86% | 31 | 0.023 | 4 | 5 of 28 | 0.13 | 1 of 15 |
| 0.1 | 0.75 | 100% of 100 | 86% | 31 | 0.030 | 3 | 16 of 28 | 0.17 | 1 of 15 |
| 0.35 | none | 99% of 108 | 92% | 33 | 0.071 | 0 | 5 of 30 | 0.37 | 1 of 15 |
| 0.35 | 0.75 | 99% of 105 | 92% | 33 | 0.079 | 0 | 12 of 30 | 0.36 | 0 of 15 |
| 0.5 | none | 100% of 106 | 92% | 33 | 0.083 | 0 | 6 of 30 | 0.39 | 0 of 15 |
| 0.5 | 0.75 | 96% of 106 | 89% | 32 | 0.066 | 0 | 11 of 29 | 0.34 | 1 of 15 |
| 0.65 | none | 98% of 108 | 89% | 32 | 0.173 | 0 | | 0.35 | 1 of 15 |
| 0.65 | 0.75 | 98% of 104 | 69% | 25 | 0.201 | 0 | | 0.38 | 0 of 15 |
| 0.9 | none | 93% of 97 | 92% | 33 | 0.148 | 0 | | 0.41 | 0 of 15 |
| 0.9 | 0.75 | 98% of 98 | 69% | 25 | 0.224 | 0 | | 0.39 | 0 of 15 |

(At 0.65 and above every kept step rewrites two or three layers, so "stays" says nothing there.
The seven steps under the floor at `change` 0.1 passed it on the four cycles the loop renders and
not on the eight measured here.)

- **`change` sets the depth of a step over a factor of eight**: 0.02 to 0.03 at 0.1, 0.07 to 0.08
  at 0.35 and 0.5, 0.15 to 0.22 at 0.65 and 0.9. A person's step is 0.059.
- **Validity does not pay for it**: 93 to 100% of candidates pass every gate at every setting,
  the two-window and three-window edits included (target: 90%).
- **The floor alone changed the first controller.** With the old reward its kept step measured
  0.036 with one in seven inaudible; under the new one it is 0.062 and none is under the floor.
- **The targets of the kickoff are met as far as distance goes**: at `change` 0.5 a kept step
  moves the sound further than a person's (0.083 and 0.066), and eight kept steps take a set 0.34
  to 0.39 from its opening at any `change` from 0.35 up, where two pieces of one style are 0.31
  apart. It does not go further than that at higher settings: a set that has become another
  piece is as far away as it gets.
- **`focus` does what it says and no more.** At 0.75 the kept edits stay on the layer of the edit
  before in 51 of 117 cases against 20 of 116 without it (not three in four: a step that adds or
  drops a layer is not a stay, and two steps without a kept edit send it elsewhere). The size of a
  step and the distance travelled show no difference that three seeds can carry.

**Time.** A window is one pass of the model, and after the first window every candidate has
its own program. The sweep ran with a call per candidate for the later windows: a two-window step
took 12.8 s for four candidates on an idle machine. Stable-DiffCoder now denoises rows with
different prompts in one pass (`fill_many`: rows are padded on the left and do not attend to
their padding; a row gives the same tokens as alone when its padding is a multiple of the block
size, and a fill of the same kind otherwise). Six fills with six contexts: 14.9 s one by one, 3.2 s
together, all 18 valid both ways. A step of the controller, six candidates, measured with the
judge's renders running beside it:

| `change` | Model calls | Seconds a step (mean, worst of 6) | Candidates valid |
|---|---|---|---|
| none | 2 | 6.1 to 6.9, 12.1 | 65 of 65 |
| 0.1 | 2, short | 2.4 to 3.0, 4.7 | 53 of 53 |
| 0.35 and 0.5 | 2 (now 1 when the layer is rewritten) | 6.2 to 6.5, 11.5 | 133 of 135 |
| 0.65 | 2 | 10.0 to 10.4, 15.9 | 72 of 72 |
| 0.95 | 2 or 3 | 7.4 to 9.7, 13.2 | 70 of 70 |

A step every 8 cycles is 15.5 s at 124 bpm and 11 s at 174.

### What the judges say about those sessions

Astra heard pairs rendered from the logs (`python -m evercycle.judge runs`, eight cycles, each
pair in both orders; 6.52 USD for 157 pairs).

**The opening against the version after twelve steps, all 36 sessions:**

| | Opening better | Same | End better |
|---|---|---|---|
| Astra, all settings | 30 | 1 | 5 |
| Astra, `focus` none / 0.75 | 15 / 15 | 0 / 1 | 3 / 2 |
| Audiobox enjoyment (held out), end against opening | 24 lower | | 12 higher |

Audiobox enjoyment falls from 5.94 to 5.70 on average and production quality stays (7.70, 7.72);
the second CLAP's similarity to the style prompt falls at every setting, most at `change` 0.9
(0.52 to 0.34 without `focus`). Astra's two orders agreed in 35 of the 36 pairs. No setting of
`change` is an exception: the end is preferred in at most one session of three.

**A kept step, the version before against the version after** (every second kept step of six
settings, 103 pairs):

| `change`, `focus` | Pairs | Better | Same | Worse | Not heard in either order |
|---|---|---|---|---|---|
| none, none | 16 | 4 | 6 | 6 | 6 |
| 0.35, none | 18 | 5 | 6 | 7 | 4 |
| 0.35, 0.75 | 18 | 6 | 5 | 7 | 2 |
| 0.5, none | 17 | 4 | 4 | 9 | 1 |
| 0.5, 0.75 | 17 | 3 | 8 | 6 | 6 |
| 0.65, none | 17 | 6 | 3 | 8 | 1 |
| all | 103 | 28 | 32 | 43 | 20 |

**Where two sessions of one seed and one `change` ended, random against `focus` 0.75** (18 pairs):
the `focus` session 9 times, the random one 6, the same 3; at `change` 0.65 the random one all
three times.

Reading it:

- **The controls work and the music does not get better.** Twelve steps of this editor, chosen
  by this reward, leave a hand-written seed worse than they found it, by a judge that hears and
  by the held-out one, at every depth. A kept step is judged worse more often than better (43
  against 28). A deeper step is a larger move in a direction that nobody is choosing: the reward
  does not measure whether an edit is better (finding 1), and the editor's own taste comes from a
  corpus with flat sound design (finding 2). Depth was never the limit; it was hiding this.
- This is not what the first evaluation said, where the SFT editor's sessions had a higher
  Audiobox enjoyment than the seed left alone (6.38 against 5.91, mean over 80 steps of what was
  playing, three other sessions, the first reward). The two are not the same measurement; the
  one here compares each session with its own opening.
- **`focus` is not shown to help** (decision 13: kept only if it measurably helps). It is neither
  better nor worse on where a session ends (9 against 6), and at `change` 0.5 it trades steps
  judged worse for steps nobody hears (6 of 17 not heard, against 1), because a stay goes into a
  string or a chain. It stays in the code as a control that is off unless asked for.
- **What Astra hears and what the floor passes are not the same.** It did not hear 20 of the 103
  kept steps in either order, all of them above the floor of 0.005. By the distance the loop
  logged: of the steps between 0.02 and 0.1, a third of its answers are "none"; from 0.1 up, one
  answer in 80. It hears two clips of 15 s one after the other, in mono, and it missed small
  changes of timbre before (kickoff, decision 10). A person at the transition may hear more.
  Until there are labels from a person the floor stays where the clear cases put it, and 0.1 is
  the distance from which this judge is sure.

**Which judge does a listener side with** (kickoff, step 1: the first reading of finding 1). On
the same 103 kept steps, the change in Audiobox enjoyment and the reward of the kept step,
against Astra's verdict:

| | Agrees with Astra where Astra takes a side (71 pairs) | Rank correlation with Astra's preference (103) | Mean where Astra says better / same / worse |
|---|---|---|---|
| Audiobox content enjoyment, after minus before | 52 (73%) | +0.44 | +0.04 / -0.02 / -0.31 |
| Audiobox production quality, after minus before | 43 (61%) | | +0.04 / 0.00 / -0.08 |
| The reward of the kept step | | +0.02 | 0.987 / 0.963 / 0.989 |

Two judges that share nothing (a hosted model that hears, and an aesthetics predictor trained
on human ratings) agree with each other on three steps in four, and the reward agrees with
neither: it gives the steps Astra calls worse the same score as the ones it calls better. A kept
step raised Audiobox enjoyment in 42 of the 103. No person has labelled these pairs.

**A listening model as the selector** (kickoff, step 6). If the reward chooses badly and
Audiobox agrees with Astra, let Audiobox choose: `--select enjoyment` keeps, among the candidates
that were heard, the one with the highest Audiobox enjoyment, and only when that is not below
the version that plays. The same three seeds, twelve steps, `change` 0.35 and 0.65, critics loaded
(`runs/depth2-enjoy`), and beside it the reward choosing with the same critics
(`runs/depth2-reward`). Astra is the independent judge here (1.60 USD):

| | Audiobox chooses | The reward chooses |
|---|---|---|
| Steps with a kept edit, `change` 0.35 / 0.65 | 9 of 36 / 11 of 36 | 15 of 36 / 21 of 36 |
| Audiobox enjoyment of the last version, mean (the openings: 5.94) | 6.37 / 6.82 | 4.78 / 5.64 |
| Astra, opening against last version: opening better / same / end better | 5 / 1 / 0 | 5 / 1 / 0 |
| Astra, the two last versions of one seed against each other | better 3 times (all at 0.35) | better 2 times (at 0.65); the same once |
| Astra on the kept steps: better / same / worse | 4 / 6 / 10 (all 20) | (sweep above: 28 / 32 / 43) |

- **It does not rescue the sessions.** With a step kept only when Audiobox enjoys it at least as
  much, Audiobox's number goes up, as it must, and Astra still prefers the opening in five of
  six sessions and calls half of the kept steps worse. Choosing by a judge that is right three
  times in four, among three candidates of which often none is an improvement, selects that
  judge's errors.
- **A candidate worth keeping is seldom on offer.** Under the strict rule a step was kept one
  time in four at `change` 0.35 and one in three at 0.65. The limit is what the editor proposes:
  a model tuned on a corpus with flat sound design, editing a seed written by hand.
- Six sessions a side and one judge: a direction, not a measurement of size. A person has heard
  none of it.

Step times in these runs, with the critics, the merged model calls and the bench being rescored
beside them: reward choosing, 8.6 s median at `change` 0.35 (90th percentile 16.1 s, 5 of 36
steps longer than their eight cycles) and 10.9 s at 0.65 (15.9 s, 7 of 36).

**Realtime, on an idle machine**: `evercycle jam --editor diffcoder:models/diffcoder-sft --style
techno --critics --change 0.65 --minutes 8` (`runs/realtime-change065`). 31 steps, one every
15.5 s at 124 bpm: a step took 6.6 s at the median, 8.5 s at the 90th percentile and 11.0 s at
worst, so none ran past its eight cycles; the proposals of a step took 5.5 s (9.4 s at worst).
92 of 94 candidates passed every gate and 15 steps kept an edit. The conductor asked for more
energy in 23 of the 31 steps, and at this `change` each of those adds a layer beside the one it
rewrites: the set went from 5 layers to the limit of 10.

### The Astra loop with a floor and a writer who is told the distance

Two batches with the changed loop (design.md, "A second generator"), 3.97 USD:

| | First batch (20 Dec, afternoon) | `change` 0.5, 4 examples of 6 steps | `change` 0.8, 2 examples of 4 steps |
|---|---|---|---|
| Layers an edit touches | 1 in all 148 candidates | 1 in all 96 | 2 in all 32 |
| Candidates not played to the listener as inaudible | (the rule did not exist; 3 kept steps were under the floor) | 6 | 0 |
| Heard candidates called better / same / worse | 80 / 58 / 10 | 49 / 31 / 9 | 21 / 7 / 3 |
| One kept step, median | 0.044 | 0.050 | 0.112 |
| Kept steps called better / same | 37 / 0 | 21 / 3 | 8 / 0 |
| From the opening after 3 steps, median | 0.12 | 0.18 | 0.16, 0.33 |
| From the opening at the end | 0.12 | 0.22 after 6 | 0.17, 0.34 after 4 |
| Opening layers never touched | 35 of 51 | 9 of 16 | 3 of 8 |
| Candidates that leave the program with fewer layers | 0 | 0 | 0 |
| Cost of a step | 0.11 USD | 0.11 USD | 0.15 USD |

- **`change` steers this loop too**: at 0.8 every candidate rewrote two layers and a kept step
  moved the sound by 0.11, twice a person's.
- At 0.5 the step is hardly larger than before (0.050 against 0.044). The examples differ more
  than the batches: trance and drum and bass kept steps near 0.076, techno 0.015, where from the
  third step on the writer refined (0.007 to 0.009 a step) although each request named 0.05 as
  the least, two of its four candidates were thrown out as inaudible in two steps running, and
  the three kept steps the listener called "the same" are all there. Telling the writer the
  number is not enough to make it bold.
- The examples go further because they are longer and the floor removes the steps that do
  nothing: 0.22 from the opening after six steps, 0.18 after three.
- **Still no edit removes a layer**, in 276 candidates of three batches, although the request
  says it may.
- Whether these kept steps are better is Astra's opinion of its own choice (decision 6). Alex
  has not heard these six examples: `runs/evolve/depth/index.html`, `runs/evolve/depth-wide/index.html`.

### The bench, scored again

The reward and the engine changed, so every stored generation of the bench was scored again
(CLAUDE.md; the scores of the first reward are in `runs/bakeoff/scored-with-first-reward/`).
Before in brackets:

| Model | Valid | All gates | No audible change | Reward | Transition term |
|---|---|---|---|---|---|
| reference layer put back | 100.0% (100.0%) | 100.0% (99.3%) | 0.0% (0.0%) | 0.976 (0.981) | 0.968 (0.985) |
| rule | 96.4% (95.5%) | 95.8% (94.5%) | 1.8% (1.9%) | 0.961 (0.973) | 0.935 (0.975) |
| **SFT** (Stable-DiffCoder + LoRA, repair) | 97.1% (97.1%) | 96.6% (96.5%) | 1.4% (1.4%) | 0.971 (0.976) | 0.960 (0.977) |
| SFT + ranked | 95.1% (95.1%) | 94.8% (94.6%) | 3.0% (3.0%) | 0.969 (0.975) | 0.954 (0.974) |
| open-dcoder-0.5B, fine-tuned, repair | 87.4% (87.4%) | 86.9% (86.9%) | 3.9% (3.9%) | 0.969 (0.973) | 0.960 (0.974) |
| fim5m | 45.3% (44.8%) | 45.1% (44.5%) | 1.4% (1.4%) | 0.962 (0.968) | 0.930 (0.951) |
| zero-shot (Stable-DiffCoder, 60 items x 2) | 45.8% (45.0%) | 43.3% (42.5%) | 2.5% (2.5%) | 0.959 (0.970) | 0.947 (0.985) |
| DreamOn-v0-7B, untuned (30 items x 2) | 25.0% (23.3%) | 25.0% (23.3%) | 23.3% (23.3%) | 0.949 (0.968) | 0.956 (1.000) |
| open-dcoder-0.5B, untuned | 9.6% (9.2%) | 9.2% (8.9%) | 4.2% (4.2%) | 0.959 (0.965) | 0.939 (0.962) |

Nothing about validity moved by more than two points, and the order of the models is what it
was. The reward is half a point to a point lower everywhere, through the transition term,
which no longer gives a small step full marks. It still does not separate valid candidates
(0.949 to 0.976), and after this evening it is known not to say which of them is better.

### Temperature

The SFT editor on the first 40 bench items, four fills each, with repair, events only
(`runs/bakeoff/temperature-sft.json`):

| Temperature | Valid | Distinct | Valid and distinct | Distinct fills of four | Unknown sound or refused event |
|---|---|---|---|---|---|
| 0.3 | 96.3% | 83.1% | 80.0% | 3.33 | 3.1% |
| 0.5 | 96.9% | 89.4% | 86.3% | 3.58 | 1.9% |
| 0.7 (the default) | 97.5% | 93.8% | 91.2% | 3.75 | 2.5% |
| 0.9 | 97.5% | 96.9% | 94.4% | 3.88 | 1.9% |
| 1.1 | 96.9% | 99.4% | 96.3% | 3.98 | 1.9% |
| 1.3 | 85.6% | 98.8% | 84.4% | 3.95 | 6.9% |

Validity does not depend on the temperature between 0.3 and 1.1 and breaks above it; variety
rises all the way. The live control runs from 0.3 to 1.1.

