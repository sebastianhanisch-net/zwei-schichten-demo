"""Gemeinsame Fixtures: die Mini-Instanzen, an denen jede Einheit von Hand geprüft wird (DEMO-PLAYBOOK §1b).

Handbeispiel (alle Netze erfunden): P mit 6 Knoten, Kreis 0-1-2-3-4-5 plus Sehnen 0-3 und 1-4, Faserlängen 2, 2, 2, 2, 2, 3 (Kante 0-5), 4, 4.
L3 = Außenring (Teilnetz von P), L1 = 7 Leitungen, L2 = Ring 0-1-3-5-4-2-0 (nicht Teilnetz von P). Die Zahlen stehen im Docstring von test_handwerte.py."""

import os
import sys
from pathlib import Path

import pytest

os.environ.setdefault("OMP_NUM_THREADS", "1")
WURZEL = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(WURZEL))
sys.path.insert(0, str(WURZEL / "tools"))

import zsc_constants as C  # noqa: E402
from zsc_instanzen import Netz  # noqa: E402


@pytest.fixture
def hand():
    """Die drei Handbeispiele als Netze (L1, L2, L3)."""
    return {name: Netz(6, C.HAND_FASERN, C.HAND_L[name], C.HAND_PUNKTE, C.HAND_LAENGEN) for name in ("L1", "L2", "L3")}


@pytest.fixture
def dreieck():
    """Kleinster Fall n = 3: P und L sind je ein Dreieck; jede Leitung läuft auf ihrer Faser."""
    kanten = ((0, 1), (0, 2), (1, 2))
    return Netz(3, kanten, kanten, ((0.0, 0.0), (1.0, 0.0), (0.0, 1.0)))
