<!-- DRAFT for Alex. Nothing is uploaded before Alex has read this and said yes (CLAUDE.md, Rules).
Open for Alex: the licence (the front matter proposes AGPL-3.0, because the answers come from the Strudel docs), whether
the permission of 20 December covers publishing weights (the Strudel team, asked by Alex), and OpenAI's terms. -->
---
license: agpl-3.0
base_model: unsloth/Qwen4-35B-A3B-GGUF
library_name: llama.cpp
pipeline_tag: text-generation
tags: [strudel, live-coding, tidalcycles, music, lora, gguf]
---

# evercycle-qwen4-35b-a3b-lora: a LoRA for writing Strudel live-coding music

An adapter for Qwen4-35B-A3B that edits running programs of [Strudel](https://strudel.cc), the JavaScript live-coding
language for music. Given a program and a direction ("dark techno, more bass"), it writes one edit, as a list of
calls. It was made for evercycle, a system that plays endless electronic music by editing one program over and over.

This is not an official Strudel project.

## What it does better than the base model, and what it does not

Measured on 22 and 23 December 2026 with the very GGUF named below, thinking off, at full strength.

**In a set**: 60 edits from each of four openings that it never saw (jungle, ambient, techno, house), no layer over 15 calls.

| | adapter alone | adapter, silent layers sent back | base model with a 3,400-token guide |
|---|---|---|---|
| edits that played | 235 of 240 | 239 of 240 | 224 of 237 |
| played as first written | 82% | 80% | 64% |
| functions brought in that the guide does not name, in each set | 22 to 33 | 16 to 25 | 0 or 1 |
| versions with a layer that plays nothing | **33%** | 0% | 0% |
| edits too small to hear | **30%** | 16% | 8% |

"Alone": a refused edit goes back to the adapter with the reason. In the second column an edit is also refused when a layer
it touches plays nothing, and the base model writes refused edits again. Most first refusals of the base model are layers over
15 calls, which it was only told about; the adapter's answers were capped by the schema (below).

**Asked about functions**: 325 documented functions, three answers each, the guide in front.

| | this adapter | base model |
|---|---|---|
| finds a function from its description, among the 199 the guide does not name | 30 | 4 |
| ... among the 126 it names | 67 | 68 |
| uses a function correctly when it is named, of 325 | 208 | 184 |
| calls a function that does not exist, asked for one the guide does not name | 23% | 11% |

Know this before you use it:

- **It makes up functions more often than the base model** when it is asked for something rare. Run its code before you believe it.
- **Some of its layers are silent.** It uses rarer functions and sometimes feeds them the wrong kind of value: the
  program runs and one part of it plays nothing. Check each layer by itself for events, and send the edit back.
- **The base model brings in more functions when it is shown them.** With three cards of the documentation in every
  request it brought in 58 to 64 a set (226 of 240 edits played). The adapter needs neither cards nor guide.
- Of 199 rarer functions it still finds only 30 from a description.
- No listener has compared its music with the base model's. The numbers say that edits run, not that they are good. FILL after Alex has listened.

## Files and the base model

The adapter belongs to one file: `UD-Q4_K_XL` of `unsloth/Qwen4-35B-A3B-GGUF`, commit `3260a77` (36.2 GB). It was trained on
those very quantised weights. Other quantisations of Qwen4-35B-A3B may work and were not tried.

It runs with a `llama-server` that knows Qwen4. Tested with the one that Ollama 0.40.21 ships, on an RTX 4090 (24 GB) with
46 GB of RAM: 3 to 6 seconds an edit.

```
hf download unsloth/Qwen4-35B-A3B-GGUF --revision 3260a77 --include "UD-Q4_K_XL/*" --local-dir base
llama-server -m base/UD-Q4_K_XL/Qwen4-35B-A3B-UD-Q4_K_XL-00001-of-00002.gguf --lora evercycle-qwen4-35b-a3b-lora-q8_0.gguf \
    -c 16384 -np 1 --jinja --port 8090
```

The `llama-server` inside Ollama (`/usr/local/lib/ollama/`) finds the GPU only when `GGML_BACKEND_PATH` names its `libggml-cuda.so`.
Leave about 1 GB of GPU memory free: with an adapter on it the server stopped with a CUDA error when it had less.

## How to ask

One user message, **no system message** and **thinking off** (`"chat_template_kwargs": {"enable_thinking": false}`): that is
how it was trained. A guide or a list of functions in front of the request makes it use only what is on the list.

```python
import json, urllib.request

REQUEST = """\
The program that plays now. Layers are numbered; [0] holds the tempo and shared values.

[0]
setcpm(132/4)

[1]
// kick
$: s("bd*4").bank("RolandTR909").gain(1).duckorbit(2).duckattack(0.1).duckdepth(0.8)

[2]
// bass
$: note("a1*8").s("sawtooth").lpf(sine.range(120,500).slow(8)).lpq(12).decay(0.1).sustain(0).gain(0.6).orbit(2)

[3]
// stab
$: chord("<Am7 Dm7>").voicing().s("supersaw").struct("~ x ~ ~ x ~ ~ ~").lpf(1200).decay(0.2).sustain(0).gain(0.3).orbit(2)

It is 361 characters in 3 layers; a program holds at most 3500 characters and 6 layers. A layer may chain at most 12 calls: replace calls rather than add to a layer that is near that.
Edits made so far, oldest first: bass: slower filter sweep.

Direction. Style: techno (126-140 bpm; four-on-the-floor kick, off-beat hats, a hypnotic bass or synth loop that evolves through filter and rhythm, little harmony). Key: A:minor; keep key and tempo unless the instruction says otherwise.
Instruction from the person steering the set, above everything else: "make the stab move more"
Size of the edit: one layer: each edit rewrites the pattern or the sound of one layer, or adds or removes one layer.

Write 1 edit of this program. It goes straight into the music at the next 4-bar line: nobody hears it first and there is no other candidate, so it must sound right as written, keep the groove going and be heard as a change by someone who knows the loop. Change what a part plays, how it sounds, or whether it plays at all; vary the kind of change from one edit to the next. An edit gives each layer it touches as its name and the whole list of its calls, in order: the first call makes the pattern and every other one follows it, so `$: s("bd*4").gain(0.8)` is s with "bd*4" and then gain with 0.8. An empty list removes a layer."""
call = {"type": "object", "properties": {"fn": {"type": "string"}, "args": {"type": "string"}}, "required": ["fn", "args"]}
change = {"type": "object", "properties": {"layer": {"type": "integer"}, "name": {"type": "string"}, "calls": {"type": "array", "maxItems": 12, "items": call}},
          "required": ["layer", "name", "calls"]}
edit = {"type": "object", "properties": {"note": {"type": "string"}, "changes": {"type": "array", "items": change}}, "required": ["note", "changes"]}
schema = {"type": "object", "properties": {"edits": {"type": "array", "maxItems": 1, "items": edit}}, "required": ["edits"]}
body = {"messages": [{"role": "user", "content": REQUEST}], "max_tokens": 1500, "chat_template_kwargs": {"enable_thinking": False},
        "response_format": {"type": "json_schema", "json_schema": {"name": "edit", "strict": True, "schema": schema}}}
req = urllib.request.Request("http://127.0.0.1:8090/v1/chat/completions", json.dumps(body).encode(), {"Content-Type": "application/json"})
answer = json.loads(json.load(urllib.request.urlopen(req))["choices"][0]["message"]["content"])["edits"][0]
print("//", answer["note"])
for c in answer["changes"]:
    chain = ".".join(f"{x['fn']}({x['args']})" for x in c["calls"])
    print(f"// {c['name']}\n$: {chain}" if chain else f"// layer {c['layer']} is removed")
```

It printed:

```
// stab: filter sweep + phaser movement
// stab
$: chord("<Am7 Dm7>").voicing().s("supersaw").struct("~ x ~ ~ x ~ ~ ~").lpf(saw.range(400,1800).slow(6)).phaser(2).phasercenter("<600 1200 2400>").decay(0.2).sustain(0).gain(0.3).orbit(2)
```

Hold the answer to a JSON schema (`response_format`) with `maxItems` on `calls`, and no layer gets longer than you want.
It answers plain questions as well ("How do I make a filter open on every note?"), in the form of a documentation card.

## Training

2,521 rows, 3 epochs, rank 16 on the attention and gated delta net layers, learning rate 2e-4, 1 hour 44 minutes on one RTX 4090 with
[Unsloth](https://unsloth.ai). Loss on held-out edits 0.52 before and 0.26 after; on held-out questions 2.85 and 0.26.

| rows | | where the text comes from |
|---|---|---|
| questions about a function | 1,486 | questions written by an OpenAI model (`gpt-6.1-terra`), answers from the Strudel documentation |
| edits of a running program | 835 | Qwen4-35B-A3B itself, which saw three cards of the documentation with every request; the cards are left out of the rows |
| a refused edit, the reason, and the edit that played | 200 | the same, and the messages of the Strudel engine |

Every edit was run in Strudel, and kept only if it played, had no silent layer and moved the sound audibly. No artist's
music and no community pattern is in the training data.

The Strudel documentation is AGPL-3.0-or-later; Qwen4 is Apache 2.0. Strudel is by Felix Roos and the Strudel contributors
(https://codeberg.org/uzu/strudel).
