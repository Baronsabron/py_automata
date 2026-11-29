"""Mixin de parcours de graphe pour les automates de ``automata-lib``.

Ce module fournit :class:`ParcoursMixin`, une classe destinée à être combinée
par héritage multiple avec les classes ``automata.fa.dfa.DFA`` ou
``automata.fa.nfa.NFA`` (ou toute autre classe possédant un attribut
``transitions`` et un attribut ``initial_state`` compatibles avec
``automata-lib``).

Le mixin ne modifie jamais les fichiers sources de ``automata-lib`` : il se
contente de lire les attributs publics ``transitions`` et ``initial_state``
exposés par ces classes.

Méthodes fournies (numérotation du cahier des charges) :
    1. :meth:`ParcoursMixin.dfs_iteratif`
    1. :meth:`ParcoursMixin.dfs_recursif`
    2. :meth:`ParcoursMixin.bfs`
    3. :meth:`ParcoursMixin.calculer_etats_accessibles`
    4. :meth:`ParcoursMixin.est_etat_accessible`
"""

from __future__ import annotations

from collections import deque
from typing import Any, Dict, List, Optional, Set

# Alias de type : un état d'automate est représenté par une chaîne de
# caractères dans automata-lib, mais on reste volontairement générique
# (``Any``) afin de rester compatible avec d'éventuelles variations.
EtatT = Any


class ParcoursMixin:
    """Mixin ajoutant les algorithmes de parcours de graphe à un automate.

    Ce mixin suppose que la classe avec laquelle il est combiné expose :

    - ``self.transitions`` : un ``dict`` associant à chaque état un
      ``dict`` ``{symbole: etat_cible}`` (cas DFA) ou
      ``{symbole: {etat_cible, ...}}`` (cas NFA, y compris la transition
      epsilon sous la clé ``""``).
    - ``self.initial_state`` : l'état initial de l'automate.
    - ``self.states`` : l'ensemble des états de l'automate (optionnel,
      utilisé uniquement pour la validation dans :meth:`est_etat_accessible`).

    Il fonctionne donc aussi bien avec ``automata.fa.dfa.DFA`` (transitions
    déterministes) qu'avec ``automata.fa.nfa.NFA`` (transitions
    non déterministes), sans dupliquer de logique spécifique à chaque type.
    """

    # Ces attributs sont déclarés ici uniquement pour aider les outils de
    # typage statique (mypy/pyright) ; ils sont réellement fournis par la
    # classe de base (DFA/NFA) issue de automata-lib.
    transitions: Dict[EtatT, Dict[str, Any]]
    initial_state: EtatT
    states: Set[EtatT]

    # ------------------------------------------------------------------
    # Utilitaire interne
    # ------------------------------------------------------------------
    def _successeurs(self, etat: EtatT) -> Set[EtatT]:
        """Calcule l'ensemble des états directement atteignables depuis ``etat``.

        Cette méthode privée uniformise la lecture du dictionnaire
        ``transitions``, que l'automate soit déterministe (une transition
        pointe vers un seul état) ou non déterministe (une transition
        pointe vers un ensemble d'états, y compris via les transitions
        epsilon ``""``).

        Args:
            etat: L'état dont on cherche les successeurs.

        Returns:
            Set[EtatT]: L'ensemble des états cibles, tous symboles confondus
            (y compris epsilon le cas échéant). Ensemble vide si l'état n'a
            aucune transition sortante ou n'existe pas dans ``transitions``.
        """
        successeurs: Set[EtatT] = set()
        transitions_etat = self.transitions.get(etat, {})
        for cible in transitions_etat.values():
            if isinstance(cible, (set, frozenset)):
                successeurs.update(cible)
            else:
                successeurs.add(cible)
        return successeurs

    # ------------------------------------------------------------------
    # 1. Parcours en profondeur DFS (itératif et récursif)
    # ------------------------------------------------------------------
    def dfs_iteratif(self, etat_depart: Optional[EtatT] = None) -> List[EtatT]:
        """Parcours en profondeur (DFS) itératif à l'aide d'une pile explicite.

        Args:
            etat_depart: État à partir duquel démarrer le parcours. Si
                ``None`` (valeur par défaut), le parcours démarre depuis
                ``self.initial_state``.

        Returns:
            List[EtatT]: La liste des états visités, dans l'ordre de leur
            découverte (l'état de départ est toujours le premier élément).

        Example:
            >>> dfa.dfs_iteratif()
            ['q0', 'q1', 'q2']
        """
        depart = self.initial_state if etat_depart is None else etat_depart
        visites: Set[EtatT] = set()
        ordre: List[EtatT] = []
        pile: List[EtatT] = [depart]

        while pile:
            etat = pile.pop()
            if etat in visites:
                continue
            visites.add(etat)
            ordre.append(etat)
            # On empile les successeurs non encore visités. L'ordre est
            # inversé (tri) afin d'obtenir un parcours déterministe et
            # reproductible d'un appel à l'autre.
            for successeur in sorted(self._successeurs(etat), key=str, reverse=True):
                if successeur not in visites:
                    pile.append(successeur)

        return ordre

    def dfs_recursif(self, etat_depart: Optional[EtatT] = None) -> List[EtatT]:
        """Parcours en profondeur (DFS) récursif.

        Args:
            etat_depart: État à partir duquel démarrer le parcours. Si
                ``None`` (valeur par défaut), le parcours démarre depuis
                ``self.initial_state``.

        Returns:
            List[EtatT]: La liste des états visités, dans l'ordre de leur
            découverte (l'état de départ est toujours le premier élément).

        Note:
            Pour un automate possédant un très grand nombre d'états, la
            version récursive peut atteindre la limite de récursion de
            Python (``sys.getrecursionlimit()``). Dans ce cas, préférer
            :meth:`dfs_iteratif`.

        Example:
            >>> dfa.dfs_recursif()
            ['q0', 'q1', 'q2']
        """
        depart = self.initial_state if etat_depart is None else etat_depart
        visites: Set[EtatT] = set()
        ordre: List[EtatT] = []
        self._dfs_recursif_aux(depart, visites, ordre)
        return ordre

    def _dfs_recursif_aux(
        self, etat: EtatT, visites: Set[EtatT], ordre: List[EtatT]
    ) -> None:
        """Fonction auxiliaire récursive utilisée par :meth:`dfs_recursif`.

        Args:
            etat: État actuellement visité.
            visites: Ensemble (muté en place) des états déjà visités.
            ordre: Liste (mutée en place) des états dans l'ordre de
                découverte.
        """
        if etat in visites:
            return
        visites.add(etat)
        ordre.append(etat)
        for successeur in sorted(self._successeurs(etat), key=str):
            if successeur not in visites:
                self._dfs_recursif_aux(successeur, visites, ordre)

    # ------------------------------------------------------------------
    # 2. Parcours en largeur BFS (exploration par niveaux à l'aide d'une file)
    # ------------------------------------------------------------------
    def bfs(self, etat_depart: Optional[EtatT] = None) -> List[EtatT]:
        """Parcours en largeur (BFS) à l'aide d'une file (``collections.deque``).

        Args:
            etat_depart: État à partir duquel démarrer le parcours. Si
                ``None`` (valeur par défaut), le parcours démarre depuis
                ``self.initial_state``.

        Returns:
            List[EtatT]: La liste des états visités, dans l'ordre croissant
            de leur distance (en nombre de transitions) par rapport à
            ``etat_depart``.

        Example:
            >>> dfa.bfs()
            ['q0', 'q1', 'q2']
        """
        depart = self.initial_state if etat_depart is None else etat_depart
        visites: Set[EtatT] = {depart}
        ordre: List[EtatT] = []
        file: deque = deque([depart])

        while file:
            etat = file.popleft()
            ordre.append(etat)
            for successeur in sorted(self._successeurs(etat), key=str):
                if successeur not in visites:
                    visites.add(successeur)
                    file.append(successeur)

        return ordre

    # ------------------------------------------------------------------
    # 3. Calcul des états accessibles (parcours DFS/BFS depuis l'état initial)
    # ------------------------------------------------------------------
    def calculer_etats_accessibles(
        self, etat_depart: Optional[EtatT] = None
    ) -> Set[EtatT]:
        """Calcule l'ensemble des états accessibles depuis un état donné.

        Un état est dit accessible s'il existe un chemin (une suite de
        transitions) permettant de l'atteindre depuis ``etat_depart``.
        L'implémentation s'appuie sur :meth:`bfs`, mais le résultat est
        identique à celui obtenu avec :meth:`dfs_iteratif` ou
        :meth:`dfs_recursif` (seul l'ordre de visite diffère).

        Args:
            etat_depart: État depuis lequel calculer l'accessibilité. Si
                ``None`` (valeur par défaut), utilise ``self.initial_state``.

        Returns:
            Set[EtatT]: L'ensemble des états accessibles, ``etat_depart``
            inclus.

        Example:
            >>> dfa.calculer_etats_accessibles()
            {'q0', 'q1', 'q2'}
        """
        return set(self.bfs(etat_depart))

    # ------------------------------------------------------------------
    # 4. Test si un état est accessible (appartenance à l'ensemble des
    #    états accessibles)
    # ------------------------------------------------------------------
    def est_etat_accessible(
        self, etat: EtatT, etat_depart: Optional[EtatT] = None
    ) -> bool:
        """Teste si un état donné est accessible depuis l'état initial.

        Args:
            etat: L'état dont on souhaite tester l'accessibilité.
            etat_depart: État depuis lequel l'accessibilité est évaluée. Si
                ``None`` (valeur par défaut), utilise ``self.initial_state``.

        Returns:
            bool: ``True`` si ``etat`` appartient à l'ensemble des états
            accessibles depuis ``etat_depart``, ``False`` sinon.

        Raises:
            ValueError: Si ``etat`` n'appartient pas à ``self.states``
                (lorsque cet attribut est disponible sur l'automate).

        Example:
            >>> dfa.est_etat_accessible('q1')
            True
            >>> dfa.est_etat_accessible('trap')
            False
        """
        etats_connus = getattr(self, "states", None)
        if etats_connus is not None and etat not in etats_connus:
            raise ValueError(
                f"L'état {etat!r} n'appartient pas à l'ensemble des états "
                "de l'automate (self.states)."
            )
        return etat in self.calculer_etats_accessibles(etat_depart)
