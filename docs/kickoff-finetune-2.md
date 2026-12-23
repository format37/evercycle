# Kickoff: the second fine-tune, and a set that does not get stuck

Paste into the next session: **"Read docs/kickoff-finetune-2.md, then carry out the plan."**

Written on 22 December 2026, evening. The first fine-tune, its numbers and its sessions are in
[kickoff-finetune.md](kickoff-finetune.md) (Results); this file takes from it only what the plan
needs. Alex's aim: a fine-tuned Qwen4 that writes sets with more of Strudel in them, good enough
to publish.

## In short

1. Make `stream` hold a long set: a **Complexity** slider, and refused edits redone by the untuned
   model (step 1). Alex listens.
2. Let the untuned Qwen4 write the training edits itself, **with** function cards in front of it,
   keep the good ones, and train on them **without** the cards (steps 2 and 3).
3. Train, measure against the targets below, listen, and only then publish (steps 4 to 6).

## Results (22 Dec 2026, the session after)

### Step 1: a set no longer gets stuck

60 ticks each from the opening of Alex's set, the first adapter at strength 0.5, refused edits to the
untuned model (`runs/stream/20261222-145620-from0`, `...-from0-155327`):

| | Complexity 12 | Complexity 20 | target |
|---|---|---|---|
| edits played | 58 of 60 | 60 of 60 | 54 |
| refused in a row, at most | 1 | 0 | 2 |
| written by the adapter and played at once | 26 | 43 | |
| written by the untuned model after a refusal | 32 | 17 | |
| calls in the layers of the last program | 10, 12, 12, 12 | 14, 20, 18, 16 | |
| functions brought in that the guide does not name | 3 | 0 | |

- **At 12 the untuned model writes more than half of the set.** Most refusals (25 of 34) are layers over the
  limit: this adapter only knows how to add. It keeps the set going, it does not make the adapter better.
- Both sessions fill the limit, as the trial of 22 Dec said they would.
- Nobody has listened yet: Alex's own set past 50 ticks is the open half of "done when".

### Step 2: 1,001 usable edits written by Qwen (`runs/harvest/h1`)

40 sessions of 36 edits in three hours, untuned `UD-Q4_K_XL`, three cards in every request, `--effort none`.
The styles, moods and instructions are the model's own words as well (`briefs.json`).

- 1,440 steps, 1,325 edits kept by their session (443 after a refusal), 12 did not render, 312 under the floor of
  0.005 (24%, where the plan expected a third), **1,001 left**.
- Moves of the 1,001: 395 rewrite, 369 touch several layers, 181 shorten, 39 add, 11 remove, 6 only append. The
  appending that the first dataset taught hardly occurs, so nothing had to be capped.
- Openings needed rules of their own: `setcpm(87)` for 87 bpm (348 in truth), layers without a name, whole
  arrangements in one `stack`. The harvest refuses all three, and an edit whose layer plays nothing or that changes
  no event. 24 of the 40 openings had to be mended, with 53 repairs.
- The untuned model does not count either: 505 tries were refused for too many calls, three quarters of the layers by one or two.

### Step 3: the dataset (`data/qa2/`)

`calls.py` splits all but 5 of the 813 layers in the logs; the 611 programs play the same events after split and join.

| rows to train on | | |
|---|---|---|
| questions | 1,486 | those of the first dataset |
| edits | 835 | 349 rewrite, 242 several layers, 164 shorten, 43 remove (32 of them added layers turned round), 32 add, 5 append |
| recovery | 200 | refused edit, reason, the edit that played |

Held out: `s28-jungle-dark`, `s16-ambient`, `s19-techno`, `s12-house` (121 rows in `val.jsonl`). Found by reading 20 rows of each kind, and mended:

- Half of the edits under an instruction did something else ("drop the bass for now": the bell changes). The untuned
  model sorted them (133 of 253 follow); where one does not, the instruction is left out of the request.
- Notes spoke of the limit ("drop delay to fit 12 calls"): those clauses are cut, here and in the lists of earlier edits.
- The size a request asks for is the size its edit had.

90 rows are longer than 2,560 tokens and left out.

### Step 4, the cheap question: one epoch is not enough

First answers of `probe`, the first adapter's checkpoint of epoch 1 (`runs/probe/epoch1-ud.jsonl`) against the others:

| | untuned | epoch 1 | epoch 3 |
|---|---|---|---|
| recalled, `gdesc`, not in the guide | 2% | 13% | 20% |
| recalled, `gdesc`, in the guide | 55% | 34% | 40% |
| invented names, `gdesc`, not in the guide | 13% | 53% | 38% |
| invented names, `gdesc`, in the guide | 6% | 33% | 31% |

The invention comes first and the names after it, so stopping early makes it worse. The new run has three epochs again.

### Steps 4 and 5: the adapter holds a set at full strength (`models/evercycle-qwen4-v2`)

Three epochs of the 2,521 rows with `--max-seq 2560`: 1 h 44 min, 20.3 GB of VRAM, 37.3 GB of RAM. Loss on held-out sessions 0.52 before and
0.25, 0.25, 0.26 after each epoch; on held-out questions 2.85, then 0.79, 0.38, 0.26.

**Leave the guide out** (`--guide none`). The rows have no guide in them, and with it in front the adapter falls back on the functions
it names: 1.8 new ones in 40 edits with the guide, 14.8 without. Four held-out openings, 60 ticks each, Complexity 15, strength 1:

| | first adapter | target | v2, guide | v2, no guide | v2, no guide, `--audible` | untuned | untuned, cards | untuned, cards, `--audible` |
|---|---|---|---|---|---|---|---|---|
| `runs/stream/` | | | `v2-*` | `v2none-*` | `v2heard-*` | `plain-*` | `cards-*` | `cardsheard-*` |
| edits played | 4 of 40 | 90% | 238 of 240 | 240 of 240 | 239 of 240 | 224 of 237 | 235 of 240 | 226 of 240 |
| refused in a row, at most | | 2 | 1 | 0 | 1 | 1 | 1 | 2 |
| played as first written | | | 217 | 196 | 191 | 152 | 184 | 171 |
| functions outside the guide in 40 edits, mean | 0 | 15 | 1.8 | 14.8 | 13.2 | 0.2 | 40 | 44 |
| edits too small to hear | 25% | under 15% | 12% | 32% | 16% | 8% | 34% | 19% |
| versions with a silent layer (every 4th) | | | 21% | 43% | 0% | 0% | 40% | 2% |
| seconds of the writer a step | | | 5.0 | 5.0 | 4.7 | 9.9 | 9.1 | 5.6 |

Mending its own edits (`--mender self`, `v2self-*`), as whoever downloads it will: 235 of 240 played, 1 in a row, 20.5 functions, 30% too small to
hear, 33% of the versions with a silent layer. The seconds were measured while other jobs used the processor.

`probe`, three answers a function, the guide in front:

| | untuned | first adapter | v2 | target |
|---|---|---|---|---|
| `gdesc`, not in the guide (199) | 4 | 36 | **30** | 36: missed |
| `gdesc`, in the guide (126) | 68 | 51 | 67 | 65 |
| `gname`, in the guide (126) | 103 | 90 | 105 | 100 |
| invented names, `gdesc`, in / not in the guide | 6% / 11% | 30% / 41% | 10% / 23% | under 10%: at the edge |
| `name` / `desc`, without the guide (325, one answer) | 82 / 23 | 155 / 58 | 175 / 63 | |

(Invented: the engine says "is not a function", "unknown name" or "is not defined". That counts a little more than the 28% and 5% of the first report.)

**What it comes to.**

- The set no longer gets stuck, at full strength, without the untuned model's help: the aim of the plan.
- **The untuned model with cards still brings in three times as many functions.** By the numbers `--cards 3 --audible` is the richer writer for
  `stream`, and v2 the steadier one: more edits play, most at the first try, and it needs no guide.
- **Rare functions cost silent layers, whoever writes them.** `run(8)` as MIDI notes, or a rhythm where `someCycles` wants a share: the
  program plays and the layer does not. `--audible` sends such an edit back and all of them are gone. On by default since 23 Dec 2026 (Alex); `--no-audible` leaves it out.
- Nobody has listened. `runs/blind/jungle` and `runs/blind/techno` hold v2, the untuned model and the untuned model with cards as A, B and C, 40 edits each.

Found on the way: a failed call to the llama-server ended a live set (`LlamaCpp` had no `halted`); with an adapter the server dies when it has less
than its usual 1 GiB of margin; `probe` took a dead server for wrong answers. All three are mended.

### Step 6: waiting for Alex

The card is `docs/model-card.md`, a draft. Its request was run three times from an empty folder and answered each time; the download and the start of the server
can be tried only once the files are up. Nothing is uploaded.

## Where things stand

- **Branch** `finetune-qwen4`, not pushed. The clearer guard message,
  the warning about long chains and this file are its last commit.
- **The first adapter** (`models/qwen4-strudel`, 1,914 rows, 3 epochs, 27 minutes) knows more
  functions and does not write better sets:

  | | untuned | adapter, strength 0.5 | adapter, strength 1 | untuned + 3 cards |
  |---|---|---|---|---|
  | recalled from a description, not in the guide (199) | 4 | not run in full | 36 | |
  | recalled from a description, in the guide (126) | 68 | not run in full | 51 | |
  | answers to a description that call a name that does not exist, in the guide | 5% | 16% | 28% | |
  | edits played, of 40 ticks | 38, 37 | 38 | 4 | 38 to 40 |
  | functions brought in that the guide does not name | 0, 0 | 2 | 0 | 40 to 50 |
  | edits too small to hear | 3%, 11% | 32% | 25% | 8%, 34%, 34% |

- **Alex's set** (`runs/stream/20261222-145620`, "dnb jungle ambient", strength 0.5): nice at first,
  then stuck from step 48. A layer had reached the 29 chained calls that the guard lets through.

## What the plan rests on

1. **The first edit rows taught one move.** All 428 add one call at the end of one layer. None
   replaces, removes, touches two layers, follows earlier edits or recovers from a refusal.
2. **The untuned model repairs what the adapter cannot.** At the stuck step, told plainly what was
   wrong: adapter 1 of 6, untuned 6 of 6. The server switches the adapter for a single request
   (`"lora": [{"id": 0, "scale": 0}]` in the body), without a reload.
3. **A cap on the calls of a layer holds when the answer is a list of calls**: the schema's
   `maxItems` cannot be exceeded. The adapter gains from the list (stuck step 0 to 5 of 5), the
   untuned model loses (12 to 9 of 12 programs), mostly to brackets written around `args`. The
   writer fills whatever cap it is given. All of this is one try a program: small numbers.
4. **Cards work, and a third of their edits do nothing audible.** Often the layer they decorate
   plays nothing at all (31 of 39 versions of one session had such a layer).
5. **It learned the rows by heart.** Mean loss by epoch: 0.66, 0.30, 0.14. The checkpoints of epoch 1
   and 2 are there (`models/qwen4-strudel/checkpoints/checkpoint-413` and `-826`) and nobody has
   measured them.
6. **Qwen4 is Apache 2.0** (`general.license` in the GGUF), so its own text can be trained on and
   published. OpenAI's text is the open question of publishing (docs/data.md).

## Decisions

Agreed (Alex, 22 Dec): the Complexity slider; refused edits go to the untuned model; the list
of calls is the format of the next fine-tune; publish after all tests.

**Alex, 22 Dec, later:**

- **The questions stay with OpenAI for now**, for their quality. The ones of the first dataset are on file
  for 297 functions (`data/qa/questions.jsonl`) and are used again, so nothing new is spent. The edits,
  their notes and the base programs are Qwen's (step 2), so the questions are the only OpenAI text left.
  Keep them in a file of their own: a dataset with Qwen's questions is then one file away.
- **The name is `evercycle-qwen4-35b-a3b-lora`.** Not `strudel-...`: the Strudel FAQ asks "Please don't
  use 'strudel' in the name of your project (e.g. strudel2000, foo-strudel), so people don't assume it's
  official strudel project" (strudel.cc/learn/faq). `strudel` goes into the title, the tags and the text of
  the model page, which Hugging Face searches too.
- **OpenAI's terms are Alex's responsibility** (the clause is in step 6). They do not hold up the work.
- **Nothing goes to Hugging Face before Alex has read the model card and said yes**, a private repository
  included. Show the card as a file, and wait.
- **Still in force**: no Claude model writes text that is trained on, this assistant included. The
  fixed wording of the requests and the engine's messages are program text, as in the first dataset.

## Plan

### 1. A set that does not get stuck (no training; do this first)

- **Complexity** in the player, 5 to 25, not set when untouched: the most calls one layer may
  chain. Places: `RANGES` and a slider in `engine/src/page/player.html` (whole numbers, the
  others show two decimals), `Direction` in `evolve.py` (field and `updated`), `--complexity` and
  the check in `stream.py`. `stream.chain` counts the calls of a layer already.
  - The request states the limit in today's code format.
  - Only layers the edit touches are checked. One that is over the limit has to come out shorter than it
    was, not at the limit at once: 28 calls to 12 in one edit is a jolt.
- **Refused edits go to the untuned model.** `LlamaCpp.ask` takes a strength for one request. A
  refused edit is asked for again as an edit, with the reason, adapter off (that is what gave 6 of 6),
  before the repair of the whole program. No adapter on the server: as today.
- **Log what was refused**: the code, not only the reason (`sent_back` has the reason alone), and who
  wrote each try. Step 2 needs it.
- Tests for each, then 60 ticks of "dnb jungle ambient" at strength 0.5 with Complexity 12 and
  again with 20, from the same opening (`--resume runs/stream/20261222-145620 --from 0`).

**Done when** at least 54 of 60 edits play in both and never more than 2 in a row are refused. Then
Alex plays a set of their own past 50 ticks.

### 2. Edits written by Qwen itself (free; GPU, some hours, unattended)

The untuned model with `--cards 3` brings in the functions the guide lacks. Show it the cards, keep its good
edits, and write the training row as if no card had been there: the adapter learns to do without them.

- **Openings by Qwen only.** The sessions of 22 Dec do not qualify: they start from Astra's opening or
  from `examples/seeds/` (written with Claude, left out by decision 1 of the first kickoff), and that
  text stays in the program for many steps.
- About 40 openings over all styles, 30 to 40 edits each, Change and Complexity varied, some
  with an instruction and most without. No ticks to wait for: ask, check, go on. An edit takes 3
  to 5 s, so 1,300 are under two hours.
- **Keep an edit only if** it plays, stays within 256 events a cycle and the Complexity, leaves no
  layer that plays nothing, changes the events (`digest`), and moves the sound by more than the
  floor of `travel` (0.005). Expect to lose a third or more. Rendering for the last test is the slow part;
  it needs no GPU and can run beside the writing.
- **Balance the moves.** Of 333 edits that Qwen has written so far, 219 rewrite a layer, 42 only
  append, 24 touch several layers, 23 shorten one, 19 add a layer and 6 remove one. Cap the
  appending at a fifth. Missing removals can be made by turning an adding edit round (after, then before);
  its note then has to be written by Qwen too.
- **Hold out** 4 whole sessions, among them one jungle and one ambient, and never train on them.

Target: 800 edits kept, plus every refused edit with the untuned model's successful second try.

### 3. The dataset, second version (`data/qa2/`)

| rows | how many, about | what is new |
|---|---|---|
| questions about a function (`effect`, `named`) | 1,500 | nothing: questions and answers of the first dataset |
| edits | 800 | step 2; the request of `stream` as it was, earlier edits and all, without the cards |
| recovery | 200 to 400 | the refused edit, the engine's reason, then the edit that played |

- **Edits and recoveries in the list form**: `{note, layer, name, calls: [{fn, args}]}`, one entry a
  layer. `name` is the comment above the layer: the trial left it out, and the requests and notes
  call layers by it. The order of the list is the order of the calls.
- It needs a splitter from code to calls and back. Test it on every program of the logs: split, join,
  same `digest`. A layer that does not split cleanly stays out of the dataset.
- `stream --format calls` reads the same form (schema with `maxItems` = Complexity and `fn` among the
  documented names, brackets around `args` taken off). Without the option nothing changes.
- 39 of the 154 old base programs have a layer of 20 calls or more: the request now says not to add to
  it. A row must never do what its own request forbids.
- Print 20 rows of each kind and read them before training.

### 4. Train

First, the cheap question: probe `checkpoint-413` (one epoch) of the first run, `gdesc` and `gname`.
If it recalls nearly as much and invents less, the new run is one or two epochs, not three.

```
.venv-unsloth/bin/python src/evercycle/train_qwen4.py --data data/qa2/train.jsonl --val data/qa2/val.jsonl \
    --out models/evercycle-qwen4-v2 --epochs 2 --max-seq 2048 --max-steps 16      # the trial: memory and seconds a step
```

- Programs of 4 to 6 layers make rows of about 2,000 tokens; 2,048 has not been tried on this card
  (1,536 peaked at 20.4 GB of VRAM and 36.6 GB of RAM). By the tokens, an epoch is about half an hour.
- Rank 16 as before. The rows were the fault, not the rank; change one thing at a time.
- Nothing else on the GPU, and no emulator or Gradle build beside it: memory ran out on 22 Dec
  with both running.

### 5. Measure (free)

At **strength 1**: whoever downloads the model will not know about 0.5. Same probe as before
(`--arms gname,gdesc --samples 3`, 25 minutes), then 60 ticks on each held-out opening, without cards.

| | first adapter | target |
|---|---|---|
| `gdesc`, not in the guide (199) | 36 | 36 or more |
| `gdesc`, in the guide (126) | 51 | 65 or more (untuned: 68) |
| `gname`, in the guide (126) | 90 | 100 or more (untuned: 103) |
| invented names, `gdesc` in the guide | 28% | under 10% (untuned: 5%) |
| edits played, 60 ticks | 4 of 40 | 54 of 60, never more than 2 refused in a row |
| functions outside the guide, for 40 edits | 0 | 15 or more (cards: 40 to 50) |
| edits too small to hear | 25% | under 15% |

- Two sessions or more for each setting: one session said 8% inaudible where two others said 34%.
- Then **Alex listens** without knowing which is which: the new adapter, the untuned model, and the
  untuned model with cards, from the same opening. No number above says that the music is better.
- If the untuned model with cards still wins, say so: `--cards` is then the answer for `stream`, and what is
  published is a model that knows Strudel, not one that writes better sets.

### 6. Publish (only when Alex says so)

- [ ] **Alex has read the model card and agreed to it.** Ask for it; a finished card is not a yes.
- [ ] The Strudel team, asked by Alex in their own words (the project's POLICY.md refuses text written by
      a language model): does the permission of 20 Dec, for training, cover publishing the weights? The answers
      come from the Strudel docs (AGPL-3.0-or-later): choose the licence with that in mind.
- OpenAI's questions, for the record; Alex decides. The OpenAI Services Agreement (API customers, 1 Jan
  2026), clause 3.3(e), forbids using output "to develop artificial intelligence models that compete with
  OpenAI's products and services" and does not define "compete". The card says that the questions were
  written by an OpenAI model.
- [ ] Not the first adapter: it has Astra's programs in its edit rows, and it gets stuck.
- [ ] The model page: tags `strudel`, `live-coding`, `tidalcycles`, `music`, `lora`, and a title that says what it is
      for ("LoRA for writing Strudel live-coding music"), "not an official Strudel project", the base file it belongs to (`unsloth/Qwen4-35B-A3B-GGUF`, `UD-Q4_K_XL`, commit
      `3260a77`, 36.2 GB), how to run it with a `llama-server` that knows Qwen4, thinking off, the
      request format, the table of step 5 with its weak spots, and what it was trained on.
- [ ] Run it once from an empty folder by following that page only.

## Traps

- `probe` shows that a call plays, not that it makes sense. Read twenty answers.
- `travel` with its output filtered hides a render that failed; keep the whole log. On a busy machine
  heavy programs time out, and their steps are missing from the percentages.
- Both writers are logged as `llamacpp`: write down the strength of a session, or log it (step 1).
- `stream` thinks at `low` unless `--effort none` is given. The rows are rendered with thinking off.
- The adapter belongs to the very GGUF it was trained on.

## Open questions

- ~~Should a silent layer or an edit without effect also be sent back while a set plays?~~ Yes, by default (Alex, 23 Dec 2026): it takes silent
  layers from 43% of the versions to none for v2, and from 40% to 2% for cards (Results, step 5).
- The 28 functions without an example that plays (`chop`, `slice`, `splice`, `fit`, `loopAt`, ...):
  a jungle set wants exactly these. Rewriting their examples onto the packs we have would bring them in.
- Does the list form cost the tuned model its feel for a whole layer? Compare a set in each format by ear.
