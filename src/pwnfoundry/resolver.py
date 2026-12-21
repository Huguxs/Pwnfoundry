"""Turn a config into a concrete, reproducible list of challenges.

Everything random (picked modules, flags, secrets) derives from the seed, so the
same config + seed always produces the same CTF.
"""

from __future__ import annotations

import hashlib
import random
from dataclasses import dataclass, field

from .config import ChallengeEntry, CTFConfig, Pick
from .modules import STAGE_ORDER, VulnModule
from .theme import choose as choose_theme


class ResolveError(Exception):
    pass


def derive(seed: int, *labels: str, length: int = 24) -> str:
    """Deterministic hex string derived from the seed and labels."""
    data = ":".join([str(seed), *labels]).encode()
    return hashlib.sha256(data).hexdigest()[:length]


@dataclass
class Challenge:
    module: VulnModule
    flag: str
    points: int
    seed: int
    theme: str = ""
    context: dict = field(default_factory=dict)

    @property
    def slug(self) -> str:
        return self.module.slug

    def secret(self, label: str, length: int = 16) -> str:
        """Per-challenge random value for templates (passwords, keys...)."""
        return derive(self.seed, self.module.id, "secret", label, length=length)


def _matches(mod: VulnModule, pick: Pick) -> bool:
    m = mod.meta
    return (
        (pick.category is None or m.category == pick.category)
        and (pick.difficulty is None or m.difficulty == pick.difficulty)
        and (pick.stage is None or m.stage == pick.stage)
        and all(t in m.tags for t in pick.tags)
    )


def resolve(cfg: CTFConfig, registry: dict[str, VulnModule], seed: int) -> list[Challenge]:
    rng = random.Random(seed)
    usable = {mid: m for mid, m in registry.items() if m.supports(cfg.type)}

    # fixed modules first, so random picks never duplicate them
    chosen: dict[str, ChallengeEntry | None] = {}
    for entry in cfg.challenges:
        if entry.module is None:
            continue
        if entry.module not in registry:
            raise ResolveError(f"unknown module: {entry.module}")
        if entry.module not in usable:
            raise ResolveError(f"module {entry.module} does not support type '{cfg.type}'")
        if entry.module in chosen:
            raise ResolveError(f"module listed twice: {entry.module}")
        chosen[entry.module] = entry

    for entry in cfg.challenges:
        if entry.pick is None:
            continue
        candidates = sorted(
            mid for mid, m in usable.items() if mid not in chosen and _matches(m, entry.pick)
        )
        if len(candidates) < entry.pick.count:
            raise ResolveError(
                f"pick {entry.pick.model_dump(exclude_defaults=True)} needs "
                f"{entry.pick.count} module(s), only {len(candidates)} available"
            )
        for mid in rng.sample(candidates, entry.pick.count):
            chosen[mid] = None

    for mid in chosen:
        for other in registry[mid].meta.conflicts:
            if other in chosen:
                raise ResolveError(f"modules {mid} and {other} conflict")

    challenges = []
    for mid, entry in chosen.items():
        mod = registry[mid]
        token = derive(seed, mid, "flag")
        points = entry.points if entry and entry.points is not None else mod.meta.points
        if cfg.theme and cfg.theme != "random":
            theme = cfg.theme
        else:
            theme = choose_theme(derive(seed, mid, "theme"))
        challenges.append(
            Challenge(
                module=mod,
                flag=cfg.flag_format.replace("$token", token),
                points=points,
                seed=seed,
                theme=theme,
            )
        )

    if cfg.type == "boot2root":
        challenges.sort(key=lambda c: STAGE_ORDER[c.module.meta.stage])  # type: ignore[index]
        stages = {c.module.meta.stage for c in challenges}
        if "foothold" not in stages:
            raise ResolveError("a boot2root needs at least one 'foothold' module")
        for c in challenges:
            if c.module.meta.stage == "foothold" and not c.module.meta.user:
                raise ResolveError(f"foothold module {c.module.id} must declare 'user'")

    return challenges
