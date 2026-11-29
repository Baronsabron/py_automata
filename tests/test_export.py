"""Tests unitaires pour ``automata_extensions.mixins.export.ExportMixin``.

Les tests de :meth:`vers_dot`/:meth:`exporter_dot` ne nécessitent aucune
dépendance externe. Les tests de :meth:`vers_svg`/:meth:`vers_pdf` sont
ignorés (``pytest.skip``) si le paquet Python ``graphviz`` ou le binaire
``dot`` ne sont pas disponibles ; ceux de :meth:`vers_tikz` sont ignorés en
l'absence de ``dot2tex``.
"""

from __future__ import annotations

import shutil

import pytest
from automata.fa.dfa import DFA

from automata_extensions.mixins.export import ExportMixin


class DFAAvecExport(ExportMixin, DFA):
    """DFA enrichi du mixin d'export, pour les tests."""


@pytest.fixture
def dfa_simple() -> DFAAvecExport:
    """DFA sur {a, b} : deux états, une transition par état et par symbole."""
    return DFAAvecExport(
        states={"q0", "q1"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "q0"},
            "q1": {"a": "q1", "b": "q0"},
        },
        initial_state="q0",
        final_states={"q1"},
    )


@pytest.fixture
def dfa_transitions_paralleles() -> DFAAvecExport:
    """DFA partiel où deux symboles mènent au même état depuis p0 (fusion de label)."""
    return DFAAvecExport(
        states={"p0", "p1"},
        input_symbols={"x", "y"},
        transitions={"p0": {"x": "p1", "y": "p1"}, "p1": {}},
        initial_state="p0",
        final_states={"p1"},
        allow_partial=True,
    )


def _graphviz_disponible() -> bool:
    try:
        import graphviz  # noqa: F401
    except ImportError:
        return False
    return shutil.which("dot") is not None


def _dot2tex_disponible() -> bool:
    try:
        import dot2tex  # noqa: F401
    except ImportError:
        return False
    return _graphviz_disponible()


# ----------------------------------------------------------------------
# 40. vers_dot / exporter_dot
# ----------------------------------------------------------------------
class TestVersDot:
    def test_commence_par_digraph(self, dfa_simple):
        dot = dfa_simple.vers_dot()
        assert dot.startswith("digraph automate {")

    def test_utilise_le_nom_de_graphe_fourni(self, dfa_simple):
        dot = dfa_simple.vers_dot(nom_graphe="mon_dfa")
        assert dot.startswith("digraph mon_dfa {")

    def test_contient_rankdir_lr(self, dfa_simple):
        assert "rankdir=LR;" in dfa_simple.vers_dot()

    def test_etat_final_en_doublecircle(self, dfa_simple):
        dot = dfa_simple.vers_dot()
        assert '"q1" [shape=doublecircle];' in dot

    def test_etat_non_final_en_circle(self, dfa_simple):
        dot = dfa_simple.vers_dot()
        assert '"q0" [shape=circle];' in dot

    def test_fleche_vers_etat_initial(self, dfa_simple):
        dot = dfa_simple.vers_dot()
        assert '__start__ -> "q0";' in dot

    def test_transitions_presentes(self, dfa_simple):
        dot = dfa_simple.vers_dot()
        assert '"q0" -> "q1" [label="a"];' in dot
        assert '"q0" -> "q0" [label="b"];' in dot

    def test_fusionne_les_transitions_paralleles(self, dfa_transitions_paralleles):
        dot = dfa_transitions_paralleles.vers_dot()
        assert '"p0" -> "p1" [label="x, y"];' in dot

    def test_se_termine_par_accolade_fermante(self, dfa_simple):
        assert dfa_simple.vers_dot().rstrip().endswith("}")


class TestExporterDot:
    def test_ecrit_le_fichier(self, dfa_simple, tmp_path):
        chemin = tmp_path / "automate.dot"
        resultat = dfa_simple.exporter_dot(str(chemin))
        assert resultat == str(chemin)
        assert chemin.read_text(encoding="utf-8") == dfa_simple.vers_dot()


# ----------------------------------------------------------------------
# 41. vers_svg / vers_pdf / vers_tikz
# ----------------------------------------------------------------------
@pytest.mark.skipif(not _graphviz_disponible(), reason="graphviz (paquet Python + binaire dot) requis")
class TestVersSvgEtPdf:
    def test_vers_svg_retourne_du_code_svg(self, dfa_simple):
        svg = dfa_simple.vers_svg()
        assert isinstance(svg, str)
        assert "<svg" in svg

    def test_vers_svg_ecrit_un_fichier(self, dfa_simple, tmp_path):
        chemin = tmp_path / "automate.svg"
        resultat = dfa_simple.vers_svg(str(chemin))
        assert resultat == str(chemin)
        assert chemin.exists()

    def test_vers_pdf_retourne_des_octets(self, dfa_simple):
        pdf = dfa_simple.vers_pdf()
        assert isinstance(pdf, (bytes, bytearray))
        assert pdf[:4] == b"%PDF"

    def test_vers_pdf_ecrit_un_fichier(self, dfa_simple, tmp_path):
        chemin = tmp_path / "automate.pdf"
        resultat = dfa_simple.vers_pdf(str(chemin))
        assert resultat == str(chemin)
        assert chemin.exists()


class TestVersSvgSansGraphviz:
    def test_leve_runtimeerror_si_graphviz_absent(self, dfa_simple, monkeypatch):
        if _graphviz_disponible():
            pytest.skip("graphviz est installé ici : ce test cible son absence.")
        with pytest.raises(RuntimeError):
            dfa_simple.vers_svg()


@pytest.mark.skipif(not _dot2tex_disponible(), reason="dot2tex (et graphviz) requis")
class TestVersTikz:
    def test_vers_tikz_retourne_du_code_non_vide(self, dfa_simple):
        code = dfa_simple.vers_tikz()
        assert isinstance(code, str)
        assert len(code) > 0

    def test_vers_tikz_ecrit_un_fichier(self, dfa_simple, tmp_path):
        chemin = tmp_path / "automate.tex"
        resultat = dfa_simple.vers_tikz(str(chemin))
        assert resultat == str(chemin)
        assert chemin.exists()


class TestVersTikzSansDot2tex:
    def test_leve_runtimeerror_si_dot2tex_absent(self, dfa_simple):
        if _dot2tex_disponible():
            pytest.skip("dot2tex est installé ici : ce test cible son absence.")
        with pytest.raises(RuntimeError):
            dfa_simple.vers_tikz()
