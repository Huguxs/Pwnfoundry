"""Jeopardy backend: one container per challenge, glued by docker compose."""

from __future__ import annotations

from pathlib import Path

import yaml

from ..config import CTFConfig
from ..exporters import ctfd
from ..render import render_tree
from ..resolver import Challenge


def build(cfg: CTFConfig, challenges: list[Challenge], outdir: Path) -> list[str]:
    services: dict[str, dict] = {}
    next_port = cfg.base_port

    for chal in challenges:
        mod = chal.module
        assert mod.docker_dir is not None
        ctx_dir = outdir / "challenges" / chal.slug
        render_tree(
            mod.docker_dir,
            ctx_dir,
            {"flag": chal.flag, "secret": chal.secret, "module_id": mod.id},
        )

        ports = []
        for container_port in mod.meta.ports:
            ports.append(f"{next_port}:{container_port}")
            chal.context.setdefault("endpoints", []).append(f"{cfg.host}:{next_port}")
            next_port += 1

        # vulnerable by design: keep each container as boxed in as possible
        services[chal.slug] = {
            "build": f"./challenges/{chal.slug}",
            "restart": "unless-stopped",
            "ports": ports,
            "read_only": True,
            "tmpfs": ["/tmp"],
            "cap_drop": ["ALL"],
            "security_opt": ["no-new-privileges:true"],
            "pids_limit": 128,
            "mem_limit": "256m",
        }

    compose = {"name": cfg.name, "services": services}
    (outdir / "compose.yml").write_text(yaml.safe_dump(compose, sort_keys=False))

    if cfg.export.ctfd:
        ctfd.export(challenges, outdir / "ctfd")

    return [
        f"cd {outdir}",
        "docker compose up -d --build",
    ]
