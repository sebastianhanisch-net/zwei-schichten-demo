"""Hilfen der Orakel-Tests: ein zweiter, von den Modulen der Demo unabhängiger Rechenweg (Permutationen statt Tiefensuche, Breitensuche statt Union-Find, Definition statt Schnittform)."""

import itertools


def wege_permutation(n, fasern, s, t):
    """Alle einfachen Wege s nach t als (Faserbitmaske, Knotenfolge): jede geordnete Auswahl von Zwischenknoten, jede Folge auf Fasern prüfen."""
    index = {}
    for k, (a, b) in enumerate(fasern):
        index[(a, b)] = k
        index[(b, a)] = k
    mitte = [v for v in range(n) if v not in (s, t)]
    ergebnis = []
    for r in range(len(mitte) + 1):
        for perm in itertools.permutations(mitte, r):
            folge = (s,) + perm + (t,)
            if all((folge[i], folge[i + 1]) in index for i in range(len(folge) - 1)):
                m = 0
                for i in range(len(folge) - 1):
                    m |= 1 << index[(folge[i], folge[i + 1])]
                ergebnis.append((m, folge))
    return ergebnis


def zusammenhaengend_bfs(n, kanten):
    nachbarn = {v: [] for v in range(n)}
    for a, b in kanten:
        nachbarn[a].append(b)
        nachbarn[b].append(a)
    gesehen = {0}
    schlange = [0]
    while schlange:
        x = schlange.pop(0)
        for y in nachbarn[x]:
            if y not in gesehen:
                gesehen.add(y)
                schlange.append(y)
    return len(gesehen) == n


def fatale_nach_definition(n, anzahl_fasern, leitungen, masken):
    """Fasern, deren Ausfall L zerlegt: Definition „L ohne die Leitungen über f ist nicht zusammenhängend“, Breitensuche."""
    return [f for f in range(anzahl_fasern)
            if not zusammenhaengend_bfs(n, [leitungen[i] for i in range(len(leitungen)) if not (masken[i] >> f) & 1])]


def alle_wegwahlen(n, fasern, leitungen):
    """Generator über alle Wegwahlen als Listen von (Maske, Folge) – vollständiges Produkt."""
    listen = [wege_permutation(n, fasern, u, v) for u, v in leitungen]
    yield from itertools.product(*listen)


def zaehle_nach_definition(n, fasern, leitungen):
    """(alle Wegwahlen, überlebensfähige) durch vollständiges Durchprobieren nach der Definition."""
    alle = ueb = 0
    for wahl in alle_wegwahlen(n, fasern, leitungen):
        alle += 1
        if not fatale_nach_definition(n, len(fasern), leitungen, [m for m, _ in wahl]):
            ueb += 1
    return alle, ueb


def existiert_nach_definition(n, fasern, leitungen):
    return any(not fatale_nach_definition(n, len(fasern), leitungen, [m for m, _ in wahl]) for wahl in alle_wegwahlen(n, fasern, leitungen))


def schnitt_bedingungen(n, anzahl_fasern, leitungen):
    """Alle Schnittbedingungen (Leitungsnummern im Schnitt von S, Faser f) einer Seite S mit dem Knoten 0."""
    ergebnis = []
    for r in range(1, n):
        for s in itertools.combinations(range(n), r):
            if 0 not in s:
                continue
            menge = set(s)
            idx = tuple(i for i, (a, b) in enumerate(leitungen) if (a in menge) != (b in menge))
            for f in range(anzahl_fasern):
                ergebnis.append((idx, f))
    return ergebnis


def bedingung_erfuellt(masken, bedingung):
    idx, f = bedingung
    return any(not (masken[i] >> f) & 1 for i in idx)
