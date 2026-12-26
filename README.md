# Zwei Schichten: Wann überlebt ein Netz den Ausfall einer Faser? – Streamlit-Demo

**[→ Demo live ausprobieren](https://sebastianhanisch-zwei-schichten-demo.streamlit.app/)**

Fall-Demo für die Website „Sebastian Hanisch – Operations Research und Machine Learning“ (`demos.html`). Das Repository liegt unter `github.com/sebastianhanisch-net/zwei-schichten-demo`.
Ein Datennetz hat zwei Schichten: unten die **Fasern** (Netz P), oben die **Leitungen** (Netz L, englisch *lightpaths*), die ein Anbieter zwischen denselben Knoten schaltet. Jede Leitung läuft über einen Weg
aus Fasern, die **Wegwahl** (auch Einbettung, *mapping*). Alle Netze der Demo sind **erfunden**.

Die Demo gehört zur Linie „Netzentwurf“ (Stück 2); die beiden anderen Stücke der Linie heißen `kapazitaetsstufen-demo` und `hose-modell-demo`. Verwandt, aber mit anderer Frage:
`menger-demo` (kantendisjunkte Wege in einem Netz), `zusammenhang-verstaerken-demo` (Leitungen ergänzen, damit ein Netz zusammenhängend übersteht) und `bridges-demo` (Brücken).
Hier geht es um das gemeinsame Risiko der zwei Schichten: zwei Leitungen, die oben zwei getrennte Wege bilden, können unten dieselbe Faser benutzen.

## Warum dieses Problem

Oben sieht ein Netz oft robust aus, unten hängen mehrere Leitungen an derselben Faser. Fällt sie aus, verschwinden alle Leitungen darüber gleichzeitig. Ein Netz L heißt **überlebensfähig**
(*survivable mapping*), wenn nach dem Ausfall **jeder einzelnen Faser** die übrigen Leitungen alle Knoten noch verbinden. Die Kernfrage der Demo: **Genügt es, jede Leitung auf ihren kürzesten Weg zu legen?**
Antwort in den gemessenen Reihen: Die Häufigkeit des Durchfallens geht mit dem **Anteil der Leitungen, die selbst eine Faser sind**, monoton zurück; bei geografischer Beschriftung ist dieser Anteil hoch. Ob er die Ursache ist, wurde nicht durch einen Eingriff geprüft.

## Modell

* **P** (Fasern, Längen = Luftlinie der erfundenen Netze, feste Längen bei den Handbeispielen) und **L** (Leitungen) auf denselben n Knoten. Eine **Wegwahl** gibt jeder Leitung einen einfachen Weg in P. **Fatale Faser:** ihr Ausfall zerlegt L (nur Einzelausfälle von Fasern; keine Knotenausfälle, Kapazitäten, Wellenlängen).
  Notwendig für eine überlebensfähige Wegwahl: L 2-kantenzusammenhängend und P brückenfrei.
* **Schnittbedingung:** Für jede Knotenmenge S und jede Faser f läuft mindestens eine Leitung des Schnitts δ(S) nicht über f. Ein **Ring** L ist überlebensfähig genau dann, wenn auf keiner Faser zwei Leitungen liegen (kantendisjunkte Wege);
  die Summe der Weglängen darf dann die Zahl der Fasern nicht übersteigen (notwendig, nicht hinreichend).
* **Zwei Zählungen je Instanz** (Zähleinheit: **Instanzen = Paare (P, L)**): **(a)** die kürzeste Wegwahl (jede Leitung auf ihrem kürzesten Weg nach Faserlänge) ist nicht überlebensfähig; **(b)** es gibt gar keine überlebensfähige Wegwahl.
  Aus „kürzeste Wegwahl überlebensfähig“ folgt „es gibt eine“; die Umkehrung gilt nicht (Handbeispiel L1). „Umlegbar“ heißt (a) und nicht (b).
* **Erzeuger** (`zsc_instanzen.py`, alle erfunden): **P** als Kürzeste-Kanten-Netz (Punkte im Quadrat, Spannbaum, kürzeste fehlende Kanten bis brückenfrei, dann mindestens bis round(n·Grad/2) Fasern; bei rund einem Fünftel der Netze mehr, weil die Brückenfreiheit erst darüber erreicht wird, Zählung der Prüfung an 360 Netzen) oder, in einer Vergleichsreihe, mit Zufallskanten; Grad 3 und 4.
  **L** mit n (nur der Ring), etwa 1,2 n oder 1,5 n Leitungen; Beschriftung **geografisch** (Ring = kurze Rundreise; jede Sehne wird mit der Wahrscheinlichkeit q aus allen übrigen Knotenpaaren gezogen, sonst aus den Paaren, die in P höchstens zwei Sprünge auseinanderliegen; q = 0, 0,25, 1 ist also eine Wahrscheinlichkeit, keine Reichweite, und „nah“ zählt in Sprüngen in P, nicht in Luftlinie), **mix 25, 50, 75** (geografisch, dann wird der genannte Anteil der Knoten untereinander zufällig umbeschriftet; einzelne Knoten können dabei an ihrer Stelle bleiben),
  **zufällig**, **Schnellleitungen** (Sehnen zu Knoten, die in P zwei Sprünge auseinanderliegen; auf dem kürzesten Weg laufen rund 85 % der Leitungen über zwei Fasern, und rund 5 % sind selbst eine Faser, das heißt ihr kürzester Weg besteht aus genau einer Faser: Der Erzeuger schließt Knotenpaare, die in P durch eine Faser verbunden sind, bei den Sehnen aus und straft sie beim Ring mit einem Aufschlag (ganz vermeiden lässt es sich nicht), und bei den Sehnen fällt er auf alle Paare zurück, wenn kein Paar mit zwei Sprüngen mehr frei ist; Anteile über alle Dichten der Haupt-Reihe, `tests/test_claims.py`).
  Der Regler der Oberfläche heißt „Leitungen auf eigener Faser“ und wählt die Beschriftung; der **gemessene Anteil** steht in den Kennzahlen darunter und wird gezeigt, nicht als Ursache behauptet (Dichte und Beschriftung stecken darin).

## Methodik

* **Existenz einer überlebensfähigen Wegwahl** (live): ganzzahliges Programm mit `scipy.optimize.milp` (HiGHS), Flussvariablen je Leitung, Schnittbedingungen werden nachgeladen (die Komponenten von L nach dem Ausfall einer fatalen Faser kommen als Schnitt dazu).
  „Keine Wegwahl“ gilt nur bei Unlösbarkeit des Programms (Status 2); Zeitgrenze oder Rundengrenze heißt **ohne Aussage**, nie „nein“. Eine in der Einzelansicht der App gezeigte Wegwahl (Experimente 1 und 2) wird von zwei getrennten Prüfern bestätigt (Union-Find über Nummern und Breitensuche über Knotenpaare); in den Serien und den eingefrorenen Reihen prüft nur der Union-Find-Prüfer.
* **Zweites Verfahren:** Aufzählung aller Wegwahlen für n ≤ 6 (live, mit Rechengrenze in Suchknoten) und CP-SAT (OR-Tools; nur in Tests und beim Einfrieren der Tabellen, nicht in `requirements.txt`).
* **Gemessene Reihen** (eingefroren in `zsc_eingefroren.json`, erzeugt und geprüft mit `tools/zsc_make_tables.py`): **haupt** (Kürzeste-Kanten-Netz, n = 8 und 10, Grad 3 und 4, je 100 Netze P, alle Beschriftungen und Dichten), **zufallP** (P mit Zufallskanten, nur zufällig beschriftet),
  **n12** (n = 12, je Grad 60 Netze P) und **wdh** (unabhängige Wiederholung nur der geografischen Beschriftung, n = 8, 10, 12, je 30 Netze P, andere Seeds). Messseeds ab 2 000 000, Zufalls-Seeds der Oberfläche liegen darunter (9 000 bis 99 029).
  Die Kriterien K1 bis K4 stehen im Kopf von `tools/zsc_make_tables.py`, geschrieben vor dem ersten Messlauf.
* **Literatur:** Modiano und Narula-Tam, *Survivable lightpath routing: a new approach to the design of WDM-based networks*, IEEE Journal on Selected Areas in Communications 20(4), 2002, 800–809 (gelesen in der [Autorenfassung](https://www.mit.edu/~modiano/papers/T8.pdf), LIDS Report 2552; die Satznummern folgen diesem Bericht): Schnittbedingung (Theorem 1), NP-Vollständigkeit bei Ausfall einer einzelnen Faser (Theorem 2), Ringe (Corollary 1).
  Kurant und Thiran, [arXiv cs/0604053](https://arxiv.org/abs/cs/0604053): Überlebensfähigkeit bei mehreren gleichzeitigen Faserausfällen. Dass die Existenzfrage NP-vollständig ist, zeigt die Arbeit von Modiano und Narula-Tam; die Demo beweist es nicht.

## Befunde (gemessen, keine Behauptungen)

Alle Zahlen stammen aus `zsc_eingefroren.json` und werden in `tests/test_claims.py` über dieselben Funktionen aus den gespeicherten Zeilen neu ausgewertet (keine Neusimulation; eine Stichprobe wird aus den Seeds neu gerechnet, siehe Verifikation). Beschreibende Sätze prüft dieser Test nur, soweit sie eine Zahl nennen. „k von m“ zählt Instanzen (Paare (P, L)).

**B1. Beschriftung** (Reihe haupt, mehr Leitungen als Knoten, m = 800 je Beschriftung, Netze P Kürzeste-Kanten-Netz, n = 8 und 10):

| Beschriftung | (a) kürzeste fatal | (b) keine Wegwahl | Leitungen auf Fasern |
|---|---|---|---|
| geografisch q = 0 | 43 von 800 (5,4 %) | 0 von 800 (0,0 %) | 0,78 |
| geografisch q = 0,25 | 37 von 800 (4,6 %) | 0 von 800 (0,0 %) | 0,77 |
| geografisch q = 1 | 39 von 800 (4,9 %) | 0 von 800 (0,0 %) | 0,76 |
| mix 25 | 286 von 800 (35,8 %) | 47 von 800 (5,9 %) | 0,69 |
| mix 50 | 636 von 800 (79,5 %) | 94 von 800 (11,8 %) | 0,54 |
| mix 75 | 693 von 800 (86,6 %) | 151 von 800 (18,9 %) | 0,47 |
| zufällig | 709 von 800 (88,6 %) | 131 von 800 (16,4 %) | 0,45 |
| Schnellleitungen | 768 von 800 (96,0 %) | 252 von 800 (31,5 %) | 0,05 |

Der Standardfehler der Anteile dieser Tabelle beträgt höchstens 1,7 Prozentpunkte (m = 800; bei einem Anteil von 50 % höchstens 1,8). In dieser Tabelle fällt die kürzeste Wegwahl **nur bei geografischer Beschriftung** selten durch (mix 25: 35,8 %); dort ist die Mehrheit der Leitungen selbst eine Faser (Anteil 0,76 bis 0,78).
Bei zufälliger Beschriftung (Anteil 0,45) und bei Schnellleitungen (0,05) fällt sie in 88,6 % bzw. 96,0 % der Instanzen durch, und in einem Teil gibt es gar keine überlebensfähige Wegwahl. **Schnellleitungen fallen durch, obwohl sie Knoten verbinden, die in P nur zwei Sprünge auseinanderliegen;** nah im Sinn der Luftlinie sind sie nicht (mittlere Luftlinie der Leitungen, gemessen als Mittel der Leitungslängen geteilt durch das Mittel der Längen aller Knotenpaare über alle Dichten der Haupt-Reihe: 1,16, bei zufälliger Beschriftung 0,99 bis 1,00, `tests/test_claims.py`).
Der Anteil der Leitungen auf eigener Faser hängt in diesen Reihen mit dem Durchfallen zusammen (B2); ob er es verursacht, wurde nicht durch einen Eingriff geprüft, denn mit dem Anteil ändern sich auch die Weglängen in Fasern und die Entfernungen. Zwischen mix 75 und zufällig liegt bei (b) ein Unterschied von 20 Instanzen (2,5 Prozentpunkte bei einem Standardfehler der Differenz von 1,9): kein klarer Unterschied; „je mehr umbeschriftet, desto häufiger (b)“ gilt nur bis mix 75.
Gepaart (gleiches P, gleiche Dichte): (b) tritt in 131 von 800 Paaren **nur** bei zufälliger Beschriftung auf, in 0 Paaren nur bei geografischer, in 0 bei beiden.

**B2. (a) und (b) gehen mit dem Anteil der Leitungen auf eigener Faser monoton zurück.** Alle Instanzen mit mehr Leitungen als Knoten aus allen vier Reihen, gruppiert nach dem Anteil je Instanz (Gruppierung, kein Eingriff; Beschriftung, Dichte, Grad und n sind vermischt):

| Anteil auf Fasern | Instanzen | (a) kürzeste fatal | (b) keine Wegwahl |
|---|---|---|---|
| unter 0,25 | 1.019 | 982 von 1.019 (96,4 %) | 350 von 1.019 (34,3 %) |
| 0,25 bis unter 0,5 | 1.935 | 1.862 von 1.935 (96,2 %) | 492 von 1.935 (25,4 %) |
| 0,5 bis unter 0,75 | 4.034 | 1.835 von 4.034 (45,5 %) | 164 von 4.034 (4,1 %) |
| 0,75 bis unter 0,9 | 2.322 | 174 von 2.322 (7,5 %) | 3 von 2.322 (0,1 %) |
| ab 0,9 | 650 | 15 von 650 (2,3 %) | 0 von 650 (0,0 %) |

Beim reinen Ring (n Leitungen) ist (b) in jeder Gruppe häufiger:

| Anteil auf Fasern | Instanzen | (a) kürzeste fatal | (b) keine Wegwahl |
|---|---|---|---|
| unter 0,25 | 500 | 500 von 500 (100,0 %) | 500 von 500 (100,0 %) |
| 0,25 bis unter 0,5 | 835 | 835 von 835 (100,0 %) | 818 von 835 (98,0 %) |
| 0,5 bis unter 0,75 | 985 | 976 von 985 (99,1 %) | 812 von 985 (82,4 %) |
| 0,75 bis unter 0,9 | 585 | 263 von 585 (45,0 %) | 90 von 585 (15,4 %) |
| ab 0,9 | 675 | 43 von 675 (6,4 %) | 7 von 675 (1,0 %) |

**B3. Der reine Ring.** Haupt-Reihe, n Leitungen, m = 400 je Beschriftung (bei geografischer Beschriftung ohne Sehnen gibt es nur eine Variante):

| Beschriftung | (a) kürzeste fatal | (b) keine Wegwahl | Leitungen auf Fasern |
|---|---|---|---|
| geografisch q = 0 | 26 von 400 (6,5 %) | 0 von 400 (0,0 %) | 0,92 |
| mix 25 | 167 von 400 (41,8 %) | 106 von 400 (26,5 %) | 0,83 |
| mix 50 | 363 von 400 (90,8 %) | 283 von 400 (70,8 %) | 0,59 |
| mix 75 | 391 von 400 (97,8 %) | 338 von 400 (84,5 %) | 0,45 |
| zufällig | 389 von 400 (97,2 %) | 335 von 400 (83,8 %) | 0,45 |
| Schnellleitungen | 400 von 400 (100,0 %) | 399 von 400 (99,8 %) | 0,05 |

**B4. Dichte, Grad und Erzeuger von P** (jeweils m = 400 bzw. 800; die Dichte ist mit dem Anteil auf Fasern vermischt, die Zahlen zeigen keine Ursache):
* Zufällige Beschriftung, Haupt-Reihe, (b) nach der Zahl der Leitungen: Ring 335 von 400 (83,8 %), etwa 1,2 n 112 von 400 (28,0 %), etwa 1,5 n 19 von 400 (4,8 %).
* Geografisch beschriftet (q = 0,25, mehr Leitungen als Knoten), (a) nach dem Grad von P: Grad 3 26 von 400 (6,5 %), Grad 4 11 von 400 (2,8 %).
* P mit Zufallskanten statt Kürzeste-Kanten-Netz, zufällig beschriftet, mehr Leitungen als Knoten: (a) 712 von 800 (89,0 %), (b) 54 von 800 (6,8 %) gegen 131 von 800 (16,4 %) im Kürzeste-Kanten-Netz; beim reinen Ring (b) 321 von 400 (80,2 %) gegen 335 von 400 (83,8 %).
  Bei P mit Zufallskanten ist (b) bei mehr Leitungen also um mehr als die Hälfte seltener als im Kürzeste-Kanten-Netz, beim Ring kaum (verschiedene Netzfamilien mit anderen Seeds, nicht gepaart).

**B5. Knotenzahl.** Geografisch beschriftet, mehr Leitungen als Knoten, (a) nach n (Reihen haupt, n12 und wdh zusammen):

| Variante | n = 8 | n = 10 | n = 12 |
|---|---|---|---|
| geografisch q = 0 | 17 von 520 (3,3 %) | 29 von 520 (5,6 %) | 25 von 360 (6,9 %) |
| geografisch q = 0,25 | 22 von 520 (4,2 %) | 21 von 520 (4,0 %) | 28 von 360 (7,8 %) |
| geografisch q = 1 | 17 von 520 (3,3 %) | 27 von 520 (5,2 %) | 21 von 360 (5,8 %) |

Das Kriterium K2 (vorab: bei n = 12 mindestens 8 % und mindestens 3 Prozentpunkte über n = 8 und 10 zusammen) ist **in keiner der drei Varianten erfüllt**. Die Zunahme von (a) mit n ist in dieser Messung **nicht bestätigt**; sie bleibt offen.

**B6. Wiederholung und die Null bei geografischer Beschriftung.** In der unabhängigen Wiederholung (Reihe wdh, geografisch, mehr Leitungen als Knoten, n = 8, 10, 12) fanden sich bei 1.080 Instanzen (360 Paare (P, Dichte)) 33 mal (a) und **0 mal (b)**; das Kriterium K1 (vorab: unter 1 % der Paare ohne Wegwahl) ist erfüllt, die Aussage „in der Wiederholung bestätigt“ gilt nur für diese Bauart und nicht als Beweis.
Die drei geografischen Varianten teilen ihre Netze P (und meist, in etwa zwei Dritteln der Netze, ihren Ring) und sind **keine drei unabhängigen Bestätigungen**. **Die Null ist nicht „nie“:** beim reinen Ring mit geografischer Beschriftung gab es in der Haupt-Reihe 0 von 400 (0,0 %), bei n = 12 aber 2 von 120 (1,7 %) und in der Wiederholung 2 von 180 (1,1 %) Instanzen ohne Wegwahl; über alle Reihen, Dichten und Varianten sind es 5 von 4.900 (0,1 %).

**B7. Umlegen hilft meistens, wenn die kürzeste Wegwahl durchfällt.** Zufällige Beschriftung, mehr Leitungen als Knoten: bei 709 von 800 Instanzen fällt die kürzeste Wegwahl durch, bei 131 davon gibt es keine überlebensfähige Wegwahl, in **578 von 800 Instanzen** also gibt es eine andere (72,25 %; die Tabellen dieser README runden bei genau ,x5 auf die gerade Stelle, etwa 389 von 400 auf 97,2 %).
Eine Zusatzleitung hilft meist, wenn es keine gibt: an 137 Instanzen ohne überlebensfähige Wegwahl (Haupt-Reihe, zufällige und gemischte Beschriftung, Netze P Nummer 0 bis 9, n = 8 und 10, alle Dichten, drei Viertel davon reine Ringe; CP-SAT, Optimum bewiesen) genügte bei 91 eine, bei 44 zwei und bei 2 drei Zusatzleitungen, im Mittel 1,35. Geografisch beschriftete Instanzen sind nicht dabei (dort gibt es fast nie keine Wegwahl).

**B8. Rechenzeit und Kreuzprobe.** Das ganzzahlige Programm brauchte bei 7.485 Instanzen mit durchgefallener kürzester Wegwahl im Median 26 ms, in 99 % der Fälle höchstens 170 ms und im ungünstigsten Fall 3,9 s (Messung des Rechners, der die Tabellen erzeugt hat; nur als Verteilung). Mit CP-SAT wurden 3.406 Instanzen gegengeprüft (alle 3.236 ohne Wegwahl und 170 mit Wegwahl, jede 25. dieser Art): 0 Abweichungen.

**B9. Handbeispiele** (Aufzählung aller Wegwahlen, `tests/test_handwerte.py`): L3 (Ring auf den Fasern) 1 von 15.625 Wegwahlen überlebensfähig, L1 12 von 78.125 (die kürzeste fällt bei 2 Fasern durch), L2 0 von 27.000 (mindestens 2 fatale Fasern bei jeder Wegwahl; die Zusatzleitung 0–3 macht 6 Wegwahlen überlebensfähig).
Ring über dem Kreis mit 4 Knoten: 0 von 16, eine Zusatzleitung genügt; Pentagramm über dem Fünfeck: 0 von 32, zwei genügen. **Ein Ring ohne Leitung auf einer Faser kann einbettbar sein:** P = C₇² (Grad 4, 14 Fasern), L = Ring in Dreierschritten.

## Ehrliche Grenzen

* **Erfundene Netze, keine echten Topologien.** Die Anteile gelten für diese Erzeuger (n = 8 bis 12, Grad 3 und 4); die Demo sagt nichts über ein wirkliches Netz. Bei P mit Zufallskanten ist (b) bei mehr Leitungen um mehr als die Hälfte seltener (B4, verschiedene Netzfamilien): Die Zahlen zu (b) sind nicht „die“ Häufigkeit.
* **Die Null bei geografischer Beschriftung ist zu einem nicht bezifferten Teil Bauart.** Der Ring der geografischen Beschriftung besteht zu 0,92 aus Fasern (Haupt-Reihe, n Leitungen); ein Ring, der ganz auf Fasern liegt, genügt allein, und Leitungen dazu können nichts mehr verderben (Monotonie: jede neue Leitung bekommt irgendeinen Weg, die alten behalten ihren).
  Wie groß der Teil der Null ist, der an dieser Bauart hängt, wurde nicht gemessen. Die Null ist „sehr selten, aber nicht nie“ (B6), und sie sagt nichts über geografische Netze in der Wirklichkeit.
* **Die drei geografischen Varianten sind keine drei Bestätigungen:** Sie teilen Netz P und meist (in etwa zwei Dritteln der Netze) den Ring. Gezählt werden deshalb auch Paare (P, Dichte).
* **Die Zunahme von (a) mit der Knotenzahl ist nicht bestätigt** (B5, Kriterium K2 nicht erfüllt). Wer sie behauptet, stützt sich nicht auf diese Messung.
* **Anteil auf Fasern, Dichte und Beschriftung sind vermischt.** B2 gruppiert nach dem Anteil und zeigt einen Zusammenhang; ein Eingriff, der nur den Anteil ändert, wurde nicht gemessen. Die Dichte ist nicht „die Ursache“ (B4).
* **Nur Einzelausfälle von Fasern.** Keine Knotenausfälle, Mehrfachausfälle, Kapazitäten oder Wellenlängen. Kurant und Thiran behandeln Mehrfachausfälle: eine andere Aufgabe.
* **Zusatzleitungen** nur für eine Teilstichprobe mit zufälliger und gemischter Beschriftung (B7), eingefroren; live nur für n = 6 und die Handbeispiele (Aufzählung, mit Rechengrenze in Suchknoten).
* **„Keine Wegwahl“** heißt: das ganzzahlige Programm ist unlösbar (HiGHS Status 2); bei erreichter Zeitgrenze steht „ohne Aussage“. Gegengeprüft mit CP-SAT (B8) und für n ≤ 6 mit einer Aufzählung (mit Rechengrenze in Suchknoten); ein Beweis im strengen Sinn ist es nicht.
* **Die beste gefundene Wegwahl** bei „keine Wegwahl“ (App, Experiment 2) ist für n > 6 eine Heuristik (Koordinatenabstieg über Wege mit höchstens zwei Fasern mehr als der kürzeste), nicht als minimal bewiesen; für n ≤ 6 ist die Zahl nur dann über alle Wegwahlen bewiesen, wenn es höchstens 30.000 Wegwahlen gibt (in einer Stichprobe der Prüfung bei n = 6 traf das auf 3,4 % der Instanzen ohne Wegwahl zu); sonst gilt auch dort die Heuristik, und die App schreibt „beste gefundene, nicht bewiesen“.
* **Rechenzeiten** sind Messungen eines Rechners unter Last und nur als Verteilung gedacht; die Erwartung einer zwei- bis dreifachen Zeit in der Cloud ist eine Schätzung, keine Messung. Je Serie in Experiment 1 läuft das Programm höchstens etwa 8 Sekunden, der Rest einer Serie zählt als „ohne Aussage“.
* **Literatur:** Von Modiano und Narula-Tam (2002) stammen die Schnittbedingung, die NP-Vollständigkeit und die Aussage zum Ring (siehe Modell und Methodik); die Zahlen dieser README sind eigene Messungen, keine aus der Literatur.
* **Urheberschaft:** Idee, Modell, Code und Erklärtexte dieser Demo sind KI-gestützt entstanden; die Prüfung erfolgte automatisiert (Tests, Orakel, zweites Verfahren) und durch Stichproben.

## Verifikation

- **Kern gegen Handrechnung:** die drei Handbeispiele (L3: 1 von 15.625 Wegwahlen überlebensfähig, L1: 12 von 78.125, L2: 0 von 27.000, mindestens 2 fatale Fasern, eine Zusatzleitung genügt), n = 4 (Ring über dem Kreis: 0 von 16) und n = 5 (Pentagramm: 0 von 32, zwei Zusatzleitungen); `tests/test_handwerte.py`.
- **Orakel gegen die Definition** (`tests/test_oracle_zwei_schichten.py`, `tests/helpers.py`): Zahl der überlebensfähigen Wegwahlen und Existenzfrage aus der Definition neu gerechnet (alle Wegwahlen über Permutationen, Breitensuche) auf 40 kleinen Zufallsnetzen mit 4 und 5 Knoten; Schnittform gleich Definition; Ring ⇔ kantendisjunkte Wege über alle 27.000 und 15.625 Wegwahlen; kürzeste überlebensfähig ⇒ es gibt eine.
- **Zwei Prüfer und zwei Verfahren:** Union-Find und Breitensuche stimmen auf 80 Netzen überein; ganzzahliges Programm gegen Aufzählung (n ≤ 6, 30 Netze) und gegen CP-SAT (n = 8, 40 Netze, nur mit installiertem OR-Tools); in den eingefrorenen Reihen jede Instanz ohne Wegwahl und jede 25. mit Wegwahl gegen CP-SAT (`kreuz` in `zsc_eingefroren.json`).
- **Eingefrorene Reihen:** Aufbau, innere Widersprüche und eine Stichprobe, die aus den Seeds neu gerechnet wird; `python tools/zsc_make_tables.py check` meldet `GESAMT: <n> Prüfungen, <m> Fehler`.
- **Behauptungen:** jede Zahl dieses Abschnitts „Befunde“ wird in `tests/test_claims.py` neu gerechnet, mit Gegenprobe zu absoluten Aussagen.
- **Verdikte und Voreinstellungen:** jeder Verdikt-Satz als reine Funktion an den Grenzen getestet (`tests/test_verdicts.py`); jede Voreinstellung mit Zufalls-Seed zeigt in mindestens 90 von 100 Zufalls-Seeds die Kategorie, die ihr Name sagt (`zsc_voreinst.json`, `tests/test_presets.py`).
- **Oberfläche:** AppTest-Rauchtest (jeder Button, jeder Schieber an den Rändern, jede Option jedes Auswahlreglers, kleinste Knotenzahl), Footer, Layout (Schnellstart oben, aktives Preset hervorgehoben, jede Regleränderung hebt die Markierung auf), Modulaktualisierung bei Streamlit Cloud (`modul_frisch.py`).

## Dateistruktur

| Datei | Zweck |
|---|---|
| `.github/workflows/tests.yml` | CI: Push, Pull Request, wöchentlicher Canary |
| `.gitignore` | venv, Caches, Streamlit-Secrets |
| `.streamlit/config.toml` | Streamlit-Einstellungen (keine Nutzungsstatistik) |
| `app.py` | Streamlit-App (Experimente 1 bis 5, Grenzen, Formeln) |
| `modul_frisch.py` | lädt nach einem Update geänderte Hilfsmodule neu (Streamlit Cloud) |
| `requirements-dev.txt` | Laufzeit plus pytest und OR-Tools (nur für Tests und Werkzeuge) |
| `requirements.txt` | Laufzeit-Bibliotheken (ungepinnt): Streamlit, NumPy, Plotly, SciPy |
| `zsc_aufzaehlung.py` | Aufzählung aller Wegwahlen (n ≤ 6), kleinste Zusatzzahl, Heuristik „wenigste fatale Fasern“ |
| `zsc_constants.py` | Regler-Grenzen, feste Annahmen, Farben, Handbeispiele, Presets |
| `zsc_einbettung.py` | Wegwahl: kürzeste Wege, fatale Fasern, Teile nach dem Ausfall |
| `zsc_eingefroren.py` / `zsc_eingefroren.json` | Messreihen: Rechnen, Laden, Auswerten / die eingefrorenen Zeilen (13.540 Instanzen), Kreuzprobe, Zusatzleitungen |
| `zsc_evaluation.py` | Serien über 30 Netze, Einzelanalyse, Kategorien, Verdikt-Funktionen, Kennzahlen der Reihen |
| `zsc_graph.py` | Zusammenhang, Brücken, kürzeste Wege |
| `zsc_instanzen.py` | Erzeuger der erfundenen Netze P und L (Beschriftungen) |
| `zsc_layout.py` | Fester Kopf (Stylesheet) |
| `zsc_modell.py` | ganzzahliges Programm (`scipy.optimize.milp`) mit nachgeladenen Schnittbedingungen |
| `zsc_presets.py` | Permalink (Begrenzen), Presets (Schnellstart in der Seitenleiste), Zufalls-Seed-Button |
| `zsc_pruefer.py` | zweiter, getrennter Prüfer für Wegwahlen (Breitensuche) |
| `zsc_rng.py` | SplitMix64 (Zufallszahlen, plattformunabhängig) |
| `zsc_visualization.py` | Plotly-Abbildungen (Achsen gesperrt) |
| `zsc_voreinst.json` | Prüfung der Voreinstellungen über 100 Zufalls-Seeds |
| `tools/zsc_cpsat.py` | zweites Verfahren mit CP-SAT (nur Tests und Werkzeug) |
| `tools/zsc_make_tables.py` | erzeugt und prüft die eingefrorenen Dateien (`messen`, `kreuz`, `zusatz`, `voreinst`, `check`) |
| `tests/` | Handwerte, Orakel, Prüfer, Verfahren, Reihen, Behauptungen, Verdikte, Presets, Layout, Oberfläche, Footer, Laufzeit-Importe |

## Bewusst nicht umgesetzt

* Knotenausfälle, Mehrfachausfälle (die Literatur dazu ist eine andere Aufgabe), Kapazitäten, Wellenlängen und Verkehr: nur Einzelausfälle von Fasern und nur die Frage des Zusammenhangs.
* Echte Netztopologien: Alle Netze sind erfunden; die Anteile gelten für diese Erzeuger.
* Eine Live-Berechnung der Zahl nötiger Zusatzleitungen für Netze mit mehr als 6 Knoten: zu langsam für einen Klick, deshalb eingefroren und nur an einer Teilstichprobe gerechnet.
* Ein Beweis, dass die Existenzfrage schwer ist: nur die Literatur wird genannt.

## Lokal ausführen

```bash
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate

pip install -r requirements.txt
streamlit run app.py
```

## Tests ausführen

```bash
pip install -r requirements-dev.txt
pytest tests/ -v
```

Gebaut mit Streamlit, Plotly, NumPy und SciPy.

---

Diese Demo ist Teil des Portfolios von [Sebastian Hanisch](https://sebastianhanisch.net) – Operations Research und Machine Learning ([Über mich](https://sebastianhanisch.net/ueber-mich.html)). Mehr zu den Demos: [Interaktive Demos](https://sebastianhanisch.net/demos.html).
