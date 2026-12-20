"""Stable-DiffCoder-8B-Base: block diffusion with a fill-in-the-middle prompt (suffix, prefix, middle).

`impl="released"` calls the checkpoint's own `generate` (one candidate at a time).
`impl="batched"` is the same procedure for all candidates at once: the prompt goes into the
key-value cache once, then every block of four tokens is denoised for all rows together, so n
candidates cost about as much as one. A tuned adapter (train_bd.py) ends its fill with the
end-of-sequence token; the untuned model keeps writing layers and the fill is cut afterwards.
"""

from __future__ import annotations

from .base import Infiller, error_line, error_word, trim

PATH = "ByteDance-Seed/Stable-DiffCoder-8B-Base"
BLOCK = 4


def fim_ids(tok, prefix: str, suffix: str, room: int) -> list[int]:
    """Token ids of the fill-in-the-middle prompt, cut to `room` tokens: the start of the program
    (tags, tempo) and the text nearest the hole are kept. Training and inference share this."""
    enc = lambda text: tok(text, add_special_tokens=False)["input_ids"]
    pre, suf = enc(prefix), enc(suffix)
    room -= 3
    if len(pre) + len(suf) > room:
        suf = suf[: min(len(suf), room // 3)]
        keep = room - len(suf)
        pre = pre[:48] + pre[48:][-(keep - 48):] if keep > 48 else pre[-keep:]
    return enc("<[fim-suffix]>") + suf + enc("<[fim-prefix]>") + pre + enc("<[fim-middle]>")


class StableDiffCoder(Infiller):
    name = "diffcoder"

    def __init__(self, path: str = PATH, impl: str | None = None, temperature: float = 0.7, gen_length: int = 160,
                 threshold: float | None = None, max_context: int = 1024, device: str = "cuda", adapter: str | None = None):
        import json
        from pathlib import Path

        import torch
        from transformers import AutoModelForCausalLM, AutoTokenizer

        if Path(path).is_dir() and (Path(path) / "adapter_config.json").exists():  # a directory written by train_bd.py
            adapter = path
            spec = Path(path) / "spec.json"
            path = json.loads(spec.read_text()).get("base", PATH) if spec.exists() else PATH
        self.torch = torch
        self.tok = AutoTokenizer.from_pretrained(path, trust_remote_code=True)
        self.model = AutoModelForCausalLM.from_pretrained(path, trust_remote_code=True, dtype=torch.bfloat16).to(device)
        self.tuned = bool(adapter)
        if adapter:
            from peft import PeftModel

            self.model = PeftModel.from_pretrained(self.model, adapter).merge_and_unload()
        self.model.eval()
        self.device = device
        self.impl = impl or ("batched" if self.tuned else "released")
        self.temperature, self.gen_length, self.threshold = temperature, gen_length // BLOCK * BLOCK, threshold
        self.max_context = max_context

    def _prompt(self, prefix: str, suffix: str):
        ids = fim_ids(self.tok, prefix, suffix, self.max_context - self.gen_length)
        return self.torch.tensor(ids, device=self.device).unsqueeze(0)

    def _decode(self, ids, kind: str, prefix: str) -> str:
        ids = ids.tolist()
        eos = self.tok.eos_token_id
        ended = eos in ids
        text = self.tok.decode(ids[: ids.index(eos)] if ended else ids, skip_special_tokens=True)
        if not ended and self.tuned and kind != "string" and "\n" in text.strip("\n"):
            # The fill ran into the length limit: its last line is unfinished. A layer is one
            # method per line, so without that line it is a shorter, complete layer.
            text = text[: text.rstrip("\n").rfind("\n") + 1]
        return trim(text, kind, prefix)

    def _batched(self, prompt, n: int, init: list[list[int]] | None = None, gen_length: int | None = None):
        """Block-by-block denoising of n rows that share one prompt. `init` gives each row a
        start for its fill (tokens to keep, mask ids to rewrite); the rest is masks."""
        torch, model, tok = self.torch, self.model, self.tok
        from transformers import DynamicCache

        mask_id, eos = tok.mask_token_id, tok.eos_token_id
        p = prompt.shape[1]
        length = gen_length or self.gen_length
        total = p + length
        fill = torch.full((n, length), mask_id, dtype=torch.long, device=self.device)
        for r, row in enumerate(init or []):
            row = row[:length]
            fill[r, : len(row)] = torch.tensor(row, dtype=torch.long, device=self.device)
        x = torch.cat([prompt.repeat(n, 1), fill], dim=1)
        attn = model._make_block_causal_mask(total, BLOCK, self.device, dtype=torch.bfloat16)
        cache = DynamicCache()
        first = p // BLOCK * BLOCK

        def run(lo: int, hi: int):
            return model(x[:, lo:hi], attention_mask=attn[..., lo:hi, :hi], past_key_values=cache, use_cache=True,
                         cache_position=torch.arange(lo, hi, device=self.device))

        if first:
            run(0, first)
        done = torch.zeros(n, dtype=torch.bool, device=self.device)
        rows = torch.arange(n, device=self.device)
        for lo in range(first, total, BLOCK):
            hi = min(lo + BLOCK, total)
            for _ in range(hi - lo):
                masked = x[:, lo:hi] == mask_id
                if not masked.any():
                    break
                logits = run(lo, hi).logits.float()
                cache.crop(lo)  # the pass above was a look: the block is not final yet
                logits[..., mask_id] = -1e9
                probs = torch.softmax(logits, dim=-1)
                if self.temperature > 0:
                    x0 = torch.multinomial(torch.softmax(logits / self.temperature, dim=-1).view(-1, logits.shape[-1]), 1).view(n, hi - lo)
                else:
                    x0 = probs.argmax(-1)
                conf = probs.gather(-1, x0[..., None]).squeeze(-1).masked_fill(~masked, -1.0)
                if self.threshold is not None:  # write every confident token of the block at once
                    take = masked & (conf >= self.threshold)
                    take[rows, conf.argmax(-1)] |= masked.any(-1)
                else:
                    take = torch.zeros_like(masked)
                    take[rows, conf.argmax(-1)] = masked.any(-1)
                x[:, lo:hi] = torch.where(take, x0, x[:, lo:hi])
            run(lo, hi)  # read the finished block in its clean form for the blocks that follow
            done |= (x[:, max(lo, p) : hi] == eos).any(-1)
            if done.all():
                break
        return x[:, p:]

    LENGTHS = {"layer": None, "string": 32, "chain": 64}  # None: the adapter's gen_length

    def _fill_tokens(self, row) -> list[int]:
        ids = row.tolist()
        eos = self.tok.eos_token_id
        return ids[: ids.index(eos)] if eos in ids else ids

    def _repair(self, ids, rows: list[list[int]], fills: list[str], prefix: str, suffix: str, kind: str, length: int | None) -> list[str]:
        """Syntax-guided re-masking: keep a rejected fill up to the line the engine complained
        about and write the rest again."""
        torch, tok = self.torch, self.tok
        first_line = prefix.count("\n") + 1
        for _ in range(self.repairs):
            todo, starts = [], []
            for i, fill in enumerate(fills):
                glue = "\n" if kind == "layer" and fill and not fill.endswith("\n") else ""
                code = prefix + fill + glue + suffix
                res = self.check(code) if fill.strip() else {"ok": False, "error": "empty"}
                if res.get("ok") and not res.get("unknownSounds") and not res.get("invalidEvents"):
                    continue
                line = error_line(res, code, fill, first_line)
                word = error_word(res)
                cut, at = len(rows[i]) // 2, 0
                ends, seen = [], ""
                for t in rows[i]:
                    seen += tok.decode([t])
                    ends.append(len(seen))
                where = seen.lower().find(word.lower()) if word else -1
                if where >= 0:  # start again at the token where the blamed text begins
                    cut = next(j for j, e in enumerate(ends) if e > where)
                elif line is not None:
                    cut = len(rows[i])
                    for j, t in enumerate(rows[i]):
                        if at >= line:
                            cut = j
                            break
                        at += tok.decode([t]).count("\n")
                    if line == 0:
                        cut = min(cut, len(rows[i]) // 3)
                todo.append(i)
                starts.append(rows[i][: max(0, cut)])
            if not todo:
                break
            with torch.no_grad():
                out = self._batched(ids, len(todo), starts, length)
            for i, row in zip(todo, out):
                rows[i] = self._fill_tokens(row)
                fills[i] = self._decode(row, kind, prefix)
        return fills

    def infill(self, prefix: str, suffix: str, n: int, kind: str = "layer") -> list[str]:
        torch, tok = self.torch, self.tok
        ids = self._prompt(prefix, suffix)
        if self.impl == "batched":
            length = self.LENGTHS.get(kind) if self.tuned else None
            with torch.no_grad():
                out = self._batched(ids, n, None, length)
            fills = [self._decode(row, kind, prefix) for row in out]
            if self.check and self.tuned:
                fills = self._repair(ids, [self._fill_tokens(r) for r in out], fills, prefix, suffix, kind, length)
            return fills
        fills = []
        for _ in range(n):
            res = self.model.generate(
                ids.clone(), steps=self.gen_length, gen_length=self.gen_length, block_length=BLOCK,
                temperature=self.temperature, remasking="low_confidence", tokenizer=tok, shift=False,
                threshold=self.threshold, eos_id=tok.eos_token_id,
            )
            fills.append(self._decode(res[0][ids.shape[1]:], kind, prefix))
        return fills

    def vary(self, prefix: str, old: str, suffix: str, n: int, strength: float = 0.5, kind: str = "layer") -> list[str]:
        """Re-mask a share of the block's tokens in place and denoise them block by block. The
        length stays as it was: the end-of-sequence token after the block is kept."""
        import random

        if self.impl != "batched" or not self.tuned:
            return self.infill(prefix, suffix, n, kind)
        tok = self.tok
        tgt = tok(old, add_special_tokens=False)["input_ids"]
        if not tgt or len(tgt) + 1 > self.gen_length:
            return self.infill(prefix, suffix, n, kind)
        ids = self._prompt(prefix, suffix)
        starts = []
        for _ in range(n):
            row = [tok.mask_token_id if random.random() < strength else t for t in tgt]
            if tok.mask_token_id not in row:
                row[random.randrange(len(row))] = tok.mask_token_id
            starts.append(row + [tok.eos_token_id])
        with self.torch.no_grad():
            out = self._batched(ids, n, starts)
        fills = [self._decode(row, kind, prefix) for row in out]
        if self.check:
            fills = self._repair(ids, [self._fill_tokens(r) for r in out], fills, prefix, suffix, kind, None)
        return fills
