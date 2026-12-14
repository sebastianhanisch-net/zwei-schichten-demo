"""Ganzzahliges Programm (zsc_modell) und Aufzählung (zsc_aufzaehlung): Randfälle, Voraussetzungen, Zeitgrenze, Kreuzprobe mit CP-SAT (nur wenn ortools installiert ist)."""

import pytest

import zsc_aufzaehlung as AU
import zsc_constants as C
import zsc_einbettung as E
import zsc_instanzen as I
import zsc_modell as M
import zsc_pruefer as PR


def test_l_gleich_p_ist_ueberlebensfaehig_n3():
    kanten = ((0, 1), (0, 2), (1, 2))
    s = M.suche_wegwahl(3, kanten, kanten, 5.0)
    assert s.status == "ja" and [list(w) for w in s.wege] == [[0, 1], [0, 2], [1, 2]]


def test_l_teilmenge_von_p_ring_auf_den_fasern_genuegt():
    n = 6
    fasern = tuple(sorted([tuple(sorted((i, (i + 1) % n))) for i in range(n)] + [(0, 3)]))
    ring = tuple(sorted(tuple(sorted((i, (i + 1) % n))) for i in range(n)))
    assert M.suche_wegwahl(n, fasern, ring, 5.0).status == "ja"


def test_voraussetzungen_werden_geprueft():
    ok = ((0, 1), (0, 2), (1, 2))
    mit_bruecke = ((0, 1), (0, 2), (1, 2), (2, 3))
    with pytest.raises(ValueError):
        M.validiere(4, mit_bruecke, ((0, 1), (1, 2), (2, 3), (0, 3)))          # P hat eine Brücke
    with pytest.raises(ValueError):
        M.validiere(3, ok, ((0, 1), (1, 2)))                                    # L ist ein Pfad: Ausfall einer Leitung zerlegt schon
    with pytest.raises(ValueError):
        M.validiere(3, ok, ((0, 1), (0, 1), (0, 2), (1, 2)))                    # doppelte Leitung
    with pytest.raises(ValueError):
        M.validiere(2, ((0, 1),), ((0, 1),))                                    # n < 3
    with pytest.raises(ValueError):
        M.validiere(3, ok, ((1, 0), (0, 2), (1, 2)))                            # nicht i < j
    M.validiere(3, ok, ok)


def test_suche_verweigert_ungueltige_eingaben():
    with pytest.raises(ValueError):
        M.suche_wegwahl(4, ((0, 1), (0, 2), (1, 2), (2, 3)), ((0, 1), (1, 2), (2, 3), (0, 3)), 5.0)


def test_zeitgrenze_ist_nie_unzulaessig():
    """Eine verschwindend kleine Zeitgrenze führt zu „zeit“, nie zu „nein“ (HiGHS Status 1 ohne Lösung heißt nicht unlösbar)."""
    netz = I.erzeuge_netz(10, 4, 2, "zufall", 5)
    s = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 1e-9)
    assert s.status in ("zeit", "ja")                  # bei „ja“ war schon die erste Wegwahl überlebensfähig: die Rundengrenze greift vor der Zeit


def test_rundengrenze_liefert_zeit():
    netz = I.erzeuge_netz(10, 3, 0, "zufall", 6)
    s = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 30.0, max_runden=1)
    assert s.status in ("zeit", "ja", "nein")
    if s.status == "ja":
        assert s.wege is not None
    else:
        assert s.wege is None


@pytest.mark.parametrize("seed", range(12))
def test_ja_antworten_werden_von_beiden_pruefern_bestaetigt(seed):
    netz = I.erzeuge_netz(8, 3 + seed % 2, 1 + seed % 2, ("zufall", "mix50", "mix25", "express")[seed % 4], 41000 + seed)
    s = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 10.0)
    if s.status == "ja":
        wege = [list(w) for w in s.wege]
        assert E.ist_ueberlebensfaehig(netz, wege)
        g, ueb, fat = PR.pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, wege)
        assert g and ueb and fat == []


@pytest.mark.parametrize("seed", range(30))
def test_programm_gleich_aufzaehlung_bei_n6(seed):
    """Zweites Verfahren auf demselben Netz: Aufzählung (Suchknoten-Grenze) und Programm sagen dasselbe, sobald beide eine Antwort haben."""
    netz = I.erzeuge_netz(6, 3, seed % 3, ("zufall", "mix50", "express")[seed % 3], 51000 + seed)
    s = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 10.0)
    status, _ = AU.existiert(netz.n, netz.fasern, netz.leitungen, AU.Grenze(C.KNOTEN_AUFZ))
    if s.status != "zeit" and status != "zeit":
        assert s.status == status


def test_grenze_der_aufzaehlung_ist_deterministisch():
    netz = I.erzeuge_netz(6, 3, 2, "zufall", 8)
    a = AU.existiert(netz.n, netz.fasern, netz.leitungen, AU.Grenze(50))
    b = AU.existiert(netz.n, netz.fasern, netz.leitungen, AU.Grenze(50))
    assert a == b


def test_wenigste_fatale_bei_ueberlebensfaehiger_instanz_ist_null(hand):
    n = hand["L3"]
    assert AU.wenigste_fatale(n.n, n.fasern, n.leitungen, 5_000_000)[0] == 0


def test_wenigste_fatale_gibt_none_wenn_der_vorrat_nicht_reicht(hand):
    n = hand["L1"]
    assert AU.wenigste_fatale(n.n, n.fasern, n.leitungen, 100) == (None, None)


def test_beste_wegwahl_suche_ist_nie_schlechter_als_die_kuerzeste():
    netz = I.erzeuge_netz(8, 3, 0, "zufall", 9)
    kurz = E.kuerzeste_wegwahl(netz)
    k_kurz = len(E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, kurz))
    k, wege = AU.beste_wegwahl_suche(netz.n, netz.fasern, netz.leitungen, kurz)
    assert k <= k_kurz
    assert len(E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, wege)) == k
    assert PR.pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, wege)[0]


def test_beste_wegwahl_suche_gleich_wenigste_fatale_bei_kleinem_netz(hand):
    n = hand["L2"]
    k, _ = AU.beste_wegwahl_suche(n.n, n.fasern, n.leitungen, E.kuerzeste_wegwahl(n))
    assert 2 <= k <= len(E.fatale_fasern(n.n, n.fasern, n.leitungen, E.kuerzeste_wegwahl(n)))      # untere Schranke 2 ist bewiesen (test_handwerte); die Heuristik muss sie nicht erreichen


def test_kleinste_zusatzzahl_hat_zeit_und_nein_zustaende(hand):
    n = hand["L2"]                                                   # keine überlebensfähige Wegwahl, eine Zusatzleitung genügt
    assert AU.kleinste_zusatzzahl(n.n, n.fasern, n.leitungen, 1, 10)[0] == "zeit"          # Suchvorrat von 10 Knoten reicht nicht
    assert AU.kleinste_zusatzzahl(n.n, n.fasern, n.leitungen, 0, 5_000_000)[0] == "nein"   # ohne Zusatzleitung gibt es keine
    kanten = ((0, 1), (0, 2), (1, 2))
    assert AU.kleinste_zusatzzahl(3, kanten, kanten, 0)[:2] == ("ja", 0)


def test_kreuzprobe_cpsat_auf_stichprobe_von_n8():
    cp = pytest.importorskip("ortools.sat.python.cp_model")      # nur in requirements-dev.txt
    assert cp is not None
    import zsc_cpsat as CP

    abweichungen = 0
    gezaehlt = 0
    for seed in range(40):
        netz = I.erzeuge_netz(8, 3 + seed % 2, 1, ("zufall", "mix50", "express", "mix75")[seed % 4], 61000 + seed)
        s = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, 20.0)
        if s.status == "zeit":
            continue
        status, wege, _, _ = CP.loese(netz.n, netz.fasern, netz.leitungen, zeitgrenze=60.0)
        gezaehlt += 1
        abweichungen += status != s.status
        if status == "ja":
            assert E.ist_ueberlebensfaehig(netz, [list(w) for w in wege])
    assert gezaehlt >= 30 and abweichungen == 0
