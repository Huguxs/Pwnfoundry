"""Network diagnostics. Vulnerability: OS command injection with a blacklist filter."""

import html
import os
import subprocess

from flask import Flask, request

app = Flask(__name__)
PORT = int(os.environ.get("PORT", "5000"))

FORM = """<!doctype html><title>Diagnostics</title><h1>Ping a host</h1>
<form><input name="host" placeholder="127.0.0.1"><button>Ping</button></form>"""


@app.route("/")
def index():
    host = request.args.get("host")
    if not host:
        return FORM
    if ";" in host:
        return FORM + "<p>Hacking attempt detected!</p>"
    # VULN: shell=True with user input, only ';' is filtered
    result = subprocess.run(
        f"ping -c 1 -W 1 {host}", shell=True, capture_output=True, text=True, timeout=10
    )
    return FORM + f"<pre>{html.escape(result.stdout + result.stderr)}</pre>"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
