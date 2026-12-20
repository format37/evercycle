"""strudel-fim-5m: a 5.5M-parameter autoregressive fill-in-the-middle model, the AR baseline.

It was trained on programs written as `// LABEL: description` + `var name = ...` blocks collected
by a final `$: stack(...)`, so the adapter converts our `$:` layers into that form and back.
"""

from __future__ import annotations

import re
import sys
from pathlib import Path

from .. import blocks as B
from .base import Infiller, first_block

_WORDS = ("kick", "bass", "hats", "hat", "snare", "clap", "lead", "pad", "chords", "chord", "melody", "arp", "perc", "drums", "stab", "fx", "pluck", "strings")


def _label(comment: str | None, k: int) -> str:
    low = (comment or "").lower()
    for w in _WORDS:
        if w in low:
            return w.upper()
    return f"PART {k}"


def _to_vars(code: str, start: int = 0) -> tuple[str, list[str]]:
    """`// text` + `$: expr` layers -> `// LABEL: text` + `var name = expr`; returns the names."""
    out, names = [], []
    for b in B.split(code):
        if b.kind != "layer" or b.label != "$":
            out.append(b.text)
            continue
        k = start + len(names) + 1
        label = _label(b.comment, k)
        name = f"{label.lower().replace(' ', '_')}_{k}"
        names.append(name)
        out.append(f"// {label}: {b.comment or label.lower()}\n" + re.sub(r"^\$\s*:\s*", f"var {name} = ", b.body, count=1))
    return "".join(out), names


class StrudelFim(Infiller):
    name = "fim5m"

    def __init__(self, path: str = "hidude562/strudel-fim-5m", temperature: float = 0.8, top_k: int = 40, max_new: int = 400,
                 device: str = "cuda"):
        import torch
        from huggingface_hub import snapshot_download

        self.torch = torch
        root = Path(path) if Path(path).is_dir() else Path(snapshot_download(path))
        sys.path.insert(0, str(root))  # the checkpoint ships its own model and tokenizer modules
        try:
            import infill_generate as G
            from train import GPT
            from train_infill import ModelConfig
        finally:
            sys.path.remove(str(root))
        ckpt = torch.load(root / "best.pt", map_location=device, weights_only=True)
        self.model = GPT(ModelConfig(**ckpt["model_cfg"])).to(device)
        self.model.load_state_dict(ckpt["model"])
        self.model.eval()
        self.G, self.device = G, device
        self.temperature, self.top_k, self.max_new = temperature, top_k, max_new

    def infill(self, prefix: str, suffix: str, n: int, kind: str = "layer") -> list[str]:
        # The hint comment for the hole sits at the end of the prefix, after the last statement.
        lines = prefix.splitlines(keepends=True)
        k = len(lines)
        while k > 0 and lines[k - 1].lstrip().startswith("//"):
            k -= 1
        hint = " ".join(l.strip().lstrip("/").strip() for l in lines[k:]) or None
        pre_code, pre_names = _to_vars("".join(lines[:k]))
        suf_code, suf_names = _to_vars(suffix, start=len(pre_names) + 1)
        idx = len(pre_names) + 1
        label = _label(hint, idx)
        name = f"{label.lower().replace(' ', '_')}_{idx}"
        pre = pre_code + f"// {label}: {hint or label.lower()}\n"
        suf = "\n" + suf_code + f"\n$: stack({', '.join(pre_names + [name] + suf_names)})\n"
        budget = self.model.cfg.max_seq_len - self.max_new - 8
        if len(pre.encode()) + len(suf.encode()) > budget:
            suf = suf[-min(len(suf), budget // 3) :]
            pre = pre[-(budget - len(suf.encode())) :]
        out = []
        for _ in range(n):
            mid = self.G.fim_generate(self.model, pre, suf, self.device, temperature=self.temperature, top_k=self.top_k, max_new=self.max_new)
            mid = re.sub(r"^\s*(?:var|const|let)\s*\w*\s*=\s*", "$: ", mid.strip("\n"), count=1)
            out.append(first_block(mid))
        return out
