"""Tests unitaires pour ``automata_extensions.mixins.langage.LangageMixin``."""

from __future__ import annotations

import pytest
from automata.fa.dfa import DFA

from automata_extensions.mixins.langage import LangageMixin


class DFAAvecLangage(LangageMixin, DFA):
    """DFA enrichi du mixin de langage, pour les tests."""


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------
@pytest.fixture
def dfa_impair_de_uns() -> DFAAvecLangage:
    """DFA classique (voir doc automata-lib) : mots binaires finissant par un
    nombre impair de '1'. Complet, avec un cycle utile (langage infini)."""
    return DFAAvecLangage(
        states={"q0", "q1", "q2"},
        input_symbols={"0", "1"},
        transitions={
            "q0": {"0": "q0", "1": "q1"},
            "q1": {"0": "q0", "1": "q2"},
            "q2": {"0": "q2", "1": "q1"},
        },
        initial_state="q0",
        final_states={"q1"},
    )


@pytest.fixture
def dfa_langage_vide() -> DFAAvecLangage:
    """DFA dont l'état final est inaccessible : langage vide."""
    return DFAAvecLangage(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
        initial_state="q0",
        final_states={"q1"},
    )


@pytest.fixture
def dfa_reconnait_ab() -> DFAAvecLangage:
    """DFA partiel reconnaissant exactement le mot "ab" (langage fini, non préfixe-clos)."""
    return DFAAvecLangage(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_a_etoile() -> DFAAvecLangage:
    """DFA à un seul état, final, reconnaissant a* (langage préfixe-clos)."""
    return DFAAvecLangage(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )


@pytest.fixture
def dfa_partiel() -> DFAAvecLangage:
    """DFA incomplet (transition '1' manquante depuis p0)."""
    return DFAAvecLangage(
        states={"p0", "p1"},
        input_symbols={"0", "1"},
        transitions={"p0": {"0": "p1"}, "p1": {"0": "p1", "1": "p1"}},
        initial_state="p0",
        final_states={"p1"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_au_moins_un_a() -> DFAAvecLangage:
    """DFA sur {a, b} reconnaissant les mots contenant au moins un 'a'."""
    return DFAAvecLangage(
        states={"sa0", "sa1"},
        input_symbols={"a", "b"},
        transitions={
            "sa0": {"a": "sa1", "b": "sa0"},
            "sa1": {"a": "sa1", "b": "sa1"},
        },
        initial_state="sa0",
        final_states={"sa1"},
    )


@pytest.fixture
def dfa_longueur_paire() -> DFAAvecLangage:
    """DFA sur {a, b} reconnaissant les mots de longueur paire."""
    return DFAAvecLangage(
        states={"sb0", "sb1"},
        input_symbols={"a", "b"},
        transitions={
            "sb0": {"a": "sb1", "b": "sb1"},
            "sb1": {"a": "sb0", "b": "sb0"},
        },
        initial_state="sb0",
        final_states={"sb0"},
    )


@pytest.fixture
def dfa_exactement_un_1() -> DFAAvecLangage:
    """DFA sur {0, 1} reconnaissant les mots contenant exactement un '1'."""
    return DFAAvecLangage(
        states={"s0", "s1", "strap"},
        input_symbols={"0", "1"},
        transitions={
            "s0": {"0": "s0", "1": "s1"},
            "s1": {"0": "s1", "1": "strap"},
            "strap": {"0": "strap", "1": "strap"},
        },
        initial_state="s0",
        final_states={"s1"},
    )


@pytest.fixture
def dfa_au_moins_un_1() -> DFAAvecLangage:
    """DFA sur {0, 1} reconnaissant les mots contenant au moins un '1'."""
    return DFAAvecLangage(
        states={"t0", "t1"},
        input_symbols={"0", "1"},
        transitions={
            "t0": {"0": "t0", "1": "t1"},
            "t1": {"0": "t1", "1": "t1"},
        },
        initial_state="t0",
        final_states={"t1"},
    )


# ----------------------------------------------------------------------
# 13. est_langage_vide
# ----------------------------------------------------------------------
class TestEstLangageVide:
    def test_langage_vide_detecte(self, dfa_langage_vide):
        assert dfa_langage_vide.est_langage_vide() is True

    def test_langage_non_vide_detecte(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.est_langage_vide() is False

    def test_langage_fini_non_vide(self, dfa_reconnait_ab):
        assert dfa_reconnait_ab.est_langage_vide() is False


# ----------------------------------------------------------------------
# 14. est_langage_infini
# ----------------------------------------------------------------------
class TestEstLangageInfini:
    def test_detecte_un_langage_infini(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.est_langage_infini() is True

    def test_detecte_un_langage_fini(self, dfa_reconnait_ab):
        assert dfa_reconnait_ab.est_langage_infini() is False

    def test_langage_vide_est_considere_fini(self, dfa_langage_vide):
        assert dfa_langage_vide.est_langage_infini() is False


# ----------------------------------------------------------------------
# 15 & 16. reconnait / trace_execution
# ----------------------------------------------------------------------
class TestReconnaitEtTrace:
    def test_reconnait_un_mot_accepte(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.reconnait("0111") is True

    def test_rejette_un_mot_non_accepte(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.reconnait("00") is False

    def test_trace_execution_correcte(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.trace_execution("0111") == ["q0", "q0", "q1", "q2", "q1"]

    def test_trace_execution_commence_par_etat_initial(self, dfa_impair_de_uns):
        trace = dfa_impair_de_uns.trace_execution("1")
        assert trace[0] == "q0"


# ----------------------------------------------------------------------
# 20. est_complet
# ----------------------------------------------------------------------
class TestEstComplet:
    def test_dfa_complet_detecte(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.est_complet() is True

    def test_dfa_partiel_detecte(self, dfa_reconnait_ab):
        assert dfa_reconnait_ab.est_complet() is False


# ----------------------------------------------------------------------
# 23. produit_cartesien
# ----------------------------------------------------------------------
class TestProduitCartesien:
    def test_intersection_via_produit(self, dfa_au_moins_un_a, dfa_longueur_paire):
        intersection = dfa_au_moins_un_a.produit_cartesien(
            dfa_longueur_paire,
            lambda e1, e2: e1 in dfa_au_moins_un_a.final_states
            and e2 in dfa_longueur_paire.final_states,
        )
        assert intersection.accepts_input("aa") is True   # a présent, longueur paire
        assert intersection.accepts_input("a") is False    # a présent, longueur impaire
        assert intersection.accepts_input("bb") is False   # pas de a, longueur paire
        assert intersection.accepts_input("") is False     # pas de a

    def test_leve_erreur_si_alphabets_differents(self, dfa_au_moins_un_a, dfa_impair_de_uns):
        with pytest.raises(ValueError):
            dfa_au_moins_un_a.produit_cartesien(dfa_impair_de_uns, lambda e1, e2: True)


# ----------------------------------------------------------------------
# 24 & 25. est_inclus_dans / sont_langages_egaux
# ----------------------------------------------------------------------
class TestInclusionEtEgalite:
    def test_inclusion_stricte_vraie(self, dfa_exactement_un_1, dfa_au_moins_un_1):
        assert dfa_exactement_un_1.est_inclus_dans(dfa_au_moins_un_1) is True

    def test_inclusion_reciproque_fausse(self, dfa_exactement_un_1, dfa_au_moins_un_1):
        assert dfa_au_moins_un_1.est_inclus_dans(dfa_exactement_un_1) is False

    def test_langages_differents_non_egaux(self, dfa_exactement_un_1, dfa_au_moins_un_1):
        assert dfa_exactement_un_1.sont_langages_egaux(dfa_au_moins_un_1) is False

    def test_un_langage_est_egal_a_lui_meme(self, dfa_exactement_un_1):
        assert dfa_exactement_un_1.sont_langages_egaux(dfa_exactement_un_1) is True


# ----------------------------------------------------------------------
# 27 & 28. est_prefixe_clos / plus_grand_prefixe_clos
# ----------------------------------------------------------------------
class TestPrefixeClos:
    def test_langage_non_prefixe_clos(self, dfa_reconnait_ab):
        assert dfa_reconnait_ab.est_prefixe_clos() is False

    def test_langage_prefixe_clos(self, dfa_a_etoile):
        assert dfa_a_etoile.est_prefixe_clos() is True

    def test_plus_grand_prefixe_clos_contenu(self, dfa_reconnait_ab):
        plus_grand = dfa_reconnait_ab.plus_grand_prefixe_clos()
        assert plus_grand.accepts_input("") is True
        assert plus_grand.accepts_input("a") is True
        assert plus_grand.accepts_input("ab") is True

    def test_plus_grand_prefixe_clos_exclut_le_reste(self, dfa_reconnait_ab):
        plus_grand = dfa_reconnait_ab.plus_grand_prefixe_clos()
        assert plus_grand.accepts_input("b") is False
        assert plus_grand.accepts_input("aba") is False

    def test_resultat_est_bien_prefixe_clos(self, dfa_reconnait_ab):
        plus_grand = dfa_reconnait_ab.plus_grand_prefixe_clos()
        assert plus_grand.est_prefixe_clos() is True
