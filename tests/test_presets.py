"""Presets: Vollständigkeit, gültige Werte, Standard-Preset = Standardeinstellungen; jedes stochastische Preset zeigt, was sein Name sagt (Voreinstellungsprüfung an eingefrorenen Läufen)."""

import json
from pathlib import Path

import pytest

import zsc_constants as C
import zsc_evaluation as ev
import zsc_presets as P

WURZEL = Path(__file__).resolve().parent.parent
STANDARD = next(iter(C.PRESETS))


def test_every_preset_has_help_and_only_known_keys():
    assert set(C.PRESETS) == set(C.PRESET_HELP)
    for name, preset in C.PRESETS.items():
        assert set(preset) <= set(P.PRESET_KEYS), name
        assert "quelle" in preset, name                    # jedes Preset legt fest, ob ein Seed-Netz oder ein Handbeispiel gemeint ist
        assert C.PRESET_HELP[name]


def test_preset_values_are_allowed_values():
    for name, preset in C.PRESETS.items():
        for key, wert in preset.items():
            spec = P.SETTING_SPECS[P.PRESET_KEYS[key]]
            assert P.begrenze(spec, wert) == wert, (name, key)


def test_default_preset_equals_the_default_settings():
    assert ev.Settings(**C.PRESETS[STANDARD]) == ev.Settings()


def test_setting_specs_cover_every_preset_key():
    assert set(P.PRESET_KEYS.values()) == set(P.SETTING_SPECS)


def test_handpresets_setzen_nur_die_quelle_und_die_anderen_regler_gelten_nicht():
    for name, preset in C.PRESETS.items():
        if preset["quelle"] != "netz":
            assert preset == {"quelle": preset["quelle"]}, name


def test_presets_mit_zufalls_seed_haben_eine_behauptete_kategorie_und_umgekehrt():
    stochastisch = {n for n, p in C.PRESETS.items() if p["quelle"] == "netz"}
    assert stochastisch == set(C.PRESET_KATEGORIE)
    assert set(C.PRESET_KATEGORIE.values()) <= set(ev.KATEGORIE_TEXT)


def _voreinstellung():
    return json.loads((WURZEL / "zsc_voreinst.json").read_text(encoding="utf-8"))


def test_voreinstellungsprüfung_gehört_zu_den_aktuellen_presets():
    """Die eingefrorene Prüfung nennt genau die Presets mit Zufalls-Seed, mit denselben Reglerwerten wie heute."""
    daten = _voreinstellung()
    assert set(daten["presets"]) == set(C.PRESET_KATEGORIE)
    for name, eintrag in daten["presets"].items():
        assert eintrag["settings"] == {k: v for k, v in C.PRESETS[name].items() if k != "seed"}
        assert eintrag["behauptet"] == C.PRESET_KATEGORIE[name]


@pytest.mark.parametrize("name", list(C.PRESET_KATEGORIE))
def test_preset_zeigt_in_den_meisten_zufalls_seeds_seine_kategorie(name):
    """Regel K4: bei mindestens 90 von 100 Zufalls-Seeds (je 30 Netze) gehört die Zählung zur behaupteten Kategorie."""
    eintrag = _voreinstellung()["presets"][name]
    assert eintrag["seeds"] == 100
    assert eintrag["treffer"] >= 90, (name, eintrag["treffer"])
    assert eintrag["treffer"] == sum(1 for z in eintrag["serien"] if ev.kategorie_serie(z["ka"], z["kb"], z["kz"], z["n"]) == eintrag["behauptet"])


@pytest.mark.parametrize("name", list(C.PRESET_KATEGORIE))
def test_voreinstellungsprüfung_stimmt_mit_neu_gerechneten_seeds_ueberein(name):
    """Stichprobe: Zufalls-Seed 1 (der Standard-Seed der Presets) und zwei weitere werden neu gerechnet und müssen die gespeicherten Zählungen treffen."""
    eintrag = _voreinstellung()["presets"][name]
    for seed in (1, 17, 90):
        s = ev.Settings(**{**C.PRESETS[name], "seed": seed})
        z = next(z for z in eintrag["serien"] if z["seed"] == seed)
        serie = ev.lauf_serie(s, zeit_je_instanz=30.0, budget=1e9)       # dieselben Grenzen wie beim Erzeugen der Datei
        assert (serie.ka, serie.kb, serie.kz) == (z["ka"], z["kb"], z["kz"]), (name, seed)


@pytest.mark.parametrize("name", list(C.PRESET_KATEGORIE))
def test_preset_zeigt_mit_den_grenzen_der_oberflaeche_dieselbe_kategorie(name):
    """Mit den Rechengrenzen der Oberfläche (1 s je Instanz, 8 s je Klick) kann „ohne Aussage“ dazukommen; für den Seed, mit dem das Preset lädt, bleibt die Kategorie."""
    s = ev.Settings(**C.PRESETS[name])
    serie = ev.lauf_serie(s)
    assert ev.kategorie_serie(serie.ka, serie.kb, serie.kz, serie.n_inst) == C.PRESET_KATEGORIE[name], (name, serie)


def test_standard_seed_der_presets_zeigt_ihre_kategorie():
    """Der Seed, mit dem ein Preset geladen wird, ist auch einer der geprüften: Die Kategorie, die der Name sagt, steht in der Oberfläche (eingefroren)."""
    for name in C.PRESET_KATEGORIE:
        z = next(z for z in _voreinstellung()["presets"][name]["serien"] if z["seed"] == C.DEFAULT_SEED)
        assert ev.kategorie_serie(z["ka"], z["kb"], z["kz"], z["n"]) == C.PRESET_KATEGORIE[name], name
