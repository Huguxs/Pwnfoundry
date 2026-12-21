"""Greeting cards. Vulnerability: server-side template injection (Jinja2) leading to RCE."""

import os

import theme
from flask import Flask, render_template_string, request

app = Flask(__name__)
PORT = int(os.environ.get("PORT", "5000"))

FORM = """<form><input name="name" placeholder="Your name"><button>Create my card</button></form>"""


@app.route("/")
def index():
    name = request.args.get("name")
    body = FORM
    if name:
        # VULN: user input is part of the template source, not a template variable
        card = f"<div style='border:2px solid gold;padding:1em;margin-top:1em'>Happy holidays, {name}!</div>"
        body += render_template_string(card)
    return theme.page(body, heading="Greeting cards",
                      lead="Generate a personalized card in one click.")


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
