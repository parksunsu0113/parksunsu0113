"""Draw the GitHub contribution calendar as animated ASCII grass ('w') SVGs.

Usage: GITHUB_TOKEN=... python grass.py <username> <outdir>
       python grass.py --demo <outdir>   (random data, for previewing)
"""
import json, os, random, sys, urllib.request, datetime as dt
from xml.sax.saxutils import escape

FONT = "ui-monospace,SFMono-Regular,Menlo,Consolas,'Liberation Mono','Courier New',monospace"
CELL = 15          # px per column / row
LEFT = 40          # space for weekday labels
TOP = 58           # space for title + month labels
CHARS = {0: '.', 1: ',', 2: 'v', 3: 'w', 4: 'W'}
LEVEL = {"NONE": 0, "FIRST_QUARTILE": 1, "SECOND_QUARTILE": 2, "THIRD_QUARTILE": 3, "FOURTH_QUARTILE": 4}
THEMES = {
    "dark":  dict(text="#c9d1d9", muted="#7d8590", c=["#30363d", "#2e7d46", "#26a641", "#39d353", "#6ef08a"]),
    "light": dict(text="#1f2328", muted="#656d76", c=["#c5cbd2", "#7fcf8f", "#40c463", "#2da44e", "#1a7f37"]),
}

QUERY = """query($login:String!){ user(login:$login){ contributionsCollection{ contributionCalendar{
  totalContributions weeks{ contributionDays{ contributionCount date weekday contributionLevel } } } } } }"""


def fetch(login):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": login}}).encode(),
        headers={"Authorization": f"bearer {os.environ['GITHUB_TOKEN']}", "Content-Type": "application/json"})
    cal = json.load(urllib.request.urlopen(req))["data"]["user"]["contributionsCollection"]["contributionCalendar"]
    weeks = [[(d["date"], d["weekday"], LEVEL[d["contributionLevel"]], d["contributionCount"])
              for d in w["contributionDays"]] for w in cal["weeks"]]
    return cal["totalContributions"], weeks


def demo():
    start = dt.date.today() - dt.timedelta(days=364)
    start -= dt.timedelta(days=(start.weekday() + 1) % 7)
    weeks, total, d = [], 0, start
    while d <= dt.date.today():
        wk = []
        for _ in range(7):
            if d > dt.date.today(): break
            lv = random.choice([0, 0, 0, 1, 2, 3, 4]) if d.month in (6, 7, 8, 10, 11, 12) else 0
            wk.append((d.isoformat(), (d.weekday() + 1) % 7, lv, lv * 2)); total += lv * 2
            d += dt.timedelta(days=1)
        weeks.append(wk)
    return total, weeks


def render(total, weeks, theme):
    t = THEMES[theme]
    W = LEFT + len(weeks) * CELL + 10
    H = TOP + 7 * CELL + 34
    o = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}">',
         f'''<style>
  text {{ font-family: {FONT}; }}
  .ttl {{ font-size: 15px; fill: {t["text"]}; font-weight: 600; }}
  .lbl {{ font-size: 11px; fill: {t["muted"]}; }}
  .g {{ font-size: 15px; text-anchor: middle; transform-box: fill-box; transform-origin: 50% 100%;
        opacity: 0; animation: grow .5s ease-out forwards, sway 3.2s ease-in-out infinite; }}
  .l4 {{ font-weight: 800; }} .l3 {{ font-weight: 700; }}
  @keyframes grow {{ from {{ opacity: 0; transform: scaleY(0); }} to {{ opacity: 1; transform: scaleY(1); }} }}
  @keyframes sway {{ 0%,100% {{ transform: skewX(0deg); }} 50% {{ transform: skewX(-14deg); }} }}
</style>''',
         f'<text class="ttl" x="{LEFT}" y="20">{total} contributions in the last year</text>']
    # month labels
    last_m, last_x = None, -99
    for i, wk in enumerate(weeks):
        m = dt.date.fromisoformat(wk[0][0]).month
        if m != last_m:
            if i - last_x >= 3 and not (i == 0 and len(weeks) > 1 and
                                        dt.date.fromisoformat(weeks[1][0][0]).month != m):
                name = dt.date(2000, m, 1).strftime("%b")
                o.append(f'<text class="lbl" x="{LEFT + i * CELL}" y="{TOP - 10}">{name}</text>')
                last_x = i
            last_m = m
    for r, name in ((1, "Mon"), (3, "Wed"), (5, "Fri")):
        o.append(f'<text class="lbl" x="2" y="{TOP + r * CELL + 9}">{name}</text>')
    # grass
    for i, wk in enumerate(weeks):
        for date, wd, lv, cnt in wk:
            x = LEFT + i * CELL + CELL / 2
            y = TOP + wd * CELL + 11
            delay = i * 0.03 + wd * 0.01
            o.append(f'<text class="g l{lv}" x="{x:.1f}" y="{y}" fill="{t["c"][lv]}" '
                     f'style="animation-delay:{delay:.2f}s,{delay + 0.5 + i * 0.06:.2f}s">'
                     f'<title>{escape(date)}: {cnt} contributions</title>{escape(CHARS[lv])}</text>')
    # legend
    lx = W - 10 - 5 * CELL - 70
    ly = TOP + 7 * CELL + 22
    o.append(f'<text class="lbl" x="{lx}" y="{ly}">Less</text>')
    for lv in range(5):
        o.append(f'<text class="lbl l{lv}" x="{lx + 34 + lv * CELL}" y="{ly}" '
                 f'style="font-size:15px;fill:{t["c"][lv]}">{CHARS[lv]}</text>')
    o.append(f'<text class="lbl" x="{lx + 34 + 5 * CELL + 2}" y="{ly}">More</text>')
    o.append('</svg>\n')
    return '\n'.join(o)


if __name__ == "__main__":
    if sys.argv[1] == "--demo":
        total, weeks = demo()
    else:
        total, weeks = fetch(sys.argv[1])
    out = sys.argv[2]
    os.makedirs(out, exist_ok=True)
    for theme in THEMES:
        open(f"{out}/grass-{theme}.svg", "w").write(render(total, weeks, theme))
    print(f"{total} contributions, {len(weeks)} weeks")
