#!/usr/bin/env python3
"""Builds three on-brand SVG cards from live GitHub data (no third-party stats service):
assets/activity-calendar.svg, assets/commit-stats.svg, assets/languages.svg
Run by .github/workflows/update-stats.yml every day."""
import os, sys, json, html, datetime as dt, urllib.request

USER = os.environ.get('GH_USER') or os.environ.get('GITHUB_REPOSITORY_OWNER') or 'memuna-javedd'
TOKEN = os.environ.get('GITHUB_TOKEN')
OUT = os.environ.get('OUT_DIR', 'assets')

INK, PALE, MID, MIST = '#101114', '#BFE3EC', '#7FB6C6', '#E8F4F8'
CHIP, CHIP_LINE = '#19262B', '#2E4852'
SERIF = "Georgia, 'Times New Roman', serif"
SANS = "'Segoe UI', 'Helvetica Neue', Arial, sans-serif"
LEVELS = [CHIP, '#2F5F70', '#4F8FA3', MID, PALE]
LEVEL_IDX = {'NONE': 0, 'FIRST_QUARTILE': 1, 'SECOND_QUARTILE': 2, 'THIRD_QUARTILE': 3, 'FOURTH_QUARTILE': 4}
esc = html.escape


def gql(query, variables):
    req = urllib.request.Request(
        'https://api.github.com/graphql',
        data=json.dumps({'query': query, 'variables': variables}).encode(),
        headers={'Authorization': f'bearer {TOKEN}', 'Content-Type': 'application/json',
                 'User-Agent': 'profile-readme-stats'})
    with urllib.request.urlopen(req, timeout=30) as r:
        data = json.load(r)
    if 'errors' in data:
        raise RuntimeError(data['errors'])
    return data['data']


def svg(w, h, body, label):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 {w} {h}" '
            f'role="img" aria-label="{esc(label)}"><title>{esc(label)}</title>'
            f'<rect x=".75" y=".75" width="{w - 1.5}" height="{h - 1.5}" rx="16" fill="{INK}" '
            f'stroke="{PALE}" stroke-opacity=".55" stroke-width="1.5"/>{body}</svg>')


def title(t):
    return f'<text x="24" y="36" font-family="{SERIF}" font-style="italic" font-size="20" fill="{PALE}">{esc(t)}</text>'


def calendar_svg(cal):
    weeks = cal['weeks']
    W, H, X0, Y0, P = 900, 216, 24, 70, 16
    body = title('Contribution activity')
    body += (f'<text x="{W - 24}" y="36" text-anchor="end" font-family="{SANS}" font-size="13" fill="{MIST}">'
             f'{cal["totalContributions"]:,} contributions in the last year</text>')
    prev = None
    for i, wk in enumerate(weeks):
        days = wk['contributionDays']
        m = days[0]['date'][5:7]
        if m != prev and i < len(weeks) - 2:
            body += (f'<text x="{X0 + i * P}" y="60" font-family="{SANS}" font-size="10" fill="{MID}">'
                     f'{dt.date(2000, int(m), 1).strftime("%b")}</text>')
            prev = m
        for d in days:
            lvl = LEVEL_IDX.get(d['contributionLevel'], 0)
            body += (f'<rect x="{X0 + i * P}" y="{Y0 + d["weekday"] * P}" width="13" height="13" rx="3" '
                     f'fill="{LEVELS[lvl]}"><title>{d["contributionCount"]} on {d["date"]}</title></rect>')
    ly = H - 24
    lx = W - 24 - 5 * 16 - 62
    body += f'<text x="{lx}" y="{ly + 10}" font-family="{SANS}" font-size="11" fill="{MID}">Less</text>'
    for k in range(5):
        body += f'<rect x="{lx + 32 + k * 16}" y="{ly}" width="13" height="13" rx="3" fill="{LEVELS[k]}"/>'
    body += f'<text x="{lx + 32 + 5 * 16 + 4}" y="{ly + 10}" font-family="{SANS}" font-size="11" fill="{MID}">More</text>'
    return svg(W, H, body, f'{cal["totalContributions"]} contributions in the last year')


def streaks(cal):
    days = sorted((d for w in cal['weeks'] for d in w['contributionDays']), key=lambda d: d['date'])
    longest = run = 0
    for d in days:
        run = run + 1 if d['contributionCount'] > 0 else 0
        longest = max(longest, run)
    cur, i = 0, len(days) - 1
    if i >= 0 and days[i]['contributionCount'] == 0:
        i -= 1  # today may not have a contribution yet
    while i >= 0 and days[i]['contributionCount'] > 0:
        cur += 1; i -= 1
    return cur, longest


def stats_svg(commits, cal):
    cur, longest = streaks(cal)
    items = [(f'{commits:,}', 'Commits, all time'), (f'{cal["totalContributions"]:,}', 'Contributions, past year'),
             (f'{cur}', 'Current streak (days)'), (f'{longest}', 'Longest streak (days)')]
    body = title('Commit activity')
    body += f'<rect x="24" y="130" width="392" height="1" fill="{CHIP_LINE}"/>'
    for n, (num, lab) in enumerate(items):
        x, y = 24 + (n % 2) * 208, 90 + (n // 2) * 84
        body += (f'<text x="{x}" y="{y}" font-family="{SERIF}" font-size="40" fill="{PALE}">{num}</text>'
                 f'<text x="{x}" y="{y + 22}" font-family="{SANS}" font-size="13" fill="{MIST}">{esc(lab)}</text>')
    return svg(440, 216, body, f'{commits} commits all time, {cur} day current streak, {longest} day longest streak')


def languages_svg(langs):
    total = sum(s for s, _ in langs.values())
    body = title('Language distribution')
    if not total:
        body += f'<text x="24" y="100" font-family="{SANS}" font-size="13" fill="{MIST}">No code in public repositories yet.</text>'
        return svg(440, 216, body, 'No language data yet')
    ranked = sorted(langs.items(), key=lambda kv: -kv[1][0])
    top = ranked[:5]
    rest = sum(s for _, (s, _) in ranked[5:])
    rows = [(n, s, c) for n, (s, c) in top] + ([('Other', rest, '#4A5D64')] if rest else [])
    body += '<defs><clipPath id="bar"><rect x="24" y="62" width="392" height="12" rx="6"/></clipPath></defs><g clip-path="url(#bar)">'
    x = 24.0
    for n, s, c in rows:
        w = 392 * s / total
        body += f'<rect x="{x:.2f}" y="62" width="{w + 0.5:.2f}" height="12" fill="{c or MID}"/>'
        x += w
    body += '</g>'
    for k, (n, s, c) in enumerate(rows):
        cx, cy = 24 + (k % 2) * 208, 112 + (k // 2) * 30
        body += (f'<circle cx="{cx + 5}" cy="{cy - 4}" r="5" fill="{c or MID}"/>'
                 f'<text x="{cx + 18}" y="{cy}" font-family="{SANS}" font-size="13" fill="{MIST}">{esc(n)}</text>'
                 f'<text x="{cx + 188}" y="{cy}" text-anchor="end" font-family="{SANS}" font-size="13" fill="{MID}">{100 * s / total:.1f}%</text>')
    return svg(440, 216, body, 'Language distribution: ' + ', '.join(f'{n} {100 * s / total:.1f}%' for n, s, _ in rows))


def placeholder(t, w, h):
    body = title(t) + (f'<text x="24" y="{h // 2 + 8}" font-family="{SANS}" font-size="13" fill="{MIST}">'
                       f'Fills in automatically after the first daily update.</text>')
    return svg(w, h, body, t)


def write(name, s):
    os.makedirs(OUT, exist_ok=True)
    with open(f'{OUT}/{name}', 'w', encoding='utf-8') as f:
        f.write(s)


Q_MAIN = '''query($login:String!){ user(login:$login){ createdAt
 contributionsCollection{ contributionCalendar{ totalContributions
  weeks{ contributionDays{ contributionCount contributionLevel date weekday } } } }
 repositories(first:100, ownerAffiliations:OWNER, isFork:false, privacy:PUBLIC){ nodes{
  languages(first:10, orderBy:{field:SIZE, direction:DESC}){ edges{ size node{ name color } } } } } } }'''
Q_YEAR = '''query($login:String!,$from:DateTime!,$to:DateTime!){ user(login:$login){
 contributionsCollection(from:$from, to:$to){ totalCommitContributions } } }'''


def main():
    if '--placeholder' in sys.argv:
        write('activity-calendar.svg', placeholder('Contribution activity', 900, 216))
        write('commit-stats.svg', placeholder('Commit activity', 440, 216))
        write('languages.svg', placeholder('Language distribution', 440, 216))
        return
    if not TOKEN:
        sys.exit('GITHUB_TOKEN is not set')
    u = gql(Q_MAIN, {'login': USER})['user']
    cal = u['contributionsCollection']['contributionCalendar']
    now = dt.datetime.now(dt.timezone.utc)
    commits = 0
    for y in range(int(u['createdAt'][:4]), now.year + 1):
        to = min(now, dt.datetime(y, 12, 31, 23, 59, 59, tzinfo=dt.timezone.utc))
        d = gql(Q_YEAR, {'login': USER, 'from': f'{y}-01-01T00:00:00Z', 'to': to.strftime('%Y-%m-%dT%H:%M:%SZ')})
        commits += d['user']['contributionsCollection']['totalCommitContributions']
    langs = {}
    for repo in u['repositories']['nodes']:
        for e in repo['languages']['edges']:
            n = e['node']['name']
            s, c = langs.get(n, (0, e['node']['color']))
            langs[n] = (s + e['size'], c)
    write('activity-calendar.svg', calendar_svg(cal))
    write('commit-stats.svg', stats_svg(commits, cal))
    write('languages.svg', languages_svg(langs))
    print(f'updated for {USER}: {commits} commits, {cal["totalContributions"]} contributions, {len(langs)} languages')


if __name__ == '__main__':
    main()
