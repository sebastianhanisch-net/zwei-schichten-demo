"""Wegwahl (Einbettung): jede Leitung bekommt einen einfachen Weg in P. Überlebensfähigkeit nach dem Ausfall EINER Faser.

Begriffe: Eine Wegwahl ist überlebensfähig (survivable mapping), wenn nach dem Ausfall jeder einzelnen Faser die übrigen Leitungen
(die, deren Weg die Faser nicht benutzt) das logische Netz L noch zusammenhängend lassen. Eine Faser, deren Ausfall L zerlegt, heißt hier fatal.
Nur Einzelausfälle von Fasern; keine Knotenausfälle, keine Kapazitäten, keine Mehrfachausfälle."""

import zsc_graph as G
from zsc_instanzen import Netz


def kuerzeste_wegwahl(netz: Netz) -> list[list[int]]:
    """Jede Leitung auf ihrem kürzesten Weg in P (Länge = Luftlinie der Fasern; Gleichstandsregel in `zsc_graph.kuerzester_weg`)."""
    laengen = netz.laengen
    return [G.kuerzester_weg(netz.n, netz.fasern, laengen, u, v) for u, v in netz.leitungen]


def faser_index(fasern) -> dict:
    """Faser (i, j) mit i < j -> Nummer in der Faserliste."""
    return {e: k for k, e in enumerate(fasern)}


def weg_fasern(weg, index: dict) -> list[int]:
    """Nummern der Fasern, die ein Weg (Knotenfolge) durchläuft."""
    return [index[(min(a, b), max(a, b))] for a, b in zip(weg, weg[1:])]


def fatale_fasern(n: int, fasern, leitungen, wege) -> list[int]:
    """Nummern der Fasern, deren Ausfall L zerlegt (Union-Find über die Leitungen, die die Faser nicht benutzen)."""
    index = faser_index(fasern)
    benutzt = [set(weg_fasern(w, index)) for w in wege]
    fatal = []
    for f in range(len(fasern)):
        lebend = [leitungen[e] for e in range(len(leitungen)) if f not in benutzt[e]]
        if len(G.komponenten(n, lebend)) != 1:
            fatal.append(f)
    return fatal


def ist_ueberlebensfaehig(netz: Netz, wege) -> bool:
    return not fatale_fasern(netz.n, netz.fasern, netz.leitungen, wege)


def teile_nach_ausfall(netz: Netz, wege, faser: int) -> list[list[int]]:
    """Komponenten von L, wenn die Faser mit der Nummer `faser` ausfällt."""
    index = faser_index(netz.fasern)
    lebend = [netz.leitungen[e] for e in range(len(netz.leitungen)) if faser not in weg_fasern(wege[e], index)]
    return G.komponenten(netz.n, lebend)


def faser_belastung(netz: Netz, wege) -> list[int]:
    """Zahl der Leitungen, die über jede Faser laufen."""
    index = faser_index(netz.fasern)
    last = [0] * len(netz.fasern)
    for w in wege:
        for f in weg_fasern(w, index):
            last[f] += 1
    return last
