#!/usr/bin/env python3
"""Builds assets/profile-light.svg and assets/profile-dark.svg.

Skills come from skills.txt. The three GitHub numbers come from the GitHub
GraphQL API when GITHUB_TOKEN is set, otherwise from data/stats.json.
Only the Python standard library is used.
"""
import base64
import datetime
import html
import json
import os
import pathlib
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent

# ---- Edit these if your details change -------------------------------------
USERNAME = "memuna-javedd"
NAME = "Memuna Javed"
EMAIL = "memuna.javedd@gmail.com"
TAGLINE = [
    ["Aspiring ML Engineer", "BE Software Engineering @ NUST'29", "Merit Scholar, 3.83/4.0 CGPA"],
    ["Would Love to Connect with Fellow Devs 💬", "Open to Internships"],
]
# -----------------------------------------------------------------------------

BLUE = "#B2D8E0"
INK = "#131315"
FONT = "font-family=\"'Segoe UI', 'Helvetica Neue', Arial, sans-serif\""
W = 1200
PAD = 48

THEMES = {
    "dark": dict(bg="#0E1316", line="#1D2A2F", tx="#EAF4F6", sub="#9FB4BA",
                 outl="#5E7C85", outtx="#C9D1D9", ring_ink="#EAF4F6", ring_op=".10"),
    "light": dict(bg="#F5FAFB", line="#DCEAEE", tx="#131315", sub="#52666C",
                  outl="#7FA9B5", outtx="#2F4A52", ring_ink="#131315", ring_op=".10"),
}


# ---------------------------------------------------------------- data -------
def read_skills():
    groups, cur = [], None
    for raw in (ROOT / "skills.txt").read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#"):
            continue
        if line.startswith("[") and line.endswith("]"):
            cur = {"name": line[1:-1].strip(), "items": []}
            groups.append(cur)
        elif line[0] in "+-" and cur is not None:
            cur["items"].append((line[1:].strip(), line[0] == "+"))
    return groups


def gql(query, token):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": query}).encode(),
        headers={"Authorization": f"bearer {token}", "Content-Type": "application/json",
                 "User-Agent": "profile-image-builder"},
    )
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if "errors" in data:
        raise RuntimeError(data["errors"])
    return data["data"]


def fetch_stats(token):
    first = gql(
        '{ user(login:"%s") { createdAt repositories(first:100, ownerAffiliations:OWNER, isFork:false) '
        '{ nodes { languages(first:10, orderBy:{field:SIZE, direction:DESC}) '
        '{ edges { size node { name } } } } } } }' % USERNAME, token)["user"]
    start = int(first["createdAt"][:4])
    now = datetime.datetime.now(datetime.timezone.utc).year
    parts = "".join(
        'y%d: contributionsCollection(from:"%d-01-01T00:00:00Z", to:"%d-12-31T23:59:59Z") '
        '{ totalCommitContributions contributionCalendar { totalContributions } } ' % (y, y, y)
        for y in range(start, now + 1))
    years = gql('{ user(login:"%s") { %s } }' % (USERNAME, parts), token)["user"]
    contributions = sum(v["contributionCalendar"]["totalContributions"] for v in years.values())
    commits = sum(v["totalCommitContributions"] for v in years.values())
    sizes = {}
    for repo in first["repositories"]["nodes"]:
        for e in repo["languages"]["edges"]:
            sizes[e["node"]["name"]] = sizes.get(e["node"]["name"], 0) + e["size"]
    total = sum(sizes.values()) or 1
    langs = sorted(((n, s * 100 / total) for n, s in sizes.items()), key=lambda x: -x[1])
    return {"contributions": contributions, "commits": commits,
            "languages": [[n, round(p, 1)] for n, p in langs]}


def get_stats():
    cache = ROOT / "data" / "stats.json"
    token = os.environ.get("GITHUB_TOKEN")
    if token:
        try:
            stats = fetch_stats(token)
            cache.write_text(json.dumps(stats), encoding="utf-8")
            return stats
        except Exception as exc:  # keep the last known numbers rather than failing
            print("Could not fetch live stats, using saved numbers:", exc)
    return json.loads(cache.read_text(encoding="utf-8"))


# ------------------------------------------------------------- drawing -------
def text_w(t, size, bold=False):
    narrow, wide = set("ilIjtf.,'|:; "), set("mwMW@")
    em = 0.0
    for c in t:
        em += 0.30 if c in narrow else 0.86 if c in wide else 0.64 if c.isupper() else 0.56
    return em * size * (1.06 if bold else 1.0)


def esc(t):
    return html.escape(t, quote=False)


def heading(y, title, c):
    """Bold left-aligned heading with a thin rule, like a GitHub h2. Returns next y."""
    s = (f'<text x="{PAD}" y="{y + 30}" font-size="28" font-weight="700" fill="{c["tx"]}" {FONT}>{esc(title)}</text>'
         f'<line x1="{PAD}" y1="{y + 48}" x2="{W - PAD}" y2="{y + 48}" stroke="{c["line"]}"/>')
    return s, y + 48 + 30


def render(theme, stats, groups):
    c = THEMES[theme]
    logo = base64.b64encode((ROOT / "assets" / "logo-original.png").read_bytes()).decode()
    body = []

    # ---- banner (0..340)
    BH = 340
    body.append(
        f'<g clip-path="url(#top)" opacity="{".6" if theme == "dark" else "1"}" fill="none" transform="rotate(-14 1010 170)">'
        f'<ellipse cx="1175" cy="178" rx="150" ry="205" stroke="{BLUE}" stroke-width="46" opacity=".55"/>'
        f'<ellipse cx="1150" cy="165" rx="150" ry="205" stroke="{c["ring_ink"]}" stroke-width="30" opacity="{c["ring_op"]}"/></g>')
    body.append(f'<rect x="0" y="{BH - 90}" width="{W}" height="90" fill="url(#fade)"/>')
    body.append(f'<rect x="64" y="52" width="236" height="236" rx="30" fill="#EAF4F6"/>')
    lw, lh = 295 * 0.62, 360 * 0.62
    body.append(f'<image x="{64 + (236 - lw) / 2:.1f}" y="{52 + (236 - lh) / 2:.1f}" width="{lw:.1f}" height="{lh:.1f}" '
                f'xlink:href="data:image/png;base64,{logo}"/>')
    body.append(f'<text x="344" y="164" font-size="64" font-weight="600" letter-spacing="-1" fill="{c["tx"]}" {FONT}>{esc(NAME)}</text>')
    body.append(f'<text x="344" y="220" font-size="30" font-weight="600" fill="{c["sub"]}" {FONT}>{esc(EMAIL)}</text>')

    # ---- about
    y = BH + 10
    h, y = heading(y, "About", c)
    body.append(h)
    y += 18
    for line in TAGLINE:
        parts = f'<tspan fill="{BLUE}" font-weight="400"> | </tspan>'.join(
            f'<tspan fill="{c["tx"]}">{esc(t)}</tspan>' for t in line)
        body.append(f'<text x="{W / 2:.0f}" y="{y + 16}" text-anchor="middle" font-size="24" font-weight="700" '
                    f'letter-spacing="-0.3" {FONT} xml:space="preserve">{parts}</text>')
        y += 44
    y += 18

    # ---- skills
    h, y = heading(y, "Skills", c)
    body.append(h)
    y += 4
    body.append(f'<rect x="{PAD}" y="{y}" width="46" height="22" rx="11" fill="{BLUE}"/>'
                f'<text x="{PAD + 56}" y="{y + 17}" font-size="15" fill="{c["sub"]}" {FONT}>Use regularly</text>'
                f'<rect x="{PAD + 200.75}" y="{y + .75}" width="44.5" height="20.5" rx="10.25" fill="none" stroke="{c["outl"]}" stroke-width="1.5"/>'
                f'<text x="{PAD + 256}" y="{y + 17}" font-size="15" fill="{c["sub"]}" {FONT}>Know, use less often</text>')
    y += 22 + 22
    X0, XMAX = 300, W - PAD
    for gi, g in enumerate(groups):
        top = y
        x = X0
        for name, regular in g["items"]:
            w = text_w(name, 16) + 34
            if x + w > XMAX:
                x, y = X0, y + 46
            if regular:
                body.append(f'<rect x="{x:.0f}" y="{y}" width="{w:.0f}" height="34" rx="17" fill="{BLUE}"/>')
            else:
                body.append(f'<rect x="{x + .75:.2f}" y="{y + .75}" width="{w - 1.5:.0f}" height="32.5" rx="16.25" '
                            f'fill="none" stroke="{c["outl"]}" stroke-width="1.5"/>')
            body.append(f'<text x="{x + w / 2:.0f}" y="{y + 23}" text-anchor="middle" font-size="16" '
                        f'fill="{INK if regular else c["outtx"]}" {FONT}>{esc(name)}</text>')
            x += w + 10
        body.append(f'<text x="{PAD}" y="{top + 23}" font-size="19" font-weight="600" fill="{c["tx"]}" {FONT}>{esc(g["name"])}</text>')
        y += 34 + 22
        if gi < len(groups) - 1:
            body.append(f'<line x1="{PAD}" y1="{y - 11}" x2="{W - PAD}" y2="{y - 11}" stroke="{c["line"]}"/>')
    y += 8

    # ---- github activity
    h, y = heading(y, "GitHub activity", c)
    body.append(h)
    y += 34
    body.append(f'<line x1="400" y1="{y}" x2="400" y2="{y + 130}" stroke="{c["line"]}"/>'
                f'<line x1="800" y1="{y}" x2="800" y2="{y + 130}" stroke="{c["line"]}"/>')

    def label(x, t):
        return (f'<text x="{x}" y="{y + 14}" text-anchor="middle" font-size="15" font-weight="600" '
                f'letter-spacing="2" fill="{c["sub"]}" {FONT}>{t}</text>')

    def big(x, n):
        return (f'<text x="{x}" y="{y + 84}" text-anchor="middle" font-size="60" font-weight="700" '
                f'letter-spacing="-1" fill="{c["tx"]}" {FONT}>{n:,}</text>')

    def note(x, t):
        return f'<text x="{x}" y="{y + 126}" text-anchor="middle" font-size="16" fill="{c["sub"]}" {FONT}>{esc(t)}</text>'

    body.append(label(200, "CONTRIBUTIONS") + big(200, stats["contributions"]) + note(200, "total"))
    body.append(label(600, "COMMITS") + big(600, stats["commits"]) + note(600, "total"))

    langs = stats["languages"][:3] or [["No code yet", 100.0]]
    top_name, top_pct = langs[0]
    body.append(label(1000, "LANGUAGES"))
    body.append(f'<text x="1000" y="{y + 74}" text-anchor="middle" font-size="28" font-weight="700" fill="{c["tx"]}" {FONT}>{esc(top_name)}</text>')
    bx, bw, by = 880, 240, y + 92
    body.append(f'<rect x="{bx}" y="{by}" width="{bw}" height="8" rx="4" fill="{c["line"]}"/>')
    shades = [BLUE, "#8FC1CE", "#6AA5B5"]
    clip_id = "lbar"
    body.append(f'<clipPath id="{clip_id}"><rect x="{bx}" y="{by}" width="{bw}" height="8" rx="4"/></clipPath><g clip-path="url(#{clip_id})">')
    cx = bx
    for (n, p), col in zip(langs, shades):
        wseg = bw * p / 100
        body.append(f'<rect x="{cx:.1f}" y="{by}" width="{wseg:.1f}" height="8" fill="{col}"/>')
        cx += wseg
    body.append("</g>")
    pct = lambda p: "<1%" if p < 1 else f"{round(p)}%"
    sub = f"{pct(top_pct)} of my code" + "".join(f" · {n} {pct(p)}" for n, p in langs[1:])
    body.append(note(1000, sub))
    y += 130 + 44

    H = y
    head = (f'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink" width="{W}" height="{H}" '
            f'viewBox="0 0 {W} {H}" role="img" aria-label="{esc(NAME)}: about, skills and GitHub activity">'
            f'<defs><clipPath id="top"><path d="M0,24 A24,24 0 0 1 24,0 H{W - 24} A24,24 0 0 1 {W},24 V{BH} H0 Z"/></clipPath>'
            f'<linearGradient id="fade" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{c["bg"]}" stop-opacity="0"/>'
            f'<stop offset="1" stop-color="{c["bg"]}" stop-opacity="1"/></linearGradient></defs>'
            f'<rect width="{W}" height="{H}" rx="24" fill="{c["bg"]}"/>')
    tail = f'<rect x=".5" y=".5" width="{W - 1}" height="{H - 1}" rx="23.5" fill="none" stroke="{c["line"]}"/></svg>'
    return head + "".join(body) + tail


def main():
    stats, groups = get_stats(), read_skills()
    for theme in THEMES:
        out = ROOT / "assets" / f"profile-{theme}.svg"
        out.write_text(render(theme, stats, groups), encoding="utf-8")
        print("wrote", out.relative_to(ROOT))


if __name__ == "__main__":
    main()
