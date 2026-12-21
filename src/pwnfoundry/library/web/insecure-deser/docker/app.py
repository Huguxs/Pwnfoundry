"""Preferences service. Vulnerability: insecure deserialization of a pickle cookie."""

import base64
import html
import os
import pickle

import theme
from flask import Flask, make_response, request

app = Flask(__name__)
PORT = int(os.environ.get("PORT", "5000"))

DEFAULT = {"theme": "light", "lang": "en"}

BODY = """<p>Theme: {theme} &middot; Language: {lang}</p>
<form method="post">
  <label>Theme <input name="theme" value="{theme}"></label>
  <label>Language <input name="lang" value="{lang}"></label>
  <button>Save</button>
</form>
<p><small>Preferences are remembered in a cookie so they follow you between visits.</small></p>"""


def load_prefs(raw):
    # VULN: the cookie is a base64-encoded pickle, deserialized without any check
    return pickle.loads(base64.b64decode(raw))


def dump_prefs(prefs):
    return base64.b64encode(pickle.dumps(prefs)).decode()


@app.route("/", methods=["GET", "POST"])
def index():
    prefs = dict(DEFAULT)
    cookie = request.cookies.get("prefs")
    if cookie:
        try:
            loaded = load_prefs(cookie)
            if isinstance(loaded, dict):
                prefs.update(loaded)
        except Exception:
            pass

    if request.method == "POST":
        prefs["theme"] = request.form.get("theme", prefs["theme"])
        prefs["lang"] = request.form.get("lang", prefs["lang"])

    body = BODY.format(
        theme=html.escape(str(prefs.get("theme"))),
        lang=html.escape(str(prefs.get("lang"))),
    )
    resp = make_response(theme.page(body, heading="Your preferences",
                                    lead="Tune your experience; we'll remember it."))
    if request.method == "POST":
        resp.set_cookie("prefs", dump_prefs({"theme": prefs["theme"], "lang": prefs["lang"]}))
    return resp


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT)
