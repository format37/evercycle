"""Cheap signal measurements on rendered audio: level, clipping, silence, spectral balance,
and a loudness map over frequency and time, whose cell-by-cell difference is the distance
between two versions of a program (novelty, transitions, how far a step moves) when no learned
audio encoder (CLAP) is plugged in."""

from __future__ import annotations

import io
import wave

import numpy as np

EPS = 1e-10


def decode_wav(data: bytes) -> tuple[np.ndarray, int]:
    """16-bit PCM WAV bytes -> float32 array (frames, channels) in [-1, 1] and the sample rate."""
    with wave.open(io.BytesIO(data), "rb") as w:
        if w.getsampwidth() != 2:
            raise ValueError("expected 16-bit PCM")
        sr, ch = w.getframerate(), w.getnchannels()
        x = np.frombuffer(w.readframes(w.getnframes()), dtype="<i2").astype(np.float32) / 32768.0
    return x.reshape(-1, ch), sr


def db(x: float) -> float:
    return float(20.0 * np.log10(max(x, EPS)))


def _spectrogram(mono: np.ndarray, win: int = 2048, hop: int = 512) -> np.ndarray:
    if len(mono) < win:
        mono = np.pad(mono, (0, win - len(mono)))
    n = 1 + (len(mono) - win) // hop
    idx = np.arange(win)[None, :] + hop * np.arange(n)[:, None]
    frames = mono[idx] * np.hanning(win)[None, :]
    return np.abs(np.fft.rfft(frames, axis=1)) ** 2  # (frames, bins)


def _band_matrix(sr: int, win: int, bands: int = 32, fmin: float = 30.0) -> np.ndarray:
    freqs = np.fft.rfftfreq(win, 1.0 / sr)
    edges = np.geomspace(fmin, min(16000.0, sr / 2), bands + 1)
    m = np.zeros((bands, len(freqs)), dtype=np.float32)
    for i in range(bands):
        m[i, (freqs >= edges[i]) & (freqs < edges[i + 1])] = 1.0
    return m


def measure(x: np.ndarray, sr: int) -> dict[str, float]:
    mono = x.mean(axis=1)
    peak = float(np.abs(x).max()) if x.size else 0.0
    rms = float(np.sqrt(np.mean(mono**2))) if mono.size else 0.0
    hop = max(1, int(0.05 * sr))
    n = len(mono) // hop
    win_rms = np.sqrt(np.mean(mono[: n * hop].reshape(n, hop) ** 2, axis=1)) if n else np.zeros(1)
    spec = _spectrogram(mono)
    power = spec.mean(axis=0)
    freqs = np.fft.rfftfreq(2048, 1.0 / sr)
    total = float(power.sum()) + EPS

    def share(lo: float, hi: float) -> float:
        return float(power[(freqs >= lo) & (freqs < hi)].sum() / total)

    out = {
        "seconds": len(mono) / sr,
        "rms_db": db(rms),
        "peak_db": db(peak),
        "crest_db": db(peak) - db(rms),
        # 16-bit export clips at full scale, so full-scale samples are the clipping signal.
        "clip_frac": float(np.mean(np.abs(x) >= 0.999)) if x.size else 0.0,
        "silence_frac": float(np.mean(20 * np.log10(win_rms + EPS) < -60.0)),
        "dc": float(abs(mono.mean())) if mono.size else 0.0,
        "centroid_hz": float((freqs * power).sum() / total),
        "sub": share(0, 60),
        "bass": share(60, 250),
        "mid": share(250, 2000),
        "high": share(2000, 8000),
        "air": share(8000, sr / 2 + 1),
        "loudness_range_db": float(np.percentile(20 * np.log10(win_rms + EPS), 95) - np.percentile(20 * np.log10(win_rms + EPS), 10)),
    }
    if x.shape[1] == 2:
        mid, side = (x[:, 0] + x[:, 1]) / 2, (x[:, 0] - x[:, 1]) / 2
        out["width"] = float(np.sqrt(np.mean(side**2)) / (np.sqrt(np.mean(mid**2)) + EPS))
    return out


SLOTS_PER_CYCLE = 16  # time resolution of `profile`: a sixteenth note in 4/4


def profile(x: np.ndarray, sr: int, slots: int = 64, bands: int = 48, floor_db: float = 40.0) -> np.ndarray:
    """What a clip sounds like, as a map of loudness over frequency and time: `bands` bands on a
    log scale by `slots` equal stretches of the clip, in dB under the loudest cell, with
    everything more than `floor_db` below it cut off as inaudible in the mix. Two clips of the
    same span of the same piece line up cell by cell, which is what `distance` compares; callers
    pass SLOTS_PER_CYCLE slots for every cycle. Level-independent: loudness alone is not change.

    It replaced a vector of time-averaged band statistics, which could not see when in the bar
    something happens: turning a four-on-the-floor kick into `bd(3,8)` moved that by 0.0009, less
    than a change of reverb size."""
    mono = x.mean(axis=1)
    mono = mono / (np.sqrt(np.mean(mono**2)) + EPS)
    win = 1 << int(round(np.log2(sr * 0.046)))  # 1024 samples at 22.05 kHz, 2048 at 44.1 kHz
    energy = _spectrogram(mono, win, win // 4) @ _band_matrix(sr, win, bands).T  # (frames, bands)
    slot = np.minimum((np.arange(len(energy)) * slots) // len(energy), slots - 1)
    count = np.maximum(1, np.bincount(slot, minlength=slots))
    cells = np.stack([np.bincount(slot, weights=energy[:, b], minlength=slots) / count for b in range(bands)])
    level = 10.0 * np.log10(cells + EPS)
    return (np.maximum(level, level.max() - floor_db) - level.max()).astype(np.float32)


def distance(a: np.ndarray, b: np.ndarray, jnd_db: float = 1.5, cap_db: float = 12.0) -> float:
    """How different two clips sound, 0..1. For two maps of `profile`: the share of the audible
    time-frequency plane that changed, a cell counting from `jnd_db` of difference (below that
    nobody hears it) up to fully at `cap_db`. For two embedding vectors: their cosine distance."""
    if a.ndim == 1 and b.ndim == 1:
        return cosine_distance(a, b)
    if a.shape != b.shape:
        raise ValueError(f"clips of different spans do not line up: {a.shape} against {b.shape}")
    return float((np.clip(np.abs(a - b) - jnd_db, 0.0, cap_db - jnd_db) / (cap_db - jnd_db)).mean())


def cosine_distance(a: np.ndarray, b: np.ndarray) -> float:
    return float(1.0 - np.dot(a, b) / ((np.linalg.norm(a) * np.linalg.norm(b)) + EPS))
