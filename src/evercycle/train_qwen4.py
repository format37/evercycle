"""A LoRA adapter for Qwen4-35B-A3B from the rows of evercycle.qa (docs/kickoff-finetune.md).

Runs in its own environment (.venv-unsloth: Unsloth needs a newer transformers than the rest of
the project) and imports nothing of evercycle:

    .venv-unsloth/bin/python src/evercycle/train_qwen4.py --data data/qa/train.jsonl --val data/qa/val.jsonl \
        --out models/qwen4-strudel --epochs 3
    ... --data data/qa2/train.jsonl --val data/qa2/val.jsonl --out models/evercycle-qwen4-v2 --epochs 2 --max-seq 2048
    ... --max-steps 30 --out models/qwen4-trial      # a trial: seconds a step and the peak of memory

The adapter is trained on the GGUF itself (Unsloth's packed GGUF training), on the attention and
the gated delta net of every layer. The routed experts stay frozen: adapters on them take 44 GB
(`--experts`, for a rented card). The loss counts the answers only. Layers that do not fit the
GPU are streamed from RAM (`offload_layers="auto"`), so nothing else may hold the GPU: stop the
model in Ollama first (`ollama stop MODEL`). It peaks at 20 GB of VRAM and 39 GB of RAM.

Rows are rendered with thinking off (`enable_thinking=False`), which is what `--effort none` asks
for when the model writes: "Reasoning effort is set to off." and an empty `<think></think>` before
the answer. The template's default says "set to high" above the same empty block, and rows like
that would teach the model not to think when it is told to.

Python 3.11.8 or later: Triton compiles its kernels in threads, and `ast.parse` in threads fails
on 3.11.7 ("AST constructor recursion depth mismatch").

It leaves OUT/adapter (PEFT), OUT/gguf (the adapter for llama.cpp, to be used with the very GGUF
it was trained on) and OUT/run.json (settings, loss, seconds a step, peak memory).
"""

from __future__ import annotations

import argparse
import json
import os
import resource
import statistics
import time
from pathlib import Path

PROJECT = Path(__file__).resolve().parents[2]
os.environ.setdefault("CUDA_DEVICE_ORDER", "PCI_BUS_ID")
os.environ.setdefault("CUDA_VISIBLE_DEVICES", "0")  # the 4090; offload_layers streams the layers on one GPU
os.environ.setdefault("HF_HUB_CACHE", str(PROJECT / "models" / "hf"))  # the GGUF is kept on the NVMe, beside the checkpoints
os.environ.setdefault("HF_HUB_DISABLE_TELEMETRY", "1")

REPO = "unsloth/Qwen4-35B-A3B-GGUF"
ATTENTION = ["q_proj", "k_proj", "v_proj", "o_proj", "in_proj_qkv", "in_proj_z", "out_proj"]
EXPERTS = ["gate_up_proj", "down_proj"]
USER, ASSISTANT = "<|im_start|>user\n", "<|im_start|>assistant\n"


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--data", type=Path, required=True, help="rows as {\"messages\": [...]} lines (data/qa/train.jsonl)")
    ap.add_argument("--val", type=Path, help="held-out rows: their loss is measured before and after")
    ap.add_argument("--val-rows", type=int, default=40, help="so many of them, questions and edits each: a forward pass is slow with layers in RAM")
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--quant", default="UD-Q4_K_XL")
    ap.add_argument("--max-seq", type=int, default=1536, help="longer rows are left out; the longest edit row of data/qa is 1,361 tokens")
    ap.add_argument("--rank", type=int, default=16)
    ap.add_argument("--alpha", type=int, help="the rank when left out")
    ap.add_argument("--lr", type=float, default=2e-4)
    ap.add_argument("--epochs", type=float, default=3.0)
    ap.add_argument("--max-steps", type=int, default=-1, help="stop after so many steps, whatever --epochs says")
    ap.add_argument("--batch", type=int, default=1)
    ap.add_argument("--accum", type=int, default=4)
    ap.add_argument("--experts", action="store_true", help="adapters on the routed experts too (44 GB at 1,024 tokens)")
    ap.add_argument("--seed", type=int, default=3407)
    ap.add_argument("--ask", type=int, default=3, help="after training, answer so many held-out questions (0: none)")
    args = ap.parse_args(argv)

    from unsloth import FastLanguageModel  # before transformers, as Unsloth asks
    import torch
    from datasets import load_dataset
    from transformers import TrainerCallback
    from trl import SFTConfig, SFTTrainer
    from unsloth.chat_templates import train_on_responses_only

    t_load = time.monotonic()
    model, tokenizer = FastLanguageModel.from_pretrained(
        model_name=REPO, gguf_file=f"{args.quant}/Qwen4-35B-A3B-{args.quant}-00001-of-00002.gguf", gguf_packed=True,
        offload_layers="auto", max_seq_length=args.max_seq)
    loaded = {"seconds": round(time.monotonic() - t_load), "gpu_gb": round(torch.cuda.memory_allocated() / 2**30, 2)}
    print(f"loaded in {loaded['seconds']} s, {loaded['gpu_gb']} GB of weights on the GPU", flush=True)
    extra = {"target_parameters": EXPERTS} if args.experts else {}
    model = FastLanguageModel.get_peft_model(
        model, r=args.rank, target_modules=ATTENTION, lora_alpha=args.alpha or args.rank, lora_dropout=0, bias="none",
        use_gradient_checkpointing="unsloth", random_state=args.seed, **extra)
    model.print_trainable_parameters()

    def text(batch):
        texts = [tokenizer.apply_chat_template(m, tokenize=False, add_generation_prompt=False, enable_thinking=False) for m in batch["messages"]]
        return {"text": texts, "n": [len(tokenizer(t).input_ids) for t in texts]}

    def rows(path: Path):
        ds = load_dataset("json", data_files=str(path), split="train").map(text, batched=True)
        kept = ds.filter(lambda r: 0 < r["n"] <= args.max_seq)
        print(f"{path}: {len(kept)} rows of {len(ds)} fit {args.max_seq} tokens (longest kept {max(kept['n'])}, mean {sum(kept['n']) // len(kept)})", flush=True)
        return kept

    train = rows(args.data).shuffle(seed=args.seed)
    val = None
    if args.val and args.val_rows:  # questions and edits apart: one loss over both would hide which of them is learned by heart
        held = rows(args.val).shuffle(seed=args.seed)
        parts = {"questions": held.filter(lambda k: k in ("effect", "named"), input_columns="kind"), "edits": held.filter(lambda k: k in ("edit", "recovery"), input_columns="kind")}
        val = {name: ds.select(range(min(args.val_rows, len(ds)))) for name, ds in parts.items() if len(ds)}
    print("a row as the trainer sees it:\n" + train[0]["text"][:700], flush=True)

    steps: list[float] = []

    class Clock(TrainerCallback):
        def on_step_begin(self, *a, **k):
            self.t = time.monotonic()

        def on_step_end(self, *a, **k):
            steps.append(time.monotonic() - self.t)

    trainer = SFTTrainer(
        model=model, tokenizer=tokenizer, train_dataset=train, eval_dataset=val, callbacks=[Clock()],
        args=SFTConfig(
            dataset_text_field="text", max_length=args.max_seq, per_device_train_batch_size=args.batch, per_device_eval_batch_size=1,
            gradient_accumulation_steps=args.accum, warmup_steps=5, num_train_epochs=args.epochs, max_steps=args.max_steps,
            learning_rate=args.lr, logging_steps=1 if args.max_steps > 0 else 10, optim="adamw_8bit", weight_decay=0.001,
            lr_scheduler_type="linear", seed=args.seed, output_dir=str(args.out / "checkpoints"), save_strategy="epoch",
            eval_strategy="epoch" if val and args.max_steps < 0 else "no", report_to="none"))
    trainer = train_on_responses_only(trainer, instruction_part=USER, response_part=ASSISTANT)

    def val_loss() -> dict[str, float] | None:
        if val is None:
            return None
        try:
            return {k[len("eval_"):-len("_loss")]: round(v, 4) for k, v in trainer.evaluate().items() if k.endswith("_loss")}
        except Exception as err:  # the loss of the held-out rows is a measurement, not a reason to lose the run
            print(f"no held-out loss: {err}", flush=True)
            return None

    before = val_loss()
    print(f"held-out loss before: {before}", flush=True)
    stats = trainer.train()
    after = val_loss()
    print(f"held-out loss after: {after}", flush=True)

    args.out.mkdir(parents=True, exist_ok=True)
    model.save_pretrained(str(args.out / "adapter"))
    tokenizer.save_pretrained(str(args.out / "adapter"))
    gguf = None
    try:
        model.save_pretrained_gguf(str(args.out / "gguf"), tokenizer, save_method="lora", quantization_method="q8_0")
        gguf = sorted(str(p) for p in (args.out / "gguf").rglob("*.gguf"))
    except Exception as err:
        print(f"the adapter was not written as GGUF: {err}", flush=True)

    run = {
        "data": str(args.data), "rows": len(train), "quant": args.quant, "max_seq": args.max_seq, "rank": args.rank, "alpha": args.alpha or args.rank,
        "lr": args.lr, "epochs": args.epochs, "max_steps": args.max_steps, "batch": args.batch, "accum": args.accum, "experts": args.experts,
        "loaded": loaded, "steps": len(steps), "first_step_s": round(steps[0], 1) if steps else None,
        "step_s": round(statistics.median(steps[1:]), 2) if len(steps) > 1 else None, "train_s": round(stats.metrics["train_runtime"]),
        "train_loss": round(stats.metrics["train_loss"], 4), "val_loss_before": before, "val_loss_after": after,
        "peak_gpu_gb": round(torch.cuda.max_memory_reserved() / 2**30, 2), "peak_ram_gb": round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 2**20, 1),
        "gguf": gguf, "log": [{k: v for k, v in r.items() if k in ("step", "epoch", "loss", "learning_rate") or k.endswith("_loss")} for r in trainer.state.log_history],
    }
    (args.out / "run.json").write_text(json.dumps(run, indent=1))
    print(json.dumps({k: v for k, v in run.items() if k != "log"}, indent=1), flush=True)

    if args.ask and args.val:
        FastLanguageModel.for_inference(model)
        asked = [json.loads(line) for line in args.val.read_text().splitlines()[: args.ask]]
        for r in asked:
            inputs = tokenizer.apply_chat_template(r["messages"][:1], add_generation_prompt=True, enable_thinking=False, return_tensors="pt",
                                                   tokenize=True, return_dict=True).to("cuda")
            got = model.generate(**inputs, max_new_tokens=160, temperature=0.7, top_p=0.8, top_k=20)
            print("\nQ:", r["messages"][0]["content"][:300], "\nA:", tokenizer.decode(got[0][inputs["input_ids"].shape[1]:], skip_special_tokens=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
