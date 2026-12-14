"""Laufzeit-Importe: jede Bibliothek, die app.py oder ein Modul im Wurzelordner importiert, steht in requirements.txt.

Lokal und in der CI ist requirements-dev.txt installiert, ein fehlendes Laufzeitpaket fällt dort also nicht auf; die Cloud
installiert nur requirements.txt (projektauswahl-demo brach 2026-09-25 mit ModuleNotFoundError). Bibliotheken nur für
Gegenproben (networkx, scikit-learn) gehören in requirements-dev.txt und werden nur unter tests/ importiert, das hier nicht
gescannt wird."""

import ast
import re
import sys
from importlib.metadata import packages_distributions
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
# Importname -> Distributionsname, falls das Paket nicht installiert ist (sonst löst importlib.metadata es selbst auf)
ALIASES = {"sklearn": "scikit-learn", "PIL": "pillow", "yaml": "pyyaml", "fpdf": "fpdf2", "cv2": "opencv-python"}


def _norm(name: str) -> str:
    return re.sub(r"[-_.]+", "-", name).lower()


def _requirements() -> set[str]:
    listed: set[str] = set()
    for line in (ROOT / "requirements.txt").read_text(encoding="utf-8").splitlines():
        m = re.match(r"[A-Za-z0-9][A-Za-z0-9._-]*", line.split("#")[0].strip())
        if m:
            listed.add(_norm(m.group(0)))
    return listed


def _imports() -> dict[str, str]:
    """Importname (oberste Ebene) -> erste Datei, die ihn importiert; ohne Standardbibliothek und eigene Module."""
    local = {p.stem for p in ROOT.glob("*.py")} | {p.parent.name for p in ROOT.glob("*/__init__.py")}
    found: dict[str, str] = {}
    for path in sorted(ROOT.glob("*.py")):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.Import):
                names = [a.name.split(".")[0] for a in node.names]
            elif isinstance(node, ast.ImportFrom) and node.module and not node.level:
                names = [node.module.split(".")[0]]
            else:
                continue
            for name in names:
                if name not in sys.stdlib_module_names and name not in local:
                    found.setdefault(name, path.name)
    return found


def test_jede_importierte_bibliothek_steht_in_requirements():
    listed = _requirements()
    dists = packages_distributions()
    missing = []
    for module, where in sorted(_imports().items()):
        names = {_norm(d) for d in dists.get(module, [])} or {_norm(ALIASES.get(module, module))}
        if not names & listed:
            missing.append(f"{module} (importiert in {where}; Distribution: {', '.join(sorted(names))})")
    assert not missing, "nicht in requirements.txt: " + "; ".join(missing)


def test_app_ruft_modul_frisch_vor_und_nach_den_hilfsimporten_auf():
    """Nach einem Update lädt die Cloud geänderte Hilfsmodule nicht von selbst neu (ImportError/KeyError nur im Browser): app.py ruft `modul_frisch.aktualisieren(__file__)` einmal
    vor den Importen der eigenen Module und einmal danach auf."""
    zeilen = (ROOT / "app.py").read_text(encoding="utf-8").splitlines()
    aufrufe = [i for i, z in enumerate(zeilen) if z.startswith("modul_frisch.aktualisieren(__file__)")]
    importe = [i for i, z in enumerate(zeilen) if re.match(r"(import|from) zsc_", z)]
    assert len(aufrufe) == 2 and importe
    assert aufrufe[0] < min(importe) and max(importe) < aufrufe[1]
    assert "# ruff: noqa: E402" in zeilen[2 : aufrufe[0]] or any("ruff: noqa: E402" in z for z in zeilen[:aufrufe[0]])


def test_scipy_ist_laufzeitpaket_und_ortools_nur_dev():
    assert "scipy" in _requirements()
    assert "ortools" not in _requirements()
    dev = (ROOT / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "ortools" in dev and "-r requirements.txt" in dev
