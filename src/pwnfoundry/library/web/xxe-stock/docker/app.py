"""Stock checker. Vulnerability: XXE, external entities are resolved; the "fix" only
blocks the SYSTEM keyword, so a PUBLIC external identifier still works."""

import html

import theme
from flask import Flask, request
from lxml import etree

app = Flask(__name__)

STOCK = {"1": ("Keyboard", 42), "2": ("Mouse", 7), "3": ("Monitor", 0)}

INDEX_BODY = """<p>Check live stock levels by POSTing an XML document to
<code>/stock</code>:</p>
<pre>curl -X POST http://HOST/stock -H 'Content-Type: application/xml' \\
  -d '&lt;stockCheck&gt;&lt;productId&gt;1&lt;/productId&gt;&lt;/stockCheck&gt;'</pre>"""


@app.route("/")
def index():
    return theme.page(INDEX_BODY, heading="Stock checker API",
                      lead="Query our warehouse in real time.")


@app.route("/stock", methods=["POST"])
def stock():
    data = request.get_data()
    # the "fix": blacklist instead of disabling entity resolution
    if b"SYSTEM" in data:
        return "Blocked: external entities are not allowed.\n", 403
    # VULN: DTD loaded and external entities resolved
    parser = etree.XMLParser(load_dtd=True, resolve_entities=True, no_network=True)
    try:
        root = etree.fromstring(data, parser)
    except etree.XMLSyntaxError as e:
        return f"Invalid XML: {html.escape(str(e))}\n", 400
    product_id = (root.findtext("productId") or "").strip()
    if product_id not in STOCK:
        # the unknown id is echoed back: in-band exfiltration
        return f"Unknown product: {html.escape(product_id)}\n", 404
    name, units = STOCK[product_id]
    return f"{name}: {units} units in stock\n"


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
