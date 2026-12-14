"""Eingefrorene Messreihen: Aufbau, innere Widersprüche, Stichprobe neu gerechnet (tools/zsc_make_tables.py check), Kreuzprobe mit dem zweiten Programm."""

import json
import subprocess
import sys
from pathlib import Path

import pytest

import zsc_eingefroren as EF
import zsc_instanzen as I

WURZEL = Path(__file__).resolve().parent.parent


@pytest.fixture(scope="module")
def zeilen():
    return EF.lade_zeilen()


def test_zeilenzahl_und_meta(zeilen):
    assert len(zeilen) == EF.erwartete_zeilenzahl() == EF.lade()["meta"]["zeilen"]
    assert EF.lade()["meta"]["anzahl_p"] == EF.ANZAHL_P


def test_jede_zeile_ist_in_sich_stimmig(zeilen):
    for z in zeilen:
        assert z.ml == I.leitungszahl(z.n, z.dichte)
        assert 0 <= z.auf_fasern <= z.ml
        assert z.ka in (0, 1) and z.exist in (-1, 0, 1)
        if z.ka == 0:
            assert z.exist == 1 and z.ms == 0                  # kürzeste Wegwahl überlebensfähig ⇒ es gibt eine (und das Programm lief nicht)
        assert z.beschr in EF.beschriftungen(z.reihe, z.dichte)


def test_keine_zeile_ohne_aussage(zeilen):
    """Die Messung lief mit 60 s je Instanz; wäre eine Instanz „ohne Aussage“ geblieben, stünde sie als −1 in der Datei und müsste im Text vorkommen."""
    assert sum(1 for z in zeilen if z.exist == -1) == 0


def test_jedes_netz_p_hat_alle_erwarteten_zeilen(zeilen):
    erwartet = {}
    for reihe in EF.REIHEN:
        for n, grad, i in EF.netze_der_reihe(reihe):
            erwartet[(reihe, n, grad, i)] = sum(len(EF.beschriftungen(reihe, d)) for d in (0, 1, 2))
    gezaehlt = {}
    for z in zeilen:
        gezaehlt[(z.reihe, z.n, z.grad, z.i)] = gezaehlt.get((z.reihe, z.n, z.grad, z.i), 0) + 1
    assert gezaehlt == erwartet


def test_seedbereiche_getrennt_von_der_oberflaeche():
    import zsc_constants as C

    app_max = C.SEED_BASIS_APP + 100 * C.SEED_MAX + 99
    assert app_max < min(EF.SEED_BASIS.values())
    basen = sorted(EF.SEED_BASIS.values())
    assert all(b - a >= 1_000_000 for a, b in zip(basen, basen[1:]))


def test_stichprobe_stimmt_mit_der_datei_ueberein():
    """Rechnet je Reihe einige Netze neu (Erzeugung und Programm) und vergleicht Zeile für Zeile; die Datei passt zu den Modulen."""
    pruefungen, fehler = EF.pruefe_stichprobe()
    assert pruefungen >= 10 and fehler == []


def test_kreuzprobe_ist_vollstaendig_und_ohne_abweichung():
    kreuz = EF.lade()["kreuz"]
    zeilen = EF.lade_zeilen()
    ohne = sum(1 for z in zeilen if z.exist == 0)
    assert kreuz["davon_ohne_wegwahl"] == ohne                      # jede Instanz „keine Wegwahl“ wurde mit CP-SAT gegengeprüft
    assert kreuz["abweichungen"] == 0 and kreuz["abweichungsliste"] == []
    assert kreuz["geprueft"] == kreuz["davon_ohne_wegwahl"] + kreuz["davon_mit_wegwahl"]


def test_make_tables_check_meldet_keine_fehler():
    """Das Werkzeug selbst: letzte Zeile „GESAMT: <n> Prüfungen, 0 Fehler“ (ein Unterprozess, ein Rechenprozess)."""
    ergebnis = subprocess.run([sys.executable, "-X", "utf8", "-B", str(WURZEL / "tools" / "zsc_make_tables.py"), "check"], capture_output=True, text=True, stdin=subprocess.DEVNULL,
                              timeout=900, cwd=str(WURZEL), env={**__import__("os").environ, "OMP_NUM_THREADS": "1"})
    letzte = ergebnis.stdout.strip().splitlines()[-1]
    assert letzte.startswith("GESAMT:") and letzte.endswith(", 0 Fehler"), ergebnis.stdout[-500:] + ergebnis.stderr[-500:]


def test_json_ist_gueltig_und_kompakt():
    text = (WURZEL / "zsc_eingefroren.json").read_text(encoding="utf-8")
    assert json.loads(text) and len(text) < 600_000
