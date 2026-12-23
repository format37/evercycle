# Quickstart

Every command runs from the project folder with the project's Python, `.venv/bin/python` (a plain `python` is Anaconda's and has no `evercycle`). Commands that call
Astra (the OpenAI API) cost money and need `OPENAI_KEY` in `.env`. Add `--dry-run` to see the cost
first. `py -m evercycle.judge usage` shows what was spent. `stream` can also be written by a local
model through Ollama, or by our fine-tuned one, at no cost (below).

## Setup (once)

```
cd engine && npm install && node build.mjs && npm test && cd ..
.venv/bin/python -m pytest -q
```

## Listen while Astra writes (`stream`, paid)

```
.venv/bin/python -m evercycle.stream --style techno            # then open http://127.0.0.1:8770/player.html, press Start audio
.venv/bin/python -m evercycle.stream --style ambient --instruction "bladerunner rain" --energy 0.3 --change 0.3 --updates 0.2
.venv/bin/python -m evercycle.stream --dry-run --updates 0.25 --bars 16      # what an hour costs (about 0.5 USD here)
```

- A tick is `--bars 8`. **Updates** (0..1) is the share of ticks that end in an edit: 1 every tick,
  0.25 every fourth. **Change** is how large an edit is: 0 one number, 0.5 one layer, 1 half the
  layers. Style, instruction, energy, change, updates and complexity can also be set from the
  player page.
- **Complexity** (`--complexity 5..25`, no limit until it is set) is the most calls one layer may
  chain. An edit is held to it in the layers it touches; a layer that is over it already gets
  shorter from edit to edit, not all at once. A set without it fills its layers up to the 29 calls
  the engine takes, and then nearly every edit of that layer is refused.
- Ctrl-C stops. The whole session is kept in `runs/stream/<time>/`: `state-NN.js` (every
  version), `final.js`, and `steps.jsonl` (each edit with its note, time and settings).
- An edit nobody would hear (a layer it touched plays nothing, or no event changed) is refused and
  written again. `--no-audible` leaves that check out. With Astra as the writer such a second try is
  one more paid call.
- `--seed-file FILE.js` starts from a program of your own. `--steps N` stops after N ticks.
- A program holds 6 layers and 3,500 characters, and a long session sits at that limit. Every
  request tells the writer how full the program is, so there it swaps a layer for another
  instead of adding one. An edit that still leaves more than 4,000 characters or a seventh layer
  is written again ("too large, asking for the edit again"); the limit is not worth raising, a
  larger one fills up the same way a few edits later.

## Play a saved session again, or go on with it

```
.venv/bin/python -m evercycle.stream --replay runs/stream/20261221-013150             # as it was played (no cost)
.venv/bin/python -m evercycle.stream --replay runs/stream/20261221-013150 --from 16   # from version 16
.venv/bin/python -m evercycle.stream --replay runs/stream/20261221-013150 --bars 8 --speed 1   # one version every 8 bars
.venv/bin/python -m evercycle.stream --resume runs/stream/20261221-013150             # Astra goes on from the last version (paid)
.venv/bin/python -m evercycle.stream --resume runs/stream/20261221-013150 --from 16   # ... from version 16, in a new folder
```

`--resume` keeps the session's style, instruction and settings and tells Astra the edits so far.
With `--from N` it copies versions 0..N to `runs/stream/<session>-fromN/` and goes on there; the
original stays as it is.

## The same with a local model (`stream --writer ollama:MODEL`, free)

```
.venv/bin/python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --style techno
.venv/bin/python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --style ambient --instruction "bladerunner rain" --effort none
.venv/bin/python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --style techno --cards 3    # three function cards the guide leaves out, in every request
.venv/bin/python -m evercycle.stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated --dry-run    # is the model there, does a request fit
.venv/bin/python -m evercycle.stream --resume runs/stream/NAME                                         # a session the local model wrote goes on with it
.venv/bin/python -m evercycle.stream --resume runs/stream/20261221-013150 --from 16 --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated   # an Astra session from version 16, locally, in a new folder
```

- `--writer ollama:MODEL` puts a model that Ollama serves on this machine (`ollama list`) in
  Astra's place: no key, no cost, and nothing leaves the machine. The player, the controls,
  `--replay`, `--from` and `cylinder` work as with Astra.
- `--resume` goes on with the writer the session had last, so a local session stays local
  without `--writer`. To change hands, name the other: `--writer ollama:MODEL` on an Astra
  session, `--writer astra` on a local one (paid again). Without `--from` the edits go on in the
  session's own folder; with `--from N` the session stays as it is.
- `--effort` is how much the model thinks before it answers. `low` (when left out): an opening
  in 20 to 30 s, an edit in 7 to 16 s, about one tick of 8 bars, and nearly every edit plays.
  `--effort none`: an edit in 1 to 2 s and an opening in 4 to 12 s, but it makes up a sound or a
  function about one edit in five; the engine rejects those and the model repairs them (twice
  for an edit, six times for an opening, then the music plays on unchanged).
- Context: leave it alone. A request is 4,000 to 5,500 tokens however long the session is, so
  the model is loaded at 16,384 tokens, where Qwen4 35B fits the 4090 whole (21 GB). At 32,768 a
  third of it moves to the CPU and every call takes about twice as long. The
  `qwen4-abliterated:64k` and larger copies are not needed: `--ctx N` sets the size in the call
  (`--effort high` and above take 32,768 by themselves).
- A Claude Code session on the same model with another context (`claude-qwen` has 32k) makes
  Ollama reload it at every change of hands, 10 to 30 s each: stop one of them, or give `stream`
  `--ctx 32768`. The model stays in GPU memory for 10 minutes after the last call; `ollama stop
  orcarouter/Qwen4-35B-A3B-abliterated` frees it at once, for a GPU job.
- Nothing hears what is played here either, and Qwen has not been compared with Astra by ear.

## The same with the fine-tuned model (`stream --writer llamacpp`, free)

`models/qwen4-strudel/` is Qwen4-35B-A3B with an adapter that was trained on the Strudel
documentation on 22 Dec 2026. It is a trial: it knows more functions than the model without it and
does not write better sets yet (docs/kickoff-finetune.md, Results). Run it at half strength.

**1. Start the model** (terminal 1; it needs 23 GB of the 4090, so free the GPU first):

```
ollama stop orcarouter/Qwen4-35B-A3B-abliterated      # only if `ollama ps` lists it
.venv/bin/python -m evercycle.llamacpp serve --lora models/qwen4-strudel/gguf/Qwen4-35B-A3B-GGUF-lora-q8_0.gguf --strength 0.5
```

It is ready after 10 s to 2 minutes, when `curl http://127.0.0.1:8090/health` says `ok`.
`curl http://127.0.0.1:8090/lora-adapters` shows the adapter and `"scale":0.5`. Ctrl-C stops it
and frees the GPU.

**2. Generate** (terminal 2), then open http://127.0.0.1:8770/player.html and press Start audio:

```
.venv/bin/python -m evercycle.stream --writer llamacpp --effort none --style techno                                  # a new set
.venv/bin/python -m evercycle.stream --writer llamacpp --effort none --style ambient --instruction "bladerunner rain"
.venv/bin/python -m evercycle.stream --writer llamacpp --effort none --style techno --seed-file examples/seeds/techno-1.js   # from a program of yours
.venv/bin/python -m evercycle.stream --resume runs/stream/NAME --effort none                                         # go on with a set it wrote
```

- `--effort none` belongs to every line: the adapter was trained with thinking off, and `stream`
  thinks at `low` when the option is left out. It has not been tried with thinking.
- `--strength 0.5`: at full strength (without the option) it makes up functions and gets stuck; 4 of
  40 edits played, against 38 at half strength. 0 is the model without the adapter.
- An edit takes 2 to 5 s, 10 to 20 s when it is refused. A refused edit is written again by the
  untuned model (the server leaves the adapter out for that one request), which mends what the
  adapter cannot; `steps.jsonl` has every try with its code, the reason and who wrote it (`tries`).
- `--complexity 12` to `20` keeps a set from getting stuck.
- It tends to stay on one layer and to add one call after another to it. The style, instruction and
  change controls of the player reach it before every edit: ask for another layer there.
- `--steps 20` stops after 20 ticks. Sets are kept in `runs/stream/`; `--replay`, `--from` and
  `cylinder` work as with every writer.
- The adapter (35 MB) works only on the very file it was trained on, the `UD-Q4_K_XL` GGUF in
  `models/hf/` (36 GB; how to download it is in the last section). `serve` finds that file by itself.

**Ask it about a function** (the server of step 1 is enough):

```
curl -s http://127.0.0.1:8090/v1/chat/completions -H 'Content-Type: application/json' -d '{
  "messages": [{"role": "user", "content": "How can I make a filter open and close by itself on every note?"}],
  "chat_template_kwargs": {"enable_thinking": false}, "max_tokens": 400}' \
  | .venv/bin/python -c 'import json,sys; print(json.load(sys.stdin)["choices"][0]["message"]["content"])'
```

It answers in the form of the documentation and can be wrong in it: to this question it named
`lfo`, which exists, with parameters that do not. The real cards are in `data/docs/strudel/functions/`.

## Export: one Strudel program (a music box cylinder) and a WAV

```
.venv/bin/python -m evercycle.cylinder runs/stream/20261221-013150                    # -> cylinder.js in the run folder
.venv/bin/python -m evercycle.cylinder runs/stream/20261221-013150 --from 16 --to 30 --wav   # -> cylinder-16-30.js and .wav
.venv/bin/python -m evercycle.cylinder runs/stream/20261221-013150 --bars 16 --out rain.js   # each version 16 cycles
```

`cylinder.js` is the whole session as one program: every version is a section of `arrange(...)`,
as long as it played and from the cycle it was at, so it plays exactly the events the session
played. Open https://strudel.cc, select all in the editor, paste, press play (Ctrl+Enter). It loads
the GitHub sample packs the session used, then plays the session once and repeats it.
`--wav` renders every version with the engine and joins them (about 1.7 times as long as the
music lasts; reverb tails over an edit are cut).

## Astra writes, listens and chooses (`evolve`, paid)

```
.venv/bin/python -m evercycle.evolve run --style techno --iterations 4 --live      # four candidates a step, the best kept
.venv/bin/python -m evercycle.evolve batch --n 10 --iterations 3 --name NAME --dry-run   # then without --dry-run
.venv/bin/python -m evercycle.evolve report runs/evolve/NAME                       # index.html with every clip
```

Also `--updates` (a step not due a change keeps only a candidate judged better or the same),
`--change`, `--energy`, `--instruction`, `--seed-file`. `stream` and `cylinder` read its run
folders too (`runs/evolve/NAME/01-techno`).

## The local editor (`jam`, free; GPU for a model)

```
.venv/bin/evercycle jam --style techno                               # rule-based editor
CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0 .venv/bin/evercycle jam --editor diffcoder:models/diffcoder-sft --style techno --critics --live
.venv/bin/evercycle jam --fast --steps 50                            # rollouts, no waiting
.venv/bin/evercycle reel runs/NAME                                   # a few states into one WAV
```

`--change`, `--focus`, `--updates`, `--temperature`, `--live` as in docs/design.md. `npm run serve`
in `engine/` serves the player at http://127.0.0.1:8765/player.html for it.

## One program

```
.venv/bin/evercycle check FILE.js       # does it pass the guard and evaluate
.venv/bin/evercycle score FILE.js       # gates and reward terms
.venv/bin/evercycle split FILE.js       # how it splits into layers
```

## Judging (paid)

```
.venv/bin/python -m evercycle.judge rate CLIP.wav --style techno
.venv/bin/python -m evercycle.judge compare A.wav B.wav
.venv/bin/python -m evercycle.judge runs runs/evolve/NAME --pairs steps --dry-run   # either loop's logs
.venv/bin/python -m evercycle.judge usage
.venv/bin/python -m evercycle.travel runs/evolve/NAME --logged       # how far a session moved (either loop)
```

## Data and training

```
.venv/bin/python -m evercycle.refdocs build data/docs/strudel-src --doc-json data/docs/doc.json   # Strudel docs for RAG (data/docs/strudel/)
.venv/bin/python -m evercycle.ingest runs/evolve/NAME --out data/edits/NAME.jsonl --min-moved 0.005
.venv/bin/python -m evercycle.ranked RUNS... --out FILE.jsonl   # rollouts -> training examples
.venv/bin/python -m evercycle.bakeoff generate --model X && .venv/bin/python -m evercycle.bakeoff score --model X && .venv/bin/python -m evercycle.bakeoff report
.venv/bin/python -m evercycle.sessions normalise|check|audition DIR --prelude FILE --packs DIR...
```

Training runs (`train_bd.py`, `train.py`) and calibration (`calibrate.py`) are in CLAUDE.md.

## Teach the local writer the documented functions (docs/kickoff-finetune.md)

```
.venv/bin/python -m evercycle.probe run --writer ollama:MODEL --name before      # what a writer knows of the docs (free, about 20 minutes)
.venv/bin/python -m evercycle.probe report runs/probe/before.jsonl runs/probe/after.jsonl
.venv/bin/python -m evercycle.qa answers && .venv/bin/python -m evercycle.qa edits   # answers that play (engine only)
.venv/bin/python -m evercycle.qa questions --dry-run                              # the questions, by a cheap model of the paid API
.venv/bin/python -m evercycle.qa build --probe runs/probe/before.jsonl            # data/qa/*.parquet, train.jsonl, val.jsonl
ollama stop MODEL                                                                 # the GPU must be free
.venv-unsloth/bin/python src/evercycle/train_qwen4.py --data data/qa/train.jsonl --val data/qa/val.jsonl --out models/qwen4-strudel
.venv/bin/python -m evercycle.llamacpp serve --lora models/qwen4-strudel/gguf/NAME.gguf --strength 0.5   # the GGUF with the adapter on it, port 8090
.venv/bin/python -m evercycle.probe run --writer llamacpp --name after
.venv/bin/python -m evercycle.stream --writer llamacpp --effort none --style techno
```

The second dataset and adapter (docs/kickoff-finetune-2.md), all free:

```
.venv/bin/python -m evercycle.llamacpp serve --ctx 11264 --margin 256             # the untuned model; --margin only without an adapter
.venv/bin/python -m evercycle.harvest briefs --name NAME --n 40                   # styles, moods and instructions, by the model
.venv/bin/python -m evercycle.harvest write --name NAME --workers 2               # it plays the sessions, about three hours; goes on where it stopped
.venv/bin/python -m evercycle.harvest measure --name NAME --workers 2 --watch     # beside it: how far each edit moves the sound
.venv/bin/python -m evercycle.qa2 notes --harvest NAME && .venv/bin/python -m evercycle.qa2 follows --harvest NAME
.venv/bin/python -m evercycle.qa2 build --harvest NAME --held-out SESSION,SESSION --max-seq 2560   # data/qa2/train.jsonl, val.jsonl
.venv/bin/python -m evercycle.qa2 show --kinds edits,recovery --n 20              # read them before training
.venv-unsloth/bin/python src/evercycle/train_qwen4.py --data data/qa2/train.jsonl --val data/qa2/val.jsonl --out models/evercycle-qwen4-v2 --epochs 3 --max-seq 2560
.venv/bin/python -m evercycle.llamacpp serve --lora models/evercycle-qwen4-v2/gguf/Qwen4-35B-A3B-GGUF-lora-q8_0.gguf   # full strength
.venv/bin/python -m evercycle.stream --writer llamacpp --effort none --format calls --guide none --complexity 15 --style techno
.venv/bin/python -m evercycle.blind make NAME RUN RUN RUN                         # sessions to listen to without knowing who wrote them
```

`.venv-unsloth` is a second environment (Unsloth needs a newer transformers than the editors of
`models/`): `uv venv --python 3.11.12 .venv-unsloth` (not Anaconda's 3.11.7: Triton's kernel
compile fails on it), then `uv pip install --python .venv-unsloth/bin/python --torch-backend cu126
unsloth unsloth_zoo "transformers>=5.18" "gguf>=0.17.0" tiktoken trl datasets pyarrow`. The GGUF
is in `models/hf/` (`HF_HUB_CACHE=models/hf hf download unsloth/Qwen4-35B-A3B-GGUF --include
"UD-Q4_K_XL/*"`, 36 GB). Training takes 19 GB of VRAM and 37 GB of RAM, about 40 min for
three epochs of `data/qa`.
