"""Mixin de tests et opérations sur les langages reconnus, pour ``automata-lib``.

Ce module fournit :class:`LangageMixin`, destiné à être combiné par
héritage multiple avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``.

Comme pour les autres mixins de ce package, ``automata/`` n'est jamais
modifié. Lorsqu'une fonctionnalité est déjà fournie nativement par
``automata-lib`` (``accepts_input``, ``read_input_stepwise``,
``issubset``), ce module se contente d'un wrapper.

Méthodes fournies (numérotation du cahier des charges) :
    13. :meth:`LangageMixin.est_langage_vide`
    14. :meth:`LangageMixin.est_langage_infini`
    15. :meth:`LangageMixin.reconnait`
    16. :meth:`LangageMixin.trace_execution`
    20. :meth:`LangageMixin.est_complet`
    23. :meth:`LangageMixin.produit_cartesien`
    24. :meth:`LangageMixin.est_inclus_dans`
    25. :meth:`LangageMixin.sont_langages_egaux`
    27. :meth:`LangageMixin.est_prefixe_clos`
    28. :meth:`LangageMixin.plus_grand_prefixe_clos`
"""

from __future__ import annotations

import inspect
from collections import deque
from typing import Any, Callable, Dict, List, Set

from automata.fa.dfa import DFA

EtatT = Any


class LangageMixin:
    """Mixin ajoutant des tests et opérations sur le langage reconnu par un automate.

    Comme :class:`~automata_extensions.mixins.transformation.TransformationMixin`,
    ce mixin duplique volontairement quelques petits utilitaires de
    parcours de graphe (accessibilité, coaccessibilité) afin de rester
    testable et utilisable de façon autonome.
    """

    transitions: Dict[EtatT, Dict[str, Any]]
    initial_state: EtatT
    states: Set[EtatT]
    input_symbols: Set[str]
    final_states: Set[EtatT]

    # ------------------------------------------------------------------
    # Utilitaires internes
    # ------------------------------------------------------------------
    def _etats_suivants(self, etat: EtatT) -> Set[EtatT]:
        """Renvoie l'ensemble des états directement atteignables depuis ``etat``."""
        suivants: Set[EtatT] = set()
        for cible in self.transitions.get(etat, {}).values():
            if isinstance(cible, (set, frozenset)):
                suivants.update(cible)
            else:
                suivants.add(cible)
        return suivants

    def _etats_precedents_map(self) -> Dict[EtatT, Set[EtatT]]:
        """Construit le dictionnaire des prédécesseurs de chaque état."""
        precedents: Dict[EtatT, Set[EtatT]] = {etat: set() for etat in self.states}
        for etat in self.states:
            for suivant in self._etats_suivants(etat):
                precedents.setdefault(suivant, set()).add(etat)
        return precedents

    def _etats_accessibles(self) -> Set[EtatT]:
        """Calcule (BFS) l'ensemble des états accessibles depuis ``initial_state``."""
        visites: Set[EtatT] = {self.initial_state}
        file: deque = deque([self.initial_state])
        while file:
            etat = file.popleft()
            for suivant in self._etats_suivants(etat):
                if suivant not in visites:
                    visites.add(suivant)
                    file.append(suivant)
        return visites

    def _etats_coaccessibles(self) -> Set[EtatT]:
        """Calcule l'ensemble des états coaccessibles (peuvent atteindre un état final)."""
        precedents = self._etats_precedents_map()
        visites: Set[EtatT] = set(self.final_states)
        file: deque = deque(self.final_states)
        while file:
            etat = file.popleft()
            for pred in precedents.get(etat, set()):
                if pred not in visites:
                    visites.add(pred)
                    file.append(pred)
        return visites

    def _restreindre_transitions(
        self, etats_conserves: Set[EtatT]
    ) -> Dict[EtatT, Dict[str, Any]]:
        """Restreint ``self.transitions`` à un sous-ensemble d'états."""
        nouvelles: Dict[EtatT, Dict[str, Any]] = {}
        for etat in etats_conserves:
            transitions_etat = self.transitions.get(etat, {})
            nouvelles_etat: Dict[str, Any] = {}
            for symbole, cible in transitions_etat.items():
                if isinstance(cible, (set, frozenset)):
                    filtree = {c for c in cible if c in etats_conserves}
                    if filtree:
                        nouvelles_etat[symbole] = filtree
                elif cible in etats_conserves:
                    nouvelles_etat[symbole] = cible
            nouvelles[etat] = nouvelles_etat
        return nouvelles

    def _construire_automate(self, **champs: Any):
        """Construit une nouvelle instance de ``type(self)`` à partir de ``champs``.

        Ne transmet au constructeur que les paramètres qu'il accepte
        réellement (``allow_partial`` n'existe par exemple que pour
        ``DFA``).
        """
        parametres_acceptes = inspect.signature(type(self).__init__).parameters
        kwargs = {cle: val for cle, val in champs.items() if cle in parametres_acceptes}
        return type(self)(**kwargs)

    def _contient_cycle(self, sous_ensemble: Set[EtatT]) -> bool:
        """Détecte un cycle dans le sous-graphe induit par ``sous_ensemble``.

        Utilise un parcours en profondeur avec une pile d'appel logique
        (``en_cours``) : un cycle est détecté dès qu'on retombe sur un
        état déjà présent dans la pile d'appel courante.
        """
        visites: Set[EtatT] = set()
        en_cours: Set[EtatT] = set()

        def visiter(etat: EtatT) -> bool:
            en_cours.add(etat)
            visites.add(etat)
            for suivant in self._etats_suivants(etat):
                if suivant not in sous_ensemble:
                    continue
                if suivant in en_cours:
                    return True
                if suivant not in visites and visiter(suivant):
                    return True
            en_cours.discard(etat)
            return False

        return any(visiter(etat) for etat in sous_ensemble if etat not in visites)

    # ------------------------------------------------------------------
    # 13. Décision pour le problème du langage vide
    # ------------------------------------------------------------------
    def est_langage_vide(self) -> bool:
        """Teste si le langage reconnu par l'automate est vide.

        Algorithme : le langage est vide si et seulement si aucun état
        accessible depuis l'état initial n'est un état final.

        Returns:
            bool: ``True`` si le langage est vide, ``False`` sinon.

        Example:
            >>> automate.est_langage_vide()
            False
        """
        accessibles = self._etats_accessibles()
        return not any(etat in self.final_states for etat in accessibles)

    # ------------------------------------------------------------------
    # 14. Décision pour le problème du langage infini
    # ------------------------------------------------------------------
    def est_langage_infini(self) -> bool:
        """Teste si le langage reconnu par l'automate est infini.

        Algorithme : le langage est infini si et seulement s'il existe un
        cycle dans le sous-graphe induit par les états utiles (à la fois
        accessibles et coaccessibles).

        Returns:
            bool: ``True`` si le langage est infini, ``False`` s'il est
            fini (y compris vide).

        Example:
            >>> automate.est_langage_infini()
            True
        """
        utiles = self._etats_accessibles() & self._etats_coaccessibles()
        return self._contient_cycle(utiles)

    # ------------------------------------------------------------------
    # 15. Reconnaissance d'un mot
    # ------------------------------------------------------------------
    def reconnait(self, mot: str) -> bool:
        """Teste si l'automate reconnaît (accepte) un mot donné.

        Simple wrapper autour de ``accepts_input()``, natif dans
        ``automata-lib``.

        Args:
            mot: Le mot à tester, sur l'alphabet ``self.input_symbols``.

        Returns:
            bool: ``True`` si ``mot`` est accepté, ``False`` sinon.

        Example:
            >>> automate.reconnait("0110")
            True
        """
        return self.accepts_input(mot)

    # ------------------------------------------------------------------
    # 16. Trace d'exécution d'un mot
    # ------------------------------------------------------------------
    def trace_execution(self, mot: str) -> List[Any]:
        """Calcule la trace d'exécution de l'automate sur un mot.

        Simple wrapper autour de ``read_input_stepwise()``, natif dans
        ``automata-lib``, qui yield successivement chaque état (DFA) ou
        ensemble d'états (NFA) parcouru.

        Args:
            mot: Le mot dont on souhaite la trace d'exécution.

        Returns:
            List[Any]: La liste des états (ou ensembles d'états pour un
            NFA) successivement atteints, de l'état initial (inclus)
            jusqu'à l'état final atteint après lecture complète de
            ``mot``.

        Raises:
            Exception: ``automata-lib`` lève une
                ``automata.exceptions.RejectionException`` si ``mot`` est
                rejeté ; cette exception n'est pas interceptée ici afin de
                laisser l'appelant décider comment la gérer.

        Example:
            >>> automate.trace_execution("01")
            ['q0', 'q0', 'q1']
        """
        return list(self.read_input_stepwise(mot))

    # ------------------------------------------------------------------
    # 20. Test si un automate est complet
    # ------------------------------------------------------------------
    def est_complet(self) -> bool:
        """Teste si l'automate est complet.

        Un automate est complet si chaque état possède, pour chaque
        symbole de ``self.input_symbols``, au moins une transition
        sortante.

        Returns:
            bool: ``True`` si l'automate est complet, ``False`` sinon.

        Example:
            >>> automate.est_complet()
            True
        """
        for etat in self.states:
            transitions_etat = self.transitions.get(etat, {})
            for symbole in self.input_symbols:
                valeur = transitions_etat.get(symbole)
                if valeur is None:
                    return False
                if isinstance(valeur, (set, frozenset)) and len(valeur) == 0:
                    return False
        return True

    # ------------------------------------------------------------------
    # 23. Produit cartésien de deux automates
    # ------------------------------------------------------------------
    def produit_cartesien(
        self,
        autre: DFA,
        predicat_acceptation: Callable[[EtatT, EtatT], bool],
    ) -> DFA:
        """Construit le produit cartésien de deux DFA, limité aux couples accessibles.

        La construction est paresseuse : seuls les couples d'états
        atteignables depuis ``(self.initial_state, autre.initial_state)``
        sont explorés (parcours en largeur), au lieu de générer d'emblée
        le produit cartésien complet ``self.states × autre.states``.

        Args:
            autre: Le second DFA, qui doit partager le même alphabet que
                ``self``.
            predicat_acceptation: Fonction ``(etat_self, etat_autre) ->
                bool`` déterminant si un couple d'états doit être
                accepteur dans l'automate produit. Par exemple,
                ``lambda e1, e2: e1 in self.final_states and e2 in
                autre.final_states`` pour construire l'intersection.

        Returns:
            DFA: Un DFA standard de ``automata-lib`` (les états sont des
            chaînes de caractères de la forme ``"(e1,e2)"``) reconnaissant
            le langage défini par ``predicat_acceptation``.

        Raises:
            TypeError: Si ``self`` ou ``autre`` n'est pas un ``DFA``.
            ValueError: Si les deux DFA n'ont pas le même alphabet.

        Example:
            >>> intersection = dfa1.produit_cartesien(
            ...     dfa2,
            ...     lambda e1, e2: e1 in dfa1.final_states and e2 in dfa2.final_states,
            ... )
        """
        if not (isinstance(self, DFA) and isinstance(autre, DFA)):
            raise TypeError("Le produit cartésien (tel qu'implémenté ici) nécessite deux DFA.")
        if set(self.input_symbols) != set(autre.input_symbols):
            raise ValueError("Les deux DFA doivent partager le même alphabet.")

        depart = (self.initial_state, autre.initial_state)
        etats: Set[Any] = {depart}
        transitions: Dict[Any, Dict[str, Any]] = {}
        file: deque = deque([depart])

        while file:
            e1, e2 = file.popleft()
            transitions[(e1, e2)] = {}
            for symbole in self.input_symbols:
                cible1 = self.transitions.get(e1, {}).get(symbole)
                cible2 = autre.transitions.get(e2, {}).get(symbole)
                if cible1 is None or cible2 is None:
                    # Automate partiel : absence de transition == rejet implicite.
                    continue
                couple_cible = (cible1, cible2)
                transitions[(e1, e2)][symbole] = couple_cible
                if couple_cible not in etats:
                    etats.add(couple_cible)
                    file.append(couple_cible)

        finaux = {couple for couple in etats if predicat_acceptation(couple[0], couple[1])}

        # automata-lib attend des noms d'état de type `str` : on renomme
        # les couples en conséquence.
        renommage = {couple: f"({couple[0]},{couple[1]})" for couple in etats}
        transitions_renommees = {
            renommage[couple]: {
                symbole: renommage[cible] for symbole, cible in trans.items()
            }
            for couple, trans in transitions.items()
        }

        return DFA(
            states=set(renommage.values()),
            input_symbols=set(self.input_symbols),
            transitions=transitions_renommees,
            initial_state=renommage[depart],
            final_states={renommage[c] for c in finaux},
            allow_partial=True,
        )

    # ------------------------------------------------------------------
    # 24. Inclusion de langages (L1 ⊆ L2)
    # ------------------------------------------------------------------
    def est_inclus_dans(self, autre: DFA) -> bool:
        """Teste si le langage de ``self`` est inclus dans celui de ``autre``.

        Simple wrapper autour de ``DFA.issubset()``, natif dans
        ``automata-lib``, qui teste en interne le vide de
        ``L(self) ∩ complement(L(autre))``.

        Args:
            autre: Le second DFA (L2), sur le même alphabet que ``self``.

        Returns:
            bool: ``True`` si ``L(self) ⊆ L(autre)``, ``False`` sinon.

        Raises:
            TypeError: Si ``self`` ou ``autre`` n'est pas un ``DFA``.

        Example:
            >>> dfa1.est_inclus_dans(dfa2)
            True
        """
        if not (isinstance(self, DFA) and isinstance(autre, DFA)):
            raise TypeError("Le test d'inclusion (tel qu'implémenté ici) nécessite deux DFA.")
        return self.issubset(autre)

    # ------------------------------------------------------------------
    # 25. Égalité de langages (double test d'inclusion)
    # ------------------------------------------------------------------
    def sont_langages_egaux(self, autre: DFA) -> bool:
        """Teste l'égalité de deux langages par double test d'inclusion.

        Args:
            autre: Le second DFA, sur le même alphabet que ``self``.

        Returns:
            bool: ``True`` si ``L(self) == L(autre)``
            (``L(self) ⊆ L(autre)`` et ``L(autre) ⊆ L(self)``),
            ``False`` sinon.

        Example:
            >>> dfa1.sont_langages_egaux(dfa2)
            False
        """
        return self.est_inclus_dans(autre) and autre.est_inclus_dans(self)

    # ------------------------------------------------------------------
    # 27. Test si un langage est préfixe clos
    # ------------------------------------------------------------------
    def est_prefixe_clos(self) -> bool:
        """Teste si le langage reconnu est clos par préfixe.

        Algorithme : le langage est préfixe-clos si et seulement si tous
        les états utiles (accessibles et coaccessibles) de l'automate
        émondé sont des états finaux.

        Returns:
            bool: ``True`` si le langage est clos par préfixe, ``False``
            sinon.

        Example:
            >>> automate.est_prefixe_clos()
            False
        """
        utiles = self._etats_accessibles() & self._etats_coaccessibles()
        return all(etat in self.final_states for etat in utiles)

    # ------------------------------------------------------------------
    # 28. Plus grand sous-langage préfixe clos
    # ------------------------------------------------------------------
    def plus_grand_prefixe_clos(self):
        """Construit le plus grand sous-langage préfixe-clos contenu dans ``L(self)``.

        Construction : on émonde l'automate (ne conserver que les états
        utiles) puis on marque tous les états conservés comme finaux. Les
        transitions quittant la partie utile — qui « violeraient » la
        clôture par préfixe — sont de fait supprimées par l'émondage.

        Returns:
            Une nouvelle instance de ``type(self)`` reconnaissant le plus
            grand sous-langage de ``L(self)`` qui soit clos par préfixe.

        Example:
            >>> # Si l'automate ne reconnaît que le mot "ab" :
            >>> plus_grand = automate.plus_grand_prefixe_clos()
            >>> plus_grand.reconnait("")   # doctest: +SKIP
            True
            >>> plus_grand.reconnait("a")  # doctest: +SKIP
            True
            >>> plus_grand.reconnait("ab") # doctest: +SKIP
            True
        """
        utiles = self._etats_accessibles() & self._etats_coaccessibles()
        etats_conserves = utiles | {self.initial_state}
        return self._construire_automate(
            states=set(etats_conserves),
            input_symbols=set(self.input_symbols),
            transitions=self._restreindre_transitions(etats_conserves),
            initial_state=self.initial_state,
            final_states=set(etats_conserves),
            allow_partial=True,
        )
