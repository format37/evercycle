"""Small masked diffusion language models with a fixed canvas: the hole is a run of mask tokens
that is denoised in place with the code on both sides visible.

`MaskedLM` wraps a causal-LM architecture used bidirectionally (the checkpoints here are Qwen2 or
Qwen3 weights trained that way), so the stock transformers classes load them and no remote code
runs. It is shared by the adapters below and by training (train.py).
"""

from __future__ import annotations

import math
from pathlib import Path

from .base import Infiller, error_line, trim

ARCH = {"qwen2": "Qwen2ForCausalLM", "qwen3": "Qwen3ForCausalLM"}


class MaskedLM:
    def __init__(self, path: str, arch: str = "qwen2", shift: bool = True, mask_token: str = "<M>", pad_token: str = "<|endoftext|>",
                 device: str = "cuda", dtype: str = "bfloat16", adapter: str | None = None, quantize: bool = False,
                 foreign_config: bool = False, expand_token: str | None = None):
        import torch
        import transformers

        self.torch = torch
        self.tok = transformers.AutoTokenizer.from_pretrained(path, trust_remote_code=False)
        cls = getattr(transformers, ARCH[arch])
        kw = {"dtype": getattr(torch, dtype)}
        if quantize:  # 4-bit base for LoRA training and for leaving VRAM to the critics
            kw["quantization_config"] = transformers.BitsAndBytesConfig(
                load_in_4bit=True, bnb_4bit_quant_type="nf4", bnb_4bit_use_double_quant=True, bnb_4bit_compute_dtype=torch.bfloat16)
            kw["device_map"] = {"": device}
        if foreign_config:
            # The checkpoint's config names a custom class but the weights are a plain Qwen2 stack:
            # rebuild a stock config from the shared fields, so no remote code is needed.
            import json

            from huggingface_hub import hf_hub_download

            raw = json.loads(Path(hf_hub_download(path, "config.json") if not Path(path).is_dir() else Path(path) / "config.json").read_text())
            skip = {"architectures", "auto_map", "model_type", "transformers_version", "torch_dtype", "dtype"}
            kw["config"] = cls.config_class(**{k: v for k, v in raw.items() if k not in skip})
        self.model = cls.from_pretrained(path, **kw)
        if not quantize:
            self.model = self.model.to(device)
        # Sampling here never goes through `generate`; the shipped settings are for another sampler and do not validate.
        self.model.generation_config = transformers.GenerationConfig()
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(self.model, adapter)
        self.shift = shift  # Dream-style checkpoints predict token i at position i - 1
        self.mask_id = self.tok.convert_tokens_to_ids(mask_token)
        self.pad_id = self.tok.convert_tokens_to_ids(pad_token)
        self.expand_id = self.tok.convert_tokens_to_ids(expand_token) if expand_token else None
        self.device = device

    def encode(self, text: str) -> list[int]:
        return self.tok.encode(text, add_special_tokens=False)

    def _parts(self):
        m = self.model.get_base_model() if hasattr(self.model, "get_base_model") else self.model  # unwrap PEFT
        return m.model, m.lm_head

    def hidden(self, x, keys=None):
        """Final hidden states with bidirectional attention. `keys` marks real tokens (False for
        batch padding)."""
        torch = self.torch
        b, n = x.shape
        dtype = next(self.model.parameters()).dtype
        attn = torch.zeros(b, 1, n, n, dtype=dtype, device=x.device)  # an explicit 4D mask switches the causal mask off
        if keys is not None:
            attn = attn.masked_fill(~keys[:, None, None, :], torch.finfo(dtype).min)
        return self._parts()[0](input_ids=x, attention_mask=attn).last_hidden_state

    def logits_at(self, x, sel, keys=None):
        """Vocabulary logits for the selected positions only, in row-major order like x[sel].
        The output layer is the expensive part (150k tokens wide), so it never runs on the
        whole sequence. Position 0 cannot be selected on a shifted model."""
        torch = self.torch
        h = self.hidden(x, keys)
        if self.shift:
            sel = torch.cat([sel[:, 1:], torch.zeros_like(sel[:, :1])], dim=1)
        return self._parts()[1](h[sel])

    def logits(self, x, keys=None):
        """Logits for every position, aligned with the input: row i scores the token at position i."""
        torch = self.torch
        out = self._parts()[1](self.hidden(x, keys))
        return torch.cat([out[:, :1], out[:, :-1]], dim=1) if self.shift else out

    def _pad_rules(self, x, spans):
        """Keep the pads of each canvas a suffix. A pad that is already in place fills everything
        to its right; a pad may only be written directly after decided tokens and never before
        code that is already written. Without this, confidence-ordered unmasking commits the easy
        pads first and the code that should have preceded them is cut off mid-expression.
        Returns a mask of positions where a pad is allowed right now."""
        torch = self.torch
        allowed = torch.zeros_like(x, dtype=torch.bool)
        for row, (lo, hi) in enumerate(spans):
            c = x[row, lo:hi]
            pads = (c == self.pad_id).nonzero()
            if len(pads):
                c[int(pads[0]) :] = self.pad_id
            content = ((c != self.pad_id) & (c != self.mask_id)).nonzero()
            first_free = int(content[-1]) + 1 if len(content) else 1  # at least one token of content
            decided = c != self.mask_id
            ok = torch.zeros_like(decided)
            ok[1:] = decided[:-1]
            ok[:first_free] = False
            allowed[row, lo:hi] = ok
        return allowed

    def denoise(self, x, keys=None, steps: int = 24, temperature: float = 0.7, top_p: float = 0.95, alg: str = "entropy",
                alg_temp: float = 0.0, ban: tuple[int, ...] = (), spans: list[tuple[int, int]] | None = None,
                window: int = 0, per_step: int = 1):
        """Fill every mask token in x, most confident positions first.

        Without `window`, all masks compete and the work is spread over `steps` passes (the
        usual masked-diffusion sampler). With `window` > 0 only the first `window` masks of each
        row are candidates and `per_step` of them are written per pass, so a block grows from the
        left with both sides in view and ends at its first pad. `spans` gives each row's canvas
        (start, end) when the canvas may end in pads."""
        torch = self.torch
        x = x.clone()
        passes = steps if not window else x.shape[1]
        for i in range(passes):
            pad_ok = self._pad_rules(x, spans) if spans else None
            masked = x == self.mask_id
            left = masked.sum(dim=1)
            if int(left.max()) == 0:
                break
            if window:  # only the first `window` masks of a row can be written: score just those
                masked = masked & (masked.cumsum(dim=1) <= window)
            logits = self.logits_at(x, masked, keys).float()  # (candidate positions, vocab)
            for t in (self.mask_id, *ban):
                logits[:, t] = -1e9
            if pad_ok is not None:
                logits[~pad_ok[masked], self.pad_id] = -1e9
            if temperature > 0:
                logits = logits / temperature
            probs = torch.softmax(logits, dim=-1)
            if top_p < 1:
                sp, si = probs.sort(dim=-1, descending=True)
                sp = sp.masked_fill(sp.cumsum(-1) - sp > top_p, 0.0)
                probs = torch.zeros_like(probs).scatter_(-1, si, sp)
                probs = probs / probs.sum(-1, keepdim=True)
            x0 = torch.multinomial(probs, 1).squeeze(-1) if temperature > 0 else probs.argmax(-1)
            if alg == "entropy":
                c = (probs * torch.log(probs.clamp_min(1e-10))).sum(-1)
            else:  # confidence of the sampled token
                c = probs.gather(-1, x0[:, None]).squeeze(-1)
            if alg_temp > 0:
                c = c + alg_temp * -torch.log(-torch.log(torch.rand_like(c).clamp_min(1e-10)))
            conf = torch.full(x.shape, -float("inf"), device=x.device)
            conf[masked] = c
            cand = torch.full_like(x, self.mask_id)
            cand[masked] = x0
            for row in range(x.shape[0]):
                n = int(left[row])
                k = min(n, per_step, window) if window else math.ceil(n / (steps - i))
                if k > 0:
                    idx = conf[row].topk(k).indices
                    x[row, idx] = cand[row, idx]
        if spans:
            self._pad_rules(x, spans)
            x[x == self.mask_id] = self.pad_id  # only when the passes ran out
        return x

    def denoise_dynamic(self, rows: list[list[int]], spans: list[tuple[int, int]], max_new: int = 192, per_step: int = 1,
                        temperature: float = 0.6, top_p: float = 0.92, alg_temp: float = 0.0, max_steps: int | None = None) -> list[list[int]]:
        """DreamOn-style denoising with a hole that changes size: a mask may resolve to the
        expand token (it becomes two masks) or to the pad token (the mask is deleted).
        `spans[i]` is the (start, end) of the hole in `rows[i]`; returns the hole contents.
        Rows are denoised together, each at its own length."""
        torch = self.torch
        rows = [list(r) for r in rows]
        lo = [a for a, _ in spans]
        size = [b - a for a, b in spans]
        budget = [2 * max_new] * len(rows)
        live = list(range(len(rows)))
        for _ in range(max_steps or 4 * max_new):
            live = [i for i in live if self.mask_id in rows[i][lo[i] : lo[i] + size[i]]]
            if not live:
                break
            width = max(len(rows[i]) for i in live)
            x = torch.full((len(live), width), self.pad_id, dtype=torch.long, device=self.device)
            keys = torch.zeros((len(live), width), dtype=torch.bool, device=self.device)
            for j, i in enumerate(live):
                x[j, : len(rows[i])] = torch.tensor(rows[i], device=self.device)
                keys[j, : len(rows[i])] = True
            masked = (x == self.mask_id) & keys
            logits = self.logits_at(x, masked, keys).float()
            logits[:, self.mask_id] = -1e9
            counts = masked.sum(dim=1).tolist()
            full = torch.tensor([size[i] >= max_new or budget[i] <= 0 for i in live], device=self.device)
            if self.expand_id is not None:
                row_of = torch.repeat_interleave(torch.arange(len(live), device=self.device), torch.tensor(counts, device=self.device))
                logits[full[row_of], self.expand_id] = -1e9
            if temperature > 0:
                logits = logits / temperature
            probs = torch.softmax(logits, dim=-1)
            if top_p < 1:
                sp, si = probs.sort(dim=-1, descending=True)
                sp = sp.masked_fill(sp.cumsum(-1) - sp > top_p, 0.0)
                probs = torch.zeros_like(probs).scatter_(-1, si, sp)
                probs = probs / probs.sum(-1, keepdim=True)
            x0 = torch.multinomial(probs, 1).squeeze(-1) if temperature > 0 else probs.argmax(-1)
            conf = (probs * torch.log(probs.clamp_min(1e-10))).sum(-1)  # negative entropy
            if alg_temp > 0:
                conf = conf + alg_temp * -torch.log(-torch.log(torch.rand_like(conf).clamp_min(1e-10)))
            pos = masked.nonzero()[:, 1].tolist()
            x0, conf = x0.tolist(), conf.tolist()
            at = 0
            for j, i in enumerate(live):
                n = counts[j]
                order = sorted(range(at, at + n), key=lambda q: -conf[q])[:per_step]
                # Apply right to left, so earlier positions stay valid while the row changes length.
                for q in sorted(order, key=lambda q: -pos[q]):
                    p, t = pos[q], x0[q]
                    if t == self.pad_id:
                        del rows[i][p]
                        size[i] -= 1
                    elif t == self.expand_id:
                        rows[i][p : p + 1] = [self.mask_id, self.mask_id]
                        size[i] += 1
                        budget[i] -= 1
                    else:
                        rows[i][p] = t
                at += n
        return [[t for t in rows[i][lo[i] : lo[i] + size[i]] if t != self.mask_id] for i in range(len(rows))]


CANVASES = {
    # untuned checkpoints fill every position, so they get several sizes; tuned ones pad the tail
    False: {"layer": (32, 48, 64, 96), "string": (8, 16, 24), "chain": (16, 32, 48), "number": (4, 8)},
    True: {"layer": (96, 64, 128), "string": (32, 16), "chain": (64, 48), "number": (16,)},
}


class CanvasInfiller(Infiller):
    """prefix + [MASK] * L + suffix, one row per candidate, denoised together."""

    defaults: dict = {}

    def __init__(self, path: str | None = None, canvases: dict | None = None, steps: int | None = None,
                 temperature: float = 0.7, top_p: float = 0.95, alg: str = "entropy", alg_temp: float = 0.0,
                 max_context: int = 1024, batch: int = 8, device: str = "cuda", adapter: str | None = None,
                 window: int | None = None, per_step: int = 1, **lm):
        import json

        args = {**self.defaults, **lm}
        path = path or args["path"]
        spec = Path(path) / "spec.json"
        self.tuned = spec.exists()  # written by train.py next to the weights
        if self.tuned:
            saved = json.loads(spec.read_text())
            args.update({k: saved[k] for k in ("arch", "shift", "mask_token") if k in saved})
        self.lm = MaskedLM(path, device=device, adapter=adapter, **{k: v for k, v in args.items() if k != "path"})
        self.lm.model.eval()
        self.canvases = {**CANVASES[self.tuned], **(canvases or {})}
        self.steps = steps
        self.temperature, self.top_p, self.alg, self.alg_temp = temperature, top_p, alg, alg_temp
        self.max_context, self.batch = max_context, batch
        # Tuned checkpoints write a block from the left through a small window: with every position
        # open at once they commit tokens near the end of the canvas first and then have to fill
        # the gap. Untuned ones keep the plain sampler they were trained with.
        self.window = (4 if self.tuned else 0) if window is None else window
        self.per_step = per_step

    def _context(self, prefix: str, suffix: str, room: int) -> tuple[list[int], list[int]]:
        pre, suf = self.lm.encode(prefix), self.lm.encode(suffix)
        if len(pre) + len(suf) > room:  # keep the start of the program and the text nearest the hole
            keep_suf = min(len(suf), room // 3)
            head = pre[:48]
            suf = suf[:keep_suf]
            pre = head + pre[48:][-(room - keep_suf - len(head)):]
        return pre, suf

    def _denoise(self, pre: list[int], canvases: list[list[int]], suf: list[int]) -> list[list[int]]:
        """Fill the masks of each canvas; returns the canvases, pads included."""
        torch, lm = self.lm.torch, self.lm
        out: list[list[int]] = []
        for start in range(0, len(canvases), self.batch):
            group = canvases[start : start + self.batch]
            rows = [pre + c + suf for c in group]
            width = max(len(r) for r in rows)
            x = torch.full((len(rows), width), lm.pad_id, dtype=torch.long, device=lm.device)
            keys = torch.zeros((len(rows), width), dtype=torch.bool, device=lm.device)
            for i, r in enumerate(rows):
                x[i, : len(r)] = torch.tensor(r, device=lm.device)
                keys[i, : len(r)] = True
            most = max(sum(t == lm.mask_id for t in c) for c in group)
            spans = [(len(pre), len(pre) + len(c)) for c in group] if self.tuned else None
            with torch.no_grad():
                y = lm.denoise(x, keys, steps=max(1, min(most, self.steps or most)), temperature=self.temperature, top_p=self.top_p,
                               alg=self.alg, alg_temp=self.alg_temp, spans=spans, window=self.window, per_step=self.per_step)
            out += [y[i, len(pre) : len(pre) + len(c)].tolist() for i, c in enumerate(group)]
        return out

    def _text(self, canvas: list[int], kind: str, prefix: str) -> str:
        return trim(self.lm.tok.decode([t for t in canvas if t != self.lm.pad_id], skip_special_tokens=True), kind, prefix)

    def _remask_from(self, canvas: list[int], fill: str, line: int | None) -> list[int]:
        """The canvas with everything from line `line` of the fill onwards masked again (the
        second half when the check named no place). Tokens before it stay as they are."""
        lm = self.lm
        content = [t for t in canvas if t != lm.pad_id]
        raw = lm.tok.decode(content, skip_special_tokens=True)
        skipped = raw[: len(raw) - len(raw.lstrip("\n"))].count("\n")  # trim() drops leading blank lines
        cut = len(content) // 2
        if line is not None:
            at, cut = 0, len(content)
            for i, t in enumerate(content):
                if at >= line + skipped:
                    cut = i
                    break
                at += lm.tok.decode([t]).count("\n")
            if line == 0:
                cut = min(cut, max(1, len(content) // 3))  # an error on the first line: keep its start
        cut = max(1, min(cut, len(canvas) - 1))
        return canvas[:cut] + [lm.mask_id] * (len(canvas) - cut)

    def _run(self, pre: list[int], canvases: list[list[int]], suf: list[int], kind: str, prefix: str, suffix: str = "") -> list[str]:
        done = self._denoise(pre, canvases, suf)
        fills = [self._text(c, kind, prefix) for c in done]
        if not (self.check and self.tuned):
            return fills
        # Syntax-guided re-masking: a fill that the engine rejects is not thrown away; the part
        # from the reported error on is masked again and denoised with the rest in view.
        first_line = prefix.count("\n") + 1
        for _ in range(self.repairs):
            todo = []
            for i, fill in enumerate(fills):
                if not fill.strip():
                    todo.append((i, None))
                    continue
                glue = "\n" if kind == "layer" and not fill.endswith("\n") else ""
                code = prefix + fill + glue + suffix
                res = self.check(code)
                if not res.get("ok") or res.get("unknownSounds") or res.get("invalidEvents"):
                    todo.append((i, error_line(res, code, fill, first_line)))
            if not todo:
                break
            again = self._denoise(pre, [self._remask_from(done[i], fills[i], line) for i, line in todo], suf)
            for (i, _), c in zip(todo, again):
                done[i], fills[i] = c, self._text(c, kind, prefix)
        return fills

    def infill(self, prefix: str, suffix: str, n: int, kind: str = "layer") -> list[str]:
        sizes = self.canvases[kind]
        pre, suf = self._context(prefix, suffix, self.max_context - max(sizes))
        return self._run(pre, [[self.lm.mask_id] * sizes[i % len(sizes)] for i in range(n)], suf, kind, prefix, suffix)

    def vary(self, prefix: str, old: str, suffix: str, n: int, strength: float = 0.5, kind: str = "layer") -> list[str]:
        """Re-mask a share of the block's tokens and denoise them with the rest in view."""
        import random

        if not self.tuned:
            return self.infill(prefix, suffix, n, kind)
        lm = self.lm
        tgt = lm.encode(old)
        size = (len(tgt) // 16 + 1) * 16
        pre, suf = self._context(prefix, suffix, self.max_context - size)
        canvases = []
        for _ in range(n):
            c = tgt + [lm.pad_id] * (size - len(tgt))
            hit = [i for i in range(size) if random.random() < (strength if i < len(tgt) else max(strength, 0.5))]
            for i in hit or [random.randrange(len(tgt))]:
                c[i] = lm.mask_id
            canvases.append(c)
        return self._run(pre, canvases, suf, kind, prefix, suffix)


class OpenDCoder(CanvasInfiller):
    name = "dcoder"
    defaults = {"path": "fredzzp/open-dcoder-0.5B", "arch": "qwen2", "shift": True, "mask_token": "<M>"}


class Qwen3MDLM(CanvasInfiller):
    name = "qwen3-mdlm"
    defaults = {"path": "dllm-hub/Qwen3-0.6B-diffusion-mdlm-v0.1", "arch": "qwen3", "shift": False, "mask_token": "<|mask|>"}
