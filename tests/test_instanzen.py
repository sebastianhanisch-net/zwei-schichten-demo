"""Erzeuger der erfundenen Netze: Eigenschaften (brückenfreies P, 2-kantenzusammenhängendes L mit genau mL Kanten), Festlegung durch den Seed, Paarung über Beschriftungen."""

import pytest

import zsc_graph as G
import zsc_instanzen as I


@pytest.mark.parametrize("n", [6, 7, 8, 9, 10, 12])
def test_leitungszahl_stufen(n):
    assert I.leitungszahl(n, 0) == n
    assert n < I.leitungszahl(n, 1) < I.leitungszahl(n, 2)
    assert I.leitungszahl(n, 2) == -(-3 * n // 2)          # aufgerundet 1,5 n
    assert I.leitungszahl(n, 1) - n == int(0.22 * n + 0.5)


def test_leitungszahl_der_messreihen():
    assert [I.leitungszahl(8, d) for d in (0, 1, 2)] == [8, 10, 12]
    assert [I.leitungszahl(10, d) for d in (0, 1, 2)] == [10, 12, 15]
    assert [I.leitungszahl(12, d) for d in (0, 1, 2)] == [12, 15, 18]
    with pytest.raises(ValueError):
        I.leitungszahl(8, 3)


@pytest.mark.parametrize("p_typ", ["geo", "zufall"])
@pytest.mark.parametrize("n,grad", [(6, 3), (8, 4), (10, 3), (10, 4), (12, 3)])
def test_p_ist_zusammenhaengend_und_brueckenfrei(n, grad, p_typ):
    for seed in range(12):
        fasern, punkte = I.erzeuge_p(n, grad, 100 + seed, p_typ)
        assert G.zweifach_kantenzusammenhaengend(n, fasern)
        assert all(a < b for a, b in fasern) and list(fasern) == sorted(set(fasern))
        assert len(fasern) >= round(n * grad / 2) and len(punkte) == n
        if p_typ == "zufall":
            assert len(fasern) == round(n * grad / 2)


@pytest.mark.parametrize("beschr", list(I.BESCHRIFTUNGEN))
@pytest.mark.parametrize("n", [6, 8, 10])
def test_l_ist_2_kantenzusammenhaengend_mit_genau_ml_kanten(beschr, n):
    for dichte in (0, 1, 2):
        for seed in range(8):
            netz = I.erzeuge_netz(n, 3, dichte, beschr, 9000 + seed)
            assert len(netz.leitungen) == I.leitungszahl(n, dichte) == len(set(netz.leitungen))
            assert G.zweifach_kantenzusammenhaengend(n, netz.leitungen)
            assert all(a < b < n for a, b in netz.leitungen)


def test_gleicher_seed_gleiches_netz_und_anderer_seed_anderes_netz():
    a = I.erzeuge_netz(10, 4, 1, "zufall", 5)
    b = I.erzeuge_netz(10, 4, 1, "zufall", 5)
    c = I.erzeuge_netz(10, 4, 1, "zufall", 6)
    assert a == b and a != c


def test_p_haengt_nur_am_seed_nicht_an_der_beschriftung():
    """Gepaarte Vergleiche: dieselben Fasern und Punkte für jede Beschriftung und Dichte, nur L ändert sich."""
    netze = [I.erzeuge_netz(10, 3, d, b, 777) for d in (0, 1, 2) for b in I.BESCHRIFTUNGEN]
    assert len({(z.fasern, z.punkte) for z in netze}) == 1
    assert len({z.leitungen for z in netze}) > 10


def test_l_seed_ist_je_p_dichte_beschriftung_verschieden():
    seeds = {I.l_seed(5, d, b) for d in (0, 1, 2) for b in I.BESCHRIFTUNGEN}
    assert len(seeds) == 3 * len(I.BESCHRIFTUNGEN)


def test_geografisch_liegt_naeher_an_p_als_zufaellig():
    """Anteil der Leitungen, die selbst Fasern sind: geografisch deutlich über zufällig, Schnellleitungen darunter (Mittel über 40 Netze, n = 10, Grad 3, Dichte 1)."""
    def mittel(beschr):
        return sum(I.erzeuge_netz(10, 3, 1, beschr, 3000 + s).anteil_auf_fasern for s in range(40)) / 40

    geo, zufall, express = mittel("geo_q25"), mittel("zufall"), mittel("express")
    assert geo > 0.6 and geo > zufall + 0.2 and zufall > express


def test_zufaellige_beschriftung_zerstoert_die_naehe_stufenweise():
    """mix25 bis mix75: der mittlere Anteil auf Fasern sinkt mit dem Anteil vertauschter Knoten (Mittel über 40 Netze)."""
    def mittel(beschr):
        return sum(I.erzeuge_netz(10, 3, 1, beschr, 4000 + s).anteil_auf_fasern for s in range(40)) / 40

    werte = [mittel(b) for b in ("geo_q25", "mix25", "mix50", "mix75")]
    assert werte == sorted(werte, reverse=True)


def test_schnellleitungen_sind_fast_nie_eine_faser():
    netze = [I.erzeuge_netz(10, 3, 1, "express", 5000 + s) for s in range(40)]
    assert sum(z.anteil_auf_fasern for z in netze) / 40 < 0.15


def test_l_zufall_verlangt_mindestens_n_leitungen():
    from zsc_rng import SplitMix64

    with pytest.raises(ValueError):
        I.erzeuge_l_zufall(5, 4, SplitMix64(1))
    with pytest.raises(ValueError):
        I.erzeuge_l_zufall(2, 2, SplitMix64(1))


def test_netz_anteil_auf_fasern_von_hand():
    fasern = ((0, 1), (1, 2), (0, 2))
    netz = I.Netz(3, fasern, ((0, 1), (1, 2), (0, 2)), ((0, 0), (1, 0), (0, 1)))
    assert netz.anteil_auf_fasern == 1.0
    netz2 = I.Netz(4, ((0, 1), (1, 2), (2, 3), (0, 3)), ((0, 2), (1, 3), (0, 1), (2, 3)), ((0, 0), (1, 0), (1, 1), (0, 1)))
    assert netz2.anteil_auf_fasern == 0.5
