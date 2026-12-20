"""DreamOn-v0-7B: masked diffusion infilling where the hole grows and shrinks while it is denoised.

Two ways to run it. `impl="released"` is the checkpoint's own sampler (remote code): one
candidate at a time, one token per pass. `impl="batched"` loads the same weights into the stock
Qwen2 class (they are a Qwen2.5-7B stack used bidirectionally) and denoises all candidates
together with our sampler, which is also the path fine-tuning uses.
"""

from __future__ import annotations

from .base import Infiller, trim

PATH = "Dream-org/DreamOn-v0-7B"
# How many masks a hole starts with, per candidate; the model grows or shrinks it from there.
INIT_MASKS = {"layer": (24, 12, 40, 6), "string": (8, 4, 12), "chain": (16, 8, 24)}
SPEC = {"arch": "qwen2", "shift": True, "mask_token": "<|mask|>", "pad_token": "<|endoftext|>", "expand_token": "<|expand|>", "foreign_config": True}


class DreamOn(Infiller):
    name = "dreamon"

    def __init__(self, path: str = PATH, impl: str = "released", temperature: float = 0.6, top_p: float = 0.92,
                 alg: str = "entropy", alg_temp: float = 0.0, init_masks: dict | None = None,
                 max_new_tokens: int = 192, max_context: int = 2048, per_step: int = 1, device: str = "cuda",
                 adapter: str | None = None, quantize: bool = False):
        import torch

        self.torch, self.impl, self.device = torch, impl, device
        if impl == "released":
            from transformers import AutoModel, AutoTokenizer

            self.tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
            self.model = AutoModel.from_pretrained(path, trust_remote_code=True, dtype=torch.bfloat16).to(device).eval()
            self.mask_id = self.tok.mask_token_id
        else:
            from .mdm import MaskedLM

            self.lm = MaskedLM(path, device=device, adapter=adapter, quantize=quantize, **SPEC)
            self.lm.model.eval()
            self.tok, self.mask_id = self.lm.tok, self.lm.mask_id
        self.temperature, self.top_p, self.alg, self.alg_temp = temperature, top_p, alg, alg_temp
        self.init_masks = {**INIT_MASKS, **(init_masks or {})}
        self.max_new_tokens, self.max_context, self.per_step = max_new_tokens, max_context, per_step

    def _ids(self, prefix: str, suffix: str) -> tuple[list[int], list[int]]:
        tok = self.tok
        pre = tok.encode(prefix, add_special_tokens=False)
        suf = tok.encode(suffix, add_special_tokens=False)
        room = self.max_context - self.max_new_tokens - 2
        if len(pre) + len(suf) > room:  # keep the text nearest the hole
            keep_suf = min(len(suf), room // 3)
            suf = suf[:keep_suf]
            pre = pre[-(room - keep_suf):]
        return [tok.bos_token_id] + pre, suf + [tok.eos_token_id]

    def infill(self, prefix: str, suffix: str, n: int, kind: str = "layer") -> list[str]:
        torch = self.torch
        pre, suf = self._ids(prefix, suffix)
        start = self.init_masks[kind]
        sizes = [start[i % len(start)] for i in range(n)]
        if self.impl != "released":
            rows = [pre + [self.mask_id] * m + suf for m in sizes]
            spans = [(len(pre), len(pre) + m) for m in sizes]
            return self._denoise(rows, spans, kind, prefix)
        out = []
        for m in sizes:
            x = torch.tensor([pre + [self.mask_id] * m + suf], dtype=torch.long, device=self.device)
            res = self.model.diffusion_generate(
                x, temperature=self.temperature, top_p=self.top_p, alg=self.alg, alg_temp=self.alg_temp,
                max_new_tokens=self.max_new_tokens, return_dict_in_generate=True, output_history=True, number_transfer_tokens=1,
            )
            window = res.history[-1].tolist()  # bos + prefix + fill + suffix + eos, at its final length
            middle = [t for t in window[len(pre) : len(window) - len(suf)] if t != self.mask_id]
            out.append(trim(self.tok.decode(middle, skip_special_tokens=True), kind, prefix))
        return out

    def _denoise(self, rows, spans, kind: str, prefix: str) -> list[str]:
        with self.torch.no_grad():
            mids = self.lm.denoise_dynamic(rows, spans, max_new=self.max_new_tokens, per_step=self.per_step,
                                           temperature=self.temperature, top_p=self.top_p, alg_temp=self.alg_temp)
        return [trim(self.tok.decode(m, skip_special_tokens=True), kind, prefix) for m in mids]

    def vary(self, prefix: str, old: str, suffix: str, n: int, strength: float = 0.5, kind: str = "layer") -> list[str]:
        """Re-mask a share of the block's tokens; the hole can still grow or shrink around them."""
        import random

        if self.impl == "released":
            return self.infill(prefix, suffix, n, kind)
        pre, suf = self._ids(prefix, suffix)
        tgt = self.tok.encode(old, add_special_tokens=False)
        rows, spans = [], []
        for _ in range(n):
            mid = [self.mask_id if random.random() < strength else t for t in tgt]
            if self.mask_id not in mid:
                mid[random.randrange(len(mid))] = self.mask_id
            rows.append(pre + mid + suf)
            spans.append((len(pre), len(pre) + len(mid)))
        return self._denoise(rows, spans, kind, prefix)
