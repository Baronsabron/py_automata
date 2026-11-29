"""Mixin de transformations d'automates pour ``automata-lib``.

Ce module fournit :class:`TransformationMixin`, destiné à être combiné par
héritage multiple avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``.

Conformément à la consigne du projet, ``automata/`` n'est jamais modifié :
ce mixin lit les attributs publics des classes de base (``states``,
``input_symbols``, ``transitions``, ``initial_state``, ``final_states``) et,
lorsque ``automata-lib`` propose déjà la fonctionnalité nativement
(``minify``, ``complement``, ``DFA.from_nfa``, ``NFA.eliminate_lambda``),
se contente d'un simple appel enrobé (wrapper).

Méthodes fournies (numérotation du cahier des charges) :
    8.  :meth:`TransformationMixin.trim`
    9.  :meth:`TransformationMixin.est_emonde`
    19. :meth:`TransformationMixin.extraire_sous_automate`
    21. :meth:`TransformationMixin.completer`
    22. :meth:`TransformationMixin.complementer`
    32. :meth:`TransformationMixin.minimiser`
    35. :meth:`TransformationMixin.determiniser`
    36. :meth:`TransformationMixin.inverser`
    37. :meth:`TransformationMixin.supprimer_epsilon`
"""

from __future__ import annotations

import inspect
from collections import deque
from typing import Any, Dict, Set

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

EtatT = Any


class TransformationMixin:
    """Mixin ajoutant des transformations structurelles à un automate.

    Ce mixin est conçu pour être combiné (héritage multiple) avec
    ``automata.fa.dfa.DFA`` ou ``automata.fa.nfa.NFA``. Il suppose la
    présence des attributs standards de ``automata-lib`` : ``states``,
    ``input_symbols``, ``transitions``, ``initial_state``, ``final_states``.

    Les méthodes qui n'ont de sens que pour un DFA (:meth:`completer`,
    :meth:`complementer`, :meth:`minimiser`) lèvent un ``TypeError`` si
    appelées sur un NFA, et inversement pour :meth:`determiniser` et
    :meth:`supprimer_epsilon` qui n'ont de sens que pour un NFA.
    """

    transitions: Dict[EtatT, Dict[str, Any]]
    initial_state: EtatT
    states: Set[EtatT]
    input_symbols: Set[str]
    final_states: Set[EtatT]

    # ------------------------------------------------------------------
    # Utilitaires internes de parcours de graphe (volontairement
    # dupliqués depuis ParcoursMixin pour que ce module reste testable et
    # utilisable indépendamment).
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
        """Construit le dictionnaire des prédécesseurs de chaque état (automate renversé)."""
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
        """Calcule (BFS sur l'automate renversé) l'ensemble des états coaccessibles."""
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
        """Restreint ``self.transitions`` à un sous-ensemble d'états.

        Les transitions dont la cible (ou, pour un NFA, certaines cibles)
        sortent de ``etats_conserves`` sont supprimées.
        """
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
        réellement (par exemple ``allow_partial`` n'existe que pour
        ``DFA``, pas pour ``NFA``), afin que ce mixin reste utilisable de
        façon générique avec les deux types d'automates.

        Args:
            **champs: Valeurs candidates pour les paramètres du
                constructeur (``states``, ``input_symbols``,
                ``transitions``, ``initial_state``, ``final_states``,
                ``allow_partial``, ...).

        Returns:
            Une nouvelle instance de ``type(self)``, validée par
            ``automata-lib`` lors de sa construction.
        """
        parametres_acceptes = inspect.signature(type(self).__init__).parameters
        kwargs = {cle: val for cle, val in champs.items() if cle in parametres_acceptes}
        return type(self)(**kwargs)

    # ------------------------------------------------------------------
    # 8. Trim (émondage) d'un automate
    # ------------------------------------------------------------------
    def trim(self):
        """Émonde l'automate : supprime tous les états non utiles.

        Un état est utile s'il est à la fois accessible depuis l'état
        initial et coaccessible (capable d'atteindre un état final).
        L'état initial est toujours conservé, même s'il n'est pas
        coaccessible (auquel cas l'automate résultant reconnaît le
        langage vide).

        Returns:
            Une nouvelle instance de ``type(self)`` ne contenant que les
            états utiles (et l'état initial).

        Example:
            >>> automate_emonde = automate.trim()
            >>> automate_emonde.est_emonde()
            True
        """
        utiles = self._etats_accessibles() & self._etats_coaccessibles()
        etats_conserves = utiles | {self.initial_state}
        return self._construire_automate(
            states=set(etats_conserves),
            input_symbols=set(self.input_symbols),
            transitions=self._restreindre_transitions(etats_conserves),
            initial_state=self.initial_state,
            final_states=set(self.final_states) & etats_conserves,
            allow_partial=True,
        )

    # ------------------------------------------------------------------
    # 9. Test si un automate est émondé
    # ------------------------------------------------------------------
    def est_emonde(self) -> bool:
        """Teste si l'automate est déjà émondé (tous les états sont utiles).

        Returns:
            bool: ``True`` si chaque état de ``self.states`` est à la
            fois accessible et coaccessible, ``False`` sinon.
        """
        utiles = self._etats_accessibles() & self._etats_coaccessibles()
        return set(self.states) == utiles

    # ------------------------------------------------------------------
    # 19. Extraction d'un sous-automate induit
    # ------------------------------------------------------------------
    def extraire_sous_automate(self, etats: Set[EtatT]):
        """Extrait le sous-automate induit par un sous-ensemble d'états.

        Args:
            etats: Sous-ensemble de ``self.states`` sur lequel restreindre
                l'automate. Doit contenir ``self.initial_state``.

        Returns:
            Une nouvelle instance de ``type(self)`` dont les états sont
            exactement ``etats``, les transitions restreintes à ce
            sous-ensemble, et les états finaux égaux à
            ``self.final_states & etats``.

        Raises:
            ValueError: Si ``etats`` n'est pas inclus dans
                ``self.states``, ou si ``self.initial_state`` n'appartient
                pas à ``etats``.

        Example:
            >>> sous_automate = automate.extraire_sous_automate({'q0', 'q1'})
        """
        etats = set(etats)
        if not etats.issubset(self.states):
            raise ValueError(
                "Le sous-ensemble d'états doit être inclus dans self.states."
            )
        if self.initial_state not in etats:
            raise ValueError(
                "L'état initial doit appartenir au sous-ensemble d'états "
                "pour obtenir un automate valide."
            )
        return self._construire_automate(
            states=etats,
            input_symbols=set(self.input_symbols),
            transitions=self._restreindre_transitions(etats),
            initial_state=self.initial_state,
            final_states=set(self.final_states) & etats,
            allow_partial=True,
        )

    # ------------------------------------------------------------------
    # 21. Complétion (ajout d'un état puits et des transitions manquantes)
    # ------------------------------------------------------------------
    def completer(self, nom_etat_puits: str = "puits"):
        """Complète un DFA en ajoutant un état puits pour les transitions manquantes.

        N'a de sens que pour un DFA : un NFA n'a pas besoin d'être complet
        au sens classique (l'absence de transition équivaut simplement à
        un rejet).

        Args:
            nom_etat_puits: Nom souhaité pour l'état puits ajouté. Si ce
                nom est déjà utilisé par un état existant, un suffixe
                ``"_"`` lui est ajouté jusqu'à obtenir un nom libre.

        Returns:
            Une nouvelle instance de ``type(self)``, complète (chaque état
            possède une transition pour chaque symbole de
            ``self.input_symbols``). Si l'automate était déjà complet,
            une copie logiquement équivalente est renvoyée (sans état
            puits superflu).

        Raises:
            TypeError: Si ``self`` n'est pas un ``DFA``.

        Example:
            >>> dfa_complet = dfa_partiel.completer()
            >>> dfa_complet.est_complet()
            True
        """
        if not isinstance(self, DFA):
            raise TypeError("La complétion (au sens classique) ne s'applique qu'aux DFA.")

        incomplet = any(
            symbole not in self.transitions.get(etat, {})
            for etat in self.states
            for symbole in self.input_symbols
        )
        if not incomplet:
            return self._construire_automate(
                states=set(self.states),
                input_symbols=set(self.input_symbols),
                transitions={e: dict(self.transitions.get(e, {})) for e in self.states},
                initial_state=self.initial_state,
                final_states=set(self.final_states),
                allow_partial=False,
            )

        puits = nom_etat_puits
        while puits in self.states:
            puits = f"{puits}_"

        nouvelles_transitions: Dict[EtatT, Dict[str, Any]] = {
            etat: dict(self.transitions.get(etat, {})) for etat in self.states
        }
        for etat in self.states:
            for symbole in self.input_symbols:
                nouvelles_transitions[etat].setdefault(symbole, puits)
        nouvelles_transitions[puits] = {symbole: puits for symbole in self.input_symbols}

        return self._construire_automate(
            states=set(self.states) | {puits},
            input_symbols=set(self.input_symbols),
            transitions=nouvelles_transitions,
            initial_state=self.initial_state,
            final_states=set(self.final_states),
            allow_partial=False,
        )

    # ------------------------------------------------------------------
    # 22. Complément (compléter puis échanger états accepteurs/non accepteurs)
    # ------------------------------------------------------------------
    def complementer(self):
        """Calcule le complément du DFA.

        Simple wrapper : ``automata-lib`` fournit déjà nativement
        ``DFA.complement()`` (équivalent à l'opérateur ``~``), qui
        complète implicitement l'automate avant d'échanger les états
        accepteurs et non accepteurs.

        Returns:
            DFA: Un DFA acceptant un mot si et seulement si ``self`` ne
            l'accepte pas.

        Raises:
            TypeError: Si ``self`` n'est pas un ``DFA``.

        Example:
            >>> dfa_complement = dfa.complementer()
        """
        if not isinstance(self, DFA):
            raise TypeError("Le complément (au sens classique) ne s'applique qu'aux DFA.")
        return self.complement()

    # ------------------------------------------------------------------
    # 32. Minimisation (fusion des états équivalents)
    # ------------------------------------------------------------------
    def minimiser(self, conserver_noms: bool = False):
        """Minimise le DFA (fusion des états équivalents au sens de Myhill-Nerode).

        Simple wrapper autour de ``DFA.minify()``, natif dans
        ``automata-lib``.

        Args:
            conserver_noms: Si ``True``, les noms des états d'origine sont
                conservés dans la mesure du possible (correspond au
                paramètre ``retain_names`` de ``DFA.minify``).

        Returns:
            DFA: Le DFA minimal reconnaissant le même langage.

        Raises:
            TypeError: Si ``self`` n'est pas un ``DFA``.

        Example:
            >>> dfa_minimal = dfa.minimiser()
        """
        if not isinstance(self, DFA):
            raise TypeError("La minimisation (Myhill-Nerode) ne s'applique qu'aux DFA.")
        return self.minify(retain_names=conserver_noms)

    # ------------------------------------------------------------------
    # 35. Déterminisation (construction des sous-ensembles)
    # ------------------------------------------------------------------
    def determiniser(self) -> DFA:
        """Détermine un NFA par la construction des sous-ensembles.

        Simple wrapper autour de ``DFA.from_nfa()``, natif dans
        ``automata-lib``.

        Returns:
            DFA: Un DFA standard (``automata.fa.dfa.DFA``, non enrichi des
            mixins) équivalent à ``self``. Combinez-le à nouveau avec vos
            classes étendues si besoin (ex. ``ExtendedDFA(**vars(resultat))``
            selon votre implémentation de ``classes.py``).

        Raises:
            TypeError: Si ``self`` n'est pas un ``NFA``.

        Example:
            >>> dfa_equivalent = nfa.determiniser()
        """
        if not isinstance(self, NFA):
            raise TypeError("La déterminisation part d'un NFA.")
        return DFA.from_nfa(self)

    # ------------------------------------------------------------------
    # 36. Reverse (inversion des transitions et échange initial/finaux)
    # ------------------------------------------------------------------
    def inverser(self) -> NFA:
        """Construit l'automate miroir (reverse) de ``self``.

        Le langage reconnu par l'automate résultant est l'ensemble des
        miroirs (renversements) des mots du langage de ``self``.

        Construction : toutes les transitions sont inversées ; un nouvel
        état initial est ajouté, relié par une transition epsilon (``""``)
        à chacun des anciens états finaux ; l'ancien état initial devient
        le seul état final. Le résultat est en général non déterministe
        (même si ``self`` est un DFA), c'est pourquoi il est toujours
        renvoyé comme un ``NFA`` standard de ``automata-lib``.

        Returns:
            NFA: L'automate miroir de ``self``.

        Example:
            >>> miroir = dfa.inverser()
            >>> miroir.accepts_input("ba")  # si dfa accepte "ab"
            True
        """
        nouvel_initial = "_reverse_init"
        while nouvel_initial in self.states:
            nouvel_initial = f"{nouvel_initial}_"

        nouvelles_transitions: Dict[EtatT, Dict[str, Set[EtatT]]] = {
            etat: {} for etat in self.states
        }
        nouvelles_transitions[nouvel_initial] = {"": set(self.final_states)}

        for etat in self.states:
            for symbole, cible in self.transitions.get(etat, {}).items():
                cibles = cible if isinstance(cible, (set, frozenset)) else {cible}
                for c in cibles:
                    nouvelles_transitions.setdefault(c, {}).setdefault(symbole, set()).add(
                        etat
                    )

        return NFA(
            states=set(self.states) | {nouvel_initial},
            input_symbols=set(self.input_symbols),
            transitions=nouvelles_transitions,
            initial_state=nouvel_initial,
            final_states={self.initial_state},
        )

    # ------------------------------------------------------------------
    # 37. Suppression des transitions epsilon
    # ------------------------------------------------------------------
    def supprimer_epsilon(self) -> NFA:
        """Supprime les transitions epsilon d'un NFA.

        Simple wrapper autour de ``NFA.eliminate_lambda()``, natif dans
        ``automata-lib``, qui propage les transitions via les
        epsilon-fermetures.

        Returns:
            NFA: Un NFA équivalent, sans transition epsilon.

        Raises:
            TypeError: Si ``self`` n'est pas un ``NFA``.

        Example:
            >>> nfa_sans_epsilon = nfa.supprimer_epsilon()
        """
        if not isinstance(self, NFA):
            raise TypeError("Seul un NFA peut posséder des transitions epsilon.")
        return self.eliminate_lambda()
