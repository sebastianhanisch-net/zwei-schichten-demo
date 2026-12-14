"""Der Zufallsgenerator zsc_rng.py ist eine Kopie der Vorlage (tools/templates/rng_splitmix64_exact.py im Website-Repo); die CI sieht nur diesen Ordner.
Darum prüft ein Test gegen eingefrorene Werte: die ersten Ausgaben von SplitMix64 mit Seed 0 stehen in der Literatur (Referenzimplementierung von Vigna)."""

import zsc_rng as R


def test_splitmix64_seed_0_gleicht_der_referenz():
    rng = R.SplitMix64(0)
    assert [rng.next_u64() for _ in range(3)] == [0xE220A8397B1DCDAF, 0x6E789E6AA1B965F4, 0x06C45D188009454F]


def test_eingefrorene_werte_seed_42():
    rng = R.SplitMix64(42)
    assert [rng.next_u64() for _ in range(3)] == EINGEFROREN_42


def test_random_below_und_shuffle_sind_deterministisch():
    a, b = R.SplitMix64(7), R.SplitMix64(7)
    assert [a.random() for _ in range(5)] == [b.random() for _ in range(5)]
    assert all(0 <= R.SplitMix64(s).below(10) < 10 for s in range(50))
    xs, ys = list(range(10)), list(range(10))
    R.SplitMix64(3).shuffle(xs)
    R.SplitMix64(3).shuffle(ys)
    assert xs == ys and sorted(xs) == list(range(10)) and xs != list(range(10))


def test_random_liegt_in_0_bis_1_ausschliesslich_1():
    rng = R.SplitMix64(11)
    werte = [rng.random() for _ in range(2000)]
    assert all(0.0 <= w < 1.0 for w in werte)
    assert 0.45 < sum(werte) / len(werte) < 0.55          # Mittelwert 0,5 mit großem Abstand zur Schranke


EINGEFROREN_42 = [13679457532755275413, 2949826092126892291, 5139283748462763858]
