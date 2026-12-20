# Kickoff: next session

Paste into the next session: **"Read docs/kickoff.md, docs/eval.md and docs/design.md, then carry out the plan."**

The evening session of 20 December 2026 carried out step 0 of the previous kickoff
([kickoff-2026-12-20.md](kickoff-2026-12-20.md)): how deep a step goes and where it lands are
controls of the diffusion loop, live in the player, and the reward follows them. On the way it
found that the instrument it was measuring with was wrong, fixed it, and with the fixed one found
what the depth of a step had been hiding. Results: [eval.md](eval.md), "Depth of a step".

## Start here

1. **Listen, Alex** (step 1). Two judges that have nothing to do with each other say the same
   thing: twelve steps of the diffusion editor leave a seed worse than they found it, at every
   depth (finding 11). Nobody with ears has checked. Six sessions of the sweep are rendered as
   reels for that (`runs/depth1/c{none,0.1,0.35,0.5,0.65,0.9}-fnone/s0/reel.wav`: the techno seed
   at each `change`, seven versions of eight cycles from the opening to the last, 108 s each;
   `evercycle reel RUN` makes one of any session), and the six new Astra-loop examples are in
   `runs/evolve/depth/index.html` and `runs/evolve/depth-wide/index.html`.
   Ten minutes of listening decide whether the next two points are the right ones.
2. **Better proposals** (steps 4b and 7). Choosing better among what the editor offers was tried
   with Audiobox as the selector and did not rescue a session (finding 15): a candidate worth
   keeping is seldom on offer. So the editor has to learn from edits a listener preferred:
   Astra-loop examples of 8 to 12 steps through `ingest`, a fine-tune with `--holes`, then the
   session's memory in the prompt.
3. **Astra hears every candidate of a step** (step 6, first bullet), as a measurement before it
   is a selector: how often does the diffusion editor offer anything better than what plays?
   About 4 USD. Its choices are training data of the kind point 2 needs.
4. Then the rest in its order: the A/B page and labels (1), the floor against those labels (0),
   the reward (6), longer evaluation (8).

## Where things stand (20 Dec 2026, late evening; all verified by running)

- **Editor: Stable-DiffCoder-8B-Base + LoRA** (`models/diffcoder-sft`, 75 minutes of training).
  On the 300-item bench 97.1% of its fills are valid and 96.5% pass every gate, with 1.2% unknown
  sounds, at 0.89 s per candidate; untuned it was 45% at 4.3 s, and the rule editor is 95.5%.
  DreamOn was dropped by the bake-off (23% valid, 10-20 s per candidate).
- **Realtime**: `evercycle jam --editor diffcoder:models/diffcoder-sft --style techno --critics`
  ran 30 minutes unattended: 116 steps, 51 accepted edits, no missed deadline (step time 5.2 s
  median, 10.6 s worst, against a 15.5 s period), notes at least 98% in the session key.
  Audio of ten of its states: `runs/realtime-sft-techno/reel.wav`.
  With `--change 0.65` (a two-layer step, six candidates) a step takes 6.6 s at the median and
  11.0 s at worst on an idle machine, against the same 15.5 s (`runs/realtime-change065`, 8 minutes).
- **Small model**: open-dcoder-0.5B, fully fine-tuned for one epoch (`models/dcoder-sft`): 87.4%
  valid on the bench at 0.83 s per candidate in under 3 GB. It was trained before the corpus was
  cleaned of programs with unplayable events.
- **Engine**: its own offline render (the export function of @strudel/webaudio drops events with
  reverb or delay, see research.md), event checks for values the synth refuses, optional prelude
  and local sample packs, public sample packs, live controls, 40 tests. Since the evening its
  renders are the same twice (finding 9).
- **Python**: 91 tests. Corpus checked and normalised (`data/corpus/programs.jsonl`: 14,200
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
- **The bench was scored again** with the changed reward and engine: validity within two points
  of before for every model, the SFT editor at 97.1% valid and 96.6% through every gate.
- **Depth and place of a step** (20 Dec, evening; step 0): `change` and `focus` steer the
  diffusion loop (`jam --change --focus --live`, sliders in the player), the reward follows
  `change`, a step under the floor is not kept, and every step logs how far it moved the sound.
  `python -m evercycle.travel` measures any logged session. Results: eval.md, "Depth of a step".
- **The Astra loop** plays no inaudible candidate to its listener, keeps "the same" only when
  nothing is better, tells the writer how far each edit moved the sound, and takes `change` 0.5
  as its default. Six more examples: `runs/evolve/depth/` and `runs/evolve/depth-wide/`.
- **`python -m evercycle.ingest`** turns sessions into edit examples with the recent edits and the
  previous version of the layer in view: 142 from the three artist sessions and the first
  thirteen Astra examples. Nothing has been trained on them.
- **`python -m evercycle.judge runs`** has Astra compare pairs rendered from any session log.
- **`--select enjoyment`** (`jam`, `evalrun sweep`; needs `--critics`): Audiobox chooses among
  the heard candidates and a step is kept only when enjoyment does not fall. An experiment, not
  the default (finding 15).
- **Money**: no budget limit on the paid API since the evening (answer 13). 17.35 USD were spent
  on 20 Dec in all, 12.09 of them in the evening: 3.97 on six Astra-loop examples, 6.52 on
  judging the sweep, 1.60 on judging the selection experiment.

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
7. **A step of either loop is smaller than a person's, and one in seven of the diffusion loop's
   could not be heard** (corrected the same evening; the first numbers, 0.004 a step against
   0.127 between pieces, came from an instrument that was wrong, finding 9). On the loudness map
   a person's step moves the sound by 0.059, a kept step of the Astra loop by 0.044 and one of the
   diffusion loop by 0.036, of which 14% were under the floor of 0.005; two pieces of one style
   are 0.31 apart. What Alex heard in the Astra loop's examples is mostly that they are three
   steps long (0.12 from the opening, where a person's session is 0.33 away after eight steps)
   and that 35 of their 51 opening layers were never touched. The first reward gave full marks
   to a step nobody hears.
8. **A person stays where they are working; our loops wander.** In the three Switch Angel
   sessions the next edit lands on the layer of the edit before in about three cases of four (27
   of 35 by `travel`), three edits change several layers at once, eight add a layer and two remove one. In
   the Astra loop the next kept edit stayed on the same layer in 8 of 24 cases, none of its 148
   candidates touched more than one layer, and none removed one. The diffusion loop drew the
   block to edit at random at every step and stayed one time in ten (42 of 406); its model is
   not told what was edited before (finding 5).
9. **The instrument was wrong, twice** (eval.md, "The instrument was wrong, twice"; research.md,
   section 6). The audio descriptor averaged over time on a linear scale of energy: a kick
   rewritten from `bd*4` to `bd(3,8)` moved it by 0.0009 and a chord moved up a fourth by 0.0002.
   And two renders of one program were not the same audio: random phases, noise and reverb
   tails, and sidechain ducks that an offline render placed late and elsewhere each time, up to
   0.098 on the new scale, the size of the steps to be measured. Both are fixed: distances are
   taken between loudness maps over time and frequency, and the engine renders a program to the
   same samples every time. Every number from before 18:00 on 20 Dec that is a distance between
   two renders, or a render of a ducked program, was affected.
10. **`change` sets the depth of a step and validity does not pay for it** (eval.md, the sweep).
    With the SFT editor a kept step moves the sound by 0.02 to 0.03 at `change` 0.1, 0.07 to 0.08
    at 0.35 and 0.5, and 0.15 to 0.22 at 0.65 and 0.9; 93 to 100% of candidates pass every gate at
    every setting; eight kept steps take a set 0.34 to 0.39 from its opening. In the Astra loop a
    kept step is 0.050 at 0.5 and 0.11 at 0.8, where every candidate rewrites two layers.
11. **Deeper steps do not make better music: the editor's kept steps are not improvements.**
    Astra prefers the hand-written opening to the version twelve steps later in 30 of 36 sessions
    of the sweep, at every `change`; the held-out Audiobox enjoyment is lower at the end in 24 of
    36 (5.94 to 5.70). Of 103 kept steps Astra calls 28 better, 32 the same and 43 worse. The
    reward does not measure whether an edit is better (finding 1) and the editor's taste is the
    corpus's (finding 2); a deeper step is a larger move in a direction nobody is choosing.
    Depth was not the limit. It was hiding this one.
12. **`focus` is not shown to help.** It makes the loop stay (51 of 117 kept edits against 20 of
    116), and neither the distance travelled nor Astra's verdict on where a session ends (9
    against 6 of 18) nor on its steps tells the two apart; at `change` 0.5 it trades steps judged
    worse for steps the judge cannot hear.
13. **Astra does not hear what the floor passes.** It heard nothing in either order in 20 of the
    103 kept steps, all above 0.005; a third of its answers are "none" for steps between 0.02
    and 0.1, and one in 80 from 0.1 up. The floor was set on the clear cases of 14 steps and a
    table of known edits; whether a person hears a step of 0.03 at the transition is not known.
14. **The Astra loop's writer is not made bold by being told a number.** In one of four examples
    at `change` 0.5 it refined from the third step on (0.007 to 0.009 a step, against the 0.05
    each request named), and in 276 candidates of three batches not one edit removed a layer.
15. **A better selector does not rescue a session; the proposals are the limit.** Audiobox agrees
    with Astra on 52 of the 71 kept steps where Astra takes a side, and the reward with neither
    (rank correlation with Astra's preference +0.44 and +0.02). With Audiobox choosing, and a
    step kept only when its enjoyment does not fall, a step was kept one time in four to one in
    three, and Astra still preferred the opening in five of six sessions and called 10 of the 20
    kept steps worse. Among three candidates of which often none is an improvement, a judge that
    is right three times in four selects its own errors.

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
    taste has not been checked against a person. It is paid: `--dry-run` first, and the spend
    reported after each run (no budget limit since the evening of 20 Dec, decision 16).
11. **The Astra loop's output is valid music (Alex, 20 Dec), so the loop is a generator and a
    teacher.** Its programs and its ranked edits may be used as training data for the diffusion
    editor (stage B of design.md), under decision 6: a model trained on them is not judged by
    Astra alone.
12. **How deep a step goes is a control, in both loops** (`change`, 0 to 1, live in the player),
    and the reward follows it: a step that was asked to be large is not marked down for being
    large, and a step nobody can hear is not given full marks. Built on 20 Dec, evening.
13. **Where a step lands may depend on the steps before** (same place, a new place, several
    places). The controller decides it, as it decides everything about location (decision 2);
    the model is told the recent edits once there is data that carries them. Kept only if it
    measurably helps (step 0). **Tested on 20 Dec: no measurable help (finding 12).** `focus`
    stays in the controller, off unless asked for; the question comes back when a model has been
    trained on edits that carry their history (step 7).
14. **The distance between two versions is the distance between their loudness maps**
    (`audio.profile`, `audio.distance`), and under 0.005 a step is no step: the reward scores it
    zero on distance and neither loop keeps it. The step bands, in the same units, are in
    `calibration.json` with their reasons in `calibrate.py`.
15. **A render is a function of the program.** The engine's offline render gives the same samples
    for the same program, and nothing that breaks this goes into it (CLAUDE.md, rules).
16. **No budget limit on the paid API** (Alex, 20 Dec, evening: "I have my own limit watcher
    online - that's my responsibility"). The ledger still records every call; `--dry-run`
    before a batch and the spend reported after it stay.
17. **The next limit is what the editor proposes, not how deep a step goes or who chooses**
    (findings 11 and 15). Until the editor has been trained on edits a listener preferred (steps
    4b and 7), a higher `change` only moves a set away from its seed faster. `jam` keeps the
    first controller's sizes unless `--change` is given, and the reward's choice unless
    `--select enjoyment` is.
18. **Audiobox is no longer only an observer where `--select enjoyment` is used**; a session
    chosen that way is judged by Astra and by ear, not by Audiobox (decision 6).

## Plan

### 0. Depth: a step that can be heard, steered, and aimed (done on 20 Dec, evening)

Built and measured (eval.md, "Depth of a step"; design.md, "Depth and place of a step"). What is
left of it:

- **The floor against a person's ear.** 0.005 comes from the clear cases of fourteen judged steps
  and a table of known edits; Astra does not hear a third of the steps between 0.02 and 0.1
  (finding 13). Alex's labels on the 103 judged steps (step 1) say where a person's floor is; then
  `STEP_FLOOR` and the lower ends of `STEP_DISTANCE` in `calibrate.py` move with it.
- **The Astra loop removes nothing** and is timid in some examples (finding 14). To try: one of
  the four edits of a step must take something away (a layer removed, a pattern thinned), as a
  rule of the request and not as a permission; a candidate under the least distance of its
  `change` (not only under the floor) goes back to the writer once.
- **The learned scale.** The step bands for CLAP distances were put there by rank from the
  loudness map's (design.md) and have run in the twelve sessions of the selection experiment
  only (`runs/depth2-*`), where the reward kept an edit in 42 and 58% of steps against about 90%
  without the critics. Whether the CLAP floor of 0.0047 is where a step becomes audible has not
  been looked at.
- **Wavetables** still render differently the first time a page loads their table (research.md,
  section 6).
- **CLAP took a random ten seconds of a longer clip** (`rand_trunc` in its processor; found and
  fixed late on 20 Dec: `critics.Clap.embed` now takes the first ten). Four cycles are longer
  than ten seconds under 96 bpm, so with the critics loaded the style term and the learned
  distances of ambient and lo-fi sets were not the same twice. The second CLAP's readings of
  eight-cycle clips in eval.md (the sweep's style similarity) carry that noise, in the second
  decimal. The calibration sample was embedded the old way; slow programs are few in it.
- `focus` in training: the `@last` line and the `// was:` lines exist in `ingest`; the proposer
  does not write them yet, because no model has been trained to read them (step 7).

### 1. Labels, and which judge to trust (Astra now; Alex's time, about 1 h, when music can be loud)
- **Built on 20 Dec, evening: `python -m evercycle.judge runs RUN... --pairs steps|span|both|versus`**
  renders pairs from any session log and has Astra compare them. Done with it: the 36 sessions
  of the sweep, opening against end, and 103 of their kept steps (`runs/judge/depth1-*.jsonl`;
  eval.md). **These 139 pairs are the first set for Alex's labels**: Astra's verdict and Audiobox
  agree that the sessions get worse, a person has not heard them, and everything after this
  rests on whether that is true. The A/B page for it is still to build.
- **Astra goes first and does not wait for Alex** (decision 10). Pairs from the older logged
  sessions: `steps.jsonl` holds code, not audio, so render `prev_code` and `code` of a step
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

**Built on 20 Dec, evening:** `Session.controls` reads style, energy, change, focus and
temperature from `/live/state` before every step when the session runs with `--live`; `jam` has
`--change`, `--focus`, `--temperature`, `--cycles-per-step`; the values in force are logged with
every step. The style text sets the `@style` tag and the reward's prompt, on the common range
for a prompt without one of its own (the per-prompt range from stored embeddings is not built).
Not built: the layer limit as a control, trance seeds.

**Built on 20 Dec, night:** `updates` (`--updates 0..1`, a slider of the player page): the least
share of steps that end in a change. A step with no change was the choice working as designed
(nothing heard was as good as what plays), which `jam` now says with the number; the control
says how long the piece may stand still for that reason. The choice also lost candidates that
passed to the draw; the test comes first now (design.md, "How often a step ends in a change").
The same night a session at `change` 1 stood still with no candidates at all: the editor copies
a layer whose twin it can see, and one window that gave nothing cost the whole candidate. Such a
window is passed over now and a copy of another layer is no fill (design.md, "Depth and place
of a step"). Not solved: at `change` 1 the layers of that session had grown alike before they
grew equal (six of nine played the same eight notes), which is the editor reading its own
output step after step.

**Built on 20 Dec, afternoon:** the channel and the panel. The server keeps controls (`POST /live/control`
or a `control` message on the websocket; `engine.controls()` and `engine.control(...)` in Python)
and tells every open player; the player page has a panel with style, instruction, change per
step and energy (focus since the evening). The Astra loop reads them before every step
(`evolve run --live`). The three items below are what was asked; the first and the third are
built, and the second is built with its range measured: on 40 bench items the SFT editor's fills
are valid in 96 to 97.5% of cases at every temperature from 0.3 to 1.1 and in 86% at 1.3, while
the distinct fills among four rise from 3.3 to 4.0 (`runs/bakeoff/temperature-sft.json`). The
slider runs from 0.3 to 1.1; valid and distinct together are best at 1.1 (96%, against 91% at
the default of 0.7), which nobody has listened to.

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
  (How often a step is kept is there: `updates`.)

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
- **Built on 20 Dec, evening: `python -m evercycle.ingest`** writes training examples in the form
  `train_bd.py --holes` reads: each step that wrote a layer as a hole with the previous version
  of the layer above it (`// was:` lines) and the recent edits as a header line (`// @last`),
  which is what gives the model a memory of the session (finding 5); and each last version as
  plain layer holes. 48 examples from the three sessions. `--min-moved 0.005` leaves out steps
  nobody hears and needs the engine with the artist's prelude. Training on this dialect means
  the editor must run with the same prelude.
- **The artists' steps measured** (`travel --prelude`): 0.059 a step at the median, and seven of
  the 39 are silent in our render (a stand-in for a wavetable, a layer that is not playing yet).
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
- The loop is a teacher (design.md, stage B). **`ingest` reads its logs since 20 Dec, evening**
  (94 examples from the first thirteen; `--candidates better` adds the edits its listener
  preferred and did not keep): every kept edit as an edit pair with the previous version of the
  layer visible, the notes of the edits kept so far as the header line that gives the model a
  memory (finding 5). `ranked.py` already reads these logs: a one-layer edit is logged
  as the hole a fill of the diffusion editor has. Cost of data: 0.11 USD a step of four edits, so
  1,000 steps (4,000 edits, 1,000 of them chosen by a listener) are about 110 USD. Check the tuned
  model for copying Astra's phrases, and judge the round with Audiobox and by ear, not with Astra.
- **Data to make first** (decision 17: this is where better edits come from): examples of 8 to 12
  steps at `change` 0.5 and 0.8, a key in every brief, about 0.11 to 0.15 USD a step, so 1,000
  steps are 110 to 150 USD. The floor and the longer examples are in (step 0); what is not:
- Known weaknesses to fix before scale: an edit never removes a layer and some examples refine
  where they were asked to change (finding 14); twelve of the thirteen examples are in F or F sharp (give each brief a key); the listener scores a candidate a point above the playing version whatever it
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

### 6. A selector that hears, then the reward
- **Tried on 20 Dec with Audiobox as the selector** (`--select enjoyment`; eval.md, "A listening
  model as the selector"): it raises its own number and does not rescue a session by Astra's ear
  (finding 15).
- **Astra hears every candidate of a step** (decision 17). The reward keeps its job as a gate and
  a first sieve; the three or four candidates it would have heard are rendered for eight cycles
  and played to the listener of `evolve` next to the playing version (`PICK_TASK`, about 0.05 USD
  a step), and a candidate is kept only when the listener calls it better. To build: a chooser
  in `loop.Session` beside `select`, and the listener of `evolve.Evolution` as a function it can
  call. First as a measurement: the sweep's three seeds, twelve steps, `change` 0.35 and 0.65,
  about 4 USD, and the count that matters is in how many steps any candidate is called better.
  Astra must not be the only judge of a set Astra chose (decision 6): Audiobox on the same
  sessions, and Alex's ears.
- The same sessions are training data of the kind `ranked.py` wants, with a listener's choice in
  place of the reward's order.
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
- **Edit examples exist** (`data/edits/` once `ingest` has been run with `--min-moved 0.005`):
  142 today. With the Astra data of step 4b, fine-tune from `models/diffcoder-sft` with `--holes`
  and corpus replay; then teach the proposer to write the `@last` line and the `// was:` lines it
  was trained on (`examples.was`, `data.header`), and run the `focus` test again (decision 13).
- Number holes (`examples.number_example`) are in no training mix yet. The SFT model fills them
  anyway: at `change` 0.1 99 to 100% of its candidates were valid.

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
13. **Budget (20 Dec, evening):** "Please, disable astra budget limit. I have my own limit watcher
    online - that's my responsibility." Done (decision 16).
