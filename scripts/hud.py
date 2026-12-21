"""Shared helpers for the profile README SVG assets (neon-sakura terminal HUD)."""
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


def esc(s):
    return _esc(str(s), {'"': "&quot;"})


DEFS = f"""
<filter id="glow" x="-20%" y="-30%" width="140%" height="160%"><feGaussianBlur stdDeviation="3.2" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<filter id="glow2" x="-30%" y="-30%" width="160%" height="160%"><feGaussianBlur stdDeviation="1.6" result="b"/><feMerge><feMergeNode in="b"/><feMergeNode in="SourceGraphic"/></feMerge></filter>
<linearGradient id="tg" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{P['pink']}"/><stop offset=".55" stop-color="{P['violet']}"/><stop offset="1" stop-color="{P['cyan']}"/></linearGradient>
<linearGradient id="hl" x1="0" x2="1" y1="0" y2="0"><stop offset="0" stop-color="{P['cyan']}" stop-opacity=".85"/><stop offset=".35" stop-color="{P['line']}"/><stop offset="1" stop-color="{P['line']}" stop-opacity=".15"/></linearGradient>
<radialGradient id="moon" cx=".4" cy=".38" r=".7"><stop offset="0" stop-color="#fff4fa"/><stop offset=".6" stop-color="#ffc2e0"/><stop offset="1" stop-color="#ff7ab8"/></radialGradient>
<radialGradient id="moonglow"><stop offset="0" stop-color="{P['pink']}" stop-opacity=".45"/><stop offset="1" stop-color="{P['pink']}" stop-opacity="0"/></radialGradient>
<pattern id="scan" width="4" height="4" patternUnits="userSpaceOnUse"><rect width="4" height="1" fill="#fff" opacity=".03"/></pattern>
"""


def open_svg(w, h, title, css=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(title)}"><title>{esc(title)}</title><defs>{DEFS}</defs>'
            f'<style>text{{font-family:{FONT}}}.b{{font-weight:700}}{css}</style>')


def close_svg():
    return "</svg>"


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
    s = (f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="{P["bg"]}" stroke="{P["line"]}"/>'
         f'<rect x=".5" y=".5" width="{w - 1}" height="{h - 1}" rx="10" fill="url(#scan)"/>')
    if brackets:
        s += (bracket(9, 9, 1, 1) + bracket(w - 9, h - 9, -1, -1)
              + bracket(w - 9, 9, -1, 1, color=P["pink"], op=.55) + bracket(9, h - 9, 1, -1, color=P["pink"], op=.55))
    return s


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
    """Two layered mountain silhouettes across the bottom."""
    k = w / 900
    back = (f"M0 {h} L0 {y0 + 40} L{120 * k:.0f} {y0 + 5} L{210 * k:.0f} {y0 + 34} L{330 * k:.0f} {y0 - 30} "
            f"L{450 * k:.0f} {y0 + 30} L{600 * k:.0f} {y0 - 10} L{760 * k:.0f} {y0 + 36} L{w} {y0 + 8} L{w} {h} Z")
    front = (f"M0 {h} L0 {y0 + 62} L{160 * k:.0f} {y0 + 48} L{330 * k:.0f} {y0 + 68} L{520 * k:.0f} {y0 + 46} "
             f"L{700 * k:.0f} {y0 + 66} L{w} {y0 + 50} L{w} {h} Z")
    return (f'<path d="{back}" fill="{P["violet"]}" opacity=".16"/><path d="{front}" fill="#0b0620"/>'
            f'<path d="{front}" fill="none" stroke="{P["violet"]}" stroke-opacity=".35"/>')


def petals(n, w, h, seed=7):
    r = random.Random(seed)
    cols = [P["pink"], "#ffb3d9", "#ff7ab8", "#ffd0e8"]
    out = []
    for _ in range(n):
        x0 = r.uniform(-10, w)
        drift = r.uniform(-140, 70)
        dur = r.uniform(9, 17)
        begin = -r.uniform(0, dur)
        sc = r.uniform(.6, 1.3)
        op = r.uniform(.35, .85)
        path = (f"M{x0:.0f} -12 C{x0 + drift * .3:.0f} {h * .3:.0f} {x0 + drift * .9:.0f} {h * .6:.0f} "
                f"{x0 + drift:.0f} {h + 12}")
        spin = r.choice([360, -360])
        out.append(
            f'<g opacity="{op:.2f}"><animateMotion dur="{dur:.1f}s" begin="{begin:.1f}s" repeatCount="indefinite" path="{path}"/>'
            f'<g transform="scale({sc:.2f})"><path d="{PETAL}" fill="{r.choice(cols)}">'
            f'<animateTransform attributeName="transform" type="rotate" from="0" to="{spin}" dur="{r.uniform(3, 6):.1f}s" '
            f'repeatCount="indefinite"/></path></g></g>')
    return "".join(out)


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
