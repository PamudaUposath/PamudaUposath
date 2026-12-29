"""Build the README's Tech Stack section from tech-stack.json.

Run: python scripts/build_tech_stack.py

To add a technology, put its logo in scripts/logos/<id>.svg, add a line to
tech-stack.json and run this again. Needs only the Python standard library.
"""
import json
import re
from html import escape
from pathlib import Path

SCRIPTS = Path(__file__).resolve().parent
ROOT = SCRIPTS.parent
OUT = ROOT / "assets" / "tech"
START, END = "<!-- tech-stack:start -->", "<!-- tech-stack:end -->"

# A category label is exactly two tiles wide, so rows stay on one grid when they wrap.
TILE_W, TILE_H, LABEL_W = 84, 96, 168
STYLE = """<style>text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI","Noto Sans",Helvetica,Arial,sans-serif}
.n{fill:#C9DAD7;font-size:12px;text-anchor:middle}.h{fill:#E8F1EE;font-size:15px;font-weight:600}.k{fill:#E9B44C;font-size:13px;font-weight:700}
.i{animation:in .5s ease-out backwards}@keyframes in{from{opacity:0;transform:translateY(8px)}}
.ring{fill:#4FD1A5;fill-opacity:.1;stroke:#4FD1A5;stroke-width:1.5;opacity:0;animation:ring 5s ease-out infinite}@keyframes ring{0%,30%,100%{opacity:0}8%{opacity:1}}
.bar{transform-origin:18px 0;animation:bar 5s ease-in-out infinite backwards}@keyframes bar{0%{transform:scaleX(0);opacity:1}12%,35%{transform:scaleX(1);opacity:1}55%,100%{transform:scaleX(1);opacity:.25}}
.float{animation:float 3.2s ease-in-out infinite}@keyframes float{0%,100%{transform:translateY(2px)}50%{transform:translateY(-3px)}}
@media(prefers-reduced-motion:reduce){*{animation:none!important}}</style>"""


def wave(row, position=None):
    """Delay in seconds: the light fills the label, then runs along its tiles; rows cascade."""
    start = 0.8 + row * 0.3
    return f"{start if position is None else start + 0.6 + position * 0.22:.2f}s"


def svg(width, title, body):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" '
            f'viewBox="0 0 {width} {TILE_H}" width="{width}" height="{TILE_H}" role="img">'
            f'<title>{escape(title)}</title>{STYLE}{body}</svg>\n')


def logo(tech_id):
    """Return the logo as a 40px rounded tile, whatever its source size."""
    source = (SCRIPTS / "logos" / f"{tech_id}.svg").read_text(encoding="utf-8")
    root = re.search(r"<svg[^>]*>", source).group(0)
    inner = source[source.index(root) + len(root):source.rindex("</svg>")]
    inner = re.sub(r"<title>.*?</title>", "", inner, flags=re.S)
    box = re.search(r'viewBox="([^"]+)"', root).group(1)
    size = float(box.split()[2])
    if size > 100:  # already a finished 256px tile
        fill = ' fill="none"' if 'fill="none"' in root else ""
        return f'<svg x="22" y="10" width="40" height="40" viewBox="{box}"{fill}>{inner}</svg>'
    if tech_id in ("codex", "kiro"):  # app icons with their own square background
        return f'<svg x="22" y="10" width="40" height="40" viewBox="{box}">{inner}</svg>'
    inner = inner.replace("currentColor", "#fff")
    return ('<rect x="22" y="10" width="40" height="40" rx="9.4" fill="#242938"/>'
            f'<svg x="29" y="17" width="26" height="26" viewBox="{box}" fill="#fff" fill-rule="evenodd">{inner}</svg>')


def phase(row, position, period):
    """Negative delay: everything moves from the first frame, each tile a step behind the last."""
    return f"-{(20 - row * 0.35 - position * 0.4) % period:.2f}s"


def tech_tile(tech, row, position):
    first_line = 72 if len(tech["label"]) == 1 else 66
    name = "".join(f'<text class="n" x="42" y="{first_line + 14 * i}">{escape(line)}</text>'
                   for i, line in enumerate(tech["label"]))
    delay = f'style="animation-delay:{wave(row, position)}"'
    card = f'x="3" y="3" width="{TILE_W - 6}" height="{TILE_H - 6}" rx="12"'
    body = (f'<rect {card} fill="#0A1F24" stroke="#1B3A40"/><rect class="ring" {delay} {card}/>'
            f'<g class="i" style="animation-delay:{position * 0.06:.2f}s"><g class="float" style="animation-delay:{phase(row, position, 3.2)}">{logo(tech["id"])}'
            f'</g>{name}</g>')
    (OUT / f'{tech["id"]}.svg').write_text(svg(TILE_W, tech["name"], body), encoding="utf-8", newline="\n")
    tooltip = escape(f'{tech["name"]}: {tech["kind"]}')
    return (f'<a href="{tech["url"]}"><img src="assets/tech/{tech["id"]}.svg" width="{TILE_W}" height="{TILE_H}" '
            f'alt="{escape(tech["name"])}" title="{tooltip}" /></a>')


def category_row(category, number):
    title = " ".join(category["category"])
    lines = "".join(f'<text class="h" x="18" y="{54 + 19 * i}">{escape(line)}</text>'
                    for i, line in enumerate(category["category"]))
    card = f'x="3" y="3" width="{LABEL_W - 6}" height="{TILE_H - 6}" rx="12"'
    body = (f'<rect {card} fill="#123039"/>'
            f'<text class="k" x="18" y="30">{number:02}</text>{lines}'
            f'<rect class="bar" style="animation-delay:{wave(number)}" x="18" y="83" width="{LABEL_W - 36}" height="3" rx="1.5" fill="#4FD1A5"/>')
    name = f"category-{number:02}.svg"
    (OUT / name).write_text(svg(LABEL_W, title, body), encoding="utf-8", newline="\n")
    label = f'<img src="assets/tech/{name}" width="{LABEL_W}" height="{TILE_H}" alt="{escape(title)}:" />'
    # No whitespace between images: a gap would push the last tile onto a new line.
    tiles = "".join(tech_tile(tech, number, i) for i, tech in enumerate(category["technologies"]))
    return f"<p>{label}{tiles}</p>"


def main():
    categories = json.loads((SCRIPTS / "tech-stack.json").read_text(encoding="utf-8"))
    OUT.mkdir(parents=True, exist_ok=True)
    rows = "\n".join(category_row(c, i) for i, c in enumerate(categories, 1))
    readme = ROOT / "README.md"
    text = readme.read_text(encoding="utf-8")
    before, rest = text.split(START)
    after = rest.split(END)[1]
    readme.write_text(f"{before}{START}\n{rows}\n{END}{after}", encoding="utf-8", newline="\n")
    print(f'{len(categories)} categories, {sum(len(c["technologies"]) for c in categories)} technologies')


if __name__ == "__main__":
    main()
