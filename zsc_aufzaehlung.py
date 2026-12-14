"""Aufzählung aller Wegwahlen für kleine Netze (n ≤ 6): zweites, von scipy unabhängiges Verfahren.

Zählt und sucht über die einfachen Wege je Leitung (Tiefensuche mit Beschneidung) und bestimmt damit die Zahl der überlebensfähigen Wegwahlen, die
Wegwahl mit den wenigsten fatalen Fasern und die kleinste Zahl zusätzlicher Leitungen. Die App nutzt es live nur für die Handbeispiele und n = 6;
`tests/` benutzt es als Orakel gegen das Programm in `zsc_modell`. Rechengrenzen sind Zahlen von Suchknoten (kein Wanduhr-Zeitlimit: gleiche Eingabe, gleiches Ergebnis).

Wegwahl-Darstellung: je Leitung ein Paar (Faserbitmaske, Knotenfolge); Bit k der Maske ist Faser k."""

import itertools
from dataclasses import dataclass


@dataclass
class Grenze:
    """Gemeinsamer Vorrat an Suchknoten für eine oder mehrere Suchen."""
    rest: int

    def verbrauche(self) -> bool:
        """Zieht einen Knoten ab; False, wenn der Vorrat erschöpft ist."""
        if self.rest <= 0:
            return False
        self.rest -= 1
        return True


def einfache_wege(n: int, fasern, s: int, t: int) -> list[tuple[int, tuple]]:
    """Alle einfachen Wege von s nach t als (Faserbitmaske, Knotenfolge), Tiefensuche."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for k, (a, b) in enumerate(fasern):
        adj[a].append((b, k))
        adj[b].append((a, k))
    ergebnis = []

    def rek(v, besucht, maske, folge):
        if v == t:
            ergebnis.append((maske, tuple(folge)))
            return
        for u, k in adj[v]:
            if u not in besucht:
                rek(u, besucht | {u}, maske | (1 << k), folge + [u])

    rek(s, {s}, 0, [s])
    return ergebnis


def _zusammenhaengend(n: int, kanten) -> bool:
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in kanten:
        adj[a].append(b)
        adj[b].append(a)
    gesehen = [False] * n
    gesehen[0] = True
    schlange = [0]
    for v in schlange:
        for u in adj[v]:
            if not gesehen[u]:
                gesehen[u] = True
                schlange.append(u)
    return len(schlange) == n


def anzahl_wegwahlen(n: int, fasern, leitungen) -> int:
    """Zahl aller Wegwahlen (Produkt der Zahl einfacher Wege je Leitung)."""
    produkt = 1
    for u, v in leitungen:
        produkt *= len(einfache_wege(n, fasern, u, v))
    return produkt


def fatale_masken(n: int, anzahl_fasern: int, leitungen, masken) -> list[int]:
    """Nummern der Fasern, deren Ausfall L zerlegt, für Wegwahlen als Faserbitmasken (eine je Leitung)."""
    return [f for f in range(anzahl_fasern)
            if not _zusammenhaengend(n, [leitungen[i] for i in range(len(leitungen)) if not (masken[i] >> f) & 1])]


def _suche(n: int, fasern, leitungen, grenze: Grenze, zaehlen: bool):
    """Tiefensuche mit Beschneidung. Rückgabe (Zahl überlebensfähiger Wegwahlen bzw. 0/1 bei zaehlen=False, erste Wegwahl, abgebrochen).

    Beschneidung: Leitungen ohne gewählten Weg gelten als heil (nie zu streng); sobald eine Faser mit den schon gewählten Wegen L zerlegt, ist der Ast tot."""
    m = len(fasern)
    kand = [einfache_wege(n, fasern, u, v) for u, v in leitungen]
    for c in kand:
        c.sort(key=lambda mk: (len(mk[1]), mk[1]))
    reihenfolge = sorted(range(len(leitungen)), key=lambda e: (len(kand[e]), e))
    gewaehlt: list = [None] * len(leitungen)
    zustand = {"zahl": 0, "erste": None, "abbruch": False}

    def beschnitt_ok(neue_maske):
        for f in range(m):
            bit = 1 << f
            if not neue_maske & bit:
                continue
            lebend = [leitungen[e] for e in range(len(leitungen)) if gewaehlt[e] is None or not gewaehlt[e][0] & bit]
            if not _zusammenhaengend(n, lebend):
                return False
        return True

    def rek(pos):
        if zustand["abbruch"]:
            return True
        if not grenze.verbrauche():
            zustand["abbruch"] = True
            return True
        if pos == len(reihenfolge):
            zustand["zahl"] += 1
            if zustand["erste"] is None:
                zustand["erste"] = [gewaehlt[e][1] for e in range(len(leitungen))]
            return not zaehlen
        e = reihenfolge[pos]
        for maske, folge in kand[e]:
            gewaehlt[e] = (maske, folge)
            if beschnitt_ok(maske) and rek(pos + 1):
                return True
            gewaehlt[e] = None
            if zustand["abbruch"]:
                return True
        return False

    rek(0)
    return zustand["zahl"], zustand["erste"], zustand["abbruch"]


def zaehle_ueberlebensfaehige(n: int, fasern, leitungen, knoten: int = 2_000_000):
    """Zahl der überlebensfähigen Wegwahlen. Rückgabe (alle, überlebensfähige oder None bei Abbruch, erste überlebensfähige Wegwahl oder None)."""
    zahl, erste, abbruch = _suche(n, fasern, leitungen, Grenze(knoten), zaehlen=True)
    return anzahl_wegwahlen(n, fasern, leitungen), (None if abbruch else zahl), erste


def existiert(n: int, fasern, leitungen, grenze: Grenze):
    """(Status, Wegwahl): "ja" mit einer überlebensfähigen Wegwahl (Knotenfolgen), "nein" (alle Wegwahlen durchsucht) oder "zeit" (Suchknoten verbraucht)."""
    zahl, erste, abbruch = _suche(n, fasern, leitungen, grenze, zaehlen=False)
    if zahl:
        return "ja", erste
    return ("zeit" if abbruch else "nein"), None


def wenigste_fatale(n: int, fasern, leitungen, knoten: int = 3_000_000):
    """Kleinste Zahl fataler Fasern über ALLE Wegwahlen (vollständiges Durchprobieren) und eine Wegwahl, die sie erreicht.
    Rückgabe (Zahl, Wegwahl als Knotenfolgen) oder (None, None), wenn der Suchvorrat nicht reicht."""
    kand = [einfache_wege(n, fasern, u, v) for u, v in leitungen]
    if anzahl_wegwahlen(n, fasern, leitungen) > knoten:
        return None, None
    beste = (len(fasern) + 1, None)
    for wahl in itertools.product(*kand):
        masken = [mk for mk, _ in wahl]
        k = len(fatale_masken(n, len(fasern), leitungen, masken))
        if k < beste[0]:
            beste = (k, [f for _, f in wahl])
            if k == 0:
                break
    return beste


def kleinste_zusatzzahl(n: int, fasern, leitungen, max_zusatz: int = 3, knoten: int = 3_000_000):
    """Kleinste Zahl k neuer Leitungen, nach der eine überlebensfähige Wegwahl existiert (k = 0, 1, ..., max_zusatz; Kandidaten: alle Paare, die noch keine Leitung sind).
    Rückgabe (Status, k, neue Leitungen): "ja" mit k und einer Menge neuer Leitungen, "nein" (bis max_zusatz keine) oder "zeit" (Suchknoten verbraucht)."""
    grenze = Grenze(knoten)
    frei = [(a, b) for a in range(n) for b in range(a + 1, n) if (a, b) not in set(leitungen)]
    for k in range(max_zusatz + 1):
        for extra in itertools.combinations(frei, k):
            status, _ = existiert(n, fasern, tuple(leitungen) + extra, grenze)
            if status == "ja":
                return "ja", k, extra
            if status == "zeit":
                return "zeit", None, None
    return "nein", None, None


def einfache_wege_bis(n: int, fasern, s: int, t: int, max_spruenge: int) -> list[tuple[int, tuple]]:
    """Wie `einfache_wege`, aber nur Wege mit höchstens `max_spruenge` Fasern (beschnittene Tiefensuche; für die Heuristik bei größeren Netzen)."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for k, (a, b) in enumerate(fasern):
        adj[a].append((b, k))
        adj[b].append((a, k))
    ergebnis = []

    def rek(v, besucht, maske, folge):
        if v == t:
            ergebnis.append((maske, tuple(folge)))
            return
        if len(folge) - 1 >= max_spruenge:
            return
        for u, k in adj[v]:
            if u not in besucht:
                rek(u, besucht | {u}, maske | (1 << k), folge + [u])

    rek(s, {s}, 0, [s])
    return ergebnis


def beste_wegwahl_suche(n: int, fasern, leitungen, kuerzeste_wege, starts: int = 4, seed: int = 1, kandidaten_je_leitung: int = 40, zusatz_spruenge: int = 2):
    """Wegwahl mit möglichst wenigen fatalen Fasern für Instanzen ohne überlebensfähige Wegwahl (Heuristik, NICHT bewiesen minimal).

    Je Leitung werden nur Wege betrachtet, die höchstens `zusatz_spruenge` Fasern mehr haben als ihr kürzester Weg, davon die `kandidaten_je_leitung` mit den wenigsten Fasern
    (der kürzeste Weg ist immer dabei); Koordinatenabstieg (jede Leitung auf den Weg legen, der die
    Zahl fataler Fasern am meisten senkt) vom kürzesten Weg und von `starts` zufälligen Wegwahlen aus. Rückgabe (Zahl fataler Fasern, Wegwahl als Knotenfolgen)."""
    from zsc_rng import SplitMix64

    rng = SplitMix64(seed)
    kand = []
    for e, (u, v) in enumerate(leitungen):
        eigener = tuple(kuerzeste_wege[e])
        alle = einfache_wege_bis(n, fasern, u, v, len(eigener) - 1 + zusatz_spruenge)
        alle.sort(key=lambda mk: (len(mk[1]), mk[1]))
        kurz = alle[:kandidaten_je_leitung]
        if all(f != eigener for _, f in kurz):
            kurz.append(next(mk for mk in alle if mk[1] == eigener))
        kand.append(kurz)

    def bewerte(wahl):
        return len(fatale_masken(n, len(fasern), leitungen, [kand[e][wahl[e]][0] for e in range(len(leitungen))]))

    def abstieg(wahl):
        wahl = list(wahl)
        score = bewerte(wahl)
        verbessert = True
        while verbessert and score > 0:
            verbessert = False
            for e in range(len(leitungen)):
                aktuell = wahl[e]
                for c in range(len(kand[e])):
                    if c == aktuell:
                        continue
                    wahl[e] = c
                    s = bewerte(wahl)
                    if s < score:
                        score, aktuell, verbessert = s, c, True
                wahl[e] = aktuell
        return score, wahl

    start = [next(i for i, (_, f) in enumerate(kand[e]) if f == tuple(kuerzeste_wege[e])) for e in range(len(leitungen))]
    beste = abstieg(start)
    for _ in range(starts):
        if beste[0] == 0:
            break
        zufall = [rng.below(len(kand[e])) for e in range(len(leitungen))]
        ergebnis = abstieg(zufall)
        if ergebnis[0] < beste[0]:
            beste = ergebnis
    return beste[0], [list(kand[e][beste[1][e]][1]) for e in range(len(leitungen))]
