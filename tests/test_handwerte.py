"""Handwerte: die drei Handbeispiele und die kleinsten Fälle, an denen jede Zahl von Hand nachrechenbar ist.

Netz P (6 Knoten, 8 Fasern): Kreis 0-1-2-3-4-5-0 mit Längen 2, 2, 2, 2, 2 und 3 (Kante 0-5) und die Sehnen 0-3 und 1-4 (Länge 4). Die Aufzählung aller
einfachen Wege je Leitung (Produkt über die Leitungen) ergibt 15 625 Wegwahlen für L3 (6 Leitungen), 78 125 für L1 (7 Leitungen) und 27 000 für L2.
* L3 = Außenring (jede Leitung ist eine Faser): überlebensfähig ist nur die Wegwahl, in der jede Leitung auf ihrer Faser bleibt: 1 von 15 625.
* L1 = Außenring ohne 3-4 plus die Leitungen 1-3, 1-4: die kürzeste Wegwahl hat 2 fatale Fasern, es gibt aber 12 überlebensfähige von 78 125.
* L2 = Ring 0-1-3-5-4-2-0 (nur Leitung 0-1 und 4-5 sind Fasern): 27 000 Wegwahlen, keine überlebensfähige; mindestens 2 fatale Fasern bei jeder Wegwahl; die Zusatzleitung 0-3 genügt (eine Zusatzleitung).
Kleinste Fälle: n = 4, Ring 0-2-1-3 über dem Kreis 0-1-2-3: 0 von 16 Wegwahlen, eine Zusatzleitung genügt; n = 5, Pentagramm über dem Fünfeck: 0 von 32, zwei Zusatzleitungen."""

import pytest

import zsc_aufzaehlung as AU
import zsc_constants as C
import zsc_einbettung as E
import zsc_modell as M


def test_l3_eine_von_15625(hand):
    n = hand["L3"]
    alle, ueb, erste = AU.zaehle_ueberlebensfaehige(n.n, n.fasern, n.leitungen, 5_000_000)
    assert (alle, ueb) == (15625, 1)
    assert [list(w) for w in erste] == [list(w) for w in E.kuerzeste_wegwahl(n)]       # die eine überlebensfähige ist die kürzeste


def test_l1_zwoelf_von_78125_und_kuerzeste_faellt_durch(hand):
    n = hand["L1"]
    alle, ueb, erste = AU.zaehle_ueberlebensfaehige(n.n, n.fasern, n.leitungen, 5_000_000)
    assert (alle, ueb) == (78125, 12)
    assert E.fatale_fasern(n.n, n.fasern, n.leitungen, E.kuerzeste_wegwahl(n))
    assert E.fatale_fasern(n.n, n.fasern, n.leitungen, [list(w) for w in erste]) == []


def test_l2_keine_von_27000_und_mindestens_zwei_fatale(hand):
    n = hand["L2"]
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(n.n, n.fasern, n.leitungen, 5_000_000)
    assert (alle, ueb) == (27000, 0)
    kleinste, wege = AU.wenigste_fatale(n.n, n.fasern, n.leitungen, 5_000_000)
    assert kleinste == 2
    assert len(E.fatale_fasern(n.n, n.fasern, n.leitungen, [list(w) for w in wege])) == 2


def test_l2_eine_zusatzleitung_genuegt(hand):
    n = hand["L2"]
    status, k, extra = AU.kleinste_zusatzzahl(n.n, n.fasern, n.leitungen, 2, 5_000_000)
    assert (status, k) == ("ja", 1) and len(extra) == 1
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(n.n, n.fasern, tuple(sorted(tuple(n.leitungen) + ((0, 3),))), 5_000_000)
    assert ueb == 6                               # mit der Zusatzleitung 0-3: 6 überlebensfähige Wegwahlen (Aufzählung)


@pytest.mark.parametrize("name,erwartet", [("L3", "ja"), ("L1", "ja"), ("L2", "nein")])
def test_programm_stimmt_mit_der_aufzaehlung_ueberein(hand, name, erwartet):
    n = hand[name]
    s = M.suche_wegwahl(n.n, n.fasern, n.leitungen, 20.0)
    assert s.status == erwartet
    if erwartet == "ja":
        assert E.fatale_fasern(n.n, n.fasern, n.leitungen, [list(w) for w in s.wege]) == []


def test_n4_ring_ueber_dem_kreis_0_von_16_und_eine_zusatzleitung():
    fasern = ((0, 1), (0, 3), (1, 2), (2, 3))               # Kreis 0-1-2-3-0
    leitungen = ((0, 1), (0, 2), (1, 3), (2, 3))            # Ring 0-2-1-3-0
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(4, fasern, leitungen)
    assert (alle, ueb) == (16, 0)
    assert AU.kleinste_zusatzzahl(4, fasern, leitungen, 2)[:2] == ("ja", 1)


def test_n5_pentagramm_ueber_dem_fuenfeck_0_von_32_und_zwei_zusatzleitungen():
    fasern = ((0, 1), (0, 4), (1, 2), (2, 3), (3, 4))
    leitungen = ((0, 2), (0, 3), (1, 3), (1, 4), (2, 4))
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(5, fasern, leitungen)
    assert (alle, ueb) == (32, 0)
    status, k, _ = AU.kleinste_zusatzzahl(5, fasern, leitungen, 3)
    assert (status, k) == ("ja", 2)


def test_c7_hoch_2_mit_dreierschritten_ist_ueberlebensfaehig():
    """Gegenbeispiel zur Behauptung „ein Ring ist nur einbettbar, wenn fast alle seine Leitungen Fasern sind“: P = C7² (Grad 4, 14 Fasern), L = Ring in Dreierschritten (keine Leitung ist eine Faser)."""
    n = 7
    fasern = tuple(sorted({(min(i, (i + d) % n), max(i, (i + d) % n)) for i in range(n) for d in (1, 2)}))
    leitungen = tuple(sorted({(min(i, (i + 3) % n), max(i, (i + 3) % n)) for i in range(n)}))
    assert len(fasern) == 14 and len(leitungen) == 7 and not set(fasern) & set(leitungen)
    s = M.suche_wegwahl(n, fasern, leitungen, 20.0)
    assert s.status == "ja"
    wege = [list(w) for w in s.wege]
    assert E.fatale_fasern(n, fasern, leitungen, wege) == []
    index = E.faser_index(fasern)
    benutzt = [f for w in wege for f in E.weg_fasern(w, index)]
    assert len(benutzt) == len(set(benutzt)) <= len(fasern)           # Ring: kantendisjunkte Wege, Summe der Weglängen höchstens 14


def test_hand_konstanten_passen_zu_den_docstrings():
    assert len(C.HAND_FASERN) == len(C.HAND_LAENGEN) == 8
    assert [len(C.HAND_L[k]) for k in ("L1", "L2", "L3")] == [7, 6, 6]
    assert sum(1 for k in C.HAND_L["L3"] if k in C.HAND_FASERN) == 6
    assert sum(1 for k in C.HAND_L["L2"] if k in C.HAND_FASERN) == 2
