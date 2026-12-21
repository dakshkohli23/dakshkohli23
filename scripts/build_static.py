"""Builds the hand-authored SVGs (hero, link cards, project cards, stack, footer).

Run:  python3 scripts/build_static.py
Edit the CONFIG block below to change names, links and projects.
"""
import os
import textwrap

from hud import (P, esc, open_svg, close_svg, panel, cut_panel, heading, prompt, stars, moon, torii,
                 ridges, petals, typed, cursor)

OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

# ------------------------------------------------------------------ CONFIG
USER = "dakshkohli23"
NAME = "DAKSH KOHLI"
NAME_JP = "ダクシュ・コーリ"

LINKS = [  # glyph, label, sub, colour, file
    ("GH", "GitHub", f"@{USER}", P["cyan"], "link-github"),
    ("AP", "Anipulse", "anime storefront", P["pink"], "link-anipulse"),
    ("PT", "PreTrack", "diecast tracker", P["lime"], "link-pretrack"),
    ("</>", "Repositories", "browse the quests", P["violet"], "link-repos"),
]

PROJECTS = [  # name, tag, colour, description, tech, locked?
    ("Anipulse", "SHOPIFY STORE", P["pink"],
     "Anime merch & collectibles storefront for the Indian market. Custom Shopify 2.0 theme with glass UI, "
     "token-driven CSS and spin-the-wheel promos.",
     "Liquid · CSS tokens · Vanilla JS", False),
    ("PreTrack", "WEB APP", P["lime"],
     "Diecast model-car collection manager: inventory, catalog, kanban, orders and analytics. "
     "Pure static, no build step.",
     "Vanilla JS · Firebase · Supabase", False),
    ("Vault", "INVITE ONLY", P["violet"],
     "Private streaming platform for legally authorised anime, series & movies. No public sign-up, "
     "separate admin panel.",
     "Next.js · TypeScript · Firebase", False),
    ("???", "LOCKED", P["dim"],
     "A new quest is loading... the next project drops here.",
     "ETA: soon™", True),
]

STACK = [  # label, colour, chips
    ("languages", P["cyan"], ["HTML", "CSS", "JavaScript", "Liquid", "TypeScript"]),
    ("frameworks", P["pink"], ["Shopify OS 2.0", "Next.js", "Tailwind CSS"]),
    ("backend", P["lime"], ["Firebase", "Supabase"]),
    ("deploy", P["violet"], ["Vercel", "GitHub Pages", "Git"]),
    ("focus", P["yellow"], ["CSS design tokens", "Glassmorphism UI", "Theme dev"]),
]
# ------------------------------------------------------------------------


def save(name, svg):
    with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
        f.write(svg)


def header():
    W, H = 900, 380
    s = open_svg(W, H, f"{NAME} — front-end developer and anime collector")
    s += panel(W, H)
    s += stars(26, 470, 10, 880, 170, seed=11)
    s += moon(770, 120, 44)
    # fuji-ish far ridge + torii + front ridge
    s += (f'<path d="M300 {H} L300 352 L430 326 L560 292 L650 322 L745 236 L840 312 L900 290 L900 {H} Z" '
          f'fill="{P["violet"]}" opacity=".18"/>')
    s += torii(690, 238, 1.0)
    s += ridges(W, H, 292)
    # top status bar
    s += (f'<text x="28" y="30" font-size="11" letter-spacing="1.5" fill="{P["cyan"]}" opacity=".85">'
          f'SYS://ANIPULSE // NODE:DAKSH</text>')
    s += (f'<text x="850" y="30" font-size="11" letter-spacing="1" text-anchor="end" fill="{P["dim"]}">'
          f'ONLINE · ALL SYSTEMS NOMINAL</text>'
          f'<circle cx="866" cy="26.5" r="4" fill="{P["lime"]}"><animate attributeName="opacity" values="1;.25;1" '
          f'dur="1.8s" repeatCount="indefinite"/></circle>')
    s += f'<rect x="28" y="44" width="{W - 56}" height="1" fill="url(#hl)"/>'
    s += prompt(28, 84, "whoami")
    # title
    s += (f'<text x="26" y="154" font-size="64" class="b" letter-spacing="2" fill="url(#tg)" filter="url(#glow)">'
          f'{esc(NAME)}</text>')
    s += (f'<text x="28" y="186" font-size="16" letter-spacing="5" fill="{P["pink"]}">{esc(NAME_JP)}'
          f'<tspan dx="16" font-size="12" letter-spacing="1" fill="{P["dim"]}">// フロントエンド開発者</tspan></text>')
    # typed lines
    c, d = P["cyan"], P["text"]
    lines = [
        f'<tspan fill="{c}">&gt;&gt;</tspan> front-end developer · shopify theme builder',
        f'<tspan fill="{c}">&gt;&gt;</tspan> anime collectibles + diecast model cars',
        f'<tspan fill="{c}">&gt;&gt;</tspan> building <tspan fill="{P["pink"]}" class="b">ANIPULSE</tspan>, PreTrack &amp; Vault',
    ]
    for i, m in enumerate(lines):
        s += typed(i, 28, 228 + i * 27, m, 14.5, d, 0.6 + i * 1.1, 1.0, 470)
    s += prompt(28, 330, "")
    s += cursor(46, 318)
    s += petals(16, W, H, seed=5)
    return s + close_svg()


def bar(name, num, jp):
    W, H = 900, 64
    s = open_svg(W, H, f"~/{name}") + panel(W, H, brackets=False) + heading(W, name, num, jp)
    return s + close_svg()


def link_card(glyph, label, sub, color):
    W, H = 210, 76
    s = open_svg(W, H, f"{label} — {sub}") + cut_panel(W, H, 14, stroke=color + "66")
    s += (f'<rect x="14" y="16" width="44" height="44" rx="6" fill="{color}" fill-opacity=".1" stroke="{color}" stroke-opacity=".7"/>'
          f'<text x="36" y="43" font-size="{14 if len(glyph) < 3 else 12}" class="b" text-anchor="middle" fill="{color}">{esc(glyph)}</text>')
    s += (f'<text x="70" y="36" font-size="15" class="b" fill="{P["text"]}">{esc(label)}</text>'
          f'<text x="70" y="55" font-size="10.5" fill="{P["dim"]}">{esc(sub)}</text>')
    return s + close_svg()


def project_card(idx, name, tag, color, desc, tech, locked):
    W, H = 440, 188
    s = open_svg(W, H, f"{name} — {tag}")
    s += cut_panel(W, H, 18, stroke=(P["dim2"] if locked else color + "55"), dash="5 4" if locked else None)
    s += f'<text x="{W - 40}" y="22" font-size="10" text-anchor="end" fill="{P["dim2"]}">[{idx:02d}]</text>'
    arrow = "" if locked else " ↗"
    s += (f'<text x="22" y="38" font-size="18" class="b" fill="{P["dim"] if locked else P["cyan"]}">{esc(name)}'
          f'<tspan fill="{P["pink"]}">{arrow}</tspan></text>')
    tw = len(tag) * 6.6 + 18
    s += (f'<rect x="22" y="50" width="{tw:.0f}" height="18" rx="2" fill="{color}" fill-opacity=".1" stroke="{color}" stroke-opacity=".8"/>'
          f'<text x="{22 + tw / 2:.0f}" y="63" font-size="9.5" letter-spacing="1.2" text-anchor="middle" fill="{color}">{esc(tag)}</text>')
    for i, ln in enumerate(textwrap.wrap(desc, 52)[:4]):
        s += f'<text x="22" y="{96 + i * 18}" font-size="12" fill="{P["text"]}" opacity=".88">{esc(ln)}</text>'
    if locked:
        s += (f'<rect x="22" y="{H - 44}" width="396" height="6" rx="3" fill="{P["line"]}"/>'
              f'<rect x="22" y="{H - 44}" width="0" height="6" rx="3" fill="{P["pink"]}"><animate attributeName="width" '
              f'values="0;300;300;0" keyTimes="0;.7;.9;1" dur="6s" repeatCount="indefinite"/></rect>')
    s += f'<text x="22" y="{H - 16}" font-size="11" fill="{P["dim"]}">{esc(tech)}</text>'
    return s + close_svg()


def stack():
    W = 900
    row_h = 46
    H = 112 + row_h * len(STACK)
    s = open_svg(W, H, "Tech stack") + panel(W, H) + heading(W, "stack", 5, "スタック")
    s += prompt(28, 80, "scan --loadout --top-level")
    for r, (label, col, chips) in enumerate(STACK):
        y = 108 + r * row_h
        s += (f'<text x="28" y="{y + 19}" font-size="12" fill="{P["dim"]}">{label}</text>'
              f'<text x="136" y="{y + 19}" font-size="13" fill="{P["dim2"]}">›</text>')
        x = 158
        for chip in chips:
            w = len(chip) * 7.6 + 24
            s += (f'<path d="M{x} {y} H{x + w - 7:.0f} L{x + w:.0f} {y + 7} V{y + 28} H{x} Z" fill="{col}" fill-opacity=".08" '
                  f'stroke="{col}" stroke-opacity=".75"/>'
                  f'<text x="{x + w / 2:.0f}" y="{y + 18}" font-size="12" text-anchor="middle" fill="{col}">{esc(chip)}</text>')
            x += w + 10
    return s + close_svg()


def footer():
    W, H = 900, 170
    s = open_svg(W, H, "connection closed — see you in the next quest") + panel(W, H)
    s += stars(14, 560, 8, 880, 80, seed=21)
    s += moon(800, 62, 26)
    s += torii(640, 78, .62)
    s += ridges(W, H, 120)
    s += prompt(28, 36, "exit")
    s += (f'<text x="28" y="60" font-size="13" fill="{P["dim"]}">connection to <tspan fill="{P["cyan"]}">{USER}</tspan> closed. '
          f'<tspan fill="{P["dim2"]}">// EOF</tspan></text>')
    s += (f'<text x="28" y="96" font-size="26" class="b" fill="url(#tg)" filter="url(#glow2)">また次のクエストで</text>'
          f'<text x="28" y="116" font-size="11" letter-spacing="1" fill="{P["dim"]}">// see you in the next quest</text>')
    s += petals(9, W, H, seed=9)
    return s + close_svg()


def main():
    save("header", header())
    for g, label, sub, col, fn in LINKS:
        save(fn, link_card(g, label, sub, col))
    save("bar-links", bar("links", 1, "リンク"))
    save("bar-projects", bar("projects", 4, "プロジェクト"))
    for i, p in enumerate(PROJECTS, 1):
        save(f"project-{i}", project_card(i, *p))
    save("stack", stack())
    save("footer", footer())
    print("static assets written to", os.path.abspath(OUT))


if __name__ == "__main__":
    main()
