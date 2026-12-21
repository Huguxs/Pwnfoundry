"""Cosmetic themes for challenge web apps.

This single file serves two purposes:

* the build pipeline imports it to list the themes and pick one from the seed
  (``THEME_NAMES``, ``choose``);
* it is copied verbatim into every build context so each app can ``import theme``
  and wrap its vulnerable body in a believable skin (``page``), chosen at run
  time from the ``PF_THEME`` environment variable.

It therefore depends only on the standard library and must never import anything
from ``pwnfoundry``.
"""

from __future__ import annotations

import base64
import os
from pathlib import Path

# This very file, so the build pipeline can copy it into each build context.
THEME_FILE = Path(__file__).resolve()

# Each theme is pure chrome: a brand, a tagline, a few nav labels and some colours.
# The vulnerability never changes; only how the page looks does.
THEMES: dict[str, dict] = {
    "bank": {
        "brand": "Meridian Bank",
        "tagline": "Online banking, done right",
        "nav": ["Accounts", "Payments", "Cards", "Support"],
        "accent": "#0b6b3a",
        "accent_dark": "#084d2a",
        "bg": "#f1f5f2",
        "surface": "#ffffff",
        "text": "#10231a",
        "font": "'Segoe UI', system-ui, sans-serif",
        "footer": "Meridian Bank is a member of the deposit guarantee scheme.",
    },
    "blog": {
        "brand": "The Daily Byte",
        "tagline": "Notes from the edge of the web",
        "nav": ["Latest", "Tags", "About", "RSS"],
        "accent": "#b5452f",
        "accent_dark": "#8a3322",
        "bg": "#fbf7f0",
        "surface": "#fffdf9",
        "text": "#2b2320",
        "font": "Georgia, 'Times New Roman', serif",
        "footer": "The Daily Byte \u00b7 opinions are the author's own.",
    },
    "corp": {
        "brand": "Northbridge Intranet",
        "tagline": "Internal tools portal",
        "nav": ["Home", "Directory", "IT", "Policies"],
        "accent": "#2a5db0",
        "accent_dark": "#1e4480",
        "bg": "#eef1f5",
        "surface": "#ffffff",
        "text": "#1b2430",
        "font": "'Segoe UI', system-ui, sans-serif",
        "footer": "Northbridge Inc. \u2014 internal use only.",
    },
    "shop": {
        "brand": "Kartly",
        "tagline": "Everything you need, delivered",
        "nav": ["Shop", "Deals", "Cart", "Account"],
        "accent": "#d8460c",
        "accent_dark": "#a9360a",
        "bg": "#fff7f2",
        "surface": "#ffffff",
        "text": "#241a15",
        "font": "'Segoe UI', system-ui, sans-serif",
        "footer": "Kartly \u00b7 free returns within 30 days.",
    },
}

THEME_NAMES: list[str] = list(THEMES)
DEFAULT_THEME = "corp"


def choose(token: str) -> str:
    """Pick a theme name deterministically from an arbitrary string (e.g. a hash)."""
    digits = "".join(c for c in token if c.isdigit()) or "0"
    return THEME_NAMES[int(digits[-6:]) % len(THEME_NAMES)]


def current() -> dict:
    """The active theme, from ``PF_THEME``; falls back to the default."""
    return THEMES.get(os.environ.get("PF_THEME", DEFAULT_THEME), THEMES[DEFAULT_THEME])


_STYLE = """
*{{box-sizing:border-box}}
body{{margin:0;font-family:{font};color:{text};background:{bg};line-height:1.5}}
a{{color:{accent};text-decoration:none}}
a:hover{{text-decoration:underline}}
header.pf{{background:{accent};color:#fff;padding:.9rem 1.2rem;
  display:flex;align-items:center;gap:1.2rem;flex-wrap:wrap}}
header.pf .logo{{width:28px;height:28px;border-radius:7px;background:rgba(255,255,255,.18);
  display:inline-flex;align-items:center;justify-content:center;
  font-weight:800;font-size:1rem;margin-right:.1rem}}
header.pf .brand{{font-size:1.25rem;font-weight:700}}
header.pf .tagline{{opacity:.85;font-size:.85rem}}
header.pf nav{{margin-left:auto;display:flex;gap:1rem;font-size:.9rem}}
header.pf nav a{{color:#fff;opacity:.9}}
main.pf{{max-width:760px;margin:1.5rem auto;padding:0 1.2rem}}
main.pf .card{{background:{surface};border:1px solid rgba(0,0,0,.08);
  border-radius:10px;padding:1.4rem 1.6rem;box-shadow:0 1px 3px rgba(0,0,0,.05)}}
main.pf h1{{margin-top:0;color:{accent_dark}}}
main.pf input,main.pf textarea{{font:inherit;padding:.5rem .6rem;
  border:1px solid #ccc;border-radius:6px;margin:.2rem .3rem .2rem 0}}
main.pf button{{font:inherit;background:{accent};color:#fff;border:0;
  padding:.55rem 1.1rem;border-radius:6px;cursor:pointer}}
main.pf button:hover{{background:{accent_dark}}}
main.pf pre{{background:#0d1117;color:#e6edf3;padding:1rem;border-radius:8px;
  overflow:auto;white-space:pre-wrap;word-break:break-word}}
footer.pf{{max-width:760px;margin:2rem auto 3rem;padding:0 1.2rem;
  color:#6b7280;font-size:.8rem}}
"""


def _initial(brand: str) -> str:
    return next((c for c in brand if c.isalnum()), "?").upper()


def favicon(t: dict) -> str:
    """A ``data:`` URI for a small SVG favicon in the theme's colours."""
    svg = (
        '<svg xmlns="http://www.w3.org/2000/svg" width="64" height="64">'
        f'<rect width="64" height="64" rx="14" fill="{t["accent"]}"/>'
        '<text x="50%" y="50%" dy=".35em" text-anchor="middle" '
        f'font-family="sans-serif" font-size="38" font-weight="bold" '
        f'fill="#fff">{_initial(t["brand"])}</text></svg>'
    )
    b64 = base64.b64encode(svg.encode()).decode()
    return f"data:image/svg+xml;base64,{b64}"


def page(body: str, *, title: str = "", heading: str | None = None, lead: str = "") -> str:
    """Wrap an HTML ``body`` fragment in the active theme's chrome.

    ``body`` is inserted verbatim: callers stay responsible for escaping any
    untrusted content they put in it, exactly as before.
    """
    t = current()
    title = title or t["brand"]
    nav = "".join(f'<a href="#">{label}</a>' for label in t["nav"])
    head = (f"<h1>{heading}</h1>" if heading else "") + (f"<p>{lead}</p>" if lead else "")
    style = _STYLE.format(**t)
    return (
        "<!doctype html>"
        f'<html lang="en"><head><meta charset="utf-8">'
        f'<meta name="viewport" content="width=device-width,initial-scale=1">'
        f'<link rel="icon" href="{favicon(t)}">'
        f"<title>{title}</title><style>{style}</style></head><body>"
        f'<header class="pf"><span class="logo">{_initial(t["brand"])}</span>'
        f'<span class="brand">{t["brand"]}</span>'
        f'<span class="tagline">{t["tagline"]}</span><nav>{nav}</nav></header>'
        f'<main class="pf">{head}<div class="card">{body}</div></main>'
        f'<footer class="pf">{t["footer"]}</footer>'
        "</body></html>"
    )
