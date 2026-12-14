"""Erfundene Netze: physisches Netz P (Fasern) und logisches Netz L (Leitungen) auf denselben n Knoten.

Alle Netze sind erfunden; jede Funktion bekommt ihren Zufall als SplitMix64-Generator (`zsc_rng`) oder erzeugt ihn aus Zufalls-Seeds.

P: `erzeuge_p_geo` (Kürzeste-Kanten-Netz: Punkte im Einheitsquadrat, kürzester Spannbaum, dann die kürzesten fehlenden Kanten bis brückenfrei und bis zur
Kantenzahl round(n·Grad/2)) oder `erzeuge_p_zufall` (Zufallskanten, bis 2-kantenzusammenhängend).
L: `erzeuge_l_zufall`, `erzeuge_l_geo` (Ring als kurze Rundreise plus Sehnen), `erzeuge_l_mix` (geografisch, dann ein Anteil der Knoten untereinander
vertauscht) und `erzeuge_l_express` (Schnellleitungen: Sehnen zu Knoten mit zwei Sprüngen Abstand in P)."""

from dataclasses import dataclass

import zsc_graph as G
from zsc_rng import SplitMix64


@dataclass(frozen=True)
class Netz:
    """Ein Paar (P, L): Fasern und Leitungen als sortierte Kantenpaare, dazu die Punkte der Knoten im Einheitsquadrat."""
    n: int
    fasern: tuple
    leitungen: tuple
    punkte: tuple
    eigene_laengen: tuple | None = None      # feste Faserlängen (Handbeispiel); sonst die Luftlinie der Punkte

    @property
    def laengen(self) -> list[float]:
        if self.eigene_laengen is not None:
            return list(self.eigene_laengen)
        return G.faserlaengen(self.punkte, self.fasern)

    @property
    def anteil_auf_fasern(self) -> float:
        """Anteil der Leitungen, die selbst eine Faser sind (Zähler: Leitungen in P, Nenner: alle Leitungen)."""
        return len(set(self.fasern) & set(self.leitungen)) / len(self.leitungen)


# Beschriftung von L: Name -> (Art, q, mu). q = Wahrscheinlichkeit, mit der eine Sehne aus allen Paaren statt aus nahen Paaren gezogen wird.
BESCHRIFTUNGEN = {
    "geo_q0": ("geo", 0.0, 0.0),
    "geo_q25": ("geo", 0.25, 0.0),
    "geo_q100": ("geo", 1.0, 0.0),
    "mix25": ("mix", 0.25, 0.25),
    "mix50": ("mix", 0.25, 0.5),
    "mix75": ("mix", 0.25, 0.75),
    "zufall": ("zufall", 0.0, 0.0),
    "express": ("express", 0.0, 0.0),
}
BESCHRIFTUNG_CODE = {name: i for i, name in enumerate(BESCHRIFTUNGEN)}


def leitungszahl(n: int, dichte_nr: int) -> int:
    """Zahl der Leitungen: Stufe 0 = nur der Ring (n), Stufe 1 = n + round(0,22 n), Stufe 2 = ceil(1,5 n); rein ganzzahlig gerechnet."""
    if dichte_nr == 0:
        return n
    if dichte_nr == 1:
        return n + (22 * n + 50) // 100
    if dichte_nr == 2:
        return (3 * n + 1) // 2
    raise ValueError("Dichtestufe muss 0, 1 oder 2 sein")


def l_seed(seed_p: int, dichte_nr: int, beschriftung: str) -> int:
    """Seed des Zufallsstroms von L: je (P, Dichte, Beschriftung) ein eigener Strom, P selbst hängt nur an seed_p (gepaarte Vergleiche)."""
    return seed_p * 1000 + 100 * dichte_nr + BESCHRIFTUNG_CODE[beschriftung]


def _punkte(n: int, rng: SplitMix64) -> list[tuple[float, float]]:
    return [(rng.random(), rng.random()) for _ in range(n)]


def _ziehe(rng: SplitMix64, items: list, k: int) -> list:
    tmp = list(items)
    rng.shuffle(tmp)
    return tmp[:k]


def erzeuge_p_zufall(n: int, grad: int, rng: SplitMix64, max_versuche: int = 200000):
    """P mit round(n·Grad/2) Zufallskanten, so lange gezogen, bis P 2-kantenzusammenhängend ist. Rückgabe (Fasern, Punkte)."""
    m = int(round(n * grad / 2.0))
    punkte = _punkte(n, rng)
    alle = [(i, j) for i in range(n) for j in range(i + 1, n)]
    for _ in range(max_versuche):
        kanten = sorted(_ziehe(rng, alle, m))
        if G.zweifach_kantenzusammenhaengend(n, kanten):
            return tuple(kanten), tuple(punkte)
    raise RuntimeError("kein 2-kantenzusammenhängendes P gefunden")


def erzeuge_p_geo(n: int, grad: int, rng: SplitMix64):
    """Kürzeste-Kanten-Netz. Rückgabe (Fasern, Punkte). Brückenfrei; hat mindestens round(n·Grad/2) Kanten (mehr nur, wenn die Brückenfreiheit erst darüber erreicht wird)."""
    m = int(round(n * grad / 2.0))
    punkte = _punkte(n, rng)
    paare = sorted((G.abstand(punkte, i, j), i, j) for i in range(n) for j in range(i + 1, n))
    kanten = []
    eltern = list(range(n))
    for _, i, j in paare:                     # Kruskal: kürzester Spannbaum
        ri, rj = G.uf_find(eltern, i), G.uf_find(eltern, j)
        if ri != rj:
            eltern[ri] = rj
            kanten.append((i, j))
    haben = set(kanten)
    while True:
        aktuell = G.bruecken_zahl(n, sorted(haben))
        if aktuell == 0:
            break
        for _, i, j in paare:                 # die kürzeste fehlende Kante, die die Brückenzahl senkt
            if (i, j) in haben:
                continue
            if G.bruecken_zahl(n, sorted(haben | {(i, j)})) < aktuell:
                haben.add((i, j))
                break
        else:
            raise RuntimeError("keine brückensenkende Kante")
    for _, i, j in paare:                     # danach die kürzesten fehlenden Kanten bis zur Zielzahl
        if len(haben) >= m:
            break
        haben.add((i, j))
    return tuple(sorted(haben)), tuple(punkte)


def erzeuge_l_zufall(n: int, ml: int, rng: SplitMix64) -> tuple:
    """Zufällig beschriftetes, 2-kantenzusammenhängendes L mit genau ml Kanten (Ohrenzerlegung mit ml-n+1 Ohren, Knoten zufällig gemischt)."""
    k = ml - n + 1
    if k < 1 or n < 3:
        raise ValueError("L braucht n >= 3 Knoten und mindestens n Leitungen")
    while True:
        c0 = n if k == 1 else 3 + rng.below(n - 2)        # Länge des ersten Kreises
        rest = n - c0
        ohren = [0] * max(k - 1, 0)                       # neue Knoten je weiterem Ohr
        if k > 1:
            for _ in range(rest):
                ohren[rng.below(k - 1)] += 1
        marken = list(range(n))
        rng.shuffle(marken)
        benutzt = marken[:c0]
        frei = marken[c0:]
        kanten = set()
        for i in range(c0):
            a, b = benutzt[i], benutzt[(i + 1) % c0]
            kanten.add((min(a, b), max(a, b)))
        gut = True
        for t in ohren:
            if t == 0:                                    # Sehne zwischen zwei vorhandenen Knoten
                versuche = 0
                while True:
                    a = benutzt[rng.below(len(benutzt))]
                    b = benutzt[rng.below(len(benutzt))]
                    versuche += 1
                    if a != b and (min(a, b), max(a, b)) not in kanten:
                        kanten.add((min(a, b), max(a, b)))
                        break
                    if versuche > 200:
                        gut = False
                        break
                if not gut:
                    break
            else:                                         # Kette über t neue Knoten zwischen zwei verschiedenen vorhandenen
                a = benutzt[rng.below(len(benutzt))]
                b = a
                while b == a:
                    b = benutzt[rng.below(len(benutzt))]
                neu = [frei.pop() for _ in range(t)]
                kette = [a] + neu + [b]
                for x, y in zip(kette, kette[1:]):
                    kanten.add((min(x, y), max(x, y)))
                benutzt = benutzt + neu
        if not gut or len(kanten) != ml or len(benutzt) != n:
            continue
        ergebnis = sorted(kanten)
        if G.zweifach_kantenzusammenhaengend(n, ergebnis):
            return tuple(ergebnis)


def kurze_rundreise(n: int, kosten, rng: SplitMix64) -> list[int]:
    """Kurze Rundreise nach `kosten`: Nächster-Nachbar-Start an einem zufälligen Knoten, dann 2-opt bis zum lokalen Optimum."""
    start = rng.below(n)
    reise = [start]
    uebrig = set(range(n)) - {start}
    while uebrig:
        nxt = min(uebrig, key=lambda v: (kosten[reise[-1]][v], v))
        reise.append(nxt)
        uebrig.remove(nxt)
    besser = True
    while besser:
        besser = False
        for i in range(n - 1):
            for j in range(i + 2, n):
                if i == 0 and j == n - 1:
                    continue
                a, b = reise[i], reise[i + 1]
                c, d = reise[j], reise[(j + 1) % n]
                if kosten[a][c] + kosten[b][d] < kosten[a][b] + kosten[c][d] - 1e-12:
                    reise[i + 1:j + 1] = reise[i + 1:j + 1][::-1]
                    besser = True
    return reise


def erzeuge_l_geo(n: int, ml: int, q: float, fasern, punkte, rng: SplitMix64, express: bool = False) -> tuple:
    """Geografisch beschriftetes L. Ring = kurze Rundreise nach (Sprungzahl in P + Luftlinie). Jede der ml-n Sehnen wird einzeln gezogen: mit
    Wahrscheinlichkeit q gleichverteilt aus allen übrigen Knotenpaaren, sonst aus den übrigen Paaren mit höchstens 2 Sprüngen in P (gibt es keins, aus allen).
    express=True (Schnellleitungen): Paare mit genau einem Sprung (Leitung = Faser) kosten beim Ring +100 und werden bei den nahen Sehnen ausgeschlossen
    (nahe heißt dann genau 2 Sprünge). Im Mittel sind trotzdem etwa 5 % der Leitungen Fasern (Fallback auf alle Paare)."""
    sprung = G.sprungmatrix(n, fasern)
    kosten = [[sprung[i][j] + G.abstand(punkte, i, j) + (100.0 if (express and sprung[i][j] == 1) else 0.0) for j in range(n)] for i in range(n)]
    reise = kurze_rundreise(n, kosten, rng)
    kanten = {(min(reise[i], reise[(i + 1) % n]), max(reise[i], reise[(i + 1) % n])) for i in range(n)}
    alle = [(i, j) for i in range(n) for j in range(i + 1, n)]
    for _ in range(ml - n):
        rest = [e for e in alle if e not in kanten]
        nah = [e for e in rest if (sprung[e[0]][e[1]] == 2 if express else sprung[e[0]][e[1]] <= 2)]
        pool = rest if (rng.random() < q or not nah) else nah
        kanten.add(pool[rng.below(len(pool))])
    return tuple(sorted(kanten))


def erzeuge_l_mix(n: int, ml: int, q: float, mu: float, fasern, punkte, rng: SplitMix64) -> tuple:
    """Zwischenstufe zwischen geografisch und zufällig: erst `erzeuge_l_geo`, dann werden round(mu·n) zufällig gewählte Knoten untereinander umbeschriftet
    (zufällige Permutation dieser Knoten; die Form von L bleibt, nur die Lage zu P ändert sich)."""
    geo = erzeuge_l_geo(n, ml, q, fasern, punkte, rng)
    k = int(round(mu * n))
    gewaehlt = _ziehe(rng, list(range(n)), k)
    perm = list(gewaehlt)
    rng.shuffle(perm)
    abb = {i: i for i in range(n)}
    for a, b in zip(gewaehlt, perm):
        abb[a] = b
    return tuple(sorted((min(abb[u], abb[v]), max(abb[u], abb[v])) for u, v in geo))


def erzeuge_p(n: int, grad: int, seed_p: int, p_typ: str = "geo"):
    """(Fasern, Punkte) des Netzes P zu einem Seed. p_typ: "geo" (Kürzeste-Kanten-Netz) oder "zufall" (Zufallskanten)."""
    rng = SplitMix64(seed_p)
    return erzeuge_p_geo(n, grad, rng) if p_typ == "geo" else erzeuge_p_zufall(n, grad, rng)


def erzeuge_l(n: int, ml: int, beschriftung: str, fasern, punkte, seed_l: int) -> tuple:
    """Leitungen zu einer Beschriftung (Schlüssel aus BESCHRIFTUNGEN) und einem Seed des L-Stroms."""
    art, q, mu = BESCHRIFTUNGEN[beschriftung]
    rng = SplitMix64(seed_l)
    if art == "zufall":
        return erzeuge_l_zufall(n, ml, rng)
    if art == "geo":
        return erzeuge_l_geo(n, ml, q, fasern, punkte, rng)
    if art == "mix":
        return erzeuge_l_mix(n, ml, q, mu, fasern, punkte, rng)
    return erzeuge_l_geo(n, ml, 0.0, fasern, punkte, rng, express=True)


def erzeuge_netz(n: int, grad: int, dichte_nr: int, beschriftung: str, seed_p: int, p_typ: str = "geo") -> Netz:
    """Das Paar (P, L) zu den Reglern: P hängt nur an (n, Grad, seed_p, p_typ), L zusätzlich an Dichte und Beschriftung."""
    fasern, punkte = erzeuge_p(n, grad, seed_p, p_typ)
    ml = leitungszahl(n, dichte_nr)
    leitungen = erzeuge_l(n, ml, beschriftung, fasern, punkte, l_seed(seed_p, dichte_nr, beschriftung))
    return Netz(n, fasern, leitungen, punkte)
