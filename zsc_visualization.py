"""Plotly-Abbildungen (alle Achsen fest, fixedrange): die zwei Schichten, Vergleichsbalken und Verteilungen."""

import plotly.graph_objects as go

import zsc_constants as C
import zsc_einbettung as E
import zsc_graph as G
from zsc_instanzen import Netz

KURZ = {"geo_q25": "wie geografisch", "mix25": "¼ vertauscht", "mix50": "½ vertauscht", "mix75": "¾ vertauscht", "zufall": "zufällig", "express": "Schnellleitungen"}


def _rahmen(punkte):
    xs = [p[0] for p in punkte]
    ys = [p[1] for p in punkte]
    rand = 0.12
    return [min(xs) - rand, max(xs) + rand], [min(ys) - rand, max(ys) + rand]


def _layout(fig: go.Figure, punkte, titel: str, hoehe: int = 380) -> go.Figure:
    xr, yr = _rahmen(punkte)
    fig.update_layout(
        title=dict(text=titel, font=dict(size=14)), height=hoehe, margin=dict(l=8, r=8, t=40, b=8), showlegend=False,
        xaxis=dict(range=xr, visible=False, fixedrange=True), yaxis=dict(range=yr, visible=False, fixedrange=True),
        plot_bgcolor="rgba(0,0,0,0)",
    )
    return fig


def _knoten(fig: go.Figure, netz: Netz, farben=None) -> None:
    xs = [p[0] for p in netz.punkte]
    ys = [p[1] for p in netz.punkte]
    farben = farben or [C.COLOR_HERVOR] * netz.n
    fig.add_trace(go.Scatter(x=xs, y=ys, mode="markers+text", text=[str(v) for v in range(netz.n)], textposition="middle center",
                             textfont=dict(color="white", size=12), marker=dict(size=24, color=farben, line=dict(width=1, color="white")),
                             hovertext=[f"Knoten {v}" for v in range(netz.n)], hoverinfo="text"))


def _linie(fig: go.Figure, netz: Netz, kante, farbe: str, breite: float, strich: str = "solid") -> None:
    (x0, y0), (x1, y1) = netz.punkte[kante[0]], netz.punkte[kante[1]]
    fig.add_trace(go.Scatter(x=[x0, x1], y=[y0, y1], mode="lines", line=dict(color=farbe, width=breite, dash=strich), hoverinfo="skip"))


def build_physisch(netz: Netz, wege, ausfall: int | None, hervor: int | None) -> go.Figure:
    """Schicht unten: die Fasern (Breite = Zahl der Leitungen darüber), der Weg einer gewählten Leitung hervorgehoben, eine ausgefallene Faser rot."""
    fig = go.Figure()
    last = E.faser_belastung(netz, wege)
    for f, kante in enumerate(netz.fasern):
        _linie(fig, netz, kante, C.COLOR_FASER, 2 + 1.5 * min(last[f], 6))
    if hervor is not None:
        index = E.faser_index(netz.fasern)
        for f in E.weg_fasern(wege[hervor], index):
            _linie(fig, netz, netz.fasern[f], C.COLOR_HERVOR, 7)
    if ausfall is not None:
        _linie(fig, netz, netz.fasern[ausfall], C.COLOR_FEHLER, 7, "dot")
    for f, kante in enumerate(netz.fasern):
        if last[f]:
            mx = (netz.punkte[kante[0]][0] + netz.punkte[kante[1]][0]) / 2
            my = (netz.punkte[kante[0]][1] + netz.punkte[kante[1]][1]) / 2
            fig.add_annotation(x=mx, y=my, text=str(last[f]), showarrow=False, bgcolor="rgba(255,255,255,0.88)", font=dict(size=11, color="#333"), borderpad=1)
    _knoten(fig, netz)
    titel = "Fasern (Schicht unten): Zahl = Leitungen über der Faser" + (f"; Faser {netz.fasern[ausfall][0]}–{netz.fasern[ausfall][1]} fällt aus" if ausfall is not None else "")
    return _layout(fig, netz.punkte, titel)


def build_logisch(netz: Netz, wege, ausfall: int | None, hervor: int | None) -> go.Figure:
    """Schicht oben: die Leitungen (grün: bleibt, rot gestrichelt: fällt mit der Faser aus); Knotenfarbe = Komponente von L nach dem Ausfall."""
    fig = go.Figure()
    index = E.faser_index(netz.fasern)
    farben = None
    if ausfall is not None:
        for e, kante in enumerate(netz.leitungen):
            if ausfall in E.weg_fasern(wege[e], index):
                _linie(fig, netz, kante, C.COLOR_FEHLER, 3, "dash")
            else:
                _linie(fig, netz, kante, C.COLOR_OK, 3)
        teile = sorted(E.teile_nach_ausfall(netz, wege, ausfall), key=min)
        farben = [C.KOMPONENTEN_FARBEN[0]] * netz.n
        for k, teil in enumerate(teile):
            for v in teil:
                farben[v] = C.KOMPONENTEN_FARBEN[k % len(C.KOMPONENTEN_FARBEN)]
        titel = "Leitungen (Schicht oben): " + ("L bleibt zusammenhängend" if len(teile) == 1 else f"L zerfällt in {len(teile)} Teile")
    else:
        for kante in netz.leitungen:
            _linie(fig, netz, kante, C.COLOR_OK, 3)
        titel = "Leitungen (Schicht oben): alle Fasern heil"
    if hervor is not None:
        _linie(fig, netz, netz.leitungen[hervor], C.COLOR_HERVOR, 7)
    _knoten(fig, netz, farben)
    return _layout(fig, netz.punkte, titel)


def build_gegenlage(namen, ka, kb, m) -> go.Figure:
    """Balken je Beschriftung: Anteil (a) und (b) in Prozent, Fehlerbalken = Standardfehler in Prozentpunkten (Eingaben: Listen gleicher Länge)."""
    from zsc_eingefroren import standardfehler_punkte as se

    fig = go.Figure()
    for titel, werte, farbe in (("(a) kürzeste Wegwahl nicht überlebensfähig", ka, C.COLOR_A), ("(b) gar keine überlebensfähige Wegwahl", kb, C.COLOR_B)):
        fig.add_trace(go.Bar(name=titel, x=[KURZ.get(n, n) for n in namen], y=[100.0 * k / mm if mm else 0.0 for k, mm in zip(werte, m)], marker_color=farbe,
                             error_y=dict(type="data", array=[se(k, mm) for k, mm in zip(werte, m)], visible=True)))
    fig.update_layout(barmode="group", height=360, margin=dict(l=10, r=10, t=30, b=10), yaxis=dict(title="Anteil der Instanzen in %", range=[0, 108], fixedrange=True),
                      xaxis=dict(fixedrange=True), legend=dict(orientation="h", y=1.15))
    return fig


def build_gruppen(namen, kb, m) -> go.Figure:
    """Anteil (b) je Gruppe nach dem Anteil der Leitungen, die selbst Fasern sind."""
    from zsc_eingefroren import standardfehler_punkte as se

    fig = go.Figure(go.Bar(x=namen, y=[100.0 * k / mm if mm else 0.0 for k, mm in zip(kb, m)], marker_color=C.COLOR_B,
                           error_y=dict(type="data", array=[se(k, mm) for k, mm in zip(kb, m)], visible=True), text=[f"{k} von {mm}" for k, mm in zip(kb, m)], textposition="outside"))
    fig.update_layout(height=320, margin=dict(l=10, r=10, t=30, b=10), yaxis=dict(title="(b) in % der Instanzen", range=[0, 118], fixedrange=True),
                      xaxis=dict(title="Anteil der Leitungen, die selbst Fasern sind", fixedrange=True))
    return fig


def build_zusatz(verteilung: dict) -> go.Figure:
    """Zusatzleitungen (eingefroren): je n Balken für 1, 2, 3 oder mehr und ohne Ergebnis (Zeitgrenze)."""
    fig = go.Figure()
    for schluessel, name, farbe in (("k1", "1 Leitung", C.COLOR_OK), ("k2", "2 Leitungen", C.COLOR_A), ("k3", "3 oder mehr", C.COLOR_FEHLER), ("zeit", "ohne Ergebnis (Zeitgrenze)", C.COLOR_FASER)):
        fig.add_trace(go.Bar(name=name, x=[f"n = {n}" for n in verteilung], y=[v[schluessel] for v in verteilung.values()], marker_color=farbe))
    fig.update_layout(barmode="stack", height=300, margin=dict(l=10, r=10, t=30, b=10), yaxis=dict(title="Instanzen ohne Wegwahl", fixedrange=True), xaxis=dict(fixedrange=True),
                      legend=dict(orientation="h", y=1.18))
    return fig


def teile_text(netz: Netz, wege, ausfall: int) -> str:
    """Text zum Ausfall: Zahl der ausgefallenen Leitungen und der Teile von L."""
    index = E.faser_index(netz.fasern)
    weg = sum(1 for e in range(len(netz.leitungen)) if ausfall in E.weg_fasern(wege[e], index))
    teile = G.komponenten(netz.n, [k for e, k in enumerate(netz.leitungen) if ausfall not in E.weg_fasern(wege[e], index)])
    wirkung = "1 Leitung läuft darüber und fällt weg" if weg == 1 else f"{weg} Leitungen laufen darüber und fallen weg"
    return f"Faser {netz.fasern[ausfall][0]}–{netz.fasern[ausfall][1]} fällt aus: {wirkung}; L besteht danach aus {len(teile)} Teil{'en' if len(teile) != 1 else ''}."
