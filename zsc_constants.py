"""Konstanten: Regler-Grenzen, feste Annahmen, Farben, Handbeispiel und Voreinstellungen (Gerüst aus tools/new_demo.py).

Rechenbudget am Regler-Maximum (n = 10, Grad 4, 30 Instanzen): Erzeugen je Instanz rund 1 ms (O(n² · m) im Brückentest), kürzeste Wege O(m log n) je Leitung,
Fasertest O(m · mL), je fatale Instanz ein ganzzahliges Programm mit 2·m·mL ≤ 600 Variablen (Median einige 10 ms, Ausreißer bis etwa 4 s auf einem belasteten Rechner).
Darum gelten Zeitgrenzen je Instanz und je Klick; was darüber läuft, steht als „ohne Aussage“ im Verdikt."""

N_MIN, N_MAX, DEFAULT_N = 6, 10, 10
GRAD_OPTIONS, DEFAULT_GRAD = (3, 4), 4
DICHTE_OPTIONS, DEFAULT_DICHTE = (0, 1, 2), 1       # 0: nur der Ring (n Leitungen), 1: etwa 1,2 n, 2: etwa 1,5 n
SEED_MIN, SEED_MAX, DEFAULT_SEED = 0, 900, 1        # Zufalls-Seed der Oberfläche; Netz-Seeds 9 000 + 100·Seed + i (< 100 000, getrennt von den Messreihen ab 2 000 000)
SEED_BASIS_APP = 9000
QUELLE_OPTIONS = ("netz", "L1", "L2", "L3")
BESCHR_OPTIONS = ("geo_q25", "mix25", "mix50", "mix75", "zufall", "express")
DEFAULT_QUELLE, DEFAULT_BESCHR = "netz", "mix50"

N_INSTANZEN = 30                 # Netze P je Klick in Experiment 1
ZEIT_JE_INSTANZ = 1.0            # s, Programm je Instanz in Experiment 1 (danach „ohne Aussage“)
ZEIT_BUDGET = 8.0                # s, alle Programme eines Klicks in Experiment 1 zusammen (Rest „ohne Aussage“)
ZEIT_EXISTENZ = 5.0              # s, Experiment 2 (eine Instanz)
KNOTEN_AUFZ = 200_000            # Suchknoten der Aufzählung live (Experimente 2 und 3): Rechengrenze statt Zeitgrenze, etwa 2 s lokal
WEGWAHLEN_MAX = 30_000           # Obergrenze für „wenigste fatale Fasern über ALLE Wegwahlen“ (vollständiges Durchprobieren), etwa 2 s lokal
KNOTEN_HAND = 5_000_000          # Suchknoten für die festen Handbeispiele (Zahlen aller Wegwahlen; rechnet in unter 1 s)
RAUSCH_PAARE = 3                 # Unterschiede unter dieser Zahl (Instanzen) gelten als „kein klarer Unterschied“

QUELLE_LABEL = {
    "netz": "Erfundenes Netz mit Zufalls-Seed",
    "L1": "Handbeispiel L1 (6 Knoten, 7 Leitungen)",
    "L2": "Handbeispiel L2 (6 Knoten, Ring aus 6 Leitungen)",
    "L3": "Handbeispiel L3 (6 Knoten, Ring auf den Fasern)",
}
DICHTE_LABEL = {0: "nur der Ring (n Leitungen)", 1: "etwa 1,2 n Leitungen", 2: "etwa 1,5 n Leitungen"}
BESCHR_LABEL = {
    "geo_q25": "wie geografisch (die meisten Leitungen sind Fasern)",
    "mix25": "geografisch, bei einem Viertel der Knoten zufällig umbeschriftet",
    "mix50": "geografisch, bei der Hälfte der Knoten zufällig umbeschriftet",
    "mix75": "geografisch, bei drei Vierteln der Knoten zufällig umbeschriftet",
    "zufall": "zufällig verteilt",
    "express": "Schnellleitungen (Sehnen zu Knoten in zwei Sprüngen Abstand)",
}
# Beschriftungsnamen in den eingefrorenen Tabellen (die Oberfläche kennt von den drei geografischen nur q = 0,25)
BESCHR_TABELLE = ("geo_q25", "mix25", "mix50", "mix75", "zufall", "express")

# Handbeispiel (alle Netze erfunden): P mit 6 Knoten und 8 Fasern, Längen 2, 2, 2, 2, 2, 3, 4, 4; Knoten auf einem Sechseck.
HAND_FASERN = ((0, 1), (1, 2), (2, 3), (3, 4), (4, 5), (0, 5), (0, 3), (1, 4))
HAND_LAENGEN = (2.0, 2.0, 2.0, 2.0, 2.0, 3.0, 4.0, 4.0)
HAND_PUNKTE = ((0.0, 1.0), (0.866, 0.5), (0.866, -0.5), (0.0, -1.0), (-0.866, -0.5), (-0.866, 0.5))
HAND_L = {
    "L3": ((0, 1), (0, 5), (1, 2), (2, 3), (3, 4), (4, 5)),
    "L1": ((0, 1), (0, 5), (1, 2), (1, 3), (1, 4), (2, 3), (4, 5)),
    "L2": ((0, 1), (0, 2), (1, 3), (2, 4), (3, 5), (4, 5)),
}

COLOR_FASER = "#9aa0a6"
COLOR_OK = "#2F6B65"
COLOR_FEHLER = "#c0392b"
COLOR_HERVOR = "#4c78a8"
COLOR_A = "#e08a2e"
COLOR_B = "#7a3e9d"
KOMPONENTEN_FARBEN = ("#2F6B65", "#e08a2e", "#4c78a8", "#7a3e9d", "#c0392b", "#8c6d31")

PRESETS = {
    "Standardfall: halb geografisch beschriftet": {"quelle": "netz", "n": 10, "grad": 4, "dichte": 1, "beschr": "mix50", "seed": DEFAULT_SEED},
    "Zufällig beschriftet, viele Leitungen": {"quelle": "netz", "n": 10, "grad": 4, "dichte": 2, "beschr": "zufall", "seed": DEFAULT_SEED},
    "Zufällig beschriftet, nur ein Ring": {"quelle": "netz", "n": 10, "grad": 3, "dichte": 0, "beschr": "zufall", "seed": DEFAULT_SEED},
    "Geografisch beschriftet": {"quelle": "netz", "n": 10, "grad": 3, "dichte": 1, "beschr": "geo_q25", "seed": DEFAULT_SEED},
    "Handbeispiel L1: Umlegen rettet": {"quelle": "L1"},
    "Handbeispiel L2: keine Wegwahl hilft": {"quelle": "L2"},
    "Handbeispiel L3: Ring auf den Fasern": {"quelle": "L3"},
}
PRESET_HELP = {
    "Standardfall: halb geografisch beschriftet": "10 Knoten, Grad 4, etwa 1,2 n Leitungen; bei der Hälfte der Knoten wird die Beschriftung zufällig umgestellt (einzelne Knoten können an ihrer Stelle bleiben).",
    "Zufällig beschriftet, viele Leitungen": "10 Knoten, Grad 4, etwa 1,5 n Leitungen, zufällig auf die Knoten verteilt.",
    "Zufällig beschriftet, nur ein Ring": "10 Knoten, Grad 3, L ist nur ein zufällig beschrifteter Ring.",
    "Geografisch beschriftet": "10 Knoten, Grad 3, etwa 1,2 n Leitungen; die meisten Leitungen laufen direkt auf einer eigenen Faser.",
    "Handbeispiel L1: Umlegen rettet": "Festes Netz mit 6 Knoten (alle Wegwahlen aufgezählt): die kürzeste Wegwahl ist nicht überlebensfähig, eine andere schon.",
    "Handbeispiel L2: keine Wegwahl hilft": "Festes Netz mit 6 Knoten: kein Weg der Leitungen macht L überlebensfähig, eine zusätzliche Leitung genügt.",
    "Handbeispiel L3: Ring auf den Fasern": "Festes Netz mit 6 Knoten: L ist der Außenring von P, jede Leitung ist selbst eine Faser.",
}
# Behauptete Kategorie je Voreinstellung mit Zufalls-Seeds (nur die stochastischen; DEMO-PLAYBOOK 11a Punkt 7): vorab festgelegt, in tools/zsc_make_tables.py begründet
PRESET_KATEGORIE = {
    "Standardfall: halb geografisch beschriftet": "umlegen",
    "Zufällig beschriftet, viele Leitungen": "umlegen",
    "Zufällig beschriftet, nur ein Ring": "ohne",
    "Geografisch beschriftet": "ordnung",
}
