"""Parse LNP Serie A2 box scores + play-by-play into games.json.
Usage: python3 -I parse_a2.py <games_dir> <teams_dir> <out.json>"""
import sys, re, json, os, html, glob

GD, TD, OUT = sys.argv[1], sys.argv[2], sys.argv[3]
BOXK = ['pts', 'min', 'pfc', 'pfs', 'fg2m', 'fg2a', 'fg2p', 'fg3m', 'fg3a', 'fg3p', 'ftm', 'fta', 'ftp',
        'oreb', 'dreb', 'reb', 'blk', 'blka', 'tov', 'stl', 'ast', 'val', 'oer']


def clean(s):
    return re.sub(r'<script.*?</script>|<style.*?</style>', '', s, flags=re.S)


def txt(s):
    return html.unescape(re.sub(r'<[^>]+>', '', s)).strip()


def num(v):
    v = v.strip().replace(',', '.')
    if not v:
        return 0
    if ':' in v:
        m, s = v.split(':')[:2]
        return round(int(m) + int(s) / 60, 2)
    try:
        return float(v) if '.' in v else int(v)
    except ValueError:
        return 0


def parse_box(s):
    s = clean(s)
    date = re.search(r'match-date-value">([^<]+)<', s).group(1).strip()
    teams = re.findall(r'class="team-name">\s*<a href="/serie-a2/([^"]+)">([^<]+)</a>', s)
    home, away = teams[0], teams[1]
    sc = re.findall(r'<span class="score[^"]*">(\d+)</span>', s)
    if len(sc) < 2:
        return None
    hs, as_ = int(sc[0]), int(sc[1])
    per = re.search(r'match-result-periods">(.*?)</table>', s, re.S)
    quarters = []
    if per:
        for a, b in re.findall(r'<tr>\s*<td>(\d+)</td>\s*<td>(\d+)</td>\s*</tr>', per.group(1)):
            quarters.append([int(a), int(b)])
    # column 1 should sum to home score; swap if not
    if quarters and sum(q[0] for q in quarters) != hs and sum(q[1] for q in quarters) == hs:
        quarters = [[b, a] for a, b in quarters]
    wrap = s[s.find('boxscore-ajax-wrapper'):]
    lefts = re.findall(r'class="table-left">(.*?)</table>', wrap, re.S)
    rights = re.findall(r'class="table-right">(.*?)</table>', wrap, re.S)
    sides = []
    for L, R in zip(lefts[:2], rights[:2]):
        lrows = re.findall(r'<tr class="(?:odd|even)">(.*?)</tr>', L, re.S)
        rrows = re.findall(r'<tr class="(?:odd|even)">(.*?)</tr>', R, re.S)
        players, team_row, tot = [], None, None
        for lr, rr in zip(lrows, rrows):
            tds = re.findall(r'<td[^>]*>(.*?)</td>', lr, re.S)
            vals = [txt(x) for x in re.findall(r'<td[^>]*>(.*?)</td>', rr, re.S)]
            st = dict(zip(BOXK, [num(v) for v in vals]))
            pid = re.search(r'/giocatore/wp/(A\d+)', lr)
            if pid:
                players.append({'id': pid.group(1), 'name': txt(tds[2]), 'num': txt(tds[0]), 'start': txt(tds[1]) == '*', **st})
            elif txt(tds[2]) == 'Squadra':
                team_row = st
            elif txt(tds[2]) == 'Totali':
                tot = st
        sides.append({'players': players, 'team': team_row, 'tot': tot})
    return {'date': date, 'home': home[0], 'away': away[0], 'homeName': home[1], 'awayName': away[1],
            'hs': hs, 'as': as_, 'quarters': quarters, 'box': sides}


def parse_pbp(s):
    s = clean(s)
    ev = []
    for p, row in re.findall(r'<tr data-period="(\d+)"[^>]*>(.*?)</tr>', s, re.S):
        tds = re.findall(r'<td>(.*?)</td>', row, re.S)
        if len(tds) < 5:
            continue
        t = txt(tds[0])
        for side, cell in ((0, tds[1]), (1, tds[4])):
            if not txt(cell):
                continue
            pid = re.search(r'/giocatore/wp/(A\d+)', cell)
            act = txt(cell)
            act = act.split(',', 1)[1].strip() if pid and ',' in act else act
            ev.append([int(p), t, side, pid.group(1) if pid else None, act, txt(tds[2])])
    return ev


games = []
for f in sorted(glob.glob(os.path.join(GD, 'ita2_*.html'))):
    if f.endswith('_pbp.html'):
        continue
    gid = os.path.basename(f)[:-5]
    b = parse_box(open(f, encoding='utf-8').read())
    if not b or not b['box'] or not b['box'][0]['players']:
        continue
    pf = os.path.join(GD, gid + '_pbp.html')
    b['pbp'] = parse_pbp(open(pf, encoding='utf-8').read()) if os.path.exists(pf) else []
    b['id'] = gid
    games.append(b)

rosters = {}
for f in glob.glob(os.path.join(TD, '*.html')):
    s = clean(open(f, encoding='utf-8').read())
    slug = os.path.basename(f)[:-5]
    rosters[slug] = s  # keep raw for later inspection
print('games', len(games), 'with pbp', sum(1 for g in games if g['pbp']))
json.dump(games, open(OUT, 'w'), ensure_ascii=False)
