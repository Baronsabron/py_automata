"""Assemblage final : ``ExtendedDFA`` et ``ExtendedNFA``.

Ce module combine, par héritage multiple, les classes de base de
``automata-lib`` (``automata.fa.dfa.DFA`` et ``automata.fa.nfa.NFA``) avec
tous les mixins de ``automata_extensions.mixins`` :

- :class:`~automata_extensions.mixins.parcours.ParcoursMixin`
- :class:`~automata_extensions.mixins.transformation.TransformationMixin`
- :class:`~automata_extensions.mixins.langage.LangageMixin`
- :class:`~automata_extensions.mixins.conversion.ConversionMixin`
- :class:`~automata_extensions.mixins.export.ExportMixin`

``automata/`` n'est jamais modifié : ``ExtendedDFA`` et ``ExtendedNFA`` sont
de véritables sous-classes de ``DFA`` et ``NFA`` (``isinstance(x, DFA)``
reste vrai), qui héritent en plus de toutes les méthodes des mixins.

Ordre des classes de base
--------------------------
Les mixins sont placés avant la classe de base (``DFA``/``NFA``) dans la
liste d'héritage, comme l'exige Python pour que leurs méthodes soient
trouvées avant celles, plus génériques, de la classe de base lors de la
résolution de méthode (MRO, *Method Resolution Order*). Aucun nom de
méthode **publique** n'est partagé entre deux mixins ; les rares noms
**privés** dupliqués entre :class:`TransformationMixin` et
:class:`LangageMixin` (``_etats_accessibles``, ``_etats_coaccessibles``,
``_restreindre_transitions``, ``_construire_automate``, etc. — dupliqués
volontairement pour que chaque mixin reste testable indépendamment, voir
leurs modules respectifs) sont donc résolus vers l'implémentation de
:class:`TransformationMixin` (le premier mixin de la liste à les définir) ;
comme les implémentations sont strictement équivalentes, cela n'a aucune
incidence sur le comportement.

Subtilité : automates renvoyés par les méthodes « wrapper »
-------------------------------------------------------------
Les méthodes qui construisent le résultat elles-mêmes via
``self._construire_automate(...)`` (``trim``, ``extraire_sous_automate``,
``completer``, ``plus_grand_prefixe_clos``) renvoient une instance de
``type(self)`` : appelées sur un ``ExtendedDFA``/``ExtendedNFA``, elles
renvoient donc bien un ``ExtendedDFA``/``ExtendedNFA``, avec tous les
mixins toujours disponibles.

En revanche, les méthodes qui délèguent à ``automata-lib`` nativement
(``complementer``, ``minimiser``, ``determiniser``, ``nfa_vers_dfa``,
``automate_de_brzozowski``, ``supprimer_epsilon``,
``vers_regex_par_elimination``, ``regex_vers_nfa``, ``inverser``) renvoient
un objet construit par ``automata-lib`` lui-même (et non par ce package) :
selon la méthode et la version de la bibliothèque, c'est un ``DFA``/``NFA``
*standard* (par exemple ``DFA.from_nfa``) ou une instance de la sous-classe
(par exemple ``minify``, qui utilise ``self.__class__``). Pour être sûr de
pouvoir enchaîner d'autres méthodes des mixins, utilisez dans tous les cas
:meth:`ExtendedDFA.depuis` / :meth:`ExtendedNFA.depuis` (sans effet si
l'objet est déjà du bon type) :

Example:
    >>> brut = ExtendedDFA(states=..., input_symbols=..., transitions=...,
    ...                    initial_state=..., final_states=...)
    >>> minimal = brut.minimiser()          # DFA natif (automata-lib)
    >>> minimal = ExtendedDFA.depuis(minimal)  # ré-enrichi des mixins
    >>> minimal.est_langage_infini()        # de nouveau disponible
    True
"""

from __future__ import annotations

from typing import Any, Dict

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

from automata_extensions.mixins.conversion import ConversionMixin
from automata_extensions.mixins.export import ExportMixin
from automata_extensions.mixins.langage import LangageMixin
from automata_extensions.mixins.parcours import ParcoursMixin
from automata_extensions.mixins.transformation import TransformationMixin

EtatT = Any


def _copier_transitions(transitions: Dict[EtatT, Dict[str, Any]]) -> Dict[EtatT, Dict[str, Any]]:
    """Copie un dictionnaire de transitions, en dupliquant les cibles de type ``set``.

    Fonctionne aussi bien pour des transitions de style DFA (cible = un
    seul état) que de style NFA (cible = un ensemble d'états).
    """
    return {
        etat: {
            symbole: (set(cible) if isinstance(cible, (set, frozenset)) else cible)
            for symbole, cible in regles.items()
        }
        for etat, regles in transitions.items()
    }


def _envelopper(cls, automate):
    """Construit une instance de ``cls`` à partir des données de ``automate``.

    Si ``automate`` est déjà une instance de ``cls`` (ou d'une sous-classe),
    il est renvoyé tel quel (aucune copie).
    """
    if isinstance(automate, cls):
        return automate
    kwargs: Dict[str, Any] = dict(
        states=set(automate.states),
        input_symbols=set(automate.input_symbols),
        transitions=_copier_transitions(automate.transitions),
        initial_state=automate.initial_state,
        final_states=set(automate.final_states),
    )
    if hasattr(automate, "allow_partial"):
        kwargs["allow_partial"] = automate.allow_partial
    return cls(**kwargs)


class ExtendedDFA(
    ParcoursMixin,
    TransformationMixin,
    LangageMixin,
    ConversionMixin,
    ExportMixin,
    DFA,
):
    """``DFA`` de ``automata-lib`` enrichi de toutes les extensions de ``automata_extensions``.

    S'utilise exactement comme un ``automata.fa.dfa.DFA`` standard (mêmes
    paramètres de construction, ``isinstance(x, DFA)`` reste vrai), avec en
    plus toutes les méthodes des cinq mixins du package.

    Example:
        >>> dfa = ExtendedDFA(
        ...     states={"q0", "q1"},
        ...     input_symbols={"0", "1"},
        ...     transitions={"q0": {"0": "q0", "1": "q1"}, "q1": {"0": "q0", "1": "q1"}},
        ...     initial_state="q0",
        ...     final_states={"q1"},
        ... )
        >>> dfa.reconnait("01")
        True
        >>> dfa.est_langage_infini()
        True
        >>> dfa_emonde = dfa.trim()
        >>> isinstance(dfa_emonde, ExtendedDFA)
        True
    """

    @classmethod
    def depuis(cls, automate: DFA) -> "ExtendedDFA":
        """Enrichit un ``DFA`` (standard ou déjà étendu) en ``ExtendedDFA``.

        Utile après l'appel d'une méthode qui délègue à ``automata-lib``
        nativement (``minimiser``, ``complementer``, ``automate_de_brzozowski``,
        ...) et renvoie donc un ``DFA`` standard, pour retrouver l'accès aux
        méthodes des mixins.

        Args:
            automate: Le DFA (``automata.fa.dfa.DFA`` ou sous-classe) à
                envelopper. S'il s'agit déjà d'une instance de
                ``ExtendedDFA``, il est renvoyé tel quel.

        Returns:
            ExtendedDFA: Un ``ExtendedDFA`` portant les mêmes états,
            transitions, état initial et états finaux que ``automate``.

        Example:
            >>> minimal = ExtendedDFA.depuis(dfa.minimiser())
        """
        return _envelopper(cls, automate)


class ExtendedNFA(
    ParcoursMixin,
    TransformationMixin,
    LangageMixin,
    ConversionMixin,
    ExportMixin,
    NFA,
):
    """``NFA`` de ``automata-lib`` enrichi de toutes les extensions de ``automata_extensions``.

    S'utilise exactement comme un ``automata.fa.nfa.NFA`` standard (mêmes
    paramètres de construction, ``isinstance(x, NFA)`` reste vrai), avec en
    plus toutes les méthodes des cinq mixins du package.

    Example:
        >>> nfa = ExtendedNFA(
        ...     states={"n0", "n1"},
        ...     input_symbols={"a"},
        ...     transitions={"n0": {"a": {"n0", "n1"}}, "n1": {}},
        ...     initial_state="n0",
        ...     final_states={"n1"},
        ... )
        >>> nfa.reconnait("a")
        True
        >>> dfa_equivalent = ExtendedDFA.depuis(nfa.nfa_vers_dfa())
    """

    @classmethod
    def depuis(cls, automate: NFA) -> "ExtendedNFA":
        """Enrichit un ``NFA`` (standard ou déjà étendu) en ``ExtendedNFA``.

        Voir :meth:`ExtendedDFA.depuis` pour le cas d'usage détaillé.

        Args:
            automate: Le NFA (``automata.fa.nfa.NFA`` ou sous-classe) à
                envelopper. S'il s'agit déjà d'une instance de
                ``ExtendedNFA``, il est renvoyé tel quel.

        Returns:
            ExtendedNFA: Un ``ExtendedNFA`` portant les mêmes états,
            transitions, état initial et états finaux que ``automate``.
        """
        return _envelopper(cls, automate)
