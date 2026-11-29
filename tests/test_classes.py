"""Tests unitaires pour ``automata_extensions.classes`` (``ExtendedDFA``/``ExtendedNFA``)."""

from __future__ import annotations

import pytest
from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from automata_extensions import ExtendedDFA, ExtendedNFA


@pytest.fixture
def dfa_impair_de_uns() -> ExtendedDFA:
    """DFA classique : mots binaires finissant par un nombre impair de '1'."""
    return ExtendedDFA(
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
def dfa_avec_etats_inutiles() -> ExtendedDFA:
    """DFA avec un état "mort" accessible mais non coaccessible."""
    return ExtendedDFA(
        states={"q0", "q1", "mort"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}, "mort": {"a": "mort"}},
        initial_state="q0",
        final_states={"q1"},
    )


@pytest.fixture
def dfa_avec_etats_redondants() -> ExtendedDFA:
    """DFA complet sur {a} avec deux états finaux équivalents."""
    return ExtendedDFA(
        states={"q0", "q1", "q2"},
        input_symbols={"a"},
        transitions={"q0": {"a": "q1"}, "q1": {"a": "q2"}, "q2": {"a": "q2"}},
        initial_state="q0",
        final_states={"q1", "q2"},
    )


@pytest.fixture
def nfa_simple() -> ExtendedNFA:
    """NFA sur {a} reconnaissant les mots non vides."""
    return ExtendedNFA(
        states={"n0", "n1"},
        input_symbols={"a"},
        transitions={"n0": {"a": {"n0", "n1"}}, "n1": {}},
        initial_state="n0",
        final_states={"n1"},
    )


# ----------------------------------------------------------------------
# Héritage et disponibilité des mixins
# ----------------------------------------------------------------------
class TestHeritage:
    def test_extended_dfa_est_un_dfa(self, dfa_impair_de_uns):
        assert isinstance(dfa_impair_de_uns, DFA)

    def test_extended_nfa_est_un_nfa(self, nfa_simple):
        assert isinstance(nfa_simple, NFA)

    def test_methode_parcours_disponible(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.dfs_iteratif()[0] == "q0"

    def test_methode_transformation_disponible(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.est_emonde() is True

    def test_methode_langage_disponible(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.est_langage_infini() is True

    def test_methode_conversion_disponible(self, dfa_impair_de_uns):
        assert isinstance(dfa_impair_de_uns.automate_de_brzozowski(), DFA)

    def test_methode_export_disponible(self, dfa_impair_de_uns):
        assert dfa_impair_de_uns.vers_dot().startswith("digraph automate {")

    def test_toutes_les_methodes_disponibles_sur_nfa_aussi(self, nfa_simple):
        assert nfa_simple.dfs_iteratif()[0] == "n0"
        assert nfa_simple.est_langage_infini() is True
        assert nfa_simple.vers_dot().startswith("digraph automate {")


# ----------------------------------------------------------------------
# Préservation du sous-type par les méthodes basées sur _construire_automate
# ----------------------------------------------------------------------
class TestPreservationDuSousType:
    def test_trim_renvoie_un_extended_dfa(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        assert isinstance(emonde, ExtendedDFA)

    def test_extended_dfa_apres_trim_garde_les_mixins(self, dfa_avec_etats_inutiles):
        emonde = dfa_avec_etats_inutiles.trim()
        # Une méthode d'un autre mixin doit rester utilisable sans ré-enveloppement.
        assert emonde.est_langage_vide() is False

    def test_extraire_sous_automate_renvoie_un_extended_dfa(self, dfa_impair_de_uns):
        sous_automate = dfa_impair_de_uns.extraire_sous_automate({"q0", "q1"})
        assert isinstance(sous_automate, ExtendedDFA)


# ----------------------------------------------------------------------
# ExtendedDFA.depuis / ExtendedNFA.depuis
# ----------------------------------------------------------------------
class TestDepuis:
    def test_reenveloppe_un_dfa_natif(self, dfa_avec_etats_redondants):
        # minimiser() délègue à DFA.minify() natif. Selon la version
        # d'automata-lib, le résultat est un DFA standard ou une instance de
        # la sous-classe (self.__class__) : on ne présuppose pas lequel.
        minimal_natif = dfa_avec_etats_redondants.minimiser()
        assert isinstance(minimal_natif, DFA)

        minimal = ExtendedDFA.depuis(minimal_natif)
        assert isinstance(minimal, ExtendedDFA)
        # Une méthode de mixin est de nouveau disponible.
        assert minimal.est_langage_infini() is True

    def test_preserve_le_langage(self, dfa_avec_etats_redondants):
        minimal = ExtendedDFA.depuis(dfa_avec_etats_redondants.minimiser())
        for mot in ("", "a", "aa", "aaa"):
            assert dfa_avec_etats_redondants.accepts_input(mot) == minimal.accepts_input(mot)

    def test_est_idempotent_sur_un_extended_dfa(self, dfa_impair_de_uns):
        assert ExtendedDFA.depuis(dfa_impair_de_uns) is dfa_impair_de_uns

    def test_reenveloppe_un_nfa_natif(self, nfa_simple):
        dfa_natif = nfa_simple.nfa_vers_dfa()
        assert not isinstance(dfa_natif, ExtendedDFA)
        dfa_enveloppe = ExtendedDFA.depuis(dfa_natif)
        assert isinstance(dfa_enveloppe, ExtendedDFA)
        for mot in ("", "a", "aa"):
            assert nfa_simple.accepts_input(mot) == dfa_enveloppe.accepts_input(mot)

    def test_est_idempotent_sur_un_extended_nfa(self, nfa_simple):
        assert ExtendedNFA.depuis(nfa_simple) is nfa_simple


# ----------------------------------------------------------------------
# Scénario bout-en-bout mélangeant plusieurs mixins
# ----------------------------------------------------------------------
class TestScenarioBoutEnBout:
    def test_pipeline_trim_puis_minimiser_puis_langage(self, dfa_avec_etats_inutiles):
        pipeline = ExtendedDFA.depuis(dfa_avec_etats_inutiles.trim().minimiser())
        assert isinstance(pipeline, ExtendedDFA)
        assert pipeline.est_langage_vide() is False
        assert pipeline.reconnait("a") is True
