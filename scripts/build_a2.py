"""Build app JSON for Serie A2 from games.json (parse_a2.py) + team pages.
Usage: python3 -I build_a2.py <games.json> <teams_dir> <outdir> <lineups_module_dir>"""
import sys, json, os, re, glob, html, unicodedata
from collections import defaultdict

GJ, TD, OUT, LMOD = sys.argv[1:5]
sys.path.insert(0, LMOD)
from lineups import track, secs
from moments import analyze, season_summary
from detail import sources

G = json.load(open(GJ))
from urllib.parse import unquote


def slugify(x):
    x = unicodedata.normalize('NFKD', unquote(x)).encode('ascii', 'ignore').decode().lower()
    return re.sub(r'[^a-z0-9-]+', '-', x).strip('-')


def nice(n):
    return ' '.join(w[:1].upper() + w[1:] if "'" not in w else "'".join(p[:1].upper() + p[1:] for p in w.split("'")) for w in html.unescape(n).split())


for g in G:
    g['home'], g['away'] = slugify(g['home']), slugify(g['away'])
    for b in g['box']:
        for pl in b['players']:
            pl['name'] = nice(pl['name'])
os.makedirs(os.path.join(OUT, 'teams'), exist_ok=True)

MADE2 = {'Tiro realizzato da 2 punti da fuori area', 'Schiacciata'}
MISS2 = {'Tiro sbagliato da fuori area', "Tiro sbagliato dall'area"}
MADE3, MISS3 = 'Tiro realizzato da 3 punti', 'Tiro sbagliato da 3 punti'
FTM, FTX = 'Tiro libero segnato', 'Tiro libero sbagliato'
OREB = {'Rimbalzo offensivo', 'Rimbalzo offensivo di squadra'}
DREB = {'Rimbalzo difensivo', 'Rimbalzo difensivo di squadra'}
TOV = {'Palla persa', 'Palla persa di squadra', 'Turnover (24 sec)'}


def norm(s):
    s = unicodedata.normalize('NFKD', html.unescape(s)).encode('ascii', 'ignore').decode().lower()
    return frozenset(re.findall(r'[a-z]+', s))


# ---------- rosters ----------
roster = {}  # slug -> list of dict
calendars, staff, arena = {}, {}, {}
names = {}
for f in glob.glob(os.path.join(TD, '*.html')):
    slug = slugify(os.path.basename(f)[:-5])
    s = open(f, encoding='utf-8').read()
    m = re.search(r'id="roster-wrapper"(.*?)</table>', s, re.S)
    rows = []
    if m:
        for tr in re.findall(r'<tr class="[^"]*">(.*?)</tr>', m.group(1), re.S):
            tds = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
            if len(tds) >= 6:
                yr = re.search(r'(\d{4})', tds[3])
                rows.append({'num': tds[0], 'name': tds[1], 'role': tds[2], 'year': int(yr.group(1)) if yr else None,
                             'h': int(tds[4]) if tds[4].isdigit() else None, 'nat': tds[6] if len(tds) > 6 else ''})
    roster[slug] = rows
    cal = []
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        if len(c) >= 5 and re.match(r'\d\d/\d\d/\d{4}', c[0]):
            d, hm = c[0].split(' ')[0], (c[0].split(' ') + [''])[1]
            dd, mm, yy = d.split('/')
            sc = re.match(r'(\d+)\s*-\s*(\d+)', c[3])
            res = [int(sc.group(1)), int(sc.group(2))] if sc and (sc.group(1), sc.group(2)) != ('0', '0') else None
            cal.append({'date': yy + mm + dd, 'time': hm, 'homeName': c[1], 'awayName': c[2], 'res': res, 'venue': c[4]})
    calendars[slug] = cal
    st = {}
    for tr in re.findall(r'<tr[^>]*>(.*?)</tr>', s, re.S):
        c = [html.unescape(re.sub(r'<[^>]+>', '', x)).strip() for x in re.findall(r'<td[^>]*>(.*?)</td>', tr, re.S)]
        if len(c) == 2 and c[0] in ('Allenatore', 'Vice Allenatore'):
            st.setdefault(c[0], c[1])
    staff[slug] = st
    pv = re.search(r'Palasport:\s*</[^>]+>\s*<[^>]+>([^<]+)<', s)
    arena[slug] = html.unescape(pv.group(1)).strip() if pv else ''
    t = re.search(r'<h1 class="page-header">([^<]+)</h1>', s)
    names[slug] = html.unescape(t.group(1)).strip() if t else slug

SHORT = {}
for slug, n in names.items():
    w = [x for x in re.findall(r'[A-Za-zÀ-ÿ\']+', n)]
    SHORT[slug] = n


# ---------- per-game processing ----------
season = defaultdict(lambda: defaultdict(float))       # (pid, team) -> totals
oncourt = defaultdict(lambda: defaultdict(float))      # (pid, team) -> team totals while on court
lineups = defaultdict(lambda: defaultdict(float))      # (team, ids) -> stats
pinfo = {}
jersey = {}
team_games = defaultdict(list)
KEYS = ['pts', 'fg2m', 'fg2a', 'fg3m', 'fg3a', 'ftm', 'fta', 'oreb', 'dreb', 'ast', 'stl', 'blk', 'tov', 'pfc', 'pfs', 'val']


def pct(a, b):
    return round(a / b, 4) if b else None


def poss(b):
    return b['fg2a'] + b['fg3a'] - b['oreb'] + b['tov'] + 0.44 * b['fta']


def possc(d, side):
    return d[side + '_fga'] - d[side + '_oreb'] + d[side + '_tov'] + 0.44 * d[side + '_fta']


def date_key(d):
    dd, mm, rest = d.split('/')
    yy = rest[:4]
    return f'{yy}{mm}{dd}'


for g in sorted(G, key=lambda x: (date_key(x['date']), x['id'])):
    teams = (g['home'], g['away'])
    for slug, nm in ((g['home'], g['homeName']), (g['away'], g['awayName'])):
        names.setdefault(slug, nm)
    seq, forced = track(g)
    mom = analyze(g, seq)
    src = sources(g)
    glu = [defaultdict(lambda: defaultdict(float)), defaultdict(lambda: defaultdict(float))]  # quintetti della partita
    on = [set(pl['id'] for pl in g['box'][i]['players'] if pl['start']) for i in (0, 1)]
    pm = defaultdict(int)
    last = 0
    flow = [[0, 0]]
    prev_score = (0, 0)

    def credit(side, key, val=1.0):
        o = 1 - side
        for pid in on[side]:
            oncourt[(pid, teams[side])]['for_' + key] += val
        for pid in on[o]:
            oncourt[(pid, teams[o])]['opp_' + key] += val
        if len(on[side]) == 5:
            lineups[(teams[side], tuple(sorted(on[side])))]['for_' + key] += val
            glu[side][tuple(sorted(on[side]))]['for_' + key] += val
        if len(on[o]) == 5:
            lineups[(teams[o], tuple(sorted(on[o])))]['opp_' + key] += val
            glu[o][tuple(sorted(on[o]))]['opp_' + key] += val

    for (p, t, side, pid, act, sc), (now, a, b) in zip(g['pbp'], seq):
        dt = now - last
        if dt > 0:
            for i in (0, 1):
                for x in on[i]:
                    oncourt[(x, teams[i])]['sec'] += dt
                if len(on[i]) == 5:
                    lineups[(teams[i], tuple(sorted(on[i])))]['sec'] += dt
                    glu[i][tuple(sorted(on[i]))]['sec'] += dt
            last = now
        # stat events use the lineup BEFORE a substitution on this row
        pts = 0
        if act in MADE2:
            credit(side, 'fga'); credit(side, 'fgm'); pts = 2
        elif act in MISS2:
            credit(side, 'fga')
        elif act == MADE3:
            credit(side, 'fga'); credit(side, 'fgm'); credit(side, 'fg3a'); pts = 3
        elif act == MISS3:
            credit(side, 'fga'); credit(side, 'fg3a')
        elif act == FTM:
            credit(side, 'fta'); pts = 1
        elif act == FTX:
            credit(side, 'fta')
        elif act in OREB:
            credit(side, 'oreb')
        elif act in DREB:
            credit(side, 'dreb')
        elif act in TOV:
            credit(side, 'tov')
        if pts:
            credit(side, 'pts', pts)
            for x in on[side]:
                pm[x] += pts
            for x in on[1 - side]:
                pm[x] -= pts
        m = re.match(r'(\d+)-(\d+)', sc or '')
        if m:
            cur = (int(m.group(1)), int(m.group(2)))
            if cur != prev_score:
                flow.append([now, cur[0] - cur[1]])
                prev_score = cur
        on = [set(a), set(b)]
    end = max(2400, last)
    for i in (0, 1):
        for x in on[i]:
            oncourt[(x, teams[i])]['sec'] += end - last
        if len(on[i]) == 5:
            lineups[(teams[i], tuple(sorted(on[i])))]['sec'] += end - last
            glu[i][tuple(sorted(on[i]))]['sec'] += end - last

    for i in (0, 1):
        team, opp = teams[i], teams[1 - i]
        box = g['box'][i]
        plist = []
        for pl in box['players']:
            pinfo[pl['id']] = pl['name']
            if pl.get('num'):
                jersey[(pl['id'], team)] = pl['num']
            if pl['min'] <= 0 and pl['pts'] == 0:
                continue
            s = season[(pl['id'], team)]
            for k in KEYS:
                s[k] += pl[k]
            s['min'] += pl['min']
            s['gp'] += 1
            s['gs'] += pl['start']
            s['pm'] += pm[pl['id']]
            plist.append([pl['id'], pl['min'], pl['pts'], pl['fg2m'], pl['fg2a'], pl['fg3m'], pl['fg3a'], pl['ftm'], pl['fta'],
                          pl['oreb'], pl['dreb'], pl['ast'], pl['stl'], pl['blk'], pl['tov'], pl['pfc'], pl['val'], pm[pl['id']], int(pl['start'])])
        plist.sort(key=lambda r: (-r[18], -r[1]))
        tb = {k: box['tot'][k] for k in KEYS}
        ob = {k: g['box'][1 - i]['tot'][k] for k in KEYS}
        q = [[qq[i], qq[1 - i]] for qq in g['quarters']]
        team_games[team].append({'id': g['id'], 'date': date_key(g['date']), 'opp': opp, 'home': i == 0,
                                 'pts': g['hs'] if i == 0 else g['as'], 'oppPts': g['as'] if i == 0 else g['hs'],
                                 'q': q, 'box': tb, 'oppBox': ob, 'players': plist,
                                 'flow': flow if i == 0 else [[a_, -b_] for a_, b_ in flow],
                                 'moments': mom[i], 'src': src[i], 'oppSrc': src[1 - i],
                                 'units': sorted(([list(ids), round(d['sec'] / 60, 1), int(d['for_pts']), int(d['opp_pts']),
                                                   round(possc(d, 'for'), 1), round(possc(d, 'opp'), 1)]
                                                  for ids, d in glu[i].items() if d['sec'] >= 30), key=lambda u: -u[1])})


# ---------- teams ----------
teams_out = []
for team, gl in team_games.items():
    T, O = defaultdict(float), defaultdict(float)
    w = 0
    for g in gl:
        w += g['pts'] > g['oppPts']
        for k in KEYS:
            T[k] += g['box'][k]; O[k] += g['oppBox'][k]
    pf, pa = poss(T), poss(O)
    ps = (pf + pa) / 2
    n = len(gl)
    fga, ofga = T['fg2a'] + T['fg3a'], O['fg2a'] + O['fg3a']
    teams_out.append({
        'slug': team, 'name': names.get(team, team), 'gp': n, 'w': int(w), 'l': n - int(w),
        'pts': round(T['pts'] / n, 1), 'oppPts': round(O['pts'] / n, 1),
        'ortg': round(100 * T['pts'] / ps, 1), 'drtg': round(100 * O['pts'] / ps, 1), 'pace': round(ps / n, 1),
        'efg': pct(T['fg2m'] + 1.5 * T['fg3m'], fga), 'tovPct': pct(T['tov'], pf),
        'orebPct': pct(T['oreb'], T['oreb'] + O['dreb']), 'ftr': pct(T['fta'], fga),
        'oppEfg': pct(O['fg2m'] + 1.5 * O['fg3m'], ofga), 'oppTovPct': pct(O['tov'], pa),
        'drebPct': pct(T['dreb'], T['dreb'] + O['oreb']), 'oppFtr': pct(O['fta'], ofga),
        'fg2p': pct(T['fg2m'], T['fg2a']), 'fg3p': pct(T['fg3m'], T['fg3a']), 'ftp': pct(T['ftm'], T['fta']),
        'tpar': pct(T['fg3a'], fga), 'astRate': pct(T['ast'], T['fg2m'] + T['fg3m']),
        'oppFg2p': pct(O['fg2m'], O['fg2a']), 'oppFg3p': pct(O['fg3m'], O['fg3a']), 'oppTpar': pct(O['fg3a'], ofga),
        'stl': round(T['stl'] / n, 1), 'blk': round(T['blk'] / n, 1),
        'last5': [g['pts'] > g['oppPts'] for g in sorted(gl, key=lambda g: (g['date'], g['id']))[-5:]],
        **season_summary(gl),
    })
teams_out.sort(key=lambda t: (-t['w'], -(t['ortg'] - t['drtg'])))

# ---------- players ----------
rindex = {}
for slug, rows in roster.items():
    for r in rows:
        rindex[(slug, norm(r['name']))] = r

players = []
for (pid, team), s in season.items():
    if s['min'] < 10:
        continue
    oc = oncourt[(pid, team)]
    fga = s['fg2a'] + s['fg3a']
    use = fga + 0.44 * s['fta'] + s['tov']
    use_den = oc['for_fga'] + 0.44 * oc['for_fta'] + oc['for_tov']
    pf_, pa_ = possc(oc, 'for'), possc(oc, 'opp')
    pp = (pf_ + pa_) / 2
    r = rindex.get((team, norm(pinfo[pid]))) or {}
    gp = int(s['gp'])
    players.append({
        'id': pid, 'name': pinfo[pid], 'team': team, 'role': r.get('role'), 'h': r.get('h'), 'year': r.get('year'),
        'num': r.get('num') or jersey.get((pid, team)), 'nat': r.get('nat'),
        'gp': gp, 'gs': int(s['gs']), 'min': round(s['min'], 1), 'mpg': round(s['min'] / gp, 1),
        **{k: int(s[k]) for k in KEYS}, 'pm': int(s['pm']),
        'ts': pct(s['pts'], 2 * (fga + 0.44 * s['fta'])), 'efg': pct(s['fg2m'] + 1.5 * s['fg3m'], fga),
        'usg': pct(use, use_den), 'astPct': pct(s['ast'], oc['for_fgm'] - s['fg2m'] - s['fg3m']),
        'orebPct': pct(s['oreb'], oc['for_oreb'] + oc['opp_dreb']), 'drebPct': pct(s['dreb'], oc['for_dreb'] + oc['opp_oreb']),
        'tovPct': pct(s['tov'], use), 'stlPct': pct(s['stl'], pa_), 'blkPct': pct(s['blk'], oc['opp_fga'] - oc['opp_fg3a']),
        'tpar': pct(s['fg3a'], fga), 'ftr': pct(s['fta'], fga),
        'onOrtg': round(100 * oc['for_pts'] / pp, 1) if pp > 40 else None,
        'onDrtg': round(100 * oc['opp_pts'] / pp, 1) if pp > 40 else None,
        'onMin': round(oc['sec'] / 60, 1),
    })
players.sort(key=lambda p: -p['min'])

# ---------- team files ----------
for team, gl in team_games.items():
    lus = []
    for (tt, ids), d in lineups.items():
        if tt != team or d['sec'] < 120:
            continue
        lus.append({'ids': list(ids), 'min': round(d['sec'] / 60, 1), 'ptsFor': int(d['for_pts']), 'ptsAg': int(d['opp_pts']),
                    'possFor': round(possc(d, 'for'), 1), 'possAg': round(possc(d, 'opp'), 1)})
    lus.sort(key=lambda x: -x['min'])
    ros = [{**r} for r in roster.get(team, [])]
    n2s = {v: k for k, v in names.items()}
    cal = [{**c, 'home': n2s.get(c['homeName'], slugify(c['homeName'])), 'away': n2s.get(c['awayName'], slugify(c['awayName']))} for c in calendars.get(team, [])]
    # la pagina squadra LNP a volte mostra ancora 0-0 quando tabellino e cronaca sono già pubblicati:
    # il risultato si prende dalla partita scaricata
    for c in cal:
        if c['res'] is None:
            g = next((x for x in gl if x['date'] == c['date'] and x['opp'] in (c['home'], c['away'])), None)
            if g:
                c['res'] = [g['pts'], g['oppPts']] if c['home'] == team else [g['oppPts'], g['pts']]
    json.dump({'slug': team, 'name': names.get(team, team), 'games': gl, 'lineups': lus[:60], 'roster': ros,
               'calendar': cal, 'staff': staff.get(team, {}), 'arena': arena.get(team, '')},
              open(os.path.join(OUT, 'teams', team + '.json'), 'w'), ensure_ascii=False, separators=(',', ':'))

json.dump({'season': '2026-27', 'league': 'Serie A2', 'updated': max(g['date'] for gl in team_games.values() for g in gl),
           'teams': teams_out, 'players': players},
          open(os.path.join(OUT, 'league.json'), 'w'), ensure_ascii=False, separators=(',', ':'))
print('teams', len(teams_out), 'players', len(players), 'matched roster', sum(1 for p in players if p['role']))
