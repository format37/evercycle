# evercycle

Endless electronic music without an audio model. A masked-diffusion language model keeps
rewriting one block at a time of a live [Strudel](https://strudel.cc) program; each proposed edit is
validated, rendered offline, scored, and swapped in on a bar line.

Status (20 Dec 2026): the loop runs with a fine-tuned diffusion model making every edit. The editor
is Stable-DiffCoder-8B-Base with a LoRA adapter trained on Strudel-Synth, or the small
open-dcoder-0.5B for fast experiments; a rule-based editor is the baseline. What was measured:
[docs/bakeoff.md](docs/bakeoff.md), [docs/eval.md](docs/eval.md). What is next: [docs/kickoff.md](docs/kickoff.md).
Design: [docs/design.md](docs/design.md). Research: [docs/research.md](docs/research.md).

## Quick start

```bash
cd engine && npm install && node build.mjs && cd ..
uv venv --python 3.11 && uv pip install --python .venv/bin/python -e ".[dev]"
.venv/bin/evercycle jam            # rule-based editor; open http://127.0.0.1:8765/player.html and press Start audio
```

Needs Node 22+, Chrome or Chromium, Python 3.11+. The first run fetches Strudel's default samples
through a local caching proxy into `data/cache/`, and the sample maps of eight public packs
(`engine/src/packs.mjs`: the full Dirt-Samples, breaks, drum hits, pads); their audio is fetched
when a program first plays it. `EC_PUBLIC_PACKS=none` leaves the packs out.

With the model (a GPU with 24 GB for the 8B editor, 6 GB for the small one):

```bash
uv pip install --python .venv/bin/python -e ".[gpu]"
uv pip install --python .venv/bin/python --no-deps audiobox_aesthetics==0.0.4
export CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0
.venv/bin/evercycle jam --editor diffcoder:models/diffcoder-sft --style techno --critics
.venv/bin/evercycle jam --editor dcoder:models/dcoder-sft --style "drum and bass"
```

`--style` takes techno, electro, "drum and bass", kraftwerk, "hard industrial techno", ambient, lo-fi
or synthwave (each has seed programs in `examples/seeds/`), or any text. The Good and Bad buttons in the player append to
`runs/feedback.jsonl`.

Other commands:

```bash
.venv/bin/evercycle score examples/seeds/techno-1.js      # gates, reward terms, measurements
.venv/bin/evercycle jam --fast --steps 200 --name r1      # rollouts, logged to runs/r1/steps.jsonl
.venv/bin/evercycle corpus && .venv/bin/evercycle bench   # check the corpus, build the held-out bench
.venv/bin/python -m evercycle.train_bd --out models/diffcoder-sft --hours 1.25    # LoRA fine-tune
.venv/bin/python -m evercycle.bakeoff generate --model diffcoder:models/diffcoder-sft --repair
.venv/bin/python -m evercycle.bakeoff score --model diffcoder && .venv/bin/python -m evercycle.bakeoff report
.venv/bin/python -m evercycle.evalrun sessions --editor rule --name eval-rule
.venv/bin/python -m evercycle.judge compare a.wav b.wav --dry-run   # GPT-6.3 Astra as a listening judge; OPENAI_KEY in .env
.venv/bin/python -m evercycle.evolve run --style trance --iterations 4 --dry-run   # Astra writes, edits and chooses
.venv/bin/python -m evercycle.evolve run --style techno --live      # the same, steered from the player's controls
node engine/src/cli.mjs render song.js --cycles 8 --out song.wav
```

## Licence

AGPL-3.0-or-later, as required by linking Strudel. Not affiliated with the Strudel project.
