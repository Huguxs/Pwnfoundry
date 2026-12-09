"""Greeting cards. Vulnerability: server-side template injection (Jinja2) leading to RCE."""

import os

from flask import Flask, render_template_string, request

app = Flask(__name__)
PORT = int(os.environ.get("PORT", "5000"))

FORM = """<!doctype html><title>Greeting cards</title><h1>Greeting cards</h1>
<form><input name="name" placeholder="Your name"><button>Create my card</button></form>"""


@app.route("/")
def index():
    name = request.args.get("name")
    if not name:
        return FORM
    # VULN: user input is part of the template source, not a template variable
    card = f"<div style='border:2px solid gold;padding:1em'>Happy holidays, {name}!</div>"
    return FORM + render_template_string(card)


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
