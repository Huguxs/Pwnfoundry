"""Vulnerability modules: discovery and metadata.

A module is a directory containing a ``module.yml`` file, plus one directory
per backend it supports:

    <category>/<name>/
        module.yml
        docker/     -> jeopardy: build context of the challenge container
        ansible/    -> boot2root: an Ansible role applied to the VM

The module id is its path relative to the library root, e.g. ``web/sqli-login``.
"""

from __future__ import annotations

from dataclasses import dataclass
from importlib.resources import files
from pathlib import Path
from typing import Literal

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError

CTFType = Literal["jeopardy", "boot2root"]
Difficulty = Literal["easy", "medium", "hard", "insane"]
Stage = Literal["foothold", "privesc"]

STAGE_ORDER: dict[str, int] = {"foothold": 0, "privesc": 1}

BUILTIN_LIBRARY = Path(str(files("pwnfoundry") / "library"))


class ModuleError(Exception):
    pass


class ModuleMeta(BaseModel):
    """Content of ``module.yml``."""

    model_config = ConfigDict(extra="forbid")

    name: str
    category: str
    difficulty: Difficulty
    description: str
    points: int = Field(default=100, ge=0)
    author: str | None = None
    tags: list[str] = []
    # boot2root: where this vuln sits in the attack chain
    stage: Stage | None = None
    # boot2root foothold: the local user the player gets a shell as
    user: str | None = None
    # jeopardy: ports exposed by the container
    ports: list[int] = []
    # ids of modules that must not be used together with this one
    conflicts: list[str] = []


@dataclass(frozen=True)
class VulnModule:
    id: str
    path: Path
    meta: ModuleMeta

    @property
    def docker_dir(self) -> Path | None:
        d = self.path / "docker"
        return d if d.is_dir() else None

    @property
    def ansible_dir(self) -> Path | None:
        d = self.path / "ansible"
        return d if d.is_dir() else None

    @property
    def role_name(self) -> str:
        """Ansible role name derived from the id (``web/cmdi-ping`` -> ``web_cmdi_ping``)."""
        return self.id.replace("/", "_").replace("-", "_")

    @property
    def slug(self) -> str:
        return self.id.replace("/", "-")

    def supports(self, ctf_type: CTFType) -> bool:
        if ctf_type == "jeopardy":
            return self.docker_dir is not None
        return self.ansible_dir is not None and self.meta.stage is not None

    @property
    def types(self) -> list[CTFType]:
        return [t for t in ("jeopardy", "boot2root") if self.supports(t)]


def load_module(path: Path, root: Path) -> VulnModule:
    meta_file = path / "module.yml"
    try:
        raw = yaml.safe_load(meta_file.read_text()) or {}
        meta = ModuleMeta.model_validate(raw)
    except (yaml.YAMLError, ValidationError) as e:
        raise ModuleError(f"{meta_file}: {e}") from e
    module_id = path.relative_to(root).as_posix()
    mod = VulnModule(id=module_id, path=path, meta=meta)
    if not mod.types:
        raise ModuleError(f"{module_id}: no backend directory (docker/ or ansible/ + stage)")
    return mod


def discover(extra_paths: list[Path] | None = None) -> dict[str, VulnModule]:
    """Load built-in modules, then modules from ``extra_paths`` (which may override them)."""
    registry: dict[str, VulnModule] = {}
    for root in [BUILTIN_LIBRARY, *(extra_paths or [])]:
        if not root.is_dir():
            raise ModuleError(f"module path not found: {root}")
        for meta_file in sorted(root.rglob("module.yml")):
            mod = load_module(meta_file.parent, root)
            registry[mod.id] = mod
    return registry
