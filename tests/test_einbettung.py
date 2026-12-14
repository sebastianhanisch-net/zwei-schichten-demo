"""Einbettung und Prüfer: kürzeste Wegwahl, fatale Fasern, Teile nach dem Ausfall, Faserbelastung; an Handbeispielen und gegen den unabhängigen zweiten Prüfer."""

import pytest

import zsc_constants as C
import zsc_einbettung as E
import zsc_instanzen as I
import zsc_pruefer as PR
from helpers import fatale_nach_definition, zusammenhaengend_bfs


def maske(netz, wege):
    index = E.faser_index(netz.fasern)
    return [sum(1 << f for f in E.weg_fasern(w, index)) for w in wege]


def test_kuerzeste_wegwahl_der_handbeispiele(hand):
    """Von Hand: P = Kreis 0-1-2-3-4-5 mit Längen 2,2,2,2,2,3 (Kante 0-5) und Sehnen 0-3, 1-4 der Länge 4; 0-5 direkt (3) schlägt 0-1-2-3-4-5; 1-3 geht über 2 (4 = 2+2, Gleichstand mit nichts Kürzerem)."""
    l1 = hand["L1"]
    wege = E.kuerzeste_wegwahl(l1)
    assert wege[l1.leitungen.index((0, 5))] == [0, 5]
    assert wege[l1.leitungen.index((1, 3))] == [1, 2, 3]
    assert wege[l1.leitungen.index((1, 4))] == [1, 4]                  # Sehne der Länge 4 schlägt 1-2-3-4 (6)
    assert [len(w) for w, k in zip(wege, l1.leitungen) if k in C.HAND_FASERN] == [2] * sum(1 for k in l1.leitungen if k in C.HAND_FASERN)


def test_l3_ist_auf_den_fasern_und_ueberlebensfaehig(hand):
    l3 = hand["L3"]
    wege = E.kuerzeste_wegwahl(l3)
    assert all(len(w) == 2 for w in wege)
    assert E.fatale_fasern(l3.n, l3.fasern, l3.leitungen, wege) == []
    assert E.ist_ueberlebensfaehig(l3, wege)
    assert E.faser_belastung(l3, wege) == [1, 1, 1, 1, 1, 1, 0, 0]


def test_fatale_fasern_von_hand_l1_l2(hand):
    """Kürzeste Wegwahl: L1 hat 2 fatale Fasern, L2 hat 5 (Handrechnung im Docstring von test_handwerte.py)."""
    for name, erwartet in (("L1", 2), ("L2", 5)):
        netz = hand[name]
        assert len(E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, E.kuerzeste_wegwahl(netz))) == erwartet


def test_teile_nach_ausfall_und_belastung_von_hand():
    """Dreieck 0-1-2 als Fasern, L = Dreieck, Leitung 0-2 geht über 0-1-2 (Umweg): Fällt Faser 0-1 aus, fallen Leitung 0-1 und 0-2 weg; Knoten 0 hängt allein."""
    fasern = ((0, 1), (0, 2), (1, 2))
    netz = I.Netz(3, fasern, fasern, ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))
    wege = [[0, 1], [0, 1, 2], [1, 2]]
    assert E.faser_belastung(netz, wege) == [2, 0, 2]
    assert sorted(map(sorted, E.teile_nach_ausfall(netz, wege, 0))) == [[0], [1, 2]]
    assert E.fatale_fasern(3, fasern, fasern, wege) == [0, 2]


def test_dreieck_n3_jede_leitung_auf_ihrer_faser_ist_ueberlebensfaehig(dreieck):
    wege = E.kuerzeste_wegwahl(dreieck)
    assert wege == [[0, 1], [0, 2], [1, 2]]
    assert E.ist_ueberlebensfaehig(dreieck, wege)


@pytest.mark.parametrize("seed", range(80))
def test_beide_pruefer_stimmen_ueberein(seed):
    """Zufällige Netze, kürzeste Wegwahl: `zsc_einbettung` (Union-Find, Nummern) und `zsc_pruefer` (Breitensuche, Knotenpaare) nennen dieselben fatalen Fasern."""
    netz = I.erzeuge_netz(6 + seed % 5, 3 + seed % 2, seed % 3, list(I.BESCHRIFTUNGEN)[seed % len(I.BESCHRIFTUNGEN)], 100 + seed)
    wege = E.kuerzeste_wegwahl(netz)
    fatal = E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, wege)
    gueltig, ueb, paare = PR.pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, wege)
    assert gueltig and ueb == (not fatal)
    assert sorted(paare) == sorted(netz.fasern[f] for f in fatal)
    assert fatal == fatale_nach_definition(netz.n, len(netz.fasern), netz.leitungen, maske(netz, wege))


def test_pruefer_erkennt_ungueltige_wegwahlen(hand):
    l3 = hand["L3"]
    wege = [list(w) for w in E.kuerzeste_wegwahl(l3)]
    assert PR.pruefe_wegwahl(6, l3.fasern, l3.leitungen, wege)[:2] == (True, True)
    kaputt = [list(w) for w in wege]
    kaputt[0] = [0, 2]                                                  # keine Faser 0-2
    assert PR.pruefe_wegwahl(6, l3.fasern, l3.leitungen, kaputt)[0] is False
    falsch_ende = [list(w) for w in wege]
    falsch_ende[0] = [0, 5]
    assert PR.pruefe_wegwahl(6, l3.fasern, l3.leitungen, falsch_ende)[0] is False
    assert PR.pruefe_wegwahl(6, l3.fasern, l3.leitungen, wege[:-1])[0] is False


def test_bfs_helfer_ist_selbst_geprueft():
    assert zusammenhaengend_bfs(3, [(0, 1), (1, 2)]) and not zusammenhaengend_bfs(3, [(0, 1)])


def test_ausfall_ohne_leitung_darueber_aendert_nichts(hand):
    """Eine Faser, über die keine Leitung läuft (hier die Sehnen bei L3), ist nie fatal und zerlegt nichts."""
    l3 = hand["L3"]
    wege = E.kuerzeste_wegwahl(l3)
    for f in (6, 7):
        assert len(E.teile_nach_ausfall(l3, wege, f)) == 1
