"""Backends turn resolved challenges into something deployable."""

from __future__ import annotations

from pathlib import Path

from ..config import CTFConfig
from ..resolver import Challenge
from . import docker, vm


def build(cfg: CTFConfig, challenges: list[Challenge], outdir: Path) -> list[str]:
    """Build the CTF into ``outdir``; returns the next steps to print to the user."""
    if cfg.type == "jeopardy":
        return docker.build(cfg, challenges, outdir)
    return vm.build(cfg, challenges, outdir)
