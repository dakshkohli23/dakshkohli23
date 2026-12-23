"""Generates the live SVGs from GitHub data: stats HUD, Neo-Tokyo contribution city, quest log.

Run in CI (see .github/workflows/update-profile.yml) with GH_TOKEN set, or locally:
    GH_TOKEN=ghp_xxx python3 scripts/update_dynamic.py
    python3 scripts/update_dynamic.py --demo      # synthetic data, no network
"""
import datetime as dt
import json
import math
import os
import random
import sys
import urllib.request
from collections import defaultdict

from hud import (P, esc, open_svg, close_svg, cut_panel, heading, prompt, stars, moon,
                 shade, mix, vivid, slot, finish)

USER = os.environ.get("PROFILE_USER", "dakshkohli23")
OUT = os.path.join(os.path.dirname(__file__), "..", "assets")
os.makedirs(OUT, exist_ok=True)

QUERY = """
query($login:String!){ user(login:$login){
  createdAt
  followers{totalCount} following{totalCount}
  pullRequests{totalCount}
  repositories(ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC, first:100, orderBy:{field:PUSHED_AT,direction:DESC}){
    totalCount
    nodes{ name description pushedAt defaultBranchRef{ target{ ... on Commit{ messageHeadline } } } stargazerCount forkCount primaryLanguage{name color}
      languages(first:8, orderBy:{field:SIZE,direction:DESC}){ edges{ size node{ name color } } } }
  }
  contributionsCollection{ contributionCalendar{ totalContributions
    weeks{ contributionDays{ date weekday contributionCount } } } }
}}"""


# ------------------------------------------------------------------ data
def fetch():
    tok = os.environ.get("GH_TOKEN") or os.environ.get("GITHUB_TOKEN")
    if not tok:
        sys.exit("No GH_TOKEN set (or use --demo)")
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": USER}}).encode(),
        headers={"Authorization": f"bearer {tok}", "Content-Type": "application/json", "User-Agent": "profile-readme"})
    with urllib.request.urlopen(req, timeout=30) as r:
        payload = json.load(r)
    if "errors" in payload:
        sys.exit(json.dumps(payload["errors"], indent=2))
    return payload["data"]["user"]


def demo():
    rnd = random.Random(42)
    today = dt.date.today()
    start = today - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)  # back to Sunday
    weeks, d = [], start
    while d <= today:
        days = []
        for _ in range(7):
            if d > today:
                break
            season = 1 + .8 * math.sin(d.toordinal() / 21)
            c = 0 if rnd.random() < .38 else int(rnd.expovariate(1 / (3 * season)))
            if rnd.random() < .03:
                c += rnd.randint(15, 40)
            days.append({"date": d.isoformat(), "weekday": (d.weekday() + 1) % 7, "contributionCount": c})
            d += dt.timedelta(days=1)
        weeks.append({"contributionDays": days})
    repos = [
        dict(name="Diecast-Tracking", description="Diecast model car collection manager (PreTrack)", defaultBranchRef={"target": {"messageHeadline": "fix: sidebar nav active state"}}, pushedAt=(today - dt.timedelta(days=1)).isoformat(),
             stargazerCount=3, forkCount=0, primaryLanguage={"name": "JavaScript", "color": "#f1e05a"},
             languages={"edges": [{"size": 90, "node": {"name": "JavaScript", "color": "#f1e05a"}}, {"size": 30, "node": {"name": "CSS", "color": "#663399"}}, {"size": 20, "node": {"name": "HTML", "color": "#e34c26"}}]}),
        dict(name="anipulse-theme", description="Shopify 2.0 theme for the Anipulse anime storefront", defaultBranchRef={"target": {"messageHeadline": "feat: toys hero crossfade slider"}}, pushedAt=(today - dt.timedelta(days=3)).isoformat(),
             stargazerCount=5, forkCount=1, primaryLanguage={"name": "Liquid", "color": "#67b8de"},
             languages={"edges": [{"size": 120, "node": {"name": "Liquid", "color": "#67b8de"}}, {"size": 60, "node": {"name": "CSS", "color": "#663399"}}, {"size": 40, "node": {"name": "JavaScript", "color": "#f1e05a"}}]}),
        dict(name="vault", description="Invite-only streaming platform", defaultBranchRef={"target": {"messageHeadline": "feat: invite-only auth flow"}}, pushedAt=(today - dt.timedelta(days=9)).isoformat(),
             stargazerCount=1, forkCount=0, primaryLanguage={"name": "TypeScript", "color": "#3178c6"},
             languages={"edges": [{"size": 100, "node": {"name": "TypeScript", "color": "#3178c6"}}, {"size": 12, "node": {"name": "CSS", "color": "#663399"}}]}),
    ]
    return dict(createdAt="2023-03-01T00:00:00Z", followers={"totalCount": 12}, following={"totalCount": 9},
                pullRequests={"totalCount": 7}, repositories={"totalCount": 3, "nodes": repos},
                contributionsCollection={"contributionCalendar": {"totalContributions": sum(x["contributionCount"] for w in weeks for x in w["contributionDays"]), "weeks": weeks}})


def num(n):
    return f"{int(n):,}"


def derive(u):
    cal = u["contributionsCollection"]["contributionCalendar"]
    weeks = [w["contributionDays"] for w in cal["weeks"]]
    flat = [x for w in weeks for x in w]
    # streaks
    longest = cur = 0
    for x in flat:
        cur = cur + 1 if x["contributionCount"] > 0 else 0
        longest = max(longest, cur)
    cur = 0
    for x in reversed(flat):
        if x["contributionCount"] > 0:
            cur += 1
        elif x is flat[-1]:
            continue  # today may still be empty
        else:
            break
    # the profile repo itself only gets bot commits, so keep it out of stats + quest log
    repos = [r for r in u["repositories"]["nodes"] if r["name"].lower() != USER.lower()]
    lang = defaultdict(lambda: [0, None])
    for r in repos:
        for e in r["languages"]["edges"]:
            lang[e["node"]["name"]][0] += e["size"]
            lang[e["node"]["name"]][1] = e["node"]["color"]
    total = sum(v[0] for v in lang.values()) or 1
    top = sorted(lang.items(), key=lambda kv: -kv[1][0])
    langs = [(n, v[0] / total * 100, v[1]) for n, v in top[:5]]
    rest = 100 - sum(l[1] for l in langs)
    if rest > .4:
        langs.append(("Other", rest, None))
    stars_ = sum(r["stargazerCount"] for r in repos)
    forks = sum(r["forkCount"] for r in repos)
    busiest = max(flat, key=lambda x: x["contributionCount"])
    created = dt.datetime.fromisoformat(u["createdAt"].replace("Z", "+00:00"))
    years = (dt.datetime.now(dt.timezone.utc) - created).days // 365
    score = stars_ * 3 + cal["totalContributions"] + u["pullRequests"]["totalCount"] * 4 + u["followers"]["totalCount"] * 2 + len(repos) * 2
    rank = next(r for t, r in [(50, "E"), (150, "D"), (400, "C"), (800, "B"), (1500, "A"), (10 ** 9, "S")] if score < t)
    return dict(weeks=weeks, flat=flat, total=cal["totalContributions"], longest=longest, current=cur, stars=stars_, forks=forks,
                prs=u["pullRequests"]["totalCount"], followers=u["followers"]["totalCount"], following=u["following"]["totalCount"],
                repos=u["repositories"]["totalCount"], repo_nodes=repos, langs=langs, busiest=busiest, created=created, years=years,
                rank=rank, active=sum(1 for x in flat if x["contributionCount"] > 0))


# ------------------------------------------------------------------ stats
def stats_svg(d):
    at = slot("stats")
    W, H = at[2], at[3]
    s = open_svg(W, H, f"GitHub stats for {USER}", at=at) + heading(W, "stats", 3, "ステータス")
    s += prompt(28, 78, f"gh stats --user {USER}")
    cards = [("TOTAL STARS", num(d["stars"]), "across all repos", P["cyan"]),
             ("CONTRIBUTIONS", num(d["total"]), "last 365 days", P["pink"]),
             ("PULL REQUESTS", num(d["prs"]), "opened", P["violet"]),
             ("CURRENT STREAK", f'{d["current"]}d', f'longest: {d["longest"]} days', P["lime"])]
    cw, gap = 200, 14
    for i, (lab, val, sub, col) in enumerate(cards):
        x = 28 + i * (cw + gap)
        s += f'<g transform="translate({x} 94)">' + cut_panel(cw, 84, 14, stroke=col + "55", fill=P["bg2"])
        s += (f'<text x="16" y="24" font-size="9.5" letter-spacing="1.6" fill="{P["dim"]}">{lab}</text>'
              f'<text x="16" y="58" font-size="34" class="b" fill="{col}" filter="url(#glow2)">{val}</text>'
              f'<text x="16" y="75" font-size="10" fill="{P["dim2"]}">{sub}</text></g>')
    # terminal list
    s += (f'<rect x="28" y="196" width="388" height="150" rx="4" fill="{P["bg2"]}" stroke="{P["line"]}"/>')
    rows = [("followers", num(d["followers"])), ("following", num(d["following"])), ("repos", num(d["repos"])),
            ("forks", num(d["forks"])), ("member since", f'{d["created"]:%b %Y} ({d["years"]}y)'),
            ("hunter rank", f'{d["rank"]}-RANK ★')]
    for i, (k, v) in enumerate(rows):
        dots = "." * max(2, 16 - len(k))
        s += (f'<text x="46" y="{224 + i * 22}" font-size="12.5" fill="{P["dim"]}">{k}{dots} '
              f'<tspan fill="{P["pink"] if k == "hunter rank" else P["text"]}">{esc(v)}</tspan></text>')
    # languages
    s += f'<rect x="428" y="196" width="444" height="150" rx="4" fill="{P["bg2"]}" stroke="{P["line"]}"/>'
    s += f'<text x="446" y="220" font-size="9.5" letter-spacing="1.6" fill="{P["dim"]}">TOP LANGUAGES</text>'
    fall = [P["cyan"], P["pink"], P["lime"], P["yellow"], P["violet"], P["dim"]]
    x, bw = 446, 408
    cols = []
    for i, (n, pct, c) in enumerate(d["langs"]):
        col = vivid(c, fall[i % len(fall)]) if n != "Other" else P["dim2"]
        cols.append(col)
        w = bw * pct / 100
        s += f'<rect x="{x:.1f}" y="232" width="{max(w - 2, 1):.1f}" height="8" rx="2" fill="{col}"/>'
        x += w
    for i, ((n, pct, _), col) in enumerate(zip(d["langs"], cols)):
        cx, cy = 446 + (i % 2) * 206, 268 + (i // 2) * 24
        s += (f'<rect x="{cx}" y="{cy - 9}" width="9" height="9" rx="1.5" fill="{col}"/>'
              f'<text x="{cx + 17}" y="{cy}" font-size="12" fill="{P["text"]}">{esc(n)}'
              f'<tspan dx="8" fill="{P["dim"]}">{pct:.1f}%</tspan></text>')
    # weekly pulse
    s += prompt(28, 376, "pulse --weekly --last 365d", "heartbeat of the last year")
    wk = [sum(x["contributionCount"] for x in w) for w in d["weeks"]][-53:]
    mx = max(wk) or 1
    pitch = (W - 56) / len(wk)
    base = 452
    for i, v in enumerate(wk):
        h = 3 if v == 0 else 6 + (v / mx) ** .7 * 50
        t = v / mx
        col = P["line"] if v == 0 else LV[max(1, min(4, math.ceil(4 * t)))]  # flat level colours, same as the city
        s += (f'<rect x="{28 + i * pitch:.1f}" y="{base - h:.1f}" width="{pitch - 4:.1f}" height="{h:.1f}" rx="2" fill="{col}">'
              f'<animate attributeName="height" from="0" to="{h:.1f}" dur=".7s" begin="{i * .02:.2f}s" fill="freeze"/>'
              f'<animate attributeName="y" from="{base}" to="{base - h:.1f}" dur=".7s" begin="{i * .02:.2f}s" fill="freeze"/></rect>')
    s += (f'<text x="{W - 28}" y="{H - 14}" font-size="10" text-anchor="end" fill="{P["dim2"]}">'
          f'// last sync {dt.date.today().isoformat()}</text>')
    return s + close_svg()


# ------------------------------------------------------------------ city
LV = {1: "#5a46e8", 2: "#8a4dff", 3: "#ff4fa3", 4: "#3ee6ff"}


def city_svg(d):
    at = slot("city")
    W, H = at[2], at[3]
    DX, DY, S = 11.0, 5.2, .82
    s = open_svg(W, H, f"Contribution skyline for {USER}", at=at) + heading(W, "contribution-city", 4, "ネオ東京")
    s += prompt(28, 78, "render-city --last 365d", "one building per day")
    s += stars(34, 480, 90, 880, 230, seed=2) + moon(800, 142, 30)
    weeks = d["weeks"]
    mx = max(x["contributionCount"] for x in d["flat"]) or 1
    nw = len(weeks)
    ox, oy = 24 + 6.82 * DX, 176

    def pt(w, dd, z=0):
        return (ox + (w - dd) * DX, oy + (w + dd) * DY - z)

    def poly(pts):
        return " ".join(f"{x:.1f},{y:.1f}" for x, y in pts)

    # ground plate
    plate = [pt(-.4, -.4), pt(nw + .2, -.4), pt(nw + .2, 7.2), pt(-.4, 7.2)]
    s += (f'<polygon points="{poly(plate)}" fill="#0b0626" stroke="{P["violet"]}" stroke-opacity=".35"/>')
    cells = []
    for w, days in enumerate(weeks):
        for x in days:
            cells.append((w + x["weekday"], w, x["weekday"], x["contributionCount"], x["date"]))
    cells.sort()
    rnd = random.Random(7)
    wincols = ["#ffd84d", "#7df3ff", "#ffb3d9"]
    for _, w, dd, c, date in cells:
        if c == 0:
            top = [pt(w, dd, 1.5), pt(w + S, dd, 1.5), pt(w + S, dd + S, 1.5), pt(w, dd + S, 1.5)]
            s += f'<polygon points="{poly(top)}" fill="#160f33" stroke="#241a4d" stroke-width=".5"/>'
            continue
        z = 4 + (c / mx) ** .6 * 66
        lvl = max(1, min(4, math.ceil(4 * c / mx)))
        base = LV[lvl]
        t = [pt(w, dd, z), pt(w + S, dd, z), pt(w + S, dd + S, z), pt(w, dd + S, z)]
        left = [pt(w, dd + S, z), pt(w + S, dd + S, z), pt(w + S, dd + S, 0), pt(w, dd + S, 0)]
        right = [pt(w + S, dd, z), pt(w + S, dd + S, z), pt(w + S, dd + S, 0), pt(w + S, dd, 0)]
        s += f'<polygon points="{poly(left)}" fill="{shade(base, .55)}"/><polygon points="{poly(right)}" fill="{shade(base, .36)}"/>'
        s += f'<polygon points="{poly(t)}" fill="{mix(base, "#ffffff", .18)}"/>'
        if lvl == 4:
            s += f'<polygon points="{poly(t)}" fill="none" stroke="#fff" stroke-opacity=".55" stroke-width=".6"/>'
        # windows
        if z >= 9:
            col = rnd.choice(wincols)
            stat, blink = [], []
            for face in ("L", "R"):
                for row in range(int((z - 4) // 5)):
                    z0 = 3 + row * 5
                    for u0, u1 in ((.16, .42), (.58, .84)):
                        if rnd.random() > .55:
                            continue
                        if face == "L":
                            q = [pt(w + u0 * S, dd + S, z0 + 2.4), pt(w + u1 * S, dd + S, z0 + 2.4),
                                 pt(w + u1 * S, dd + S, z0), pt(w + u0 * S, dd + S, z0)]
                        else:
                            q = [pt(w + S, dd + u0 * S, z0 + 2.4), pt(w + S, dd + u1 * S, z0 + 2.4),
                                 pt(w + S, dd + u1 * S, z0), pt(w + S, dd + u0 * S, z0)]
                        seg = "M" + "L".join(f"{x:.1f} {y:.1f}" for x, y in q) + "Z"
                        (blink if rnd.random() < .12 else stat).append(seg)
            if stat:
                s += f'<path d="{"".join(stat)}" fill="{col}" opacity=".85"/>'
            if blink:
                s += (f'<path d="{"".join(blink)}" fill="{col}"><animate attributeName="opacity" values=".1;.95;.1" '
                      f'dur="{rnd.uniform(2, 5):.1f}s" begin="-{rnd.uniform(0, 4):.1f}s" repeatCount="indefinite"/></path>')
    bd = datetime_pretty(d["busiest"]["date"])
    s += (f'<text x="{W - 28}" y="292" font-size="11.5" text-anchor="end" fill="{P["cyan"]}">{num(d["total"])} contributions · last 365 days</text>'
          f'<text x="{W - 28}" y="310" font-size="10.5" text-anchor="end" fill="{P["dim"]}">busiest day {bd} · {d["busiest"]["contributionCount"]}</text>'
          f'<text x="{W - 28}" y="326" font-size="10.5" text-anchor="end" fill="{P["dim"]}">{d["active"]} active days</text>')
    # legend
    s += f'<text x="28" y="{H - 20}" font-size="10" fill="{P["dim2"]}">quiet</text>'
    for i, c in enumerate(["#160f33", LV[1], LV[2], LV[3], LV[4]]):
        s += f'<rect x="{62 + i * 14}" y="{H - 29}" width="10" height="10" rx="2" fill="{c}"/>'
    s += f'<text x="140" y="{H - 20}" font-size="10" fill="{P["dim2"]}">skyscraper</text>'
    return s + close_svg()


def datetime_pretty(iso):
    return dt.date.fromisoformat(iso).strftime("%b %-d")


# ------------------------------------------------------------------ quest log
def quests_svg(d):
    repos = d["repo_nodes"][:5]
    rh = 34
    at = slot("quest")
    W, H = at[2], at[3]
    s = open_svg(W, H, "Recently updated repositories", at=at) + heading(W, "quest-log", 7, "クエストログ")
    s += prompt(28, 78, "git log --recent --repos", "latest commit per repo, auto-updated")
    for i, r in enumerate(repos):
        y = 112 + i * rh
        if i % 2 == 0:
            s += f'<rect x="20" y="{y - 6}" width="{W - 40}" height="{rh - 4}" rx="4" fill="{P["bg2"]}"/>'
        tgt = (r.get("defaultBranchRef") or {}).get("target") or {}
        desc = tgt.get("messageHeadline") or r["description"] or "—"
        desc = desc if len(desc) <= 44 else desc[:43] + "…"
        name = r["name"] if len(r["name"]) <= 22 else r["name"][:21] + "…"
        pl = r["primaryLanguage"] or {"name": "—", "color": P["dim2"]}
        s += (f'<text x="32" y="{y + 14}" font-size="11.5" fill="{P["dim2"]}">{r["pushedAt"][:10]}</text>'
              f'<text x="124" y="{y + 14}" font-size="12" fill="{P["dim"]}">›</text>'
              f'<text x="140" y="{y + 14}" font-size="12.5" class="b" fill="{P["cyan"]}">{esc(name)}</text>'
              f'<text x="340" y="{y + 14}" font-size="11.5" fill="{P["dim"]}">{esc(desc)}</text>'
              f'<circle cx="672" cy="{y + 10}" r="4" fill="{vivid(pl["color"], P["violet"])}"/>'
              f'<text x="684" y="{y + 14}" font-size="11.5" fill="{P["text"]}">{esc(pl["name"])}</text>'
              f'<text x="{W - 32}" y="{y + 14}" font-size="11.5" text-anchor="end" fill="{P["yellow"]}">★ {r["stargazerCount"]}</text>')
    if not repos:
        s += f'<text x="32" y="126" font-size="12" fill="{P["dim"]}">no public repositories yet — the first quest awaits.</text>'
    s += (f'<text x="28" y="{H - 16}" font-size="11.5" fill="{P["pink"]}">&gt;&gt; <tspan fill="{P["dim"]}">read all quests on GitHub ↗</tspan></text>')
    return s + close_svg()


def placeholder(slot_name, name, num_, jp):
    at = slot(slot_name)
    W, h = at[2], at[3]
    s = open_svg(W, h, f"{name} — waiting for first sync", at=at) + heading(W, name, num_, jp)
    s += prompt(28, 80, "sync --pending")
    s += (f'<text x="28" y="{h // 2 + 30}" font-size="13" fill="{P["dim"]}">awaiting first sync — run the '
          f'<tspan fill="{P["cyan"]}">Update profile</tspan> workflow (Actions tab) to light this panel up.</text>')
    return s + close_svg()


def main():
    if "--placeholder" in sys.argv:
        for name, args in (("stats", ("stats", "stats", 3, "ステータス")), ("city", ("city", "contribution-city", 4, "ネオ東京")),
                           ("quest-log", ("quest", "quest-log", 7, "クエストログ"))):
            with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
                f.write(finish(placeholder(*args)))
        print("placeholder assets written")
        return
    u = demo() if "--demo" in sys.argv else fetch()
    d = derive(u)
    for name, svg in (("stats", stats_svg(d)), ("city", city_svg(d)), ("quest-log", quests_svg(d))):
        with open(os.path.join(OUT, name + ".svg"), "w", encoding="utf-8") as f:
            f.write(finish(svg))
    print(f"dynamic assets written ({d['total']} contributions, rank {d['rank']})")


if __name__ == "__main__":
    main()
