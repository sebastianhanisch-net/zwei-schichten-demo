"""Abbildungen: feste Achsen (fixedrange), keine Ausnahme in jedem Zustand (kein Ausfall, jede Faser, jede hervorgehobene Leitung), Farben nach dem Ausfall wie berechnet."""

import pytest

import zsc_constants as C
import zsc_einbettung as E
import zsc_instanzen as I
import zsc_visualization as V


def feste_achsen(fig):
    return fig.layout.xaxis.fixedrange is True and fig.layout.yaxis.fixedrange is True


def test_beide_schichten_jeder_ausfall_und_jede_hervorhebung(hand):
    for name, netz in hand.items():
        wege = E.kuerzeste_wegwahl(netz)
        for ausfall in [None, *range(len(netz.fasern))]:
            for hervor in (None, 0, len(netz.leitungen) - 1):
                assert feste_achsen(V.build_physisch(netz, wege, ausfall, hervor))
                assert feste_achsen(V.build_logisch(netz, wege, ausfall, hervor))


def test_logisch_faerbt_ausgefallene_leitungen_rot_und_nennt_die_teile(hand):
    netz = hand["L1"]
    wege = E.kuerzeste_wegwahl(netz)
    fatal = E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, wege)
    assert fatal
    fig = V.build_logisch(netz, wege, fatal[0], None)
    assert "zerfällt in" in fig.layout.title.text
    rot = [t for t in fig.data if t.mode == "lines" and t.line.color == C.COLOR_FEHLER]
    index = E.faser_index(netz.fasern)
    erwartet = sum(1 for w in wege if fatal[0] in E.weg_fasern(w, index))
    assert len(rot) == erwartet
    ok_faser = next(f for f in range(len(netz.fasern)) if f not in fatal)
    assert "bleibt zusammenhängend" in V.build_logisch(netz, wege, ok_faser, None).layout.title.text


def test_physisch_beschriftet_die_belastung_jeder_belasteten_faser(hand):
    netz = hand["L3"]
    wege = E.kuerzeste_wegwahl(netz)
    fig = V.build_physisch(netz, wege, None, None)
    zahlen = sorted(a.text for a in fig.layout.annotations)
    assert zahlen == ["1"] * 6                                         # 6 Fasern mit je 1 Leitung darüber, die Sehnen ohne


def test_teile_text_nennt_ausgefallene_leitungen(hand):
    netz = hand["L3"]
    wege = E.kuerzeste_wegwahl(netz)
    text = V.teile_text(netz, wege, 0)
    assert "1 Leitung läuft darüber und fällt weg" in text and "aus 1 Teil." in text
    l1 = hand["L1"]
    wege1 = E.kuerzeste_wegwahl(l1)
    last = E.faser_belastung(l1, wege1)
    stark = last.index(max(last))
    assert max(last) >= 2 and f"{max(last)} Leitungen laufen darüber und fallen weg" in V.teile_text(l1, wege1, stark)


def test_gegenlage_und_gruppen_und_zusatz_haben_feste_achsen():
    fig = V.build_gegenlage(["geo_q25", "zufall"], [10, 90], [0, 20], [100, 100])
    assert feste_achsen(fig) and len(fig.data) == 2
    assert list(fig.data[1].y) == [0.0, 20.0]
    leer = V.build_gegenlage(["geo_q25"], [0], [0], [0])                  # keine Instanzen: kein Teilen durch null
    assert list(leer.data[0].y) == [0.0]
    assert feste_achsen(V.build_gruppen(["a", "b"], [1, 2], [10, 10]))
    zusatz = V.build_zusatz({8: {"k1": 3, "k2": 1, "k3": 0, "zeit": 0}, 10: {"k1": 2, "k2": 2, "k3": 1, "zeit": 1}})
    assert feste_achsen(zusatz) and len(zusatz.data) == 4


@pytest.mark.parametrize("n", [6, 10])
def test_netze_aus_dem_erzeuger_sind_zeichenbar(n):
    netz = I.erzeuge_netz(n, 4, 2, "zufall", 3)
    wege = E.kuerzeste_wegwahl(netz)
    assert V.build_physisch(netz, wege, 0, 0) and V.build_logisch(netz, wege, 0, 0)
