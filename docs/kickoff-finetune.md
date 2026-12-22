# Kickoff: teach the local writer the documented functions

Carried out on 22 December 2026 (Results, below). The next session starts from
[kickoff-finetune-2.md](kickoff-finetune-2.md).

Written on 21 December 2026, late evening. It is beside [kickoff.md](kickoff.md), not in its
place: that plan is about which edits are better music, this one about what the local writer
knows. Alex's aim (21 Dec): Qwen4 already edits Strudel code well enough; it should know every
method and pattern of the documentation. A writer that knows more functions is expected to make
more varied music when it edits freely. Taste is not trained here.

## Results (22 Dec 2026): steps 1 to 3 are done

The adapter taught names and calls, and it is not yet a better writer. At full strength it cannot
hold a set; at half strength it can, and what it learned hardly shows there.

**Training** (`models/qwen4-strudel/run.json`): 27 minutes, not 2 h 20 min. Unsloth packs rows by
default when a run goes by epochs (1,914 rows in 413 sequences, 1,239 steps of 1.24 s; no row is
lost, and it packs this kind of model only after its own check that documents do not mix). Peaks:
20.4 GB of VRAM, 36.6 GB of RAM. Held-out loss 2.85 to 0.28: new wordings of answers it had seen.

**Probe** (`runs/probe/after-ud.jsonl` against `before-ud.jsonl`), functions passed:

| | before | after |
|---|---|---|
| `gdesc`, not in the guide (199) | 4 | 36 |
| `gdesc`, in the guide (126) | 68 | 51 |
| `gname`, not in the guide | 81 | 103 |
| `gname`, in the guide | 103 | 90 |
| `name` / `desc`, without the guide (325) | 82 / 23 | 155 / 58 |

The cost is invention. Asked by description, it calls a function that does not exist in 28% of the
answers inside the guide (5% before) and 38% outside (10%): it learned to answer with a name more
firmly than it learned the names.

**Strength.** `llama-server` applies an adapter at any strength (`POST /lora-adapters`,
`[{"id": 0, "scale": 0.5}]`). Share of answers that play and use the function (0 and 1.0 with three
samples a function, 0.5 and 0.75 with one, `runs/probe/after-ud-scales/`):

| strength | 0 | 0.5 | 0.75 | 1.0 |
|---|---|---|---|---|
| `gdesc` in / not in the guide | 53% / 3% | 52% / 17% | 47% / 20% | 40% / 19% |
| `gname` in / not in the guide | 80% / 40% | 81% / 55% | 81% / 56% | 67% / 50% |
| invented names, `gdesc` in / not in | 5% / 10% | 16% / 30% | 22% / 31% | 28% / 38% |

**In a set** (`stream --effort none`, 40 ticks from the opening of `20261221-013150`, one session
each, so small differences mean nothing):

| `runs/stream/20261221-013150...` | `-from0-115607` untuned | `-from0-121804` strength 0.5 | `-from0` strength 1.0 |
|---|---|---|---|
| edits played | 38 | 38 | 4 |
| functions brought in | 37 | 32 | 4 |
| of them not in the guide | 0 | 2 (`juxBy`, `sub`) | 0 |
| edits that only add a call at the end of a layer | 0 | 27 | 4 |
| last program | 2,183 characters, 6 layers | 3,274, 4 layers | 1,145, 4 layers |
| steps too small to hear (`travel`, under the floor) | 3% | 32% | 25% |
| median distance of a step | 0.050 | 0.022 | 0.032 |
| distance from the opening to the end | 0.298 | 0.363 | 0.087 |

At full strength it asked for `.delaypan(...)` and its like from tick 5 to 40, told of the
rejection every time.

**Why: the edit rows teach one move.** All 428 keep one layer word for word and add a call at its
end; none touches a second layer, adds or removes one, shows earlier edits or a rejected one, and
all carry an instruction, which a set mostly has not. A higher rank would learn that better, not
something else. So step 4 is about the rows, not the rank.

### Function cards in the request: new functions without training, a third of them for nothing

`stream --cards 3` draws three function cards into every request, from about 180 that the
guide does not name and that have an example that plays; none returns before all were seen, and
none whose function the program already uses. The writer is the untuned model, 40 ticks each,
`--effort none`. "Rain" starts from the opening of `20261221-013150`, "techno" from `techno-1.js`.

| | rain, no cards | rain, cards | rain, cards, again | techno, no cards | techno, cards | techno, cards, again |
|---|---|---|---|---|---|---|
| `runs/stream/` | `...-from0-115607` | `...-from0-123647` | `...-from0-133540` | `qwen-techno1-plain` | `qwen-techno1-cards3` | `qwen-techno1-cards3-limit` |
| edits played | 38 | 40 | 38 | 37 | 40 | 40 |
| functions brought in | 37 | 86 | 68 | 48 | 96 | 83 |
| of them not in the guide | 0 | 49 | 42 | 0 | 50 | 40 |
| cards taken, of 120 shown | | 43 | 39 | | 47 | 37 |
| steps too small to hear | 3% | 8% | 34% | 11% | not measured | 34% |
| most events in a cycle | under 60 | 449 | 152 | 136 | 510 | 99 |
| versions with a layer that plays nothing | 0 of 39 | not counted | 31 of 39 | 0 of 38 | not counted | 6 of 41 |

- **It brings the functions in**: 40 to 50 from outside the guide in every session with cards, none in
  the two without. The adapter at half strength brought in 2.
- **About a third of the edits cannot be heard** in the two later sessions. In the rain session the
  six edits without any effect all left every event as it was: they decorated a layer that plays
  nothing. `stream` checks that the program plays, not that each layer does, and the writer is not
  told. Others change a value that nothing uses (`lpsync` without a depth, `hprelease` without an envelope).
- **Some cards multiply a pattern**: `grow("1:8")` took the techno program from 84 to 504 events a
  cycle, which this machine cannot play. Since then `stream` sends a program over 256 events a cycle
  (the reward's gate) back to the writer; the "again" sessions ran with that and never reached it.
- **The programs get heavier.** Five and six of the last versions of the two "again" sessions did not
  render in time while the machine was busy with other work, so their steps are missing from the 34%.
- Nobody has listened yet. For listening take the "again" sessions: the first two stutter where
  the events run away.

Next, before `--cards` becomes a default: a touched layer that plays nothing goes back to the
writer, as does an edit that leaves every event as it was (`digest`); then the same sessions again.

### Why a longer set got stuck, and a list of calls instead of code (22 Dec, evening)

Alex played `runs/stream/20261222-145620` at strength 0.5: good at first, then from step 48 nearly
every edit was refused. The guard allows 60 levels of nesting and a chain of calls spends two a call, so a
layer holds about 29 calls; the layer had 29, and this adapter adds. The error said "nested too
deeply". Now it names the chain, and the request warns from 20 calls on (`stream.LONG_CHAIN`).

Edits that play, one try for each of 12 programs of three sessions and five tries at the stuck step
(with the warning). "List": the answer is a list of calls (`fn` one of 629 documented names, `args`
as text), whose length the schema caps, so the server cannot write more:

| | code, as now | list, at most 28 | list, at most 12 |
|---|---|---|---|
| adapter at 0.5: 12 programs / stuck step | 10 / 0 of 5 | 7 / 5 of 5 | 11 / 5 of 5 |
| untuned: 12 programs / stuck step | 12 / 5 of 5 | 9 / 3 of 5 | 9 / 5 of 5 |

- The cap holds, and the writer fills it: with 12 allowed the median layer has 12. Nobody has
  listened to what cutting a layer of 28 calls to 12 does to the music.
- The list costs the untuned writer edits: most failures are brackets around `args`, which could be
  taken off. No answer in either form made up a name here, so that advantage is not shown.
- The untuned writer gets out of the stuck step in either form: a rejected edit should go to it
  (the server takes `"lora": [{"id": 0, "scale": 0}]` with a single request).
- For the next dataset: 39 of the 154 base programs have a layer of 20 calls or more, and the request
  now says not to add to it, while every edit row adds. Rows on those need another edit.

Two faults of the tools found on the way and mended: `stream --resume SESSION --from 0` went on
with the session itself instead of a copy, and an edit that was rejected and then repaired left no
trace (now `sent_back` in the log, counted by `probe used`). A third was in the engine: `/events`
refused programs whose events carry an exact fraction ("Do not know how to serialize a BigInt",
`env` and `pure` among them). 21 answers of the two probe runs above failed on that and play
now. Scored again, `gname` is 185 before and 196 after instead of 184 and 193, `name` 160 after
instead of 155, `desc` 59 instead of 58, and the rest is the same: no conclusion changes.

## Where things stand (21 Dec 2026; all verified by running unless it says otherwise)

- **What Qwen4 knows now**: 325 function cards, three answers each, no thinking, the guide of
  `stream` in front as in a set. Two runs: the file the adapter will be trained on
  (`runs/probe/before-ud.jsonl`, `UD-Q4_K_XL` through `llama-server`, the one to compare with),
  and the build in Ollama (`before-ollama-abliterated.jsonl`, `Q4_K_M`, abliterated).

  | asked | `UD-Q4_K_XL` | named in the guide (126) | not in the guide (199) | Ollama build |
  |---|---|---|---|---|
  | "write a pattern that uses `X`" (`gname`) | 184 of 325 | 103 | 81 | 176 |
  | the card's description, the name blanked (`gdesc`) | 72 of 325 | 68 | 4 | 77 |
  | by name, without the guide (`name`, one answer) | 82 of 325 | | | 70 |
  | by description, without the guide (`desc`, one answer) | 23 of 325 | | | 20 |

  Of the 325, the `UD-Q4_K_XL` calls 66 and recalls them from what they do, calls 118 and does
  not recall them, and cannot call 141 (70, 106 and 149 for the Ollama build).
- **Dataset**: `data/qa/`, built and checked. 2,210 rows of 297 functions: 1,914 to train on
  (883 `effect`, 603 `named`, 428 `edit` for 221 functions) and 296 held-out wordings. By the
  model's tokenizer a question-and-answer row is about 135 tokens and an edit row about 980; the
  longest is 1,361, and 181 edit rows are over 1,024. Of the 297 functions the probe had 125 as
  not called, 100 as called and not recalled, 72 as recalled.
- **Trainer**: `src/evercycle/train_qwen4.py` in `.venv-unsloth` (Python 3.11.12, torch
  2.14.1+cu126, Unsloth 2026.12.14, transformers 5.18.0, trl 1.20.0). Two trials on the real
  rows (`models/qwen4-trial/run.json` holds the second):

  | trial | rows that fit | step (4 rows) | first step | peak VRAM | peak RAM | held-out loss, 8 rows |
  |---|---|---|---|---|---|---|
  | 30 steps, `--max-seq 1024` | 1,733 of 1,914 | 4.2 s | 175 s | 20.2 GB | 38.6 GB | 2.83 to 1.91 |
  | 16 steps, `--max-seq 1536` (the default now) | 1,914 | 5.6 s | 125 s | 19.3 GB | 37.3 GB | 2.66 to 2.22 |

  At load 28 of the 40 layers are in RAM; Unsloth moves 18 of them into spare VRAM in the first
  steps. The adapter is 14.3M parameters and comes out as a 35 MB GGUF. The two losses "before"
  differ because the second trial renders the rows with thinking off (finding 9).
- **Serving**: `python -m evercycle.llamacpp serve [--lora FILE]` starts the `llama-server` that
  Ollama 0.40.21 ships (`/usr/local/lib/ollama/llama-server`, which knows Qwen4 and takes
  `--lora`) on the GGUF where it lies; `--writer llamacpp` in `probe` and `stream`.
  Checked on the file of the Ollama build (`Q4_K_M`): every layer on the GPU (21.8 GB), an
  answer of the probe in 0.3 to 0.7 s without thinking as through Ollama, the guide read from the
  prompt cache, the answer held to the JSON schema. The first request after a start takes about
  95 s. Two things the server does not say: without `GGML_BACKEND_PATH` it runs on the CPU
  (`llamacpp.command` sets it), and it thinks unless the request turns that off
  (`chat_template_kwargs: {"enable_thinking": false}`, 10 s against 0.4 s).
  Checked on `UD-Q4_K_XL` with the trial's adapter: the server lists it (`GET /lora-adapters`,
  scale 1) and answers as fast as without it.
- **Spent**: 0.75 USD on the questions (524 calls of `gpt-6.1-terra`: 297 for the questions at
  0.0018 USD, 227 for the orders at 0.0010; no errors), in the ledger as `qa` and `qa-orders`.
  The probe, the engine stages and the trial cost nothing.
- **Tests**: `.venv/bin/python -m pytest -q`, 122 pass (`test_probe.py`, `test_qa.py`,
  `test_llamacpp.py` are new).

## What the session found

1. **What Qwen4 writes in Strudel is what the guide shows it.** Of the 126 documented functions
   that the guide of `stream` names (`evolve.GUIDE`), it calls 103 correctly when asked by name;
   of the 199 it does not name, 81. Asked for what a function does, with the name left out, it
   comes up with 68 of the first and 4 of the second (4 in the other build as well). In every
   log of `stream` and `evolve` together the writers used 87 of the 606 documented functions.
2. **Without the guide it writes TidalCycles.** In the pilot (80 functions) 13 answers by name
   played and used the function; the rest were mostly Haskell syntax (`s"hc"`, `d1 $ s ...`).
   Thinking does not help: 2 of 20 with `low` and 2 of 20 without, on the same functions.
3. **Recall is the wider gap, not the call.** 118 functions are called correctly by name and not
   found from their description. A row that only shows the call would not close that: the
   question has to be the wish, and the answer has to bring the name.
4. **The documentation's own examples mostly play in our engine**: 402 of the 449 on the
   eligible cards, and 251 more that play were found on the website's pages for the same
   functions. 28 functions have none that does: 14 examples call `samples(...)`,
   which the guard refuses, and `xen`, `tune` and a few others are not in the build the engine
   runs. Those functions are left out.
5. **Qwen4-35B-A3B can be tuned on this machine.** It is a 35B mixture of experts (3B active)
   with a 20B table of n-grams and 2B more, 56.8B parameters in the repository. Unsloth trains a
   LoRA adapter on the GGUF itself and streams the layers that do not fit the GPU from RAM
   (https://unsloth.ai/docs/models/qwen4/train.md, read on 21 Dec: 8 GB of VRAM and 32 GB of RAM
   for `UD-Q4_K_XL` with adapters on attention; 44 GB with adapters on the experts too).
   Run here on 21 Dec: it trains at 5.6 s for a step of four rows with 19 GB of VRAM and 37 GB
   of RAM, and the loss on held-out wordings falls within the first steps.
6. **Ollama's own `llama-server` puts an adapter on a GGUF without a copy.** `ollama create` with
   `ADAPTER` wants the base in Ollama's store, which for the file the adapter was trained on is
   36 GB more on a disk that had 26 GB left once that file and the second environment were on it.
7. **A cheap model writes usable questions.** `gpt-6.1-terra` at low effort, one call a card
   (about 430 tokens in, 260 out, 9 s, 0.002 USD): four questions that describe the wish and two
   that name the function. Of the first 276 wish-questions one named its function.
8. **An order has to be written for the call it asks for.** Written from the card alone, the
   orders of the edit rows named particulars the edit did not have ("set the band-pass to
   500 Hz" above an edit that sweeps 1,000 to 8,000): a row like that teaches the writer to pass
   over what it is told. They are now written in a second call that is shown the call
   (`.transpose("<0 -2 5 3>".slow(2))` gives "cycle through unchanged, down two, up five and
   up three semitones, every two cycles").
9. **The chat template of Qwen4 would have taught the model not to think.** Rendered as
   Unsloth's notebook does it, a row begins "Reasoning effort is set to high." and the answer
   follows an empty `<think></think>`. Rendered with `enable_thinking=False` it begins "Reasoning
   effort is set to off.", which is exactly what the server builds for `--effort none`. The
   trainer renders the rows that way: the adapter learns the mode the writer is asked in, and
   the thinking mode is left alone.
10. **Two things stood in the way of the trial and are settled.** Python 3.11.7 (Anaconda's)
    fails in Triton's threaded kernel compile with "AST constructor recursion depth mismatch":
    `.venv-unsloth` is on uv's 3.11.12. And Unsloth writes `unsloth_compiled_cache/` into the
    folder it is started from (gitignored).
11. **The probe's totals hold from run to run; its single functions do not.** The two runs
    above are the same model in two builds, and nothing was taught between them: the totals are
    184 and 176, 72 and 77, yet `report` lists 34 functions gained and 26 lost by name, 9 and 14
    by description. With three answers a function near the middle falls either way. So after
    the fine-tune read the totals and the 4 of 199, and take a list of gained functions
    seriously only where it is far longer than these.

## Decisions (Alex, 21 Dec)

1. **No Claude model writes text of the dataset**, questions included, nor does this assistant.
   Anthropic's usage policy (https://www.anthropic.com/legal/aup, effective 8 Dec 2026) does not
   allow outputs to be used to train a model without authorisation. The session that built the
   dataset went one step further on its own and left out the Strudel-Synth corpus (Claude Opus
   4.6 outputs that a third party published) and the seeds (written in earlier sessions with
   this assistant): whether the policy reaches those is not settled, and it is Alex's call to
   bring them in.
2. **The questions come from the OpenAI API**, from a cheap and fast model: `gpt-6.1-terra`
   (1 USD in, 5 USD out a million tokens; `gpt-6-luna` is ten times cheaper and is in
   `judge.PRICES` too). Through `judge.Judge.ask`, in the ledger. docs/data.md says what OpenAI's
   terms have to be checked for.
3. **The method is the one of Alex's earlier fine-tunes**: a right answer, several questions for
   it written by a model, question and answer as the training pair. The answer is the solution
   of the documentation.
4. **The model is Qwen4-35B-A3B**, the `UD-Q4_K_XL` GGUF of `unsloth/Qwen4-35B-A3B-GGUF`
   (commit `3260a77`, 36.2 GB in `models/hf/`). On the 4090 first, with layers in RAM where they
   do not fit; a rented card when that is not enough. The smaller models of the list in the
   session (Qwen3.5-9B, gemma-4-12B) are the fallback, not the plan.
5. **Ollama may be stopped** while the GPU trains.

## The dataset

Built by `evercycle.qa` in five stages, each of which can be run again; everything is in
`data/qa/` (gitignored).

| stage | what it does | who writes | file |
|---|---|---|---|
| `answers` | every example of every eligible card, and up to three of the website's pages that use the function, through the engine | the Strudel authors | `answers.jsonl` |
| `edits` | the call of such an example (`.lpf("<4000 2000>")`) added to one layer of a small program; kept when the program still plays and no longer plays the same events (`digest`) | the call: the docs; the program: two layers of a version that `evolve` or `stream` kept | `bases.jsonl`, `edits.jsonl` |
| `questions` | for each function 4 questions for the wish and 2 that name it, from its card | `gpt-6.1-terra` | `questions.jsonl` |
| `orders` | for each function that has an edit, 2 orders with `{part}` and 1 log note, written for the very call the edit adds | `gpt-6.1-terra` | `orders.jsonl` |
| `build` | rows, tables, the two files the trainer reads | nobody | `cards`, `answers`, `edits`, `questions`, `rows` as `.parquet`; `train.jsonl`, `val.jsonl` |

A card is eligible when it has an example and a description and is not tagged `external_io`,
`internals`, `midi`, `visualization` or `superdirt`: 325 of 606.

Three kinds of row, all as two chat messages with no system message:

- **effect**: a question that describes the wish and does not name the function. The answer is
  the card: `` `name` (also synonyms): description``, its parameters, one example in a code block.
- **named**: a question that names the function; the same answer. A wish-question that turned
  out to name the function or a synonym is moved here.
- **edit**: the request of `stream` word for word (`Stream._request`: the numbered program, its
  size, the style, the instruction, "Write 1 edit ...") with one of the orders as the
  instruction and the layer's own name for `{part}`. The answer is the edit in the JSON that
  `stream` reads. This is the row that puts the function where the writer will need it: in a
  set nobody asks a question. The guide is not in these rows (it alone is 2,100 tokens); the
  programs are two layers and at most 1,000 characters, which makes a row about 980 tokens.

The answers of a function go round its examples, so three questions do not share one string.
**Held out** is one wish-question of every function (`val.jsonl`), not functions: a function
left out of training would simply stay unknown. Rows carry the probe's result for their
function (`probe_gname`, `probe_gdesc`), so a later mix can weight what was not known; the first
run trains on every function, known or not, because without the guide nearly all are unknown.

Not in it: the bench (`data/bench`), the corpus and the seeds (decision 1), Astra's own edits
as targets (they are for the taste work of kickoff.md).

## Does a LoRA teach facts, or only manners?

Facts too. An adapter changes the weights (a low-rank addition to the matrices it is put on),
and a model's knowledge is in its weights, so it can store new associations: this wish, that
name, these arguments. No new words are needed: `euclidRot` is made of tokens the model has, and
the vocabulary is not touched. What limits it:

- **Capacity and place.** Rank 16 on attention and the gated delta net is about 14M parameters.
  Facts are believed to sit mostly in the feed-forward layers, which here are the experts, and
  those stay frozen on a 24 GB card. If recall does not move, the rank goes up first, then the
  experts on a rented card (step 4).
- **A fact comes back the way it went in.** Learned as the answer to a question, it is recalled
  when asked; in a set nobody asks. Hence several wordings for one answer, and the edit rows.
- **It can push out what was there.** Hence the probe counts the functions lost as well as the
  functions gained, and `stream` is run before the adapter is used for anything.

Whether it worked is measured, not assumed: step 2.

## Plan

### 1. Train (done; GPU, about 35 min with loading; nothing else on the GPU)

```
.venv-unsloth/bin/python src/evercycle/train_qwen4.py --data data/qa/train.jsonl --val data/qa/val.jsonl \
    --out models/qwen4-strudel --epochs 3
```

`--epochs 3 --rank 16 --lr 2e-4`, batch 1 with 4 steps
accumulated, rows up to 1,536 tokens (every row fits: the longest is 1,361), thinking off in the
rows, the loss on the answers only (`train_on_responses_only`). It writes `models/qwen4-strudel/adapter/` (PEFT),
`gguf/` (the adapter for llama.cpp) and `run.json` (loss, seconds a step, memory); a checkpoint
after every epoch. Watch the held-out loss: it is measured on 40 rows before and after.
`models/qwen4-trial/` is the trial's adapter (64 rows seen): it is there to show that the path
works end to end, not to be used.

### 2. Before and after, on the same file (done; free, about 35 minutes)

```
.venv/bin/python -m evercycle.llamacpp serve --lora models/qwen4-strudel/gguf/Qwen4-35B-A3B-GGUF-lora-q8_0.gguf   # terminal 1
.venv/bin/python -m evercycle.probe run --writer llamacpp --name after-ud --samples 3 --arms gname,gdesc        # terminal 2
.venv/bin/python -m evercycle.probe run --writer llamacpp --name after-ud --samples 1 --arms name,desc
.venv/bin/python -m evercycle.probe report runs/probe/before-ud.jsonl runs/probe/after-ud.jsonl
```

"Before" is done: `runs/probe/before-ud.jsonl` is the same file without an adapter, asked the
same way on 22 Dec at 00:20 (0.73 s an answer). What to look for, against finding 11:

- `gdesc` outside the guide: 4 of 199. This is the number the dataset was built to move.
- `gdesc` in all: 72 of 325. `gname`: 184 of 325, and it should not fall.
- `name` and `desc` without the guide (82 and 23): if the adapter taught the syntax, these rise
  a long way, and the guide could be shortened later.

The probe's pass is an upper bound: it shows that the call plays, not that it is the sensible
call. Read twenty answers of `after-ud.jsonl` before believing a number.

### 3. Does it reach the music? (done but for the listening; free)

`stream --writer llamacpp --effort none --resume runs/stream/SESSION --from 0` for the tuned and
the untuned writer: the same opening and direction, each in a new folder, 40 ticks each. Then
`python -m evercycle.probe used runs/stream/A runs/stream/B`: the documented functions each
session brought in, and the share of edits the engine rejected. Then listen to both.

### 4. Decide

- Recall up, nothing lost, more functions in the set: use it (`--writer llamacpp`), and write
  the result into docs/eval.md.
- Recall barely moved: `--rank 64`, same data; then `--experts` on a rented card with 48 GB or
  more (44 GB at 1,024 tokens by Unsloth's table; a 48 GB card was 0.3 to 1.1 USD an hour and
  an A100 with 80 GB about 1.4 in September's prices), the adapter comes home as a file.
- Known in the probe and absent from the set: more edit rows (several programs for one
  function, programs of four layers at `--max-seq 2048`), or the cheap alternative that needs no
  training: three function cards drawn into the request of every tick. The tuned writer should
  beat that, so measure it.

## Open questions

- **`UD-Q4_K_XL` is larger than the build in Ollama** (24.7 GB without the n-gram table against
  21.6): the server puts what fits on the GPU by itself (23.1 GB) and the rest in RAM. Measured:
  82 tokens a second against about 120, an answer of the probe in 0.4 to 1.2 s against 0.3 to
  0.7. Enough to play; if an edit comes too late for its tick, `UD-Q4_K_S` or `UD-IQ4_XS` (34.2
  and 32.0 GB) fit whole, at the price of another download and another training run, because the
  adapter belongs to the file it was trained on.
- **Thinking.** The rows are rendered with thinking off (finding 9), and `--effort none` is how
  the probe asks. `stream` thinks at `low` unless told otherwise: try the tuned writer at both,
  and expect what it learned to show less where it thinks.
- **OpenAI's terms** on outputs as training data (docs/data.md): the questions and the base
  programs of the edit rows are OpenAI outputs.
- **The 28 functions without an example that plays**, among them `chop`, `slice`, `splice`,
  `fit`, `loopAt`, `scrub`: sample slicing, which a breakbeat set wants. Their examples load
  samples with `samples(...)`; rewriting them onto the packs the engine has would bring them in.
- **Disk.** 26 GB are free on the NVMe with the GGUF (36 GB) and the second environment (7 GB)
  on it. `~/.cache/uv` holds about 40 GB; `uv cache prune` gives back what no environment uses.
- **RAM.** Training peaks at 37 GB of 46. The first trial of the evening died of nothing but
  the old Python, but a second large program beside the trainer would end it.
