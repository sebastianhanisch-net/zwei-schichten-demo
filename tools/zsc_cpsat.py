"""Zweites Programm für die Existenzfrage mit CP-SAT (OR-Tools), nur für Tests und zum Einfrieren der Tabellen, NIE in der App (ortools steht nicht in requirements.txt).

Dieselbe Frage wie `zsc_modell.suche_wegwahl` (gibt es eine überlebensfähige Wegwahl?), aber anders gebaut: Boolesche Variablen statt ganzzahliger, Schnitte als Summen
über die Überlebensvariablen. Mit `kandidaten` bestimmt es zusätzlich die kleinste Zahl neuer Leitungen aus der Kandidatenliste, nach denen eine überlebensfähige
Wegwahl existiert (Zielfunktion: Zahl der gewählten Kandidaten, bewiesen nur bei Status OPTIMAL)."""

import os
import sys
import time
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
os.environ.setdefault("OMP_NUM_THREADS", "1")

import zsc_graph as G  # noqa: E402
from zsc_einbettung import fatale_fasern, faser_index, weg_fasern  # noqa: E402


def _schnitt_leitungen(leitungen, s):
    return [e for e, (u, v) in enumerate(leitungen) if (u in s) != (v in s)]


def _weg(n, fasern, wert, e, s, t):
    aus = [[] for _ in range(n)]
    for k, (i, j) in enumerate(fasern):
        if wert[(e, 2 * k)]:
            aus[i].append(j)
        if wert[(e, 2 * k + 1)]:
            aus[j].append(i)
    vor = {s: None}
    schlange = [s]
    for v in schlange:
        for u in aus[v]:
            if u not in vor:
                vor[u] = v
                schlange.append(u)
    assert t in vor, "Fluss ohne Weg"
    weg = [t]
    while weg[-1] != s:
        weg.append(vor[weg[-1]])
    return weg[::-1]


def loese(n, fasern, leitungen, kandidaten=(), zeitgrenze=60.0, max_runden=300, seed=0):
    """Rückgabe (status, wege, neue Leitungen, Runden); status "ja" | "nein" | "zeit". Mit Kandidaten: "ja" nur bei bewiesenem Optimum (OPTIMAL)."""
    from ortools.sat.python import cp_model

    t0 = time.perf_counter()
    alle = list(leitungen) + list(kandidaten)
    n_l, n_c, m_p = len(leitungen), len(kandidaten), len(fasern)
    boegen = []
    for i, j in fasern:
        boegen.append((i, j))
        boegen.append((j, i))
    schnitte = []
    gesehen = set()
    for v in range(n):
        s = frozenset([v])
        schnitte.append(s)
        gesehen.add(s)
    runde = 0
    while True:
        runde += 1
        m = cp_model.CpModel()
        x, nutz, wahl = {}, {}, {}
        for e in range(len(alle)):
            wahl[e] = 1 if e < n_l else m.NewBoolVar(f"s{e}")
            for a in range(2 * m_p):
                x[(e, a)] = m.NewBoolVar("x")
            for k in range(m_p):
                nutz[(e, k)] = m.NewBoolVar("u")
                m.Add(nutz[(e, k)] == x[(e, 2 * k)] + x[(e, 2 * k + 1)])
            u0, v0 = alle[e]
            for v in range(n):
                aus = [x[(e, a)] for a in range(2 * m_p) if boegen[a][0] == v]
                ein = [x[(e, a)] for a in range(2 * m_p) if boegen[a][1] == v]
                rhs = wahl[e] if v == u0 else ((-wahl[e] if e >= n_l else -1) if v == v0 else 0)
                m.Add(sum(aus) - sum(ein) == rhs)
        ueb = {}
        for s in schnitte:
            ce = _schnitt_leitungen(alle, s)
            for f in range(m_p):
                terme, konst = [], 0
                for e in ce:
                    if e < n_l:
                        terme.append(-nutz[(e, f)])
                        konst += 1
                    else:
                        if (e, f) not in ueb:
                            sv = m.NewBoolVar("sv")
                            m.Add(sv <= wahl[e])
                            m.Add(sv + nutz[(e, f)] <= 1)
                            ueb[(e, f)] = sv
                        terme.append(ueb[(e, f)])
                m.Add(sum(terme) + konst >= 1)
        if n_c:
            m.Minimize(sum(wahl[e] for e in range(n_l, n_l + n_c)))
        loeser = cp_model.CpSolver()
        loeser.parameters.num_workers = 1
        loeser.parameters.random_seed = seed
        rest = zeitgrenze - (time.perf_counter() - t0)
        if rest <= 0 or runde > max_runden:
            return "zeit", None, None, runde
        loeser.parameters.max_time_in_seconds = rest
        st = loeser.Solve(m)
        if st == cp_model.INFEASIBLE:
            return "nein", None, None, runde
        if st not in (cp_model.OPTIMAL, cp_model.FEASIBLE) or (n_c and st != cp_model.OPTIMAL):
            return "zeit", None, None, runde
        wert = {k: loeser.Value(v) for k, v in x.items()}
        gewaehlt = [e for e in range(len(alle)) if e < n_l or loeser.Value(wahl[e])]
        kanten = [alle[e] for e in gewaehlt]
        wege = [_weg(n, fasern, wert, e, alle[e][0], alle[e][1]) for e in gewaehlt]
        fatal = fatale_fasern(n, fasern, kanten, wege)
        if not fatal:
            return "ja", wege, [alle[e] for e in gewaehlt if e >= n_l], runde
        index = faser_index(fasern)
        neu = False
        for f in fatal:
            lebend = [kanten[i] for i in range(len(kanten)) if f not in weg_fasern(wege[i], index)]
            for komp in G.komponenten(n, lebend):
                s = frozenset(komp)
                if s not in gesehen and len(s) < n:
                    gesehen.add(s)
                    schnitte.append(s)
                    neu = True
        if not neu:
            raise RuntimeError("verletzter Schnitt schon bekannt (Modellfehler)")
