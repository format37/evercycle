"""Masked-denoising fine-tuning of a fixed-canvas diffusion LM on Strudel programs.

    python -m evercycle.train --base dcoder --out models/dcoder-sft --epochs 3

Each example is a program with a region replaced by a canvas: the region's tokens followed by
pad tokens up to the canvas size. Canvas positions are masked at a random rate (all of them half
of the time, which is plain infilling; fewer for "vary this block") and the model learns to
restore them, pads included, which is how it learns the length of what it writes.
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

CANVAS_STEP = 16
MAX_CANVAS = 192


def canvas_size(n_target: int, rng: random.Random, exact: float = 0.7) -> int | None:
    """Canvas length for a target of n tokens: the next multiple of 16 that leaves room for one
    pad, sometimes more, so the model cannot read the length off the canvas."""
    base = (n_target // CANVAS_STEP + 1) * CANVAS_STEP
    if base > MAX_CANVAS:
        return None
    r = rng.random()
    extra = 0 if r < exact else CANVAS_STEP * rng.randint(1, 4)
    return min(MAX_CANVAS, base + extra)


def encode_example(lm, ex: E.Example, rng: random.Random, max_len: int = 1024, full: float = 0.5,
                   canvas: int | None = None, t: float | None = None) -> dict[str, Any] | None:
    """Token ids with the canvas in place, and which positions are masked."""
    pre, tgt, suf = lm.encode(ex.prefix), lm.encode(ex.target), lm.encode(ex.suffix)
    size = canvas or canvas_size(len(tgt), rng)
    if size is None or len(tgt) >= size or not pre:
        return None
    room = max_len - size
    if len(pre) + len(suf) > room:  # keep the start of the program and the text nearest the hole
        keep_suf = min(len(suf), room // 3)
        suf = suf[:keep_suf]
        head = pre[:48]
        pre = head + pre[48:][-(room - keep_suf - len(head)):]
    ids = pre + tgt + [lm.pad_id] * (size - len(tgt)) + suf
    if t is None:
        t = 1.0 if rng.random() < full else rng.uniform(0.1, 1.0)
    lo = len(pre)
    masked = [i for i in range(lo, lo + size) if rng.random() < (t if i < lo + len(tgt) else max(t, 0.5))]
    if not masked:
        masked = [rng.randrange(lo, lo + max(1, len(tgt)))]
    return {"ids": ids, "masked": masked, "kind": ex.kind}


def encode_dynamic(lm, ex: E.Example, rng: random.Random, max_len: int = 1024, full: float = 0.3, max_delete: int = 32,
                   merge_prob: float = 0.5) -> dict[str, Any] | None:
    """DreamOn's own noising (src/trainer/sft_expand_dataset.py in its repository), so that
    fine-tuning continues what the checkpoint was trained on: pad tokens appended to the hole
    are always masked and mean "delete this mask"; two neighbouring masks are sometimes merged
    into one whose target is the expand token."""
    bos, eos = lm.tok.bos_token_id, lm.pad_id
    pre, tgt, suf = lm.encode(ex.prefix), lm.encode(ex.target), lm.encode(ex.suffix)
    if not tgt or len(tgt) > MAX_CANVAS:
        return None
    room = max_len - len(tgt) - max_delete - 2
    if len(pre) + len(suf) > room:
        keep_suf = min(len(suf), room // 3)
        suf = suf[:keep_suf]
        head = pre[:48]
        pre = head + pre[48:][-(room - keep_suf - len(head)):]
    pre = ([bos] if bos is not None else []) + pre
    t = 1.0 if rng.random() < full else rng.random()
    hit = [rng.random() < t for _ in tgt]
    if not any(hit):
        hit[rng.randrange(len(tgt))] = True
    p_merge = merge_prob if rng.random() < 0.5 else merge_prob * (1 - sum(hit) / len(tgt))
    ids, masked, labels = list(pre), [], {}
    i = 0
    while i < len(tgt):
        at = len(ids)
        if hit[i]:
            masked.append(at)
            if i + 1 < len(tgt) and hit[i + 1] and rng.random() < p_merge:
                labels[at] = lm.expand_id  # one mask stands for two tokens: the second leaves the sequence
                ids.append(tgt[i])
                i += 2
                continue
        ids.append(tgt[i])
        i += 1
    for _ in range(rng.randrange(max_delete)):
        masked.append(len(ids))
        ids.append(eos)
    ids += suf + [eos]
    return {"ids": ids, "masked": masked, "labels": labels, "kind": ex.kind}


def encode_random(lm, text: str, rng: random.Random, max_len: int = 1024) -> dict[str, Any] | None:
    """Plain masked-diffusion example: random tokens anywhere in the program."""
    ids = lm.encode(text)[:max_len]
    if len(ids) < 16:
        return None
    t = rng.uniform(0.05, 0.6)
    masked = [i for i in range(1, len(ids)) if rng.random() < t] or [rng.randrange(1, len(ids))]
    return {"ids": ids, "masked": masked, "kind": "random"}


def make_examples(lm, recs: list[dict[str, Any]], rng: random.Random, per_program: int = 2, random_share: float = 0.1,
                  max_len: int = 1024, dynamic: bool = False) -> list[dict[str, Any]]:
    """`dynamic` selects DreamOn's noising; otherwise the fixed canvas with visible pads."""
    out = []
    encode = encode_dynamic if dynamic else encode_example
    for rec in recs:
        for _ in range(per_program):
            if not dynamic and (rng.random() < random_share or rec["layers"] < 2):
                enc = encode_random(lm, D.header(E.tags_for(rec, rng)) + rec["code"], rng, max_len)
            else:
                ex = E.sample(rec, rng)
                enc = encode(lm, ex, rng, max_len) if ex else None
            if enc:
                out.append(enc)
    return out


def batches(examples: list[dict[str, Any]], rng: random.Random, max_tokens: int = 12000) -> list[list[dict[str, Any]]]:
    """Batches of similar length, limited by padded size."""
    order = sorted(range(len(examples)), key=lambda i: len(examples[i]["ids"]) + rng.random() * 32)
    out, cur, width = [], [], 0
    for i in order:
        n = len(examples[i]["ids"])
        if cur and max(width, n) * (len(cur) + 1) > max_tokens:
            out.append(cur)
            cur, width = [], 0
        cur.append(examples[i])
        width = max(width, n)
    if cur:
        out.append(cur)
    rng.shuffle(out)
    return out


def collate(lm, batch: list[dict[str, Any]]):
    torch = lm.torch
    width = max(len(e["ids"]) for e in batch)
    x = torch.full((len(batch), width), lm.pad_id, dtype=torch.long)
    keys = torch.zeros((len(batch), width), dtype=torch.bool)
    labels = torch.full((len(batch), width), -100, dtype=torch.long)
    for i, e in enumerate(batch):
        ids = torch.tensor(e["ids"])
        x[i, : len(ids)] = ids
        keys[i, : len(ids)] = True
        m = torch.tensor(e["masked"])
        labels[i, m] = ids[m]
        for at, token in e.get("labels", {}).items():
            labels[i, at] = token
        x[i, m] = lm.mask_id
    return x.to(lm.device), keys.to(lm.device), labels.to(lm.device)


def loss_on(lm, batch, pad_weight: float = 1.0) -> Any:
    """Cross-entropy on masked positions. `pad_weight` below 1 turns down the many easy
    pad/delete targets, as DreamOn's trainer does."""
    torch = lm.torch
    x, keys, labels = collate(lm, batch)
    sel = labels != -100
    with torch.autocast("cuda", dtype=torch.bfloat16):
        logits = lm.logits_at(x, sel, keys)
    y = labels[sel]
    if pad_weight == 1.0:
        return torch.nn.functional.cross_entropy(logits.float(), y)
    w = torch.where(y == lm.pad_id, pad_weight, 1.0)
    return (torch.nn.functional.cross_entropy(logits.float(), y, reduction="none") * w).sum() / w.sum()


def evaluate(lm, val_batches) -> float:
    torch = lm.torch
    lm.model.eval()
    total = n = 0
    with torch.no_grad():
        for b in val_batches:
            total += float(loss_on(lm, b)) * len(b)
            n += len(b)
    lm.model.train()
    return total / max(1, n)


BASES = {
    "dcoder": {"path": "fredzzp/open-dcoder-0.5B", "arch": "qwen2", "shift": True, "mask_token": "<M>"},
    "qwen3-mdlm": {"path": "dllm-hub/Qwen3-0.6B-diffusion-mdlm-v0.1", "arch": "qwen3", "shift": False, "mask_token": "<|mask|>"},
    "dreamon": {"path": "Dream-org/DreamOn-v0-7B", "arch": "qwen2", "shift": True, "mask_token": "<|mask|>",
                "expand_token": "<|expand|>", "foreign_config": True},
}
LORA_TARGETS = ["q_proj", "k_proj", "v_proj", "o_proj", "gate_proj", "up_proj", "down_proj"]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(prog="evercycle.train")
    ap.add_argument("--base", default="dcoder", choices=sorted(BASES))
    ap.add_argument("--init", help="start from this checkpoint directory instead of the base weights")
    ap.add_argument("--corpus", default=str(PROJECT_DIR / "data/corpus/programs.jsonl"))
    ap.add_argument("--extra", action="append", default=[], help="more JSONL files of {id, code, sym, cps, layers} records to train on")
    ap.add_argument("--holes", action="append", default=[], help="JSONL of {prefix, target, suffix, kind} examples (evercycle.ranked)")
    ap.add_argument("--hole-repeat", type=int, default=2, help="how often each --holes example is seen per epoch")
    ap.add_argument("--replay", type=int, help="with --holes: corpus programs mixed in per epoch, against forgetting")
    ap.add_argument("--out", required=True)
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--per-program", type=int, default=2)
    ap.add_argument("--lr", type=float, default=1e-4)
    ap.add_argument("--max-tokens", type=int, default=12000)
    ap.add_argument("--max-len", type=int, default=1024)
    ap.add_argument("--warmup", type=int, default=200)
    ap.add_argument("--eval-every", type=int, default=250)
    ap.add_argument("--limit", type=int, help="use only this many training programs (smoke tests)")
    ap.add_argument("--lora", type=int, default=0, help="LoRA rank; 0 trains all weights")
    ap.add_argument("--quantize", action="store_true", help="4-bit base weights (with --lora)")
    ap.add_argument("--checkpointing", action="store_true", help="gradient checkpointing: less memory, slower")
    ap.add_argument("--pad-weight", type=float, default=1.0)
    ap.add_argument("--min-layers", type=int, default=0, help="train only on programs with at least this many layers")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args(argv)

    import torch

    from .models.mdm import MaskedLM

    rng = random.Random(args.seed)
    torch.manual_seed(args.seed)
    spec = dict(BASES[args.base])
    if args.init and not args.lora:
        spec["path"] = args.init
    dynamic = bool(spec.get("expand_token"))
    lm = MaskedLM(dtype="bfloat16" if args.lora else "float32", quantize=args.quantize, **spec)
    if args.lora:
        import peft

        if args.quantize:
            lm.model = peft.prepare_model_for_kbit_training(lm.model, use_gradient_checkpointing=args.checkpointing)
        if args.init:
            lm.model = peft.PeftModel.from_pretrained(lm.model, args.init, is_trainable=True)
        else:
            lm.model = peft.get_peft_model(lm.model, peft.LoraConfig(r=args.lora, lora_alpha=2 * args.lora, lora_dropout=0.05, target_modules=LORA_TARGETS))
    if args.checkpointing:
        (lm.model.get_base_model() if hasattr(lm.model, "get_base_model") else lm.model).gradient_checkpointing_enable()
    lm.model.train()
    params = [p for p in lm.model.parameters() if p.requires_grad]
    out = Path(args.out)
    out.mkdir(parents=True, exist_ok=True)

    recs = [r for r in D.read_jsonl(Path(args.corpus)) if D.usable(r, args.min_layers)]
    train = [r for r in recs if r["split"] == "train"]
    for path in args.extra:
        train += [r for r in D.read_jsonl(Path(path)) if r.get("split", "train") == "train"]
    val = [r for r in recs if r["split"] == "val" and r["layers"] >= 3]
    if args.limit:
        train = train[: args.limit]
    holes = [E.Example(h["prefix"], h["target"], h["suffix"], h["kind"]) for path in args.holes for h in D.read_jsonl(Path(path))]
    encode_hole = encode_dynamic if bool(spec.get("expand_token")) else encode_example

    def epoch_examples(erng: random.Random) -> list[dict[str, Any]]:
        """One epoch: corpus examples (a sample of them when replaying next to ranked holes) and
        every ranked hole `hole_repeat` times, each time with fresh masks."""
        part = erng.sample(train, min(len(train), args.replay)) if holes and args.replay is not None else train
        out = make_examples(lm, part, erng, args.per_program, max_len=args.max_len, dynamic=bool(spec.get("expand_token")))
        for h in holes:
            for _ in range(args.hole_repeat):
                enc = encode_hole(lm, h, erng, args.max_len)
                if enc:
                    out.append(enc)
        return out

    vrng = random.Random(1234)
    val_examples = []
    for rec in val:
        ex = E.layer_example(rec["code"], D.header(E.tags_for(rec, vrng, "grow", drop=0.0)), vrng, keep_comment=1.0)
        enc = (encode_dynamic(lm, ex, vrng, args.max_len, full=1.0) if dynamic else encode_example(lm, ex, vrng, args.max_len, t=1.0)) if ex else None
        if enc:
            val_examples.append(enc)
    val_batches = batches(val_examples, vrng, args.max_tokens)

    if holes:
        steps_per_epoch = len(batches(epoch_examples(random.Random(0)), random.Random(0), args.max_tokens))
    else:  # estimate from a sample: encoding the whole corpus twice would cost a minute
        steps_per_epoch = len(batches(make_examples(lm, train[:2000], random.Random(0), args.per_program, max_len=args.max_len, dynamic=dynamic), random.Random(0), args.max_tokens)) * len(train) / min(2000, len(train))
    total = max(1, int(steps_per_epoch * args.epochs))
    opt = torch.optim.AdamW(params, lr=args.lr, weight_decay=0.01, betas=(0.9, 0.95))
    sched = lambda s: min(1.0, (s + 1) / args.warmup) * (0.05 + 0.95 * 0.5 * (1 + math.cos(math.pi * min(1.0, s / max(1, total)))))
    print(json.dumps({"train_programs": len(train), "holes": len(holes), "val_examples": len(val_examples), "steps": total, "base": spec,
                      "trainable_m": round(sum(p.numel() for p in params) / 1e6, 1)}), flush=True)
    (out / "train_args.json").write_text(json.dumps({**vars(args), "spec": spec}, indent=1))

    log = (out / "log.jsonl").open("a")
    step, t0, run, best = 0, time.monotonic(), [], float("inf")
    epoch = 0
    while step < total:
        examples = epoch_examples(rng)
        for batch in batches(examples, rng, args.max_tokens):
            if step >= total:
                break
            for g in opt.param_groups:
                g["lr"] = args.lr * sched(step)
            loss = loss_on(lm, batch, args.pad_weight)
            loss.backward()
            torch.nn.utils.clip_grad_norm_(params, 1.0)
            opt.step()
            opt.zero_grad(set_to_none=True)
            run.append(loss.item())
            step += 1
            if step % 25 == 0 or step % args.eval_every == 0 or step == total:
                rec = {"step": step, "epoch": epoch, "loss": round(sum(run) / len(run), 4), "lr": round(args.lr * sched(step), 7),
                       "minutes": round((time.monotonic() - t0) / 60, 2)}
                run = []
                if step % args.eval_every == 0 or step == total:
                    rec["val_loss"] = round(evaluate(lm, val_batches), 4)
                    if rec["val_loss"] < best:
                        best = rec["val_loss"]
                        lm.model.save_pretrained(out)  # with --lora this is the adapter only
                        lm.tok.save_pretrained(out)
                        rec["saved"] = True
                print(json.dumps(rec), flush=True)
                log.write(json.dumps(rec) + "\n")
                log.flush()
        epoch += 1
    (out / "spec.json").write_text(json.dumps({**spec, "lora": args.lora, "base": args.base}, indent=1))
    print(json.dumps({"done": True, "best_val_loss": best, "minutes": round((time.monotonic() - t0) / 60, 1), "vram_gb": round(torch.cuda.max_memory_allocated() / 2**30, 1)}))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
