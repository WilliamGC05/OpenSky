#!/usr/bin/env python3
"""
OpenSky — generate css/opensky-dark.css (the dark theme) from the light theme's CSS.

    python3 tools/make-dark-theme.py            # rewrite css/opensky-dark.css
    python3 tools/make-dark-theme.py --check    # exit 1 if the file is out of date

Why generated: the light theme hard-codes a few hundred colors across the module CSS files. Rather than rewrite
every module (and fight every upstream change), this script reads each light rule that sets a color and writes the
same rule under html[data-theme="dark"] with the color converted. Re-run it after pulling upstream changes.

How colors convert (by the property they're in):
  backgrounds   light → dark gray (hue kept, saturation capped); dark/saturated fills (toasts, accent buttons) kept
  text          dark  → light (monotonic, so "muted" stays dimmer than "normal"); near-white text (on accents) kept
  borders, SVG  light ↔ dark flipped, mid-tones kept
Neutral grays are pulled onto the same cool gray as the base palette (#111827 / #1f2937 / #374151) so everything
matches. Hand-tuned rules that can't be derived go in HAND_WRITTEN below and land at the top of the output.
Standard library only.
"""
import colorsys
import glob
import os
import re
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "css", "opensky-dark.css")
DARK = 'html[data-theme="dark"]'

# Cool gray used for neutral colors (Tailwind gray hue)
NEUTRAL_HUE = 215 / 360
NEUTRAL_SAT_BG = 0.28
NEUTRAL_SAT_TEXT = 0.10

HAND_WRITTEN = f"""
/* ---- base page ---- */
{DARK} {{
  color-scheme: dark;
  --os-mix-base: #1f2937;           /* what JS mixes colors into for pale backgrounds (accent soft/tint, list tints) */
  --os-mix-ink: #ffffff;            /* …and for text on them (light, instead of black) */
}}
{DARK},
{DARK} body {{ background: #111827; color: #e5e7eb; }}

/* ---- sidebar: darker than the page, the active page's tile lighter (as in the light theme) ---- */
{DARK} {{ --side-bg: #0b111c; }}
{DARK} .os-tile.active {{ background: #1f2937; }}

""".strip("\n")

# Which properties hold which kind of color
BG_PROPS = {"background", "background-color", "background-image", "box-shadow"}
TEXT_PROPS = {"color", "-webkit-text-fill-color", "caret-color", "text-decoration-color"}
FLIP_PROPS_PREFIX = ("border", "outline", "column-rule", "fill", "stroke", "stop-color", "text-shadow")

# Custom properties: decide by name. "skip" = leave alone (accents, event bars, word-game tile colors...)
def custom_role(name):
    n = name.lower()
    if n.startswith("--evc-") or n.startswith("--wg-"):
        return "skip"
    if any(k in n for k in ("-bg", "bgcolor", "card", "tint", "soft", "--bg")):
        return "bg"
    if any(k in n for k in ("line", "border")):
        return "flip"
    if any(k in n for k in ("-fg", "ink", "muted", "faint", "label", "color", "-dark")) and "accent" not in n:
        return "text"
    return "skip"

# properties that can carry a color (repeated as-is when not converted — see process())
COLORISH = re.compile(r"^(background(-color|-image)?|color|border(-(top|right|bottom|left))?(-color)?|outline(-color)?"
                      r"|fill|stroke|box-shadow|text-shadow|stop-color|caret-color|-webkit-text-fill-color)$", re.I)

def role_of(prop):
    p = prop.lower()
    if p.startswith("--"):
        return custom_role(p)
    if p in BG_PROPS:
        return "bg"
    if p in TEXT_PROPS:
        return "text"
    if p.startswith(FLIP_PROPS_PREFIX):
        return "flip"
    return None

# ---------- color math ----------
def to_hls(r, g, b):
    return colorsys.rgb_to_hls(r / 255, g / 255, b / 255)

def from_hls(h, l, s):
    r, g, b = colorsys.hls_to_rgb(h, max(0, min(1, l)), max(0, min(1, s)))
    return round(r * 255), round(g * 255), round(b * 255)

def dark_bg(h, l, s, tint=False):
    if l <= 0.6 or (s > 0.5 and l < 0.86 and not tint):
        return None                                   # already dark, or a strong colored fill (buttons): keep
    if s < 0.08:
        h, s = NEUTRAL_HUE, NEUTRAL_SAT_BG
    return h, min(0.45, 0.17 + (1 - l) * 1.6), min(s, 0.22)   # tints stay subtle

def dark_text(h, l, s):
    if l >= 0.95:
        return None                                   # white text (on accent buttons): keep
    if s < 0.08:
        h, s = NEUTRAL_HUE, NEUTRAL_SAT_TEXT
    return h, 0.96 - 0.55 * l, s

def dark_line(h, l, s):
    """light borders / tracks → subtle dark lines (a little lighter than the surface)"""
    if s < 0.08:
        h, s = NEUTRAL_HUE, NEUTRAL_SAT_BG
    return h, 0.20 + (1 - l) * 0.8, min(s, 0.3)

def dark_flip(h, l, s):
    if l > 0.6:
        return dark_line(h, l, s)
    if l < 0.4:
        return dark_text(h, l, s)
    return None

CONVERT = {"bg": dark_bg, "text": dark_text, "flip": dark_flip}

def hexstr(rgb):
    return "#%02x%02x%02x" % rgb

COLOR_RE = re.compile(
    r"#(?P<hex>[0-9a-fA-F]{8}|[0-9a-fA-F]{6}|[0-9a-fA-F]{3,4})\b"
    r"|(?P<fn>rgba?)\(\s*(?P<args>[^)]*)\)"
    r"|(?<![-\w])(?P<name>white|black)(?![-\w])"
)

def convert_value(value, role):
    fn = CONVERT[role]
    if role == "bg" and re.search(r"accent-(soft|tint)", value):
        # a gradient from a pale accent shade: its other stops are pale too (the shade itself is darkened elsewhere)
        fn = lambda h, l, s: dark_bg(h, l, s, tint=True)
    changed = False

    def repl(m):
        nonlocal changed
        alpha = None
        if m.group("hex"):
            hx = m.group("hex")
            if len(hx) in (3, 4):
                hx = "".join(c * 2 for c in hx)
            r, g, b = int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16)
            if len(hx) == 8:
                alpha = int(hx[6:8], 16) / 255
        elif m.group("fn"):
            parts = [p.strip() for p in re.split(r"[,\s/]+", m.group("args").strip()) if p.strip()]
            if len(parts) < 3 or any("var(" in p for p in parts):
                return m.group(0)
            try:
                r, g, b = (float(p[:-1]) * 2.55 if p.endswith("%") else float(p) for p in parts[:3])
            except ValueError:
                return m.group(0)
            if len(parts) > 3:
                alpha = parts[3]
        else:
            r, g, b = (255, 255, 255) if m.group("name") == "white" else (0, 0, 0)
        out = fn(*to_hls(r, g, b))
        if out is None:
            return m.group(0)
        changed = True
        rgb = from_hls(*out)
        if alpha is None:
            return hexstr(rgb)
        if isinstance(alpha, float):
            alpha = f"{alpha:.3g}"
        return f"rgba({rgb[0]}, {rgb[1]}, {rgb[2]}, {alpha})"

    new = COLOR_RE.sub(repl, value)
    return new if changed else None

# ---------- tiny CSS reader (enough for OpenSky's plain CSS: rules, @media/@supports, @keyframes) ----------
def strip_comments(css):
    return re.sub(r"/\*.*?\*/", "", css, flags=re.S)

def find_block_end(css, i):
    """i = index just after '{'; returns index of the matching '}'."""
    depth, q = 1, None
    while i < len(css):
        c = css[i]
        if q:
            if c == q and css[i - 1] != "\\":
                q = None
        elif c in "\"'":
            q = c
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    raise ValueError("unbalanced braces")

def split_decls(body):
    out, depth, cur, q = [], 0, "", None
    for c in body:
        if q:
            cur += c
            if c == q:
                q = None
            continue
        if c in "\"'":
            q = c
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
        if c == ";" and depth == 0:
            out.append(cur)
            cur = ""
        else:
            cur += c
    if cur.strip():
        out.append(cur)
    return out

def split_selectors(prelude):
    out, depth, cur = [], 0, ""
    for c in prelude:
        if c in "([":
            depth += 1
        elif c in ")]":
            depth -= 1
        if c == "," and depth == 0:
            out.append(cur.strip())
            cur = ""
        else:
            cur += c
    out.append(cur.strip())
    return [s for s in out if s]

def darken_selector(sel):
    s = sel.strip()
    if s.startswith(":root"):
        return DARK + s[len(":root"):]
    if re.match(r"html(?![-\w])", s):
        return DARK + s[4:]
    return f"{DARK} {s}"

def process(css):
    """Returns a list of output chunks (strings)."""
    out, i = [], 0
    while True:
        j = css.find("{", i)
        if j < 0:
            break
        prelude = css[i:j].strip()
        end = find_block_end(css, j + 1)
        body = css[j + 1:end]
        i = end + 1
        low = prelude.lower()
        if low.startswith("@media") or low.startswith("@supports"):
            inner = process(body)
            if inner:
                out.append(prelude + " {\n" + "\n".join("  " + line for chunk in inner for line in chunk.splitlines()) + "\n}")
            continue
        if low.startswith("@"):
            continue                                       # @keyframes, @font-face: nothing to theme
        decls = []
        for d in split_decls(body):
            if ":" not in d:
                continue
            prop, val = d.split(":", 1)
            prop, val = prop.strip(), val.strip()
            role = role_of(prop)
            if role in (None, "skip"):
                continue
            new = convert_value(val, role)
            if new:
                decls.append(f"{prop}: {new};")
            elif COLORISH.match(prop):
                # Repeated as-is: a dark rule for a base selector (.btn) must not beat a more specific light rule
                # (.btn.primary) that sets the same property, so every rule that sets one comes along.
                decls.append(f"{prop}: {val};")
        if decls:
            sels = ",\n".join(darken_selector(s) for s in split_selectors(prelude))
            out.append(sels + " {\n  " + "\n  ".join(decls) + "\n}")
    return out

def main():
    files = sorted(
        f for f in glob.glob(os.path.join(ROOT, "modules", "**", "*.css"), recursive=True)
        if os.sep + "phone" + os.sep not in f                # the phone setup page isn't on the screen
    )
    files = [os.path.join(ROOT, "css", "opensky.css")] + sorted(glob.glob(os.path.join(ROOT, "lib", "client", "*.css"))) + files
    parts = [
        "/* =========================================================================\n"
        "   OpenSky — dark theme (opensky.json → look.theme: \"dark\")\n"
        "   GENERATED by tools/make-dark-theme.py from the light theme — don't edit by hand;\n"
        "   change HAND_WRITTEN in the script and re-run it.\n"
        "   ========================================================================= */",
    ]
    for f in files:
        chunks = process(strip_comments(open(f, encoding="utf-8").read()))
        if chunks:
            parts.append(f"/* ---- {os.path.relpath(f, ROOT)} ---- */\n" + "\n".join(chunks))
    # event-color consumers go last so they win over anything derived above
    parts.append(HAND_WRITTEN)                             # after the derived rules, so it wins
    # The light theme gives each event a pale --evc-bg (sometimes inline, from JS). Dark mode ignores it and tints
    # the dark surface with the event's own bar color instead. Last, so it wins over anything derived above.
    parts.append(f"""/* ---- event colors ---- */
{DARK} .CX3 .event[class*="evc-"] {{ background: color-mix(in srgb, var(--evc-bar) 38%, #1f2937) !important; }}
{DARK} .hd-event {{ background: color-mix(in srgb, var(--evc-bar, #9ca3af) 38%, #1f2937); }}""")
    text = "\n\n".join(parts) + "\n"
    if "--check" in sys.argv:
        current = open(OUT, encoding="utf-8").read() if os.path.exists(OUT) else ""
        if current != text:
            print("css/opensky-dark.css is out of date — run: python3 tools/make-dark-theme.py")
            sys.exit(1)
        print("css/opensky-dark.css is up to date")
        return
    with open(OUT, "w", encoding="utf-8") as fh:
        fh.write(text)
    print(f"wrote {os.path.relpath(OUT, ROOT)} ({text.count(DARK)} dark rules from {len(files)} files)")

if __name__ == "__main__":
    main()
