"""Copy a module directory, rendering ``*.j2`` files with Jinja2."""

from __future__ import annotations

import shutil
from pathlib import Path

import jinja2

_env = jinja2.Environment(
    undefined=jinja2.StrictUndefined,
    keep_trailing_newline=True,
    autoescape=False,
)


def render_tree(src: Path, dst: Path, context: dict) -> None:
    """Copy ``src`` to ``dst``; files ending in ``.j2`` are rendered and lose the suffix."""
    for path in sorted(src.rglob("*")):
        if path.is_dir():
            continue
        rel = path.relative_to(src)
        if path.suffix == ".j2":
            out = dst / rel.with_suffix("")
            out.parent.mkdir(parents=True, exist_ok=True)
            try:
                text = _env.from_string(path.read_text()).render(context)
            except jinja2.TemplateError as e:
                raise jinja2.TemplateError(f"{path}: {e}") from e
            out.write_text(text)
            shutil.copymode(path, out)
        else:
            out = dst / rel
            out.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(path, out)
