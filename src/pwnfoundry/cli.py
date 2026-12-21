"""Command line interface: ``pwnfoundry list|show|init|validate|build``."""

from __future__ import annotations

import json
import secrets
import shutil
from pathlib import Path
from typing import Annotated

import typer
from rich.console import Console
from rich.table import Table

from . import __version__, backends
from .config import ConfigError, CTFConfig, load_config
from .modules import ModuleError, discover
from .resolver import Challenge, ResolveError, resolve

app = typer.Typer(
    help="Pwnfoundry: build CTFs from a YAML file.",
    no_args_is_help=True,
    add_completion=False,
)
console = Console()
err = Console(stderr=True)

EXAMPLES = Path(__file__).parent / "examples"

ModulePathOpt = Annotated[
    list[Path] | None,
    typer.Option("--modules", "-m", help="Extra module directory (repeatable)."),
]


def _fail(msg: str) -> None:
    err.print(f"[bold red]error:[/] {msg}")
    raise typer.Exit(1)


def _plan(config: Path, seed: int | None) -> tuple[CTFConfig, list[Challenge], int]:
    try:
        cfg = load_config(config)
        registry = discover(cfg.module_paths)
        if seed is None:
            seed = cfg.seed if cfg.seed is not None else secrets.randbits(32)
        return cfg, resolve(cfg, registry, seed), seed
    except (ConfigError, ModuleError, ResolveError) as e:
        _fail(str(e))
        raise  # unreachable, for type checkers


def _print_plan(cfg: CTFConfig, challenges: list[Challenge], seed: int) -> None:
    table = Table(title=f"{cfg.name} ({cfg.type}, seed {seed})")
    table.add_column("module")
    table.add_column("category")
    table.add_column("difficulty")
    table.add_column("theme")
    table.add_column("stage" if cfg.type == "boot2root" else "points")
    for c in challenges:
        m = c.module.meta
        last = (m.stage or "") if cfg.type == "boot2root" else str(c.points)
        theme = c.theme if m.category == "web" else ""
        table.add_row(c.module.id, m.category, m.difficulty, theme, last)
    console.print(table)


@app.command("list")
def list_modules(
    category: Annotated[str | None, typer.Option(help="Only this category.")] = None,
    ctf_type: Annotated[
        str | None, typer.Option("--type", help="Only modules supporting this type.")
    ] = None,
    modules: ModulePathOpt = None,
) -> None:
    """List available vulnerability modules."""
    try:
        registry = discover(modules)
    except ModuleError as e:
        _fail(str(e))
    table = Table()
    table.add_column("id", no_wrap=True)
    for col in ("name", "difficulty", "types", "stage", "tags"):
        table.add_column(col)
    for mod in registry.values():
        m = mod.meta
        if category and m.category != category:
            continue
        if ctf_type and ctf_type not in mod.types:
            continue
        table.add_row(
            mod.id, m.name, m.difficulty, ", ".join(mod.types), m.stage or "", ", ".join(m.tags)
        )
    console.print(table)


@app.command()
def show(module_id: str, modules: ModulePathOpt = None) -> None:
    """Show the details of a module."""
    try:
        registry = discover(modules)
    except ModuleError as e:
        _fail(str(e))
    mod = registry.get(module_id)
    if mod is None:
        _fail(f"unknown module: {module_id}")
    console.print(f"[bold]{mod.meta.name}[/] ({mod.id})")
    console.print(mod.meta.model_dump_json(indent=2, exclude={"name"}))
    console.print(f"types: {', '.join(mod.types)}\npath: {mod.path}")


@app.command()
def init(
    path: Annotated[Path, typer.Argument()] = Path("pwnfoundry.yml"),
    ctf_type: Annotated[str, typer.Option("--type", help="jeopardy or boot2root")] = "jeopardy",
) -> None:
    """Write an example config file."""
    src = EXAMPLES / f"{ctf_type}.yml"
    if not src.exists():
        _fail("--type must be 'jeopardy' or 'boot2root'")
    if path.exists():
        _fail(f"{path} already exists")
    shutil.copy(src, path)
    console.print(f"wrote {path}")


@app.command()
def validate(
    config: Path,
    seed: Annotated[int | None, typer.Option(help="Override the config seed.")] = None,
) -> None:
    """Check a config and show which challenges it would build."""
    cfg, challenges, seed = _plan(config, seed)
    _print_plan(cfg, challenges, seed)
    console.print("[green]config is valid[/]")


@app.command()
def build(
    config: Path,
    output: Annotated[
        Path | None, typer.Option("--output", "-o", help="Default: out/<name>")
    ] = None,
    seed: Annotated[int | None, typer.Option(help="Override the config seed.")] = None,
    force: Annotated[bool, typer.Option(help="Overwrite the output directory.")] = False,
) -> None:
    """Build the CTF described by CONFIG."""
    cfg, challenges, seed = _plan(config, seed)
    outdir = output or Path("out") / cfg.name
    if outdir.exists():
        if not force:
            _fail(f"{outdir} already exists (use --force to overwrite)")
        shutil.rmtree(outdir)
    outdir.mkdir(parents=True)

    _print_plan(cfg, challenges, seed)
    next_steps = backends.build(cfg, challenges, outdir)

    # organizer-only files: never hand these to players
    (outdir / "solutions.json").write_text(
        json.dumps(
            {c.module.id: {"flag": c.flag, **c.context} for c in challenges}, indent=2
        )
        + "\n"
    )
    (outdir / "pwnfoundry.lock.json").write_text(
        json.dumps(
            {
                "pwnfoundry": __version__,
                "name": cfg.name,
                "type": cfg.type,
                "seed": seed,
                "modules": [c.module.id for c in challenges],
            },
            indent=2,
        )
        + "\n"
    )

    console.print(f"\n[green]built[/] {outdir}  (flags in solutions.json)")
    console.print("next:\n  " + "\n  ".join(next_steps))


@app.command()
def version() -> None:
    """Print the version."""
    console.print(__version__)
