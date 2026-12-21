"""Crea docs/data/feed-demo.json: una partita vera (cronaca LNP) riscritta nel formato del flusso FIBA LiveStats.

Serve a provare la Panchina collegata a un flusso ufficiale senza avere ancora la licenza.
Uso: python3 scripts/make_feed_demo.py <games.json> <id partita> <file di uscita>
"""
import json
import sys

from lineups import track, secs

ACT = {
    'Tiro realizzato da 3 punti': ('3pt', 3), 'Tiro realizzato da 2 punti da fuori area': ('2pt', 2),
    'Schiacciata': ('2pt', 2), "Tiro realizzato dall'area": ('2pt', 2), 'Tiro libero segnato': ('freethrow', 1),
    'Fallo commesso': ('foul', 0), 'Timeout': ('timeout', 0),
}


def main(src, gid, out):
    g = next(x for x in json.load(open(src)) if x['id'] == gid)
    lines, _ = track(g)
    pno = [{}, {}]
    tm = {}
    for i in (0, 1):
        pl = {}
        for n, p in enumerate(g['box'][i]['players'], 1):
            pno[i][p['id']] = n
            first, _, last = p['name'].partition(' ')
            pl[str(n)] = {'shirtNumber': p['num'], 'firstName': first, 'familyName': last or first,
                          'starter': 1 if p['start'] else 0}
        tm[str(i + 1)] = {'name': g['homeName'] if i == 0 else g['awayName'], 'score': g['hs'] if i == 0 else g['as'],
                          'pl': pl}
    acts, n = [], 0
    prev = [set(p['id'] for p in g['box'][i]['players'] if p['start']) for i in (0, 1)]
    s = [0, 0]
    for k, (p, t, side, pid, act, sc) in enumerate(g['pbp']):
        qlen = 600 if p <= 4 else 300
        gt = qlen - secs(t)
        gt_s = f'{gt // 60:02d}:{gt % 60:02d}'
        _, on0, on1 = lines[k]
        for i, now in ((0, on0), (1, on1)):
            for q in sorted(prev[i] - now):
                n += 1; acts.append({'actionNumber': n, 'period': p, 'gt': gt_s, 'tno': i + 1, 'pno': pno[i][q], 'actionType': 'substitution', 'subType': 'out', 's1': s[0], 's2': s[1]})
            for q in sorted(now - prev[i]):
                n += 1; acts.append({'actionNumber': n, 'period': p, 'gt': gt_s, 'tno': i + 1, 'pno': pno[i][q], 'actionType': 'substitution', 'subType': 'in', 's1': s[0], 's2': s[1]})
            prev[i] = set(now)
        if act in ACT:
            typ, pts = ACT[act]
            s[side] += pts
            n += 1
            a = {'actionNumber': n, 'period': p, 'gt': gt_s, 'tno': side + 1, 'pno': pno[side].get(pid, 0) if pid else 0,
                 'actionType': typ, 'subType': 'personal' if typ == 'foul' else ('full' if typ == 'timeout' else ''),
                 's1': s[0], 's2': s[1]}
            if pts:
                a.update(success=1, scoring=1)
            acts.append(a)
    last = acts[-1]
    data = {'note': 'Dati di prova: ' + g['homeName'] + ' - ' + g['awayName'] + ', cronaca LNP riscritta nel formato FIBA LiveStats.',
            'tm': tm, 'period': last['period'], 'clock': '00:00', 'pbp': list(reversed(acts))}
    json.dump(data, open(out, 'w'), ensure_ascii=False, separators=(',', ':'))
    print(len(acts), 'azioni; punteggio', s, 'ufficiale', g['hs'], g['as'])


if __name__ == '__main__':
    main(*sys.argv[1:4])
