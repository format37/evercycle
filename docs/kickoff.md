# Kickoff: next session

Paste into the next session: **"Read docs/kickoff.md, docs/eval.md and docs/design.md, then carry out the plan."**

The GPU session of 19-20 December 2026 did what the previous kickoff
([kickoff-2026-12-19.md](kickoff-2026-12-19.md)) asked: the rule-based editor is replaced by a
fine-tuned diffusion language model that makes every edit, the loop ran unattended for 30 minutes
in real time, and there is a first evaluation against the baselines.
Results: [bakeoff.md](bakeoff.md), [eval.md](eval.md).

The afternoon of 20 December added, without the GPU: public sample packs, the live-control
channel and its panel in the player, three more styles (ambient, lo-fi, synthwave), and the Astra
loop, in which GPT-6.3 Astra writes a program, edits it four ways, hears the results and keeps the
best. Alex listened to its thirteen examples the same evening: they sound good, and they hardly
change from their start to their end.

## Start here

Alex's verdict on the examples sets the order of work (answer 12):

1. **Depth of a step** (plan, step 0). A step must be audible, and how deep it goes must be a
   live control. In the diffusion loop first, since that is the model the project is about; the
   Astra loop has the control already and uses it too timidly.
2. **Where a step lands** (step 0, second half): stay on the place edited last, move to another,
   or edit several at once, chosen with the edits before in view. Alex is not sure it is worth
   it, so it starts as an experiment in the controller, with no training.
3. **The Astra loop as a teacher** (step 4b), since its examples are valid: its logs and the
   artists' sessions become edit pairs with a memory of the session, for the next fine-tune
   (steps 3 and 7).
4. The rest of the plan in its order: labels and judges (1), the remaining live controls (2),
   the reward (6), longer evaluation (8).

## Where things stand (20 Dec 2026, all verified by running)

- **Editor: Stable-DiffCoder-8B-Base + LoRA** (`models/diffcoder-sft`, 75 minutes of training).
  On the 300-item bench 97.1% of its fills are valid and 96.5% pass every gate, with 1.2% unknown
  sounds, at 0.89 s per candidate; untuned it was 45% at 4.3 s, and the rule editor is 95.5%.
  DreamOn was dropped by the bake-off (23% valid, 10-20 s per candidate).
- **Realtime**: `evercycle jam --editor diffcoder:models/diffcoder-sft --style techno --critics`
  ran 30 minutes unattended: 116 steps, 51 accepted edits, no missed deadline (step time 5.2 s
  median, 10.6 s worst, against a 15.5 s period), notes at least 98% in the session key.
  Audio of ten of its states: `runs/realtime-sft-techno/reel.wav`.
- **Small model**: open-dcoder-0.5B, fully fine-tuned for one epoch (`models/dcoder-sft`): 87.4%
  valid on the bench at 0.83 s per candidate in under 3 GB. It was trained before the corpus was
  cleaned of programs with unplayable events.
- **Engine**: its own offline render (the export function of @strudel/webaudio drops events with
  reverb or delay, see research.md), event checks for values the synth refuses, optional prelude
  and local sample packs, public sample packs, live controls, 37 tests.
- **Python**: 68 tests. Corpus checked and normalised (`data/corpus/programs.jsonl`: 14,200
  usable programs with three or more layers), bench of 300 held-out items, reward calibrated from
  500 rendered corpus programs (`src/evercycle/calibration.json`), CLAP in the reward, Audiobox
  Aesthetics and a second CLAP held out as judges, sixteen style seeds in `examples/seeds/`.
- **Reward-ranked round**: one round done (rollouts in five styles, 524 top-slice examples, 20
  minutes of LoRA training from the SFT adapter: `models/diffcoder-ranked`). It made the music
  worse by the held-out judge (eval.md); the SFT adapter stays the editor.
- **Alex listened (20 Dec)**: it works and is stable, and it is quite poor next to a human.
- **GPT-6.3 Astra as a listening judge** (built 20 Dec, after the GPU session): `python -m
  evercycle.judge rate | compare | steps | usage` sends one clip or a pair to the API and gets a
  fixed JSON shape back (description, parts, tempo, scores for groove, sound design, musicality
  and mix; for a pair the better clip on each of them and overall). Every call is logged with its
  cost in `runs/judge/usage.jsonl` and held against a budget of 5 USD a day
  (`EC_JUDGE_BUDGET_USD`); `--dry-run` shows the expected cost first. API facts and what the
  model can hear: research.md, section 5.
  First run, the 14 steps of Switch Angel's "cold machines" audition, each pair in both orders
  (`runs/judge/steps-cold-machines.jsonl`, 0.57 USD): the two orders never contradicted each
  other, and the clip played first was chosen as often as the second (10 and 10 of 28 answers, 8
  "same"). It described the clear edits correctly (bass added, distortion, hi-hats, the lead
  moved up, the pattern shortened by `.rib`, resonance). It called five steps "same": one is
  identical in our render (the wavetable stand-in, -36 dB of difference), the others are small
  timbre changes and the first, quiet version of the lead. It heard "drop note to f1" as a slight
  change of timbre, not of pitch. It preferred the bass without diode distortion and the lead
  without `.rib`. Whether its preferences are right is not known: there are no labels yet.
  **Its role (Alex, 20 Dec):** it judges each iteration in place of Alex's listening or beside
  it, so the plan no longer waits for a listening session (decision 10).
- **The Astra loop** (built 20 Dec, afternoon; asked for by Alex as a test of a generator that
  improves itself): `python -m evercycle.evolve`. Astra writes an opening program, then at each
  step four edits of it; the engine checks and renders them; Astra hears them next to the playing
  version and the best is kept (design.md, "A second generator"). Thirteen examples exist: ten in
  `runs/evolve/first/` (six dance styles, three steps each) and an ambient, a lo-fi and a
  synthwave one in `runs/evolve/genres/` (two, two and three steps); open `index.html` in either
  folder to listen. All 14 openings and all 160 edits were valid as first written (one more
  example is the smoke run). 0.33 USD an example of three steps. What Astra's numbers show about itself (eval.md, last section): its verdict against the
  playing version is usable, its absolute scores are not (a version scores a point lower one
  step after it was chosen); it shows no favourite position; it follows a written instruction;
  it agrees with the reward at chance.
  **Alex listened (20 Dec, evening): they sound good. The weak point: the music an example starts
  with has almost no updates until its end** (finding 7, answer 12).
- **Sample packs and live controls** (20 Dec, afternoon): eight public packs on top of the
  strudel.cc palette, 1,984 sounds (step 4); the server keeps live controls and the player page
  has a panel for them (step 2).
- **Three more styles** (Alex, 20 Dec): ambient, lo-fi and synthwave, each with two seed programs
  that pass every gate, a prompt for the reward's style term and a description for the Astra
  loop. Ambient has no beat: the controller offers it no drum role.
- Weights live in `$HF_HOME` (`/mnt/hdd/alex/cache/huggingface`); adapters and the small model's
  weights in `models/` on the NVMe.

## What the session found that changes the plan

1. **The reward and the held-out aesthetics judge disagree.** Over 1,357 rollout candidates the
   rank correlation between the reward and Audiobox content enjoyment is between -0.44 and +0.22
   depending on the session, and the candidate the reward picks has the best enjoyment score of
   its step exactly as often as chance (30%). One drum and bass rollout dropped its whole break
   while the style term read 1.0 and enjoyment fell from 5.7 to 4.0. The reward-ranked round then
   lowered enjoyment in every style (6.38 -> 5.83 overall) while raising the reward. Until a
   listener says which judge is right, more reward-ranked rounds optimise an unverified target.
   That listener can now be Astra first and Alex after (decision 10, step 1).
2. **The corpus teaches the language, not the style.** 15% of Strudel-Synth programs carry a
   genre title; 31 mention techno and 9 drum and bass. It was written from MIDI without being
   heard: the notes are right and the sound design is flat.
3. **The loop goes wide where a human goes deep.** In the Switch Angel session Alex pasted, eleven
   edits in three minutes end with four layers: three edits add a pattern, eight add one modifier
   or change one number. Our sessions grow to ten static layers and swap whole layers.
4. **The reward saturates.** Anything that passes the gates scores about 0.97 on the bench
   without critics; the reference layers 0.981, the rule editor 0.973.
5. **The model does not know what the last edits were.** It sees the current program and the
   header tags. The loop remembers the last 48 states only to avoid repeats.
6. **Any-order unmasking of a whole new block fails on a fixed canvas** (it commits tokens near the
   end before the length is known). Syntax-guided re-masking recovers most of it and is worth
   four points of validity on the block-diffusion model too. Details in design.md.
7. **A step is too small to hear** (Alex's ear on the Astra loop's examples, then measured on
   their clips, 20 Dec). With the audio descriptor the reward uses for transitions, one kept step
   moves the sound by 0.004 (median of 37 steps) and a whole example by 0.024 from its opening to
   its last version, while the openings of two different examples are 0.127 apart: after three
   steps an example has gone a fifth of the way to being another piece, and four of the thirteen
   went less than 0.01. The code did change, 39% of its lines from opening to end, but 35 of the
   51 layers an example opened with were never touched, and what was touched was refined rather
   than changed: Astra itself called 58 of the 148 candidates "the same" as what was playing.
   Nothing asks for more. The reward gives full marks to a transition from 0.0006 up
   (`edit_distance` in `calibration.json`), "fills that change nothing audible" are a known
   failure of the diffusion editor on the bench (step 7), and the Astra loop's default size of an
   edit is one layer. Finding 3 said our loop goes wide; this one says that where it goes deep,
   it goes too shallow to notice.
8. **A person stays where they are working; our loops wander.** In the three Switch Angel
   sessions the next edit lands on the layer of the edit before in about three cases of four (28
   of 36), three edits change several layers at once, eight add a layer and two remove one. In
   the Astra loop the next kept edit stayed on the same layer in 8 of 24 cases, none of its 148
   candidates touched more than one layer, and none removed one. The diffusion loop draws the
   block to edit at random at every step (`InfillProposer._vary`) and its model is not told what
   was edited before (finding 5).

## Decisions (updated)

1. Editor base **Stable-DiffCoder-8B-Base**; development model **open-dcoder-0.5B**. A larger
   model on rented GPUs waits until data, controller and reward stop being the limit.
2. The controller chooses the block to edit and the role of a new layer; the model only fills it.
   The controller never drops the only kick layer and stops adding at ten layers.
3. Inputs: code + comment header (`@style @key @cpm @energy @intent`) + layer comment. Audio
   feeds the reward only.
4. Training order: masked-denoising SFT (done) -> edit pairs (step 3 below) -> reward-ranked
   iteration (one round, negative). Policy-gradient RL only on the small model (not tried).
5. **Training data is no longer restricted to Strudel-Synth and our own code.** Alex obtained
   permission on 20 Dec 2026 from strudel.cc, Switch Angel, DJ_Dave, Sonic Pi and the community;
   community tunes, the pattern database and artists' sessions may be used.
6. Reward models and evaluation models are different models. Audiobox is held out for now. Astra
   falls under the same rule: a round trained on data that Astra ranked is not judged by Astra alone.
7. Reward renders are 22.05 kHz, four cycles; all bands and gates come from `calibration.json`.
8. Bench targets: at least 90% of fills valid and passing every gate, unknown sounds under 2%,
   at least one accepted edit per 30 s of music. The bench holds only programs whose own layer
   passes every gate, so the reference scores 100% and rates are statements about the fill.
9. Collected sessions arrive as one JSON file in the format of
   [session-format-prompt.md](session-format-prompt.md).
10. **The Astra judge can take the human's place in the improvement loop, or work beside the
    human (Alex, 20 Dec).** Every iteration, whether a change to the controller, the data, the
    reward or the model, is judged with `evercycle.judge` without waiting for a listening session:
    before/after pairs of step updates, the same seed and step played by the old and the new
    editor, ratings of single states. Alex's labels, when there are some, are put next to Astra's
    on the same pairs and decide where the two differ. Astra works offline: it does not go into
    the per-step reward (a call takes about 8 s and costs money). Its limits so far: it hears
    mono, it missed a pitch change and several small timbre changes in its first run, and its
    taste has not been checked against a person. It is paid: `--dry-run` first, inside the day's
    budget, and the spend reported after each run.
11. **The Astra loop's output is valid music (Alex, 20 Dec), so the loop is a generator and a
    teacher.** Its programs and its ranked edits may be used as training data for the diffusion
    editor (stage B of design.md), under decision 6: a model trained on them is not judged by
    Astra alone.
12. **How deep a step goes is a control, in both loops** (`change`, 0 to 1, live in the player),
    and the reward follows it: a step that was asked to be large is not marked down for being
    large, and a step nobody can hear is not given full marks.
13. **Where a step lands may depend on the steps before** (same place, a new place, several
    places). The controller decides it, as it decides everything about location (decision 2);
    the model is told the recent edits once there is data that carries them. Kept only if it
    measurably helps (step 0).

## Plan

### 0. Depth: a step that can be heard, steered, and aimed (Alex, 20 Dec; first in the next session)

**Measure it first, in both loops.** "Distance travelled" as a number that every run reports:
the audio distance of each kept step and from the opening to the current version (the descriptor
of `audio.describe`, or CLAP when the critics are loaded), the share of the opening's layers
still untouched, and the share of steps a listener calls "the same". Today's values for the Astra
loop are in finding 7; the same numbers for the logged diffusion sessions (`runs/roll1-*`,
`runs/realtime-sft-techno`) are the first thing to compute, since nobody has measured whether
that loop moves more or less. A first target, to revise once there are numbers: at `change` 0.5 a
kept step moves the sound by 0.02 or more (five times today's median) with at least 90% of
candidates still valid, and eight steps take a set as far from its opening as two pieces of one
style are from each other.

**`change` in the diffusion loop** (the first item of step 2, now with a shape). `Session.step`
reads it from `/live/state` (the channel and the slider exist), `--change` sets its start, and it
is logged with every step. What it sets in `InfillProposer`:

| `change` | Windows in one step | What is masked |
|---|---|---|
| 0 to 0.2 | one | one number, one string or one method chain (number holes are a new hole kind) |
| 0.2 to 0.5 | one | part of a layer, the re-mask strength rising from 0.25 to 0.9, or the whole layer |
| 0.5 to 0.8 | two | two layers, or a layer and a new one |
| 0.8 to 1 | up to half of the layers | several layers rewritten, with a layer added or dropped |

- Several windows on the 8B model: its prompt has one hole (suffix, prefix), so windows are filled
  one after another, each with the fills before it already in place. That is one model call per
  window: at 0.89 s a candidate, three windows for six candidates are about 16 s of model time
  against a step of 15.5 s, so the number of candidates falls or `cycles_per_step` rises with
  `change`. The fixed-canvas model
  (open-dcoder) can mask several spans of one canvas and fill them in one pass: measure both.
- The reward follows the control (decision 12). `edit_ratio` (full marks from 0.02 to 0.45 of the
  lines) and the transition term (`edit_distance` from 0.0006 to 0.13, `level_jump_db` up to
  3.5 dB) become bands around what `change` asks for, with a floor under which a step counts as
  no step. After that, `bakeoff score` again (CLAUDE.md).
- The Astra loop has `change` and reads it live. To change there: the default (0.35, one layer)
  goes up or the examples run longer than three steps; a candidate the listener calls "the same"
  is not kept while another is "better"; an edit may remove a layer.

**Where a step lands: stay, move, or several at once** (Alex's idea; decision 13).
- In the controller first, no training: `InfillProposer` keeps what it edited in the last steps
  and whether the edit was accepted. With probability `focus` (a second live control, 0 to 1) it
  stays on the block it edited last and goes deeper there with smaller holes (a string, a chain,
  a number); otherwise it moves to the block that has gone longest without an edit; at high
  `change` it takes several blocks. Stay, move or several is logged with every step. The Switch
  Angel sessions give the first setting: stay three times in four.
- Then in what the model is told: the recent edits as a header line (`// @last ...`), which
  finding 5 already asked for. It needs examples that carry a history: the artists' sessions
  (42 states) and the Astra loop's logs (every step records the edits kept before it and the
  layer each touched), through the `ingest` of steps 3 and 4b.
- Then in the training masks (`examples.py`, today one hole per example): two or three holes in
  one program, and the same block masked again with its previous version visible. Only if the
  two points above show a gain.
- The test that decides whether it is worth it: the same seeds and the same `change`, block
  chosen at random against the focus policy, eight steps each. Compared on distance travelled,
  on validity, on Astra's verdict for each kept step (`Judge.compare`, both orders) and by
  Alex's ear on a few. About 0.04 USD a pair.

### 1. Labels, and which judge to trust (Astra now; Alex's time, about 1 h, when music can be loud)
- **Astra goes first and does not wait for Alex** (decision 10). To build: pairs from the logged
  sessions. `steps.jsonl` holds code, not audio, so render `prev_code` and `code` of a step
  through the engine (8 cycles each) and give the two clips to `Judge.compare`, the way
  `judge steps` does for audition files. The logged runs (`runs/roll1-*`, `runs/eval-*`,
  `runs/realtime-sft-techno`) hold 955 accepted edits and 5,352 candidates. A pair asked in both
  orders costs about 0.04 USD: 200 pairs are 8 USD and need `--budget`, all 955 about 40 USD.
- Score the other judges on the same pairs against Astra's verdicts straight away: the reward,
  its style term, Audiobox enjoyment and production quality, the second CLAP. That gives a first
  reading of finding 1 (which of the reward and Audiobox a listener sides with) before any human
  label exists.
- **Alex's labels on the same pairs, when listening is possible:** blind, level-matched, in a
  small A/B page of the player: which is better, or the same. About 200 pairs; 30 of them
  labelled twice to measure Alex's own consistency, which is the ceiling for any judge. The
  Good/Bad buttons stay for live listening. Every judge, Astra included, is then scored against
  Alex. If Astra agrees with Alex about as often as Alex's two passes agree with each other,
  Astra labels everything after that alone; where the two differ, Alex decides.
- Gemini with the same written rubric, each pair in both orders, as a second LLM judge. The
  earlier research note found OpenAI's audio models at chance on a listening benchmark of
  November 2026; in its first run Astra did hear the clear edits, and this benchmark settles how
  far its preferences hold on our material. It hears mono only, so pairs that differ in panning
  are not for it.
- One local preference model trained on human ratings: `zhudi2825/MuQ-Eval-A1` (MIT, needs the
  `muq` encoder and the model class from its repository) or `HaiwenXia/CMI-RM` (CC BY-NC).
- The judge that wins ranks rollouts offline. It does not have to run per step. Until Alex's
  labels exist, that judge is Astra.
- The Astra loop already left material for this: 37 steps, each with the playing version and four
  candidates as clips and Astra's verdict on each (`runs/evolve/*/*/step-NN-cand-K.wav`,
  `steps.jsonl`). They are the first sets on which Alex's choice can be put next to Astra's.

### 2. Live controls (asked by Alex, 20 Dec; all three are possible, none needs training)
One mechanism for all of them: the player page sends `{type: "control", ...}` over the websocket
it already has, the engine server keeps the latest values in `/live/state`, and `Session.step`
reads them at the start of every step. Each also gets a command-line flag for its starting value,
and the values in force are logged with every step.

**Built on 20 Dec:** the channel and the panel. The server keeps controls (`POST /live/control`
or a `control` message on the websocket; `engine.controls()` and `engine.control(...)` in Python)
and tells every open player; the player page has a panel with style, instruction, change per
step and energy. The Astra loop reads them before every step (`evolve run --live`). **Not built:**
`Session.step` of the diffusion loop does not read them yet; the three items below are that work.

- **How much code changes in one step** (`--change 0..1`, a slider): moved to step 0, where it
  comes first. Today it is fixed inside `InfillProposer`: a whole new layer when growing,
  otherwise two of: re-mask 25-60% of a layer's tokens, rewrite a layer, refill one string, refill
  one method chain. The model fills any hole, but number holes belong in the next fine-tune's
  examples. Limit: on the 8B model a partial re-mask keeps the layer's token length.
- **Temperature** (`--temperature`, a slider). The adapters already take it (0.7 by default,
  today only through `--editor-args`). First measure validity and distinct candidates on the bench
  at 0.3, 0.5, 0.7, 0.9 and 1.1 (about ten minutes of GPU), so the slider has a marked safe range.
- **Genre and style as live text** (a text box). The text becomes the `@style` tag and the
  prompt of the reward's style term. Any prompt can have its own range at once: the calibration
  sample stores an audio embedding for each of its 487 programs
  (`data/calibration/measures.jsonl`), so a new prompt needs one text embedding and no render.
  Today the text acts mostly through which candidate is chosen, because the model has seen few
  style words; it gains force with the data of step 3. A style with seed programs
  (`examples/seeds/<style>-N.js`) also starts from one: add trance (136-140 bpm).
- Worth adding to the same panel: steps per minute (`cycles_per_step`), and the layer limit.

### 3. Sessions from artists (stage B: the edit pairs the project never had)
- Alex collects sessions with an external agent; the agent's instructions and the strict format
  are in [session-format-prompt.md](session-format-prompt.md): one JSON file, each session a list
  of complete program states in order.
- **Done on 20 Dec:** `python -m evercycle.sessions normalise | check | audition` (repair of
  files damaged by a chat window, every state through the engine, one WAV per session to listen
  to). The engine loads an artist's function library (`EC_PRELUDE`) and local sample folders
  (`EC_PACKS`), stands in for the editor's `slider()`, and renders ducking from time zero.
- **First eight Switch Angel files** (`data/sessions/incoming/switchangel/`, collected by Gemini
  from videos, rewritten in place as valid JSON, originals in `_as-received/`):

  | File | States that evaluate | Verdict |
  |---|---|---|
  | `cold-machines-2.json` | 15 of 15 | usable; kick `dbd` and wavetable `wt_comp` are not in our sounds |
  | `five-notes.json` | 14 of 14 | usable; kick `tbd` and loop `top` are not in our sounds |
  | `ctm.json` | 13 of 13 | usable after one fix (a misplaced quote in three states, noted in the file); kick `tbd` |
  | `cold-machines.json` | 2 of 2 | usable but thin: two states, and part of the piece went to a hardware synth over MIDI |
  | `sata-experiments.json` | 1 of 7 | drop: fragments of a scrolling buffer with reading errors |
  | `i-have-lost-it-all.json` | 0 of 6 | drop: same |
  | `trance-to-train.json` | 0 of 7 | drop: same |
  | `Trance Voice Control Test 01.json` | 0 of 11 | not runnable: the voice-control syntax is not Strudel code |

  Audio of the usable ones, with stand-in kicks: `data/sessions/audition/switchangel/`.
  Alex listened (20 Dec) and kept three: `cold-machines-2`, `five-notes`, `ctm` (42 states). The
  other five files and their audio are in `data/sessions/dropped/switchangel/`.
- **Still to build:** `ingest`, which writes training examples: each final state as now, each
  consecutive pair as an edit example with the previous version of the block visible, and the
  recent edits as a header line, which is what gives the model a memory of the session
  (finding 5). Training on this dialect means the editor must run with the same prelude.
- **Switch Angel's repositories are in `/home/alex/projects/switchangel/`** (cloned 20 Dec):
  - `strudel-scripts/prebake.strudel`: the custom function library their code relies on, 31
    registered functions (`acidenv`, `trancegate`, `ifit`, `rlpf`, `fill`, `glitch`, ...) and
    helpers such as `setScale`, `trancearp`, `chrd`, `DX`. It loads in our Strudel 1.4 without
    error. `scaleDegree`, `synthenv` and `setBpm` from the voice-control session are not in it.
  - Sample packs with `strudel.json` maps: `breaks` (5 two-bar breaks) and `pad` (`swpad`, 5),
    both public domain; `beginningtrance` (`ctvox`, 19 samples); `sxd` (guitar, 3 samples).
    The sessions load their drums from a local sample server (`samples('http://localhost:5432')`):
    `tbd`, `dbd`, `cbd`, `top`, `jtb` and the vinyl samples are not in any of the repositories.
    **Ask for those samples**: without them the kicks are stand-ins.
  - No pattern code: the pattern of "In the Beginning There Was Trance" is on their Patreon.
- Collection quality: prefer the artist's own files to video transcription; from video, only
  sources where the whole program is on screen at each evaluation.
- **These sessions are mixed over full scale.** In `five-notes.json` the kick is written
  `tbd:2:4`, sample 2 at gain 4, and the prebake squares gains (`setGainCurve`): with our stand-in
  909 kick the mix peaks at 16 times full scale (the real `tbd` sample may be quieter), with the
  other layers ducked under the kick; the other sessions peak at 1.1 to 2.5 times. Our
  clipping gate (at most 2.35% of samples at full scale) rejects every such program, and the
  reward's level bands were fitted on a corpus that never does this. Before training on this
  material, decide how the reward should hear it: a limiter in front of the measurements, or
  bands fitted on these sessions. The audition files are soft-limited for the same reason.
- Sonic Pi code does not convert mechanically (Ruby with threads and sleeps, not patterns); leave
  it out at first. TidalCycles converts for the mini-notation and most function names.
- Hold out whole sessions per artist for evaluation, and check the tuned model for copying.

### 4. More sounds
- **Done on 20 Dec:** packs from public libraries through a third proxy upstream. Eight GitHub
  repositories with a strudel.json map, each pinned to a commit (`engine/src/packs.mjs`,
  design.md "Sounds"): the full Dirt-Samples, clean-breaks, Switch Angel's breaks and pads, crate,
  garden, the FoxDot set and three amen breaks cut into hits; 1,656 sounds before, 1,984 now.
  A pack only adds names, so every program that played before sounds the same. Blu Mar Ten's
  jungle pack is registered and off (`EC_PUBLIC_PACKS=all`): its README calls it samples from
  records, for education only. Most of the others state no licence.
- To do after it: `evercycle corpus` again. 379 of the 1,249 corpus programs that failed the
  "sounds exist" gate now name only sounds that exist (`sn`, `tabla`, `perc`, `808bd`, ...). What
  is still missing most: hits that tidal-drum-machines names differently (`RolandTR808_sn`,
  `_ch`, `_ride`), `supersquare`, `rhodes`. The bench and `calibration.json` are not affected.
- An engine that was started before the change (a jam left running) has neither the packs nor the
  controls: restart it.
- Teach the model a palette tag, `// @sounds bd hh supersaw ...`, listing what each training
  program uses, so that any pack can be handed to it at play time without retraining on it.

### 4b. The Astra loop as a teacher
- **Alex listened to the thirteen on 20 Dec** (`runs/evolve/first/index.html`,
  `runs/evolve/genres/index.html`): they sound good (decision 11); their weak point is how little
  they change (finding 7, step 0). Not asked yet: whether, step by step, the kept candidate is
  the one Alex would keep. The candidate clips are in the same pages for that.
- The loop is a teacher (design.md, stage B). To build: `ingest` for its logs
  (step 3 needs the same for artists' sessions): every kept edit as an edit pair with the previous
  version of the layer visible, the notes of the edits kept so far as the header line that gives
  the model a memory (finding 5). `ranked.py` already reads these logs: a one-layer edit is logged
  as the hole a fill of the diffusion editor has. Cost of data: 0.11 USD a step of four edits, so
  1,000 steps (4,000 edits, 1,000 of them chosen by a listener) are about 110 USD. Check the tuned
  model for copying Astra's phrases, and judge the round with Audiobox and by ear, not with Astra.
- Known weaknesses to fix before scale: steps too small to hear and only three of them (step 0
  comes first: data made of inaudible edits would teach the editor exactly the fault of finding
  7); twelve of the thirteen examples are in F or F sharp (give each brief a key); the listener scores a candidate a point above the playing version whatever it
  is, so `--elitist` must compare within one call, never across steps; an edit of one layer
  hardly moves the measured energy, so an energy target needs `--change` above 0.5 or several
  steps; three steps are a short session (the Switch Angel sessions run 13 to 15 states).
- Held-out check that costs nothing: Audiobox and the second CLAP on the 50 version clips
  (`state-NN.wav`), opening against last version, once the GPU is free.
- The same seed for both editors: `evolve run --seed-file examples/seeds/techno-1.js` against
  `evercycle jam --fast` from that seed, compared by Alex on level-matched clips (step 8).

### 5. Controller: deep, not wide
- Limit layers to four or five; make slow modulation (an LFO on a filter over 4-16 cycles) and
  sidechain ducking first-class edits. `duck` and `duckorbit` exist in this Strudel version, and
  the offline render plays ducking from time zero since 20 Dec (the Astra loop's programs use it).
- "Deep" needs both halves of step 0: staying on one layer over several steps, as the artists do
  (finding 8), and steps large enough to hear (finding 7). One modifier or one number at a time
  is how a person works, but a person's every edit is audible; ours are not yet.

### 6. Fix the reward with what step 1 shows
- Put the trusted judge into `critics.load(reward=...)` if it is a local model (Audiobox, a
  preference model); refit with `python -m evercycle.calibrate collect` and `fit --write`; rescore
  with `bakeoff score`. Astra is not a per-step critic (decision 10): it ranks offline.
- Make the reward discriminate among valid candidates, and protect what the styles need (a beat,
  a bass) in the reward and not only in the controller.
- Then re-rank the logged rollouts (`python -m evercycle.ranked`) and try a ranked round again.
  With Astra as the ranker (to build in `ranked.top_slice`), it chooses among the best few
  candidates of a step instead of taking the reward's order: rating the three best of each of
  the 300 `roll1` steps is about 13 USD (0.014 USD a clip); all 5,352 logged candidates would be
  about 75 USD. The round is then judged on Audiobox and by ear too, not by Astra alone
  (decision 6).

### 7. Model work
- Fine-tune on Strudel-Synth plus the sessions of step 3 (`train_bd.py`), longer than the first
  run (validation loss was still falling: 0.94, 0.84, 0.78, 0.74, 0.72 at steps 500 to 2,500).
  The remaining bench failures are fills that change nothing audible and fills that clip the mix.
- Retrain open-dcoder on the cleaned corpus; try diffu-GRPO on it (dLLM library) once the reward
  is trusted.

### 8. Longer evaluation
- One-hour sessions over several seeds and all styles; novelty and repetition curves; FAD or
  KAD against a reference set of the target genres; blind A/B between editors on level-matched
  clips, by Astra (`Judge.compare` on the same seed and step from each editor) and on a sample by Alex.

## Answers from Alex

1. **Styles (19 Dec):** trance, house, edm, techno, electro, drum and bass. Tempo range 110-175 bpm; DnB sits at 170-175 (`setcpm(174/4)`).
2. **Purpose (19 Dec):** fun and research, no commercial use. Non-commercial weights are allowed.
3. **Disk (19 Dec):** both drives may be used. Keep the checkpoint being trained on NVMe; Hugging
   Face cache, renders and archived runs on the HDD.
4. **Gates (20 Dec):** calibrate the gates and revise the targets against the reference ceiling.
   Done: design.md "Reward", eval.md "How the bench and the gates were fixed".
5. **Sampling (20 Dec):** random masking is the core diffusion feature and should stay; pair it
   with a syntax check that penalises failures. Done as syntax-guided re-masking at sampling time
   (design.md "Loop"); the training-time penalty is the reward-ranked selection.
6. **Listening (20 Dec):** it works and is stable, but quite poor relative to a human performer.
   Wants styles beyond the five (trance), and named Switch Angel's sessions as the reference for
   what good sounds like. Long listening and labelling wait for a time when music can be loud.
7. **Permission (20 Dec):** Alex has approval from strudel.cc, Switch Angel, DJ_Dave, Sonic Pi and
   the community to train on their material. The ban on community tunes is lifted (decision 5).
8. **Next session (20 Dec):** live controls for how much code changes per step, for temperature
   and for the style text (step 2); more sounds from public libraries (step 4); training on
   artists' sessions collected as one JSON file (step 3); GPT-6.3 Astra benchmarked as a judge
   against Alex's labels (step 1).
9. **Judge (20 Dec):** the Astra judge can be used for the iterative improvement process in place
   of a human listener or in addition to one (decision 10).
10. **Astra loop (20 Dec):** a test setup in which Astra writes the opening program, writes four
    edits, judges which is best on several measures and by instruction, including live controls,
    and the best one is edited again. Ten examples for Alex to check by ear: "if it is valid, we
    have a code generator and RSI for our music generation model". Built; the examples wait for
    Alex's ears (plan, step 4b). For the synthwave example Alex raised the day's budget by 10 USD
    (`--budget 15` on that run; the standing budget is still 5 USD a day).
11. **More styles (20 Dec):** ambient, lo-fi and synthwave, beside the six of answer 1. They are
    slower than the 110-175 bpm of answer 1 (60-90, 70-90 and 84-118 bpm).
12. **After listening to the Astra loop's examples (20 Dec, evening):** "yes, sounds good". The
    one point to highlight: the music an example starts with has almost no updates until the
    end, and that is the weak point. Alex hopes the diffusion model can be tuned to make deeper
    updates per step, configurable as a live handle. An idea Alex is not sure is worth it: masks
    that pay attention to previous changes, because sometimes the same place needs another
    update, in other cases the edit should switch to a new window, and several windows of a big
    script can be updated at once. In the plan as step 0, findings 7 and 8, decisions 12 and 13.
