"""Auswertung: Einstellungen, Läufe über mehrere Netze, Zählungen, Kategorien und Verdikte (reine Funktionen: Zählungen hinein, (Art, Text) heraus)."""

import time
from dataclasses import dataclass

import zsc_aufzaehlung as AU
import zsc_constants as C
import zsc_eingefroren as EF
import zsc_einbettung as E
import zsc_instanzen as I
import zsc_modell as M
from zsc_instanzen import Netz


# ------------------------------------------------------------------ Schreibweisen
def de(x: float, stellen: int = 1) -> str:
    """Zahl mit Dezimalkomma."""
    return f"{x:.{stellen}f}".replace(".", ",")


def tausend(k: int) -> str:
    """Ganze Zahl mit Tausenderpunkt (nur die Zahl umformatieren, nie den ganzen Satz)."""
    return f"{k:,}".replace(",", ".")


def prozent(k: int, m: int, stellen: int = 1) -> str:
    return "–" if m == 0 else de(100.0 * k / m, stellen) + " %"


# ------------------------------------------------------------------ Einstellungen und Netze
@dataclass(frozen=True)
class Settings:
    quelle: str = C.DEFAULT_QUELLE
    n: int = C.DEFAULT_N
    grad: int = C.DEFAULT_GRAD
    dichte: int = C.DEFAULT_DICHTE
    beschr: str = C.DEFAULT_BESCHR
    seed: int = C.DEFAULT_SEED


def hand_netz(name: str) -> Netz:
    """Eines der drei Handbeispiele (festes P mit 6 Knoten und Längen 2, 2, 2, 2, 2, 3, 4, 4; L1, L2 oder L3)."""
    return Netz(6, C.HAND_FASERN, C.HAND_L[name], C.HAND_PUNKTE, C.HAND_LAENGEN)


def netz_seed(s: Settings, i: int = 0) -> int:
    """Seed des i-ten Netzes P zum Zufalls-Seed der Oberfläche: 9 000 + 100·Seed + i (i < 100, Seeds unter 100 000, getrennt von den Messreihen)."""
    return C.SEED_BASIS_APP + 100 * s.seed + i


def netz_zu(s: Settings, i: int = 0) -> Netz:
    """Das Netz (P, L) zu den Einstellungen; Index i wählt das i-te Netz P der Serie (i = 0 ist das angezeigte)."""
    if s.quelle != "netz":
        return hand_netz(s.quelle)
    return I.erzeuge_netz(s.n, s.grad, s.dichte, s.beschr, netz_seed(s, i))


def ungueltig_im_handmodus(s: Settings) -> bool:
    return s.quelle != "netz"


# ------------------------------------------------------------------ Lauf über eine Serie von Netzen
@dataclass(frozen=True)
class Serie:
    n_inst: int
    ka: int            # (a) kürzeste Wegwahl nicht überlebensfähig
    kb: int            # (b) gar keine überlebensfähige Wegwahl (Programm sagt „nein“)
    kz: int            # keine Aussage: Zeitgrenze oder Zeitbudget
    ka_ref: int        # (a) bei geografischer Beschriftung auf denselben Netzen P und derselben Dichte
    auf_fasern: float  # Anteil der Leitungen, die selbst Fasern sind (Summe über die Netze / Summe aller Leitungen)
    sekunden: float


def lauf_serie(s: Settings, n_inst: int = C.N_INSTANZEN, zeit_je_instanz: float = C.ZEIT_JE_INSTANZ, budget: float = C.ZEIT_BUDGET) -> Serie:
    """Zählt über `n_inst` Netze P (Seeds 9 000 + 100·Seed + i): (a), (b), ohne Aussage, dazu (a) der geografischen Beschriftung auf denselben P.

    Das Programm läuft nur auf Instanzen mit (a). Je Instanz höchstens `zeit_je_instanz` s, alle zusammen höchstens `budget` s; was darüber hinausgeht, zählt als „ohne Aussage“."""
    if s.quelle != "netz":
        raise ValueError("Serien gibt es nur für erfundene Netze")
    t0 = time.perf_counter()
    ka = kb = kz = ka_ref = 0
    auf = leit = 0
    for i in range(n_inst):
        seed_p = netz_seed(s, i)
        fasern, punkte = I.erzeuge_p(s.n, s.grad, seed_p)
        ml = I.leitungszahl(s.n, s.dichte)
        leitungen = I.erzeuge_l(s.n, ml, s.beschr, fasern, punkte, I.l_seed(seed_p, s.dichte, s.beschr))
        netz = Netz(s.n, fasern, leitungen, punkte)
        auf += len(set(fasern) & set(leitungen))
        leit += ml
        fatal = bool(E.fatale_fasern(s.n, fasern, leitungen, E.kuerzeste_wegwahl(netz)))
        if s.beschr == "geo_q25":
            ka_ref += fatal
        else:
            ref = I.erzeuge_l(s.n, ml, "geo_q25", fasern, punkte, I.l_seed(seed_p, s.dichte, "geo_q25"))
            ka_ref += bool(E.fatale_fasern(s.n, fasern, ref, E.kuerzeste_wegwahl(Netz(s.n, fasern, ref, punkte))))
        if not fatal:
            continue
        ka += 1
        rest = budget - (time.perf_counter() - t0)
        if rest <= 0:
            kz += 1
            continue
        status = M.suche_wegwahl(s.n, fasern, leitungen, min(zeit_je_instanz, rest)).status
        if status == "nein":
            kb += 1
        elif status == "zeit":
            kz += 1
    return Serie(n_inst, ka, kb, kz, ka_ref, auf / leit if leit else 0.0, time.perf_counter() - t0)


# ------------------------------------------------------------------ Kategorien und Verdikte
def kategorie_serie(ka: int, kb: int, kz: int, n_inst: int) -> str:
    """Kategorie einer Serie (Regel K4 aus tools/zsc_make_tables.py, mit ganzzahligen Vergleichen): "ordnung" (3 k_a <= N), "umlegen" (3 k_a >= 2 N und 3 (k_b + k_z) <= N),
    "ohne" (3 k_b >= 2 N), sonst "gemischt"."""
    if 3 * ka <= n_inst:
        return "ordnung"
    if 3 * ka >= 2 * n_inst and 3 * (kb + kz) <= n_inst:
        return "umlegen"
    if 3 * kb >= 2 * n_inst:
        return "ohne"
    return "gemischt"


KATEGORIE_TEXT = {
    "ordnung": "Meist in Ordnung: die kürzeste Wegwahl fällt in höchstens einem Drittel der Instanzen durch.",
    "umlegen": "Umlegen hilft: die kürzeste Wegwahl fällt in mindestens zwei Dritteln der Instanzen durch, aber nur in höchstens einem Drittel gibt es gar keine überlebensfähige Wegwahl.",
    "ohne": "Meist ohne Wegwahl: in mindestens zwei Dritteln der Instanzen gibt es gar keine überlebensfähige Wegwahl.",
    "gemischt": "Gemischt: weder „meist in Ordnung“ noch „Umlegen hilft“ noch „meist ohne Wegwahl“.",
}
KATEGORIE_ART = {"ordnung": "success", "umlegen": "warning", "ohne": "warning", "gemischt": "info"}


def verdict_serie(s: Serie, beschr: str) -> tuple[str, str]:
    """Verdikt von Experiment 1 über die Serie: Zählungen (k von N), Kategorie, Vergleich mit der geografischen Beschriftung derselben Netze P (unter 3 Instanzen Unterschied: kein klarer Unterschied)."""
    n = s.n_inst
    text = (f"In **{s.ka} von {n}** Instanzen (Netze P mit dieser Beschriftung) ist die kürzeste Wegwahl nicht überlebensfähig, in **{s.kb} von {n}** gibt es gar keine "
            f"überlebensfähige Wegwahl.")
    if s.kz:
        text += f" Bei {s.kz} Instanzen reichte die Rechenzeit für keine Aussage; sie zählen weder zu „es gibt eine“ noch zu „es gibt keine“."
    text += " " + KATEGORIE_TEXT[kategorie_serie(s.ka, s.kb, s.kz, n)]
    if beschr == "geo_q25":
        text += " Das ist die geografische Beschriftung selbst; der Vergleich mit ihr entfällt."
    else:
        diff = s.ka - s.ka_ref
        if abs(diff) < C.RAUSCH_PAARE:
            text += (f" Bei geografischer Beschriftung auf denselben Netzen P sind es {s.ka_ref} von {n}: kein klarer Unterschied (unter {C.RAUSCH_PAARE} Instanzen Unterschied).")
        else:
            text += (f" Bei geografischer Beschriftung auf denselben Netzen P sind es {s.ka_ref} von {n}, also {abs(diff)} Instanzen {'mehr' if diff > 0 else 'weniger'} mit dieser Beschriftung.")
    text += f" Stichprobe von {n} Netzen: ein Anteil hat einen Standardfehler von höchstens etwa {de(EF.standardfehler_punkte(n // 2, n), 0)} Prozentpunkten."
    return KATEGORIE_ART[kategorie_serie(s.ka, s.kb, s.kz, n)], text


def verdict_einzel(kuerzeste_ok: bool, status: str | None, fatal_kuerzeste: int, geaendert: int | None, n_leitungen: int, schnitte: int | None,
                   beste_fatale: int | None, aufgezaehlt: bool, beste_bewiesen: bool) -> tuple[str, str]:
    """Verdikt einer einzelnen Instanz (Experimente 1 und 2), vier Fälle: kürzeste Wegwahl überlebensfähig; nicht, aber umlegbar; keine Wegwahl; Zeitgrenze."""
    if kuerzeste_ok:
        return "success", "Die kürzeste Wegwahl ist überlebensfähig: Fällt irgendeine einzelne Faser aus, bleibt L zusammenhängend."
    kopf = f"Die kürzeste Wegwahl ist nicht überlebensfähig ({fatal_kuerzeste} fatale Fasern)."
    if status == "ja":
        return "warning", (f"{kopf} Es gibt aber eine überlebensfähige Wegwahl: **{geaendert} von {n_leitungen} Leitungen** laufen darin anders als auf dem kürzesten Weg.")
    if status == "nein":
        beweis = f"das Programm mit {schnitte} nachgeladenen Schnittbedingungen hat keine Lösung"
        if aufgezaehlt:
            beweis += "; zusätzlich durch Aufzählung aller Wegwahlen bestätigt"
        text = (f"{kopf} **Es gibt keine überlebensfähige Wegwahl**: {beweis}. Kein einzelnes Paar aus Knotenmenge und Faser ist der Grund; erst das Zusammenspiel mehrerer Bedingungen "
                f"ist unerfüllbar.")
        if beste_fatale is not None:
            text += (f" Angezeigt wird die Wegwahl mit den wenigsten fatalen Fasern: {beste_fatale}" + (" (über alle Wegwahlen bewiesen kleinste Zahl)." if beste_bewiesen else " (beste gefundene, nicht bewiesen)."))
        return "warning", text
    return "info", f"{kopf} Die Zeitgrenze wurde erreicht: **keine Aussage**, ob es eine überlebensfähige Wegwahl gibt."


def verdict_zusatz(status: str, k: int | None, max_zusatz: int, n: int) -> tuple[str, str]:
    """Verdikt von Experiment 3 (kleinste Zahl neuer Leitungen, Aufzählung bis `max_zusatz`)."""
    if status == "zeit":
        return "info", "Die Rechengrenze (Suchknoten) wurde erreicht: **keine Aussage** über die Zahl der nötigen Zusatzleitungen."
    if status == "nein":
        return "warning", f"Auch mit {max_zusatz} Zusatzleitungen gibt es keine überlebensfähige Wegwahl; weiter wurde nicht gesucht."
    if k == 0:
        return "success", "Keine Zusatzleitung nötig: es gibt schon eine überlebensfähige Wegwahl."
    if k == 1:
        return "info", "**Eine** Zusatzleitung genügt (kleinste Zahl, durch Aufzählung aller Möglichkeiten bis k = 1 gefunden)."
    return "warning", f"**{k} Zusatzleitungen** sind nötig (kleinste Zahl; mit weniger gibt es keine überlebensfähige Wegwahl)."


# ------------------------------------------------------------------ Experiment 4: eingefrorene Messreihen
GEO = "geo_q25"


def tabelle_beschriftungen(zeilen, grad: int, dichte: int, n=(8, 10), reihen=("haupt",)) -> dict:
    """Zählung je Beschriftung (Schlüssel aus C.BESCHR_TABELLE) für Netze P mit dem Grad und der Dichtestufe, gepoolt über n und Reihen."""
    return {b: EF.zaehlung(EF.waehle(zeilen, reihen=reihen, n=n, grad=grad, dichte=dichte, beschr=b)) for b in C.BESCHR_TABELLE}


def verdict_gegenlage(beschr: str, dichte: int, z: EF.Zaehlung, ref: EF.Zaehlung, paare: tuple[int, int], geo_gesamt: EF.Zaehlung | None = None) -> tuple[str, str]:
    """Verdikt von Experiment 4, vier Fälle: geografisch (Null als Zählung, „sehr selten, nicht nie“); reiner Ring mit fast immer keiner Wegwahl;
    unter 3 Instanzen Unterschied zur geografischen Beschriftung; Effekt. `paare` = (Paare (P, Dichte) mit mindestens einer Beschriftung ohne Wegwahl, Zahl der Paare);
    `geo_gesamt` = Zählung aller geografischen Zeilen der Messreihen (alle Dichten, n, Wiederholung), damit der Satz „nicht nie“ an den Daten hängt."""
    m = z.m
    if beschr == GEO:
        schranke = "" if z.kb else f" Ein Wert 0 schließt bei {tausend(paare[1])} Paaren (P, Dichte) nur Anteile über etwa {de(300.0 / paare[1], 2)} % aus (Dreierregel, 95 %; sie setzt unabhängige Paare voraus, Paare mit demselben Netz P sind es nicht)."
        gesamt = ""
        if geo_gesamt is not None:
            gesamt = (f" In allen Messreihen zusammen (alle Dichten, n = 8 bis 12, auch der Wiederholung) sind es bei geografischer Beschriftung {geo_gesamt.kb} von {tausend(geo_gesamt.m)} "
                      f"Instanzen ohne überlebensfähige Wegwahl; die geografischen Varianten teilen ihre Netze P und sind keine unabhängigen Wiederholungen.")
        return "info", (f"Geografisch beschriftet ist die kürzeste Wegwahl in **{z.ka} von {m}** Instanzen nicht überlebensfähig; **gar keine** überlebensfähige Wegwahl gibt es in "
                        f"**{z.kb} von {m}**. Das ist sehr selten, aber nicht „nie“.{schranke}{gesamt}")
    if dichte == 0 and m and 100 * z.kb >= 85 * m:
        return "warning", (f"Ein reiner Ring mit dieser Beschriftung hat in **{z.kb} von {m}** Instanzen gar keine überlebensfähige Wegwahl ({prozent(z.kb, m)}); "
                           f"bei geografischer Beschriftung sind es {ref.kb} von {ref.m}.")
    diff = z.kb - ref.kb
    if abs(diff) < C.RAUSCH_PAARE:
        return "info", (f"Keine überlebensfähige Wegwahl: **{z.kb} von {m}** gegen {ref.kb} von {ref.m} bei geografischer Beschriftung derselben Netze P: kein klarer Unterschied "
                        f"(unter {C.RAUSCH_PAARE} Instanzen Unterschied; kürzeste Wegwahl durchgefallen: {z.ka} von {m} gegen {ref.ka} von {ref.m}).")
    return "warning", (f"Keine überlebensfähige Wegwahl: **{z.kb} von {m}** Instanzen ({prozent(z.kb, m)}) gegen {ref.kb} von {ref.m} bei geografischer Beschriftung derselben Netze P; "
                       f"die kürzeste Wegwahl fällt in {z.ka} von {m} durch ({prozent(z.ka, m)}) gegen {ref.ka} von {ref.m}.")


def zeit_verteilung(zeilen) -> dict:
    """Verteilung der Rechenzeit des Programms (ms) über die Instanzen mit (a); Messung des Rechners, der die Tabellen erzeugt hat, nur als Verteilung gedacht."""
    werte = sorted(z.ms for z in zeilen if z.ka)
    if not werte:
        return {"m": 0}

    def q(p):
        return werte[min(len(werte) - 1, int(p * len(werte)))]

    return {"m": len(werte), "median": q(0.5), "p90": q(0.9), "p99": q(0.99), "max": werte[-1]}


def zusatz_verteilung(daten: dict | None = None) -> dict:
    """Zusatzleitungen der Teilstichprobe ohne Wegwahl (CP-SAT, eingefroren): {n: {"m", "k1", "k2", "k3", "zeit", "mittel"}}."""
    daten = daten if daten is not None else EF.lade()
    ergebnis = {}
    for n in sorted({r["n"] for r in daten["zusatz"]}):
        zeilen = [r for r in daten["zusatz"] if r["n"] == n]
        ks = [r["k"] for r in zeilen if r["status"] == "ja"]
        ergebnis[n] = {"m": len(zeilen), "k1": ks.count(1), "k2": ks.count(2), "k3": sum(1 for k in ks if k >= 3), "zeit": sum(1 for r in zeilen if r["status"] != "ja"),
                       "mittel": (sum(ks) / len(ks)) if ks else 0.0}
    return ergebnis


# ------------------------------------------------------------------ Handbeispiele (Aufzählung, Experimente 2, 3 und 5)
def handbeispiel_zahlen(name: str, knoten: int = C.KNOTEN_HAND) -> dict:
    """Zahlen eines Handbeispiels: Zahl aller Wegwahlen, überlebensfähige (Aufzählung), fatale Fasern der kürzesten, kleinste Zahl fataler Fasern über alle Wegwahlen."""
    netz = hand_netz(name)
    alle, ueb, _ = AU.zaehle_ueberlebensfaehige(netz.n, netz.fasern, netz.leitungen, knoten)
    kuerzeste = E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, E.kuerzeste_wegwahl(netz))
    wenigste, _ = AU.wenigste_fatale(netz.n, netz.fasern, netz.leitungen, knoten)
    return {"alle": alle, "ueberlebensfaehig": ueb, "fatal_kuerzeste": len(kuerzeste), "wenigste_fatale": wenigste}


# ------------------------------------------------------------------ Kennzahlen der eingefrorenen Reihen (App-Texte und README-Tests lesen dieselben Zahlen)
def kernzahlen(zeilen=None) -> dict:
    """Die Zählungen, auf die sich App-Texte und README stützen, aus den eingefrorenen Zeilen. Zähleinheit: Instanzen (Paare (P, L)), wo nicht „Paare“ steht.

    Schlüssel: "geo" (Beschriftung -> Zählung, Reihe haupt, Dichten über dem Ring), "geo_paare" ((b)-Paare, Paare) ebenda, "wdh" (Zählung, Paare, Reihe wdh, Dichten über dem Ring),
    "ring_geo" ((b) und m je Reihe), "ring" (Beschriftung -> Zählung, haupt, Ring), "mehr" (Beschriftung -> Zählung, haupt, Dichten über dem Ring),
    "n_geo" (n -> q-Name -> Zählung, haupt + n12 + wdh), "gruppen"/"gruppen_ring" (Gruppen nach Anteil auf Fasern), "zufallP_ring"/"zufallP_mehr", "dichte_zufall",
    "grad_geo", "gepaart_zufall_geo"."""
    z = zeilen if zeilen is not None else EF.lade_zeilen()

    def zz(**kw):
        return EF.zaehlung(EF.waehle(z, **kw))

    mehr = {b: zz(reihen="haupt", dichte_ab=1, beschr=b) for b in EF.ALLE_BESCHR}
    ring = {b: zz(reihen="haupt", dichte=0, beschr=b) for b in EF.ALLE_BESCHR if EF.waehle(z, reihen="haupt", dichte=0, beschr=b)}
    geo_zeilen = EF.waehle(z, reihen="haupt", dichte_ab=1, beschr=EF.GEO_NAMEN)
    wdh_zeilen = EF.waehle(z, reihen="wdh", dichte_ab=1)
    alle_geo_mehr = EF.waehle(z, reihen=("haupt", "n12", "wdh"), dichte_ab=1, beschr=EF.GEO_NAMEN)
    return {
        "mehr": mehr,
        "ring": ring,
        "geo": {b: mehr[b] for b in EF.GEO_NAMEN},
        "geo_paare": EF.paare_ohne_einbettung(geo_zeilen),
        "wdh": EF.zaehlung(wdh_zeilen),
        "wdh_paare": EF.paare_ohne_einbettung(wdh_zeilen),
        "geo_alle_mehr_paare": EF.paare_ohne_einbettung(alle_geo_mehr),
        "ring_geo": {r: EF.zaehlung(EF.waehle(z, reihen=r, dichte=0, beschr="geo_q0")) for r in ("haupt", "n12", "wdh")},
        "n_geo": {n: {b: EF.zaehlung(EF.waehle(z, reihen=("haupt", "n12", "wdh"), n=n, dichte_ab=1, beschr=b)) for b in EF.GEO_NAMEN} for n in (8, 10, 12)},
        "gruppen": EF.gruppen_nach_anteil(EF.waehle(z, dichte_ab=1)),
        "gruppen_ring": EF.gruppen_nach_anteil(EF.waehle(z, dichte=0)),
        "zufallP_ring": zz(reihen="zufallP", dichte=0),
        "zufallP_mehr": zz(reihen="zufallP", dichte_ab=1),
        "dichte_zufall": {d: zz(reihen="haupt", dichte=d, beschr="zufall") for d in (0, 1, 2)},
        "dichte_zufallP": {d: zz(reihen="zufallP", dichte=d) for d in (0, 1, 2)},
        "grad_geo": {g: zz(reihen="haupt", grad=g, dichte_ab=1, beschr=GEO) for g in (3, 4)},
        "gepaart_zufall_geo": EF.gepaart(EF.waehle(z, reihen="haupt", dichte_ab=1), "zufall", GEO),
        "zeit": zeit_verteilung(z),
    }


# ------------------------------------------------------------------ Einzelne Instanz (Experimente 1 und 2)
@dataclass(frozen=True)
class Einzel:
    netz: Netz
    wege: tuple                   # kürzeste Wegwahl, je Leitung eine Knotenfolge
    fatal: tuple                  # Nummern der fatalen Fasern der kürzesten Wegwahl
    status: str | None            # None, wenn die kürzeste Wegwahl überlebensfähig ist, sonst "ja" | "nein" | "zeit" (Programm)
    gefunden: tuple | None        # eine überlebensfähige Wegwahl (bei "ja")
    geaendert: int | None         # Zahl der Leitungen, deren Weg sich gegenüber der kürzesten Wegwahl ändert
    schnitte: int | None          # Zahl der Schnittbedingungen im letzten Programm
    aufgezaehlt: bool             # bei n <= 6: Aufzählung hat dasselbe Ergebnis geliefert
    widerspruch: bool             # Programm und Aufzählung (oder die beiden Prüfer) widersprechen sich: sollte nie vorkommen
    beste_fatale: int | None      # bei "nein": fatale Fasern der besten gefundenen Wegwahl
    beste_wege: tuple | None
    beste_bewiesen: bool          # die Zahl beste_fatale ist über alle Wegwahlen bewiesen kleinste (Aufzählung, nur kleine Netze)


def analysiere_einzel(s: Settings, zeit: float = C.ZEIT_EXISTENZ, knoten: int = C.KNOTEN_AUFZ) -> Einzel:
    """Kürzeste Wegwahl, Prüfung durch den zweiten Prüfer, bei Durchfall: Existenz einer überlebensfähigen Wegwahl (Programm; bei n <= 6 zusätzlich Aufzählung),
    die geänderten Leitungen bzw. die beste gefundene Wegwahl."""
    from zsc_pruefer import pruefe_wegwahl

    netz = netz_zu(s)
    wege = E.kuerzeste_wegwahl(netz)
    fatal = E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, wege)
    gueltig, ueb, fat_paare = pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, wege)
    widerspruch = (not gueltig) or ueb != (not fatal) or len(fat_paare) != len(fatal)
    wege_t = tuple(tuple(w) for w in wege)
    if not fatal:
        return Einzel(netz, wege_t, (), None, None, None, None, False, widerspruch, None, None, False)
    suche = M.suche_wegwahl(netz.n, netz.fasern, netz.leitungen, zeit)
    aufgezaehlt = False
    if netz.n <= 6:
        status_a, _ = AU.existiert(netz.n, netz.fasern, netz.leitungen, AU.Grenze(knoten))
        if status_a != "zeit":
            aufgezaehlt = True
            if suche.status != "zeit" and status_a != suche.status:
                widerspruch = True
    geaendert = gefunden = None
    beste_fatale = beste_wege = None
    bewiesen = False
    if suche.status == "ja":
        gefunden = suche.wege
        g, ueb2, _ = pruefe_wegwahl(netz.n, netz.fasern, netz.leitungen, [list(w) for w in gefunden])
        if not (g and ueb2) or E.fatale_fasern(netz.n, netz.fasern, netz.leitungen, gefunden):
            widerspruch = True
        geaendert = sum(1 for a, b in zip(gefunden, wege_t) if tuple(a) != tuple(b))
    elif suche.status == "nein":
        k, w = AU.wenigste_fatale(netz.n, netz.fasern, netz.leitungen, C.WEGWAHLEN_MAX) if netz.n <= 6 else (None, None)
        if k is not None:
            beste_fatale, beste_wege, bewiesen = k, tuple(tuple(x) for x in w), True
        else:
            k, w = AU.beste_wegwahl_suche(netz.n, netz.fasern, netz.leitungen, wege)
            beste_fatale, beste_wege = k, tuple(tuple(x) for x in w)
    return Einzel(netz, wege_t, tuple(fatal), suche.status, gefunden, geaendert, suche.schnitte, aufgezaehlt, widerspruch, beste_fatale, beste_wege, bewiesen)
