# Model bake-off (20 December 2026)

Question: which diffusion language model should be fine-tuned as the editor? The kickoff of 19 December ([kickoff-2026-12-19.md](kickoff-2026-12-19.md)) named
DreamOn-v0-7B, with Stable-DiffCoder-8B-Base as the challenger.

**Answer: Stable-DiffCoder-8B-Base. The earlier choice of DreamOn is overturned.**

## Task

`data/bench/infill.jsonl`: 300 held-out Strudel-Synth programs in `$:` form with one layer removed.
The model sees the program before and after the hole, the comment header (`// @key`, `// @cpm`,
`// @energy`) and the removed layer's own comment as the hint, and writes the layer. Every program
on the bench passes all gates of the reward as written, so a pass rate is a statement about the
fill (see "How the bench and the gates were fixed" in [eval.md](eval.md) for why it was rebuilt).

Columns:

- **Valid**: the program with the fill evaluates, names only sounds that exist, has no events the
  synth refuses, sounds different from the program without the fill, and stays inside the event
  rate and size limits.
- **All gates**: valid, and not too quiet or clipping.
- **Reward**: mean composite reward of candidates that pass all gates, scored as an "add a layer"
  edit against the program without the layer (no learned critics yet).
- **Seconds**: wall time per candidate on the RTX 4090, bfloat16 weights.
- **Valid distinct / s**: the decision metric.

Reproduce with `python -m evercycle.bakeoff generate|score|report` (docstring of
`src/evercycle/bakeoff.py`).

## Results

| Model | Items x candidates | Valid | All gates | Evaluates | Unknown sound | No audible change | Distinct | Reward | p50 s | p95 s | Valid distinct / s | VRAM GB |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| reference layer put back | 300 x 1 | 100.0% | 99.3% | 100.0% | 0.0% | 0.0% | 100.0% | 0.981 | | | | |
| rule-based editor | 300 x 4 | 95.5% | 94.5% | 99.9% | 2.1% | 1.9% | 100.0% | 0.973 | 0.00 | 0.00 | | 0 |
| **Stable-DiffCoder-8B-Base + LoRA (75 min), with repair** | 300 x 4 | **97.1%** | **96.5%** | 99.9% | **1.2%** | 1.4% | 93.2% | 0.976 | **0.89** | 1.77 | **0.92** | 16.8 |
| Stable-DiffCoder-8B-Base, untuned | 60 x 2 | 45.0% | 42.5% | 78.3% | 28.3% | 2.5% | 98.3% | 0.970 | 4.28 | 5.61 | 0.10 | 15.8 |
| DreamOn-v0-7B, untuned | 30 x 2 | 23.3% | 23.3% | 78.3% | 31.7% | 23.3% | 91.7% | 0.968 | 10.57 | 19.60 | 0.02 | 15.6 |
| strudel-fim-5m (autoregressive, 5.5M) | 300 x 4 | 44.8% | 44.5% | 51.6% | 5.2% | 1.4% | 98.8% | 0.968 | 0.93 | 4.37 | 0.30 | <0.1 |

"Unknown sound" also counts events the synth refuses. The reference fails "all gates" on two items
because the clipping gate moved slightly when the calibration was refitted after the bench was
built. The two untuned 7-8B models were run on the first 60 and 30 items only, because DreamOn takes
10-20 s per candidate; with 120 and 60 candidates the standard error of a rate is 4-6 points, which
does not touch the conclusion. strudel-fim-5m was trained on a different program layout
(`var name = ...` blocks collected by a final `stack`); the adapter converts to and from it.

## After fine-tuning

75 minutes of LoRA training (rank 32, 84M trainable parameters, 2,567 steps, about one pass over
13,400 programs, `train_bd.py`) took Stable-DiffCoder from 45% to 97% valid fills, above the rule
editor's 95.5%; from 28% to 1.2% unknown sounds; and, because the tuned model ends its fill with an
end-of-sequence token and all candidates are denoised together, from 4.3 s to 0.9 s per candidate.
All three targets of [kickoff.md](kickoff.md) are met: at least 90% valid and passing every gate, under 2%
unknown sounds, and far more than one usable edit per 30 s of music (six candidates take about
5 s).

Two things in the adapter contribute besides the training:

- **Syntax-guided re-masking**: the engine's parser names an error line, the fill is re-masked
  from there and denoised again. On the first 40 items the tuned model is 88% valid without it
  and 92% with it, at 0.88 s and 1.17 s per candidate.
- **Length handling**: a first full run scored 93.1% valid; 41 of its 1,200 candidates were
  layers longer than the 128-token limit, cut off mid-call. Dropping an unfinished last line and
  allowing 160 tokens gave the 97.1% in the table (same weights, same bench).

What still fails (42 of 1,200): 17 fills that change nothing audible, 10 with an unknown sound
(four of them the same `shaker`), 7 that push the mix into clipping, 7 with events the synth
refuses, and one syntax error.

## Decision

The rule in the kickoff of 19 December: most valid distinct candidates per second among models whose mean reward is
not below the rule baseline; DreamOn wins a tie.

- Stable-DiffCoder produces five times as many valid distinct candidates per second (0.10 against
  0.02), from twice the valid rate at 2.5 times the speed.
- Mean reward is 0.970 and 0.968 against 0.973 for the rule editor. The reward saturates near
  0.97 for anything that passes the gates, and these differences are inside one standard error
  (about 0.004), so it does not separate the models. That is a finding about the reward, recorded
  as a debt in kickoff.md, and the reason the learned critics matter.
- No tie, so DreamOn's tie-break does not apply.

## Why, in terms of how the two models work

**Prior.** Untuned Stable-DiffCoder already writes Strudel: `s("~ sd ~ ~ ~ sd ~ ~").bank("TR909")`,
`note("<bb1 eb2 f2 bb1>*2").s("gm_lead_1_square")`. Its failures are invented sound names
(`gm_bass1`, `s("x")` with a drum bank) and running on past the hole into further layers, both of
which fine-tuning addresses directly. Untuned DreamOn copies the surrounding syntax but guesses
sample names from the hint comment (`s("snare snare")`, `s("pad pad").bank("pad")`), and a quarter
of its fills are comments or no-ops.

**Cost per token.** DreamOn is fully bidirectional: each denoising pass recomputes the whole
program, and its hole grows and shrinks one mask at a time, so a 40-token layer takes 100-200
passes over 300-700 tokens. Stable-DiffCoder is block diffusion: the prompt is encoded once into
the key-value cache and each block of four tokens is denoised against it, so the cost does not
depend on the length of the program. With candidates denoised together (`impl="batched"` in
`src/evercycle/models/diffcoder.py`) and a tuned model that stops at the end of the layer, a
candidate costs 0.9 s.

**What DreamOn offers and what it would take.** Its variable-length in-place fill is the cleanest
formulation of our edit, and `src/evercycle/train.py` can fine-tune it with its own noising
(`encode_dynamic`). It becomes interesting again only with approximate caching of the unchanged
context between passes (Fast-dLLM style), which is real engineering and was not attempted.

## Notes on running the checkpoints

- **transformers 5.3.0** is pinned (Stable-DiffCoder's card asks for it). DreamOn's remote code
  targets 4.51; instead of running it, `evercycle.models.mdm.MaskedLM` loads its weights into the
  stock `Qwen2ForCausalLM` (they are a Qwen2.5-7B stack) and passes an explicit all-visible 4D
  attention mask. Passing no mask does **not** make attention bidirectional in 5.3.
- **open-dcoder-0.5B** (the development model) loads the same way. Its mask token is `<M>`
  (id 151665), not the id in its `generation_config.json`, and its logits are shifted by one
  position like Dream's.
- **dLLM Qwen3-0.6B** (MDLM and BD3LM variants) is chat-tuned and poor at raw code infilling; it
  was dropped as the development model in favour of open-dcoder.
- **Stable-DiffCoder's sampler** stops only at an end-of-sequence token, which the untuned base
  rarely writes inside a fill-in-the-middle hole: fills are cut to their first statement afterwards.
