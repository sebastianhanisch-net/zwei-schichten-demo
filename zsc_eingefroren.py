"""Eingefrorene Messreihen (zsc_eingefroren.json) und ihre Auswertung; dieselben Funktionen rechnen die Reihen neu (tools/zsc_make_tables.py, tests).

Eine Zeile = eine Instanz (P, L): Reihe, n, Grad, Nummer i des Netzes P, Dichtestufe, Beschriftung, Zahl der Leitungen, Zahl der Leitungen, die selbst Fasern
sind, (a) „kürzeste Wegwahl nicht überlebensfähig“ (0/1), Existenz einer überlebensfähigen Wegwahl (1 ja, 0 nein, -1 Zeitgrenze) und die Rechenzeit des
Programms in ms (nur gemessen, wenn (a) gilt; 0 sonst). Zähleinheit überall: Instanzen = Paare (P, L).

Reihen (alle Netze erfunden; Netz P je Seed, gepaart über alle Beschriftungen und Dichten):
  haupt   P Kürzeste-Kanten-Netz, n = 8 und 10, Grad 3 und 4, je 100 Netze P, alle Beschriftungen und Dichten
  zufallP P mit Zufallskanten, n = 8 und 10, Grad 3 und 4, je 100 Netze P, nur zufällig beschriftet
  n12     wie haupt für n = 12, je Grad 60 Netze P
  wdh     unabhängige Wiederholung nur der geografischen Beschriftung (q = 0, 0,25, 1), n = 8, 10, 12, je (n, Grad) 30 Netze P, andere Seeds"""

import json
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple

import zsc_einbettung as E
import zsc_instanzen as I

DATEI = Path(__file__).with_name("zsc_eingefroren.json")
SEED_BASIS = {"haupt": 2_000_000, "zufallP": 3_000_000, "n12": 5_000_000, "wdh": 6_000_000}
ANZAHL_P = {"haupt": 100, "zufallP": 100, "n12": 60, "wdh": 30}
REIHEN = ("haupt", "zufallP", "n12", "wdh")
GEO_NAMEN = ("geo_q0", "geo_q25", "geo_q100")
MIX_NAMEN = ("mix25", "mix50", "mix75")
ALLE_BESCHR = tuple(I.BESCHRIFTUNGEN)
SPALTEN = ("reihe", "n", "grad", "i", "dichte", "beschr", "ml", "auf_fasern", "ka", "exist", "ms")


class Zeile(NamedTuple):
    reihe: str
    n: int
    grad: int
    i: int
    dichte: int
    beschr: str
    ml: int
    auf_fasern: int
    ka: int
    exist: int
    ms: int


def netz_seed(reihe: str, n: int, grad: int, i: int) -> int:
    """Seed des Netzes P: je Reihe eine eigene Basis (Messung ab 2 000 000, getrennt von den Zufalls-Seeds der Oberfläche unter 100 000)."""
    return SEED_BASIS[reihe] + 1000 * (n * 10 + grad) + i


def beschriftungen(reihe: str, dichte: int) -> tuple:
    """Beschriftungen, die in einer Reihe auf einer Dichtestufe gerechnet werden (beim Ring ist q ohne Bedeutung: ein geografischer Ring)."""
    if reihe == "zufallP":
        return ("zufall",)
    if reihe == "wdh":
        return ("geo_q0",) if dichte == 0 else GEO_NAMEN
    if dichte == 0:
        namen = ("zufall", "geo_q0") + MIX_NAMEN
    else:
        namen = ("zufall",) + GEO_NAMEN + MIX_NAMEN
    return namen + ("express",) if reihe == "haupt" else namen


def netze_der_reihe(reihe: str):
    """(n, Grad, i) aller Netze P einer Reihe in fester Reihenfolge."""
    ns = {"haupt": (8, 10), "zufallP": (8, 10), "n12": (12,), "wdh": (8, 10, 12)}[reihe]
    for n in ns:
        for grad in (3, 4):
            for i in range(ANZAHL_P[reihe]):
                yield n, grad, i


def rechne_netz(reihe: str, n: int, grad: int, i: int, zeitgrenze: float = 60.0) -> list[Zeile]:
    """Alle Zeilen eines Netzes P (alle Dichten und Beschriftungen der Reihe). (b) wird mit dem Programm `zsc_modell` bestimmt."""
    import zsc_modell as M

    seed_p = netz_seed(reihe, n, grad, i)
    p_typ = "zufall" if reihe == "zufallP" else "geo"
    fasern, punkte = I.erzeuge_p(n, grad, seed_p, p_typ)
    zeilen = []
    for dichte in (0, 1, 2):
        ml = I.leitungszahl(n, dichte)
        for beschr in beschriftungen(reihe, dichte):
            leitungen = I.erzeuge_l(n, ml, beschr, fasern, punkte, I.l_seed(seed_p, dichte, beschr))
            netz = I.Netz(n, fasern, leitungen, punkte)
            wege = E.kuerzeste_wegwahl(netz)
            fatal = E.fatale_fasern(n, fasern, leitungen, wege)
            ms = 0
            if not fatal:
                exist, ka = 1, 0
            else:
                ka = 1
                t = _jetzt()
                suche = M.suche_wegwahl(n, fasern, leitungen, zeitgrenze)
                ms = int(round(1000 * (_jetzt() - t)))
                exist = {"ja": 1, "nein": 0, "zeit": -1}[suche.status]
            auf = len(set(fasern) & set(leitungen))
            zeilen.append(Zeile(reihe, n, grad, i, dichte, beschr, ml, auf, ka, exist, ms))
    return zeilen


def _jetzt() -> float:
    import time

    return time.perf_counter()


@lru_cache(maxsize=1)
def lade() -> dict:
    """Der Inhalt von zsc_eingefroren.json."""
    return json.loads(DATEI.read_text(encoding="utf-8"))


def lade_zeilen() -> list[Zeile]:
    """Alle Zeilen der Reihen als Zeile-Tupel."""
    daten = lade()["zeilen"]
    namen = daten["beschr_namen"]
    reihen = daten["reihen_namen"]
    spalten = {k: daten[k] for k in SPALTEN}
    zeilen = []
    for r in range(len(spalten["n"])):
        zeilen.append(Zeile(reihen[spalten["reihe"][r]], spalten["n"][r], spalten["grad"][r], spalten["i"][r], spalten["dichte"][r],
                            namen[spalten["beschr"][r]], spalten["ml"][r], spalten["auf_fasern"][r], spalten["ka"][r], spalten["exist"][r], spalten["ms"][r]))
    return zeilen


def zeilen_in_spalten(zeilen: list[Zeile]) -> dict:
    """Spaltenweise Darstellung für die JSON-Datei (Text wird durch Nummern ersetzt)."""
    reihen_namen = list(REIHEN)
    return {
        "reihen_namen": reihen_namen,
        "beschr_namen": list(ALLE_BESCHR),
        "reihe": [reihen_namen.index(z.reihe) for z in zeilen],
        "n": [z.n for z in zeilen],
        "grad": [z.grad for z in zeilen],
        "i": [z.i for z in zeilen],
        "dichte": [z.dichte for z in zeilen],
        "beschr": [ALLE_BESCHR.index(z.beschr) for z in zeilen],
        "ml": [z.ml for z in zeilen],
        "auf_fasern": [z.auf_fasern for z in zeilen],
        "ka": [z.ka for z in zeilen],
        "exist": [z.exist for z in zeilen],
        "ms": [z.ms for z in zeilen],
    }


# ------------------------------------------------------------------ Auswertung
class Zaehlung(NamedTuple):
    m: int                  # Zahl der Instanzen
    ka: int                 # (a) kürzeste Wegwahl nicht überlebensfähig
    kb: int                 # (b) gar keine überlebensfähige Wegwahl
    kz: int                 # Zeitgrenze des Programms erreicht (weder ja noch nein)
    auf_fasern: float       # mittlerer Anteil der Leitungen, die selbst Fasern sind (Summe der Zähler / Summe der Leitungen)


def waehle(zeilen, reihen=None, n=None, grad=None, dichte=None, beschr=None, dichte_ab=None) -> list[Zeile]:
    """Filter über Reihe(n), n (Zahl oder Menge), Grad, Dichtestufe (genau oder `dichte_ab` = mindestens), Beschriftung (Name oder Menge)."""
    def passt(wert, soll):
        return soll is None or (wert in soll if isinstance(soll, (tuple, list, set, frozenset)) else wert == soll)

    return [z for z in zeilen if passt(z.reihe, reihen) and passt(z.n, n) and passt(z.grad, grad) and passt(z.dichte, dichte)
            and passt(z.beschr, beschr) and (dichte_ab is None or z.dichte >= dichte_ab)]


def zaehlung(zeilen) -> Zaehlung:
    m = len(zeilen)
    ml = sum(z.ml for z in zeilen)
    return Zaehlung(m, sum(z.ka for z in zeilen), sum(1 for z in zeilen if z.exist == 0), sum(1 for z in zeilen if z.exist == -1),
                    (sum(z.auf_fasern for z in zeilen) / ml) if ml else 0.0)


def standardfehler_punkte(k: int, m: int) -> float:
    """Standardfehler eines Anteils k/m in Prozentpunkten (Binomial, sqrt(p(1-p)/m))."""
    if m == 0:
        return 0.0
    p = k / m
    return 100.0 * (p * (1 - p) / m) ** 0.5


def paare_ohne_einbettung(zeilen) -> tuple[int, int]:
    """(Zahl der Paare (P, Dichte) mit mindestens einer Beschriftung ohne überlebensfähige Wegwahl, Zahl der Paare (P, Dichte)); Zähleinheit: Paare statt Instanzen,
    weil die Beschriftungen eines Paares dasselbe P und (bei den geografischen meist) denselben Ring teilen."""
    schluessel = {}
    for z in zeilen:
        k = (z.reihe, z.n, z.grad, z.i, z.dichte)
        schluessel[k] = schluessel.get(k, False) or z.exist == 0
    return sum(1 for v in schluessel.values() if v), len(schluessel)


def gepaart(zeilen, beschr_a: str, beschr_b: str, merkmal: str = "kb") -> tuple[int, int, int, int]:
    """Gepaarter Vergleich zweier Beschriftungen auf demselben (P, Dichte): (nur a, nur b, beide, Paare). merkmal "kb" (keine Wegwahl) oder "ka"."""
    tabelle: dict = {}
    for z in zeilen:
        if z.beschr in (beschr_a, beschr_b):
            wert = (z.exist == 0) if merkmal == "kb" else (z.ka == 1)
            tabelle.setdefault((z.reihe, z.n, z.grad, z.i, z.dichte), {})[z.beschr] = wert
    paare = [v for v in tabelle.values() if len(v) == 2]
    nur_a = sum(1 for v in paare if v[beschr_a] and not v[beschr_b])
    nur_b = sum(1 for v in paare if v[beschr_b] and not v[beschr_a])
    beide = sum(1 for v in paare if v[beschr_a] and v[beschr_b])
    return nur_a, nur_b, beide, len(paare)


def gruppen_nach_anteil(zeilen, grenzen=(0.25, 0.5, 0.75, 0.9)) -> list[tuple[str, int, int, int]]:
    """Instanzen nach dem Anteil der Leitungen auf Fasern in Gruppen [0, g1), [g1, g2), ..., [g_k, 1]: (Name, m, ka, kb). Gruppierung, kein Eingriff."""
    ks = list(grenzen)
    namen = [f"unter {str(ks[0]).replace('.', ',')}"]
    namen += [f"{str(a).replace('.', ',')} bis unter {str(b).replace('.', ',')}" for a, b in zip(ks, ks[1:])]
    namen.append(f"ab {str(ks[-1]).replace('.', ',')}")
    zaehler = [[0, 0, 0] for _ in namen]
    for z in zeilen:
        anteil = z.auf_fasern / z.ml
        g = sum(1 for k in ks if anteil >= k)
        zaehler[g][0] += 1
        zaehler[g][1] += z.ka
        zaehler[g][2] += 1 if z.exist == 0 else 0
    return [(name, *w) for name, w in zip(namen, zaehler)]


# ------------------------------------------------------------------ Kontrolle der Datei gegen die Module
def erwartete_zeilenzahl() -> int:
    """Zahl der Zeilen, die die Reihendefinitionen oben ergeben (ohne zu rechnen)."""
    return sum(len(beschriftungen(r, d)) for r in REIHEN for _ in netze_der_reihe(r) for d in (0, 1, 2))


def pruefe_stichprobe(netze_je_reihe: int = 1, n_haupt: int = 8, i_haupt: int = 2) -> tuple[int, list[str]]:
    """Rechnet eine Stichprobe der Netze neu und vergleicht Zeile für Zeile (ohne die Rechenzeit) mit der Datei.

    Stichprobe: haupt (n = `n_haupt`, Nummern i < `i_haupt`, beide Grade), von den anderen Reihen je `netze_je_reihe` Netz pro (n, Grad). Rückgabe (Zahl der Prüfungen, Fehlertexte).
    Die Erzeugung rechnet nur mit Grundrechenarten und sqrt (bitgleich auf jeder Plattform), die Existenzfrage ist eine mathematische Tatsache und kein Löserverhalten;
    ein Fehler heißt also: Modul und Datei passen nicht mehr zusammen."""
    gespeichert = lade_zeilen()
    index = {}
    for z in gespeichert:
        index.setdefault((z.reihe, z.n, z.grad, z.i), []).append(z)
    fehler = []
    pruefungen = 0
    if len(gespeichert) != erwartete_zeilenzahl():
        fehler.append(f"Zeilenzahl {len(gespeichert)} statt {erwartete_zeilenzahl()}")
    pruefungen += 1
    auswahl = []
    for n, grad, i in netze_der_reihe("haupt"):
        if n == n_haupt and i < i_haupt:
            auswahl.append(("haupt", n, grad, i))
    for reihe in ("zufallP", "n12", "wdh"):
        gesehen = set()
        for n, grad, i in netze_der_reihe(reihe):
            if (n, grad) not in gesehen and i < netze_je_reihe:
                auswahl.append((reihe, n, grad, i))
        # genau netze_je_reihe Netze je (n, Grad): der Filter oben läuft über i < netze_je_reihe
    for reihe, n, grad, i in auswahl:
        neu = rechne_netz(reihe, n, grad, i, zeitgrenze=120.0)
        alt = index.get((reihe, n, grad, i), [])
        pruefungen += 1
        if [z._replace(ms=0) for z in neu] != [z._replace(ms=0) for z in alt]:
            fehler.append(f"{reihe} n={n} Grad={grad} i={i}: neu gerechnet weicht von der Datei ab")
    return pruefungen, fehler
