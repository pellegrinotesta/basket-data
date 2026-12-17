"""Da dove arrivano i punti, dal play-by-play LNP: contropiede, da palla persa, da secondo tiro, dalla lunetta.

Ogni evento è [periodo, tempo trascorso 'mm:ss', lato (0 casa, 1 ospite), id giocatore o None, azione, punteggio].
Si ricostruiscono i possessi: un possesso inizia con una palla persa dell'avversario, un rimbalzo difensivo,
un canestro o un ultimo libero segnato dall'avversario, o l'inizio di un periodo. Le categorie si sovrappongono
come nei tabellini ufficiali (un contropiede nato da una palla recuperata conta anche tra i punti da palla persa).
"""
from moments import MADE, MISS, FTM, FTX, OREB, DREB, TOV, secs

FAST = 8  # secondi dall'inizio del possesso entro cui un canestro conta come contropiede


def sources(g):
    ev = g['pbp']
    out = [{'fb': 0, 'offTov': 0, 'second': 0, 'ft': 0, 'p2': 0, 'p3': 0, 'fbN': 0, 'possTov': 0, 'possOreb': 0} for _ in (0, 1)]
    poss = None  # {'side', 'start', 't0', 'oreb'}

    def new(side, start, t0):
        nonlocal poss
        poss = {'side': side, 'start': start, 't0': t0, 'oreb': False}
        if start == 'tov':
            out[side]['possTov'] += 1

    def credit(side, pts, tt, ft=False):
        if poss is None or poss['side'] != side:
            new(side, 'other', tt)
        o = out[side]
        if poss['start'] == 'tov':
            o['offTov'] += pts
        if poss['oreb']:
            o['second'] += pts
        if not ft and poss['start'] in ('tov', 'dreb') and tt - poss['t0'] <= FAST:
            o['fb'] += pts
            o['fbN'] += 1

    period = None
    for k, (p, t, side, pid, act, sc) in enumerate(ev):
        tt = secs(t)
        if p != period:
            period, poss = p, None
        nxt = ev[k + 1] if k + 1 < len(ev) else None
        same_trip = lambda: nxt is not None and nxt[0] == p and secs(nxt[1]) == tt and nxt[2] == side and nxt[4] in (FTM, FTX)
        if act in TOV:
            new(1 - side, 'tov', tt)
        elif act in DREB:
            new(side, 'dreb', tt)
        elif act in OREB:
            if poss is None or poss['side'] != side:
                new(side, 'other', tt)
            poss['oreb'] = True
            out[side]['possOreb'] += 1
        elif act in MADE:
            v = MADE[act]
            credit(side, v, tt)
            out[side]['p3' if v == 3 else 'p2'] += v
            if not same_trip():
                new(1 - side, 'made', tt)
        elif act in MISS:
            if poss is None or poss['side'] != side:
                new(side, 'other', tt)
        elif act == FTM:
            credit(side, 1, tt, ft=True)
            out[side]['ft'] += 1
            if not same_trip():
                new(1 - side, 'made', tt)
        elif act == FTX:
            if poss is None or poss['side'] != side:
                new(side, 'other', tt)
    return out
