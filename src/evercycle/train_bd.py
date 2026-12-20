"""LoRA fine-tuning of Stable-DiffCoder-8B-Base on Strudel block infilling.

    python -m evercycle.train_bd --out models/diffcoder-sft --hours 1.5

Stable-DiffCoder is a block-diffusion model: text is written in blocks of four tokens; a block
is denoised with every earlier block visible in its clean form, and a finished block is then
read once more, clean, so later blocks can see it (modeling_stable_diffcoder.py, generate_block).
Training reproduces exactly those two views in one forward pass, as block diffusion models are
trained: the sequence appears twice, once clean and once with masks in the blocks to be written.

    clean stream   position i attends to clean positions in blocks <= its own
    noised stream  position i attends to clean positions in blocks <  its own
                   and to noised positions in its own block

Only the fill is noised (the fill-in-the-middle prompt stays clean), and the fill ends with the
end-of-sequence token, so the tuned model also learns to stop after one block of music.
"""

from __future__ import annotations

import argparse
import json
import math
import random
import time
from pathlib import Path
from typing import Any

from . import data as D
from . import examples as E
from .engine import PROJECT_DIR
from .models.diffcoder import fim_ids
from .train import LORA_TARGETS, batches

PATH = "ByteDance-Seed/Stable-DiffCoder-8B-Base"
BLOCK = 4


def encode(tok, ex: E.Example, rng: random.Random, max_len: int = 1024, full: float = 0.25) -> dict[str, Any] | None:
    """Clean ids, the noised copy of the blocks that hold the fill, and what is masked there."""
    middle = tok(ex.target, add_special_tokens=False)["input_ids"] + [tok.eos_token_id]
    if len(middle) > 160:
        return None
    prompt = fim_ids(tok, ex.prefix, ex.suffix, max_len - len(middle) - BLOCK)
    clean = prompt + middle
    clean += [tok.eos_token_id] * (-len(clean) % BLOCK)  # the last block is completed with end tokens
    start = len(prompt) // BLOCK * BLOCK  # first block that holds part of the fill
    noised = clean[start:]
    masked: list[int] = []  # indices into the noised stream
    for b in range(0, len(noised), BLOCK):
        free = [i for i in range(b, b + BLOCK) if start + i >= len(prompt)]
        k = len(free) if rng.random() < full else rng.randint(1, len(free))
        masked += rng.sample(free, k)
    return {"ids": clean, "start": start, "masked": sorted(masked), "kind": ex.kind}


def collate(tok, batch: list[dict[str, Any]], device: str):
    """Token ids, position ids, the two-stream attention mask and labels for a batch."""
    import torch

    width = max(len(e["ids"]) * 2 - e["start"] for e in batch)
    n = len(batch)
    x = torch.full((n, width), tok.eos_token_id, dtype=torch.long)
    pos = torch.zeros((n, width), dtype=torch.long)
    labels = torch.full((n, width), -100, dtype=torch.long)
    allow = torch.zeros((n, width, width), dtype=torch.bool)
    for r, e in enumerate(batch):
        ids = torch.tensor(e["ids"])
        size, start = len(ids), e["start"]
        m = size - start
        x[r, :size] = ids
        x[r, size : size + m] = ids[start:]
        pos[r, :size] = torch.arange(size)
        pos[r, size : size + m] = torch.arange(start, size)
        at = torch.tensor(e["masked"], dtype=torch.long) + size
        labels[r, at] = x[r, at]
        x[r, at] = tok.mask_token_id
        cb = torch.arange(size) // BLOCK  # block of each clean position
        nb = torch.arange(start, size) // BLOCK  # block of each noised position
        allow[r, :size, :size] = cb[None, :] <= cb[:, None]
        allow[r, size : size + m, :size] = cb[None, :] < nb[:, None]
        allow[r, size : size + m, size : size + m] = nb[None, :] == nb[:, None]
        pad = torch.arange(size + m, width)
        allow[r, pad, pad] = True  # padding rows attend to themselves, so no row is empty
    return x.to(device), pos.to(device), allow.to(device), labels.to(device)


def loss_on(model, tok, batch, device: str = "cuda"):
    import torch

    x, pos, allow, labels = collate(tok, batch, device)
    core = model.get_base_model() if hasattr(model, "get_base_model") else model
    dtype = next(core.parameters()).dtype
    attn = torch.zeros(allow.shape, dtype=dtype, device=device).masked_fill(~allow, torch.finfo(dtype).min)[:, None]
    hidden = core.model(input_ids=x, attention_mask=attn, position_ids=pos).last_hidden_state
    sel = labels != -100
    logits = core.lm_head(hidden[sel])  # predictions are in place: no shift
    return torch.nn.functional.cross_entropy(logits.float(), labels[sel])


def make_examples(tok, recs: list[dict[str, Any]], rng: random.Random, per_program: int, max_len: int, holes: list[E.Example] = (), hole_repeat: int = 2) -> list[dict[str, Any]]:
    out = []
    for rec in recs:
        for _ in range(per_program):
            ex = E.sample(rec, rng)
            enc = encode(tok, ex, rng, max_len) if ex else None
            if enc:
                out.append(enc)
    for h in holes:
        for _ in range(hole_repeat):
            enc = encode(tok, h, rng, max_len)
            if enc:
                out.append(enc)
    return out


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.train_bd")
    ap.add_argument("--path", default=PATH)
    ap.add_argument("--init", help="continue from this adapter directory")
    ap.add_argument("--corpus", default=str(PROJECT_DIR / "data/corpus/programs.jsonl"))
    ap.add_argument("--holes", action="append", default=[], help="JSONL of {prefix, target, suffix, kind} examples (evercycle.ranked)")
    ap.add_argument("--hole-repeat", type=int, default=2)
    ap.add_argument("--replay", type=int, help="with --holes: corpus programs mixed in per epoch")
    ap.add_argument("--out", required=True)
    ap.add_argument("--hours", type=float, default=1.5, help="stop after this much training time")
    ap.add_argument("--steps", type=int, help="or after this many steps")
    ap.add_argument("--lora", type=int, default=32)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--max-tokens", type=int, default=3000, help="padded tokens per batch, both streams")
    ap.add_argument("--max-len", type=int, default=768)
    ap.add_argument("--min-layers", type=int, default=3)
    ap.add_argument("--warmup", type=int, default=100)
    ap.add_argument("--eval-every", type=int, default=200)
    ap.add_argument("--limit", type=int)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--save-last", action="store_true",
                    help="keep the final weights even if an earlier evaluation was better on the corpus (for ranked rounds, "
                         "where the corpus loss is not what is being improved)")
    args = ap.parse_args(argv)

    import peft
    import torch
    from transformers import AutoModelForCausalLM, AutoTokenizer

    rng = random.Random(args.seed)
    torch.manual_seed(args.seed)
    tok = AutoTokenizer.from_pretrained(args.path, trust_remote_code=True)
    model = AutoModelForCausalLM.from_pretrained(args.path, trust_remote_code=True, dtype=torch.bfloat16).to("cuda")
    model.gradient_checkpointing_enable()
    if args.init:
        model = peft.PeftModel.from_pretrained(model, args.init, is_trainable=True)
    else:
        model = peft.get_peft_model(model, peft.LoraConfig(r=args.lora, lora_alpha=2 * args.lora, lora_dropout=0.05, target_modules=LORA_TARGETS))
    model.train()
    params = [p for p in model.parameters() if p.requires_grad]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    recs = [r for r in D.read_jsonl(Path(args.corpus)) if D.usable(r, args.min_layers)]
    train = [r for r in recs if r["split"] == "train"][: args.limit]
    val = [r for r in recs if r["split"] == "val"][:200]
    holes = [E.Example(h["prefix"], h["target"], h["suffix"], h["kind"]) for path in args.holes for h in D.read_jsonl(Path(path))]
    vrng = random.Random(1234)
    val_examples = []
    for rec in val:
        ex = E.layer_example(rec["code"], D.header(E.tags_for(rec, vrng, "grow", drop=0.0)), vrng, keep_comment=1.0)
        enc = encode(tok, ex, vrng, args.max_len, full=1.0) if ex else None
        if enc:
            val_examples.append(enc)
    size = lambda e: len(e["ids"]) * 2 - e["start"]
    as_len = lambda ex: [{"ids": [0] * size(e), "e": e} for e in ex]  # `batches` sorts by len(ids): give it the two-stream length
    val_batches = [[w["e"] for w in b] for b in batches(as_len(val_examples), vrng, args.max_tokens)]

    def evaluate() -> float:
        model.eval()
        total = n = 0
        with torch.no_grad():
            for b in val_batches:
                total += loss_on(model, tok, b).item() * len(b)
                n += len(b)
        model.train()
        return total / max(1, n)

    opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.0, betas=(0.9, 0.99))
    budget = args.hours * 3600
    print(json.dumps({"train_programs": len(train), "holes": len(holes), "val_examples": len(val_examples),
                      "trainable_m": round(sum(p.numel() for p in params) / 1e6, 1), "hours": args.hours}), flush=True)
    (out / "train_args.json").write_text(json.dumps(vars(args), indent=1))
    log = (out / "log.jsonl").open("a")
    step, t0, run, best, done = 0, time.monotonic(), [], float("inf"), False
    while not done:
        part = rng.sample(train, min(len(train), args.replay)) if holes and args.replay is not None else train
        rng.shuffle(part)
        # Encode in chunks: the first step should not wait for the whole corpus to be tokenised.
        for lo in range(0, len(part), 1000):
            examples = make_examples(tok, part[lo : lo + 1000], rng, 1, args.max_len, holes if lo == 0 else (), args.hole_repeat)
            for wrapped in batches(as_len(examples), rng, args.max_tokens):
                elapsed = time.monotonic() - t0
                if elapsed > budget or (args.steps and step >= args.steps):
                    done = True
                    break
                frac = elapsed / budget if not args.steps else step / args.steps
                lr = args.lr * min(1.0, (step + 1) / args.warmup) * (0.1 + 0.9 * 0.5 * (1 + math.cos(math.pi * min(1.0, frac))))
                for g in opt.param_groups:
                    g["lr"] = lr
                loss = loss_on(model, tok, [w["e"] for w in wrapped])
                loss.backward()
                torch.nn.utils.clip_grad_norm_(params, 1.0)
                opt.step()
                opt.zero_grad(set_to_none=True)
                run.append(loss.item())
                step += 1
                if step % 20 == 0 or step % args.eval_every == 0:
                    rec = {"step": step, "loss": round(sum(run) / len(run), 4), "lr": round(lr, 7), "minutes": round((time.monotonic() - t0) / 60, 2)}
                    run = []
                    if step % args.eval_every == 0:
                        rec["val_loss"] = round(evaluate(), 4)
                        if rec["val_loss"] < best or args.save_last:
                            best = min(best, rec["val_loss"])
                            model.save_pretrained(out)
                            rec["saved"] = True
                    print(json.dumps(rec), flush=True)
                    log.write(json.dumps(rec) + "\n")
                    log.flush()
            if done:
                break
    final = evaluate()
    if final < best or args.save_last:
        best = min(best, final)
        model.save_pretrained(out)
    (out / "spec.json").write_text(json.dumps({"base": args.path, "lora": args.lora, "kind": "diffcoder"}, indent=1))
    print(json.dumps({"done": True, "steps": step, "best_val_loss": round(best, 4), "minutes": round((time.monotonic() - t0) / 60, 1),
                      "vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
