"""Schema of the CTF description file (``pwnfoundry.yml``)."""

from __future__ import annotations

from pathlib import Path

import yaml
from pydantic import BaseModel, ConfigDict, Field, ValidationError, model_validator

from .modules import CTFType, Difficulty, Stage
from .theme import THEME_NAMES


class ConfigError(Exception):
    pass


class Pick(BaseModel):
    """Randomly pick modules matching every given filter."""

    model_config = ConfigDict(extra="forbid")

    category: str | None = None
    difficulty: Difficulty | None = None
    stage: Stage | None = None
    tags: list[str] = []
    count: int = Field(default=1, ge=1)


class ChallengeEntry(BaseModel):
    """Either a fixed module (``module: web/sqli-login``) or a random ``pick``."""

    model_config = ConfigDict(extra="forbid")

    module: str | None = None
    pick: Pick | None = None
    points: int | None = Field(default=None, ge=0)

    @model_validator(mode="after")
    def _one_of(self) -> ChallengeEntry:
        if (self.module is None) == (self.pick is None):
            raise ValueError("each challenge needs exactly one of 'module' or 'pick'")
        if self.pick is not None and self.points is not None:
            raise ValueError("'points' can only override a fixed 'module'")
        return self


class Export(BaseModel):
    model_config = ConfigDict(extra="forbid")

    ctfd: bool = False


class VMSettings(BaseModel):
    model_config = ConfigDict(extra="forbid")

    box: str = "bento/ubuntu-24.04"
    hostname: str | None = None
    memory: int = 1024
    cpus: int = 1


class CTFConfig(BaseModel):
    model_config = ConfigDict(extra="forbid")

    name: str = Field(pattern=r"^[a-z0-9][a-z0-9-]*$")
    type: CTFType
    seed: int | None = None
    # "$token" is replaced by a per-challenge random value
    flag_format: str = "PWNF{$token}"
    # jeopardy: first host port used to expose challenges
    base_port: int = Field(default=10000, ge=1024, le=65000)
    host: str = "localhost"
    module_paths: list[Path] = []
    # cosmetic skin for web challenges; None/"random" = pick one per challenge from the seed
    theme: str | None = None
    challenges: list[ChallengeEntry] = Field(min_length=1)
    export: Export = Export()
    vm: VMSettings = VMSettings()

    @model_validator(mode="after")
    def _check(self) -> CTFConfig:
        if "$token" not in self.flag_format:
            raise ValueError("flag_format must contain '$token'")
        if self.theme is not None and self.theme != "random" and self.theme not in THEME_NAMES:
            raise ValueError(
                f"unknown theme '{self.theme}'; choose one of "
                f"{', '.join(THEME_NAMES)}, or 'random'"
            )
        return self


def load_config(path: Path) -> CTFConfig:
    try:
        raw = yaml.safe_load(path.read_text()) or {}
        cfg = CTFConfig.model_validate(raw)
    except OSError as e:
        raise ConfigError(str(e)) from e
    except (yaml.YAMLError, ValidationError) as e:
        raise ConfigError(f"{path}: {e}") from e
    # module paths are relative to the config file
    cfg.module_paths = [(path.parent / p).resolve() for p in cfg.module_paths]
    return cfg
