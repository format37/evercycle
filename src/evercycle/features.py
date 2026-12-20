"""Symbolic features of a pattern, computed from engine events (no audio needed)."""

from __future__ import annotations

import bisect
import math
from collections import Counter
from typing import Any

import numpy as np

# Krumhansl-Kessler key profiles
_MAJOR = np.array([6.35, 2.23, 3.48, 2.33, 4.38, 4.09, 2.52, 5.19, 2.39, 3.66, 2.29, 2.88])
_MINOR = np.array([6.33, 2.68, 3.52, 5.38, 2.60, 3.53, 2.54, 4.75, 3.98, 2.69, 3.34, 3.17])
_MAJOR_SCALE = (0, 2, 4, 5, 7, 9, 11)
_MINOR_SCALE = (0, 2, 3, 5, 7, 8, 10)
NOTE_NAMES = ["C", "C#", "D", "Eb", "E", "F", "F#", "G", "Ab", "A", "Bb", "B"]


# Deciles of events per second over the usable Strudel-Synth programs (data/corpus/programs.jsonl).
# The @energy tag is the position of a program in this distribution, so it spreads evenly over 0..1.
EPS_DECILES = (0.28, 5.49, 7.8, 9.84, 11.73, 13.84, 16.25, 19.2, 23.37, 30.48, 286.69)


def energy_tag(events_per_second: float) -> float:
    """Quantile of the event density among corpus programs, 0..1."""
    q = EPS_DECILES
    if events_per_second <= q[0]:
        return 0.0
    if events_per_second >= q[-1]:
        return 1.0
    i = bisect.bisect_right(q, events_per_second) - 1
    return (i + (events_per_second - q[i]) / (q[i + 1] - q[i])) / 10.0


def density_for(energy: float) -> float:
    """Inverse of energy_tag: the events per second that sit at this quantile."""
    q = EPS_DECILES
    x = min(max(energy, 0.0), 1.0) * 10.0
    i = min(int(x), 9)
    return q[i] + (x - i) * (q[i + 1] - q[i])



def voice_of(hap: dict[str, Any]) -> str:
    s = hap.get("s")
    if s is None:
        return "triangle" if "midi" in hap else "?"
    name = str(s).split(":")[0]
    return f"{hap['bank']}_{name}" if hap.get("bank") else name


def estimate_key(pc_weights: np.ndarray) -> tuple[str, float, float]:
    """Best key name, its profile correlation, and the share of weight inside that key's scale."""
    if pc_weights.sum() <= 0:
        return "none", 0.0, 0.0
    best = ("none", -2.0, 0.0)
    for tonic in range(12):
        for profile, scale, mode in ((_MAJOR, _MAJOR_SCALE, "major"), (_MINOR, _MINOR_SCALE, "minor")):
            r = float(np.corrcoef(np.roll(profile, tonic), pc_weights)[0, 1])
            if r > best[1]:
                inside = sum(pc_weights[(tonic + d) % 12] for d in scale) / pc_weights.sum()
                best = (f"{NOTE_NAMES[tonic]}:{mode}", r, float(inside))
    return best


_TONICS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
_SCALES = {"major": _MAJOR_SCALE, "minor": _MINOR_SCALE, "ionian": _MAJOR_SCALE, "aeolian": _MINOR_SCALE,
           "dorian": (0, 2, 3, 5, 7, 9, 10), "phrygian": (0, 1, 3, 5, 7, 8, 10), "lydian": (0, 2, 4, 6, 7, 9, 11),
           "mixolydian": (0, 2, 4, 5, 7, 9, 10)}


def in_key(pc_weights, key: str | None) -> float | None:
    """Share of sounding pitch weight inside a named key such as "C:minor" or "F#:dorian";
    None when the key cannot be read or nothing pitched sounds."""
    if not key or ":" not in key or pc_weights is None:
        return None
    tonic, mode = key.split(":", 1)
    tonic = tonic.strip()
    if not tonic or tonic[0].upper() not in _TONICS or mode.strip().lower() not in _SCALES:
        return None
    root = _TONICS[tonic[0].upper()] + sum({"#": 1, "s": 1, "b": -1}.get(ch, 0) for ch in tonic[1:].rstrip("0123456789"))
    w = np.asarray(pc_weights, dtype=float)
    if w.sum() <= 0:
        return None
    return float(sum(w[(root + d) % 12] for d in _SCALES[mode.strip().lower()]) / w.sum())


def symbolic(haps: list[dict[str, Any]], cps: float, cycles: int) -> dict[str, Any]:
    n = len(haps)
    seconds = cycles / cps if cps > 0 else float("nan")
    out: dict[str, Any] = {
        "events": n,
        "events_per_cycle": n / cycles if cycles else 0.0,
        "events_per_second": n / seconds if seconds else 0.0,
        "bpm": cps * 240,
    }
    if n == 0:
        out.update(voices=0, pitched_ratio=0.0, key="none", key_strength=0.0, in_scale=0.0, bass=False, pc=[0.0] * 12,
                   register=(0, 0), grid_fit=0.0, offbeat=0.0, onset_entropy=0.0, polyphony_max=0,
                   cycle_variation=0.0, density_by_voice={})
        return out

    voices = Counter(voice_of(h) for h in haps)
    pitched = [h for h in haps if isinstance(h.get("midi"), (int, float)) and math.isfinite(h["midi"])]
    pc = np.zeros(12)
    for h in pitched:
        pc[int(round(h["midi"])) % 12] += max(1e-3, h["e"] - h["b"])
    key, strength, inside = estimate_key(pc) if len(pitched) >= 4 else ("none", 0.0, 0.0)
    midis = [h["midi"] for h in pitched]

    # Rhythm: position of each onset inside its cycle.
    pos = np.array([h["b"] % 1.0 for h in haps])
    def near_grid(steps: int, tol: float = 0.004) -> np.ndarray:
        x = pos * steps
        return np.abs(x - np.round(x)) < tol * steps
    on48 = near_grid(48)  # 16ths and triplets
    on8 = near_grid(8)
    hist = np.bincount(np.floor(pos * 16).astype(int) % 16, minlength=16).astype(float)
    p = hist / hist.sum()
    entropy = float(-(p[p > 0] * np.log2(p[p > 0])).sum() / 4.0)  # 0..1

    # Polyphony: maximum number of simultaneously sounding events.
    edges = sorted([(h["b"], 1) for h in haps] + [(h["e"], -1) for h in haps], key=lambda t: (t[0], t[1]))
    cur = peak = 0
    for _, d in edges:
        cur += d
        peak = max(peak, cur)

    # Does the pattern change from cycle to cycle, or is it a one-cycle loop?
    sig: list[tuple] = []
    for c in range(cycles):
        base = min((h["b"] for h in haps), default=0)
        start = math.floor(base) + c
        sig.append(tuple(sorted((round(h["b"] - start, 3), voice_of(h), h.get("midi") or -1.0) for h in haps if start <= h["b"] < start + 1)))
    changes = sum(1 for a, b in zip(sig, sig[1:]) if a != b)
    variation = changes / (cycles - 1) if cycles > 1 else 0.0

    out.update(
        voices=len(voices),
        pitched_ratio=len(pitched) / n,
        key=key,
        key_strength=strength,
        in_scale=inside,
        pc=[round(float(x), 4) for x in pc],  # sounding time per pitch class, for checks against a session key
        bass=any(m < 48 for m in midis),
        register=(min(midis), max(midis)) if midis else (0, 0),
        grid_fit=float(on48.mean()),
        offbeat=float(1.0 - on8.mean()),
        onset_entropy=entropy,
        polyphony_max=peak,
        cycle_variation=variation,
        density_by_voice={k: v / cycles for k, v in voices.most_common(12)},
    )
    return out
