"""Verdikte als reine Funktionen: jeder Satz muss in jeder Reglerstellung wahr sein (Grenzwerte, kein Effekt, Rauschregel). Eingespeiste Zählungen, keine Rechnung."""

import pytest

import zsc_constants as C
import zsc_eingefroren as EF
import zsc_evaluation as ev


def serie(ka, kb, kz=0, ref=0, n=30):
    return ev.Serie(n, ka, kb, kz, ref, 0.5, 1.0)


@pytest.mark.parametrize("ka,kb,kz,erwartet", [
    (0, 0, 0, "ordnung"), (10, 0, 0, "ordnung"), (11, 0, 0, "gemischt"), (19, 0, 0, "gemischt"),
    (20, 0, 0, "umlegen"), (20, 10, 0, "umlegen"), (20, 11, 0, "gemischt"), (30, 10, 0, "umlegen"), (30, 5, 5, "umlegen"), (30, 5, 6, "gemischt"),
    (30, 20, 0, "ohne"), (30, 30, 0, "ohne"), (25, 20, 0, "ohne"),
])
def test_kategorie_grenzen_bei_n30(ka, kb, kz, erwartet):
    assert ev.kategorie_serie(ka, kb, kz, 30) == erwartet


def test_kategorie_ist_fuer_jedes_paar_genau_eine():
    for ka in range(31):
        for kb in range(ka + 1):
            for kz in range(ka - kb + 1):
                assert ev.kategorie_serie(ka, kb, kz, 30) in ev.KATEGORIE_TEXT


def test_serie_rauschregel_bei_kleinem_unterschied():
    art, text = ev.verdict_serie(serie(12, 0, ref=11), "zufall")
    assert "kein klarer Unterschied" in text and art == "info"
    art, text = ev.verdict_serie(serie(12, 0, ref=9), "zufall")
    assert "kein klarer Unterschied" not in text and "3 Instanzen mehr" in text
    art, text = ev.verdict_serie(serie(6, 0, ref=9), "zufall")
    assert "3 Instanzen weniger" in text


def test_serie_geografisch_vergleicht_nicht_mit_sich_selbst():
    _, text = ev.verdict_serie(serie(2, 0, ref=2), "geo_q25")
    assert "Das ist die geografische Beschriftung selbst" in text and "kein klarer Unterschied" not in text


def test_serie_ohne_aussage_wird_genannt_und_zaehlt_nicht_als_ja_oder_nein():
    _, text = ev.verdict_serie(serie(30, 10, kz=4), "zufall")
    assert "Bei 4 Instanzen reichte die Rechenzeit" in text
    _, text0 = ev.verdict_serie(serie(30, 10, kz=0), "zufall")
    assert "reichte die Rechenzeit" not in text0


def test_serie_nennt_zaehlungen_nicht_nur_prozente():
    _, text = ev.verdict_serie(serie(23, 4), "mix50")
    assert "23 von 30" in text and "4 von 30" in text


def test_serie_nennt_den_standardfehler_als_obergrenze_nicht_eine_schwankung():
    """Der Satz zur Stichprobe nennt den Standardfehler bei p = 0,5 (30 Netze: 9,1 Punkte) als höchsten Wert, nicht „schwankt um ±9“."""
    _, text = ev.verdict_serie(serie(23, 4), "mix50")
    assert "Stichprobe von 30 Netzen: ein Anteil hat einen Standardfehler von höchstens etwa 9 Prozentpunkten." in text
    assert "schwankt" not in text and "±" not in text


def test_einzel_vier_faelle():
    art, text = ev.verdict_einzel(True, None, 0, None, 10, None, None, False, False)
    assert art == "success" and "überlebensfähig" in text
    art, text = ev.verdict_einzel(False, "ja", 2, 3, 12, 5, None, False, False)
    assert art == "warning" and "3 von 12" in text and "2 fatale" in text
    art, text = ev.verdict_einzel(False, "nein", 4, None, 12, 9, 2, True, True)
    assert "keine überlebensfähige Wegwahl" in text and "Aufzählung" in text and "bewiesen kleinste" in text
    art, text = ev.verdict_einzel(False, "nein", 4, None, 12, 9, 3, False, False)
    assert "nicht bewiesen" in text and "Aufzählung" not in text
    art, text = ev.verdict_einzel(False, "zeit", 4, None, 12, None, None, False, False)
    assert art == "info" and "keine Aussage" in text and "keine überlebensfähige" not in text


def test_zusatz_vier_faelle():
    assert ev.verdict_zusatz("ja", 0, 3, 6)[0] == "success"
    assert "**Eine** Zusatzleitung" in ev.verdict_zusatz("ja", 1, 3, 6)[1]
    assert "**2 Zusatzleitungen**" in ev.verdict_zusatz("ja", 2, 3, 6)[1]
    assert "keine Aussage" in ev.verdict_zusatz("zeit", None, 3, 6)[1]
    assert "Auch mit 3 Zusatzleitungen" in ev.verdict_zusatz("nein", None, 3, 6)[1]


def z(m, ka, kb):
    return EF.Zaehlung(m, ka, kb, 0, 0.5)


def test_gegenlage_geografisch_nennt_zaehlung_und_sagt_nicht_nie():
    art, text = ev.verdict_gegenlage("geo_q25", 1, z(400, 18, 0), z(400, 18, 0), (0, 400), z(4900, 261, 5))
    assert "0 von 400" in text and "nicht „nie“" in text and "5 von 4.900" in text and "unabhängige" in text
    assert "0,75 %" in text                           # Dreierregel: 300 / 400
    assert "setzt unabhängige Paare voraus" in text and "Paare mit demselben Netz P sind es nicht" in text      # Voraussetzung der Dreierregel (unabhängige Versuche)
    _, text2 = ev.verdict_gegenlage("geo_q25", 1, z(400, 18, 3), z(400, 18, 3), (3, 400), z(4900, 261, 5))
    assert "Dreierregel" not in text2


def test_gegenlage_ring_fast_immer_ohne():
    art, text = ev.verdict_gegenlage("zufall", 0, z(200, 195, 170), z(200, 13, 0), (0, 200))
    assert art == "warning" and "170 von 200" in text and "gar keine" in text
    _, text2 = ev.verdict_gegenlage("zufall", 0, z(200, 195, 160), z(200, 13, 0), (0, 200))
    assert "Ein reiner Ring" not in text2 and "Keine überlebensfähige Wegwahl" in text2


def test_gegenlage_rauschregel_und_effekt():
    art, text = ev.verdict_gegenlage("mix25", 1, z(200, 60, 3), z(200, 10, 1), (1, 200))
    assert art == "info" and "kein klarer Unterschied" in text                # 3 gegen 1: unter RAUSCH_PAARE = 3 Instanzen Unterschied
    art, text = ev.verdict_gegenlage("mix25", 1, z(200, 60, 4), z(200, 10, 1), (1, 200))
    assert art == "warning" and "kein klarer Unterschied" not in text


def test_prozent_und_zahlschreibweise():
    assert ev.de(3.14159, 2) == "3,14" and ev.tausend(15625) == "15.625" and ev.prozent(1, 4) == "25,0 %" and ev.prozent(1, 0) == "–"


def test_rauschgrenze_steht_in_den_konstanten():
    assert C.RAUSCH_PAARE == 3
