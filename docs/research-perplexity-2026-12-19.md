<!-- Perplexity resp_69fe1290-09e5-4a20-845e-424b613f63bc status=completed effort=high cost_usd=0.86939 -->

## Prompt

Today is December 2026. I am designing an "infinite electronic music generator" that does NOT use audio generative models. Instead, a text DIFFUSION language model (masked / discrete diffusion LLM, e.g. LLaDA, Dream, DiffuCoder, Mercury-style, Edit Flows) is fine-tuned to continuously EDIT live-coding music code written in Strudel (strudel.cc, the JavaScript port of TidalCycles), and the edited code is hot-swapped into a running Strudel engine so music evolves forever. Hardware: a single RTX 4090 (24 GB) for both fine-tuning and real-time inference. Give me an exhaustive, source-cited technical survey, prioritising work from 2025 and 2026 and giving exact repo / Hugging Face / paper links, licences, parameter counts and release dates. Cover these five areas:

1. EXISTING SOLUTIONS. Any project, paper, product or demo where an LLM or ML model writes or edits Strudel, TidalCycles, Sonic Pi, SuperCollider, FoxDot, Hydra or other live-coding music code, especially in a continuous / autonomous / agentic loop (for example Strudel MCP servers, "AI live coder" agents, Cibo for TidalCycles, LLM algorave agents, text-to-Strudel fine-tunes, symbolic music via code such as ChatMusician/ABC). For each: what model, what loop, how it is evaluated, what failed.

2. DATA. Every source of Strudel and TidalCycles code I could use as a training corpus: the Strudel repository examples and tunes (note its move to Codeberg), the public shared-pattern database behind the strudel.cc REPL, community collections on GitHub/Codeberg, Hugging Face datasets, TidalCycles pattern corpora, forum/Discord archives, recorded live-coding sessions with edit histories (Flok, Estuary, tidal-club), and any dataset of (text description, Strudel code) or (code before, code after) pairs. Give approximate sizes and licences. Also how to render Strudel code to audio HEADLESSLY and faster than real time for dataset building and reward computation (OfflineAudioContext, node-web-audio-api, Playwright/Puppeteer, Strudel's own export/render functions, SuperDirt non-real-time), with known limitations.

3. DIFFUSION LANGUAGE MODELS that can be fine-tuned on a 24 GB GPU. Compare open-weight discrete/masked diffusion LLMs and code models available by December 2026: LLaDA 8B / LLaDA 1.5 / LLaDA-V, Dream 7B and Dream-Coder 7B, Apple DiffuCoder 7B, Salesforce CoDA 1.7B, Open-dCoder 0.5B, Stable-DiffCoder, the dLLM library (ZHZisZZ/dllm) and its small Qwen3-based and ModernBERT diffusion checkpoints, Edit Flows implementations, MDLM/SEDD, plus anything newer. Also closed ones (Inception Mercury Coder / Mercury 2, Gemini Diffusion, ByteDance Seed Diffusion) as API baselines. For each: licence, VRAM for LoRA fine-tuning and inference, code-infilling / editing ability, variable-length generation (insertion/deletion), tokens-per-second, and published fine-tuning recipes. Which is the best base for a code-EDITING task on short programs (20 to 80 lines)? Include methods for reinforcement learning on diffusion LLMs (d1 / diffu-GRPO, coupled-GRPO, wd1, MDPO, reward-weighted or expert-iteration approaches) and their compute needs.

4. MULTIMODAL AUDIO CONDITIONING. How to let such a model "hear" what is currently playing: audio encoders (CLAP variants, MERT, MuQ / MuQ-MuLan, Whisper, BEATs, EnCodec/DAC tokens) plus projector into the LM as soft tokens; audio LLMs with music understanding (Qwen2-Audio, Qwen2.5-Omni, Qwen3-Omni, Audio Flamingo 3, Music Flamingo, SALMONN, MU-LLaMA, Kimi-Audio, Gemma 3n); and multimodal diffusion LMs (LLaDA-V, MMaDA, Dimple, LaViDa) that show how to add a modality to a masked diffusion LM. Is audio input actually useful when the full generating code is already in context? Any evidence from audio-to-code, sound-matching, or synthesizer-programming literature.

5. REWARD FUNCTION AND EVALUATION. How to automatically score generated music and long-running generative music systems without human listeners: Meta Audiobox Aesthetics, SongEval, LAION aesthetic audio predictors, CLAP / MuQ-MuLan text-audio alignment, FAD / KAD / MAUVE-audio with fadtk and which embeddings correlate with human preference, MusicRL (reinforcement learning from human feedback for music), music-theory and rhythm metrics computable from symbolic events, novelty/repetition/structure metrics for long-form and infinite music (self-similarity, information rate, compression-based), and transition-smoothness measures between consecutive segments. Known failure modes of using these as RL rewards (reward hacking, loudness bias, genre bias). How do live-coding researchers evaluate AI live coders? Propose a concrete composite reward.

End with a recommended architecture and a ranked shortlist of base models for this exact project.

## Report

# Bottom line

**Start with [DreamOn-v0-7B](https://huggingface.co/Dream-org/DreamOn-v0-7B), using a separate edit locator and a deterministic search-and-replace harness.** DreamOn is a code-infilling diffusion model that can expand or contract its masked span; that is unusually well matched to inserting, deleting, and replacing parts of short Strudel programs. Compare it with [Stable-DiffCoder-8B](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Instruct), [Dream-Coder-7B](https://huggingface.co/Dream-org/Dream-Coder-v0-Instruct-7B), and a smaller [Nemotron-Labs-Diffusion-3B](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-3B).

A 4090 is plausible for **quantized inference and small QLoRA experiments**, not for reproducing the published large-model training runs. Keep playback independent of inference, render and validate proposals before a cycle-boundary commit, and retain the last known-good program.

**Important corpus restriction:** the [Strudel FAQ](https://strudel.cc/learn/faq/) says contributed examples and tracks are separately licensed and “must not e.g. be used to train AI models without permission.” Public visibility, an accessible database, or the Strudel engine’s AGPL licence is not permission to train on contributors’ compositions. Obtain permission or use appropriately licensed, provenance-checked synthetic and opt-in data.

This is a best-effort survey as of **19 December 2026**. “Not reported” below means that I did not find a defensible number or licence in the cited source; it does not mean none exists.

## 1. Existing solutions

The closest precedent is **not diffusion-specific**: several systems already repeatedly write Strudel, and Cibo performed autonomous TidalCycles years earlier.

| Project or paper | Model and loop | Evaluation, failure, and availability |
|---|---|---|
| [strudel-ai-dj](https://github.com/TheSmallPixel/strudel-ai-dj) | Claude Agent SDK; default `claude-sonnet-4-6`. Reads audio features, edits Strudel slots and recomposes a `stack`; the autonomous “night” tick is configurable, approximately every 16 bars by default. | Has a self-evaluation scorecard, not a reported controlled listening study. README notes missing samples, potentially null audio features, and an unavailable Hydra integration. Spotify use has separate contractual implications. |
| [DJ Claude](https://github.com/p-poss/dj-claude) | Claude/other MCP clients write Strudel; multi-agent shared layer state. Its web “live mix” reportedly evolves approximately every 60 seconds; another mode produces 5–6 stages. | Demonstrates autonomous staged evolution, not endless musical quality. No controlled human evaluation reported in the project description. |
| [EvoLiveDJ](https://doi.org/10.1007/978-3-032-24350-8_12), 30 April 2026 | An unspecified LLM generates Strudel variants; audience listening behavior supplies fitness; semantic crossover and mutation produce subsequent variants. | Authors analyze evolutionary lineages; the accessible description does not give participant counts, a code release, or failure rates. This is a strong precedent for your *loop*, but it depends on audience feedback. |
| [Multi-Agent Swarm Syntax](https://nime.org/proceedings/2026/nime2026_171.html), NIME 2026 | LLM agents are spawned from comments, edit a shared Strudel document with distinct visible cursors, and use CRDT coordination with a human. | Collaborative autoethnographic evaluation of performance and agency; no model-specific numerical benchmark or repository is specified on the proceedings page. It is co-performance, not a fully autonomous endless generator. |
| [bowmana/strudel-ai](https://glama.ai/mcp/servers/bowmana/strudel-ai) | Model-agnostic HTTP/MCP session: write code, offline-render, obtain waveform/spectrogram/onset/BPM report, then patch and compare revisions. | AGPL-3.0-or-later. Particularly useful as a hearing-and-editing harness. The listing reports no controlled music evaluation and no deployable Glama release. |
| [live-coding-music-mcp](https://github.com/williamzujkowski/live-coding-music-mcp) | Claude or Gemini-backed assistance controls a real Strudel browser through Playwright; supports composing, analysis and adding a layer. | AGPL-3.0-or-later. The README reports extensive software tests, but these are not musical-preference tests. It also documents a tempo-detection problem tied to polling. A continuous autonomous loop is not established by the README. |
| [utenadev/strudel-mcp](https://github.com/utenadev/strudel-mcp) | Model-agnostic MCP/WebSocket bridge; execute code, obtain current pattern and documentation. | AGPL-3.0. Infrastructure for an agent, **not itself evidence of an autonomous agent**; no human music study reported. |
| [Decomposer](https://github.com/elianakim/Decomposer), [paper](https://arxiv.org/abs/2607.01849), 2 July 2026 | Autoregressive Qwen3-4B/8B models convert MIDI to editable Strudel; one epoch of LoRA SFT followed by execution-reward RL. Not a continuous performer. | On its synthetic test set, the 8B system reported **0.99 compile rate and 0.73 onset F1**. On real LMD fragments, onset F1 was **0.60**. It warns that dense or longer inputs are harder and recommends multiple candidates. Code is Apache-2.0. |
| [Cibo](https://iclc.toplap.org/2019/papers/paper101.pdf), 2019 | RNN encoder–decoder, persistent performance-state RNN and value generator repeatedly produce TidalCycles code from prior code. | An unusually direct precedent for code-to-code autonomous performance. The persistent state is reset if Cibo gets trapped repeating a sequence. Original Cibo did not listen to generated sound; the paper does not establish a modern listening benchmark. |
| [Cibo v2](https://zenodo.org/records/3939174), 2020 | Autoencoder/VAE and an LSTM traverse a three-dimensional latent performance space and decode Tidal patterns; separately models values and sample representations. | Trained on recorded performances from several performers. It is a different architecture, not an LLM; a sample-analysis component should not be confused with listening to the final live mix. |
| [Tidal-MerzA](https://aimusiccreativity.org/2025/files/music/27.pdf), 2025 | Affective model plus RL agent proposes Tidal patterns; a performer accepts, rejects and steers suggestions. | A performance proposal rather than evidence of an unattended endless deployment; the description gives no quantitative listener study. |
| [ChatMusician](https://github.com/hf-lin/ChatMusician), 2024 | LLaMA2-7B continued training and fine-tuning on text-compatible ABC music notation; [model](https://huggingface.co/m-a-p/ChatMusician), [MusicPile](https://huggingface.co/datasets/m-a-p/MusicPile). | Useful symbolic-music prior and baseline, **not** a Strudel editor or autonomous live loop. Its LLaMA-derived terms require separate review even if a model card displays an MIT tag. |
| [Code–audio embedding alignment](https://arxiv.org/html/2508.05473), 2025 | Aligns Sonic Pi code and rendered-audio embeddings; intended to rank generated candidate additions. | Used 27 tutorial programs and 13,500 templated examples. Raw code/audio distance correlations were near zero; alignment improved some neighborhood measures, but not every correlation. The authors describe integration into a live assistant as future work. |

**Implication:** reuse an MCP server as a transport and observability layer, not as the safety boundary or as proof of musical quality. The principal research gap is a **locally fine-tuned diffusion editor with measured long-running transitions**, rather than simply “an LLM writes Strudel.”

## 2. Data

### Sources and permissions

| Source | Content and approximate size | Licence and qualification |
|---|---|---|
| [Strudel on Codeberg](https://codeberg.org/uzu/strudel) | Engine, tests, documentation, `examples/`, `my-patterns/` and website material. Pin a commit and count extractable programs yourself. | Engine is AGPL-3.0. **Do not assume its licence grants AI-training permission for separately contributed examples and tracks:** see the FAQ restriction above. |
| [Archived GitHub Strudel](https://github.com/tidalcycles/strudel) | Historical version of the repository; archived 19 June 2025 after the move. | Useful for history and provenance, but not the current development source. The same contributor-permission warning applies. |
| Public REPL pattern infrastructure | A [description of persistence](https://deepwiki.com/blakkd/strudel/9.5-code-sharing-and-persistence) describes browser-local saved patterns, URL-fragment sharing and read-only Supabase community browsing. A historical [database migration](https://codeberg.org/uzu/strudel/pulls/931) describes `code`/`code_v1` and tempo patching. | **No verified current database size, bulk-download licence or general AI-training grant.** A public pattern link is not consent. URL fragments, local storage and legacy database links are different sources. |
| [Strudel-Synth](https://huggingface.co/datasets/haiyewon/Strudel-Synth) | **21,174 synthetic MIDI–Strudel pairs:** 20,152 train, 1,022 test; mean program approximately 52 lines. Claude-generated programs were executed to obtain MIDI. | Dataset card: **CC BY 4.0**. Excellent scale and program length for this project, but it contains MIDI–code pairs, **not human before/after performance edits**. Audit synthetic-data provenance and samples independently. |
| [Decomposer paper](https://arxiv.org/html/2607.01849) public crawl | Reports **688 non-trivial human-authored programs** found in a crawl. | The paper does not provide a crawl licence or establish that those programs can be used for training. Do not equate its CC BY paper licence with rights in the programs. |
| [strudel-nl-to-code](https://huggingface.co/datasets/Adam-Ben-Khalifa/strudel-nl-to-code) | **907** description–code rows: 770 train, 91 validation, 46 test. | Dataset licence not stated on the dataset page. Its [CodeT5+ fine-tune](https://huggingface.co/Adam-Ben-Khalifa/codet5p-strudel-music) reports strong synthetic test metrics but warns about unusual prompts and complex compositions. |
| [strudel-small](https://huggingface.co/datasets/robertnetwork/strudel-small) | **78** style-tag/prompt–code rows. | **CC BY-NC 4.0**; provenance not explained on the card. |
| [strudel_music_dataset](https://huggingface.co/datasets/Prakyathkantharaju/strudel_music_dataset) | **574** ABC–Strudel rows, generated primarily with Grok 4; includes processing metadata. | **MIT** on the card. Despite claimed compile/audio filtering, the viewer contains explicit “invalid ABC” responses: validate every row and audit the upstream ABC rights. |
| [strudel-fim-5m](https://huggingface.co/hidude562/strudel-fim-5m) | A 5.5M-parameter **autoregressive** Strudel infiller trained on Claude-generated pieces; its reported phases use 53K, 86K and 53K multimask examples, including multiple splits of the same underlying pieces. | Useful baseline and synthetic-data recipe; the page does not establish a licence for the underlying corpus. Not a count of independent human compositions. |
| [Tidal](https://codeberg.org/uzu/tidal) and documentation | Tidal language examples, tests and docs; separate Haskell-derived syntax. | Tidal engine is GPL-3.0. Audit individual examples and obtain permission where needed; Tidal snippets are not necessarily valid JavaScript Strudel. |
| [TylerMclaughlin/tidalcycles_code](https://github.com/TylerMclaughlin/tidalcycles_code) | Performance and exploration code from 2021 onward; repository history provides candidate revisions. | AGPL-3.0 repository. Check whether commits actually represent successive performance edits and obtain any required training permission. |
| [MikkoNumminen/strudel-patterns](https://github.com/MikkoNumminen/strudel-patterns) | Community compositions produced with a structured AI workflow. | Repository says **MIT** for patterns/code; bundled or external samples have separate terms. Check provenance and deduplicate. |
| [Flok](https://github.com/munshkr/flok), [Estuary](https://github.com/dktr0/estuary) | Collaborative live-coding infrastructure that could produce timestamped edit/evaluation streams. | Neither link establishes an openly licensed, downloadable edit-history corpus. Instrument a private session with informed participant consent; record executions as well as text edits. |
| [Tidal community](https://tidalcycles.org/docs/community/) and forum/Discord | Potential descriptions, snippets and performers willing to contribute. | Public posts, chat archives and performance videos have separate platform, author, privacy and copyright conditions. Do not assume that access permits model training. |

### Build the missing edit dataset

The valuable missing unit is not merely a program; it is **`(old program, musical intent, timed edit, new program, executed events, audio outcome)`**.

| Step | Practical method |
|---|---|
| Consent and capture | Recruit performers; log the buffer, exact evaluated revision, cycle/time, sample-bank version, engine version, tempo and seed. Separate unfinished typing from code actually executed. |
| Synthetic edits | Start from cleared programs and apply bounded, semantic mutations: alter density, a layer, rhythm, register, timbre or arrangement. Save both accepted and rejected candidates. |
| Canonicalization | Parse JavaScript; preserve mini-notation strings and musical semantics. Reject unresolvable imports and unsafe side effects. Keep author/source licence and sample licences attached. |
| Splits | Split by **author, composition and lineage**, not individual mutations or random chunks. Hold out entire sample banks and style families for generalization. |
| Training targets | Train both `old → exact old/new patch` and `prefix + hole + suffix → new span`; include deliberate **no-op** examples and variable-length insertions/deletions. |

### Headless and faster-than-real-time rendering

| Route | Implementation and evidence | Limitation |
|---|---|---|
| Strudel’s browser engine | [strudel-render](https://github.com/BlairCurrey/strudel-render), released 29 September 2026, runs Strudel’s own engine in headless Chromium and parallelizes chunks. The project reports roughly **2 minutes per hour of audio**, versus 7.5 minutes for its comparison with the Strudel export. | Author-reported, hardware-dependent. Requires Node 22+, Chromium and, for non-WAV formats, ffmpeg. Specify a finite end for looping patterns. Test chunk seams and long effect tails. |
| Node Web Audio | [strudel-music](https://github.com/karmaterminal/strudel-music) uses `node-web-audio-api` and offline renderers; its README reports much faster-than-real-time figures for one renderer. | **Not equivalent to the full live engine:** it reports missing reverb, delay, high-pass and distortion; its renderers also differ in unknown-sound and pitched-sample handling. Use only if your reward accounts for these omissions. |
| Browser `OfflineAudioContext` | Host a pinned Strudel build in Playwright/Chromium, preload samples, schedule a finite cycle range and render to a buffer/WAV. | Offline context alone does **not** automatically make Strudel’s realtime scheduler offline-compatible. You must ensure events are scheduled ahead into the offline graph, and verify worklet, sample loading, random state and effect support. |
| Symbolic event render | Use a headless Strudel runtime to produce finite MIDI/event traces, as [Decomposer](https://github.com/elianakim/Decomposer) does. | Fast for rhythm, pitch and execution rewards; it does not evaluate the actual sample timbre, effects or live mix. |
| SuperCollider NRT | [SuperCollider’s `Score.recordNRT`](https://doc.sccode.org/Guides/Non-Realtime-Synthesis.html) renders timestamped OSC scores without realtime playback. | A Tidal/SuperDirt route requires an explicit finite event/OSC score, SynthDefs, buffers and effects. It is not automatically equivalent to Strudel’s Superdough audio. |

**Validate fidelity first:** compare live-engine and offline waveforms/events on a fixed test suite. Fix sample rates, assets, tempo, cycle phase, random seeds and tail length. Run candidate rendering in a separate worker; an offline renderer that blocks Node’s event loop must not share the playback process.

## 3. Diffusion language models on 24 GB

### What “fits” means

The table’s memory figures are **planning estimates, not measured 4090 results**. A 7–8B dense model is roughly 14–16 GB in BF16 weights alone; activations, attention, temporary buffers and the audio stack add overhead. Four-bit storage requires scales and non-quantized components. Custom diffusion implementations may not support a particular quantization or LoRA backend.

| Model class | Estimated inference VRAM | Estimated small-batch adapter training | Qualification |
|---|---:|---:|---|
| 0.2–0.8B | ~1–4 GB | ~3–8 GB | Good pipeline smoke test; likely weak musical/code prior. |
| 1.5–3B | ~3–8 GB BF16; less quantized | ~6–14 GB | Attractive if it preserves adequate editing quality. |
| 7–8B dense | ~15–21 GB BF16; ~6–10 GB at 4-bit | ~11–20+ GB with 4-bit base, LoRA, checkpointing and short sequences | **Unverified per-model estimate**; BF16 LoRA can exceed 24 GB. Test the actual loader, sequence length and attention implementation. |
| 16B MoE | More than 24 GB in BF16 weights alone | 4-bit/offload experiment only | Active parameters determine much compute, **not total weight storage**. |
| 25–26B MoE | Not a comfortable 24 GB local baseline | Not recommended on this machine | Quantization/offload may permit experiments but can erase latency benefits. |

### Open-weight candidates

Unless stated otherwise, I found **no published 4090 tokens/s or 24 GB LoRA measurement** for the listed checkpoint. Do not substitute vendor throughput on a different accelerator.

| Model, release and licence | Editing suitability and published evidence |
|---|---|
| **[DreamOn-v0-7B](https://huggingface.co/Dream-org/DreamOn-v0-7B)**; [code](https://github.com/DreamLM/DreamOn), [paper](https://arxiv.org/abs/2602.01326). Project reports model release **15 July 2025**; Apache-2.0. | **Best first editor.** Dynamic mask expansion/contraction enables variable-length infilling. The paper reports Dream-Coder + DreamOn **63.8% multi-line HumanEval-Infilling pass@1**, versus 43.2% without DreamOn. Its published training used 110K Python pairs, 10 epochs and **8 H800s for ~5 hours**—not a 4090 recipe. The released card states a **2,048-token context**, no attention-mask support, and mainly tested one transferred token per step. Benchmark Strudel-length contexts and no-ops explicitly. |
| **[Stable-DiffCoder-8B Base](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Base)** / [Instruct](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Instruct); [repo](https://github.com/ByteDance-Seed/Stable-DiffCoder), **22 January 2026**, MIT. | Strong code-focused challenger; 8K context. The **base** card explicitly demonstrates FIM; the Instruct card reports **86.6 HumanEval** and **54.8 BigCodeBench Full** under its benchmark protocol. Block diffusion and EOS enable variable-length output, but the card does not establish DreamOn-style dynamic mask insertion/deletion. No published 4090 speed found. |
| **[Dream-Coder-v0-Instruct-7B](https://huggingface.co/Dream-org/Dream-Coder-v0-Instruct-7B)**; [repo](https://github.com/DreamLM/Dream-Coder), **15 July 2025**, Apache-2.0. | Code-specific diffusion model trained with open-source data; useful baseline or starting point for DreamOn-style adaptation. Reports **21.4% pass@1 on its LiveCodeBench interval**. Fixed or externally controlled output length unless using an appropriate variable-length method. |
| **[DiffuCoder-7B-cpGRPO](https://huggingface.co/apple/DiffuCoder-7B-cpGRPO)**; [repo and recipes](https://github.com/apple/ml-diffucoder), [paper](https://arxiv.org/abs/2506.20639), 2025. Weight licence **apple-amlr**; inspect its terms separately from the repository licence. | Code-focused masked diffusion, with coupled-GRPO. Model card reports +4.4 points on EvalPlus versus its preceding model. Good research baseline, but the Apple model licence may be material to deployment. |
| **[Nemotron-Labs-Diffusion-3B](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-3B)**; [repo](https://github.com/NVlabs/Nemotron-Labs-Diffusion), family release **19 May 2026**, NVIDIA Nemotron Open Model License. | Tri-mode model: autoregressive, block-diffusion, and diffusion draft/AR verification. A useful small, modern latency baseline; validate editing and fine-tuning rather than assuming either. Family also includes 8B/14B. Reported speed numbers on its card concern the **8B** model and DGX Spark/GB200, not a 4090. |
| **[CoDA-v0-Instruct](https://huggingface.co/Salesforce/CoDA-v0-Instruct)**; [repo](https://github.com/SalesforceAIResearch/CoDA), 2025 paper; **1.7B, CC BY-NC 4.0 weights**. | Code-focused, small, bidirectional diffusion model; the repository supplies TPU pretraining and GPU SFT infrastructure. Its **repository code is Apache-2.0, but its model weights are noncommercial**. The cited model card does not report numeric inference speed or a measured 24 GB recipe. |
| **[open-dcoder-0.5B](https://huggingface.co/fredzzp/open-dcoder-0.5B)**; 2025, Apache-2.0. | Small Qwen2-based masked code diffusion model with custom `diffusion_generate`; good for instrumentation and ablations, likely a capacity-constrained music editor. The card does not establish variable-length editing performance. |
| **[LLaDA-8B](https://github.com/ML-GSAI/LLaDA)**, released **14 February 2025**, MIT weights; [LLaDA 1.5](https://huggingface.co/GSAI-ML/LLaDA-1.5), announced **25 May 2025**, MIT. | General masked diffusion baselines. LLaDA’s maintainers explicitly warn that its original sampling can be slower than AR and that reducing steps can reduce quality. LLaDA 1.5 adds preference optimization, not a dedicated variable-length code editor. |
| **[LLaDA-MoE-7B-A1B](https://huggingface.co/inclusionAI/LLaDA-MoE-7B-A1B-Instruct)**, 2025, Apache-2.0. | Approximately 7B total/1B active; potentially interesting compute–quality trade-off, but still stores the full model. No established Strudel editing result. |
| **[LLaDA2.0-mini](https://huggingface.co/inclusionAI/LLaDA2.0-mini)**, 2025 paper, Apache-2.0. | Despite “mini,” **16B total, 1.4B active**. The card reports code benchmarks but no editing benchmark or 4090 memory requirement. Quantization/offload makes it an experiment, not the safe first pick. |
| **[dLLM](https://github.com/ZHZisZZ/dllm)**, Apache-2.0 library; [Qwen3-0.6B MDLM](https://huggingface.co/dllm-collection/Qwen3-0.6B-diffusion-mdlm-v0.1), [BD3LM](https://huggingface.co/dllm-collection/Qwen3-0.6B-diffusion-bd3lm-v0.1), and [ModernBERT-base-chat](https://huggingface.co/dllm-collection/ModernBERT-base-chat-v0.1). | Small Apache-licensed checkpoints and reproducible training/evaluation machinery. The Qwen3 card reports **30.5 HumanEval for MDLM versus 47.6 for BD3LM** under its setup. Useful for testing objectives and 4090 infrastructure, not guaranteed strong music editors. The library supports LoRA and diffusion-specific training, but its example configurations include multi-GPU runs. |
| [MDLM](https://github.com/kuleshov-group/mdlm) / [SEDD](https://github.com/louaaron/Score-Entropy-Discrete-Diffusion) | Foundational discrete-diffusion implementations, useful for objectives and controlled small models. MDLM code is Apache-2.0; check each checkpoint separately. Neither is an out-of-the-box instruction-following Strudel editor. |
| [Edit Flows](https://arxiv.org/abs/2506.09018), [dLLM implementation](https://github.com/ZHZisZZ/dllm), and [EditJumps](https://github.com/VisiumCH/editjumps) | Explicit insertion, deletion and substitution are conceptually attractive. However, the available EditJumps example targets **protein sequences**, not music code; treat these as research implementations, not a pretrained Strudel solution. |
| [DiffusionGemma](https://arxiv.org/html/2608.00146), [overview](https://gemma.ai/models/diffusiongemma/), launched **10 June 2026**, Apache-2.0 weights. | 25.2B total/3.8B active MoE. Its paper reports ~**1,500 tokens/s on an H100**, not a 4090. Too large to be the default for this hardware. |

**Editing interface matters more than the diffusion label.** In [a 2026 editing study](https://arxiv.org/html/2609.38257), autonomous exact search-and-replace achieved **23.3%** overall CanItEdit pass@1, versus **12.9%** locate-then-infill and **11.4%** rewrite. With *gold* locations, old-visible infilling reached **25.4%** on multi-span cases; predicted-location performance was much lower. The autonomous recipes were not fully matched, so this is not a universal ranking. It is strong evidence to evaluate **location selection separately from filling**.

### Closed comparison systems

| System | Availability and reported speed | Relevance |
|---|---|---|
| [Mercury 2](https://www.inceptionlabs.ai/blog/introducing-mercury-2), launched 24 February 2026; Mercury Coder and Mercury 3 also exist. | Closed weights. **Critical:** [Inception’s own wind-down notice](https://docs.inceptionlabs.ai/support/wind-down) says its API remains available through **28 December 2026**, after which requests stop and platform/data access is lost. | Short-lived hosted comparison only; do not make it an architectural dependency. |
| [Gemini Diffusion](https://deepmind.google/models/gemini-diffusion/) | Experimental closed demo; reports **1,479 sampling tokens/s**, excluding **0.84 s overhead**, on unspecified hardware. | Single-edit hosted baseline, not a local fine-tunable model. |
| [Seed Diffusion Preview](https://arxiv.org/html/2508.02193), announced 31 July 2025 | Closed preview; paper reports **2,146 tokens/s on H20 GPUs**. | Code and editing baseline where access permits. Its authors explicitly caution that speed comparisons with Mercury and Gemini use different conditions. |

### Diffusion fine-tuning and RL

| Method | What it offers | Published compute or practical caution |
|---|---|---|
| Masked SFT / FIM | Freeze or quantize the base, train adapters on masked target spans while retaining the surrounding code. Train the exact interface used at inference. | Start with batch 1, short contexts, gradient accumulation and checkpointing; treat 4090 success as an experiment. [dLLM](https://github.com/ZHZisZZ/dllm) and [NeMo’s diffusion SFT documentation](https://docs.nvidia.com/nemo/automodel/recipes-e2e-examples/dllm-fine-tuning) provide starting infrastructure, not a verified DreamOn-on-4090 command. |
| [d1 / diffu-GRPO](https://arxiv.org/html/2504.12216v2) | Adapts GRPO to masked diffusion using approximate likelihoods and group-relative rewards. | Its coding experiment used **four RTX A5000s**; its math setup used eight A100-80Gs. Do not assume its full recipe fits one 4090. |
| [Coupled-GRPO](https://arxiv.org/abs/2506.20639) | Complementary masks reduce variance in the diffusion training estimator. | Apple reports **8 H100s for ~40 hours**, 21K coding examples and 10 rollouts per condition. This is not a single-GPU recipe. |
| [wd1](https://github.com/xiaohangt/wd1) | Weighted, ratio-free policy optimization; avoids some noisy likelihood-ratio estimation. | Reported RL used **4 A100-80Gs**. The paper identifies theoretical qualifications around its negative-weight term. |
| [MDPO](https://github.com/autonomousvision/mdpo) | Trains against progressive denoising decisions closer to inference. | Paper uses **8 H100s**, group size 8 and 128-step rollouts; rewards were verifiable/static tasks, not music aesthetics. |
| Reward-weighted SFT / expert iteration | Sample a few candidates, execute and score them, retain diverse good edits, then run another adapter-SFT pass. | **Recommended first “RL-like” method** on one 4090. It is not equivalent to GRPO; explicitly retain diversity and a held-out reward suite. Generate rollouts offline and train at a separate time. |

## 4. Letting the model hear

**Recommendation:** begin with code, symbolic events and cheap measured audio features. Add an audio encoder only if a held-out ablation shows an improvement. The code tells the model intended events; it does **not** fully specify the heard result when samples, stochastic choices, engine versions, effects, external audio, clipping or previous state matter.

### Encoders and audio-language baselines

| Component | Role and licence/size where verified | Fit for this project |
|---|---|---|
| [LAION CLAP](https://huggingface.co/laion/clap-htsat-fused) | Approximately **0.2B**, Apache-2.0 model card; joint text/audio embeddings. | Low-cost prompt alignment and a possible frozen encoder. Do not interpret cosine similarity as a complete musical-quality score. |
| [MERT 95M](https://huggingface.co/m-a-p/MERT-v1-95M) / [330M](https://huggingface.co/m-a-p/MERT-v1-330M) | Music representation encoders; cards list **CC BY-NC 4.0**. | Music-specific features; useful experimental conditioner or offline metric, subject to noncommercial terms. |
| [MuQ / MuQ-MuLan](https://github.com/tencent-ailab/MuQ), [MuQ-MuLan checkpoint](https://huggingface.co/OpenMuQ/MuQ-MuLan-large) | Approximately **300M / 700M**; cited MuQ-MuLan weights **CC BY-NC 4.0**, code MIT. | Music representation and text–music alignment. The open checkpoint card warns it may not reproduce paper performance trained on larger data. |
| [Whisper](https://github.com/openai/whisper) | Speech-oriented encoder–decoder. | Useful as an architectural encoder and for speech, but do not assume optimal electronic-music understanding. |
| [BEATs](https://github.com/microsoft/unilm/tree/master/beats) | General audio representation; code states MIT. | General sound/event features, potentially less music-specific than MERT/MuQ. Audit checkpoint terms. |
| [EnCodec](https://github.com/facebookresearch/encodec) / [DAC](https://github.com/descriptinc/descript-audio-codec) | Neural codec representations. | Fine acoustic detail, but many tokens and no automatic guarantee of useful musical semantics. Audio *encoding* does not violate your no-audio-generation requirement. |
| [Qwen2-Audio-7B](https://huggingface.co/Qwen/Qwen2-Audio-7B-Instruct) | Apache-2.0 audio-language model. | Offline textual hearing report or teacher; not a diffusion code editor. |
| [Qwen2.5-Omni-7B](https://huggingface.co/Qwen/Qwen2.5-Omni-7B) | 7B multimodal model; Apache-2.0 named in card/licence. | Possible offline teacher; competing with an editor for a single GPU makes concurrent operation difficult. |
| [Qwen3-Omni-30B-A3B](https://huggingface.co/Qwen/Qwen3-Omni-30B-A3B-Instruct) | 30B total/3B active, Apache-2.0. | Strong external/offline comparator; MoE active size does not make all weights fit cheaply in 24 GB. |
| [Audio Flamingo 3](https://huggingface.co/nvidia/audio-flamingo-3) / [Music Flamingo](https://huggingface.co/nvidia/music-flamingo-hf) | Music Flamingo card lists **8B** and NVIDIA OneWay **noncommercial** terms; AF3 also has noncommercial terms. | Music Flamingo is a useful music-understanding teacher; its card gives conflicting 10- versus 20-minute limits, so verify the implementation. |
| [SALMONN-7B](https://huggingface.co/tsinghua-ee/SALMONN-7B) | Speech/audio/music input; card lists Apache-2.0. | Audio-language baseline, not demonstrated here as a Strudel editor. |
| [MU-LLaMA](https://github.com/shansongliu/MU-LLaMA) | Music-understanding LLaMA-based research system. | A music-specific teacher; review base-model and checkpoint terms separately. |
| [Kimi-Audio](https://github.com/MoonshotAI/Kimi-Audio) | 7B audio foundation model family. | Audio-understanding baseline; check the exact checkpoint licence and music-task performance. |
| [Gemma 3n](https://ai.google.dev/gemma/docs/gemma-3n) | On-device multimodal family with audio input; Gemma terms apply. | Possible compact report generator, but verify music rather than speech-only performance. |

### Conditioning a diffusion editor

| Design | Implementation |
|---|---|
| Cheap initial state | Give the editor current code, cycle position, event histogram, onset density, loudness, peak, spectral balance and a compact history of previous changes. |
| Learned soft tokens | Freeze an audio encoder; encode the last aligned 4–16 bars; pool/subsample its time frames; train a small projector into the diffusion model’s embedding dimension. Insert a fixed number of **unmasked conditioning tokens** before the code/target region. |
| Training | First train the projector on paired rendered code/audio and event-description tasks. Then jointly train projector plus LoRA on before/after examples, masking only the output target according to the model’s diffusion objective. |
| Avoid leakage | The audio window must end before the proposed edit; split by composition/author. Match live and training sample banks, engine versions and loudness. |
| Ablation | Compare **code only**, **code + symbolic/handcrafted features**, **code + audio embeddings**, and **audio only**, on the same held-out edits and compute budget. |

There is a direct diffusion-audio precedent: [DIFFA-2](https://arxiv.org/html/2601.23161) combines an LLaDA-8B backbone with frozen Whisper-Large-V3 and semantic/acoustic adapters; it reports 8.77B total parameters and 99M trainable parameters. Its [code](https://github.com/NKU-HLT/DIFFA) was released in March 2026. It is a **general audio-understanding model**, not an established music-to-Strudel editor.

For cross-modal architecture ideas, [LLaDA-V](https://github.com/ML-GSAI/LLaDA-V), [MMaDA](https://github.com/Gen-Verse/MMaDA), [Dimple](https://github.com/yu-rp/Dimple), and [LaViDa](https://github.com/jacklishufan/LaViDa) show vision–diffusion integration. **They do not by themselves prove music-audio conditioning.** By contrast, [AutoSynth](https://arxiv.org/html/2610.10774) and [DDSynth-RL](https://arxiv.org/html/2608.03032) support the narrower proposition that hearing is useful for inferring synthesizer programs or matching rendered sound; they do not prove that audio improves an editor already given its complete source code.

## 5. Reward and evaluation

### Automatic measures

| Measure | What it can tell you | Main limitation |
|---|---|---|
| [Audiobox Aesthetics](https://huggingface.co/facebook/audiobox-aesthetics) | CC BY 4.0 model predicts content enjoyment/usefulness and production quality/complexity. | These are learned proxies, not listener-free ground truth. Production complexity is not necessarily good music. |
| [SongEval](https://github.com/ASLP-lab/SongEval) | Benchmark of **2,399 full-length songs, 140.32 hours**, with multi-axis annotations. | Primarily song-oriented; screening emphasized vocals. Transfer to instrumental live-coded loops is uncertain. |
| [LAION music-aesthetics](https://huggingface.co/laion/music-aesthetics) | CC BY 4.0 scorer predicting naturalness, clarity, musicality, coherence and memorability. | Card gives no benchmark results; audit domain fit and model dependencies. |
| CLAP / MuQ-MuLan | Text–audio or music–text similarity to a style brief. | Can reward generic genre cues rather than the requested structure. Licences and genre coverage differ. |
| [FAD and `fadtk`](https://github.com/microsoft/fadtk) | Distribution-level comparison against a specified reference set, with multiple embedding choices and FAD∞ support. | Standard FAD is sensitive to sample size, embeddings and reference selection; it is not naturally a reliable single-transition reward. |
| [KAD](https://github.com/YoonjinXD/kadtk) | Kernel/MMD-based distribution comparison without FAD’s Gaussian assumption. | Still depends on embeddings, reference population and sample count; use as an aggregate evaluation. |
| [MAD / MAUVE-audio](https://github.com/i-need-sleep/mad) | MAUVE divergence on MERT features. In [one study](https://arxiv.org/html/2503.16669), MusicPrefs ranking correlation was **τ = 0.62, p = 0.07**, versus 0.14 for the tested FAD variants. | The result was not significant at 0.05; authors do **not** recommend replacing human evaluation. The MERT weights have noncommercial terms. |
| Symbolic event metrics | Onset density and timing, rests, syncopation, pitch range, scale/chord fit, polyphony, instrument balance, repeated motifs and event-level edit distance. | Prefer **target ranges**, not monotonic “more is better”; otherwise the model learns dense notes or simplistic theory compliance. |
| Long-form structure | Multi-scale self-similarity matrices, recurrence of motifs, section durations, information rate or compression, instrument turnover, similarity to earlier segments. | Neither maximum novelty nor minimum repetition is musical structure. Compression and embedding metrics can reward pathological loops or noise. |
| Transition quality | Beat-aligned loudness, true-peak and spectral jumps; onset phase; tempo/key discontinuity; voice and motif continuity; tail overlap. | Smoothness alone rewards no change. Measure both abruptness **and** meaningful evolution. |
| [MusicRL](https://arxiv.org/abs/2402.04229) | Demonstrates RL from human preferences for a music generator. | It optimizes an **audio-generative** system, unlike your proposed architecture. It motivates preference modelling, not a ready-made Strudel reward. |

### A concrete composite reward

Render the outgoing segment and each candidate with the **same assets and random seeds**, including the transition and effect tail. Normalize component scores to \([0,1]\) using held-out, genre-stratified calibration.

First apply hard gates: reject unsafe code, parse/runtime failures, missing required assets, timeouts, excessive event rates, sustained silence when not requested, clipping, or failure to meet the playback deadline. Then score valid candidates:

\[
R = 0.20A + 0.20M + 0.20T + 0.15N + 0.10S + 0.10Q + 0.05E.
\]

| Term | Operational definition |
|---|---|
| \(A\): brief alignment | Ensemble of prompt–audio similarity and explicit constraints such as tempo range and required instruments. |
| \(M\): musical/event health | Target-band scores for onset density, polyphony, rhythmic stability, pitch/register and layer balance—not rewards for maximizing them. |
| \(T\): transition | Penalize beat-aligned loudness/true-peak and spectral jumps, lost tails, phase errors and unwanted tempo/key discontinuities; allow intentional breaks when requested. |
| \(N\): bounded novelty | Reward a moderate distance from recent symbolic and audio histories; penalize both duplicates and extreme unrelated changes. |
| \(S\): longer structure | Reward recurrence and development of motifs and sections over minutes, rather than only local novelty. |
| \(Q\): audio quality | A clipped, calibrated ensemble of technical audio checks and one or more aesthetic predictors; cap its contribution. |
| \(E\): edit discipline | Reward a small, unambiguous patch that satisfies the requested change and preserves unaffected layers; allow larger edits when the plan calls for them. |

The weights are **proposed starting values**, not validated scientific constants. Explicitly include a no-op option, but impose a long-horizon stagnation cost when an evolving set was requested. Keep a separate, unoptimized evaluation suite: otherwise the agent can learn to exploit the same aesthetic model, make everything louder, reproduce a narrow genre, loop a safe pattern, or game novelty with noise.

### Evaluation protocol

| Evaluation | Report |
|---|---|
| Code and safety | Parse, sandbox, render and runtime success; timeouts; unknown samples; invalid patches; unsafe-operation attempts; rollback rate. |
| Editing | Exact patch application, unnecessary changes, layer preservation, insertion/deletion accuracy, and success under intentionally underspecified requests. |
| Realtime | On the actual 4090: p50/p95/p99 end-to-end proposal latency, GPU peak memory, missed musical deadlines, CPU load and glitches—not tokens/s alone. |
| Music and transitions | Aggregate measures above at 30-second, 5-minute and hour scales, over multiple seeds and styles. Include silence, clipping, tempo drift and repeated-section rates. |
| Long-run survival | Several unattended runs of at least hours; track novelty and quality trajectories, resource leaks, recovery, sample failures and cumulative repetition. |
| Human comparison when feasible | Blind, level-matched A/B tests and performer interviews. Research such as [Swarm Syntax](https://nime.org/proceedings/2026/nime2026_171.html) also evaluates visibility, agency and co-performance; automated metrics cannot establish those properties. |

## Recommended architecture and ranked shortlist

```text
Pinned Strudel player + sample bank + cycle clock
       │
       ├── code, event trace, audio features, section/history state
       ▼
Planner / locator → bounded candidate patches → diffusion infiller
       │
       ▼
isolated JS worker → parse / limits / finite offline render → score
       │
       ├── reject or repair; retain last known-good revision
       ▼
queue atomic update at a musical cycle boundary → monitor → rollback
```

Run the live engine independently of the model. Restrict candidate execution with an OS/container sandbox, resource limits, no credentials and no network by default; a JavaScript parser or browser tab alone is not a security sandbox. Preserve sample, effect and random-state information, and test whether a proposed hot swap resets phase or tails. Use a short crossfade only where it does not double-trigger events or conceal a bad transition.

| Rank | Base | Why |
|---:|---|---|
| 1 | [DreamOn-v0-7B](https://huggingface.co/Dream-org/DreamOn-v0-7B) | Best direct match for **variable-length code infilling**; pair with an explicit locator and no-op training. Its 2,048-token context is the principal practical constraint. |
| 2 | [Stable-DiffCoder-8B](https://huggingface.co/ByteDance-Seed/Stable-DiffCoder-8B-Base) | Strong code results, explicit base-model FIM, 8K context and MIT licence; test whether its editing interface beats DreamOn on your own patches. |
| 3 | [Dream-Coder-7B](https://huggingface.co/Dream-org/Dream-Coder-v0-Instruct-7B) | Code-specialized Apache-licensed baseline and natural comparator to DreamOn. |
| 4 | [Nemotron-Labs-Diffusion-3B](https://huggingface.co/nvidia/Nemotron-Labs-Diffusion-3B) | Smaller modern baseline with more memory headroom; test code-edit quality and the NVIDIA licence. |
| 5 | [CoDA-1.7B](https://huggingface.co/Salesforce/CoDA-v0-Instruct) | Small and code-focused, but its **noncommercial weight licence** is a deployment constraint. |
| 6 | [open-dcoder-0.5B](https://huggingface.co/fredzzp/open-dcoder-0.5B) or [dLLM Qwen3-0.6B](https://huggingface.co/dllm-collection/Qwen3-0.6B-diffusion-bd3lm-v0.1) | Cheap baselines for testing the full system and reward loop; expect to verify capacity carefully. |

**First milestone:** with no audio encoder and no online RL, train or adapt one editor on permission-cleared edit pairs; generate four candidate patches every 8–16 bars; validate and offline-render them; commit only the best valid candidate before its deadline. Measure it against an autoregressive Strudel infiller and a simple rule-based mutation system before adding multimodal conditioning.

## Sources


