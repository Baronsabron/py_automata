"""Mixin de conversions pour ``automata-lib`` : expressions régulières,
automate de Brzozowski, et grammaires régulières.

Ce module fournit :class:`ConversionMixin`, destiné à être combiné par
héritage multiple avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``,
ainsi que des utilitaires indépendants (:class:`Regex` et ses sous-classes,
:func:`derivee`, :func:`est_annulable`, :func:`vers_texte`) pour manipuler
des expressions régulières sous forme d'arbre syntaxique, indépendamment de
tout automate.

Méthodes/fonctions fournies (numérotation du cahier des charges) :
    49. :func:`derivee` / :func:`est_annulable` (dérivées de Brzozowski)
    50. :meth:`ConversionMixin.automate_de_brzozowski`
    51. :meth:`ConversionMixin.regex_vers_nfa`
    52. :meth:`ConversionMixin.nfa_vers_dfa`
    53. :meth:`ConversionMixin.vers_regex_par_elimination`
    54. :meth:`ConversionMixin.vers_regex_par_equations`
    55. :meth:`ConversionMixin.automate_vers_grammaire` /
        :meth:`ConversionMixin.grammaire_vers_automate`
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, List, Optional, Set, Tuple

from automata.fa.dfa import DFA
from automata.fa.nfa import NFA

EtatT = Any


# ======================================================================
# 49. Dérivées de Brzozowski (calcul récursif des dérivées d'expressions
#     rationnelles)
# ======================================================================
#
# Ces classes et fonctions sont volontairement indépendantes de tout
# automate : elles manipulent des expressions régulières sous forme
# d'arbre syntaxique abstrait (AST), construit à la main (aucune
# dépendance à un éventuel module de parsing de automata-lib).

class Regex:
    """Classe de base (abstraite) pour représenter une expression régulière."""


@dataclass(frozen=True)
class Vide(Regex):
    """Le langage vide : ∅."""


@dataclass(frozen=True)
class Epsilon(Regex):
    """Le mot vide : ε."""


@dataclass(frozen=True)
class Symbole(Regex):
    """Un symbole terminal unique de l'alphabet."""

    valeur: str


@dataclass(frozen=True)
class Union(Regex):
    """Union (alternative) de deux expressions régulières : r1 + r2."""

    gauche: Regex
    droite: Regex


@dataclass(frozen=True)
class Concat(Regex):
    """Concaténation de deux expressions régulières : r1 · r2."""

    gauche: Regex
    droite: Regex


@dataclass(frozen=True)
class Etoile(Regex):
    """Étoile de Kleene d'une expression régulière : r*."""

    sous_expression: Regex


def est_annulable(expression: Regex) -> bool:
    """Teste si une expression régulière engendre le mot vide (ε ∈ L(r)).

    Args:
        expression: L'expression régulière à tester.

    Returns:
        bool: ``True`` si ``expression`` peut se réduire au mot vide.

    Raises:
        TypeError: Si ``expression`` n'est pas une instance connue de
            :class:`Regex`.
    """
    if isinstance(expression, (Epsilon, Etoile)):
        return True
    if isinstance(expression, (Vide, Symbole)):
        return False
    if isinstance(expression, Union):
        return est_annulable(expression.gauche) or est_annulable(expression.droite)
    if isinstance(expression, Concat):
        return est_annulable(expression.gauche) and est_annulable(expression.droite)
    raise TypeError(f"Type d'expression régulière inconnu : {type(expression)!r}")


def _simplifier_union(gauche: Regex, droite: Regex) -> Regex:
    """Simplifie une union en éliminant les termes ``∅`` neutres."""
    if isinstance(gauche, Vide):
        return droite
    if isinstance(droite, Vide):
        return gauche
    return Union(gauche, droite)


def _simplifier_concat(gauche: Regex, droite: Regex) -> Regex:
    """Simplifie une concaténation (absorption par ``∅``, neutralité de ``ε``)."""
    if isinstance(gauche, Vide) or isinstance(droite, Vide):
        return Vide()
    if isinstance(gauche, Epsilon):
        return droite
    if isinstance(droite, Epsilon):
        return gauche
    return Concat(gauche, droite)


def derivee(expression: Regex, symbole: str) -> Regex:
    """Calcule récursivement la dérivée de Brzozowski d'une expression régulière.

    La dérivée ``d(r)/a`` d'une expression ``r`` par rapport à un symbole
    ``a`` est l'expression régulière reconnaissant l'ensemble des suffixes
    des mots de ``L(r)`` qui commencent par ``a`` : ``L(d(r)/a) = {w | a·w
    ∈ L(r)}``.

    Args:
        expression: L'expression régulière à dériver.
        symbole: Le symbole (un caractère) par rapport auquel dériver.

    Returns:
        Regex: La dérivée de ``expression`` par rapport à ``symbole``
        (résultat simplifié : les termes ``∅`` et ``ε`` superflus sont
        éliminés).

    Raises:
        TypeError: Si ``expression`` n'est pas une instance connue de
            :class:`Regex`.

    Example:
        >>> expr = Concat(Symbole('a'), Etoile(Symbole('b')))  # "ab*"
        >>> vers_texte(derivee(expr, 'a'))
        '(b)*'
        >>> vers_texte(derivee(expr, 'b'))
        '∅'
    """
    if isinstance(expression, Vide):
        return Vide()
    if isinstance(expression, Epsilon):
        return Vide()
    if isinstance(expression, Symbole):
        return Epsilon() if expression.valeur == symbole else Vide()
    if isinstance(expression, Union):
        return _simplifier_union(
            derivee(expression.gauche, symbole), derivee(expression.droite, symbole)
        )
    if isinstance(expression, Concat):
        partie_gauche = _simplifier_concat(derivee(expression.gauche, symbole), expression.droite)
        if est_annulable(expression.gauche):
            return _simplifier_union(partie_gauche, derivee(expression.droite, symbole))
        return partie_gauche
    if isinstance(expression, Etoile):
        return _simplifier_concat(derivee(expression.sous_expression, symbole), expression)
    raise TypeError(f"Type d'expression régulière inconnu : {type(expression)!r}")


def vers_texte(expression: Regex) -> str:
    """Convertit un arbre d'expression régulière en sa notation textuelle usuelle.

    Args:
        expression: L'expression régulière à afficher.

    Returns:
        str: La représentation textuelle (``"∅"``, ``"ε"``, ``"a"``,
        ``"(r1+r2)"``, ``"r1r2"`` ou ``"(r)*"``).
    """
    if isinstance(expression, Vide):
        return "∅"
    if isinstance(expression, Epsilon):
        return "ε"
    if isinstance(expression, Symbole):
        return expression.valeur
    if isinstance(expression, Union):
        return f"({vers_texte(expression.gauche)}+{vers_texte(expression.droite)})"
    if isinstance(expression, Concat):
        return f"{vers_texte(expression.gauche)}{vers_texte(expression.droite)}"
    if isinstance(expression, Etoile):
        return f"({vers_texte(expression.sous_expression)})*"
    raise TypeError(f"Type d'expression régulière inconnu : {type(expression)!r}")


# ======================================================================
# Utilitaires internes pour la construction des équations rationnelles
# (utilisés par ConversionMixin.vers_regex_par_equations, méthode 54).
# Ces fonctions travaillent sur de simples chaînes de caractères (et non
# sur l'AST ci-dessus), afin de manipuler directement les symboles bruts
# de l'automate (qui peuvent être des chaînes multi-caractères).
# ======================================================================
def _chaine_union(*morceaux: Optional[str]) -> str:
    """Combine plusieurs regex-chaînes par union, en filtrant les ``∅``."""
    valeurs = [m for m in morceaux if m is not None and m != "∅"]
    if not valeurs:
        return "∅"
    if len(valeurs) == 1:
        return valeurs[0]
    return "(" + "+".join(valeurs) + ")"


def _chaine_concat(gauche: Optional[str], droite: Optional[str]) -> str:
    """Concatène deux regex-chaînes (absorption par ``∅``, neutralité de ``ε``)."""
    if gauche in (None, "∅") or droite in (None, "∅"):
        return "∅"
    if gauche == "ε":
        return droite
    if droite == "ε":
        return gauche
    return f"{gauche}{droite}"


def _chaine_etoile(expression: Optional[str]) -> str:
    """Étoile de Kleene d'une regex-chaîne (``∅*`` et ``ε*`` valent ``ε``)."""
    if expression in (None, "∅", "ε"):
        return "ε"
    return f"({expression})*"


def _inverser_automate_generique(automate) -> NFA:
    """Construit l'automate miroir (reverse) de ``automate`` (DFA ou NFA).

    Utilitaire interne partagé par :meth:`ConversionMixin.automate_de_brzozowski`,
    indépendant de ``TransformationMixin.inverser`` afin que ce module
    reste utilisable de façon autonome.
    """
    nouvel_initial = "_brzozowski_init"
    while nouvel_initial in automate.states:
        nouvel_initial = f"{nouvel_initial}_"

    nouvelles_transitions: Dict[EtatT, Dict[str, Set[EtatT]]] = {
        etat: {} for etat in automate.states
    }
    nouvelles_transitions[nouvel_initial] = {"": set(automate.final_states)}

    for etat in automate.states:
        for symbole, cible in automate.transitions.get(etat, {}).items():
            cibles = cible if isinstance(cible, (set, frozenset)) else {cible}
            for c in cibles:
                nouvelles_transitions.setdefault(c, {}).setdefault(symbole, set()).add(etat)

    return NFA(
        states=set(automate.states) | {nouvel_initial},
        input_symbols=set(automate.input_symbols),
        transitions=nouvelles_transitions,
        initial_state=nouvel_initial,
        final_states={automate.initial_state},
    )


class ConversionMixin:
    """Mixin ajoutant des conversions entre automates, regex et grammaires.

    Combine, comme les autres mixins de ce package, par héritage multiple
    avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``.
    """

    transitions: Dict[EtatT, Dict[str, Any]]
    initial_state: EtatT
    states: Set[EtatT]
    input_symbols: Set[str]
    final_states: Set[EtatT]

    # ------------------------------------------------------------------
    # 50. Automate de Brzozowski (double reverse, déterminisation et
    #     minimisation)
    # ------------------------------------------------------------------
    def automate_de_brzozowski(self) -> DFA:
        """Minimise l'automate par l'algorithme de Brzozowski (double reverse).

        Algorithme : ``minimal = determiniser(inverser(determiniser(inverser(self))))``.
        Fonctionne sur un DFA comme sur un NFA. Contrairement à
        :meth:`TransformationMixin.minimiser` (qui appelle ``DFA.minify()``),
        cette méthode obtient directement un automate minimal en exploitant
        le fait que la déterminisation par construction des sous-ensembles
        ne conserve que les états accessibles : c'est cette propriété, deux
        fois enchaînée avec un renversement, qui réalise la minimisation
        (aucun appel explicite à une routine de minimisation n'est
        nécessaire).

        Returns:
            DFA: Un DFA minimal (standard ``automata-lib``, non enrichi des
            mixins) reconnaissant le même langage que ``self``.

        Example:
            >>> minimal = automate.automate_de_brzozowski()
        """
        etape1 = DFA.from_nfa(_inverser_automate_generique(self))
        etape2 = DFA.from_nfa(_inverser_automate_generique(etape1))
        return etape2

    # ------------------------------------------------------------------
    # 51. Conversion regex → NFA (construction de Thompson)
    # ------------------------------------------------------------------
    @staticmethod
    def regex_vers_nfa(expression: str, alphabet: Set[str]) -> NFA:
        """Convertit une expression régulière en NFA par construction de Thompson.

        Simple wrapper autour de ``NFA.from_regex()``, natif dans
        ``automata-lib``.

        Args:
            expression: L'expression régulière à convertir (syntaxe de
                ``automata-lib`` : voir sa documentation pour les
                opérateurs supportés).
            alphabet: L'alphabet (ensemble de symboles) sur lequel
                l'expression est définie.

        Returns:
            NFA: Un NFA équivalent à ``expression``.

        Example:
            >>> nfa = ConversionMixin.regex_vers_nfa("a*b", {"a", "b"})
        """
        return NFA.from_regex(expression, input_symbols=set(alphabet))

    # ------------------------------------------------------------------
    # 52. Conversion NFA → DFA (construction des sous-ensembles)
    # ------------------------------------------------------------------
    def nfa_vers_dfa(self) -> DFA:
        """Détermine un NFA par la construction des sous-ensembles.

        Simple wrapper autour de ``DFA.from_nfa()``, natif dans
        ``automata-lib``.

        Returns:
            DFA: Un DFA standard équivalent à ``self``.

        Raises:
            TypeError: Si ``self`` n'est pas un ``NFA``.

        Example:
            >>> dfa_equivalent = nfa.nfa_vers_dfa()
        """
        if not isinstance(self, NFA):
            raise TypeError("nfa_vers_dfa() nécessite un NFA.")
        return DFA.from_nfa(self)

    # ------------------------------------------------------------------
    # 53. Conversion DFA → regex par élimination des états
    # ------------------------------------------------------------------
    def vers_regex_par_elimination(self) -> str:
        """Convertit l'automate en expression régulière par élimination des états.

        Wrapper autour du ``GNFA`` (Generalized NFA) natif de
        ``automata-lib`` (``GNFA.from_nfa(...).to_regex()``), qui élimine
        successivement les états intermédiaires. Selon la version
        d'``automata-lib``, ``NFA.to_regex()`` n'existe pas toujours : on
        l'utilise s'il est présent, sinon on passe par ``GNFA``. Un DFA est
        d'abord converti avec ``NFA.from_dfa()``.

        Returns:
            str: Une expression régulière (syntaxe d'``automata-lib``)
            reconnaissant le même langage que ``self``.

        Raises:
            TypeError: Si ``self`` n'est ni un ``DFA`` ni un ``NFA``.

        Example:
            >>> automate.vers_regex_par_elimination()
            '(0|1(01*0)*1)*'
        """
        if isinstance(self, NFA):
            nfa = self
        elif isinstance(self, DFA):
            nfa = NFA.from_dfa(self)
        else:
            raise TypeError("vers_regex_par_elimination() nécessite un DFA ou un NFA.")

        if hasattr(nfa, "to_regex"):
            return nfa.to_regex()

        from automata.fa.gnfa import GNFA  # import tardif : évite tout import circulaire

        return GNFA.from_nfa(nfa).to_regex()

    # ------------------------------------------------------------------
    # 54. Conversion DFA → regex par système d'équations (lemme d'Arden)
    # ------------------------------------------------------------------
    def vers_regex_par_equations(self) -> str:
        """Convertit l'automate en expression régulière par résolution d'un
        système d'équations rationnelles (lemme d'Arden).

        Pour chaque état ``i``, on pose l'équation ``R_i = Σ_j a_ij·R_j + b_i``
        (où ``a_ij`` est l'union des symboles étiquetant les transitions de
        ``i`` vers ``j``, et ``b_i = ε`` si ``i`` est final, ``∅`` sinon).
        On élimine ensuite chaque état autre que l'état initial : la
        boucle propre d'un état ``R_k = a_kk·R_k + β`` est résolue par le
        lemme d'Arden (``R_k = a_kk*·β``), puis substituée dans toutes les
        équations qui référencent encore ``k``. Il ne reste, au terme du
        processus, que l'équation de l'état initial, résolue une dernière
        fois de la même façon.

        Returns:
            str: Une expression régulière (chaîne de caractères)
            reconnaissant le même langage que ``self``. Le résultat est
            correct mais non simplifié/minimal.

        Example:
            >>> automate.vers_regex_par_equations()
            '(0+1(0+1(1)*0)*(1)*0)*'
        """
        equations: Dict[EtatT, Dict[str, Any]] = {}
        for etat in self.states:
            coeffs: Dict[EtatT, str] = {}
            for symbole, cible in self.transitions.get(etat, {}).items():
                cibles = cible if isinstance(cible, (set, frozenset)) else {cible}
                symbole_affiche = "ε" if symbole == "" else symbole
                for c in cibles:
                    coeffs[c] = _chaine_union(coeffs.get(c), symbole_affiche)
            constante = "ε" if etat in self.final_states else "∅"
            equations[etat] = {"coeffs": coeffs, "constante": constante}

        ordre_elimination = [e for e in sorted(self.states, key=str) if e != self.initial_state]

        for k in ordre_elimination:
            eq_k = equations.pop(k)
            boucle_propre = eq_k["coeffs"].pop(k, None)
            etoile = _chaine_etoile(boucle_propre)
            nouvelle_constante_k = _chaine_concat(etoile, eq_k["constante"])
            nouveaux_coeffs_k = {
                j: _chaine_concat(etoile, c) for j, c in eq_k["coeffs"].items()
            }
            for eq_i in equations.values():
                if k in eq_i["coeffs"]:
                    c = eq_i["coeffs"].pop(k)
                    for j, cj in nouveaux_coeffs_k.items():
                        eq_i["coeffs"][j] = _chaine_union(
                            eq_i["coeffs"].get(j), _chaine_concat(c, cj)
                        )
                    eq_i["constante"] = _chaine_union(
                        eq_i["constante"], _chaine_concat(c, nouvelle_constante_k)
                    )

        eq_finale = equations[self.initial_state]
        boucle_propre = eq_finale["coeffs"].get(self.initial_state)
        if boucle_propre is not None:
            return _chaine_concat(_chaine_etoile(boucle_propre), eq_finale["constante"])
        return eq_finale["constante"]

    # ------------------------------------------------------------------
    # 55. Conversion automate ↔ grammaire régulière
    # ------------------------------------------------------------------
    def automate_vers_grammaire(self) -> Dict[str, Any]:
        """Construit la grammaire régulière (linéaire à droite) associée à l'automate.

        Chaque état devient un non-terminal, chaque transition
        ``etat --symbole--> etat'`` devient une règle ``etat -> symbole etat'``,
        et chaque état final ajoute la règle ``etat -> ε``.

        Returns:
            Dict[str, Any]: Un dictionnaire avec les clés :

            - ``"non_terminaux"`` (Set) : l'ensemble des non-terminaux
              (= ``self.states``) ;
            - ``"terminaux"`` (Set) : l'ensemble des terminaux
              (= ``self.input_symbols``) ;
            - ``"axiome"`` : le non-terminal de départ
              (= ``self.initial_state``) ;
            - ``"productions"`` (Dict[état, List[Tuple[symbole ou None, état
              ou None]]]) : pour chaque non-terminal, la liste de ses
              règles de production. Une règle ``(symbole, cible)``
              signifie ``etat -> symbole cible`` ; une règle
              ``(None, None)`` signifie la règle epsilon ``etat -> ε``.

        Example:
            >>> grammaire = automate.automate_vers_grammaire()
            >>> grammaire["axiome"] == automate.initial_state
            True
        """
        productions: Dict[EtatT, List[Tuple[Optional[str], Optional[EtatT]]]] = {
            etat: [] for etat in self.states
        }
        for etat in self.states:
            for symbole, cible in self.transitions.get(etat, {}).items():
                cibles = cible if isinstance(cible, (set, frozenset)) else {cible}
                for c in cibles:
                    productions[etat].append((symbole, c))
        for etat in self.final_states:
            productions[etat].append((None, None))

        return {
            "non_terminaux": set(self.states),
            "terminaux": set(self.input_symbols),
            "axiome": self.initial_state,
            "productions": productions,
        }

    @staticmethod
    def grammaire_vers_automate(grammaire: Dict[str, Any]) -> NFA:
        """Construit un NFA à partir d'une grammaire régulière linéaire à droite.

        Fonction réciproque de :meth:`automate_vers_grammaire` : accepte un
        dictionnaire au même format (clés ``"non_terminaux"``,
        ``"terminaux"``, ``"axiome"``, ``"productions"``).

        Args:
            grammaire: La grammaire régulière, au format produit par
                :meth:`automate_vers_grammaire`.

        Returns:
            NFA: Un NFA standard équivalent, dont les états correspondent
            aux non-terminaux de la grammaire.

        Example:
            >>> grammaire = automate.automate_vers_grammaire()
            >>> nfa_reconstruit = ConversionMixin.grammaire_vers_automate(grammaire)
        """
        non_terminaux = set(grammaire["non_terminaux"])
        terminaux = set(grammaire["terminaux"])
        axiome = grammaire["axiome"]
        productions = grammaire["productions"]

        transitions: Dict[EtatT, Dict[str, Set[EtatT]]] = {nt: {} for nt in non_terminaux}
        etats_finaux: Set[EtatT] = set()
        for non_terminal, regles in productions.items():
            for symbole, cible in regles:
                if symbole is None and cible is None:
                    etats_finaux.add(non_terminal)
                else:
                    transitions[non_terminal].setdefault(symbole, set()).add(cible)

        return NFA(
            states=non_terminaux,
            input_symbols=terminaux,
            transitions=transitions,
            initial_state=axiome,
            final_states=etats_finaux,
        )
