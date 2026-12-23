# evercycle

Endless electronic music: a diffusion language model keeps editing a live Strudel program.
`docs/quickstart.md` lists every command, `docs/data.md` every data source. Read `docs/kickoff.md` for the current plan, `docs/kickoff-finetune-2.md` for the next step of the local
writer (a set that does not get stuck, the second fine-tune; the first one and its results are in
`docs/kickoff-finetune.md`), `docs/design.md` for architecture and the reward,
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
    `ranked.py` (rollouts -> training examples), `ingest.py` (sessions -> edit examples),
    `calibrate.py`, `travel.py` (how far a logged session moves, in sound and in code).
  - Listening judge (a paid API; offline, never in the per-step reward): `judge.py`, GPT-6.3 Astra rates a
    clip or compares two and answers as JSON. It judges iterations in place of a listener or beside one
    (docs/kickoff.md, decision 10). Needs `OPENAI_KEY` in `.env` and pyloudnorm.
  - Astra loop (the same paid API): `evolve.py`, Astra writes a program, writes four edits of it,
    hears them rendered and the best is kept; repeat. Its examples and logs are in `runs/evolve/`.
  - `stream.py`, the same API without listening: one edit a tick, checked by the engine (no render) and
    pushed to the players at once, as often as Updates says. Logs in `runs/stream/`.
  - `ollama.py`, a model served by Ollama on this machine as the writer of `stream` in Astra's place
    (free): the same `ask` as `judge.Judge`, text only, never a listener. `llamacpp.py`, the same for
    the `llama-server` that Ollama ships: a GGUF with a LoRA adapter on it (`--writer llamacpp`).
  - Fine-tune of the local writer (docs/kickoff-finetune.md): `probe.py` (what a writer knows of the
    documented functions; answers are checked in the engine), `qa.py` (the dataset: answers from the
    docs, questions from a cheap model of the paid API, `data/qa/*.parquet`), `train_qwen4.py` (a LoRA
    on the Qwen4 GGUF with Unsloth; runs in `.venv-unsloth` and imports nothing of evercycle).
  - Second fine-tune (docs/kickoff-finetune-2.md): `harvest.py` (the untuned model plays sessions with
    function cards in front of it; its good edits are kept, `runs/harvest/NAME`), `calls.py` (a layer as
    a list of calls and back), `qa2.py` (the dataset `data/qa2/`: the questions of the first one, the
    harvest's edits without the cards, refused edits with the one that played).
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
- Depth and place of a step (docs/design.md): `jam --change 0..1` (0 one number, 0.5 one layer,
  above that several layers in one step), `--focus 0..1` (1 stays on the layer edited last, 0 moves
  to the one longest without an edit), `--temperature` (of the model editor), `--live` (style,
  energy, change, focus, updates and temperature from the player's controls before every step).
  Without `--change` and `--focus` the first controller decides.
- How often a step ends in a change: `jam --updates 0..1`, the least share of steps that do (1
  every step, 0.25 at least every fourth and the default, 0 only when a candidate is not worse
  than what plays). "no change" is the choice working, not a fault: `jam` prints how the best
  candidate compares with what plays, and what would have passed.
- Distance travelled: `python -m evercycle.travel RUN...` (run directories of either loop, or
  folders of them; `--between examples/seeds` for the distance between pieces; `heard RUN...` for
  the Astra loop's candidates against its verdicts; session files with `--audition DIR`;
  `--logged` reads what the loop logged itself and needs no engine). The same seeds under several
  settings: `python -m evercycle.evalrun sweep --editor X --name N --changes none,0.2,0.5 --focus
  none,0.75`, then `travel runs/N/*`.
- Edit examples for the next fine-tune: `python -m evercycle.ingest SESSIONS_OR_RUNS... --out
  data/edits/NAME.jsonl` (`--min-moved 0.005` leaves out steps nobody hears and needs the engine,
  with `--prelude` and `--packs` for artists' sessions; `--holdout` names sessions kept for
  evaluation); `train_bd.py --holes` reads the result.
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
- Astra without listening: `python -m evercycle.stream --style techno` (player at
  `http://127.0.0.1:8770/player.html`; a tick is `--bars 8`, Updates the share of ticks that edit,
  `--updates` until the control is touched; `--dry-run` says what an hour costs; Ctrl-C stops).
  A program holds 6 layers and 3,500 characters (`GOAL_CHARS`, `MAX_LAYERS`; 4,000 is refused):
  each request says how full it is, and an edit that is too large is asked for again as an edit,
  never sent to the whole-program repair, which shortens by rewriting layers the edit did not name.
  Every version is kept in `runs/stream/<time>/` (`state-NN.js`, `final.js`, `steps.jsonl`):
  `--replay DIR` plays a session again as it was played, without calls (`--from N`, `--speed 2`,
  `--bars 8`); `--resume DIR` goes on with it, with its direction, its edits so far and its log
  (`--from N`: from version N, in a new folder). `python -m evercycle.cylinder RUN` writes the
  session as one Strudel program for strudel.cc (`arrange` of every version from its own cycle;
  `--from`, `--to`, `--bars`, `--wav` renders it).
- Complexity: `stream --complexity 5..25` (or the player's slider; no limit until it is set) is the most
  calls a layer may chain; it holds the layers an edit touches, and one that is over it only has to get
  shorter. With an adapter on the llama-server a refused edit is asked for again as an edit from the
  untuned model before the program goes to the repair. Every try is in the log (`tries`), and the
  request without its cards (`request`). An edit whose layer plays
  nothing, or that changes no event, is refused as well (on by default; `--no-audible`).
- The second adapter, `models/evercycle-qwen4-v2`, runs at full strength and writes lists of calls, without the guide:
  `stream --writer llamacpp --effort none --format calls --guide none --complexity 15`. With the guide in front it uses
  only the functions the guide names. Results: docs/kickoff-finetune-2.md. Its model card, a draft: docs/model-card.md.
- The same with a local model, free: `stream --writer ollama:orcarouter/Qwen4-35B-A3B-abliterated`
  (any model of `ollama list`). `--effort none|low|...` is its thinking level (low: an edit in 7 to
  16 s; none: 1 to 2 s, more rejected edits). `--ctx` is its context, 16,384 when left out: a
  request is about 5,000 tokens, and more context moves the model off the GPU (measurements in
  `ollama.py`). Every step is logged with its `writer`, and `--resume` goes on with that writer
  unless `--writer` names another (`astra` is the paid one).
- Function cards: `stream --cards 3` draws three cards of the documentation, from those the guide does
  not name, into every request (0 is the default). The untuned Qwen4 brings in 40 to 50 such functions in
  40 edits with them and none without, but about a third of those edits cannot be heard
  (docs/kickoff-finetune.md, Results). `probe used` counts the taken.
- What a writer knows of the docs: `python -m evercycle.probe run --writer ollama:MODEL|llamacpp --name NAME`
  (325 function cards, asked by name and by description, with and without the guide; free, about 20
  minutes), `report A [B]` (the table of a run; with two, the functions gained and lost), `used RUN...`
  (the documented functions the edits of a session brought in).
- Dataset and fine-tune of Qwen4: `python -m evercycle.qa answers|edits|questions|orders|build` (the
  two paid stages take `--dry-run`), then `.venv-unsloth/bin/python src/evercycle/train_qwen4.py --data
  data/qa/train.jsonl --val data/qa/val.jsonl --out models/NAME` with nothing else on the GPU (`ollama
  stop MODEL`), then `python -m evercycle.llamacpp serve --lora models/NAME/gguf/FILE.gguf --strength 0.5` (port 8090;
  `models/qwen4-strudel` gets stuck at full strength; how to generate with it: docs/quickstart.md).
  The GGUF is in `models/hf/` (`HF_HUB_CACHE`), 36 GB; the adapter belongs to that very file.
- Second dataset, free: `python -m evercycle.harvest briefs|write|measure|report --name NAME` (the untuned
  model plays sessions with cards), `python -m evercycle.qa2 notes|follows|build|show --harvest NAME`
  (docs/quickstart.md has them in order). `blind make NAME RUNS...`: sessions as A, B, C for listening.
  An adapter needs the server's usual margin: `serve --margin 256` is for the untuned model only.
- LLM judge: `python -m evercycle.judge rate CLIP... | compare A B | steps AUDITION_DIR | runs RUN... | usage`
  (a clip is `file.wav` or `file.wav@START-END` in seconds; `--style`, `--effort`, `--no-swap`;
  `runs` renders pairs from the logs of either loop: `--pairs steps|span|both|versus`, `--every N`).
  `--dry-run` prints the calls and their expected cost without making them. Results go to
  `runs/judge/`, every call with its tokens and cost to `runs/judge/usage.jsonl`.
- Install Python packages with `uv pip install --python .venv/bin/python ...`. A plain
  `uv pip install` targets the active Anaconda base environment instead of `.venv`.

## Rules
- Training on community Strudel tunes, the strudel.cc pattern database, the Strudel repo's example
  tracks and artists' sessions is allowed: Alex obtained permission on 20 Dec 2026 from strudel.cc, Switch Angel, DJ_Dave, Sonic Pi and the community.
  This replaces the earlier ban, which followed the Strudel FAQ ("not without permission").
- Model-written code is evaluated only inside the engine's browser pages, never with Node or Python.
- No Claude model writes text that a model is trained on, questions included (Alex, 21 Dec 2026):
  Anthropic's usage policy does not allow outputs to be used to train a model without authorisation.
  Answers come from the documentation or from people, questions from the OpenAI API
  (`qa.MODEL`). The Qwen4 dataset also leaves out the Strudel-Synth corpus, which is Claude Opus 4.6
  output: a caution of the session that built it, for Alex to confirm or lift (docs/kickoff-finetune.md).
- Strudel is AGPL-3.0-or-later; keep this project AGPL-compatible and do not put "strudel" in its name
  (the Strudel FAQ asks for that). The model we publish is `evercycle-qwen4-35b-a3b-lora`.
- Nothing is uploaded to Hugging Face, privately either, before Alex has reviewed the model card (22 Dec 2026).
- Page scripts must stay inside an IIFE or module: Strudel installs functions such as `apply`,
  `seq` and `stack` as globals and overwrites same-named page functions.
- Do not call `renderPatternAudio` from @strudel/webaudio: its published build drops every event
  with reverb or delay (docs/research.md). Offline audio goes through `render` in `entry.mjs`.
- Calls to the OpenAI API cost money: make them only through `judge.Judge.ask`, which keeps the ledger.
  There is no budget limit since 20 Dec 2026: Alex watches the spend with a limit watcher of their
  own and asked for the limit to be removed (`EC_JUDGE_BUDGET_USD` or `--budget` sets one for a run
  that wants it). Still run `--dry-run` before a batch, and say what was spent after it (`judge usage`).
  A text that many calls share goes in as `prefix` (cached); a new kind of call needs no new door.
- What the Astra loop says about its own output is not evaluation: Astra wrote it and Astra chose it
  (docs/kickoff.md, decision 6). A person's ears or a held-out judge decide.
- A sample pack must not replace a sound that existed before it: corpus, bench and calibration were
  rendered with the default palette. Pin a new pack to a commit and state its licence in `packs.mjs`.
- After changing the reward or `calibration.json`, rescore (`bakeoff score`): generation is kept
  separate from scoring for that reason. Evaluation-only judges stay out of `critics.load(reward=...)`.
- After changing `audio.profile` or `audio.distance`: `python -m evercycle.calibrate collect
  --distances-only`, then `fit --write`, then rescore. The step bands and the floor
  (`STEP_FLOOR`, `STEP_DISTANCE` in `calibrate.py`) are in the units of that distance.
- An offline render must be the same twice: the reward takes the difference between two renders
  for the edit. Anything new that draws a random number or waits for the audio clock inside
  `render` in `entry.mjs` breaks that (docs/research.md, section 6). Compare programs with the
  `digest` of `/events`, not with its `haps`, which carry a few controls only.
