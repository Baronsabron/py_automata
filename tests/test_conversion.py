"""Tests unitaires pour ``automata_extensions.mixins.conversion.ConversionMixin``."""

from __future__ import annotations

import pytest
from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from automata_extensions.mixins.conversion import (
    ConversionMixin,
    Concat,
    Epsilon,
    Etoile,
    Symbole,
    Union,
    Vide,
    derivee,
    est_annulable,
    vers_texte,
)


class DFAAvecConversion(ConversionMixin, DFA):
    """DFA enrichi du mixin de conversion, pour les tests."""


class NFAAvecConversion(ConversionMixin, NFA):
    """NFA enrichi du mixin de conversion, pour les tests."""


# ----------------------------------------------------------------------
# 49. Dérivées de Brzozowski
# ----------------------------------------------------------------------
class TestDeriveesDeBrzozowski:
    def test_vers_texte_expression_simple(self):
        expr = Concat(Symbole("a"), Etoile(Symbole("b")))  # "ab*"
        assert vers_texte(expr) == "a(b)*"

    def test_derivee_par_rapport_au_premier_symbole(self):
        # d("ab*")/a = "b*"
        expr = Concat(Symbole("a"), Etoile(Symbole("b")))
        assert vers_texte(derivee(expr, "a")) == "(b)*"

    def test_derivee_par_rapport_a_un_symbole_absent(self):
        # d("ab*")/b = ∅ (le mot doit commencer par 'a')
        expr = Concat(Symbole("a"), Etoile(Symbole("b")))
        assert vers_texte(derivee(expr, "b")) == "∅"

    def test_derivee_d_une_etoile(self):
        # d("a*")/a = "a*" (a* redonne a* après avoir consommé un 'a')
        expr = Etoile(Symbole("a"))
        assert vers_texte(derivee(expr, "a")) == "(a)*"

    def test_derivee_d_une_union(self):
        # d("a+b")/a = ε
        expr = Union(Symbole("a"), Symbole("b"))
        assert vers_texte(derivee(expr, "a")) == "ε"

    def test_derivee_de_epsilon_est_toujours_vide(self):
        assert isinstance(derivee(Epsilon(), "a"), Vide)

    def test_derivee_de_vide_est_toujours_vide(self):
        assert isinstance(derivee(Vide(), "a"), Vide)

    def test_est_annulable_epsilon(self):
        assert est_annulable(Epsilon()) is True

    def test_est_annulable_vide(self):
        assert est_annulable(Vide()) is False

    def test_est_annulable_etoile_toujours_vraie(self):
        assert est_annulable(Etoile(Symbole("a"))) is True

    def test_est_annulable_concat_necessite_les_deux_parties(self):
        # "ε · a" ne peut pas se réduire à ε car 'a' doit être consommé.
        assert est_annulable(Concat(Epsilon(), Symbole("a"))) is False
        assert est_annulable(Concat(Epsilon(), Epsilon())) is True

    def test_est_annulable_union_suffit_qu_une_partie_le_soit(self):
        assert est_annulable(Union(Vide(), Epsilon())) is True
        assert est_annulable(Union(Vide(), Symbole("a"))) is False

    def test_leve_erreur_sur_type_inconnu(self):
        with pytest.raises(TypeError):
            derivee(object(), "a")  # type: ignore[arg-type]


# ----------------------------------------------------------------------
# Fixtures d'automates
# ----------------------------------------------------------------------
@pytest.fixture
def dfa_avec_etats_redondants() -> DFAAvecConversion:
    """DFA complet sur {a} avec deux états finaux équivalents (q1 et q2)."""
    return DFAAvecConversion(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q1", "q2"},
    )


@pytest.fixture
def nfa_non_deterministe() -> NFAAvecConversion:
    """NFA sur {a} qui reconnaît exactement le mot "a"."""
    return NFAAvecConversion(
        states={"n0", "n1", "n2"},
        input_symbols={"a"},
        transitions={"n0": {"a": {"n1", "n2"}}, "n1": {}, "n2": {"a": {"n2"}}},
        initial_state="n0",
        final_states={"n1"},
    )


@pytest.fixture
def dfa_a_etoile() -> DFAAvecConversion:
    """DFA à un seul état, final, reconnaissant a*."""
    return DFAAvecConversion(
        states={"q0"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q0"}},
        initial_state="q0",
        final_states={"q0"},
    )


@pytest.fixture
def dfa_reconnait_juste_a() -> DFAAvecConversion:
    """DFA partiel reconnaissant exactement le mot "a"."""
    return DFAAvecConversion(
        states={"q0", "q1"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {}},
        initial_state="q0",
        final_states={"q1"},
        allow_partial=True,
    )


# ----------------------------------------------------------------------
# 50. automate_de_brzozowski
# ----------------------------------------------------------------------
class TestAutomateDeBrzozowski:
    def test_retourne_un_dfa_minimal(self, dfa_avec_etats_redondants):
        minimal = dfa_avec_etats_redondants.automate_de_brzozowski()
        assert isinstance(minimal, DFA)
        assert len(minimal.states) == 2

    def test_preserve_le_langage(self, dfa_avec_etats_redondants):
        minimal = dfa_avec_etats_redondants.automate_de_brzozowski()
        for mot in ("", "a", "aa", "aaa"):
            assert dfa_avec_etats_redondants.accepts_input(mot) == minimal.accepts_input(mot)

    def test_fonctionne_aussi_sur_un_nfa(self, nfa_non_deterministe):
        minimal = nfa_non_deterministe.automate_de_brzozowski()
        assert isinstance(minimal, DFA)
        for mot in ("", "a", "aa"):
            assert nfa_non_deterministe.accepts_input(mot) == minimal.accepts_input(mot)


# ----------------------------------------------------------------------
# 51. regex_vers_nfa
# ----------------------------------------------------------------------
class TestRegexVersNFA:
    def test_retourne_un_nfa(self):
        nfa = DFAAvecConversion.regex_vers_nfa("ab", {"a", "b"})
        assert isinstance(nfa, NFA)

    def test_reconnait_le_mot_attendu(self):
        nfa = DFAAvecConversion.regex_vers_nfa("ab", {"a", "b"})
        assert nfa.accepts_input("ab") is True


# ----------------------------------------------------------------------
# 52. nfa_vers_dfa
# ----------------------------------------------------------------------
class TestNfaVersDfa:
    def test_retourne_un_dfa(self, nfa_non_deterministe):
        dfa_equivalent = nfa_non_deterministe.nfa_vers_dfa()
        assert isinstance(dfa_equivalent, DFA)

    def test_preserve_le_langage(self, nfa_non_deterministe):
        dfa_equivalent = nfa_non_deterministe.nfa_vers_dfa()
        for mot in ("", "a", "aa"):
            assert nfa_non_deterministe.accepts_input(mot) == dfa_equivalent.accepts_input(mot)

    def test_leve_erreur_sur_un_dfa(self, dfa_a_etoile):
        with pytest.raises(TypeError):
            dfa_a_etoile.nfa_vers_dfa()


# ----------------------------------------------------------------------
# 53. vers_regex_par_elimination
# ----------------------------------------------------------------------
class TestVersRegexParElimination:
    def test_retourne_une_chaine_non_vide_pour_un_nfa(self, nfa_non_deterministe):
        resultat = nfa_non_deterministe.vers_regex_par_elimination()
        assert isinstance(resultat, str)
        assert resultat != ""

    def test_retourne_une_chaine_non_vide_pour_un_dfa(self, dfa_a_etoile):
        resultat = dfa_a_etoile.vers_regex_par_elimination()
        assert isinstance(resultat, str)
        assert resultat != ""


# ----------------------------------------------------------------------
# 54. vers_regex_par_equations
# ----------------------------------------------------------------------
class TestVersRegexParEquations:
    def test_langage_a_etoile(self, dfa_a_etoile):
        # Un seul état, final, boucle sur 'a' : R = a·R + ε => R = a*
        assert dfa_a_etoile.vers_regex_par_equations() == "(a)*"

    def test_langage_reduit_a_un_mot(self, dfa_reconnait_juste_a):
        # q0 --a--> q1 (final, sans transition sortante) : langage = {"a"}
        assert dfa_reconnait_juste_a.vers_regex_par_equations() == "a"

    def test_resultat_coherent_avec_langage_vide(self):
        dfa_vide = DFAAvecConversion(
            states={"q0", "q1"},
            input_symbols={"a"},
            transitions={"q0": {"a": "q0"}, "q1": {"a": "q1"}},
            initial_state="q0",
            final_states={"q1"},
        )
        assert dfa_vide.vers_regex_par_equations() == "∅"


# ----------------------------------------------------------------------
# 55. automate_vers_grammaire / grammaire_vers_automate
# ----------------------------------------------------------------------
class TestGrammaireReguliere:
    def test_axiome_egal_etat_initial(self, dfa_reconnait_juste_a):
        grammaire = dfa_reconnait_juste_a.automate_vers_grammaire()
        assert grammaire["axiome"] == "q0"

    def test_terminaux_egaux_alphabet(self, dfa_reconnait_juste_a):
        grammaire = dfa_reconnait_juste_a.automate_vers_grammaire()
        assert grammaire["terminaux"] == {"a"}

    def test_regle_de_transition_presente(self, dfa_reconnait_juste_a):
        grammaire = dfa_reconnait_juste_a.automate_vers_grammaire()
        assert ("a", "q1") in grammaire["productions"]["q0"]

    def test_regle_epsilon_pour_etat_final(self, dfa_reconnait_juste_a):
        grammaire = dfa_reconnait_juste_a.automate_vers_grammaire()
        assert (None, None) in grammaire["productions"]["q1"]

    def test_aller_retour_preserve_le_langage(self, dfa_reconnait_juste_a):
        grammaire = dfa_reconnait_juste_a.automate_vers_grammaire()
        reconstruit = DFAAvecConversion.grammaire_vers_automate(grammaire)
        assert isinstance(reconstruit, NFA)
        for mot in ("a", "", "aa", "b"):
            assert dfa_reconnait_juste_a.accepts_input(mot) == reconstruit.accepts_input(mot)
