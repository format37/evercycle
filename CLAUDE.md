# evercycle

Endless electronic music: a diffusion language model keeps editing a live Strudel program.
Read `docs/kickoff.md` for the current plan, `docs/design.md` for architecture and the reward,
`docs/research.md` for sources.

## Layout
- `engine/` Node 22+. Headless Strudel runtime: `src/guard.mjs` (static gate), `src/engine.mjs`
  (Chrome page pool), `src/server.mjs` (HTTP + websocket, loopback only), `src/page/` (browser code),
  `src/packs.mjs` (public sample packs, each pinned to a commit), `src/static.mjs` (static files and
  the caching sample proxy), `src/batch.mjs`, `src/cli.mjs`.
- `src/evercycle/` Python 3.11.
  - Core (numpy only): `engine.py` client, `blocks.py`, `features.py`, `audio.py`, `reward.py`
    (+ `calibration.json`), `propose.py`, `loop.py`, `cli.py`.
  - Data: `data.py` (normalise, check, tag, split, bench), `examples.py` (training holes),
    `ranked.py` (rollouts -> training examples), `calibrate.py`.
  - Listening judge (a paid API; offline, never in the per-step reward): `judge.py`, GPT-6.3 Astra rates a
    clip or compares two and answers as JSON. It judges iterations in place of a listener or beside one
    (docs/kickoff.md, decision 10). Needs `OPENAI_KEY` in `.env` and pyloudnorm.
  - Astra loop (the same paid API): `evolve.py`, Astra writes a program, writes four edits of it,
    hears them rendered and the best is kept; repeat. Its examples and logs are in `runs/evolve/`.
  - GPU: `models/` (one adapter per model: `diffcoder.py`, `mdm.py`, `dreamon.py`, `fim5m.py`),
    `train_bd.py` (Stable-DiffCoder LoRA), `train.py` (open-dcoder), `critics.py`, `bakeoff.py`,
    `evalrun.py`.
- `examples/seeds/` one starting program per target style. `docs/bakeoff.md`, `docs/eval.md` results.
  `docs/session-format-prompt.md` the JSON format of sessions collected from artists, and the
  prompt that asks an external agent for it. Switch Angel's function library and sample packs are
  cloned in `/home/alex/projects/switchangel/`.
- `data/`, `runs/`, `models/` are gitignored. `data/cache/` holds fetched samples;
  `data/strudel-synth/` the raw corpus; `data/corpus/programs.jsonl` the checked one;
  `data/bench/infill.jsonl` the held-out bench. Hugging Face weights live in `$HF_HOME` on the HDD.

## Commands
- Engine: `cd engine && npm install && node build.mjs && npm test`; serve with `npm run serve`
  (port 8765, player at `/player.html`). Rebuild after editing `src/page/entry.mjs`.
- Python: `.venv/bin/python -m pytest -q`; `.venv/bin/evercycle jam` (add `--fast --steps N` for rollouts,
  `--editor diffcoder:models/diffcoder-sft --style techno --critics` for the model editor).
- GPU jobs: prefix with `CUDA_DEVICE_ORDER=PCI_BUS_ID CUDA_VISIBLE_DEVICES=0` (the 4090; the two 1080 Ti
  are not supported by this torch build). One 8B job at a time: it needs 16-20 GB.
- Bench a model: `python -m evercycle.bakeoff generate --model X`, then `score --model X`, then `report`.
- Collected sessions: `python -m evercycle.sessions normalise|check|audition DIR --prelude FILE --packs DIR...`
  (docs/session-format-prompt.md). The engine takes an artist's function library and local sample
  folders through `EC_PRELUDE` and `EC_PACKS`; they are page code chosen by whoever starts the
  engine and do not go through the guard.
- Astra loop: `python -m evercycle.evolve run --style techno --iterations 4` (one example; `--live`
  takes style, instruction, change and energy from the controls of the player page before every
  step), `batch --n 10 --iterations 3 --name NAME` (ten briefs, `--briefs FILE` for others),
  `report DIR` (rebuilds `index.html` and `README.md` of a batch), `--only ambient,lo-fi` for the
  briefs of some styles. `--dry-run` first. It starts its own engine on port 8770. About 0.33 USD an
  example of three steps; every candidate's clip is kept, about 50 MB an example.
- Styles: `critics.STYLE_PROMPTS` (the reward's style term), `evolve.STYLES` (the Astra loop) and
  `examples/seeds/<style>-N.js` (the jam loop); a new style goes into all three. `critics.BEATLESS`
  names the styles that get no drum layer (ambient).
- Sample packs: the engine loads the packs of `engine/src/packs.mjs` marked `default` on top of the
  strudel.cc palette; `EC_PUBLIC_PACKS=none|all|id,id` chooses others. A pack only adds names.
  `GET /sounds` lists everything playable. Live controls: `POST /live/control`, read in `/live/state`.
- LLM judge: `python -m evercycle.judge rate CLIP... | compare A B | steps AUDITION_DIR | usage`
  (a clip is `file.wav` or `file.wav@START-END` in seconds; `--style`, `--effort`, `--no-swap`).
  `--dry-run` prints the calls and their expected cost without making them. Results go to
  `runs/judge/`, every call with its tokens and cost to `runs/judge/usage.jsonl`.
- Install Python packages with `uv pip install --python .venv/bin/python ...`. A plain
  `uv pip install` targets the active Anaconda base environment instead of `.venv`.

## Rules
- Training on community Strudel tunes, the strudel.cc pattern database, the Strudel repo's example
  tracks and artists' sessions is allowed: Alex obtained permission on 20 Dec 2026 from strudel.cc, Switch Angel, DJ_Dave, Sonic Pi and the community.
  This replaces the earlier ban, which followed the Strudel FAQ ("not without permission").
- Model-written code is evaluated only inside the engine's browser pages, never with Node or Python.
- Strudel is AGPL-3.0-or-later; keep this project AGPL-compatible and do not put "strudel" in its name.
- Page scripts must stay inside an IIFE or module: Strudel installs functions such as `apply`,
  `seq` and `stack` as globals and overwrites same-named page functions.
- Do not call `renderPatternAudio` from @strudel/webaudio: its published build drops every event
  with reverb or delay (docs/research.md). Offline audio goes through `render` in `entry.mjs`.
- Calls to the OpenAI API cost money: make them only through `judge.Judge.ask`, which keeps the ledger
  and refuses a call that could pass the day's budget (`EC_JUDGE_BUDGET_USD`, 5 USD unless set; `--budget`
  for one run). Run `--dry-run` before a batch, and say what was spent after it (`judge usage`).
  A text that many calls share goes in as `prefix` (cached); a new kind of call needs no new door.
- What the Astra loop says about its own output is not evaluation: Astra wrote it and Astra chose it
  (docs/kickoff.md, decision 6). A person's ears or a held-out judge decide.
- A sample pack must not replace a sound that existed before it: corpus, bench and calibration were
  rendered with the default palette. Pin a new pack to a commit and state its licence in `packs.mjs`.
- After changing the reward or `calibration.json`, rescore (`bakeoff score`): generation is kept
  separate from scoring for that reason. Evaluation-only judges stay out of `critics.load(reward=...)`.
