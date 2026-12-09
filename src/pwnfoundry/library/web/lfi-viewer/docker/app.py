"""Doc viewer. Vulnerability: path traversal with a naive, non-recursive filter."""

from pathlib import Path

from flask import Flask, abort, request

app = Flask(__name__)
DOCS = Path(__file__).parent / "docs"


@app.route("/")
def index():
    links = "".join(
        f'<li><a href="/view?page={p.name}">{p.name}</a></li>' for p in sorted(DOCS.iterdir())
    )
    return f"<!doctype html><title>Docs</title><h1>Internal docs</h1><ul>{links}</ul>"


@app.route("/view")
def view():
    page = request.args.get("page", "welcome.txt")
    if page.startswith("/"):
        abort(400, "absolute paths are not allowed")
    # VULN: single-pass replace, "....//" becomes "../"
    page = page.replace("../", "")
    try:
        content = open(f"{DOCS}/{page}").read()
    except OSError:
        abort(404)
    return f"<!doctype html><title>{page}</title><pre>{content}</pre>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
