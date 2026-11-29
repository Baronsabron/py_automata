"""Tests unitaires pour ``automata_extensions.mixins.parcours.ParcoursMixin``.

Ces tests valident les méthodes de parcours (DFS itératif/récursif, BFS,
calcul et test d'accessibilité) sur un DFA basique construit avec
``automata-lib``, en y ajoutant un état volontairement non accessible
(``"trap"``) pour vérifier le comportement d'exclusion.
"""

from __future__ import annotations

import pytest
from automata.fa.dfa import DFA

from automata_extensions.mixins.parcours import ParcoursMixin


class DFAAvecParcours(ParcoursMixin, DFA):
    """DFA de automata-lib enrichi du mixin de parcours, pour les tests."""


@pytest.fixture
def dfa_basique() -> DFAAvecParcours:
    """DFA reconnaissant les mots binaires se terminant par un nombre
    impair de '1', enrichi d'un état "trap" volontairement inaccessible
    depuis l'état initial, afin de tester la notion d'accessibilité.

    Graphe des états accessibles depuis q0 :
        q0 --0--> q0   q0 --1--> q1
        q1 --0--> q0   q1 --1--> q2
        q2 --0--> q2   q2 --1--> q1

    L'état "trap" possède des transitions sortantes mais n'est référencé
    par aucune transition entrante depuis q0 : il est donc inaccessible.
    """
    return DFAAvecParcours(
        states={"q0", "q1", "q2", "trap"},
        input_symbols={"0", "1"},
        transitions={
            "q0": {"0": "q0", "1": "q1"},
            "q1": {"0": "q0", "1": "q2"},
            "q2": {"0": "q2", "1": "q1"},
            "trap": {"0": "trap", "1": "trap"},
        },
        initial_state="q0",
        final_states={"q1"},
    )


# ----------------------------------------------------------------------
# DFS itératif
# ----------------------------------------------------------------------
class TestDFSIteratif:
    def test_visite_tous_les_etats_accessibles(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif()
        assert set(resultat) == {"q0", "q1", "q2"}

    def test_commence_par_etat_initial(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif()
        assert resultat[0] == "q0"

    def test_pas_de_doublons(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif()
        assert len(resultat) == len(set(resultat))

    def test_etat_de_depart_personnalise(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif(etat_depart="q2")
        assert set(resultat) == {"q0", "q1", "q2"}
        assert resultat[0] == "q2"

    def test_etat_trap_absent_du_parcours_depuis_q0(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif()
        assert "trap" not in resultat

    def test_depuis_trap_ne_remonte_pas_vers_q0(self, dfa_basique):
        resultat = dfa_basique.dfs_iteratif(etat_depart="trap")
        assert set(resultat) == {"trap"}


# ----------------------------------------------------------------------
# DFS récursif
# ----------------------------------------------------------------------
class TestDFSRecursif:
    def test_visite_tous_les_etats_accessibles(self, dfa_basique):
        resultat = dfa_basique.dfs_recursif()
        assert set(resultat) == {"q0", "q1", "q2"}

    def test_commence_par_etat_initial(self, dfa_basique):
        resultat = dfa_basique.dfs_recursif()
        assert resultat[0] == "q0"

    def test_meme_ensemble_que_version_iterative(self, dfa_basique):
        resultat_iteratif = set(dfa_basique.dfs_iteratif())
        resultat_recursif = set(dfa_basique.dfs_recursif())
        assert resultat_iteratif == resultat_recursif

    def test_pas_de_doublons(self, dfa_basique):
        resultat = dfa_basique.dfs_recursif()
        assert len(resultat) == len(set(resultat))


# ----------------------------------------------------------------------
# BFS
# ----------------------------------------------------------------------
class TestBFS:
    def test_visite_tous_les_etats_accessibles(self, dfa_basique):
        resultat = dfa_basique.bfs()
        assert set(resultat) == {"q0", "q1", "q2"}

    def test_commence_par_etat_initial(self, dfa_basique):
        resultat = dfa_basique.bfs()
        assert resultat[0] == "q0"

    def test_ordre_par_niveaux(self, dfa_basique):
        # Depuis q0, q1 est à distance 1 (transition '1'), q2 est à
        # distance 2 (q0 -1-> q1 -1-> q2). q1 doit donc apparaître avant q2.
        resultat = dfa_basique.bfs()
        assert resultat.index("q1") < resultat.index("q2")

    def test_pas_de_doublons(self, dfa_basique):
        resultat = dfa_basique.bfs()
        assert len(resultat) == len(set(resultat))


# ----------------------------------------------------------------------
# Calcul des états accessibles
# ----------------------------------------------------------------------
class TestCalculerEtatsAccessibles:
    def test_exclut_l_etat_trap(self, dfa_basique):
        accessibles = dfa_basique.calculer_etats_accessibles()
        assert accessibles == {"q0", "q1", "q2"}
        assert "trap" not in accessibles

    def test_coherent_avec_dfs_et_bfs(self, dfa_basique):
        accessibles = dfa_basique.calculer_etats_accessibles()
        assert accessibles == set(dfa_basique.dfs_iteratif())
        assert accessibles == set(dfa_basique.dfs_recursif())
        assert accessibles == set(dfa_basique.bfs())

    def test_depuis_un_etat_different(self, dfa_basique):
        accessibles = dfa_basique.calculer_etats_accessibles(etat_depart="trap")
        assert accessibles == {"trap"}


# ----------------------------------------------------------------------
# Test d'accessibilité d'un état
# ----------------------------------------------------------------------
class TestEstEtatAccessible:
    def test_etat_initial_est_accessible(self, dfa_basique):
        assert dfa_basique.est_etat_accessible("q0") is True

    def test_etat_final_est_accessible(self, dfa_basique):
        assert dfa_basique.est_etat_accessible("q1") is True

    def test_etat_trap_non_accessible(self, dfa_basique):
        assert dfa_basique.est_etat_accessible("trap") is False

    def test_etat_inconnu_leve_value_error(self, dfa_basique):
        with pytest.raises(ValueError):
            dfa_basique.est_etat_accessible("etat_inexistant")

    def test_avec_etat_de_depart_personnalise(self, dfa_basique):
        # q1 possède une transition directe '0' -> q0, donc q0 est bien
        # accessible depuis q1. On vérifie ici l'usage du paramètre
        # `etat_depart` pour tester l'accessibilité relative à un état
        # autre que l'état initial de l'automate.
        assert dfa_basique.est_etat_accessible("q0", etat_depart="q1") is True

    def test_trap_non_accessible_depuis_q1(self, dfa_basique):
        assert dfa_basique.est_etat_accessible("trap", etat_depart="q1") is False
