"""Momenti chiave dal play-by-play LNP: possessi dopo i timeout, finali punto a punto, parziali.

Ogni evento del play-by-play è [periodo, tempo trascorso 'mm:ss', lato (0 casa, 1 ospite), id giocatore o None, azione, punteggio 'casa-ospite'].
`seq` è l'uscita di lineups.track(g): per ogni evento, (secondi, quintetto casa, quintetto ospite) DOPO l'evento.
"""
import re
from collections import defaultdict

MADE = {'Tiro realizzato da 2 punti da fuori area': 2, 'Schiacciata': 2, 'Tiro realizzato da 3 punti': 3}
MISS = {'Tiro sbagliato da fuori area', "Tiro sbagliato dall'area", 'Tiro sbagliato da 3 punti'}
FTM, FTX = 'Tiro libero segnato', 'Tiro libero sbagliato'
OREB = {'Rimbalzo offensivo', 'Rimbalzo offensivo di squadra'}
DREB = {'Rimbalzo difensivo', 'Rimbalzo difensivo di squadra'}
TOV = {'Palla persa', 'Palla persa di squadra', 'Turnover (24 sec)'}
OFFENSIVE = set(MADE) | MISS | {FTM, FTX} | TOV
CLUTCH_MARGIN = 5


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def score(sc):
    m = re.match(r'(\d+)-(\d+)', sc or '')
    return (int(m.group(1)), int(m.group(2))) if m else None


def remaining(period, t):
    """Secondi che mancano alla fine del periodo."""
    end = 600 * min(period, 4) + 300 * max(0, period - 4)
    return end - t


def analyze(g, seq):
    ev = g['pbp']
    starters = [frozenset(pl['id'] for pl in g['box'][i]['players'] if pl['start']) for i in (0, 1)]
    before = [(starters[0], starters[1])] + [(a, b) for _, a, b in seq[:-1]]
    out = [{'ato': [], 'runs': [], 'clutch': None} for _ in (0, 1)]

    # ---- punteggio prima di ogni evento ----
    sc_before, cur = [], (0, 0)
    for e in ev:
        sc_before.append(cur)
        s = score(e[5])
        if s:
            cur = s

    # ---- possessi dopo i timeout ----
    for k, (p, t, side, pid, act, sc) in enumerate(ev):
        if act != 'Timeout':
            continue
        t0, X = secs(t), side
        pts, outcome, started, made_at = 0, None, False, None
        for j in range(k + 1, len(ev)):
            pj, tj, sj, _, aj, _ = ev[j]
            tt = secs(tj)
            if made_at is not None and (tt != made_at or sj != X or aj not in (FTM, FTX)):
                break  # canestro più eventuale libero aggiuntivo: possesso finito
            if tt - t0 > 30 or pj != p:
                break
            if aj == 'Timeout' or aj == 'Cambio' or aj.startswith('Fallo'):
                continue
            if not started:
                if sj != X and (aj in OFFENSIVE or aj in OREB):
                    outcome = 'def'  # timeout chiamato in difesa: non è un possesso d'attacco
                    break
                if sj == X and (aj in OFFENSIVE or aj in OREB or aj in DREB):
                    started = True
                else:
                    continue
            if sj == X:
                if aj in MADE:
                    pts += MADE[aj]; outcome = outcome or 'canestro'; made_at = tt
                elif aj == FTM:
                    pts += 1; outcome = outcome or 'liberi'
                elif aj == FTX:
                    outcome = outcome or 'liberi'
                elif aj in TOV:
                    outcome = outcome or 'persa'; break
            else:
                if aj in DREB or aj in OFFENSIVE:
                    outcome = outcome or 'errore'; break
        if started and outcome != 'def':
            out[X]['ato'].append([t0, pts, outcome or 'errore'])

    # ---- finali punto a punto: ultimi 5' del 4° periodo e supplementari, scarto entro 5 ----
    for X in (0, 1):
        c = {'sec': 0, 'pts': 0, 'opp': 0, 'fga': 0, 'fgm': 0, 'fg3a': 0, 'fg3m': 0, 'fta': 0, 'ftm': 0, 'tov': 0, 'players': defaultdict(lambda: defaultdict(int))}
        last_t = None
        for k, (p, t, side, pid, act, sc) in enumerate(ev):
            tt = secs(t)
            h, a = sc_before[k]
            clutch = p >= 4 and remaining(p, tt) <= 300 and abs(h - a) <= CLUTCH_MARGIN
            if not clutch:
                last_t = None
                continue
            if last_t is not None:
                c['sec'] += max(0, tt - last_t)
            last_t = tt
            me = side == X
            pl = c['players'][pid] if (me and pid) else None
            if act in MADE:
                v = MADE[act]
                if me:
                    c['pts'] += v; c['fga'] += 1; c['fgm'] += 1
                    if v == 3: c['fg3a'] += 1; c['fg3m'] += 1
                    if pl is not None:
                        pl['pts'] += v; pl['fga'] += 1; pl['fgm'] += 1
                        if v == 3: pl['fg3a'] += 1; pl['fg3m'] += 1
                else:
                    c['opp'] += v
            elif act in MISS and me:
                c['fga'] += 1
                if '3' in act: c['fg3a'] += 1
                if pl is not None:
                    pl['fga'] += 1
                    if '3' in act: pl['fg3a'] += 1
            elif act == FTM:
                if me:
                    c['pts'] += 1; c['fta'] += 1; c['ftm'] += 1
                    if pl is not None: pl['pts'] += 1; pl['fta'] += 1; pl['ftm'] += 1
                else:
                    c['opp'] += 1
            elif act == FTX and me:
                c['fta'] += 1
                if pl is not None: pl['fta'] += 1
            elif act in TOV and me:
                c['tov'] += 1
                if pl is not None: pl['tov'] += 1
        if c['fga'] or c['fta'] or c['opp'] or c['sec']:
            c['players'] = {k: dict(v) for k, v in c['players'].items()}
            out[X]['clutch'] = c

    # ---- parziali: punti segnati di fila da una squadra senza risposta ----
    runs, cur = [], None
    for k, (p, t, side, pid, act, sc) in enumerate(ev):
        v = MADE.get(act, 1 if act == FTM else 0)
        if not v:
            continue
        tt = secs(t)
        if cur and cur['side'] == side:
            cur['pts'] += v; cur['to'] = tt; cur['end'] = score(sc) or cur['end']
        else:
            if cur:
                runs.append(cur)
            prev_to = cur['to'] if cur else 0
            cur = {'side': side, 'pts': v, 'from': prev_to, 'to': tt, 'start': sc_before[k], 'end': score(sc) or sc_before[k],
                   'on': [sorted(before[k][0]), sorted(before[k][1])]}
    if cur:
        runs.append(cur)
    for r in runs:
        if r['pts'] < 8:
            continue
        for X in (0, 1):
            s0, s1 = r['start'], r['end']
            out[X]['runs'].append({'for': r['side'] == X, 'pts': r['pts'], 'from': r['from'], 'to': r['to'],
                                   'score': [[s0[X], s0[1 - X]], [s1[X], s1[1 - X]]], 'ids': r['on'][X], 'oppIds': r['on'][1 - X]})
    for X in (0, 1):
        out[X]['runs'].sort(key=lambda r: -r['pts'])
        out[X]['runs'] = out[X]['runs'][:6]
    return out


def season_summary(games):
    """Riassunto di stagione per una squadra, dalla lista delle sue partite con 'moments'."""
    ato = [a for g in games for a in g.get('moments', {}).get('ato', [])]
    n = len(ato)
    cg = [g for g in games if g.get('moments', {}).get('clutch')]
    cw = sum(1 for g in cg if g['pts'] > g['oppPts'])
    tot = defaultdict(int)
    players = defaultdict(lambda: defaultdict(int))
    for g in cg:
        c = g['moments']['clutch']
        for k in ('sec', 'pts', 'opp', 'fga', 'fgm', 'fg3a', 'fg3m', 'fta', 'ftm', 'tov'):
            tot[k] += c[k]
        for pid, st in c['players'].items():
            for k, v in st.items():
                players[pid][k] += v
    return {
        'ato': {'n': n, 'pts': sum(a[1] for a in ato), 'scored': sum(1 for a in ato if a[1] > 0),
                'tov': sum(1 for a in ato if a[2] == 'persa')},
        'clutch': {'games': len(cg), 'w': cw, 'l': len(cg) - cw, **dict(tot),
                   'players': {pid: dict(st) for pid, st in players.items() if st.get('fga') or st.get('fta') or st.get('tov')}},
    }
