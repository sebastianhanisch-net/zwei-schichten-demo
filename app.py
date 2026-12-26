"""Zwei Schichten: Wann überlebt ein Netz den Ausfall einer Faser? - interaktive Konzepte-Demo
Sebastian Hanisch - Operations Research und Machine Learning

Unten die Fasern, oben die Leitungen: jede Leitung läuft über einen Weg aus Fasern (die Wegwahl). Die Demo zählt an erfundenen Netzen, wann der kürzeste Weg je Leitung
den Ausfall einer einzelnen Faser übersteht, wann eine andere Wegwahl hilft, wann es gar keine gibt und was eine zusätzliche Leitung bringt.

Lauffähig mit: streamlit run app.py
"""

import streamlit as st

# ruff: noqa: E402  (die Hilfsimporte stehen absichtlich hinter dem ersten Aufruf von modul_frisch)
import modul_frisch

modul_frisch.aktualisieren(__file__)      # vor den Hilfsimporten: nach einem Update neu laden, bevor einzelne Namen importiert werden

import zsc_aufzaehlung as AU
import zsc_constants as C
import zsc_eingefroren as EF
import zsc_einbettung as E
import zsc_evaluation as EV
import zsc_modell as M
import zsc_visualization as V
from zsc_layout import dunkles_design, kopf_css
from zsc_presets import (
    bounds,
    init_session_state_defaults,
    load_permalink_settings,
    randomize_seed,
    sidebar_presets,
    sync_query_params,
)

modul_frisch.aktualisieren(__file__)      # zweiter Aufruf: Stand der eben erst geladenen Hilfsmodule merken

st.set_page_config(page_title="Zwei Schichten – Sebastian Hanisch", layout="wide")


# --- zwischengespeicherte Rechnungen (Schlüssel: alle Eingaben, einschließlich Zufalls-Seed) -------------------------------------------------------

@st.cache_data(show_spinner=False)
def _einzel(s):
    return EV.analysiere_einzel(s)


@st.cache_data(show_spinner=False)
def _serie(s):
    return EV.lauf_serie(s)


@st.cache_data(show_spinner=False)
def _zusatz_live(s):
    netz = EV.netz_zu(s)
    return AU.kleinste_zusatzzahl(netz.n, netz.fasern, netz.leitungen, max_zusatz=3, knoten=C.KNOTEN_AUFZ)


@st.cache_data(show_spinner=False)
def _hand(name):
    return EV.handbeispiel_zahlen(name)


@st.cache_data(show_spinner=False)
def _zeilen():
    return EF.lade_zeilen()


@st.cache_data(show_spinner=False)
def _kern():
    return EV.kernzahlen(_zeilen())


@st.cache_data(show_spinner=False)
def _c7():
    """Zweite Falle: P = C7 hoch 2 (7 Knoten, Grad 4), L = Ring in Dreierschritten; keine Leitung ist selbst eine Faser."""
    n = 7
    fasern = tuple(sorted({(min(i, (i + d) % n), max(i, (i + d) % n)) for i in range(n) for d in (1, 2)}))
    leitungen = tuple(sorted({(min(i, (i + 3) % n), max(i, (i + 3) % n)) for i in range(n)}))
    suche = M.suche_wegwahl(n, fasern, leitungen, 10.0)
    laengen = sorted(len(w) - 1 for w in suche.wege) if suche.status == "ja" else []
    return len(fasern), len(leitungen), len(set(fasern) & set(leitungen)), suche.status, laengen


def zeige(kind_text):
    kind, text = kind_text
    getattr(st, kind)(text)


def zeige_schichten(netz, wege, schluessel, hervorhebung=True):
    """Beide Schichten nebeneinander, dazu der Schieber „Faser fällt aus“ und die Wahl einer Leitung, deren Weg hervorgehoben wird."""
    optionen_faser = ["keine"] + [f"{a}–{b}" for a, b in netz.fasern]
    spalte_a, spalte_b = st.columns(2)
    with spalte_a:
        wahl = st.select_slider("Faser fällt aus", options=optionen_faser, value="keine", key=f"ausfall_{schluessel}",
                                help="Wählt eine Faser (Knotenpaar), die ausfällt: alle Leitungen über sie fallen weg.")
    hervor = None
    if hervorhebung:
        optionen_leitung = ["keine"] + [f"{a}–{b}" for a, b in netz.leitungen]
        with spalte_b:
            wahl_l = st.selectbox("Weg einer Leitung hervorheben", optionen_leitung, key=f"leitung_{schluessel}")
        hervor = None if wahl_l == "keine" else optionen_leitung.index(wahl_l) - 1
    ausfall = None if wahl == "keine" else optionen_faser.index(wahl) - 1
    links, rechts = st.columns(2)
    links.plotly_chart(V.build_physisch(netz, wege, ausfall, hervor), width="stretch", key=f"phys_{schluessel}")
    rechts.plotly_chart(V.build_logisch(netz, wege, ausfall, hervor), width="stretch", key=f"log_{schluessel}")
    if ausfall is not None:
        st.caption(V.teile_text(netz, wege, ausfall))


# --- Kopf und Einleitung ---------------------------------------------------------------------------------------------------------------------------

st.html(kopf_css(dunkles_design()))
with st.container(key="kopf"):
    st.title("🧩 Zwei Schichten: Wann überlebt ein Netz den Ausfall einer Faser?")
st.markdown(
    """
Ein Datennetz hat **zwei Schichten**: unten die **Fasern** (die verlegten Kabel), oben die **Leitungen** (die Verbindungen zwischen den Knoten, die ein Anbieter schaltet).
Jede Leitung läuft über einen Weg aus Fasern, die **Wegwahl**. Fällt eine Faser aus, fallen alle Leitungen weg, die über sie laufen; das Netz oben ist **überlebensfähig**,
wenn es danach zusammenhängend bleibt. Die Demo zählt an **erfundenen** Netzen, wann der kürzeste Weg je Leitung dafür reicht, wann eine andere Wegwahl hilft, wann es gar keine
gibt und was eine zusätzliche Leitung bringt.

Weiter unten: die **Kernfrage** mit Verdikt, vier weitere **Experimente** und die Expander **⚠️ Annahmen, Grenzen und bekannte Probleme** und **📐 Mathematische Formulierung**.
"""
)

# erklaerseite:einfach:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ein-graben-zwei-leitungen-erklaert.json, nicht von Hand ändern)
with st.expander("💬 In einfachen Worten"):
    st.markdown(
        """
Stellen Sie sich zwei Karten übereinander vor. Unten liegen die Kabel im Boden, die Fasern. Oben stehen die Verbindungen, die ein Unternehmen zwischen seinen Standorten gebucht hat, die Leitungen. Jede Leitung muss unten irgendeinen Weg entlang laufen, das ist die Wegwahl. Fällt eine Faser aus, sind alle Leitungen weg, die darüber liefen.

Oben sieht das Netz vielleicht robust aus. Unten hängen aber womöglich mehrere Leitungen an derselben Faser, so wie zwei Leitungen im selben Graben. Sicher ist das obere Netz nur, wenn nach dem Ausfall jeder einzelnen Faser noch alle Standorte miteinander verbunden bleiben. Dann heißt es überlebensfähig.

Die Demo prüft an erfundenen Netzen, ob der kürzeste Weg für jede Leitung dafür reicht, ob eine andere Wegwahl das Netz rettet und wann gar nichts hilft. Sie findet einen Zusammenhang, keine nachgewiesene Ursache.

[Ausführlich und verständlich erklärt, mit Fachteil](https://sebastianhanisch.net/ein-graben-zwei-leitungen-erklaert.html)
        """
    )
# erklaerseite:einfach:end

with st.expander("So funktioniert die Überlebensfähigkeit in zwei Schichten", expanded=True):
    st.markdown(
        """
* **P** (die Fasern) und **L** (die Leitungen) sind zwei Netze auf denselben Knoten. Die Fasern haben Längen (die Luftlinie bei den erfundenen Netzen, feste Längen bei den Handbeispielen).
* Eine **Wegwahl** (auch Einbettung, englisch *mapping*) legt für jede Leitung einen einfachen Weg in P fest. Ein Weg kann nur eine Faser lang sein: dann ist die Leitung **selbst eine Faser**.
* **Überlebensfähig** (englisch *survivable mapping*) heißt: Nach dem Ausfall **jeder einzelnen Faser** bleibt L ohne die Leitungen über diese Faser zusammenhängend.
  Eine Faser, deren Ausfall L zerlegt, heißt hier **fatal**. Nur Einzelausfälle von Fasern; keine Knotenausfälle, keine Kapazitäten.
* Zwei kantendisjunkte Wege **in L** (Menger) sichern nichts, wenn ihre Leitungen unten dieselbe Faser benutzen (gemeinsames Risiko, *shared risk*): Ein Ausfall nimmt dann mehrere Leitungen zugleich weg.
* Zwei Zählungen je Instanz (Zähleinheit: Instanzen = Paare (P, L)): **(a)** die Wegwahl „jede Leitung auf ihrem kürzesten Weg“ ist nicht überlebensfähig; **(b)** es gibt gar keine überlebensfähige Wegwahl.
  Gilt (a), aber nicht (b), ist die Instanz **umlegbar**.
* Existenz wird mit einem ganzzahligen Programm gelöst (`scipy.optimize.milp`, HiGHS), dessen Schnittbedingungen erst bei Bedarf nachgeladen werden; bei n = 6 prüft zusätzlich eine Aufzählung aller Wegwahlen (mit Rechengrenze in Suchknoten).
"""
    )

st.caption("🔗 Die Adresszeile oben spiegelt Ihre aktuelle Konfiguration wider – einfach kopieren, um ein Szenario zu teilen.")

load_permalink_settings()
init_session_state_defaults()

# --- Seitenleiste ----------------------------------------------------------------------------------------------------------------------------------

with st.sidebar:
    sidebar_presets()  # Schnellstart oben, das aktive Preset ist hervorgehoben
    st.header("⚙️ Einstellungen")
    st.markdown("**Netz für die Experimente 1 bis 3 und 5**")
    quelle = st.selectbox("Welches Netz?", C.QUELLE_OPTIONS, key="quelle_select", format_func=C.QUELLE_LABEL.get,
                          help="Ein erfundenes Netz aus dem Zufalls-Seed oder eines der drei festen Handbeispiele mit 6 Knoten.")
    hand = quelle != "netz"
    n = st.slider("Knoten n", *bounds("n_slider"), key="n_slider", disabled=hand, help="Zahl der Knoten (gemeinsam für Fasern und Leitungen).")
    st.markdown("**Leitungen und Fasern**")
    grad = st.radio("Mittlerer Grad der Fasern", C.GRAD_OPTIONS, key="grad_radio", horizontal=True,
                    help="Zahl der Fasern je Knoten im Mittel: mindestens 3 oder 4 (bei einem Teil der Netze etwas mehr).")
    dichte = st.selectbox("Zahl der Leitungen", C.DICHTE_OPTIONS, key="dichte_select", format_func=C.DICHTE_LABEL.get,
                          help="Nur der Ring (n Leitungen) oder etwa 1,2 n bzw. 1,5 n Leitungen. Mehr Leitungen sind mehr Auswahl für das Netz oben.")
    beschr = st.selectbox("Leitungen auf eigener Faser", C.BESCHR_OPTIONS, key="beschr_select", format_func=C.BESCHR_LABEL.get,
                          help="Wie viele Leitungen sind selbst eine Faser? „Wie geografisch“: die meisten. „Zufällig“: knapp die Hälfte. „Schnellleitungen“: fast keine.")
    if hand:
        st.caption("Bei einem Handbeispiel gelten Knoten und Zufalls-Seed nicht; Fasern, Zahl der Leitungen und Beschriftung wirken nur auf Experiment 4.")
    seed = st.number_input("Zufalls-Seed der Instanz", *bounds("seed_input"), key="seed_input", step=1, disabled=hand)
    st.button("🎲 Neue Instanz generieren", width="stretch", on_click=randomize_seed, disabled=hand)

sync_query_params({"quelle_select": quelle, "n_slider": int(n), "grad_radio": int(grad), "dichte_select": int(dichte), "beschr_select": beschr, "seed_input": int(seed)})

settings = EV.Settings(quelle, int(n), int(grad), int(dichte), beschr, int(seed))
einzel = _einzel(settings)
netz = einzel.netz
wege = [list(w) for w in einzel.wege]
schluessel = f"{quelle}_{netz.n}_{grad}_{dichte}_{beschr}_{seed}"

if einzel.widerspruch:
    st.error("Die Prüfer oder Verfahren widersprechen sich bei dieser Instanz. Das sollte nie vorkommen; bitte Einstellungen notieren und melden.")

# --- Ergebnis (Experiment 1, angezeigte Instanz) ---------------------------------------------------------------------------------------------------

st.markdown("## 🎯 Ergebnis")
if hand:
    st.caption(f"{C.QUELLE_LABEL[quelle]}: festes Netz P mit 6 Knoten und 8 Fasern (Längen 2, 2, 2, 2, 2, 3, 4, 4).")
else:
    st.caption(f"Angezeigt: das Netz Nummer 0 von {C.N_INSTANZEN} zum Zufalls-Seed {seed}; die Zählung unten läuft über alle {C.N_INSTANZEN}.")
auf = len(set(netz.fasern) & set(netz.leitungen))
m1, m2, m3, m4 = st.columns(4)
m1.metric("Fasern (P)", len(netz.fasern))
m2.metric("Leitungen (L)", len(netz.leitungen))
m3.metric("Leitungen auf eigener Faser", f"{auf} von {len(netz.leitungen)}", help="Anteil der Leitungen, die selbst eine Faser sind: je höher, desto weniger Umwege unten.")
m4.metric("Fatale Fasern (kürzeste Wegwahl)", len(einzel.fatal), help="Fasern, deren Ausfall L bei der kürzesten Wegwahl zerlegt.")
zeige_schichten(netz, wege, schluessel)
if einzel.fatal:
    st.caption("Fatal bei der kürzesten Wegwahl: " + ", ".join(f"{netz.fasern[f][0]}–{netz.fasern[f][1]}" for f in einzel.fatal) + ".")
zeige(EV.verdict_einzel(not einzel.fatal, einzel.status, len(einzel.fatal), einzel.geaendert, len(netz.leitungen), einzel.schnitte,
                        einzel.beste_fatale, einzel.aufgezaehlt, einzel.beste_bewiesen))

# --- Kernfrage -------------------------------------------------------------------------------------------------------------------------------------

st.markdown("## ❓ Kernfrage: Genügt es, jede Leitung auf ihren kürzesten Weg zu legen?")
if hand:
    st.info("Für die Handbeispiele gibt es nur ein Netz; die Zählung über viele Netze gibt es für erfundene Netze mit Zufalls-Seed (Regler „Welches Netz?“).")
else:
    with st.spinner(f"Rechne {C.N_INSTANZEN} Netze (höchstens etwa {int(C.ZEIT_BUDGET) + 2} Sekunden) ..."):
        serie = _serie(settings)
    k1, k2, k3 = st.columns(3)
    k1.metric("Kürzeste Wegwahl nicht überlebensfähig (a)", f"{serie.ka} von {serie.n_inst}")
    k2.metric("Gar keine überlebensfähige Wegwahl (b)", f"{serie.kb} von {serie.n_inst}")
    k3.metric("Leitungen auf eigener Faser (Mittel)", f"{EV.de(100 * serie.auf_fasern, 0)} %",
              help="Summe der Leitungen auf Fasern geteilt durch die Summe aller Leitungen über die Netze der Zählung.")
    zeige(EV.verdict_serie(serie, beschr))
    st.caption(f"Die {serie.n_inst} Netze P haben die Nummern 0 bis {serie.n_inst - 1} zum Zufalls-Seed. Rechenzeit dieser Zählung auf diesem Rechner: {EV.de(serie.sekunden, 1)} s; "
               f"das Programm bekommt je Instanz höchstens {EV.de(C.ZEIT_JE_INSTANZ, 0)} s und alle zusammen höchstens {EV.de(C.ZEIT_BUDGET, 0)} s.")

st.markdown("---")

# --- Experiment 2 ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 2: Gibt es irgendeine überlebensfähige Wegwahl?")
st.markdown(
    "Fällt die kürzeste Wegwahl durch, sucht das ganzzahlige Programm (Zeitgrenze "
    f"{EV.de(C.ZEIT_EXISTENZ, 0)} s) eine andere. Gibt es keine, zeigt die Demo die beste gefundene Wegwahl: die mit den wenigsten fatalen Fasern."
)
if not einzel.fatal:
    st.success("Die kürzeste Wegwahl ist hier schon überlebensfähig; es gibt nichts umzulegen.")
elif einzel.status == "ja":
    ueb_wege = [list(w) for w in einzel.gefunden]
    st.markdown(f"Gefundene überlebensfähige Wegwahl: **{einzel.geaendert} von {len(netz.leitungen)} Leitungen** laufen anders als auf dem kürzesten Weg.")
    zeile = []
    for (u, v), alt, neu in zip(netz.leitungen, wege, ueb_wege):
        if alt != neu:
            zeile.append({"Leitung": f"{u}–{v}", "kürzester Weg": " – ".join(map(str, alt)), "gefundener Weg": " – ".join(map(str, neu))})
    st.dataframe(zeile, hide_index=True)
    st.plotly_chart(V.build_physisch(netz, ueb_wege, None, None), width="stretch", key=f"exist_phys_{schluessel}")
elif einzel.status == "nein":
    st.markdown("Beste gefundene Wegwahl (wenigste fatale Fasern); Zahl in der Zeile darunter.")
    st.plotly_chart(V.build_physisch(netz, [list(w) for w in einzel.beste_wege], None, None), width="stretch", key=f"beste_phys_{schluessel}")
else:
    st.info("Die Zeitgrenze wurde erreicht: Die Demo kann hier weder eine überlebensfähige Wegwahl zeigen noch ihre Nichtexistenz belegen.")

st.markdown("---")

# --- Experiment 3 ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 3: Eine Leitung mehr")
st.markdown(
    "Gibt es keine überlebensfähige Wegwahl, hilft oft eine **Zusatzleitung**. Die Zahl der nötigen Zusatzleitungen ist für Netze mit mehr als 6 Knoten **eingefroren** "
    "(vorab mit einem zweiten Verfahren, CP-SAT, an einer Teilstichprobe gerechnet); live gibt es sie für Netze mit 6 Knoten durch Aufzählung."
)
verteilung = EV.zusatz_verteilung(EF.lade())
st.plotly_chart(V.build_zusatz(verteilung), width="stretch", key="zusatz_chart")
tabelle_zusatz = [{"n": n_, "Instanzen": v["m"], "1 Zusatzleitung": v["k1"], "2": v["k2"], "3 oder mehr": v["k3"], "ohne Ergebnis": v["zeit"],
                   "Mittel der gefundenen": round(v["mittel"], 2)} for n_, v in verteilung.items()]
st.dataframe(tabelle_zusatz, hide_index=True)
st.caption("Teilstichprobe: Instanzen ohne überlebensfähige Wegwahl aus der Messreihe, nur zufällige und gemischte Beschriftung, Netze P mit den Nummern 0 bis 9. "
           "Keine geografischen Instanzen darunter, weil es dort fast nie keine Wegwahl gibt. Messung mit Zeitgrenze; „ohne Ergebnis“ heißt: weder Optimum noch Unlösbarkeit bewiesen.")
if netz.n <= 6:
    if einzel.status == "nein":
        with st.spinner("Zähle Zusatzleitungen ..."):
            status_z, k_z, extra = _zusatz_live(settings)
        zeige(EV.verdict_zusatz(status_z, k_z, 3, netz.n))
        if status_z == "ja" and extra:
            st.caption("Eine Menge von Zusatzleitungen, die genügt: " + ", ".join(f"{a}–{b}" for a, b in extra) + ".")
    elif einzel.status == "zeit":
        zeige(EV.verdict_zusatz("zeit", None, 3, netz.n))
    else:
        zeige(EV.verdict_zusatz("ja", 0, 3, netz.n))
else:
    st.info("Für Netze mit mehr als 6 Knoten gibt es hier nur die gespeicherten Messwerte. Live: Regler „Knoten n“ auf 6 oder ein Handbeispiel wählen.")

st.markdown("---")

# --- Experiment 4 ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 4: Leitungen auf eigener Faser (gemessene Reihen)")
zeilen = _zeilen()
kern = _kern()
st.markdown(
    "Hier zählt der **Anteil der Leitungen, die selbst eine Faser sind**: Er geht in den Reihen mit dem Durchfallen zusammen. Die Knotenzahl wurde nur von 8 bis 12 verglichen; "
    "ein Einfluss ist nicht bestätigt, aber auch nicht ausgeschlossen. Die Tabelle zeigt die eingefrorene Messreihe: "
    f"Netze P als Kürzeste-Kanten-Netz mit n = 8 und 10 (je 100 Netze P), Grad {grad}, {C.DICHTE_LABEL[dichte]}; "
    "(a) und (b) sind wie oben definiert, die Fehlerbalken sind Standardfehler in Prozentpunkten."
)
tabelle = EV.tabelle_beschriftungen(zeilen, int(grad), int(dichte))
namen = list(tabelle)
st.plotly_chart(V.build_gegenlage(namen, [tabelle[b].ka for b in namen], [tabelle[b].kb for b in namen], [tabelle[b].m for b in namen]), width="stretch", key="gegenlage_chart")
st.dataframe(
    [{"Beschriftung": C.BESCHR_LABEL[b], "Leitungen auf Fasern": 100 * tabelle[b].auf_fasern,
      "(a) kürzeste fatal": f"{tabelle[b].ka} von {tabelle[b].m}", "(a) in %": 100 * tabelle[b].ka / tabelle[b].m,
      "(b) keine Wegwahl": f"{tabelle[b].kb} von {tabelle[b].m}", "(b) in %": 100 * tabelle[b].kb / tabelle[b].m} for b in namen if tabelle[b].m],
    hide_index=True,
    column_config={"Leitungen auf Fasern": st.column_config.NumberColumn(format="%.0f %%"), "(a) in %": st.column_config.NumberColumn(format="%.1f %%"),
                   "(b) in %": st.column_config.NumberColumn(format="%.1f %%")},
)
if int(dichte) == 0:
    st.caption("Beim reinen Ring gibt es in der Messreihe nur eine geografische Variante (q hat ohne Sehnen keine Bedeutung).")
pooled_geo = EF.waehle(zeilen, reihen="haupt", n=(8, 10), grad=int(grad), dichte=int(dichte), beschr=EV.GEO)
paare_geo = EF.paare_ohne_einbettung(pooled_geo if int(dichte) else EF.waehle(zeilen, reihen="haupt", n=(8, 10), grad=int(grad), dichte=int(dichte), beschr="geo_q0"))
ref = tabelle[EV.GEO] if tabelle[EV.GEO].m else EF.zaehlung(EF.waehle(zeilen, reihen="haupt", n=(8, 10), grad=int(grad), dichte=0, beschr="geo_q0"))
geo_gesamt = EF.zaehlung(EF.waehle(zeilen, beschr=EF.GEO_NAMEN))
zeige(EV.verdict_gegenlage(beschr, int(dichte), tabelle[beschr] if tabelle[beschr].m else ref, ref, paare_geo, geo_gesamt))

with st.expander("Wie hängt (b) am Anteil der Leitungen auf Fasern? (alle Beschriftungen, Dichten über dem Ring)"):
    gr = kern["gruppen"]
    st.plotly_chart(V.build_gruppen([g[0] for g in gr], [g[3] for g in gr], [g[1] for g in gr]), width="stretch", key="gruppen_chart")
    st.caption("Gruppierung nach dem Anteil auf Fasern je Instanz, kein Eingriff: Die Gruppen mischen Beschriftungen, Dichten, Grade und n; die Tabelle zeigt einen Zusammenhang, "
               "keine Ursache. Beim reinen Ring (n Leitungen) ist (b) in jeder Gruppe häufiger.")

st.markdown("---")

# --- Experiment 5 ----------------------------------------------------------------------------------------------------------------------------------

st.markdown("## 🔬 Experiment 5: Handbeispiel Schritt für Schritt (und zwei Fallen)")
st.markdown(
    "Dasselbe Netz P mit 6 Knoten, drei verschiedene Netze L oben. Alle Wegwahlen werden **aufgezählt** (jede Leitung kann jeden einfachen Weg nehmen); "
    "die Gesamtzahl der Wegwahlen lässt sich von Hand nachrechnen; die Zahl der überlebensfähigen wurde durch vollständiges Aufzählen bestimmt."
)
tab_l3, tab_l1, tab_l2 = st.tabs(["L3: Ring auf den Fasern", "L1: kürzeste fatal, andere Wegwahl heil", "L2: gar keine Wegwahl hilft"])
for tab, name, text in (
    (tab_l3, "L3", "L3 ist der Außenring von P: jede Leitung ist selbst eine Faser."),
    (tab_l1, "L1", "L1 hat 7 Leitungen und ist 2-kantenzusammenhängend; die kürzeste Wegwahl fällt trotzdem durch."),
    (tab_l2, "L2", "L2 ist ein Ring 0-1-3-5-4-2-0, der kein Teilnetz von P ist."),
):
    with tab:
        hn = EV.hand_netz(name)
        hw = [list(w) for w in E.kuerzeste_wegwahl(hn)]
        z = _hand(name)
        st.markdown(f"{text} **{EV.tausend(z['alle'])}** Wegwahlen insgesamt, davon **{z['ueberlebensfaehig']}** überlebensfähig; die kürzeste Wegwahl hat "
                    f"**{z['fatal_kuerzeste']}** fatale Fasern; über alle Wegwahlen ist die kleinste Zahl fataler Fasern **{z['wenigste_fatale']}**.")
        zeige_schichten(hn, hw, f"hand_{name}", hervorhebung=False)
st.markdown(
    "**Falle 1:** „Die kürzeste Wegwahl fällt durch, also gibt es keine überlebensfähige.“ Das ist falsch (L1). Die Richtung „kürzeste überlebensfähig ⇒ es gibt eine“ gilt, die Umkehrung nicht."
)
fasern_c7, leit_c7, auf_c7, status_c7, laengen_c7 = _c7()
st.markdown(
    f"**Falle 2:** „Ein Ring ist nur einbettbar, wenn er fast ganz aus Fasern besteht.“ Das gilt nicht allgemein. Bei Grad 4 (P = jeder Knoten mit seinen vier nächsten Nachbarn auf einem Kreis aus 7 Knoten, {fasern_c7} Fasern) "
    f"ist der Ring aus {leit_c7} Leitungen in Dreierschritten überlebensfähig einbettbar (Status des Programms: {status_c7}), obwohl {auf_c7} dieser Leitungen eine Faser sind; "
    f"jede Leitung läuft über genau {laengen_c7[0] if laengen_c7 else '?'} Fasern, zusammen über alle {fasern_c7}. Notwendig, aber nicht hinreichend: Die Summe der Weglängen darf die Zahl der Fasern nicht übersteigen."
)

# --- Grenzen und Formeln ---------------------------------------------------------------------------------------------------------------------------

st.markdown("---")
with st.expander("⚠️ Annahmen, Grenzen und bekannte Probleme"):
    st.markdown(
        f"""
**Annahmen**
* Alle Netze sind **erfunden**: 6 bis 10 Knoten live, 8 bis 12 in den Messreihen. Fasern: Kürzeste-Kanten-Netz (Punkte im Quadrat, kürzester Spannbaum, dann die kürzesten fehlenden Kanten, brückenfrei); in einer Vergleichsreihe Zufallskanten.
* Nur **Einzelausfälle von Fasern**. L muss 2-kantenzusammenhängend und P brückenfrei sein, sonst gibt es keine überlebensfähige Wegwahl bzw. die Frage ist sinnlos.
* „Kürzeste Wegwahl“ heißt: jede Leitung auf ihrem kürzesten Weg nach Faserlänge (Luftlinie); bei Gleichstand gilt der zuerst gefundene Weg.

**Grenzen**
* Keine Knotenausfälle, keine Kapazitäten oder Wellenlängen, keine Mehrfachausfälle (die Literatur zu Mehrfachausfällen ist eine andere Aufgabe).
* Keine echten Netze: Die Anteile gelten für diese Erzeuger. Die Messreihe mit geografischer Beschriftung liegt **bauartbedingt nah an P**: Beim reinen Ring sind {EV.de(kern['ring']['geo_q0'].auf_fasern, 2)} der Leitungen selbst Fasern (n = 8 und 10), und ein Ring, der ganz auf Fasern liegt, genügt allein
  (Monotonie: Leitungen dazu können nichts verderben). Die Null bei geografischer Beschriftung ist deshalb zu einem nicht bezifferten Teil Bauart, kein Naturgesetz.
* Die drei geografischen Varianten (q = 0, 0,25, 1) teilen Netz P und meist (in etwa zwei Dritteln der Netze) den Ring: Sie sind **keine drei unabhängigen Bestätigungen**.
* Die Zunahme von (a) mit der Knotenzahl ist in der Messreihe **nicht bestätigt** (siehe README).
* Literatur: Dass die Existenzfrage bei Ausfall einer einzelnen Faser NP-vollständig ist, zeigen Modiano und Narula-Tam (2002, Theorem 2; Autorenfassung: LIDS Report 2552); die Schnittbedingung steht dort als Theorem 1, die Aussage zum Ring als Corollary 1. Kurant und Thiran (arXiv cs/0604053) behandeln Mehrfachausfälle.

**Bekannte Probleme und Unsicherheiten**
* Rechenzeiten sind Messungen eines Rechners unter Last, nur als Verteilung gedacht: Das Programm brauchte in den {EV.tausend(kern['zeit']['m'])} Instanzen mit durchgefallener kürzester Wegwahl im Median {kern['zeit']['median']} ms, in 99 % der Fälle höchstens {kern['zeit']['p99']} ms, im ungünstigsten Fall {EV.de(kern['zeit']['max'] / 1000, 1)} s. Reicht die Zeitgrenze nicht, steht „ohne Aussage“.
* „Keine Wegwahl“ beruht auf der Unlösbarkeit des ganzzahligen Programms (HiGHS-Status 2); die eingefrorenen Fälle ohne Wegwahl sind mit einem zweiten Verfahren (CP-SAT) gegengeprüft (die mit Wegwahl nur jeder 25.), die Live-Fälle bei n = 6 mit einer Aufzählung (mit Rechengrenze in Suchknoten).
* Die Zahl der Zusatzleitungen stammt aus einer Teilstichprobe mit Zeitgrenze und gilt nur für zufällige und gemischte Beschriftung.
* Mausklick und Layout wurden nur mit AppTest geprüft, nicht mit echtem Mausklick im Browser.
"""
    )

with st.expander("📐 Mathematische Formulierung"):
    # erklaerseite:lesehilfe:start (erzeugt von tools/set_demo_explainer.py (Website-Repo) aus tools/content/explainers/ein-graben-zwei-leitungen-erklaert.json, nicht von Hand ändern)
    st.markdown(
        r"""
**Lesehilfe.** Gegeben sind zwei Netze auf denselben Knoten: die Fasern $P=(V,F)$ mit Längen $\ell_f$ und die Leitungen $L=(V,\Lambda)$. Gesucht ist für jede Leitung ein einfacher Weg in $P$, sodass $L$ nach dem Ausfall jeder einzelnen Faser zusammenhängend bleibt.

| Symbol | Bedeutung |
|---|---|
| $V$ | Knoten (in beiden Schichten dieselben) |
| $F$ | Fasern (Kanten von $P$), $f\in F$ |
| $\Lambda$ | Leitungen (Kanten von $L$), $e=(u,v)\in\Lambda$ |
| $x_{e,a}$ | 1, wenn der Weg der Leitung $e$ den Bogen $a$ einer Faser benutzt |
| $\delta(S)$ | Leitungen mit genau einem Endknoten in $S\subset V$ |
| $y_{e,f}$ | 1, wenn der Weg der Leitung $e$ die Faser $f$ benutzt |

[Schritt für Schritt erklärt, mit Herleitung und Literatur](https://sebastianhanisch.net/ein-graben-zwei-leitungen-erklaert.html#fachleute)
        """
    )
    # erklaerseite:lesehilfe:end
    st.markdown(
        "Weg je Leitung: Flusserhaltung auf den Fasern, nie beide Richtungen einer Faser. Jede Faser hat zwei Bögen, einen je Richtung; $\\delta^+(w)$ und $\\delta^-(w)$ sind die Bögen aus $w$ hinaus bzw. in $w$ hinein, "
        "und $y_{e,f}$ ist die Summe von $x_{e,a}$ über die beiden Bögen $a$ der Faser $f$."
    )
    st.latex(r"\sum_{a\in\delta^+(w)}x_{e,a}-\sum_{a\in\delta^-(w)}x_{e,a}=\begin{cases}1&w=u\\-1&w=v\\0&\text{sonst}\end{cases}\qquad x_{e,a}\in\{0,1\}")
    st.markdown(
        "Der Fluss kann zusätzlich Kreise enthalten; die Demo liest daraus einen kreisfreien Weg aus. Für die Existenzfrage ändert das nichts: Der kreisfreie Weg benutzt nur Fasern des Flusses, die Schnittbedingung gilt weiter."
    )
    st.markdown("Überlebensfähigkeit als Schnittbedingung: Für jede Knotenmenge $S$ und jede Faser $f$ läuft mindestens eine Leitung des Schnitts nicht über $f$.")
    st.latex(r"\sum_{e\in\delta(S)}y_{e,f}\le|\delta(S)|-1\qquad\text{für alle }\emptyset\ne S\subsetneq V,\ f\in F")
    st.markdown(
        "Die Schnitte werden nachgeladen: Zerfällt $L$ bei einer gefundenen Wegwahl nach dem Ausfall von $f$ in Teile $S_1,S_2,\\dots$, kommen diese Mengen als Schnitte dazu. "
        "Ist das Programm schon mit einem Teil der Schnittbedingungen unlösbar, ist es mit allen Schnittbedingungen erst recht unlösbar: Dann gibt es keine überlebensfähige Wegwahl. Die Zahl der Schnittbedingungen ist exponentiell in $|V|$; "
        "das Programm ist deshalb ein Verfahren für kleine Netze, kein Beweis der Schwierigkeit (die NP-Vollständigkeit steht in der Literatur, siehe oben)."
    )
    st.markdown("Ring: $L$ ist ein Kreis. Dann ist die Wegwahl genau dann überlebensfähig, wenn jede Faser höchstens eine Leitung enthält (kantendisjunkte Wege); notwendig dafür:")
    st.latex(r"\sum_{e\in\Lambda}\bigl(\text{Zahl der Fasern auf dem Weg von }e\bigr)\le|F|")
    st.markdown(
        "Das Modell ist vollständig für die Frage „gibt es eine überlebensfähige Wegwahl bei Einzelausfällen von Fasern?“; nicht modelliert sind Knotenausfälle, Kapazitäten und Mehrfachausfälle. "
        "Die kürzeste Wegwahl ist ein Dijkstra-Lauf je Leitung, ohne Zielfunktion."
    )

st.markdown("---")
st.caption(
    "Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – "
    "Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). "
    "Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html)."
)
