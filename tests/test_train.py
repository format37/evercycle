"""Training-example encoders, tested with a toy tokenizer (no torch, no weights)."""

import random

from evercycle import examples as E
from evercycle import train as T

CODE = 'setcpm(30)\n\n// kick\n$: s("bd*4").bank("RolandTR909")\n\n// hats\n$: s("hh*8").gain("0.5 0.3")\n\n// bass\n$: note("c2 [~ eb2]").s("sawtooth").lpf(700)\n'


class ToyLM:
    """One token per character; ids above 10 are text."""

    mask_id, pad_id, expand_id = 1, 2, 3

    class tok:
        bos_token_id = 4

    def encode(self, text):
        return [ord(c) + 10 for c in text]

    def decode(self, ids):
        return "".join(chr(i - 10) for i in ids if i > 10)


def test_canvas_size_leaves_room_for_a_pad():
    rng = random.Random(0)
    for n in (1, 15, 16, 17, 100):
        for _ in range(50):
            size = T.canvas_size(n, rng)
            assert size > n and size % T.CANVAS_STEP == 0 and size <= T.MAX_CANVAS
    assert T.canvas_size(T.MAX_CANVAS, rng) is None


def test_fixed_canvas_example_restores_to_the_program():
    lm, rng = ToyLM(), random.Random(1)
    for _ in range(40):
        ex = E.layer_example(CODE, "// @cpm 30\n", rng, keep_comment=1.0)
        enc = T.encode_example(lm, ex, rng)
        ids, masked = enc["ids"], enc["masked"]
        assert masked and all(0 < m < len(ids) for m in masked)
        lo = len(lm.encode(ex.prefix))
        assert all(lo <= m for m in masked)  # only the canvas is ever masked
        assert lm.decode(ids) == ex.text  # pads vanish in decoding: the program is intact
        assert ids.count(lm.pad_id) >= 1
    full = T.encode_example(lm, ex, rng, t=1.0)
    lo, n_t = len(lm.encode(ex.prefix)), len(lm.encode(ex.target))
    assert set(range(lo, lo + n_t)) <= set(full["masked"])  # t = 1 masks the whole target


def test_long_context_is_cut_around_the_hole():
    lm, rng = ToyLM(), random.Random(2)
    ex = E.Example("H" * 60 + "p" * 3000, "TARGET", "s" * 3000, "layer")
    enc = T.encode_example(lm, ex, rng, max_len=512)
    assert len(enc["ids"]) <= 512
    text = lm.decode(enc["ids"])
    assert text.startswith("H" * 48) and "TARGET" in text and "pTARGET" in text


def test_dynamic_example_merges_masks_and_appends_deletes():
    lm = ToyLM()
    seen_expand = seen_delete = 0
    for seed in range(60):
        rng = random.Random(seed)
        ex = E.layer_example(CODE, "", rng, keep_comment=1.0)
        enc = T.encode_dynamic(lm, ex, rng, max_delete=8)
        ids, masked, labels = enc["ids"], enc["masked"], enc["labels"]
        assert ids[0] == lm.tok.bos_token_id and ids[-1] == lm.pad_id
        n_pre = 1 + len(lm.encode(ex.prefix))
        tgt = lm.encode(ex.target)
        mid = ids[n_pre : len(ids) - len(lm.encode(ex.suffix)) - 1]
        deletes = [t for t in mid if t == lm.pad_id]
        kept = [t for t in mid if t != lm.pad_id]
        # every merge removed exactly one target token from the sequence
        assert len(kept) + len(labels) == len(tgt)
        assert all(labels[at] == lm.expand_id and at in masked for at in labels)
        # deletes sit after the content and are always masked
        assert mid[len(kept):] == deletes
        assert all((n_pre + len(kept) + j) in masked for j in range(len(deletes)))
        seen_expand += bool(labels)
        seen_delete += bool(deletes)
    assert seen_expand > 10 and seen_delete > 10


def test_batches_respect_the_token_budget():
    rng = random.Random(0)
    examples = [{"ids": [0] * n, "masked": [1], "kind": "layer"} for n in [50, 60, 500, 520, 900, 40, 45]]
    for b in T.batches(examples, rng, max_tokens=1100):
        assert max(len(e["ids"]) for e in b) * len(b) <= 1100 or len(b) == 1
    assert sum(len(b) for b in T.batches(examples, rng, max_tokens=1100)) == len(examples)


class ToyTok:
    """One token per character plus a leading start token, like the real tokenizer call."""

    eos_token_id, mask_token_id = 2, 5

    def __call__(self, text, add_special_tokens=True):
        return {"input_ids": [ord(c) + 10 for c in text]}


def test_block_diffusion_example_and_attention():
    import pytest

    torch = pytest.importorskip("torch")
    from evercycle import train_bd as BD

    tok, rng = ToyTok(), random.Random(0)
    ex = E.Example("// @cpm 30\nsetcpm(30)\n// kick\n", '$: s("bd*4")\n', "\n// hats\n$: s(\"hh*8\")\n", "layer")
    for _ in range(20):
        enc = BD.encode(tok, ex, rng)
        ids, start = enc["ids"], enc["start"]
        prompt = BD.fim_ids(tok, ex.prefix, ex.suffix, 1024)
        assert len(ids) % BD.BLOCK == 0 and start % BD.BLOCK == 0 and start <= len(prompt) < start + BD.BLOCK
        assert ids[: len(prompt)] == prompt and ids[len(prompt) + len(ex.target)] == tok.eos_token_id
        assert all(start + m >= len(prompt) for m in enc["masked"])  # the prompt is never masked
        blocks = {m // BD.BLOCK for m in enc["masked"]}
        assert blocks == set(range((len(ids) - start) // BD.BLOCK))  # every block of the fill has a mask
    x, pos, allow, labels = BD.collate(tok, [enc], "cpu")
    size, m = len(ids), len(ids) - start
    block = lambda p: int(pos[0, p]) // BD.BLOCK
    for q in range(size + m):
        for k in range(size + m):
            clean_q, clean_k = q < size, k < size
            want = (block(k) <= block(q)) if clean_q and clean_k else (block(k) < block(q)) if clean_k else (not clean_q and block(k) == block(q))
            assert bool(allow[0, q, k]) == want, (q, k)
    assert torch.equal(pos[0, size:], torch.arange(start, size))
    at = (labels[0] != -100).nonzero().flatten()
    assert (at >= size).all() and (x[0, at] == tok.mask_token_id).all()
    assert torch.equal(labels[0, at], torch.tensor(ids)[at - size + start])
    # a second, shorter example pads without leaving an attention row empty
    short = BD.encode(tok, E.Example("a\n", "$: s(\"x\")\n", "", "layer"), rng)
    x2, _, allow2, _ = BD.collate(tok, [enc, short], "cpu")
    assert allow2.any(dim=-1).all()


def test_ranked_top_slice_keeps_the_best_distinct_fills(tmp_path):
    import json

    from evercycle import ranked

    def cand(fill, total, ok=True, op="add", chosen=False, hole=True):
        return {"op": op, "note": "", "code": "P" + fill + "S", "hole": ["P", fill, "S", "layer"] if hole else None,
                "score": {"total": total, "ok": ok, "terms": {}, "failed": []}, "chosen": chosen}

    steps = [
        {"step": 0, "tags": {"key": "C:minor", "cpm": 31.5}, "candidates": [cand("a\n", 0.90), cand("b\n", 0.89), cand("c\n", 0.70), cand("d\n", 0.95, ok=False)]},
        {"step": 1, "tags": {}, "candidates": [cand("a\n", 0.80, op="vary"), cand("e\n", 0.5, hole=False)]},
        {"step": 2, "tags": {}, "candidates": [cand("a\n", 0.99), cand(" a \n", 0.98), cand("f\n", 0.97)]},
    ]
    run = tmp_path / "r1"
    run.mkdir()
    (run / "steps.jsonl").write_text("".join(json.dumps(s) + "\n" for s in steps))
    rows = ranked.top_slice([run / "steps.jsonl"], margin=0.03, per_step=2, per_fill=2)
    got = [(r["step"], r["target"], r["reward"]) for r in rows]
    # step 0: the two near the top; the failed 0.95 and the distant 0.70 are out.
    # step 1: "a" again (second and last copy allowed). step 2: "a" is used up, so "f" only.
    assert got == [(0, "a\n", 0.9), (0, "b\n", 0.89), (1, "a\n", 0.8), (2, "f\n", 0.97)]
    assert rows[0]["prefix"] == "// @key C:minor\n// @cpm 31.5\n// @intent grow\nP" and rows[0]["suffix"] == "S"
    assert rows[2]["prefix"].startswith("// @intent vary\n")


def test_fim_prompt_is_cut_around_the_hole():
    from evercycle.models.diffcoder import fim_ids

    tok = ToyTok()
    text = lambda ids: "".join(chr(i - 10) for i in ids)
    short = fim_ids(tok, "abc", "xyz", 100)
    assert text(short) == "<[fim-suffix]>xyz<[fim-prefix]>abc<[fim-middle]>"
    long = fim_ids(tok, "H" * 48 + "p" * 500 + "NEAR", "ALSO" + "s" * 500, 200)
    got = text(long)
    assert len(long) <= 200 + 3 * 16  # the three markers are single tokens in the real tokenizer
    assert "<[fim-prefix]>" + "H" * 48 in got and got.endswith("NEAR<[fim-middle]>") and "<[fim-suffix]>ALSO" in got
