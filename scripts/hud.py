"""Shared helpers for the profile README SVG assets (neon-sakura terminal HUD).

Every asset is a *slice* of one tall page (see ROWS). Slices share a flat background and one
synchronised weather layer, so stacked in the README they read as a single seamless panel.
"""
import os
import random
from xml.sax.saxutils import escape as _esc

# PREVIEW=1 skips the "typing" animations so static renderers show final text.
PREVIEW = bool(os.environ.get("PREVIEW"))

P = dict(
    bg="#080514", bg2="#0f0a24", line="#2b1b57",
    pink="#ff4fa3", violet="#8b5cf6", cyan="#3ee6ff", lime="#c6ff34", yellow="#ffd84d",
    text="#ece8ff", dim="#8f84c4", dim2="#5f5494",
)
FONT = ("'JetBrains Mono','Fira Code','SFMono-Regular',Consolas,'Liberation Mono',Menlo,"
        "'Noto Sans JP','Hiragino Kaku Gothic ProN','Yu Gothic',Meiryo,monospace")
PETAL = "M0 0 C1.5 -5 8 -6 9 -1 C9.5 2 6 5 4.5 6 C4.2 4 2 2.5 0 0Z"

# ---------------------------------------------------------------- page layout
W_PAGE = 900
ROWS = [  # name, item widths (sum 900), height (all multiples of 4 so scanlines line up)
    ("header", [900], 380),
    ("bar-links", [900], 64),
    ("links", [225, 225, 225, 225], 84),
    ("weather", [900], 192),  # live weather (built by weather.py, served from the `weather` branch)
    ("stats", [900], 488),
    ("city", [900], 520),
    ("bar-projects", [900], 64),
    ("proj-r1", [450, 450], 200),
    ("proj-r2", [450, 450], 200),
    ("stack", [900], 344),
    ("quest", [900], 320),
    ("footer", [900], 172),
]
TH = sum(r[2] for r in ROWS)


def slot(name, i=0):
    """(x0, y0, w, h) of an asset within the page."""
    y = 0
    for n, ws, h in ROWS:
        if n == name:
            return (sum(ws[:i]), y, ws[i], h)
        y += h
    raise KeyError(name)


def esc(s):
    return _esc(str(s), {'"': "&quot;"})


DEFS = f"""
<filter id="glow" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="3.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="glow2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="tg" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{P['pink']}"/><stop offset=".55" stop-color="{P['violet']}"/><stop offset="1" stop-color="{P['cyan']}"/></linearGradient>
<linearGradient id="hl" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{P['cyan']}" stop-opacity=".85"/><stop offset=".35" stop-color="{P['line']}"/><stop offset="1" stop-color="{P['line']}" stop-opacity=".15"/></linearGradient>
<linearGradient id="cloudg" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="760"><stop offset="0" stop-color="#150a33" stop-opacity=".85"/><stop offset="1" stop-color="#150a33" stop-opacity="0"/></linearGradient>
<radialGradient id="moon" cx=".4" cy=".38" r=".7"><stop offset="0" stop-color="#fff4fa"/><stop offset=".6" stop-color="#ffc2e0"/><stop offset="1" stop-color="#ff7ab8"/></radialGradient>
<radialGradient id="moonglow"><stop offset="0" stop-color="{P['pink']}" stop-opacity=".45"/><stop offset="1" stop-color="{P['pink']}" stop-opacity="0"/></radialGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" opacity=".03"/></pattern>
"""

_CUR = None


def open_svg(w, h, title, css="", at=None):
    global _CUR
    _CUR = at or (0, 0, w, h)
    assert (_CUR[2], _CUR[3]) == (w, h), f"{title}: {w}x{h} does not match layout slot {_CUR[2:]}"
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title><defs>{DEFS}</defs>'
            f'<style>text{{font-family:{FONT}}}.b{{font-weight:700}}{css}</style>'
            f'<rect width="{w}" height="{h}" fill="{P["bg"]}"/><rect width="{w}" height="{h}" fill="url(#scan)"/>')


def close_svg():
    x0, y0, w, h = _CUR
    s = weather(x0, y0, w, h)
    left, right = x0 == 0, x0 + w == W_PAGE
    top, bot = y0 == 0, y0 + h == TH
    ln = P["line"]
    if left:
        s += f'<rect x="0" y="0" width="1" height="{h}" fill="{ln}"/>'
    if right:
        s += f'<rect x="{w - 1}" y="0" width="1" height="{h}" fill="{ln}"/>'
    if top:
        s += f'<rect x="0" y="0" width="{w}" height="1" fill="{ln}"/>'
    if bot:
        s += f'<rect x="0" y="{h - 1}" width="{w}" height="1" fill="{ln}"/>'
    if top and left:
        s += bracket(9, 9, 1, 1)
    if top and right:
        s += bracket(w - 9, 9, -1, 1, color=P["pink"], op=.6)
    if bot and left:
        s += bracket(9, h - 9, 1, -1, color=P["pink"], op=.6)
    if bot and right:
        s += bracket(w - 9, h - 9, -1, -1)
    return s + "</svg>"


# ---------- colour utils ----------
def hex_rgb(h):
    h = h.lstrip("#")
    return tuple(int(h[i:i + 2], 16) for i in (0, 2, 4))


def rgb_hex(t):
    return "#%02x%02x%02x" % tuple(max(0, min(255, int(round(v)))) for v in t)


def shade(h, f):
    r, g, b = hex_rgb(h)
    return rgb_hex((r * f, g * f, b * f))


def mix(h1, h2, t):
    a, b = hex_rgb(h1), hex_rgb(h2)
    return rgb_hex(tuple(a[i] + (b[i] - a[i]) * t for i in range(3)))


def lum(h):
    r, g, b = hex_rgb(h)
    return (0.299 * r + 0.587 * g + 0.114 * b) / 255


def vivid(h, fallback):
    """Language colours that vanish on a dark bg fall back to a palette colour."""
    return h if h and lum(h) > 0.28 else fallback


# ---------- frames ----------
def bracket(x, y, dx, dy, n=14, color=None, sw=1.5, op=1):
    return (f'<path d="M{x + dx * n} {y} L{x} {y} L{x} {y + dy * n}" fill="none" stroke="{color or P["cyan"]}" '
            f'stroke-width="{sw}" stroke-linecap="square" opacity="{op}"/>')


def panel(w, h, brackets=True):
    """Kept for API compatibility: the page background/frame is now drawn by open_svg/close_svg."""
    return ""


def cut_panel(w, h, cut=16, stroke=None, dash=None, fill=None):
    d = f"M.5 .5 H{w - cut} L{w - .5} {cut} V{h - .5} H.5 Z"
    da = f' stroke-dasharray="{dash}"' if dash else ""
    return (f'<path d="{d}" fill="{fill or P["bg"]}" stroke="{stroke or P["line"]}"{da}/>'
            f'<path d="{d}" fill="url(#scan)"/>'
            f'<path d="M{w - cut} .5 L{w - .5} {cut}" stroke="{P["cyan"]}" stroke-width="1.5"/>')


def heading(w, name, num, jp, y=40):
    return (f'<text x="28" y="{y}" font-size="20" class="b" fill="{P["text"]}"><tspan fill="{P["pink"]}">~/</tspan>{esc(name)}'
            f'<tspan dx="14" font-size="12" font-weight="400" fill="{P["dim"]}">{esc(jp)}</tspan></text>'
            f'<text x="{w - 28}" y="{y}" font-size="11" text-anchor="end" fill="{P["dim2"]}">// {num:02d}</text>'
            f'<rect x="28" y="{y + 11}" width="{w - 56}" height="1.2" fill="url(#hl)"/>')


def prompt(x, y, cmd, comment=""):
    c = f'<tspan fill="{P["dim2"]}"> # {esc(comment)}</tspan>' if comment else ""
    return (f'<text x="{x}" y="{y}" font-size="12.5" fill="{P["dim"]}"><tspan fill="{P["lime"]}">$</tspan> {esc(cmd)}{c}</text>')


# ---------- scenery ----------
def stars(n, x0, y0, x1, y1, seed=3):
    r = random.Random(seed)
    out = []
    for _ in range(n):
        x, y = r.uniform(x0, x1), r.uniform(y0, y1)
        rad = r.choice([.7, .9, 1.2])
        dur, b = r.uniform(2, 5), -r.uniform(0, 4)
        out.append(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="{rad}" fill="#fff" opacity=".6"><animate attributeName="opacity" '
                   f'values=".15;.9;.15" dur="{dur:.1f}s" begin="{b:.1f}s" repeatCount="indefinite"/></circle>')
    return "".join(out)


def moon(cx, cy, r=44):
    return (f'<circle cx="{cx}" cy="{cy}" r="{r * 2.3:.0f}" fill="url(#moonglow)">'
            f'<animate attributeName="opacity" values=".7;1;.7" dur="6s" repeatCount="indefinite"/></circle>'
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="url(#moon)"/>'
            f'<circle cx="{cx - r * .3:.0f}" cy="{cy - r * .2:.0f}" r="{r * .16:.0f}" fill="#ff7ab8" opacity=".25"/>'
            f'<circle cx="{cx + r * .25:.0f}" cy="{cy + r * .3:.0f}" r="{r * .22:.0f}" fill="#ff7ab8" opacity=".2"/>'
            f'<circle cx="{cx + r * .4:.0f}" cy="{cy - r * .35:.0f}" r="{r * .1:.0f}" fill="#ff7ab8" opacity=".25"/>')


def torii(x, y, s=1.0, color="#1b0f3f", accent=None):
    a = accent or P["pink"]
    body = (f'<path d="M-14 -6 Q60 10 134 -6 L126 8 Q60 22 -6 8 Z"/>'
            f'<rect x="6" y="26" width="108" height="8"/><rect x="14" y="14" width="10" height="100"/>'
            f'<rect x="96" y="14" width="10" height="100"/>')
    return (f'<g transform="translate({x} {y}) scale({s})"><g fill="{color}" stroke="{a}" stroke-opacity=".55" stroke-width="1">{body}</g></g>')


def ridges(w, h, y0):
    """Two layered mountain silhouettes across the bottom (front ridge = page bg, so slices stay seamless)."""
    k = w / 900
    back = (f"M0 {h} L0 {y0 + 40} L{120 * k:.0f} {y0 + 5} L{210 * k:.0f} {y0 + 34} L{330 * k:.0f} {y0 - 30} "
            f"L{450 * k:.0f} {y0 + 30} L{600 * k:.0f} {y0 - 10} L{760 * k:.0f} {y0 + 36} L{w} {y0 + 8} L{w} {h} Z")
    front = (f"M0 {h} L0 {y0 + 62} L{160 * k:.0f} {y0 + 48} L{330 * k:.0f} {y0 + 68} L{520 * k:.0f} {y0 + 46} "
             f"L{700 * k:.0f} {y0 + 66} L{w} {y0 + 50} L{w} {h} Z")
    return (f'<path d="{back}" fill="{P["violet"]}" opacity=".16"/><path d="{front}" fill="{P["bg"]}"/>'
            f'<path d="{front}" fill="none" stroke="{P["violet"]}" stroke-opacity=".35"/>')


# ---------- weather system ----------
# Ambient layer (petals + light rain) runs in every slice; the full cycle (sakura -> thunderstorm -> snowfall)
# runs in the header image only, because separate <img> animations cannot be kept in sync by browsers.
CYCLE = 48
SAKURA = [(0, 1), (.20, 1), (.27, 0), (.86, 0), (.93, 1), (1, 1)]
RAIN = [(0, 0), (.24, 0), (.31, 1), (.55, 1), (.62, 0), (1, 0)]
CLOUD = [(0, 0), (.20, 0), (.30, 1), (.56, 1), (.66, 0), (1, 0)]
SNOW = [(0, 0), (.60, 0), (.67, 1), (.84, 1), (.90, 0), (1, 0)]
FLASH = [(0, 0), (.335, 0), (.34, 1), (.345, 0), (.352, .6), (.36, 0), (.44, 0), (.444, .9), (.452, 0),
         (.50, 0), (.503, .7), (.51, 0), (1, 0)]
LBL_A = [(0, 1), (.20, 1), (.25, 0), (.88, 0), (.94, 1), (1, 1)]
LBL_B = [(0, 0), (.27, 0), (.31, 1), (.55, 1), (.60, 0), (1, 0)]
LBL_C = [(0, 0), (.62, 0), (.67, 1), (.84, 1), (.89, 0), (1, 0)]


def fade(pairs, scale=1.0, attr="opacity"):
    kt = ";".join(f"{t:g}" for t, _ in pairs)
    vals = ";".join(f"{v * scale:g}" for _, v in pairs)
    return (f'<animate attributeName="{attr}" values="{vals}" keyTimes="{kt}" dur="{CYCLE}s" repeatCount="indefinite"/>')


_PARTS = None


def _parts():
    """Ambient weather shared by every slice: drifting sakura petals + a light rain."""
    global _PARTS
    if _PARTS:
        return _PARTS
    r = random.Random(2026)
    K = .12  # rain slant
    rain, sak = [], []
    for _ in range(55):
        xs = r.uniform(0, W_PAGE + K * TH)
        drift = K * (TH + 60)
        speed = r.uniform(650, 950)
        dur = (TH + 60) / speed
        ln = r.uniform(10, 18)
        m = (f'<path d="M0 0l{K * ln:.1f} {-ln:.0f}" stroke="#a8e0ff" stroke-opacity="{r.uniform(.10, .26):.2f}" stroke-width="1">'
             f'<animateTransform attributeName="transform" type="translate" from="{xs:.0f} -30" to="{xs - drift:.0f} {TH + 30}" '
             f'dur="{dur:.2f}s" begin="-{r.uniform(0, dur):.2f}s" repeatCount="indefinite"/></path>')
        rain.append((xs - drift - 10, xs + 10, m))
    cols = [P["pink"], "#ffb3d9", "#ff7ab8", "#ffd0e8"]
    for _ in range(26):
        x0 = r.uniform(-20, W_PAGE)
        d = r.uniform(-120, 90)
        a = r.choice([-1, 1]) * r.uniform(60, 110)
        speed = r.uniform(45, 80)
        dur = (TH + 40) / speed
        sc = r.uniform(.6, 1.3)
        path = f"M{x0:.0f} -12 C{x0 + a:.0f} {TH * .33:.0f} {x0 - a:.0f} {TH * .66:.0f} {x0 + d:.0f} {TH + 12}"
        m = (f'<g opacity="{r.uniform(.4, .9):.2f}"><animateMotion dur="{dur:.1f}s" begin="-{r.uniform(0, dur):.1f}s" '
             f'repeatCount="indefinite" path="{path}"/><g transform="scale({sc:.2f})"><path d="{PETAL}" fill="{r.choice(cols)}">'
             f'<animateTransform attributeName="transform" type="rotate" from="0" to="{r.choice([360, -360])}" '
             f'dur="{r.uniform(3, 6):.1f}s" repeatCount="indefinite"/></path></g></g>')
        sak.append((min(x0, x0 + d) - abs(a) - 12, max(x0, x0 + d) + abs(a) + 12, m))
    _PARTS = dict(rain=rain, sak=sak)
    return _PARTS


def weather(x0, y0, w, h):
    """Always-on ambient layer. Particles are independent, so slices never visibly mismatch at a seam."""
    parts = _parts()

    def sel(items):
        return "".join(m for lo, hi, m in items if hi >= x0 - 20 and lo <= x0 + w + 20)

    return (f'<g transform="translate({-x0} {-y0})" pointer-events="none">'
            f'{sel(parts["rain"])}{sel(parts["sak"])}</g>')


def storm_fx(W, H):
    """Header-only weather cycle: clouds + heavy rain + lightning, then snowfall. Fades out before the
    bottom edge of the slice so it never leaves a visible seam."""
    r = random.Random(77)
    K = .12
    out = (f'<linearGradient id="fbg" gradientUnits="userSpaceOnUse" x1="0" y1="{H * .6:.0f}" x2="0" y2="{H}">'
           f'<stop offset="0" stop-color="#fff"/><stop offset="1" stop-color="#000"/></linearGradient>'
           f'<mask id="fbm" maskUnits="userSpaceOnUse" x="0" y="0" width="{W}" height="{H}"><rect width="{W}" height="{H}" fill="url(#fbg)"/></mask>'
           f'<linearGradient id="cloudh" gradientUnits="userSpaceOnUse" x1="0" y1="0" x2="0" y2="{H}">'
           f'<stop offset="0" stop-color="#1a0d3d" stop-opacity=".7"/><stop offset="1" stop-color="#1a0d3d" stop-opacity="0"/></linearGradient>')
    rain, snow = [], []
    for _ in range(95):
        xs = r.uniform(0, W + K * H)
        drift = K * (H + 60)
        speed = r.uniform(450, 700)
        dur = (H + 60) / speed
        ln = r.uniform(11, 20)
        rain.append(f'<path d="M0 0l{K * ln:.1f} {-ln:.0f}" stroke="#a8e0ff" stroke-opacity="{r.uniform(.3, .6):.2f}" stroke-width="1">'
                    f'<animateTransform attributeName="transform" type="translate" from="{xs:.0f} -30" to="{xs - drift:.0f} {H + 30}" '
                    f'dur="{dur:.2f}s" begin="-{r.uniform(0, dur):.2f}s" repeatCount="indefinite"/></path>')
    for _ in range(55):
        x0 = r.uniform(0, W)
        a = r.uniform(15, 40)
        speed = r.uniform(30, 60)
        dur = (H + 40) / speed
        snow.append(f'<circle r="{r.uniform(1, 2.5):.1f}" fill="#fff" fill-opacity="{r.uniform(.5, .9):.2f}">'
                    f'<animateTransform attributeName="transform" type="translate" '
                    f'values="{x0:.0f} -10;{x0 + a:.0f} {H / 3:.0f};{x0 - a:.0f} {2 * H / 3:.0f};{x0 + a / 2:.0f} {H + 10}" '
                    f'dur="{dur:.1f}s" begin="-{r.uniform(0, dur):.1f}s" repeatCount="indefinite"/></circle>')
    bolt = ('<path d="M584 50 L562 104 L580 104 L552 176 L600 108 L581 108 L606 50 Z" fill="#e8f6ff" '
            f'filter="url(#glow2)" opacity="0">{fade(FLASH, .95)}</path>')
    out += (f'<g mask="url(#fbm)" pointer-events="none">'
            f'<rect width="{W}" height="{H}" fill="url(#cloudh)" opacity="0">{fade(CLOUD)}</rect>'
            f'<g opacity="0">{fade(SNOW)}{"".join(snow)}</g>'
            f'<g opacity="0">{fade(RAIN)}{"".join(rain)}</g>'
            f'{bolt}'
            f'<rect width="{W}" height="{H}" fill="#cfe6ff" opacity="0">{fade(FLASH, .14)}</rect></g>')
    return out


def weather_label(x, y):
    """HUD readout that follows the weather cycle."""
    c = P["dim"]
    def t(pairs, jp, en, col):
        return (f'<text x="{x}" y="{y}" font-size="11" letter-spacing="1" text-anchor="middle" fill="{c}" opacity="0">'
                f'{fade(pairs)}WX ▸ <tspan fill="{col}">{jp}</tspan> {en}</text>')
    first = (f'<text x="{x}" y="{y}" font-size="11" letter-spacing="1" text-anchor="middle" fill="{c}">'
             f'{fade(LBL_A)}WX ▸ <tspan fill="{P["pink"]}">桜吹雪</tspan> SAKURA BREEZE</text>')
    return first + t(LBL_B, "雷雨", "THUNDERSTORM", P["yellow"]) + t(LBL_C, "雪", "SNOWFALL", P["cyan"])


# ---------- text effects ----------
def typed(i, x, y, markup, size, fill, begin, dur, wmax):
    """Left-to-right reveal (works as <img> on GitHub, no JS/CSS needed)."""
    w0 = wmax if PREVIEW else 0
    return (f'<clipPath id="ty{i}"><rect x="{x - 2}" y="{y - size - 4}" width="{w0}" height="{size + 12}">'
            f'<animate attributeName="width" from="0" to="{wmax}" begin="{begin}s" dur="{dur}s" fill="freeze"/></rect></clipPath>'
            f'<text x="{x}" y="{y}" font-size="{size}" fill="{fill}" clip-path="url(#ty{i})">{markup}</text>')


def cursor(x, y, h=18, w=9):
    return (f'<rect x="{x}" y="{y}" width="{w}" height="{h}" fill="{P["cyan"]}"><animate attributeName="opacity" '
            f'values="1;1;0;0" keyTimes="0;.5;.5;1" dur="1s" repeatCount="indefinite"/></rect>')
