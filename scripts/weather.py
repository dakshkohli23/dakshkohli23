"""Live weather panel for the profile README (Open-Meteo: free, no API key).

Config (environment variables, set in .github/workflows/update-weather.yml or as repo variables):
    WEATHER_CITY      city name                          default "New Delhi"
    WEATHER_COUNTRY   ISO-3166 alpha-2 code, "" = any    default "IN"
    WEATHER_LAT / WEATHER_LON   skip geocoding if both are set (exact spot)
    WEATHER_UNITS     celsius | fahrenheit               default "celsius"

Usage:
    python3 scripts/weather.py --out weather.svg
    python3 scripts/weather.py --demo 95 [--night] --out /tmp/w.svg     # offline test, WMO code 95 = thunderstorm
"""
import datetime as dt
import json
import os
import random
import sys
import urllib.parse
import urllib.request

from hud import P, esc, open_svg, close_svg, cut_panel, heading, prompt, slot, finish

CITY = os.environ.get("WEATHER_CITY") or "New Delhi"
COUNTRY = os.environ.get("WEATHER_COUNTRY", "IN")
UNITS = (os.environ.get("WEATHER_UNITS") or "celsius").lower()

# WMO weather codes -> (kind, English, Japanese)
COND = [
    ({0}, "clear", "Clear sky", "快晴"),
    ({1}, "clear", "Mostly clear", "晴れ"),
    ({2}, "partly", "Partly cloudy", "晴れ時々曇り"),
    ({3}, "cloud", "Overcast", "曇り"),
    ({45, 48}, "fog", "Fog", "霧"),
    ({51, 53, 55, 56, 57}, "drizzle", "Drizzle", "霧雨"),
    ({61, 63, 65, 66, 67}, "rain", "Rain", "雨"),
    ({80, 81, 82}, "rain", "Rain showers", "にわか雨"),
    ({71, 73, 75, 77}, "snow", "Snow", "雪"),
    ({85, 86}, "snow", "Snow showers", "にわか雪"),
    ({95, 96, 99}, "thunder", "Thunderstorm", "雷雨"),
]


def cond(code):
    for codes, kind, en, jp in COND:
        if code in codes:
            return kind, en, jp
    return "cloud", "Unknown", "不明"


def accent(kind, day):
    if kind == "clear":
        return P["yellow"] if day else "#9db4ff"
    return {"partly": P["yellow"] if day else "#9db4ff", "cloud": "#b9aee8", "fog": "#b9aee8", "drizzle": P["cyan"],
            "rain": P["cyan"], "snow": "#dff6ff", "thunder": "#c4a7ff"}[kind]


# ------------------------------------------------------------------ data
def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "profile-readme-weather"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return json.load(r)


def fetch():
    lat, lon = os.environ.get("WEATHER_LAT"), os.environ.get("WEATHER_LON")
    if lat and lon:
        place = CITY
    else:
        q = {"name": CITY, "count": 1, "language": "en", "format": "json"}
        if COUNTRY:
            q["countryCode"] = COUNTRY
        g = get("https://geocoding-api.open-meteo.com/v1/search?" + urllib.parse.urlencode(q))
        if not g.get("results"):
            sys.exit(f"City not found: {CITY!r} (country filter: {COUNTRY or 'none'})")
        r0 = g["results"][0]
        lat, lon = r0["latitude"], r0["longitude"]
        place = ", ".join(x for x in (r0["name"], r0.get("country_code")) if x)
    f = get("https://api.open-meteo.com/v1/forecast?" + urllib.parse.urlencode({
        "latitude": lat, "longitude": lon, "timezone": "auto", "forecast_days": 5,
        "current": "temperature_2m,apparent_temperature,relative_humidity_2m,weather_code,wind_speed_10m,is_day",
        "daily": "weather_code,temperature_2m_max,temperature_2m_min,precipitation_probability_max,sunrise,sunset,uv_index_max",
        "temperature_unit": UNITS, "wind_speed_unit": "kmh"}))
    c, dly = f["current"], f["daily"]
    days = [dict(date=dly["time"][i], code=dly["weather_code"][i], hi=dly["temperature_2m_max"][i],
                 lo=dly["temperature_2m_min"][i], pop=dly["precipitation_probability_max"][i] or 0)
            for i in range(len(dly["time"]))]
    aqi = None
    try:  # air quality is a nice-to-have: never fail the whole panel because of it
        aq = get("https://air-quality-api.open-meteo.com/v1/air-quality?" + urllib.parse.urlencode(
            {"latitude": lat, "longitude": lon, "current": "us_aqi", "timezone": "auto"}))
        aqi = aq["current"].get("us_aqi")
    except Exception as e:  # noqa: BLE001
        print("air quality unavailable:", e, file=sys.stderr)
    return dict(place=place, temp=c["temperature_2m"], feels=c["apparent_temperature"], hum=c["relative_humidity_2m"],
                wind=c["wind_speed_10m"], code=c["weather_code"], day=bool(c["is_day"]), time=c["time"], days=days,
                aqi=aqi, uv=(dly.get("uv_index_max") or [None])[0],
                sunrise=dly["sunrise"][0][-5:], sunset=dly["sunset"][0][-5:])


def demo(code, night):
    today = dt.date.today()
    codes = [code, 2, 61, 3, 0]
    days = [dict(date=(today + dt.timedelta(days=i)).isoformat(), code=codes[i], hi=31 - i, lo=21 - i, pop=[70, 20, 85, 10, 0][i])
            for i in range(5)]
    return dict(place="New Delhi, IN", temp=27.4, feels=29.1, hum=62, wind=11.3, code=code, day=not night,
                time=dt.datetime.now().strftime("%Y-%m-%dT%H:%M"), days=days,
                aqi=152, uv=4.2, sunrise="06:59", sunset="17:29")


# ------------------------------------------------------------------ icons (centred on 0,0, about 70px wide)
CLOUD_D = "M-22 14 H17 A12 12 0 0 0 15 -10 A17 17 0 0 0 -15 -7 A11 11 0 0 0 -22 14Z"


def _cloud(fill="#cfc8f5", dy=0):
    return (f'<g transform="translate(0 {dy})"><path d="{CLOUD_D}" fill="{fill}" stroke="#fff" stroke-opacity=".35">'
            f'<animateTransform attributeName="transform" type="translate" values="0 0;3 -1.5;0 0" dur="6s" repeatCount="indefinite"/></path></g>')


def _sun(x=0, y=0, k=1.0):
    rays = "".join(f'<line x1="0" y1="-19" x2="0" y2="-25" stroke="{P["yellow"]}" stroke-width="2.4" stroke-linecap="round" '
                   f'transform="rotate({a})"/>' for a in range(0, 360, 45))
    return (f'<g transform="translate({x} {y}) scale({k})"><circle r="13" fill="{P["yellow"]}" filter="url(#glow2)"/>'
            f'<g>{rays}<animateTransform attributeName="transform" type="rotate" from="0" to="360" dur="26s" repeatCount="indefinite"/></g></g>')


def _moon(x=0, y=0, k=1.0):
    return (f'<g transform="translate({x} {y}) scale({k})"><path d="M6 -17 A17 17 0 1 0 17 8 A13 13 0 0 1 6 -17Z" '
            f'fill="#ffe9a8" filter="url(#glow2)"/></g>')


def _drops(n, color, long=True):
    out = []
    for i in range(n):
        x = -12 + i * (24 / max(n - 1, 1))
        d = 1.1 + (i % 3) * .15
        out.append(f'<line x1="{x:.0f}" y1="19" x2="{x - 2:.0f}" y2="{26 if long else 23}" stroke="{color}" stroke-width="2" stroke-linecap="round">'
                   f'<animate attributeName="opacity" values="0;1;0" dur="{d}s" begin="{i * .27:.2f}s" repeatCount="indefinite"/>'
                   f'<animateTransform attributeName="transform" type="translate" values="0 -5;-3 13" dur="{d}s" begin="{i * .27:.2f}s" repeatCount="indefinite"/></line>')
    return "".join(out)


def _flakes():
    return "".join(f'<circle cx="{x}" cy="22" r="2" fill="#fff"><animate attributeName="opacity" values="0;1;0" dur="3s" begin="{i * .8:.1f}s" repeatCount="indefinite"/>'
                   f'<animateTransform attributeName="transform" type="translate" values="0 -4;{4 - i * 3} 14" dur="3s" begin="{i * .8:.1f}s" repeatCount="indefinite"/></circle>'
                   for i, x in enumerate((-12, 0, 12)))


def icon(kind, day, cx, cy, k=1.0):
    body = ""
    if kind == "clear":
        body = _sun() if day else _moon()
    elif kind == "partly":
        body = (_sun(-9, -9, .78) if day else _moon(-9, -9, .78)) + _cloud(dy=5)
    elif kind == "cloud":
        body = _cloud("#a99ee0", -5) + _cloud(dy=4)
    elif kind in ("drizzle", "rain"):
        body = _cloud("#a99ee0", -3) + _drops(3 if kind == "drizzle" else 4, P["cyan"], kind == "rain")
    elif kind == "snow":
        body = _cloud("#a99ee0", -3) + _flakes()
    elif kind == "thunder":
        body = (_cloud("#7c70b4", -4) + '<path d="M2 6 L-8 24 L0 24 L-5 38 L10 17 L2 17 L8 6Z" fill="#ffd84d" opacity="0">'
                '<animate attributeName="opacity" values="0;0;1;.2;1;0;0" keyTimes="0;.55;.58;.62;.66;.72;1" dur="3s" repeatCount="indefinite"/></path>')
    elif kind == "fog":
        body = "".join(f'<rect x="{-22 + i * 3}" y="{-9 + i * 10}" width="{44 - i * 4}" height="5" rx="2.5" fill="#cfc8f5" opacity=".8">'
                       f'<animateTransform attributeName="transform" type="translate" values="0 0;{6 - i * 5} 0;0 0" dur="{5 + i}s" repeatCount="indefinite"/></rect>'
                       for i in range(3))
    return f'<g transform="translate({cx} {cy}) scale({k})">{body}</g>'


# ------------------------------------------------------------------ background effects
def fx(kind, day, W, H, acc):
    """Background effects for the current condition. Flat colours only; counts kept low for performance."""
    r = random.Random(11)
    o = []
    if kind in ("rain", "drizzle", "thunder"):
        for _ in range({"drizzle": 18, "rain": 36, "thunder": 44}[kind]):
            xs, sp, ln = r.uniform(0, W + 50), r.uniform(240, 400), r.uniform(9, 16)
            dur = (H + 40) / sp
            o.append(f'<path d="M0 0l1.6 -{ln:.0f}" stroke="#a8e0ff" stroke-opacity="{r.uniform(.2, .45):.2f}">'
                     f'<animateTransform attributeName="transform" type="translate" from="{xs:.0f} -20" to="{xs - 40:.0f} {H + 20}" '
                     f'dur="{dur:.1f}s" begin="-{r.uniform(0, dur):.1f}s" repeatCount="indefinite"/></path>')
        if kind == "thunder":
            o.append(f'<rect width="{W}" height="{H}" fill="#cfe6ff" opacity="0"><animate attributeName="opacity" '
                     f'values="0;0;.14;0;.09;0;0" keyTimes="0;.5;.505;.52;.53;.545;1" dur="9s" repeatCount="indefinite"/></rect>')
    elif kind == "snow":
        for _ in range(30):
            x0, a, sp = r.uniform(0, W), r.uniform(10, 25), r.uniform(25, 50)
            dur = (H + 20) / sp
            o.append(f'<circle r="{r.uniform(1, 2.3):.1f}" fill="#fff" fill-opacity="{r.uniform(.4, .85):.2f}">'
                     f'<animateTransform attributeName="transform" type="translate" values="{x0:.0f} -8;{x0 + a:.0f} {H / 2:.0f};{x0 - a / 2:.0f} {H + 8}" '
                     f'dur="{dur:.0f}s" begin="-{r.uniform(0, dur):.0f}s" repeatCount="indefinite"/></circle>')
    if kind in ("clear", "partly") and day:  # sun halo = 3 flat translucent rings
        for rad, op in ((150, .04), (110, .06), (74, .09)):
            o.append(f'<circle cx="74" cy="{H - 54}" r="{rad}" fill="{P["yellow"]}" opacity="{op}"/>')
    if kind in ("clear", "partly") and not day:
        for _ in range(28):
            d, b = r.uniform(2, 5), -r.uniform(0, 4)
            o.append(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{r.choice([.7, .9, 1.2])}" fill="#fff" opacity=".5">'
                     f'<animate attributeName="opacity" values=".1;.9;.1" dur="{d:.0f}s" begin="{b:.0f}s" repeatCount="indefinite"/></circle>')
    if kind in ("cloud", "partly", "fog", "drizzle", "rain", "thunder", "snow"):
        for i in range(4):
            rx, ry = r.uniform(80, 160), r.uniform(14, 26)
            y = r.uniform(ry + 6, H - ry - 6)
            dur = r.uniform(70, 120)
            o.append(f'<ellipse rx="{rx:.0f}" ry="{ry:.0f}" fill="#b9aee8" opacity="{.09 if kind in ("cloud", "fog") else .05}">'
                     f'<animateTransform attributeName="transform" type="translate" from="-200 {y:.0f}" to="{W + 200} {y:.0f}" '
                     f'dur="{dur:.0f}s" begin="-{r.uniform(0, dur):.0f}s" repeatCount="indefinite"/></ellipse>')
    return f'<g class="wx" pointer-events="none" stroke-width="1">{"".join(o)}</g>'


# ------------------------------------------------------------------ panel
def num(v):
    return f"{round(v):d}"


AQI_BANDS = [(50, "Good", "#c6ff34"), (100, "Moderate", "#ffd84d"), (150, "Sensitive", "#ff9f43"),
             (200, "Unhealthy", "#ff4f6d"), (300, "V.Unhealthy", "#c4a7ff"), (10 ** 9, "Hazardous", "#ff4fa3")]
UV_BANDS = [(2.99, "Low", "#c6ff34"), (5.99, "Moderate", "#ffd84d"), (7.99, "High", "#ff9f43"),
            (10.99, "V.High", "#ff4f6d"), (10 ** 9, "Extreme", "#c4a7ff")]


def band(v, bands):
    return next((lab, col) for lim, lab, col in bands if v <= lim)


def chip(x, y, text, color):
    w = len(text) * 6.7 + 16
    return (f'<rect x="{x}" y="{y}" width="{w:.0f}" height="20" rx="3" fill="{color}" fill-opacity=".12" stroke="{color}" stroke-opacity=".8"/>'
            f'<text x="{x + 8}" y="{y + 14}" font-size="10.5" letter-spacing=".5" fill="{color}">{esc(text)}</text>')


def build(d):
    at = slot("weather")
    W, H = at[2], at[3]
    kind, en, jp = cond(d["code"])
    acc = accent(kind, d["day"])
    unit = "°F" if UNITS.startswith("f") else "°C"
    s = open_svg(W, H, f"Live weather in {d['place']}: {en}, {num(d['temp'])}{unit}", at=at)
    s += fx(kind, d["day"], W, H, acc)
    s += heading(W, "weather", 2, "天気")
    extra = f' · rise {d["sunrise"]} · set {d["sunset"]}' if d.get("sunrise") else ""
    s += prompt(28, 78, f'weather --city "{d["place"]}" --live', f'updated {d["time"][-5:]} local{extra}')
    # current conditions
    s += icon(kind, d["day"], 72, 140, 1.2)
    s += (f'<text x="136" y="144" font-size="52" class="b" fill="{acc}" filter="url(#glow2)">{num(d["temp"])}'
          f'<tspan font-size="24" dy="-18">{unit}</tspan></text>')
    if d.get("aqi") is not None:
        lab, col = band(d["aqi"], AQI_BANDS)
        s += chip(262, 104, f'AQI {num(d["aqi"])} · {lab}', col)
    if d.get("uv") is not None:
        lab, col = band(d["uv"], UV_BANDS)
        s += chip(262, 130, f'UV {d["uv"]:.0f} · {lab}', col)
    s += (f'<text x="138" y="164" font-size="13" fill="{P["text"]}">{esc(en)}'
          f'<tspan dx="8" font-size="12" fill="{P["dim"]}">{esc(jp)}</tspan></text>')
    s += (f'<text x="138" y="182" font-size="10.5" fill="{P["dim"]}">feels {num(d["feels"])}° · humidity {num(d["hum"])}% · '
          f'wind {num(d["wind"])} km/h</text>')
    # 5-day forecast
    for i, day in enumerate(d["days"][:5]):
        x = 476 + i * 80
        k2, _, _ = cond(day["code"])
        a2 = accent(k2, True)
        label = "TODAY" if i == 0 else dt.date.fromisoformat(day["date"]).strftime("%a").upper()
        s += f'<g transform="translate({x} 96)">' + cut_panel(74, 90, 10, stroke=a2 + "55", fill=P["bg2"])
        s += (f'<text x="37" y="17" font-size="9.5" letter-spacing="1.2" text-anchor="middle" fill="{P["dim"]}">{label}</text>'
              + icon(k2, True, 37, 46, .5)
              + f'<text x="37" y="76" font-size="11.5" text-anchor="middle" fill="{P["text"]}">{num(day["hi"])}°'
                f'<tspan fill="{P["dim"]}"> / {num(day["lo"])}°</tspan></text>'
              + f'<text x="37" y="86" font-size="8.5" text-anchor="middle" fill="{P["cyan"]}" opacity=".85">{num(day["pop"])}% rain</text></g>')
    return s + close_svg()


def main():
    out = "weather.svg"
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
    if "--demo" in sys.argv:
        d = demo(int(sys.argv[sys.argv.index("--demo") + 1]), "--night" in sys.argv)
    else:
        d = fetch()
    with open(out, "w", encoding="utf-8") as f:
        f.write(finish(build(d)))
    kind, en, _ = cond(d["code"])
    print(f"wrote {out}: {d['place']} {num(d['temp'])}° {en}")


if __name__ == "__main__":
    main()
