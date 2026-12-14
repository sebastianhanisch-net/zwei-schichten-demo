"""Auswertung: Netze zu den Einstellungen, Serien über 30 Netze (Zählungen, Zeitgrenzen), Einzelanalyse (vier Fälle) an den Handbeispielen."""

import pytest

import zsc_constants as C
import zsc_einbettung as E
import zsc_evaluation as ev
import zsc_instanzen as I


def test_netz_seed_liegt_unter_den_messreihen_und_ist_je_instanz_verschieden():
    seeds = {ev.netz_seed(ev.Settings(seed=s), i) for s in (0, 1, 900) for i in range(C.N_INSTANZEN)}
    assert len(seeds) == 3 * C.N_INSTANZEN
    assert max(seeds) < 100_000 and min(seeds) >= C.SEED_BASIS_APP


def test_netz_zu_ist_deterministisch_und_haengt_an_allen_einstellungen():
    s = ev.Settings("netz", 8, 3, 1, "zufall", 5)
    assert ev.netz_zu(s) == ev.netz_zu(s)
    for anders in (ev.Settings("netz", 9, 3, 1, "zufall", 5), ev.Settings("netz", 8, 4, 1, "zufall", 5), ev.Settings("netz", 8, 3, 2, "zufall", 5),
                   ev.Settings("netz", 8, 3, 1, "mix50", 5), ev.Settings("netz", 8, 3, 1, "zufall", 6)):
        assert ev.netz_zu(anders) != ev.netz_zu(s)


def test_handbeispiel_ignoriert_die_anderen_regler():
    a = ev.netz_zu(ev.Settings("L1", 6, 3, 0, "zufall", 0))
    b = ev.netz_zu(ev.Settings("L1", 10, 4, 2, "express", 900))
    assert a == b and a.n == 6 and ev.ungueltig_im_handmodus(ev.Settings("L1"))


def test_serie_gibt_es_nicht_fuer_handbeispiele():
    with pytest.raises(ValueError):
        ev.lauf_serie(ev.Settings("L1"))


def test_serie_zaehlt_wie_eine_direkte_zaehlung():
    s = ev.Settings("netz", 8, 3, 1, "zufall", 5)
    serie = ev.lauf_serie(s, n_inst=12, zeit_je_instanz=30.0, budget=1e9)
    ka = sum(1 for i in range(12) if not E.ist_ueberlebensfaehig(ev.netz_zu(s, i), E.kuerzeste_wegwahl(ev.netz_zu(s, i))))
    assert serie.n_inst == 12 and serie.ka == ka and serie.kb + serie.kz <= serie.ka and serie.kz == 0
    assert 0.0 <= serie.auf_fasern <= 1.0


def test_serie_ohne_zeit_zaehlt_alles_als_ohne_aussage():
    s = ev.Settings("netz", 10, 4, 2, "zufall", 3)
    serie = ev.lauf_serie(s, n_inst=10, budget=0.0)
    assert serie.kz == serie.ka and serie.kb == 0


def test_geografische_serie_vergleicht_mit_sich_selbst():
    s = ev.Settings("netz", 8, 3, 1, "geo_q25", 4)
    serie = ev.lauf_serie(s, n_inst=10)
    assert serie.ka_ref == serie.ka


def test_ka_ref_steht_fuer_dieselben_netze_p_und_die_geografische_beschriftung():
    s = ev.Settings("netz", 8, 3, 1, "zufall", 4)
    serie = ev.lauf_serie(s, n_inst=10)
    erwartet = 0
    for i in range(10):
        seed_p = ev.netz_seed(s, i)
        netz = I.erzeuge_netz(8, 3, 1, "geo_q25", seed_p)
        erwartet += not E.ist_ueberlebensfaehig(netz, E.kuerzeste_wegwahl(netz))
    assert serie.ka_ref == erwartet


def test_einzel_l3_ist_ueberlebensfaehig_ohne_programmlauf():
    e = ev.analysiere_einzel(ev.Settings("L3"))
    assert e.fatal == () and e.status is None and not e.widerspruch


def test_einzel_l1_umlegbar_und_geprueft():
    e = ev.analysiere_einzel(ev.Settings("L1"))
    assert len(e.fatal) == 2 and e.status == "ja" and e.aufgezaehlt and not e.widerspruch
    assert E.fatale_fasern(6, e.netz.fasern, e.netz.leitungen, [list(w) for w in e.gefunden]) == []
    assert 1 <= e.geaendert <= len(e.netz.leitungen)


def test_einzel_l2_keine_wegwahl_beste_ist_bewiesen():
    e = ev.analysiere_einzel(ev.Settings("L2"))
    assert e.status == "nein" and e.aufgezaehlt and e.beste_fatale == 2 and e.beste_bewiesen and not e.widerspruch


def test_einzel_zeitgrenze_ergibt_keine_aussage_statt_nein():
    s = ev.Settings("netz", 10, 4, 2, "express", 7)
    e = ev.analysiere_einzel(s, zeit=1e-9)
    assert e.status in (None, "zeit", "ja")
    if e.status == "zeit":
        assert e.beste_fatale is None and e.gefunden is None


def test_einzel_grosses_netz_ohne_wegwahl_zeigt_beste_gefundene():
    """Erste Instanz der Standardreihe mit n = 10 und Ring: zufällig beschrifteter Ring, fast immer ohne Wegwahl; die beste gefundene hat nicht mehr fatale Fasern als die kürzeste."""
    for seed in range(0, 15):
        s = ev.Settings("netz", 10, 3, 0, "zufall", seed)
        e = ev.analysiere_einzel(s)
        if e.status == "nein":
            assert e.beste_fatale is not None and e.beste_fatale <= len(e.fatal) and not e.beste_bewiesen
            assert len(E.fatale_fasern(10, e.netz.fasern, e.netz.leitungen, [list(w) for w in e.beste_wege])) == e.beste_fatale
            return
    pytest.fail("kein Seed mit Status nein unter den ersten 15")


def test_handbeispiel_zahlen_aus_der_aufzaehlung():
    assert ev.handbeispiel_zahlen("L3")["alle"] == 15625
    z1, z2 = ev.handbeispiel_zahlen("L1"), ev.handbeispiel_zahlen("L2")
    assert (z1["ueberlebensfaehig"], z2["ueberlebensfaehig"], z2["wenigste_fatale"]) == (12, 0, 2)


def test_zusatz_verteilung_zaehlt_alle_instanzen():
    verteilung = ev.zusatz_verteilung()
    import zsc_eingefroren as EF

    assert sum(v["m"] for v in verteilung.values()) == len(EF.lade()["zusatz"])
    for v in verteilung.values():
        assert v["k1"] + v["k2"] + v["k3"] + v["zeit"] == v["m"]
