"""Behauptungen der README und der App, neu gerechnet (DEMO-PLAYBOOK §4): jede Zahl im Abschnitt „Befunde“ steht hier als Zählung aus den eingefrorenen Zeilen und muss wörtlich in der README stehen.

Zähleinheit: Instanzen = Paare (P, L), wo nicht „Paare“ steht. Zu jeder absoluten Aussage („0 von …“, „fast immer“) steht eine Gegenprobe: die Zählung, die die Aussage widerlegen würde."""

import re
from pathlib import Path

import pytest

import zsc_eingefroren as EF
import zsc_evaluation as ev

WURZEL = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def readme():
    return (WURZEL / "README.md").read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def kern():
    return ev.kernzahlen()


@pytest.fixture(scope="module")
def zeilen():
    return EF.lade_zeilen()


def pz(k, m, stellen=1):
    return ev.de(100.0 * k / m, stellen) + " %"


def vp(k, m):
    return f"{ev.tausend(k)} von {ev.tausend(m)} ({pz(k, m)})"


def vorkommen(readme, text):
    assert text in readme, f"README nennt nicht: {text!r}"


# ------------------------------------------------------------------ B1: Beschriftung
def test_b1_tabelle_steht_in_der_readme(readme, kern):
    for b, c in kern["mehr"].items():
        assert c.m == 800, b
        vorkommen(readme, f"| {vp(c.ka, c.m)} | {vp(c.kb, c.m)} | {ev.de(c.auf_fasern, 2)} |")


def test_b1_standardfehler_hoechstens_1_7_und_differenz_mix75_zufall(readme, kern):
    assert max(EF.standardfehler_punkte(c.kb, c.m) for c in kern["mehr"].values()) < 1.7
    assert max(EF.standardfehler_punkte(c.ka, c.m) for c in kern["mehr"].values()) < 1.7
    m75, zu = kern["mehr"]["mix75"], kern["mehr"]["zufall"]
    assert m75.kb - zu.kb == 20
    differenz = 100 * (m75.kb - zu.kb) / 800
    se = (EF.standardfehler_punkte(m75.kb, 800) ** 2 + EF.standardfehler_punkte(zu.kb, 800) ** 2) ** 0.5
    assert ev.de(differenz, 1) == "2,5" and ev.de(se, 1) == "1,9" and differenz < 2 * se
    vorkommen(readme, "Unterschied von 20 Instanzen (2,5 Prozentpunkte bei einem Standardfehler der Differenz von 1,9)")


def test_b1_geografisch_nie_ohne_wegwahl_in_haupt_aber_nicht_in_allen_reihen(kern, zeilen):
    assert all(kern["mehr"][b].kb == 0 for b in EF.GEO_NAMEN)
    assert kern["geo_paare"] == (0, 800)
    # Gegenprobe zu „nicht nie“: über alle Reihen, Dichten (auch Ring) und Varianten gibt es einzelne geografische Instanzen ohne Wegwahl
    alle = EF.zaehlung(EF.waehle(zeilen, beschr=EF.GEO_NAMEN))
    assert 0 < alle.kb < 10


def test_b1_schnellleitungen_fallen_durch_und_haben_den_kleinsten_anteil_auf_fasern(kern, readme):
    """Die Beschriftung „zufällig“ ist nicht die einzige mit hohem (a): Schnellleitungen fallen fast immer durch und haben den kleinsten Anteil auf Fasern.
    Geprüft wird hier nur das (a) und der Anteil auf Fasern, NICHT die Luftlinie: Die README sagt deshalb nicht, Schnellleitungen seien geografisch nah."""
    assert kern["mehr"]["express"].ka * 100 >= 90 * kern["mehr"]["express"].m
    assert kern["mehr"]["express"].auf_fasern < 0.1 and kern["mehr"]["zufall"].auf_fasern > 0.4
    assert "geografisch nah" not in readme and "macht den Unterschied" not in readme


def test_b1_gepaart_text(readme, kern):
    nur_zufall, nur_geo, beide, paare = kern["gepaart_zufall_geo"]
    assert (nur_geo, beide, paare) == (0, 0, 800) and nur_zufall == kern["mehr"]["zufall"].kb
    vorkommen(readme, f"in {nur_zufall} von {paare} Paaren **nur** bei zufälliger Beschriftung auf, in {nur_geo} Paaren nur bei geografischer, in {beide} bei beiden")


# ------------------------------------------------------------------ B2: monotoner Zusammenhang (Gruppierung, kein Eingriff)
def test_b2_gruppen_stehen_in_der_readme(readme, kern):
    for schluessel in ("gruppen", "gruppen_ring"):
        for n, m, a, b in kern[schluessel]:
            vorkommen(readme, f"| {n} | {ev.tausend(m)} | {vp(a, m)} | {vp(b, m)} |")


def test_b2_a_und_b_fallen_mit_dem_anteil_auf_fasern_monoton(kern, readme):
    """(a) und (b) fallen mit dem Anteil auf Fasern monoton (alle Beschriftungen, Dichten über dem Ring); die README nennt das einen Zusammenhang, keinen Hebel."""
    assert "Hebel" not in readme and "nicht an „Geografie“" not in readme
    gruppen = [g for g in kern["gruppen"] if g[1]]
    assert [g[3] / g[1] for g in gruppen] == sorted((g[3] / g[1] for g in gruppen), reverse=True)
    assert [g[2] / g[1] for g in gruppen] == sorted((g[2] / g[1] for g in gruppen), reverse=True)


def test_b2_ring_ist_in_jeder_gruppe_haeufiger_ohne_wegwahl(kern):
    for mehr, ring in zip(kern["gruppen"], kern["gruppen_ring"]):
        assert ring[3] / ring[1] > mehr[3] / mehr[1] or ring[3] == mehr[3] == 0


# ------------------------------------------------------------------ B3 bis B5
def test_b3_ring_zeilen_stehen_in_der_readme(readme, kern):
    for b, c in kern["ring"].items():
        vorkommen(readme, f"| {vp(c.ka, c.m)} | {vp(c.kb, c.m)} | {ev.de(c.auf_fasern, 2)} |")


def test_ring_ist_viel_haeufiger_ohne_wegwahl(kern):
    ring, mehr = kern["ring"], kern["mehr"]
    for b in ("mix25", "mix50", "mix75", "zufall", "express"):
        assert ring[b].kb * mehr[b].m > mehr[b].kb * ring[b].m        # Anteil (b) beim Ring größer (Kreuzprodukt statt Bruch)


def test_b4_dichte_grad_erzeuger(readme, kern):
    b = [kern["dichte_zufall"][d].kb / kern["dichte_zufall"][d].m for d in (0, 1, 2)]
    assert b[0] > b[1] > b[2] > 0
    for d in (0, 1, 2):
        c = kern["dichte_zufall"][d]
        vorkommen(readme, vp(c.kb, c.m))
    g3, g4 = kern["grad_geo"][3], kern["grad_geo"][4]
    assert g3.ka / g3.m > g4.ka / g4.m
    for c in (g3, g4):
        vorkommen(readme, vp(c.ka, c.m))
    assert kern["zufallP_mehr"].kb * 2 < kern["mehr"]["zufall"].kb               # „um mehr als die Hälfte“
    assert kern["zufallP_ring"].kb * 100 > 90 * kern["ring"]["zufall"].kb         # beim Ring „kaum“: Abstand unter 10 %
    for c in (kern["zufallP_mehr"], kern["zufallP_ring"]):
        vorkommen(readme, vp(c.kb, c.m))
    vorkommen(readme, vp(kern["zufallP_mehr"].ka, kern["zufallP_mehr"].m))


def test_b5_knotenzahl_zeilen_und_k2(readme, kern):
    """K2 vorab: (a) bei n = 12 mindestens 8 % UND mindestens 3 Prozentpunkte über n = 8 und 10 zusammen, je q-Variante. Nicht erfüllt, also steht „nicht bestätigt“ in README und App."""
    erfuellt = []
    for b in EF.GEO_NAMEN:
        zellen = " | ".join(vp(kern["n_geo"][n][b].ka, kern["n_geo"][n][b].m) for n in (8, 10, 12))
        vorkommen(readme, zellen + " |")
        c12 = kern["n_geo"][12][b]
        m810 = kern["n_geo"][8][b].m + kern["n_geo"][10][b].m
        a810 = kern["n_geo"][8][b].ka + kern["n_geo"][10][b].ka
        erfuellt.append(100 * c12.ka >= 8 * c12.m and 100 * c12.ka / c12.m - 100 * a810 / m810 >= 3.0)
    assert not any(erfuellt)
    vorkommen(readme, "in keiner der drei Varianten erfüllt")


# ------------------------------------------------------------------ B6: Wiederholung
def test_b6_k1_wiederholung_und_ringfaelle(readme, kern, zeilen):
    paare_ohne, paare = kern["wdh_paare"]
    assert paare == 360 and paare_ohne * 100 < paare              # Kriterium K1 vorab: unter 1 % der Paare
    assert kern["wdh"].m == 1080 and kern["wdh"].kb == 0
    vorkommen(readme, f"bei {ev.tausend(kern['wdh'].m)} Instanzen ({paare} Paare (P, Dichte)) {kern['wdh'].ka} mal (a) und **{kern['wdh'].kb} mal (b)**")
    assert kern["ring_geo"]["haupt"].kb == 0 and kern["ring_geo"]["n12"].kb + kern["ring_geo"]["wdh"].kb > 0      # Gegenprobe zu „nie“
    for r in ("haupt", "n12", "wdh"):
        vorkommen(readme, vp(kern["ring_geo"][r].kb, kern["ring_geo"][r].m))
    alle = EF.zaehlung(EF.waehle(zeilen, beschr=EF.GEO_NAMEN))
    vorkommen(readme, vp(alle.kb, alle.m))


# ------------------------------------------------------------------ B7: Umlegen und Zusatzleitungen
def test_b7_umlegen_und_zusatz(readme, kern):
    zu = kern["mehr"]["zufall"]
    assert pz(zu.ka - zu.kb, zu.m, 2) == "72,25 %" and pz(zu.ka - zu.kb, zu.m) == "72,2 %"          # genau ,x5: die Anzeige rundet auf die gerade Stelle (Python-Formatierung)
    vorkommen(readme, f"in **{ev.tausend(zu.ka - zu.kb)} von {ev.tausend(zu.m)} Instanzen** also gibt es eine andere ({pz(zu.ka - zu.kb, zu.m, 2)};")
    vorkommen(readme, "runden bei genau ,x5 auf die gerade Stelle, etwa 389 von 400 auf 97,2 %")
    assert pz(kern["ring"]["zufall"].ka, kern["ring"]["zufall"].m, 2) == "97,25 %" and pz(kern["ring"]["zufall"].ka, kern["ring"]["zufall"].m) == "97,2 %"
    daten = EF.lade()["zusatz"]
    ks = [r["k"] for r in daten if r["status"] == "ja"]
    assert len(ks) == len(daten)                                  # keine Instanz ohne Ergebnis; sonst müsste sie im Text stehen
    vorkommen(readme, f"an {len(daten)} Instanzen ohne überlebensfähige Wegwahl")
    vorkommen(readme, f"genügte bei {ks.count(1)} eine, bei {ks.count(2)} zwei und bei {sum(1 for x in ks if x >= 3)} drei Zusatzleitungen, im Mittel {ev.de(sum(ks) / len(ks), 2)}")


# ------------------------------------------------------------------ B8: Prüfung und Rechenzeit
def test_kuerzeste_ueberlebensfaehig_dann_existiert_eine(zeilen):
    assert sum(1 for z in zeilen if z.ka == 0 and z.exist != 1) == 0


def test_b8_kreuzprobe_und_rechenzeit(readme, kern, zeilen):
    kreuz = EF.lade()["kreuz"]
    assert kreuz["abweichungen"] == 0
    assert kreuz["davon_ohne_wegwahl"] == sum(1 for z in zeilen if z.exist == 0)
    vorkommen(readme, f"Mit CP-SAT wurden {ev.tausend(kreuz['geprueft'])} Instanzen gegengeprüft (alle {ev.tausend(kreuz['davon_ohne_wegwahl'])} ohne Wegwahl und {ev.tausend(kreuz['davon_mit_wegwahl'])} mit Wegwahl")
    t = kern["zeit"]
    vorkommen(readme, f"bei {ev.tausend(t['m'])} Instanzen mit durchgefallener kürzester Wegwahl im Median {t['median']} ms, in 99 % der Fälle höchstens {t['p99']} ms und im ungünstigsten Fall {ev.de(t['max'] / 1000, 1)} s")


# ------------------------------------------------------------------ B9: Hand
def test_b9_handbeispiele_stehen_so_in_der_readme(readme):
    for name in ("L1", "L2", "L3"):
        z = ev.handbeispiel_zahlen(name)
        vorkommen(readme, f"{ev.tausend(z['ueberlebensfaehig'])} von {ev.tausend(z['alle'])}")
    vorkommen(readme, "die Zusatzleitung 0–3 macht 6 Wegwahlen überlebensfähig")


def test_ringanteil_der_grenzen_steht_in_der_readme(readme, kern):
    vorkommen(readme, f"besteht zu {ev.de(kern['ring']['geo_q0'].auf_fasern, 2)} aus Fasern")


# ------------------------------------------------------------------ Texte
def test_readme_enthaelt_keine_verbotenen_formulierungen_und_keine_platzhalter(readme):
    verboten = ["TO" + "DO", "@", "keine einzige Instanz", "geografische Netze sind sicher", "Saatwert", "Schwanz", "geplant", "folgt in", "meist nicht überlebensfähig"]
    for wort in verboten:
        assert wort not in readme, wort
    assert not re.search(r"\b(trägt|tragen|tragend)\b", readme)               # Nutzerwunsch: „reicht/gilt/zeigt“ statt „trägt“ (beträgt ist erlaubt)
    for satz in re.split(r"(?<=[.!?])\s", readme):
        if "NP-vollständig" in satz:
            assert "Literatur" in satz or "Modiano" in satz or "dort" in satz, satz              # nie ohne Quelle im selben Satz


def test_readme_sagt_nicht_nie_und_nennt_keine_drei_bestaetigungen(readme):
    assert "nicht „nie“" in readme and "keine drei unabhängigen Bestätigungen" in readme


# ------------------------------------------------------------------ Nachmessungen der Prüfung (Schnellleitungen, Luftlinie) und Erklärungen
def _haupt_netze(beschr):
    """Alle Netze der Haupt-Reihe (n = 8 und 10, Grad 3 und 4, je 100 Netze P, alle Dichten) mit der gegebenen Beschriftung."""
    import math

    for n, grad, i in EF.netze_der_reihe("haupt"):
        if n not in (8, 10):
            continue
        for dichte in (0, 1, 2):
            yield EF.I.erzeuge_netz(n, grad, dichte, beschr, EF.netz_seed("haupt", n, grad, i)), math


def test_schnellleitungen_anteile_ueber_zwei_fasern_und_auf_eigener_faser(readme):
    """„rund 85 % über zwei Fasern, rund 5 % selbst eine Faser“: Anteile der Leitungen an der kürzesten Wegwahl (alle Dichten, Haupt-Reihe, n = 8 und 10)."""
    hops = {1: 0, 2: 0}
    gesamt = 0
    for netz, _ in _haupt_netze("express"):
        for weg in EF.E.kuerzeste_wegwahl(netz):
            gesamt += 1
            if len(weg) - 1 in hops:
                hops[len(weg) - 1] += 1
    assert round(100 * hops[2] / gesamt) == 85 and round(100 * hops[1] / gesamt) == 5, (hops, gesamt)
    vorkommen(readme, "rund 85 % der Leitungen über zwei Fasern")
    vorkommen(readme, "rund 5 % sind selbst eine Faser, das heißt ihr kürzester Weg besteht aus genau einer Faser")


def test_mittlere_luftlinie_der_leitungen_steht_so_in_der_readme(readme):
    """Mittel der Leitungslängen ÷ Mittel der Längen aller Knotenpaare, über alle Dichten der Haupt-Reihe: Schnellleitungen 1,16, zufällig 0,99 bis 1,00 (nicht 1,01)."""
    werte = {}
    for beschr in ("express", "zufall"):
        l_summe = l_zahl = p_summe = p_zahl = 0
        for netz, math in _haupt_netze(beschr):
            pk = netz.punkte
            d = lambda a, b: math.hypot(pk[a][0] - pk[b][0], pk[a][1] - pk[b][1])
            laengen = [d(u, v) for u, v in netz.leitungen]
            paare = [d(a, b) for a in range(netz.n) for b in range(a + 1, netz.n)]
            l_summe, l_zahl, p_summe, p_zahl = l_summe + sum(laengen), l_zahl + len(laengen), p_summe + sum(paare), p_zahl + len(paare)
        werte[beschr] = (l_summe / l_zahl) / (p_summe / p_zahl)
    assert ev.de(werte["express"], 2) == "1,16", werte
    assert 0.99 <= werte["zufall"] <= 1.00, werte
    vorkommen(readme, "über alle Dichten der Haupt-Reihe: 1,16, bei zufälliger Beschriftung 0,99 bis 1,00")
    assert "1,01" not in readme


def test_q_ist_eine_wahrscheinlichkeit_und_die_readme_sagt_es(readme):
    import inspect

    quelle = inspect.getsource(EF.I.erzeuge_l_geo)
    assert "rng.random() < q" in quelle and "<= 2" in quelle
    vorkommen(readme, "q = 0, 0,25, 1 ist also eine Wahrscheinlichkeit, keine Reichweite")


def test_expander_sagt_nicht_ohne_einschraenkung_und_erklaert_die_symbole():
    quelle = (WURZEL / "app.py").read_text(encoding="utf-8")
    assert "ohne Einschränkung" not in quelle and "mit allen Schnittbedingungen erst recht unlösbar" in quelle
    for satz in (r"$\\delta^+(w)$ und $\\delta^-(w)$ sind die Bögen aus $w$ hinaus bzw. in $w$ hinein", "Der Fluss kann zusätzlich Kreise enthalten"):
        assert satz in quelle, satz
    assert "ohne Einschränkung" not in (WURZEL / "zsc_modell.py").read_text(encoding="utf-8")
