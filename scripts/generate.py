"""Generuje grafiki profilu (baner i aktywność) w wersjach EN/PL oraz jasnej/ciemnej.

Użycie: GITHUB_TOKEN=... python3 scripts/generate.py
Tylko biblioteka standardowa. Dane: GitHub GraphQL API.
"""
import base64
import json
import os
import random
import urllib.request
from collections import Counter
from datetime import date
from pathlib import Path

LOGIN = "Dawe1600"
ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets"
W = 840

THEMES = {
    "light": dict(bg="#EAF3F5", wall="#BFD7DE", win="#F7FBFC", line="#B4CDD6", ink="#0E2A3D", dim="#4A6878",
                  accent="#00796B", pulse="#D97706", langs=["#00796B", "#1F4E7A", "#D97706", "#6B9FB8", "#A9BEC8"]),
    "dark": dict(bg="#0F2230", wall="#132B3A", win="#0B1820", line="#2F5266", ink="#EAF6F7", dim="#9DB9C6",
                 accent="#2DD4BF", pulse="#FBBF24", langs=["#2DD4BF", "#5B9BD5", "#FBBF24", "#8FB8C9", "#4E6B7A"]),
}
TEXT = {
    "en": dict(role="Full-stack & automation developer", done="done, go get a coffee",
               total="{n} contributions in the last 12 months", peak="best week: {n}",
               langs="Languages in public repos", other="Other", sep=",",
               months="Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()),
    "pl": dict(role="Full-stack i automatyzacje", done="gotowe, idź na kawę",
               total="Aktywność z 12 miesięcy: {n}", peak="najlepszy tydzień: {n}",
               langs="Języki w publicznych repo", other="Inne", sep="\u00a0",
               months="sty lut mar kwi maj cze lip sie wrz paź lis gru".split()),
}

QUERY = """query($login:String!){user(login:$login){
  contributionsCollection{contributionCalendar{totalContributions
    weeks{contributionDays{date contributionCount}}}}
  repositories(first:100,ownerAffiliations:OWNER,privacy:PUBLIC,isFork:false){
    nodes{languages(first:20){edges{size node{name}}}}}}}"""


def fetch():
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": QUERY, "variables": {"login": LOGIN}}).encode(),
        headers={"Authorization": f"Bearer {os.environ['GITHUB_TOKEN']}", "User-Agent": "profile-readme"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        body = json.load(r)
    if body.get("errors"):
        raise SystemExit(f"GraphQL: {body['errors']}")
    return body["data"]["user"]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;")


def font(name, file):
    data = base64.b64encode((ROOT / "scripts/fonts" / file).read_bytes()).decode()
    return f"@font-face{{font-family:{name};src:url(data:font/woff2;base64,{data}) format('woff2')}}"


def svg(height, title, css, body, t):
    return f"""<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {height}" width="{W}" height="{height}" role="img" aria-label="{esc(title)}">
<style>
{font("D", "display.woff2")}
{font("M", "mono.woff2")}
.d{{font-family:D,system-ui,sans-serif;font-weight:700}}
.m{{font-family:M,ui-monospace,monospace;font-weight:500}}
{css}
@media (prefers-reduced-motion:reduce){{*{{animation:none!important}}}}
</style>
<rect width="{W}" height="{height}" rx="14" fill="{t['bg']}"/>
{body}
</svg>
"""


def banner(t, x):
    """Pulpit z kafelkami: nazwisko, terminal z paskiem postępu i pulsujące słupki."""
    css = """
.fill{transform-origin:466px 0;animation:fill 7s ease-in-out infinite}
@keyframes fill{0%,8%{transform:scaleX(0)}55%,92%{transform:scaleX(1)}100%{transform:scaleX(1);opacity:0}}
.ok{animation:ok 7s infinite}
@keyframes ok{0%,55%{opacity:0}58%,95%{opacity:1}100%{opacity:0}}
.eq{transform-box:fill-box;transform-origin:bottom;animation:eq 1.4s ease-in-out infinite alternate}
@keyframes eq{from{transform:scaleY(.2)}}
.cur{animation:cur 1.1s steps(1) infinite}
@keyframes cur{50%{opacity:0}}"""

    def text(tx, ty, s, size, fill, cls="m", extra=""):
        return f'<text x="{tx}" y="{ty}" class="{cls}" font-size="{size}" fill="{fill}" {extra}>{esc(str(s))}</text>'

    def rect(rx, ry, w, h, fill, r, extra=""):
        return f'<rect x="{rx}" y="{ry}" width="{w}" height="{h}" rx="{r}" fill="{fill}" {extra}/>'

    active = f'stroke="{t["accent"]}" stroke-width="2.5"'
    idle = f'stroke="{t["line"]}" stroke-width="2"'
    b = [rect(0, 0, W, 300, t["wall"], 14), rect(12, 12, 816, 30, t["win"], 7)]
    b += [text(30 + i * 26, 33, i + 1, 15, t["dim"] if i else t["pulse"]) for i in range(4)]
    b += [text(812, 33, f"github.com/{LOGIN}", 15, t["dim"], extra='text-anchor="end"'),
          rect(12, 52, 422, 236, t["win"], 9, active),
          text(34, 140, "Dawid", 72, t["ink"], "d", 'letter-spacing="-2"'),
          text(34, 208, "Braun", 72, t["ink"], "d", 'letter-spacing="-2"'),
          rect(244, 156, 26, 52, t["pulse"], 2, 'class="cur"'),
          text(36, 256, x["role"], 19, t["dim"]),
          rect(444, 52, 384, 134, t["win"], 9, idle),
          text(466, 88, "$ automate manual-work", 18, t["ink"]),
          rect(466, 108, 340, 16, t["line"], 4),
          rect(466, 108, 340, 16, t["accent"], 4, 'class="fill"'),
          f'<g class="ok">{text(466, 160, x["done"], 18, t["accent"])}</g>',
          rect(444, 196, 384, 92, t["win"], 9, idle)]
    rng = random.Random(4)
    for i in range(24):
        bh = rng.randint(18, 64)
        b.append(rect(f"{464 + i * 14.4:.1f}", 276 - bh, 10, bh, t["accent"] if i % 6 else t["pulse"], 2,
                      f'class="eq" style="animation-delay:-{rng.random() * 3:.2f}s"'))
    return svg(300, f"Dawid Braun: {x['role']}", css, "\n".join(b), t)


def activity(t, x, user):
    cal = user["contributionsCollection"]["contributionCalendar"]
    weeks = [(w["contributionDays"][0]["date"], sum(d["contributionCount"] for d in w["contributionDays"]))
             for w in cal["weeks"]]
    num = lambda n: f"{n:,}".replace(",", x["sep"])
    h, left, right, base, top = 340, 36, W - 36, 212, 92
    step = (right - left) / len(weeks)
    peak = max(max(n for _, n in weeks), 1)
    css = """
.bar{transform-box:fill-box;transform-origin:bottom;animation:grow .7s cubic-bezier(.2,.8,.2,1) backwards}
@keyframes grow{from{transform:scaleY(0)}}"""
    title = x["total"].format(n=num(cal["totalContributions"]))
    b = [f'<text x="{left}" y="50" class="d" font-size="27" letter-spacing="-.5" fill="{t["ink"]}">{esc(title)}</text>',
         f'<path d="M{left} {base + 1}H{right}" stroke="{t["line"]}" stroke-width="2"/>']
    best = max(range(len(weeks)), key=lambda i: weeks[i][1])
    month, last_x = None, -99
    for i, (day, n) in enumerate(weeks):
        px = left + i * step
        if n:
            bh = max(3, n / peak * (base - top))
            b.append(f'<rect class="bar" style="animation-delay:{i * .02:.2f}s" x="{px + 1.5:.1f}" y="{base - bh:.1f}" '
                     f'width="{step - 3:.1f}" height="{bh:.1f}" rx="2" fill="{t["pulse"] if i == best else t["accent"]}"/>')
        m = date.fromisoformat(day).month
        if m != month:
            if i and px - last_x > 45 and px < right - 30:
                b.append(f'<text x="{px:.1f}" y="{base + 23}" class="m" font-size="15" fill="{t["dim"]}">{x["months"][m - 1]}</text>')
                last_x = px
            month = m
    bx = left + (best + .5) * step
    anchor = "end" if bx > W * .75 else "start" if bx < W * .25 else "middle"
    ax = min(bx + step / 2, right) if anchor == "end" else bx
    b.append(f'<text x="{ax:.1f}" y="{top - 9}" text-anchor="{anchor}" class="m" font-size="15" fill="{t["pulse"]}">{x["peak"].format(n=num(weeks[best][1]))}</text>')

    langs = Counter()
    for r in user["repositories"]["nodes"]:
        for e in r["languages"]["edges"]:
            langs[e["node"]["name"]] += e["size"]
    total = sum(langs.values()) or 1
    parts = langs.most_common(4)
    rest = total - sum(n for _, n in parts)
    if langs and rest:
        parts.append((x["other"], rest))
    b.append(f'<text x="{left}" y="272" class="m" font-size="15" fill="{t["dim"]}">{esc(x["langs"])}</text>')
    b.append(f'<clipPath id="c"><rect x="{left}" y="284" width="{right - left}" height="12" rx="6"/></clipPath><g clip-path="url(#c)">')
    px = left
    for (_, n), c in zip(parts, t["langs"]):
        w = n / total * (right - left)
        b.append(f'<rect x="{px:.1f}" y="284" width="{w + .5:.1f}" height="12" fill="{c}"/>')
        px += w
    b.append("</g>")
    px = left
    for (name, n), c in zip(parts, t["langs"]):
        pct = n / total * 100
        label = f"{name} {pct:.0f}%" if pct >= 1 else f"{name} <1%"
        b.append(f'<circle cx="{px + 5}" cy="315" r="5" fill="{c}"/>'
                 f'<text x="{px + 16}" y="320" class="m" font-size="15" fill="{t["ink"]}">{esc(label)}</text>')
        px += 16 + len(label) * 9 + 22
    return svg(h, title, css, "\n".join(b), t)


def main():
    user = fetch()
    OUT.mkdir(exist_ok=True)
    for lang, x in TEXT.items():
        for theme, t in THEMES.items():
            (OUT / f"banner-{lang}-{theme}.svg").write_text(banner(t, x), encoding="utf-8")
            (OUT / f"activity-{lang}-{theme}.svg").write_text(activity(t, x, user), encoding="utf-8")


if __name__ == "__main__":
    main()
