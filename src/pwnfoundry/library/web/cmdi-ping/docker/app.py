"""Network diagnostics. Vulnerability: OS command injection with a blacklist filter."""

import html
import os
import subprocess

import theme
from flask import Flask, request

app = Flask(__name__)
PORT = int(os.environ.get("PORT", "5000"))

FORM = """<form><input name="host" placeholder="127.0.0.1"><button>Ping</button></form>"""


@app.route("/")
def index():
    host = request.args.get("host")
    body = FORM
    if host:
        if ";" in host:
            body += "<p>Hacking attempt detected!</p>"
        else:
            # VULN: shell=True with user input, only ';' is filtered
            result = subprocess.run(
                f"ping -c 1 -W 1 {host}", shell=True, capture_output=True, text=True, timeout=10
            )
            body += f"<pre>{html.escape(result.stdout + result.stderr)}</pre>"
    return theme.page(body, heading="Ping a host",
                      lead="Check whether a host is reachable from our servers.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
