"""Render the neofetch-style profile card (dark + light) with live open-source stats.

Usage: GH_TOKEN=... python3 scripts/card.py
Writes assets/card-dark.svg and assets/card-light.svg.
"""
import colorsys
import json
import os
import re
import urllib.parse
import urllib.request
from html import escape
from pathlib import Path

USER = "sofianebeloucif"
ROOT = Path(__file__).resolve().parent.parent
W = 46                      # characters per info line
X, Y0, DY = 392, 122, 20    # info panel origin and line height

DARK = {
    "bg": "#0d1117", "border": "#30363d", "name": "#f0883e", "key": "#ffa657",
    "value": "#a5d6ff", "dots": "#616e7f", "text": "#c9d1d9",
    "add": "#3fb950", "merged": "#a371f7",
}
LIGHT = {
    "bg": "#ffffff", "border": "#d0d7de", "name": "#bc4c00", "key": "#953800",
    "value": "#0a3069", "dots": "#8c959f", "text": "#1f2328",
    "add": "#1a7f37", "merged": "#8250df",
}


# --------------------------------------------------------------------------- data

def api(path, **params):
    url = "https://api.github.com/" + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    req = urllib.request.Request(url, headers={"Accept": "application/vnd.github+json"})
    token = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if token:
        req.add_header("Authorization", f"Bearer {token}")
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def stats():
    """Pull requests opened on repos the user does not own, and the lines they add."""
    q = f"type:pr author:{USER} -user:{USER}"
    s = {"opened": 0, "merged": 0, "loc": 0, "loc_merged": 0}
    page = 1
    while True:
        res = api("search/issues", q=q, per_page=100, page=page)
        for item in res["items"]:
            pr = api(item["pull_request"]["url"].removeprefix("https://api.github.com/"))
            s["opened"] += 1
            s["loc"] += pr["additions"]
            if pr["merged_at"]:
                s["merged"] += 1
                s["loc_merged"] += pr["additions"]
        if page * 100 >= res["total_count"]:
            return s
        page += 1


# --------------------------------------------------------------------------- layout

def rows(s):
    def span(t, c, extra=""):
        return f'<tspan fill="{c}"{extra}>{escape(t)}</tspan>'

    def kv(key, val, vcol="value", vid=None):
        dots = W - len(f". {key}: ") - len(val) - 1
        vid = f' id="{vid}"' if vid else ""
        return (span(". ", "dots") + span(key, "key") + span(": ", "text")
                + span("." * dots + " ", "dots") + span(val, vcol, vid))

    def pair(key, a, b, acol, bcol, aid, bid, suffix=""):
        """'. Key: ..... A<suffix> | Merged: ..... B<suffix>' padded to W."""
        a, b = a + suffix, b + suffix
        fixed = len(f". {key}: ") + len(a) + len(" | Merged: ") + len(b) + 2
        d1 = (W - fixed) // 2
        d2 = W - fixed - d1
        return (span(". ", "dots") + span(key, "key") + span(": ", "text")
                + span("." * d1 + " ", "dots") + span(a, acol, f' id="{aid}"')
                + span(" | ", "text") + span("Merged", "key") + span(": ", "text")
                + span("." * d2 + " ", "dots") + span(b, bcol, f' id="{bid}"'))

    def head(title):
        return span(title + " ", "text") + span("—" * (W - len(title) - 1), "dots")

    blank = span(".", "dots")
    return [
        span("sofiane", "name", ' font-weight="700"') + span("@", "text")
        + span("beloucif", "name", ' font-weight="700"') + span(" " + "—" * (W - 17), "dots"),
        kv("Host", "Multivac, insufficient data"),
        kv("Kernel", "MLOps / DevSecOps Engineer"),
        kv("Research", "AI for healthcare"),
        blank,
        kv("Languages.Code", "Python, Rust, C, C++, JS"),
        kv("Languages.Real", "French, English"),
        None,
        head("- Stats -"),
        kv("Contributing", "Grafana, Grist, Securix"),
        pair("PRs", f"{s['opened']}", f"{s['merged']}", "add", "merged", "pr_opened", "pr_merged"),
        pair("Lines of Code", f"{s['loc']:,}", f"{s['loc_merged']:,}", "add", "merged",
             "loc_opened", "loc_merged", suffix="++"),
        kv("Time wasted automating", "NaN"),
        None,
        head("- Contact -"),
        kv("Web", "sofianebeloucif.com"),
        kv("Email", "sofiane.beloucif.contact@gmail.com"),
        kv("LinkedIn", "sofiane-beloucif"),
    ]


def grey(hex_):
    """Fox colour for the light card: bright-on-dark becomes dark-on-light grey."""
    r, g, b = (int(hex_[i:i + 2], 16) / 255 for i in (1, 3, 5))
    v = round((0.62 - 0.55 * (0.2126 * r + 0.7152 * g + 0.0722 * b)) * 255)
    return "#%02x%02x%02x" % (v, v, v)


def render(s, theme, light):
    fox = (ROOT / "scripts" / "fox.svg").read_text()
    fox = fox[fox.index("<g>"):]
    if light:
        fox = re.sub(r'fill="#000000"', 'fill="#ffffff"', fox)
        fox = re.sub(r'fill="(#[0-9a-fA-F]{6})"', lambda m: f'fill="{grey(m.group(1))}"', fox)

    panel = []
    y = Y0
    for r in rows(s):
        if r is not None:
            # role names -> theme colours
            r = re.sub(r'fill="(\w+)"', lambda m: f'fill="{theme[m.group(1)]}"', r)
            panel.append(f'<text x="{X}" y="{y}" font-size="12" xml:space="preserve">{r}</text>')
        y += DY

    label = (f"Neofetch-style card for sofiane@beloucif: MLOps / DevSecOps Engineer, "
             f"{s['opened']} open-source PRs ({s['merged']} merged).")
    return (
        '<svg xmlns="http://www.w3.org/2000/svg" width="756" height="570" viewBox="0 0 756 570" '
        f'role="img" aria-label="{escape(label)}" '
        "font-family=\"ui-monospace,SFMono-Regular,Menlo,Consolas,'DejaVu Sans Mono',monospace\" "
        'font-size="9">'
        f'<rect x="0.75" y="0.75" width="754.5" height="568.5" rx="16" fill="{theme["bg"]}" '
        f'stroke="{theme["border"]}" stroke-width="1.5"/>'
        + fox + "".join(panel) + "</svg>\n"
    )


def main():
    s = stats()
    print(s)
    for name, theme, light in (("dark", DARK, False), ("light", LIGHT, True)):
        (ROOT / "assets" / f"card-{name}.svg").write_text(render(s, theme, light))


if __name__ == "__main__":
    main()
