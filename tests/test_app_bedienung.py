"""Bedienung der Oberfläche über AppTest: jede Option jedes Auswahlreglers, Zufalls-Seed an den Rändern, kleinste Knotenzahl mit jeder Dichte, ungültige Adresszeilenwerte."""

import zsc_presets as P
from test_app import APP_PATH, TIMEOUT, AppTest, _fresh_app


def test_every_option_of_every_choice_control_does_not_raise():
    """Jede Option jedes Auswahlreglers (Netz, Grad, Zahl der Leitungen, Beschriftung) einzeln anfahren; die erlaubten Werte kommen aus SETTING_SPECS."""
    wurzel = _fresh_app()
    gefunden = 0
    for art in ("selectbox", "radio"):
        for w in getattr(wurzel.sidebar, art):
            for option in P.SETTING_SPECS[w.key].options:
                at = _fresh_app()
                getattr(at.sidebar, art)(key=w.key).set_value(option).run(timeout=TIMEOUT)
                assert not at.exception, (w.key, option, [str(e) for e in at.exception])
                gefunden += 1
    assert gefunden == sum(len(P.SETTING_SPECS[k].options) for k in ("quelle_select", "grad_radio", "dichte_select", "beschr_select"))


def test_seed_at_its_edges_does_not_raise():
    for wert in (0, 900):
        at = _fresh_app()
        at.sidebar.number_input[0].set_value(wert).run(timeout=TIMEOUT)
        assert not at.exception, (wert, [str(e) for e in at.exception])


def test_small_n_with_every_density_does_not_raise():
    """n = 6 ist die Grenze, an der die Aufzählung live läuft (Experiment 3); jede Dichte und beide Grade."""
    for grad in (3, 4):
        for dichte in (0, 1, 2):
            at = _fresh_app()
            at.sidebar.slider[0].set_value(6)
            at.sidebar.radio[0].set_value(grad)
            at.sidebar.selectbox[1].set_value(dichte).run(timeout=TIMEOUT)
            assert not at.exception, (grad, dichte, [str(e) for e in at.exception])


def test_permalink_with_unknown_values_falls_back_to_defaults():
    at = AppTest.from_file(APP_PATH)
    at.query_params["q"] = "unfug"
    at.query_params["n"] = "99"
    at.query_params["b"] = "nichts"
    at.run(timeout=TIMEOUT)
    assert not at.exception, [str(e) for e in at.exception]
    assert at.sidebar.selectbox[0].value == "netz"
    assert at.sidebar.slider[0].value == 10          # 99 wird auf die Obergrenze begrenzt
    assert at.sidebar.selectbox[2].value == "mix50"
