"""Erzeugt die eingefrorenen Messreihen `zsc_eingefroren.json` (und `zsc_voreinst.json`) dieser Demo; mit `check` prüft es, dass die Dateien zu den Modulen passen.

Aufruf (aus dem Demo-Ordner, ein Rechenprozess, OMP_NUM_THREADS=1):
  python tools/zsc_make_tables.py messen      # Reihen haupt, zufallP, n12, wdh rechnen (fortsetzbar über _scratch/zeilen_<reihe>.csv), Datei schreiben
  python tools/zsc_make_tables.py kreuz       # zweites Programm (CP-SAT) auf alle Instanzen ohne Wegwahl und eine Stichprobe der übrigen
  python tools/zsc_make_tables.py zusatz      # Zusatzleitungen (CP-SAT) für eine Teilstichprobe ohne Wegwahl
  python tools/zsc_make_tables.py voreinst    # Voreinstellungen über die Zufalls-Seeds 1 bis 100 -> zsc_voreinst.json
  python tools/zsc_make_tables.py check       # Stichprobe neu rechnen und mit den Dateien vergleichen; letzte Zeile GESAMT: <n> Prüfungen, <m> Fehler

Vorab festgelegte Kriterien (geschrieben vor dem ersten Messlauf, 2026-12-13; die Zahlen der Vormessung gelten als Erwartung, nicht als Ergebnis):
  Zähleinheit überall: Instanzen = Paare (P, L). Die drei geografischen q-Varianten teilen P und Ring: sie zählen nicht als drei unabhängige Proben, Paare (P, Dichte) werden zusätzlich genannt.
  K1 (Null bei geografischer Beschriftung): In der unabhängigen Wiederholung `wdh` (geografisch, Dichten über dem Ring, alle q, n = 8, 10, 12 zusammen) liegt der Anteil
      der Paare (P, Dichte) ohne überlebensfähige Wegwahl unter 1 % => „in der Wiederholung bestätigt“ (nie „bewiesen“); sonst „nicht bestätigt“, und die Aussage wird zur Zählung.
  K2 (Zunahme von (a) mit n, geografisch, Dichten über dem Ring, je q-Variante gepoolt über haupt, n12, wdh): (a)-Anteil bei n = 12 mindestens 8 % UND mindestens 3 Prozentpunkte
      über dem Anteil bei n = 8 und 10 zusammen => „Zunahme gestützt“; sonst „nicht bestätigt“.
  K3 (Kreuzprüfung): CP-SAT stimmt auf jeder geprüften Instanz mit dem milp-Programm überein; jede Abweichung steht im Bericht und die Aussage „keine Wegwahl“ wird dort zurückgenommen.
  K4 (Voreinstellungen, je Voreinstellung 100 Zufalls-Seeds der Oberfläche, je Seed N = 30 Instanzen): Kategorie je Seed aus (k_a, k_b) von N: „Umlegen hilft“ = 3 k_a >= 2 N und 3 (k_b + k_zeit) <= N;
      „meist ohne Wegwahl“ = 3 k_b >= 2 N; „meist in Ordnung“ = 3 k_a <= N; sonst „gemischt“. Eine Voreinstellung ist tauglich, wenn die behauptete Kategorie in mindestens 90 % der Seeds gilt;
      sonst wird nach derselben Regel eine andere Zelle gesucht und als „nachträglich gesucht“ gekennzeichnet.
  Zeiten (milp, CP-SAT) sind Messungen dieses Rechners unter Last: nur Verteilungen, nie in einem Test.
Seeds: Messung ab 2 000 000 (Reihen haupt/zufallP/n12/wdh je eigene Basis), Zufalls-Seeds der Oberfläche 0 bis 900 -> Seeds 9 000 bis 99 029 (keine Überschneidung)."""

import csv
import json
import os
import sys
import time
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

import zsc_eingefroren as EF  # noqa: E402
import zsc_instanzen as I  # noqa: E402

ARBEIT = WURZEL / "_scratch"
DATEI_VOREINST = WURZEL / "zsc_voreinst.json"


def lies_json() -> dict:
    return json.loads(EF.DATEI.read_text(encoding="utf-8")) if EF.DATEI.exists() else {}


def schreibe_json(daten: dict, pfad: Path = EF.DATEI) -> None:
    pfad.write_text(json.dumps(daten, ensure_ascii=False, separators=(",", ":")) + "\n", encoding="utf-8")


def messen() -> None:
    ARBEIT.mkdir(exist_ok=True)
    t0 = time.perf_counter()
    alle = []
    for reihe in EF.REIHEN:
        datei = ARBEIT / f"zeilen_{reihe}.csv"
        fertig = set()
        zeilen = []
        if datei.exists():
            with open(datei, newline="", encoding="utf-8") as fh:
                for r in csv.reader(fh):
                    z = EF.Zeile(r[0], int(r[1]), int(r[2]), int(r[3]), int(r[4]), r[5], int(r[6]), int(r[7]), int(r[8]), int(r[9]), int(r[10]))
                    zeilen.append(z)
                    fertig.add((z.n, z.grad, z.i))
        with open(datei, "a", newline="", encoding="utf-8") as fh:
            wr = csv.writer(fh)
            for n, grad, i in EF.netze_der_reihe(reihe):
                if (n, grad, i) in fertig:
                    continue
                neu = EF.rechne_netz(reihe, n, grad, i)
                for z in neu:
                    wr.writerow(list(z))
                fh.flush()
                zeilen.extend(neu)
                if i == EF.ANZAHL_P[reihe] - 1:
                    print(f"{reihe} n={n} Grad={grad} fertig, {len(zeilen)} Zeilen, {time.perf_counter() - t0:.0f} s", flush=True)
        alle.extend(zeilen)
    daten = lies_json()
    daten["zeilen"] = EF.zeilen_in_spalten(alle)
    daten["meta"] = {
        "seed_basis": EF.SEED_BASIS, "anzahl_p": EF.ANZAHL_P, "zeilen": len(alle),
        "rechenzeit_s": round(time.perf_counter() - t0), "hinweis": "Instanzen = Paare (P, L); ms = Rechenzeit des milp-Programms (nur Verteilung, Messung dieses Rechners)",
    }
    schreibe_json(daten)
    print(f"FERTIG messen: {len(alle)} Zeilen, {time.perf_counter() - t0:.0f} s", flush=True)


def netz_zu_zeile(z: EF.Zeile):
    seed_p = EF.netz_seed(z.reihe, z.n, z.grad, z.i)
    p_typ = "zufall" if z.reihe == "zufallP" else "geo"
    fasern, punkte = I.erzeuge_p(z.n, z.grad, seed_p, p_typ)
    leitungen = I.erzeuge_l(z.n, z.ml, z.beschr, fasern, punkte, I.l_seed(seed_p, z.dichte, z.beschr))
    return I.Netz(z.n, fasern, leitungen, punkte)


def kreuz() -> None:
    import zsc_cpsat as CP
    import zsc_pruefer as PR

    t0 = time.perf_counter()
    zeilen = EF.lade_zeilen()
    auswahl = [z for z in zeilen if z.exist == 0] + [z for r, z in enumerate(z for z in zeilen if z.ka == 1 and z.exist == 1) if r % 25 == 0]
    pruefungen = abweichungen = 0
    zeiten_ms = []
    abweich_liste = []
    n_nein = n_ja = 0
    for z in auswahl:
        netz = netz_zu_zeile(z)
        t = time.perf_counter()
        status, wege, _, _ = CP.loese(netz.n, netz.fasern, netz.leitungen, zeitgrenze=120.0)
        zeiten_ms.append(int(round(1000 * (time.perf_counter() - t))))
        pruefungen += 1
        soll = "nein" if z.exist == 0 else "ja"
        if status == "ja":
            g, ueb, _ = PR.pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, wege)
            if not (g and ueb):
                status = "PRUEFER_WIDERSPRICHT"
        if status != soll:
            abweichungen += 1
            abweich_liste.append([z.reihe, z.n, z.grad, z.i, z.dichte, z.beschr, soll, status])
        n_nein += soll == "nein"
        n_ja += soll == "ja"
        if pruefungen % 200 == 0:
            print(f"kreuz {pruefungen}/{len(auswahl)} Abweichungen {abweichungen} {time.perf_counter() - t0:.0f} s", flush=True)
    zeiten_ms.sort()
    daten = lies_json()
    daten["kreuz"] = {"geprueft": pruefungen, "davon_ohne_wegwahl": n_nein, "davon_mit_wegwahl": n_ja, "abweichungen": abweichungen, "abweichungsliste": abweich_liste,
                      "cpsat_ms_median": zeiten_ms[len(zeiten_ms) // 2], "cpsat_ms_p90": zeiten_ms[int(0.9 * len(zeiten_ms))], "cpsat_ms_max": zeiten_ms[-1]}
    schreibe_json(daten)
    print(f"GESAMT: {pruefungen} Prüfungen, {abweichungen} Fehler", flush=True)


def zusatz() -> None:
    import zsc_cpsat as CP

    t0 = time.perf_counter()
    zeilen = EF.lade_zeilen()
    auswahl = [z for z in zeilen if z.reihe == "haupt" and z.exist == 0 and z.beschr in ("zufall",) + EF.MIX_NAMEN and z.i < 10]
    ergebnis = []
    for r, z in enumerate(auswahl):
        netz = netz_zu_zeile(z)
        frei = [(a, b) for a in range(netz.n) for b in range(a + 1, netz.n) if (a, b) not in set(netz.leitungen)]
        t = time.perf_counter()
        status, _, extra, _ = CP.loese(netz.n, netz.fasern, netz.leitungen, kandidaten=frei, zeitgrenze=60.0)
        ms = int(round(1000 * (time.perf_counter() - t)))
        ergebnis.append({"n": z.n, "grad": z.grad, "i": z.i, "dichte": z.dichte, "beschr": z.beschr, "status": status,
                         "k": len(extra) if status == "ja" else None, "ms": ms})
        if r % 20 == 0:
            print(f"zusatz {r}/{len(auswahl)} {time.perf_counter() - t0:.0f} s", flush=True)
    daten = lies_json()
    daten["zusatz"] = ergebnis
    schreibe_json(daten)
    print(f"FERTIG zusatz: {len(ergebnis)} Instanzen, {time.perf_counter() - t0:.0f} s", flush=True)


def voreinst() -> None:
    import zsc_constants as C
    import zsc_evaluation as EV

    t0 = time.perf_counter()
    ergebnis = {"kriterium": "K4: Kategorie je Zufalls-Seed 1..100 (je 30 Netze); Treffer = Seeds mit der behaupteten Kategorie; Programmgrenze 30 s je Instanz, kein Gesamtbudget",
                "presets": {}}
    for name, p in C.PRESETS.items():
        if p.get("quelle", "netz") != "netz":
            continue
        serien = []
        for seed in range(1, 101):
            s = EV.Settings(quelle="netz", n=p["n"], grad=p["grad"], dichte=p["dichte"], beschr=p["beschr"], seed=seed)
            r = EV.lauf_serie(s, zeit_je_instanz=30.0, budget=1e9)
            serien.append({"seed": seed, "ka": r.ka, "kb": r.kb, "kz": r.kz, "n": r.n_inst})
        behauptet = C.PRESET_KATEGORIE[name]
        treffer = sum(1 for z in serien if EV.kategorie_serie(z["ka"], z["kb"], z["kz"], z["n"]) == behauptet)
        ergebnis["presets"][name] = {"settings": {k: v for k, v in p.items() if k != "seed"}, "behauptet": behauptet, "seeds": 100, "treffer": treffer, "serien": serien}
        print(f"{name}: {treffer} von 100 Seeds mit Kategorie {behauptet}, {time.perf_counter() - t0:.0f} s", flush=True)
    schreibe_json(ergebnis, DATEI_VOREINST)
    print(f"FERTIG voreinst, {time.perf_counter() - t0:.0f} s", flush=True)


def check() -> None:
    pruefungen, fehler = EF.pruefe_stichprobe()
    for f in fehler:
        print("FEHLER:", f)
    print(f"GESAMT: {pruefungen} Prüfungen, {len(fehler)} Fehler")


if __name__ == "__main__":
    phase = sys.argv[1] if len(sys.argv) > 1 else ""
    {"messen": messen, "kreuz": kreuz, "zusatz": zusatz, "voreinst": voreinst, "check": check}.get(phase, lambda: print(__doc__))()
