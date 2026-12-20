# Research summary (19 December 2026, with findings from the sessions of 20 December)

Sources: one Perplexity deep-research run (full report with links in
[research-perplexity-2026-12-19.md](research-perplexity-2026-12-19.md)) plus direct reads of the pages
that drive decisions. Repository names and sizes of every model in the plan were confirmed against
the Hugging Face API (the report's `dllm-collection/...` links are wrong; the org is `dllm-hub`).
**Checked** means the page was opened this session; **reported** means it comes
from the deep-research report or search excerpts only and should be re-read before relying on it.

## 1. What already exists

Nobody has published a locally fine-tuned *diffusion* editor that evolves live-coding music with
measured long-run behaviour. The pieces around it exist:

| Work | What it is | Status |
|---|---|---|
| [Decomposer](https://arxiv.org/abs/2607.01849) (CMU, Jul 2026) | Qwen3-4B/8B, LoRA SFT then execution-reward RL, MIDI -> Strudel. 0.99 compile rate after RL; RL without SFT collapses to trivial programs; RL reduces diversity. Headless Strudel runtime returns note events. | checked |
| [TuneLM](https://github.com/shanmukh05/TuneLM) (Sep 2026) | LFM3-1.7B, LoRA SFT then GRPO against a "request contract" (tempo, key, instruments); invalid program = zero reward; audio comparison on 120 prompts. Text -> Strudel, one shot. | checked |
| [strudel-fim-5m](https://huggingface.co/hidude562/strudel-fim-5m) (Apr 2026, MIT) | 5.5M-parameter *autoregressive* fill-in-the-middle model for one Strudel block given a `// LABEL` comment; trained in 45 min on Claude-written pieces. Our AR baseline. | checked |
| [SmolLM2-135M-Strudel](https://huggingface.co/rish-0-0/SmolLM2-135M-Strudel-ONNX) | 135M model, 402 judged synthetic snippets: all outputs compile. Validity is easy; musical quality is the open problem. | checked (excerpt) |
| Strudel MCP servers ([live-coding-music-mcp](https://github.com/williamzujkowski/live-coding-music-mcp), [strudel_agent](https://github.com/newsbubbles/strudel_agent), utenadev/strudel-mcp) | Frontier-LLM agents driving strudel.cc through browser automation; template generation; no musical evaluation. | checked (excerpt) |
| strudel-ai-dj, DJ Claude, EvoLiveDJ, Multi-Agent Swarm Syntax (NIME 2026), bowmana/strudel-ai | Autonomous or co-performing Claude/LLM loops (edit every ~16 bars or ~60 s); EvoLiveDJ uses audience behaviour as fitness. | reported |
| Cibo / Cibo v2 (2019-2020) | RNN/VAE that autonomously rewrote TidalCycles code from previous code; reset when stuck repeating. The direct ancestor of this idea. | reported |

## 2. Data

**Update, 20 Dec 2026: the rule below is lifted.** Alex obtained permission on 20 Dec 2026 from strudel.cc, Switch Angel, DJ_Dave, Sonic Pi and the community
to train on their material. The paragraph is kept because it explains why Strudel-Synth was the
only corpus of the first training runs.

**The Strudel FAQ says contributed examples and tracks "must not e.g. be used to train AI models
without permission", and that there is no place to download patterns for LLM training** (checked:
<https://strudel.cc/learn/faq/>). The public pattern database, the repo's tunes and community
collections are therefore out of bounds for training. Decomposer's crawl found only 688 non-trivial
human programs anyway, so little is lost.

| Source | Size / licence | Use |
|---|---|---|
| [Strudel-Synth](https://huggingface.co/datasets/haiyewon/Strudel-Synth) | 21,174 programs written by Claude Opus 4.6 (+ rendered MIDI); mean 52 lines, 1,090 chars; CC BY 4.0. Downloaded to `data/strudel-synth/`. 94% of a 600-program sample passed our engine before allowing `var` (the rest were guard rejections); 6% of passing programs name sounds that do not exist. 56% use `$:` layers, 47% `stack(...)`; most layers carry a descriptive comment. | checked; main SFT corpus |
| Own patterns (`examples/`) | Yours. | seeds, held-out tests |
| Teacher-written programs and edit sessions | Generate with a frontier LLM, keep only what passes the engine and the reward. | fills the edit-pair gap |
| Self-play rollouts | `evercycle jam --fast` logs every candidate with measurements. | reward-ranked fine-tuning |
| strudel-nl-to-code (907 rows, no licence), strudel-small (78, CC BY-NC), strudel_music_dataset (574, MIT) | Small; provenance unclear. | reported; skip unless audited |

No dataset of human before/after live-coding edits exists. Edit pairs have to be synthesised
(layer ablation, rule mutations, teacher sessions) or recorded with consent.

**Rendering.** Strudel's own `renderPatternAudio` (OfflineAudioContext) only offers the result as a
browser download (Codeberg issue #2116), so every tool drives headless Chrome and intercepts it:
[strudel-render](https://github.com/BlairCurrey/strudel-render) (AGPL, Sep 2026), wirbel, and at
first our `engine/`. `node-web-audio-api` routes (rendel, strudel-music) avoid the browser but are
reported to lack reverb, delay and other effects.

**`renderPatternAudio` in the published @strudel/webaudio 1.4.0 drops every event that uses reverb
or delay** (found 20 Dec, checked in the bundle). `webaudio.mjs` imports
`SuperdoughAudioController` from `superdough/superdoughoutput.mjs`, and the package's build inlines
that file together with its helpers and a second audio-context variable. The export builds its
orbits with that private copy, whose effect sends are created in a context of their own, so
`sendReverb` and `sendDelay` throw "cannot connect to an AudioNode belonging to a different audio
context", superdough logs the error and skips the event. A program whose layers all use `.room()`
renders to silence. strudel.cc builds from source and is not affected; anything bundling the npm
packages is. Our engine now renders through the one real superdough and waits for reverb impulse
responses (generated asynchronously) before it starts, with regression tests. Before the fix 10%
of Strudel-Synth programs rendered silent; the earlier figure of "29.5 s of audio in 0.66 s" was a
render without its reverb. With the full graph, a dense corpus program (8 layers, soundfonts,
reverb) takes 2-5 s for 10 s of audio at 44.1 kHz and about half of that at 22.05 kHz; a three-layer
techno seed takes 0.5 s.

**Strudel-Synth, measured through the engine (20 Dec).** 20,999 of 21,174 programs evaluate; 5.9%
name sounds that do not exist; 6.9% contain events the synth refuses (chord names passed to
`note()`, non-finite parameters), which the dataset's authors could not have seen because they
rendered MIDI, not audio. 5,288 `stack(...)` programs normalise to `$:` layers with identical
events. 14,200 programs are usable with three or more layers. Only 15% carry a genre title, and the
target styles are rare (31 mention techno, 9 drum and bass): the corpus teaches the language, not
the style.

## 3. Diffusion language models that fit a 4090

| Model | Size / licence | Editing fit | Status |
|---|---|---|---|
| [DreamOn-v0-7B](https://huggingface.co/Dream-org/DreamOn-v0-7B) | 7.6B (15.2 GB), Apache-2.0 | Code infilling with masks that **expand and contract during denoising**: variable-length in-place fill. 2,048-token context, no attention mask (no batching as released), tested at one token per step. Paper reports 63.8% vs 43.2% multi-line HumanEval-Infilling with/without the mechanism (reported). | card checked |
| [Stable-DiffCoder-8B](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Base) (Jan 2026) | 8B (16.5 GB), MIT | Strongest open ~8B code dLLM (HumanEval 86.6 instruct). Base has native FIM via `<[fim-suffix]>..<[fim-prefix]>..<[fim-middle]>`, 8K context, block length 4 with steps = length (about one token per pass), batchable. | cards checked |
| Dream-Coder-7B | 7.6B, Apache-2.0 | DreamOn's parent; fixed-length canvas. | reported |
| DiffuCoder-7B (Apple) | 7B, apple-amlr | Coupled-GRPO recipe published; restrictive weight licence. | reported |
| [Nemotron-Labs-Diffusion-3B](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-3B) (May 2026) | ~3-4B, NVIDIA open model licence | AR / block-diffusion / self-speculation in one model; block 32 with confidence threshold. No in-place infill shown. | card checked |
| [CoDA-1.7B](https://huggingface.co/Salesforce/CoDA-v0-Instruct) | 1.7B, CC BY-NC 4.0 | Small code dLLM with SFT pipeline; non-commercial weights. | card checked |
| [dLLM](https://github.com/ZHZisZZ/dllm) + Tiny-A2D ([dllm-hub/Qwen3-0.6B-diffusion-bd3lm-v0.1](https://huggingface.co/dllm-hub/Qwen3-0.6B-diffusion-bd3lm-v0.1)), open-dcoder-0.5B | 0.5-0.6B, Apache-2.0 | One library for LoRA SFT, MDLM/BD3LM/Edit Flows training, Fast-dLLM, and diffu-GRPO (validated on LLaDA and Tiny-A2D). Ideal for developing the pipeline. | README checked |
| [DiffusionGemma 26B-A4B](https://huggingface.co/google/diffusiongemma-26B-A4B-it) (Jun 2026) | 25.2B total, Apache-2.0 | Runs quantised in ~18 GB, but LoRA needs two 80 GB GPUs in the reference recipe. Too big to train here. | checked |
| Mercury 2/3, Gemini Diffusion, Seed Diffusion | closed | Inception's API reportedly shuts down 28 Dec 2026. Do not depend on any of them. | reported |

**Measured on the 4090, 20 Dec** (details and the decision in [bakeoff.md](bakeoff.md)):

- Untuned Stable-DiffCoder-8B-Base writes valid Strudel fills 45% of the time at 4.3 s per
  candidate; untuned DreamOn 23% at 10-20 s. DreamOn recomputes the whole program at every pass and
  resolves one mask per pass while its hole grows and shrinks; Stable-DiffCoder caches the prompt.
- DreamOn's weights are a plain Qwen2.5-7B stack and load into the stock `Qwen2ForCausalLM`; its
  remote code (written for transformers 4.51) is not needed. Its training recipe is in its
  repository (`src/trainer/sft_expand_dataset.py`): the delete token is the end-of-text token,
  appended after the fill in random number and always masked; neighbouring masks are merged at
  random into one mask whose target is the expand token; logits are shifted by one position.
- open-dcoder-0.5B is the better small model for infilling: bidirectional, code-pretrained, mask
  token `<M>`. The dLLM Qwen3-0.6B checkpoints are chat-tuned and fill raw code poorly.
- In transformers 5.3 a model given no attention mask stays causal even when its weights were
  trained bidirectionally; an explicit all-visible 4D mask is required.

**How diffusion LMs should edit code** ([arXiv 2609.38257](https://arxiv.org/html/2609.38257),
checked): filling a region is the easy part, *choosing* the region is where they fail. With the
correct regions given, infilling with the old code visible reached 25.4% on multi-span edits against
11.3% for search-and-replace; with predicted regions it fell to 10.6%. Token-level edit models
chose insert points correctly ~0% of the time. Whole-file rewrite with Stable-DiffCoder produced no
syntax errors. Consequence for us: **our controller picks the block, the model only fills it.**

**RL on diffusion LMs.** Every published recipe is multi-GPU (d1/diffu-GRPO: 4x A5000 for code;
coupled-GRPO: 8x H100 for 40 h; wd1: 4x A100; MDPO: 8x H100; all reported). On one 4090 the
practical method is reward-ranked fine-tuning (expert iteration): sample, score, keep the diverse
top slice, fine-tune, repeat. dLLM's diffu-GRPO on a 0.6B model is the place to try policy gradients.

## 4. Hearing

- Audio into a masked diffusion LM has a precedent: DIFFA-2 = LLaDA-8B + frozen Whisper + adapters
  (99M trainable; reported). LLaDA-V / MMaDA / LaViDa show the same pattern for vision.
- Encoders: LAION-CLAP (~0.2B, Apache-2.0), MuQ / MuQ-MuLan and MERT (CC BY-NC). Audio LLMs usable
  as offline judges: Qwen2-Audio, Qwen2.5-Omni (Apache-2.0), Music Flamingo (non-commercial).
- **The Hugging Face checkpoint `laion/larger_clap_music` has an untrained text tower** (checked 20
  Dec: its text weights have exactly the standard deviation of the initialiser, and any two prompts
  embed with cosine 0.999). Its text-audio similarities are noise. `laion/larger_clap_music_and_speech`
  and `laion/clap-htsat-unfused` are fine; the first is in the reward, the second held out.
- Evidence that audio helps an editor that already sees the full source: none found. Sound-matching
  work (AutoSynth, DDSynth-RL; reported) shows hearing helps when the program is *unknown*.

## 5. Scoring music without listeners

- Per-clip predictors: [Audiobox Aesthetics](https://huggingface.co/facebook/audiobox-aesthetics)
  (CC BY 4.0; enjoyment, usefulness, production quality, complexity), MuQ-Eval (open, trained on
  expert ratings of generated music; reports Audiobox correlating only r=0.20 with those ratings),
  SongEval (vocal songs; poor fit), TuneJury (pairwise preference ranker on CLAP+MERT).
- Text-audio alignment: CLAP, MuQ-MuLan. Distribution level: FAD/KAD (fadtk, kadtk), MAD.
- Reward hacking is documented: optimising CLAP, SongEval or Audiobox alone on MusicGen improved
  that metric and degraded at least one of the others ([arXiv 2610.03589](https://arxiv.org/html/2610.03589),
  excerpt checked). Mitigations used in the literature: several rewards normalised separately
  (GDPO, as in Decomposer), different models for reward and for evaluation (Resonate), rubric
  scores from an audio LLM, anchoring to the pre-RL model.
- General audio LLMs as judges (search excerpts, 19 Dec 2026):
  - CMI-RewardBench (ICML 2026): zero-shot Gemini 3 Pro agrees with expert preferences on
    musicality 65.8% of the time; a small reward model trained on human preferences (CMI-RM) 78.2%;
    Audiobox content-enjoyment is a little below Gemini.
  - MusicListenBench (Nov 2026): asked whether two clips differ in melody, harmony, timbre or
    rhythm, both OpenAI GPT-Audio models are at chance; Gemini 2.5 Pro reaches 74.2% against 87.0%
    for human listeners.
  - "What do audio-language judges listen for?" (Oct 2026, open judges only): judges follow the
    audio when rating prompt alignment more than when rating quality, and rewording the question
    moves the correlation with experts as much as changing the judge.
  - Rubric rewards from audio LLMs help broad perceptual quality but are weak on tempo, key and
    instrumentation, which we read exactly from the event stream anyway.
- **GPT-6.3 Astra through the API** (released 11 Dec 2026; pages checked and calls made on 20 Dec;
  code in `src/evercycle/judge.py`):
  - Audio input exists only in the Responses API and only for this model: an `input_audio` content
    part with `audio_url` (a base64 data URL: `audio/wav`, `audio/mpeg`, `audio/mp4`, `audio/webm`,
    `audio/ogg`, raw `audio/pcm`) or with a `file_id` from the Files API (`purpose: user_data`).
    Limits: 20 minutes a recording, 50 MiB inline counting the base64, 100 MiB uploaded, 64 MiB of
    decoded audio a request. The output is text, and a strict JSON schema in `text.format` works
    together with audio.
    ([audio guide](https://developers.openai.com/api/docs/guides/audio-understanding),
    [model page](https://developers.openai.com/api/docs/models/gpt-6.3-astra))
  - Price: 8 USD per million input tokens and 40 per million output tokens. Measured:
    `usage.input_tokens` grows by 20.5 for each second of audio (the guide's 1,200 a minute), the
    same for mono at 22 kHz and stereo at 44.1 kHz. A prompt of 1,024 tokens or more is written to
    the prompt cache at 1.25 times the input price; `prompt_cache_options: {"mode": "explicit"}`
    with no breakpoint turns that off, which is right for audio that is sent once.
    ([prompt caching](https://developers.openai.com/api/docs/guides/prompt-caching))
  - Measured cost at low reasoning effort, where no reasoning tokens are used: 0.014 USD to rate a
    16 s clip and 0.041 USD for a pair of 16 s clips asked about in both orders. Two thirds of the
    input tokens are the rubric and the schema, not the audio.
  - Prompt cache with a breakpoint (guide read on 20 Dec, then measured in `evercycle.evolve`): a
    breakpoint is `prompt_cache_breakpoint: {"mode": "explicit"}` on a content block of an input
    message. The top-level `instructions` cannot hold one, and on this model they are placed after
    the input and billed in full, so a text that many calls share goes into a `developer` message
    at the start of `input`. A cached prefix lives 30 minutes (`prompt_cache_options.ttl`, "12h" at
    2.5 times the input price to write), is written at 1.25 times and read at a twentieth.
    Measured on the writer's guide (8,500 characters, 3,230 tokens: 2.6 characters a token for code
    and sound names): the first `program` call wrote 3,228 tokens, the first `edits` call wrote
    3,284 again, and every later `edits` call read 3,284. The JSON schema of the answer is part of
    what is cached, so each kind of call has its own entry.
  - A 429 is either a rate limit (`rate_limit_exceeded`, `slow_down`: wait for `Retry-After`) or a
    billing stop (`credit_balance_exhausted`, `*_spend_limit_exceeded`: retrying does not help).
    A monthly hard spend limit can be set for an API key in the dashboard. This key's limits on
    20 Dec: 15,000 requests and 40 million tokens a minute.
    ([rate limits](https://developers.openai.com/api/docs/guides/rate-limits))
  - What it hears (probes of 6 s, 20 Dec): bursts of band-limited noise are reported in every
    band tried up to 14-17 kHz, "very faint" in that last one. A signal with left = -right is
    reported as silence, and for a tone on one side with noise on the other it "cannot tell"
    the sides: **the model hears the mono sum**. It gave the tempo of two sessions exactly
    (120 and 140 bpm).
- Closest precedent for our reward: SMART fine-tunes a *symbolic* piano generator with GRPO using
  Audiobox content-enjoyment of rendered 10 s excerpts (reported).

## 6. What an offline render of Strudel is not (found 20 Dec, evening; all checked by rendering)

The reward compares a render of a candidate with a render of the version that plays, so a render
has to be a function of the program. In superdough 1.4.0 it is not, for these reasons, each read
in `engine/node_modules/superdough` and confirmed by rendering one program twice:

- **Random numbers.** `noise.mjs` fills its white, pink and brown buffers with `Math.random` the
  first time a page asks for one and keeps them, and makes `crackle` anew for every event;
  `reverbGen.mjs` draws the noise of every reverb impulse response; the supersaw and wavetable
  oscillators in `worklets.mjs` start each voice at a random phase. A supersaw chord rendered
  twice differed by more than its own level (+3 dB of residual), a sawtooth through reverb or a
  noise layer by about the same.
- **Sidechain ducking is timed by a callback.** `duck` in `superdoughoutput.mjs` asks the audio
  clock to call it back 10 ms before the event and sets the gain ramps then, from
  `currentTime`. In an `OfflineAudioContext` rendering does not wait for the page: the callback
  runs when the page gets to it and the ramps land wherever the render has reached. A kick
  ducking a bass rendered twice differed by -18 dB of the mix, and the duck was late both times.
- **The first render of a sound is not like the later ones.** A soundfont or sample that is
  still loading plays differently in the render that loads it: -22 dB of residual for
  `gm_epiano1` between the first render on a page and every later one, which are identical.
- A wavetable (`wt_*`) is a stronger case of the same: the first render on a page that loads the
  table differs from all later ones by more than the signal. Not fixed; 17 of 14,200 corpus
  programs use one.

What the engine does about it is in design.md ("Renders are the same twice"). After the fix the
sixteen seeds and the Astra loop's thirteen last versions render to the same samples on four
pages at once (residual under -100 dB; the float sum of a chord's voices is the rest).

Two things follow for anything measured before 20 Dec, 18:00: the audio clips kept by the Astra
loop and by `sessions audition` come from renders that were not repeatable, so distances between
those clips include the difference between two renders (up to 0.06 on the loudness map for
programs with supersaws, reverb and ducking); and every render of a ducked program had its ducks
in the wrong place. `evercycle.travel` renders from the logged code for that reason.

**The events the engine lists are not all of an event.** `/events` returns a fixed set of
controls per event (`KEEP` in `entry.mjs`: sound, note, gain, cutoff, room, delay, envelope and a
few more). Two programs that differ only in `lpenv`, `fm`, `duckdepth` or any other
control outside that set list the same events. The response now carries `digest`, a hash of
every value of every event; equal digests and equal tempo mean equal audio.

