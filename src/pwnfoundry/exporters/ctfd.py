"""Export challenges as ctfcli ``challenge.yml`` files, importable into CTFd.

    cd out/ctfd/<challenge> && ctf challenge install
"""

from __future__ import annotations

from pathlib import Path

import yaml

from ..resolver import Challenge


def challenge_yml(chal: Challenge) -> dict:
    meta = chal.module.meta
    data: dict = {
        "name": meta.name,
        "author": meta.author or "pwnfoundry",
        "category": meta.category,
        "description": meta.description.strip(),
        "value": chal.points,
        "type": "standard",
        "flags": [chal.flag],
        "tags": [meta.difficulty, *meta.tags],
        "state": "visible",
        "version": "0.1",
    }
    endpoints = chal.context.get("endpoints", [])
    if endpoints:
        data["connection_info"] = " ".join(f"http://{e}" for e in endpoints)
    return data


def export(challenges: list[Challenge], outdir: Path) -> None:
    for chal in challenges:
        d = outdir / chal.slug
        d.mkdir(parents=True, exist_ok=True)
        (d / "challenge.yml").write_text(
            yaml.safe_dump(challenge_yml(chal), sort_keys=False, allow_unicode=True)
        )
