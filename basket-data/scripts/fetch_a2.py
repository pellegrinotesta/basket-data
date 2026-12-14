"""Scarica dal sito della Lega Nazionale Pallacanestro le pagine delle squadre di Serie A2,
i tabellini e il play-by-play di tutte le partite giocate.

Uso: python3 scripts/fetch_a2.py raw
Le partite già scaricate vengono saltate; quelle senza punteggio vengono riscaricate.
"""
import os
import re
import sys
import time
import urllib.request

BASE = 'https://www.legapallacanestro.com'
OUT = sys.argv[1] if len(sys.argv) > 1 else 'raw'
UA = {'User-Agent': 'basket-data/1.0 (analisi Serie A2)'}


def get(url):
    req = urllib.request.Request(url, headers=UA)
    for attempt in range(3):
        try:
            with urllib.request.urlopen(req, timeout=30) as r:
                return r.read().decode('utf-8', 'replace')
        except Exception as e:  # noqa: BLE001
            if attempt == 2:
                raise
            time.sleep(2 + attempt * 3)


def save(path, text):
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, 'w', encoding='utf-8') as f:
        f.write(text)


def played(html):
    return len(re.findall(r'<span class="score[^"]*">\d+</span>', html)) >= 2


def main():
    squadre = get(BASE + '/serie/1/squadre')
    slugs = sorted(set(re.findall(r'href="/serie-a2/([^"/]+)"', squadre)) - {'calendario-dirette'})
    slugs = [s for s in slugs if not s.startswith('supercoppa')]
    matches = set()
    for s in slugs:
        html = get(f'{BASE}/serie-a2/{s}')
        save(os.path.join(OUT, 'teams', s + '.html'), html)
        matches.update(re.findall(r'/wp/match/ita2_\d+/ita2/x\d{4}', html))
        time.sleep(0.3)
    print(f'{len(slugs)} squadre, {len(matches)} partite in calendario')
    new = 0
    for m in sorted(matches):
        gid = re.search(r'ita2_\d+', m).group(0)
        box = os.path.join(OUT, 'games', gid + '.html')
        if os.path.exists(box) and played(open(box, encoding='utf-8').read()):
            continue
        html = get(BASE + m)
        if not played(html):
            continue
        save(box, html)
        save(os.path.join(OUT, 'games', gid + '_pbp.html'), get(BASE + m + '/play-by-play'))
        new += 1
        time.sleep(0.3)
    print(f'{new} partite nuove scaricate')


if __name__ == '__main__':
    main()
