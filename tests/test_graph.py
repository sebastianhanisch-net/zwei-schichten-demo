"""Graphen-Bausteine gegen Handrechnung und gegen vollständiges Durchprobieren (Brückentest über Kantenentfernung, Floyd-Warshall für kürzeste Wege)."""

import itertools
import math

import pytest

import zsc_graph as G
from zsc_rng import SplitMix64


def zufallsgraph(seed: int, n: int, m: int):
    rng = SplitMix64(seed)
    alle = [(i, j) for i in range(n) for j in range(i + 1, n)]
    rng.shuffle(alle)
    return sorted(alle[:m])


def test_komponenten_von_hand():
    assert sorted(map(sorted, G.komponenten(5, [(0, 1), (3, 4)]))) == [[0, 1], [2], [3, 4]]
    assert G.ist_zusammenhaengend(3, [(0, 1), (1, 2)]) and not G.ist_zusammenhaengend(3, [(0, 1)])


def test_bruecken_von_hand():
    assert G.bruecken(4, [(0, 1), (1, 2), (2, 0), (2, 3)]) == [(2, 3)]      # Dreieck mit Anhängsel
    assert G.bruecken(4, [(0, 1), (1, 2), (2, 3), (0, 3)]) == []            # Kreis
    assert G.bruecken(3, [(0, 1), (1, 2)]) == [(0, 1), (1, 2)]              # Weg: jede Kante ist Brücke


@pytest.mark.parametrize("seed", range(60))
def test_bruecken_gleich_vollstaendiges_durchprobieren(seed):
    """Orakel: eine Kante ist Brücke genau dann, wenn ihr Entfernen die Zahl der Komponenten erhöht (Definition)."""
    n = 4 + seed % 5
    kanten = zufallsgraph(seed, n, n + seed % 4)
    ohne = len(G.komponenten(n, kanten))
    erwartet = sorted(k for i, k in enumerate(kanten) if len(G.komponenten(n, kanten[:i] + kanten[i + 1:])) > ohne)
    assert G.bruecken(n, kanten) == erwartet


def test_zweifach_kantenzusammenhaengend():
    assert G.zweifach_kantenzusammenhaengend(4, [(0, 1), (1, 2), (2, 3), (0, 3)])
    assert not G.zweifach_kantenzusammenhaengend(4, [(0, 1), (1, 2), (2, 0), (2, 3)])      # Brücke
    assert not G.zweifach_kantenzusammenhaengend(4, [(0, 1), (2, 3)])                      # nicht zusammenhängend


def test_sprungmatrix_von_hand():
    h = G.sprungmatrix(4, [(0, 1), (1, 2)])
    assert h[0] == [0, 1, 2, -1] and h[2] == [2, 1, 0, -1] and h[3] == [-1, -1, -1, 0]


def test_abstand_ist_pythagoras():
    assert G.abstand(((0.0, 0.0), (3.0, 4.0)), 0, 1) == 5.0


def floyd_warshall(n, fasern, laengen):
    d = [[0.0 if i == j else math.inf for j in range(n)] for i in range(n)]
    for (i, j), w in zip(fasern, laengen):
        d[i][j] = d[j][i] = min(d[i][j], w)
    for k, i, j in itertools.product(range(n), repeat=3):
        d[i][j] = min(d[i][j], d[i][k] + d[k][j])
    return d


@pytest.mark.parametrize("seed", range(40))
def test_kuerzester_weg_hat_die_laenge_von_floyd_warshall(seed):
    n = 6 + seed % 4
    rng = SplitMix64(1000 + seed)
    fasern = zufallsgraph(500 + seed, n, n + 3)
    while not G.ist_zusammenhaengend(n, fasern):
        fasern = zufallsgraph(rng.below(10**6), n, n + 3)
    laengen = [1.0 + rng.random() for _ in fasern]
    d = floyd_warshall(n, fasern, laengen)
    index = {e: k for k, e in enumerate(fasern)}
    for s, t in itertools.combinations(range(n), 2):
        weg = G.kuerzester_weg(n, fasern, laengen, s, t)
        assert weg[0] == s and weg[-1] == t and len(set(weg)) == len(weg)
        gesamt = sum(laengen[index[(min(a, b), max(a, b))]] for a, b in zip(weg, weg[1:]))
        assert gesamt == pytest.approx(d[s][t], rel=1e-12)


def test_gleichstand_hat_eine_feste_regel():
    """Quadrat mit gleich langen Fasern: von 0 nach 2 gibt es zwei gleich kurze Wege; die Regel (streng kleiner, Reihenfolge nach Knotennummer) wählt immer denselben."""
    fasern = [(0, 1), (0, 3), (1, 2), (2, 3)]
    laengen = [1.0, 1.0, 1.0, 1.0]
    wege = {tuple(G.kuerzester_weg(4, fasern, laengen, 0, 2)) for _ in range(5)}
    assert wege == {(0, 1, 2)}
    assert tuple(G.kuerzester_weg(4, fasern, laengen, 2, 0)) == (2, 1, 0)


def test_kein_weg_in_unzusammenhaengendem_p():
    with pytest.raises(ValueError):
        G.kuerzester_weg(4, [(0, 1), (2, 3)], [1.0, 1.0], 0, 3)
