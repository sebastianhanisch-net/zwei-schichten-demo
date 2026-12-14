"""Graphen-Bausteine: Zusammenhang (Union-Find), Brücken, Sprungzahlen, Längen und kürzeste Wege.

Alle Funktionen sind rein (kein Zustand, kein Zufall). Kanten sind Paare (i, j) mit i < j über den Knoten 0..n-1.
Längen verwenden nur `math.sqrt` (nach IEEE 754 exakt gerundet), damit Netze und kürzeste Wege auf jeder Plattform dieselben Bits haben."""

import heapq
import math


def uf_find(eltern: list, a: int) -> int:
    """Wurzel von a im Union-Find (mit Pfadkompression)."""
    while eltern[a] != a:
        eltern[a] = eltern[eltern[a]]
        a = eltern[a]
    return a


def komponenten(n: int, kanten) -> list[list[int]]:
    """Zusammenhangskomponenten des Graphen auf n Knoten mit den gegebenen Kanten (jede Komponente als Knotenliste)."""
    eltern = list(range(n))
    for a, b in kanten:
        ra, rb = uf_find(eltern, a), uf_find(eltern, b)
        if ra != rb:
            eltern[ra] = rb
    gruppen: dict[int, list[int]] = {}
    for v in range(n):
        gruppen.setdefault(uf_find(eltern, v), []).append(v)
    return list(gruppen.values())


def ist_zusammenhaengend(n: int, kanten) -> bool:
    return len(komponenten(n, kanten)) == 1


def bruecken(n: int, kanten) -> list[tuple[int, int]]:
    """Brücken eines einfachen Graphen (Kanten, deren Entfernen die Zahl der Komponenten erhöht), per Tiefensuche mit Low-Werten.

    Rekursionstiefe höchstens n; die Graphen der Demo haben höchstens 12 Knoten."""
    adj: list[list[tuple[int, int]]] = [[] for _ in range(n)]
    for k, (a, b) in enumerate(kanten):
        adj[a].append((b, k))
        adj[b].append((a, k))
    zeit = [0]
    tin = [-1] * n
    low = [0] * n
    gefunden: list[tuple[int, int]] = []

    def dfs(v: int, kante_hoch: int) -> None:
        tin[v] = low[v] = zeit[0]
        zeit[0] += 1
        for u, k in adj[v]:
            if k == kante_hoch:
                continue
            if tin[u] >= 0:
                low[v] = min(low[v], tin[u])
            else:
                dfs(u, k)
                low[v] = min(low[v], low[u])
                if low[u] > tin[v]:
                    gefunden.append(tuple(sorted(kanten[k])))

    for v in range(n):
        if tin[v] < 0:
            dfs(v, -1)
    return sorted(gefunden)


def bruecken_zahl(n: int, kanten) -> int:
    return len(bruecken(n, kanten))


def zweifach_kantenzusammenhaengend(n: int, kanten) -> bool:
    """Zusammenhängend und ohne Brücke (die Voraussetzung an L, damit der Ausfall einer Leitung L nicht zerlegt)."""
    return ist_zusammenhaengend(n, kanten) and not bruecken(n, kanten)


def sprungmatrix(n: int, kanten) -> list[list[int]]:
    """Kleinste Zahl von Kanten (Sprüngen) zwischen je zwei Knoten, -1 wenn nicht verbunden (Breitensuche)."""
    adj: list[list[int]] = [[] for _ in range(n)]
    for a, b in kanten:
        adj[a].append(b)
        adj[b].append(a)
    matrix = []
    for s in range(n):
        d = [-1] * n
        d[s] = 0
        schlange = [s]
        for v in schlange:
            for u in adj[v]:
                if d[u] < 0:
                    d[u] = d[v] + 1
                    schlange.append(u)
        matrix.append(d)
    return matrix


def abstand(punkte, i: int, j: int) -> float:
    """Luftlinie zwischen zwei Punkten (nur Grundrechenarten und sqrt: bitgleich auf jeder Plattform)."""
    dx = punkte[i][0] - punkte[j][0]
    dy = punkte[i][1] - punkte[j][1]
    return math.sqrt(dx * dx + dy * dy)


def faserlaengen(punkte, fasern) -> list[float]:
    return [abstand(punkte, i, j) for i, j in fasern]


def kuerzester_weg(n: int, fasern, laengen, s: int, t: int) -> list[int]:
    """Kürzester Weg s nach t (Dijkstra) als Knotenfolge.

    Gleichstandsregel: die Warteschlange ordnet nach (Entfernung, Knotennummer); ein Knoten bekommt seinen Vorgänger nur bei
    STRENG kleinerer Entfernung. Bei exakt gleichen Längen gilt also der zuerst gefundene Weg; Weg und Gleichstand sind damit festgelegt."""
    adj: list[list[tuple[int, float]]] = [[] for _ in range(n)]
    for k, (i, j) in enumerate(fasern):
        adj[i].append((j, laengen[k]))
        adj[j].append((i, laengen[k]))
    dist = [math.inf] * n
    vor = [-1] * n
    dist[s] = 0.0
    halde = [(0.0, s)]
    while halde:
        d, v = heapq.heappop(halde)
        if d > dist[v]:
            continue
        for u, c in adj[v]:
            if d + c < dist[u]:
                dist[u] = d + c
                vor[u] = v
                heapq.heappush(halde, (d + c, u))
    if dist[t] == math.inf:
        raise ValueError("kein Weg: P ist nicht zusammenhängend")
    weg = [t]
    while weg[-1] != s:
        weg.append(vor[weg[-1]])
    return weg[::-1]
