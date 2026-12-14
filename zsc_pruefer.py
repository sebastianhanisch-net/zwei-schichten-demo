"""Zweiter, getrennter Prüfer für Wegwahlen (Breitensuche, Knotenpaare statt Nummern, kein Code aus `zsc_einbettung`).

Die App prüft jede angezeigte Wegwahl auch hier (DEMO-PLAYBOOK §1d: Ergebnis vor der Anzeige validieren): bei Widerspruch der beiden Prüfer
steht eine Fehlermeldung statt einer stillen falschen Aussage."""


def pruefe_wegwahl(n: int, fasern, leitungen, wege):
    """Rückgabe (gültig, überlebensfähig, fatale Fasern als Knotenpaare).

    Gültig heißt: je Leitung ein Weg, der in ihrem Anfangs- und Endknoten beginnt und endet und nur Fasern benutzt.
    Überlebensfähig heißt: nach dem Ausfall jeder einzelnen Faser erreicht die Breitensuche über die übrigen Leitungen alle n Knoten."""
    menge = set()
    for a, b in fasern:
        menge.add((a, b))
        menge.add((b, a))
    if len(wege) != len(leitungen):
        return False, False, []
    benutzt = []
    for (u, v), w in zip(leitungen, wege):
        if w[0] != u or w[-1] != v:
            return False, False, []
        for a, b in zip(w, w[1:]):
            if (a, b) not in menge:
                return False, False, []
        benutzt.append({frozenset((a, b)) for a, b in zip(w, w[1:])})
    fatal = []
    for (a, b) in fasern:
        f = frozenset((a, b))
        nachbarn = {v: [] for v in range(n)}
        for (u, v), bu in zip(leitungen, benutzt):
            if f not in bu:
                nachbarn[u].append(v)
                nachbarn[v].append(u)
        gesehen = {0}
        stapel = [0]
        while stapel:
            x = stapel.pop()
            for y in nachbarn[x]:
                if y not in gesehen:
                    gesehen.add(y)
                    stapel.append(y)
        if len(gesehen) != n:
            fatal.append((a, b))
    return True, len(fatal) == 0, fatal
