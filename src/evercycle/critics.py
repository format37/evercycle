"""Learned critics that plug into `reward.measure`: text-audio alignment and audio embeddings
(CLAP) and aesthetics (Audiobox Aesthetics).

Audio is loudness-normalised before any critic hears it, so "louder" cannot buy a better score.
A critic maps (audio, sample rate, prompt) to a number in [0, 1]. Evaluation-only judges must
not be added to `load`: the reward and the evaluation have to use different models.
"""

from __future__ import annotations

from typing import Callable

import numpy as np

TARGET_LUFS = -16.0

# What each style tag means to the text-audio critic (docs/kickoff.md, answers from Alex).
STYLE_PROMPTS = {
    "techno": "driving techno with a four-on-the-floor kick, hypnotic synth loops and hi-hats",
    "electro": "electro with syncopated 808 drum machine beats and robotic synth bass",
    "drum and bass": "fast drum and bass with breakbeats and a deep sub bass",
    "kraftwerk": "minimal electro-pop in the style of Kraftwerk, clean analog synth melodies and a mechanical drum machine",
    "hard industrial techno": "dark hard industrial techno, distorted pounding kick, metallic percussion, runway show soundtrack",
    "ambient": "calm beatless ambient music, slowly evolving synth pads and drones with long reverb, no drums",
    "lo-fi": "lo-fi hip hop beat, mellow jazzy electric piano chords, soft dusty swung drums, warm bass and vinyl crackle",
    "synthwave": "retro 1980s synthwave, pulsing analog synth bass, gated reverb snare, lush detuned pads and a nostalgic synth lead",
}
# Other ways people write a style, by its name here.
STYLE_ALIASES = {"lofi": "lo-fi", "lo fi": "lo-fi", "lo-fi hip hop": "lo-fi", "lofi hip hop": "lo-fi", "lo-fi hip-hop": "lo-fi", "chillhop": "lo-fi",
                 "synth wave": "synthwave", "retrowave": "synthwave", "outrun": "synthwave",
                 "dnb": "drum and bass", "drum & bass": "drum and bass", "drum n bass": "drum and bass", "drum'n'bass": "drum and bass"}
# Styles without a drum beat: the controller adds no drum layer to them, and a listener is told
# not to hear the missing beat as a fault.
BEATLESS = {"ambient"}


def canonical_style(style: str | None) -> str | None:
    """A style as this project spells it ("LoFi" -> "lo-fi"); any other text in lower case."""
    if not style or not style.strip():
        return None
    text = " ".join(style.lower().split())
    return STYLE_ALIASES.get(text, text)


def beatless(style: str | None) -> bool:
    return canonical_style(style) in BEATLESS


def style_prompt(style: str | None) -> str | None:
    if not style:
        return None
    return STYLE_PROMPTS.get(canonical_style(style), style)


def loudness_normalise(x: np.ndarray, sr: int, target: float = TARGET_LUFS) -> np.ndarray:
    """Scale to a common integrated loudness (ITU-R BS.1770). Very short or silent audio is
    peak-normalised instead."""
    x = np.asarray(x, dtype=np.float32)
    peak = float(np.abs(x).max()) if x.size else 0.0
    if peak < 1e-6:
        return x
    try:
        import pyloudnorm

        lufs = pyloudnorm.Meter(sr).integrated_loudness(x.astype(np.float64))
        gain = 10 ** ((target - lufs) / 20) if np.isfinite(lufs) else 0.5 / peak
    except Exception:  # shorter than one gating block
        gain = 0.5 / peak
    return (x * min(gain, 0.99 / peak)).astype(np.float32)  # never push the peak past full scale


def _resample(mono: np.ndarray, sr: int, to: int):
    import torch
    import torchaudio

    return torchaudio.functional.resample(torch.from_numpy(np.ascontiguousarray(mono)), sr, to)


class Clap:
    """CLAP through transformers: `align` scores audio against a text prompt, `embed` gives the
    audio embedding used for transition and novelty distances.

    The reward uses laion/larger_clap_music_and_speech; laion/clap-htsat-unfused is kept for
    evaluation. Do not use laion/larger_clap_music: the text tower of that published checkpoint is
    untrained (its weights have the statistics of the initialiser), so every prompt gets the same
    embedding and text-audio similarity is noise."""

    SR = 48000

    def __init__(self, path: str = "laion/larger_clap_music_and_speech", device: str = "cuda", lo: float = 0.0, hi: float = 0.5,
                 styles: dict[str, list[float]] | None = None):
        import torch
        from transformers import ClapModel, ClapProcessor

        self.torch = torch
        self.model = ClapModel.from_pretrained(path).to(device).eval()
        self.proc = ClapProcessor.from_pretrained(path)
        self.device = device
        # Cosine similarities are mapped onto 0..1. Each style prompt has its own range, read off
        # the corpus: the median program scores 0 and the 99th percentile 1, because prompts differ
        # a lot in how similar they are to music in general. Other prompts use the common range.
        self.lo, self.hi = lo, hi
        self.styles = {k.lower(): tuple(v) for k, v in (styles or {}).items()}
        self._text: dict[str, np.ndarray] = {}

    WINDOW_S = 10  # what the encoder takes in

    def embed(self, x: np.ndarray, sr: int) -> np.ndarray:
        torch = self.torch
        # The processor cuts a longer clip to a window of ten seconds at a random place
        # (truncation "rand_trunc"), so the same audio gave another embedding every time: four
        # cycles are longer than that under 96 bpm, eight cycles under 192. The first ten
        # seconds are taken here instead.
        mono = _resample(loudness_normalise(x, sr).mean(axis=1), sr, self.SR).numpy()[: self.SR * self.WINDOW_S]
        inputs = self.proc(audio=[mono], sampling_rate=self.SR, return_tensors="pt").to(self.device)
        with torch.no_grad():
            e = self.model.get_audio_features(**inputs)
        e = getattr(e, "pooler_output", e)[0].float()
        return (e / e.norm()).cpu().numpy()

    def text(self, prompt: str) -> np.ndarray:
        if prompt not in self._text:
            torch = self.torch
            inputs = self.proc(text=[prompt], return_tensors="pt", padding=True).to(self.device)
            with torch.no_grad():
                e = self.model.get_text_features(**inputs)
            e = getattr(e, "pooler_output", e)[0].float()
            self._text[prompt] = (e / e.norm()).cpu().numpy()
        return self._text[prompt]

    def similarity(self, emb: np.ndarray, prompt: str) -> float:
        return float(np.dot(emb, self.text(prompt)))

    def align(self, x: np.ndarray, sr: int, prompt: str | None, emb: np.ndarray | None = None) -> float:
        if not prompt:
            return 0.5
        sim = self.similarity(self.embed(x, sr) if emb is None else emb, style_prompt(prompt))
        lo, hi = self.styles.get(prompt.lower().strip(), (self.lo, self.hi))
        return float(np.clip((sim - lo) / (hi - lo), 0.0, 1.0))


class Aesthetics:
    """Audiobox Aesthetics: content enjoyment (CE), usefulness (CU), complexity (PC) and
    production quality (PQ), each about 1..10. The reward uses the mean of CE and PQ on 0..1."""

    def __init__(self, lo: float = 4.0, hi: float = 8.0):
        import warnings

        from audiobox_aesthetics.infer import AesPredictor

        # Its WavLM encoder gives torch's attention two masks of different types, and torch says so
        # at every clip it hears: three lines a step between the lines of the loop. Nothing here can
        # change that call, and the scores are the same either way.
        warnings.filterwarnings("ignore", message="Support for mismatched key_padding_mask and attn_mask is deprecated", category=UserWarning)
        self.predictor = AesPredictor(checkpoint_pth=None)
        self.lo, self.hi = lo, hi

    def axes(self, x: np.ndarray, sr: int) -> dict[str, float]:
        import torch

        wav = torch.from_numpy(np.ascontiguousarray(loudness_normalise(x, sr).T))
        return self.predictor.forward([{"path": wav, "sample_rate": sr}])[0]

    def __call__(self, x: np.ndarray, sr: int, prompt: str | None = None) -> float:
        a = self.axes(x, sr)
        return float(np.clip(((a["CE"] + a["PQ"]) / 2 - self.lo) / (self.hi - self.lo), 0.0, 1.0))


HELD_OUT_CLAP = "laion/clap-htsat-unfused"


def load(reward: tuple[str, ...] = ("clap",), observe: tuple[str, ...] = ("aesthetics", "clap_other"),
         calibration: dict | None = None) -> dict:
    """Critics for `reward.measure`: {"critics": ..., "embed": ..., "observers": ...}.

    `reward` models shape the score. `observe` models are only logged with every render: they are
    the held-out judges of the evaluation (docs/design.md: the reward and the evaluation must use
    different models). In this configuration Audiobox Aesthetics and a second CLAP are held out;
    move "aesthetics" into `reward` once another aesthetics model exists to take its place."""
    if calibration is None:  # ranges fitted by evercycle.calibrate
        import json
        from pathlib import Path

        path = Path(__file__).with_name("calibration.json")
        calibration = json.loads(path.read_text()).get("critics", {}) if path.exists() else {}
    cal = calibration
    critics: dict[str, Callable] = {}
    observers: dict[str, Callable] = {}
    embed = None
    if "clap" in reward:
        clap = Clap(**cal.get("clap", {}))
        cache: dict[int, np.ndarray] = {}

        def embed(x, sr):  # noqa: F811 - the audio embedding, shared with `align` below
            e = clap.embed(x, sr)
            cache[id(x)] = e
            return e

        critics["align"] = lambda x, sr, prompt: clap.align(x, sr, prompt, cache.pop(id(x), None))
    if "aesthetics" in reward or "aesthetics" in observe:
        aes = Aesthetics(**cal.get("aesthetics", {}))
        if "aesthetics" in reward:
            critics["aesthetics"] = aes
        else:
            observers["aesthetics"] = lambda x, sr, prompt: aes.axes(x, sr)  # CE, CU, PC, PQ on their own scale
    if "clap_other" in observe:
        other = Clap(HELD_OUT_CLAP)
        observers["align_other"] = lambda x, sr, prompt: other.similarity(other.embed(x, sr), style_prompt(prompt)) if prompt else None
    return {"critics": critics, "embed": embed, "observers": observers}
