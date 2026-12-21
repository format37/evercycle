# Quickstart

Every command runs from the project folder with the project's Python, `.venv/bin/python` (a plain `python` is Anaconda's and has no `evercycle`). Commands that call
Astra (the OpenAI API) cost money and need `OPENAI_KEY` in `.env`. Add `--dry-run` to see the cost
first. `py -m evercycle.judge usage` shows what was spent. `stream` can also be written by a local
model through Ollama, at no cost (below).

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
  layers. Style, instruction, energy, change and updates can also be set from the player page.
- Ctrl-C stops. The whole session is kept in `runs/stream/<time>/`: `state-NN.js` (every
  version), `final.js`, and `steps.jsonl` (each edit with its note, time and settings).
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
