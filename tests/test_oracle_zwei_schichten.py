"""Orakel-Tests: ein unabhängiger Rechenweg (tests/helpers.py: Permutationen statt Tiefensuche, Breitensuche, Definition statt Schnittform) gegen die Module der Demo.

Geprüft werden Größen, die aus der DEFINITION neu bestimmt werden: die Zahl der überlebensfähigen Wegwahlen, die Existenzfrage, die fatalen Fasern und die Schnittform
(überlebensfähig genau dann, wenn alle Schnittbedingungen (S, f) erfüllt sind)."""

import itertools

import pytest

import zsc_aufzaehlung as AU
import zsc_einbettung as E
import zsc_graph as G
import zsc_instanzen as I
import zsc_modell as M
from helpers import (
    alle_wegwahlen,
    bedingung_erfuellt,
    existiert_nach_definition,
    fatale_nach_definition,
    schnitt_bedingungen,
    wege_permutation,
    zaehle_nach_definition,
)
from zsc_rng import SplitMix64


def kleines_netz(seed: int):
    """Zufälliges kleines Paar (P, L): n = 4 oder 5, P brückenfrei, L 2-kantenzusammenhängend, kein doppelter Eintrag."""
    n = 4 + seed % 2
    rng = SplitMix64(seed + 777)
    alle = [(i, j) for i in range(n) for j in range(i + 1, n)]
    while True:
        liste = list(alle)
        rng.shuffle(liste)
        p = sorted(liste[: n + 1 + rng.below(2)])
        liste = list(alle)
        rng.shuffle(liste)
        leit = sorted(liste[: n + rng.below(2)])
        if G.zweifach_kantenzusammenhaengend(n, p) and G.zweifach_kantenzusammenhaengend(n, leit):
            return n, tuple(p), tuple(leit)


@pytest.mark.parametrize("seed", range(40))
def test_einfache_wege_gleich_permutationen(seed):
    n, fasern, _ = kleines_netz(seed)
    for s, t in itertools.combinations(range(n), 2):
        assert sorted(AU.einfache_wege(n, fasern, s, t)) == sorted(wege_permutation(n, fasern, s, t))


@pytest.mark.parametrize("seed", range(40))
def test_zahl_der_ueberlebensfaehigen_wegwahlen_nach_definition(seed):
    n, fasern, leit = kleines_netz(seed)
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(n, fasern, leit, 5_000_000)
    assert (alle, ueb) == zaehle_nach_definition(n, fasern, leit)


@pytest.mark.parametrize("seed", range(40))
def test_programm_sagt_ja_oder_nein_wie_die_definition(seed):
    n, fasern, leit = kleines_netz(seed)
    soll = "ja" if existiert_nach_definition(n, fasern, leit) else "nein"
    assert M.suche_wegwahl(n, fasern, leit, 30.0).status == soll
    assert AU.existiert(n, fasern, leit, AU.Grenze(5_000_000))[0] == soll


@pytest.mark.parametrize("seed", range(25))
def test_schnittform_ist_aequivalent_zur_definition(seed):
    """Überlebensfähig ⇔ jede Bedingung „in δ(S) läuft mindestens eine Leitung nicht über f“ ist erfüllt (S mit Knoten 0, alle Fasern)."""
    n, fasern, leit = kleines_netz(seed)
    bedingungen = schnitt_bedingungen(n, len(fasern), leit)
    for wahl in itertools.islice(alle_wegwahlen(n, fasern, leit), 400):
        masken = [m for m, _ in wahl]
        nach_definition = not fatale_nach_definition(n, len(fasern), leit, masken)
        nach_schnitten = all(bedingung_erfuellt(masken, b) for b in bedingungen)
        assert nach_definition == nach_schnitten


@pytest.mark.parametrize("seed", range(60))
def test_kuerzeste_wegwahl_ueberlebensfaehig_dann_existiert_eine(seed):
    """Aus (a) nicht erfüllt folgt (b) nicht erfüllt: ist die kürzeste Wegwahl überlebensfähig, sagt das Programm „ja“ (Monotonie der Aussagen, an 60 Netzen n = 6 bis 8)."""
    netz = I.erzeuge_netz(6 + seed % 3, 3, seed % 3, list(I.BESCHRIFTUNGEN)[seed % len(I.BESCHRIFTUNGEN)], 31000 + seed)
    if E.ist_ueberlebensfaehig(netz, E.kuerzeste_wegwahl(netz)):
        assert M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 20.0).status == "ja"


def test_mehr_leitungen_koennen_nicht_schaden_nur_zusatzleitungen_mit_wegwahl():
    """Monotonie: Ist (P, L) überlebensfähig einbettbar, dann auch (P, L plus eine Leitung): die neue Leitung bekommt irgendeinen Weg, die alten behalten ihren."""
    n, fasern, leit = 5, ((0, 1), (1, 2), (2, 3), (3, 4), (0, 4), (0, 2)), ((0, 1), (1, 2), (2, 3), (3, 4), (0, 4))
    assert existiert_nach_definition(n, fasern, leit)
    for extra in ((0, 2), (0, 3), (1, 3), (1, 4), (2, 4)):
        assert existiert_nach_definition(n, fasern, tuple(sorted(leit + (extra,))))


@pytest.mark.parametrize("name", ["L2", "L3"])
def test_ring_ueberlebensfaehig_genau_wenn_die_wege_kantendisjunkt_sind(hand, name):
    """Ist L ein Ring, ist eine Wegwahl genau dann überlebensfähig, wenn keine Faser auf zwei Wegen liegt (kantendisjunkte Wege): über alle 27 000 bzw. 15 625 Wegwahlen."""
    netz = hand[name]
    listen = [wege_permutation(netz.n, netz.fasern, u, v) for u, v in netz.leitungen]
    abweichungen = 0
    gezaehlt = 0
    for wahl in itertools.product(*listen):
        masken = [m for m, _ in wahl]
        disjunkt = all(not (a & b) for a, b in itertools.combinations(masken, 2))
        ueb = not fatale_nach_definition(netz.n, len(netz.fasern), netz.leitungen, masken)
        abweichungen += ueb != disjunkt
        gezaehlt += 1
    assert gezaehlt == {"L2": 27000, "L3": 15625}[name]
    assert abweichungen == 0
