"""Fill-in-the-middle models behind one interface: `infill(prefix, suffix, n) -> list[str]`.

Adapters import torch lazily, so the rest of the package keeps working without the GPU extras.
"""

from __future__ import annotations

from .base import Infiller, first_block, trim

# name -> (module, class, default keyword arguments)
REGISTRY: dict[str, tuple[str, str, dict]] = {
    "dreamon": ("dreamon", "DreamOn", {}),
    "diffcoder": ("diffcoder", "StableDiffCoder", {}),
    "dcoder": ("mdm", "OpenDCoder", {}),
    "qwen3-mdlm": ("mdm", "Qwen3MDLM", {}),
    "fim5m": ("fim5m", "StrudelFim", {}),
}


def load(name: str, **kwargs) -> Infiller:
    """Load an adapter by registry name, or a fine-tuned checkpoint as `kind:path`."""
    import importlib

    kind, _, path = name.partition(":")
    if kind not in REGISTRY:
        raise ValueError(f"unknown model {kind!r}; known: {', '.join(REGISTRY)}")
    module, cls, defaults = REGISTRY[kind]
    args = {**defaults, **kwargs}
    if path:
        args["path"] = path
    return getattr(importlib.import_module(f"{__name__}.{module}"), cls)(**args)


__all__ = ["Infiller", "first_block", "trim", "load", "REGISTRY"]
