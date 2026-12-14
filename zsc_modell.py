"""Gibt es überhaupt eine überlebensfähige Wegwahl? Ganzzahliges Programm (scipy.optimize.milp, HiGHS) mit nachgeladenen Schnittbedingungen.

Modell. Für jede Leitung e = (u, v) ein Fluss von u nach v auf den Fasern: x[e, a] in {0, 1} je Richtung a einer Faser (Flusserhaltung, nie beide
Richtungen einer Faser). Überlebensfähigkeit als Schnittbedingung: für jede Knotenmenge S und jede Faser f läuft mindestens eine Leitung des Schnitts δ(S)
nicht über f, also (Summe der Nutzungen von f durch die Leitungen in δ(S)) ≤ |δ(S)| − 1. Alle Schnitte stehen nicht von Anfang an im Programm: gelöst wird mit den
Einzelknoten, jede gefundene Wegwahl wird geprüft, und die Komponenten von L nach dem Ausfall einer fatalen Faser kommen als neue Schnitte dazu (lazy).

Aussagen. „ja“: gefundene Wegwahl, von `zsc_einbettung` (Union-Find) bestätigt; der getrennte Prüfer `zsc_pruefer` läuft erst in der Einzelansicht der App (`analysiere_einzel`), nicht in diesem Modul. „nein“: das Programm mit den bis dahin nachgeladenen Schnitten hat
keine Lösung (HiGHS-Status 2); jede Teilmenge der Schnittbedingungen ist eine Relaxierung, also gibt es dann auch mit allen Schnittbedingungen keine Wegwahl. „zeit“: Zeitgrenze oder
Rundengrenze erreicht, keine Aussage (Status 1 ohne Lösung heißt nie „unzulässig“)."""

import time
from dataclasses import dataclass

import zsc_graph as G
from zsc_einbettung import fatale_fasern


@dataclass(frozen=True)
class Suche:
    status: str                # "ja" | "nein" | "zeit"
    wege: tuple | None         # je Leitung (in der Reihenfolge von `leitungen`) eine Knotenfolge, nur bei "ja"
    runden: int                # Zahl der gelösten Programme
    schnitte: int              # Zahl der Knotenmengen S im letzten Programm (Einzelknoten eingeschlossen)


def validiere(n: int, fasern, leitungen) -> None:
    """Voraussetzungen des Modells; sonst ValueError. P zusammenhängend und brückenfrei, L ohne doppelte Leitungen und 2-kantenzusammenhängend."""
    if n < 3:
        raise ValueError("mindestens 3 Knoten")
    for kanten, name in ((fasern, "Faser"), (leitungen, "Leitung")):
        if len(set(kanten)) != len(kanten):
            raise ValueError(f"doppelte {name}")
        for a, b in kanten:
            if not (0 <= a < b < n):
                raise ValueError(f"{name} {(a, b)} muss 0 <= i < j < n erfüllen")
    if not G.zweifach_kantenzusammenhaengend(n, fasern):
        raise ValueError("P muss zusammenhängend und brückenfrei sein")
    if not G.zweifach_kantenzusammenhaengend(n, leitungen):
        raise ValueError("L muss 2-kantenzusammenhängend sein (sonst zerlegt schon der Ausfall einer Leitung)")


def _kanonisch(n: int, menge) -> frozenset:
    """Die Seite eines Schnitts, die den Knoten 0 nicht enthält (Schnitt von S und seinem Komplement ist derselbe)."""
    s = frozenset(menge)
    return frozenset(range(n)) - s if 0 in s else s


def _schnitt_leitungen(leitungen, s) -> list[int]:
    return [e for e, (u, v) in enumerate(leitungen) if (u in s) != (v in s)]


def _weg_aus_fluss(n: int, fasern, x, e: int, s: int, t: int) -> list[int]:
    """Ein einfacher Weg s nach t aus dem Fluss der Leitung e (Breitensuche über die Bögen mit Wert 1; Kreise im Fluss bleiben unbeachtet)."""
    aus: list[list[int]] = [[] for _ in range(n)]
    for k, (i, j) in enumerate(fasern):
        if x[(e, 2 * k)]:
            aus[i].append(j)
        if x[(e, 2 * k + 1)]:
            aus[j].append(i)
    vor = {s: None}
    schlange = [s]
    for v in schlange:
        for u in aus[v]:
            if u not in vor:
                vor[u] = v
                schlange.append(u)
    if t not in vor:
        raise RuntimeError("Fluss ohne Weg (Modellfehler)")
    weg = [t]
    while weg[-1] != s:
        weg.append(vor[weg[-1]])
    return weg[::-1]


def suche_wegwahl(n: int, fasern, leitungen, zeitgrenze: float = 5.0, max_runden: int = 300) -> Suche:
    """Existiert eine überlebensfähige Wegwahl? Siehe Moduldoc. `zeitgrenze` in Sekunden für alle Runden zusammen."""
    import numpy as np
    from scipy.optimize import Bounds, LinearConstraint, milp
    from scipy.sparse import csr_matrix, vstack

    validiere(n, fasern, leitungen)
    t0 = time.perf_counter()
    m_p, n_l = len(fasern), len(leitungen)
    nv = n_l * 2 * m_p
    boegen = []                                   # Bogen 2k: i -> j, Bogen 2k+1: j -> i
    for i, j in fasern:
        boegen.append((i, j))
        boegen.append((j, i))

    def var(e, a):
        return e * 2 * m_p + a

    # Flusserhaltung: je Leitung und Knoten (aus - ein) = +1 am Anfang, -1 am Ende, sonst 0
    z, sp, w, rhs = [], [], [], []
    zeile = 0
    for e, (u0, v0) in enumerate(leitungen):
        for v in range(n):
            for a, (tail, head) in enumerate(boegen):
                if tail == v:
                    z.append(zeile), sp.append(var(e, a)), w.append(1.0)
                if head == v:
                    z.append(zeile), sp.append(var(e, a)), w.append(-1.0)
            rhs.append(1.0 if v == u0 else (-1.0 if v == v0 else 0.0))
            zeile += 1
    a_eq = csr_matrix((w, (z, sp)), shape=(zeile, nv))
    b_eq = np.array(rhs)
    # nie beide Richtungen einer Faser
    z, sp, w = [], [], []
    zeile = 0
    for e in range(n_l):
        for k in range(m_p):
            z.extend([zeile, zeile]), sp.extend([var(e, 2 * k), var(e, 2 * k + 1)]), w.extend([1.0, 1.0])
            zeile += 1
    a_ub0 = csr_matrix((w, (z, sp)), shape=(zeile, nv))
    b_ub0 = np.ones(zeile)

    schnitte: list[frozenset] = []
    gesehen: set = set()

    def neuer_schnitt(menge) -> bool:
        s = _kanonisch(n, menge)
        if not s or s in gesehen:
            return False
        gesehen.add(s)
        schnitte.append(s)
        return True

    for v in range(n):
        neuer_schnitt([v])
    schnitt_z, schnitt_s, schnitt_w, schnitt_b = [], [], [], []
    ausgewertet = 0                               # Zahl der Schnitte, die schon in den Schnitt-Listen stehen
    zeile = 0
    runde = 0
    while True:
        runde += 1
        restzeit = zeitgrenze - (time.perf_counter() - t0)
        if restzeit <= 0 or runde > max_runden:
            return Suche("zeit", None, runde - 1, len(schnitte))
        while ausgewertet < len(schnitte):
            ce = _schnitt_leitungen(leitungen, schnitte[ausgewertet])
            for f in range(m_p):
                for e in ce:
                    schnitt_z.extend([zeile, zeile]), schnitt_s.extend([var(e, 2 * f), var(e, 2 * f + 1)]), schnitt_w.extend([1.0, 1.0])
                schnitt_b.append(len(ce) - 1.0)
                zeile += 1
            ausgewertet += 1
        a_schnitt = csr_matrix((schnitt_w, (schnitt_z, schnitt_s)), shape=(zeile, nv))
        a_ub = vstack([a_ub0, a_schnitt], format="csr")
        b_ub = np.concatenate([b_ub0, np.array(schnitt_b)])
        res = milp(c=np.zeros(nv), integrality=np.ones(nv), bounds=Bounds(0, 1),
                   constraints=[LinearConstraint(a_eq, b_eq, b_eq), LinearConstraint(a_ub, -np.inf, b_ub)],
                   options={"time_limit": restzeit, "mip_rel_gap": 0.0})
        if res.status == 2:
            return Suche("nein", None, runde, len(schnitte))
        if res.x is None:                         # Status 1 (Limit) ohne Lösung oder anderer Abbruch: keine Aussage
            return Suche("zeit", None, runde, len(schnitte))
        x = {(e, a): int(round(res.x[var(e, a)])) for e in range(n_l) for a in range(2 * m_p)}
        wege = [_weg_aus_fluss(n, fasern, x, e, u0, v0) for e, (u0, v0) in enumerate(leitungen)]
        fatal = fatale_fasern(n, fasern, leitungen, wege)
        if not fatal:
            return Suche("ja", tuple(tuple(w_) for w_ in wege), runde, len(schnitte))
        neu = False
        index = {e: k for k, e in enumerate(fasern)}
        for f in fatal:
            lebend = [leitungen[e] for e in range(n_l) if f not in {index[(min(a, b), max(a, b))] for a, b in zip(wege[e], wege[e][1:])}]
            for komp in G.komponenten(n, lebend):
                if neuer_schnitt(komp):
                    neu = True
        if not neu:
            raise RuntimeError("verletzter Schnitt schon im Programm (Modellfehler)")
