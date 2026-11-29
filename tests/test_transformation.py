"""Tests unitaires pour ``automata_extensions.mixins.transformation.TransformationMixin``."""

from __future__ import annotations

import pytest
from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from automata_extensions.mixins.transformation import TransformationMixin


class DFAAvecTransformation(TransformationMixin, DFA):
    """DFA enrichi du mixin de transformation, pour les tests."""


class NFAAvecTransformation(TransformationMixin, NFA):
    """NFA enrichi du mixin de transformation, pour les tests."""


# ----------------------------------------------------------------------
# Fixtures
# ----------------------------------------------------------------------
@pytest.fixture
def dfa_avec_etats_inutiles() -> DFAAvecTransformation:
    """DFA sur {a, b} reconnaissant les mots avec au moins deux 'a'.

    Contient volontairement :
    - "mort" : accessible depuis q0 (via 'b') mais qui ne peut jamais
      atteindre l'état final q2 (état accessible mais non coaccessible) ;
    - "trap" : totalement inaccessible depuis q0.
    """
    return DFAAvecTransformation(
        states={"q0", "q1", "q2", "mort", "trap"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": "q1", "b": "mort"},
            "q1": {"a": "q2", "b": "q1"},
            "q2": {"a": "q2", "b": "q2"},
            "mort": {"a": "mort", "b": "mort"},
            "trap": {"a": "trap", "b": "trap"},
        },
        initial_state="q0",
        final_states={"q2"},
    )


@pytest.fixture
def dfa_partiel() -> DFAAvecTransformation:
    """DFA partiel (transitions manquantes) sur {0, 1}, à compléter."""
    return DFAAvecTransformation(
        states={"p0", "p1"},
        input_symbols={"0", "1"},
        transitions={"p0": {"0": "p1"}, "p1": {}},
        initial_state="p0",
        final_states={"p1"},
        allow_partial=True,
    )


@pytest.fixture
def dfa_impair_de_uns() -> DFAAvecTransformation:
    """DFA classique reconnaissant les mots binaires finissant par un nombre impair de '1'."""
    return DFAAvecTransformation(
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
def dfa_avec_etats_redondants() -> DFAAvecTransformation:
    """DFA complet sur {a} avec deux états finaux équivalents (q1 et q2)."""
    return DFAAvecTransformation(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={
            "q0": {"a": "q1"},
            "q1": {"a": "q2"},
            "q2": {"a": "q2"},
        },
        initial_state="q0",
        final_states={"q1", "q2"},
    )


@pytest.fixture
def nfa_non_deterministe() -> NFAAvecTransformation:
    """NFA sur {a} qui reconnaît exactement le mot "a"."""
    return NFAAvecTransformation(
        states={"n0", "n1", "n2"},
        input_symbols={"a"},
        transitions={
            "n0": {"a": {"n1", "n2"}},
            "n1": {},
            "n2": {"a": {"n2"}},
        },
        initial_state="n0",
        final_states={"n1"},
    )


@pytest.fixture
def dfa_reconnait_ab() -> DFAAvecTransformation:
    """DFA partiel reconnaissant exactement le mot "ab"."""
    return DFAAvecTransformation(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={"q0": {"a": "q1"}, "q1": {"b": "q2"}, "q2": {}},
        initial_state="q0",
        final_states={"q2"},
        allow_partial=True,
    )


@pytest.fixture
def nfa_avec_epsilon() -> NFAAvecTransformation:
    """NFA avec epsilon-transition : mots commençant et finissant par 'a', sans 'bb'."""
    return NFAAvecTransformation(
        states={"q0", "q1", "q2"},
        input_symbols={"a", "b"},
        transitions={
            "q0": {"a": {"q1"}},
            "q1": {"a": {"q1"}, "": {"q2"}},
            "q2": {"b": {"q0"}},
        },
        initial_state="q0",
        final_states={"q1"},
    )


# ----------------------------------------------------------------------
# 8 & 9. trim / est_emonde
# ----------------------------------------------------------------------
class TestTrimEtEstEmonde:
    def test_dfa_initial_non_emonde(self, dfa_avec_etats_inutiles):
        assert dfa_avec_etats_inutiles.est_emonde() is False

    def test_trim_supprime_les_etats_inutiles(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        assert emonde.states == {"q0", "q1", "q2"}
        assert "mort" not in emonde.states
        assert "trap" not in emonde.states

    def test_resultat_du_trim_est_emonde(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        assert emonde.est_emonde() is True

    def test_trim_preserve_le_langage(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        for mot in ("", "a", "aa", "aaa", "ba", "aab"):
            assert dfa_avec_etats_inutiles.accepts_input(mot) == emonde.accepts_input(mot)

    def test_trim_conserve_le_type_de_classe(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        assert isinstance(emonde, DFAAvecTransformation)


# ----------------------------------------------------------------------
# 19. extraire_sous_automate
# ----------------------------------------------------------------------
class TestExtraireSousAutomate:
    def test_extraction_valide(self, dfa_avec_etats_inutiles):
        sous_automate = dfa_avec_etats_inutiles.extraire_sous_automate({"q0", "q1", "q2"})
        assert sous_automate.states == {"q0", "q1", "q2"}
        assert sous_automate.accepts_input("aa") is True

    def test_leve_erreur_si_etat_initial_absent(self, dfa_avec_etats_inutiles):
        with pytest.raises(ValueError):
            dfa_avec_etats_inutiles.extraire_sous_automate({"q1", "q2"})

    def test_leve_erreur_si_etat_inconnu(self, dfa_avec_etats_inutiles):
        with pytest.raises(ValueError):
            dfa_avec_etats_inutiles.extraire_sous_automate({"q0", "etat_fantome"})


# ----------------------------------------------------------------------
# 21. completer
# ----------------------------------------------------------------------
class TestCompleter:
    def test_ajoute_un_etat_puits(self, dfa_partiel):
        complet = dfa_partiel.completer()
        assert "puits" in complet.states
        assert len(complet.states) == 3

    def test_toutes_les_transitions_sont_definies(self, dfa_partiel):
        complet = dfa_partiel.completer()
        for etat in complet.states:
            for symbole in complet.input_symbols:
                assert symbole in complet.transitions.get(etat, {})

    def test_etat_puits_est_absorbant(self, dfa_partiel):
        complet = dfa_partiel.completer()
        assert complet.transitions["puits"]["0"] == "puits"
        assert complet.transitions["puits"]["1"] == "puits"

    def test_ne_rajoute_pas_de_puits_si_deja_complet(self, dfa_impair_de_uns):
        complet = dfa_impair_de_uns.completer()
        assert complet.states == dfa_impair_de_uns.states

    def test_nom_de_puits_personnalise_evite_les_collisions(self, dfa_partiel):
        # "p1" existe déjà : le nom doit être suffixé automatiquement.
        complet = dfa_partiel.completer(nom_etat_puits="p1")
        assert "p1_" in complet.states


# ----------------------------------------------------------------------
# 22. complementer
# ----------------------------------------------------------------------
class TestComplementer:
    def test_inverse_l_acceptation(self, dfa_impair_de_uns):
        complement = dfa_impair_de_uns.complementer()
        for mot in ("1", "11", "101", "0", "10", "111"):
            assert dfa_impair_de_uns.accepts_input(mot) != complement.accepts_input(mot)

    def test_leve_erreur_sur_un_nfa(self, nfa_non_deterministe):
        with pytest.raises(TypeError):
            nfa_non_deterministe.complementer()


# ----------------------------------------------------------------------
# 32. minimiser
# ----------------------------------------------------------------------
class TestMinimiser:
    def test_fusionne_les_etats_equivalents(self, dfa_avec_etats_redondants):
        minimal = dfa_avec_etats_redondants.minimiser()
        assert len(minimal.states) == 2

    def test_preserve_le_langage(self, dfa_avec_etats_redondants):
        minimal = dfa_avec_etats_redondants.minimiser()
        for mot in ("", "a", "aa", "aaa"):
            assert dfa_avec_etats_redondants.accepts_input(mot) == minimal.accepts_input(mot)

    def test_leve_erreur_sur_un_nfa(self, nfa_non_deterministe):
        with pytest.raises(TypeError):
            nfa_non_deterministe.minimiser()


# ----------------------------------------------------------------------
# 35. determiniser
# ----------------------------------------------------------------------
class TestDeterminiser:
    def test_retourne_un_dfa(self, nfa_non_deterministe):
        dfa_equivalent = nfa_non_deterministe.determiniser()
        assert isinstance(dfa_equivalent, DFA)

    def test_preserve_le_langage(self, nfa_non_deterministe):
        dfa_equivalent = nfa_non_deterministe.determiniser()
        for mot in ("", "a", "aa", "aaa"):
            assert nfa_non_deterministe.accepts_input(mot) == dfa_equivalent.accepts_input(mot)

    def test_leve_erreur_sur_un_dfa(self, dfa_impair_de_uns):
        with pytest.raises(TypeError):
            dfa_impair_de_uns.determiniser()


# ----------------------------------------------------------------------
# 36. inverser
# ----------------------------------------------------------------------
class TestInverser:
    def test_reconnait_le_miroir_du_mot(self, dfa_reconnait_ab):
        miroir = dfa_reconnait_ab.inverser()
        assert miroir.accepts_input("ba") is True

    def test_rejette_le_mot_non_miroir(self, dfa_reconnait_ab):
        miroir = dfa_reconnait_ab.inverser()
        assert miroir.accepts_input("ab") is False
        assert miroir.accepts_input("") is False

    def test_retourne_un_nfa(self, dfa_reconnait_ab):
        miroir = dfa_reconnait_ab.inverser()
        assert isinstance(miroir, NFA)


# ----------------------------------------------------------------------
# 37. supprimer_epsilon
# ----------------------------------------------------------------------
class TestSupprimerEpsilon:
    def test_aucune_transition_epsilon_restante(self, nfa_avec_epsilon):
        sans_epsilon = nfa_avec_epsilon.supprimer_epsilon()
        for transitions_etat in sans_epsilon.transitions.values():
            assert "" not in transitions_etat

    def test_preserve_le_langage(self, nfa_avec_epsilon):
        sans_epsilon = nfa_avec_epsilon.supprimer_epsilon()
        for mot in ("a", "aa", "aba", "ab", "b"):
            assert nfa_avec_epsilon.accepts_input(mot) == sans_epsilon.accepts_input(mot)

    def test_leve_erreur_sur_un_dfa(self, dfa_impair_de_uns):
        with pytest.raises(TypeError):
            dfa_impair_de_uns.supprimer_epsilon()
