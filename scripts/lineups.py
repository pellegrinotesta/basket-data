"""Reconstruct on-court lineups from LNP play-by-play where 'Cambio' names only the entering player."""


def secs(t):
    m, s = t.split(':')
    return int(m) * 60 + int(s)


def track(g):
    """Yields (event_index, dt_seconds_before_event, on_court[2] as tuple-of-sets snapshot) and returns per-event lineups.
    Returns list of (now, on0, on1) after applying each event, plus stats on inference quality."""
    ev = g['pbp']
    on = [set(pl['id'] for pl in g['box'][i]['players'] if pl['start']) for i in (0, 1)]
    out = []
    forced = 0

    def next_use(side, pid, start):
        for j in range(start, len(ev)):
            p, t, s, q, act, sc = ev[j]
            if s == side and q == pid:
                return j, act
        return None, None

    for k, (p, t, side, pid, act, sc) in enumerate(ev):
        if pid:
            if act == 'Cambio':
                if pid not in on[side]:
                    if len(on[side]) >= 5:
                        best, best_key = None, None
                        for c in on[side]:
                            j, a = next_use(side, c, k + 1)
                            # valid leaver: never appears again, or next appearance is a re-entry
                            valid = j is None or a == 'Cambio'
                            # among valid prefer those appearing later; invalid ranked after all valid, by later next action
                            key = (1 if valid else 0, j if j is not None else 10 ** 9)
                            if best_key is None or key > best_key:
                                best, best_key = c, key
                        on[side].discard(best)
                    on[side].add(pid)
            elif pid not in on[side]:
                # acting player must be on court: add him, removing the most plausible leaver
                forced += 1
                if len(on[side]) >= 5:
                    best, best_key = None, None
                    for c in on[side]:
                        j, a = next_use(side, c, k + 1)
                        valid = j is None or a == 'Cambio'
                        key = (1 if valid else 0, j if j is not None else 10 ** 9)
                        if best_key is None or key > best_key:
                            best, best_key = c, key
                    on[side].discard(best)
                on[side].add(pid)
        out.append((secs(t), frozenset(on[0]), frozenset(on[1])))
    return out, forced
