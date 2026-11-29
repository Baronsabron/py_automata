"""Mixin d'export d'automates pour ``automata-lib`` (DOT, SVG, PDF, TikZ).

Ce module fournit :class:`ExportMixin`, destiné à être combiné par
héritage multiple avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``.

La génération de la description DOT (méthode 40) est entièrement
autonome : elle ne dépend d'aucune bibliothèque externe et fonctionne même
sans Graphviz installé. Les conversions vers des formats binaires/visuels
(méthode 41 : SVG, PDF, TikZ) nécessitent en revanche que Graphviz (le
binaire ``dot``, via le paquet Python ``graphviz``) soit installé sur la
machine ; pour TikZ, l'outil ``dot2tex`` est en outre requis (Graphviz ne
produit pas nativement de sortie TikZ). Ces dépendances optionnelles ne
sont importées que lorsque les méthodes correspondantes sont appelées, afin
de ne pas casser l'import du module si elles sont absentes.

Méthodes fournies (numérotation du cahier des charges) :
    40. :meth:`ExportMixin.vers_dot`
    41. :meth:`ExportMixin.vers_svg`, :meth:`ExportMixin.vers_pdf`,
        :meth:`ExportMixin.vers_tikz`
"""

from __future__ import annotations

import shutil
from typing import Any, Dict, List, Optional, Set, Tuple

EtatT = Any


class ExportMixin:
    """Mixin ajoutant l'export d'un automate vers DOT/SVG/PDF/TikZ.

    Combine, comme les autres mixins de ce package, par héritage multiple
    avec ``automata.fa.dfa.DFA`` et/ou ``automata.fa.nfa.NFA``.
    """

    transitions: Dict[EtatT, Dict[str, Any]]
    initial_state: EtatT
    states: Set[EtatT]
    input_symbols: Set[str]
    final_states: Set[EtatT]

    # ------------------------------------------------------------------
    # 40. Export DOT (génération de la description Graphviz de l'automate)
    # ------------------------------------------------------------------
    def vers_dot(self, nom_graphe: str = "automate") -> str:
        """Génère la description Graphviz (langage DOT) de l'automate.

        Convention utilisée : disposition de gauche à droite
        (``rankdir=LR``), un état final est dessiné en double cercle
        (``doublecircle``), un état non final en cercle simple, l'état
        initial est pointé par une flèche partant d'un point invisible, et
        les transitions parallèles (même origine, même destination) sont
        fusionnées en une seule arête dont l'étiquette liste les symboles
        séparés par des virgules. Les transitions epsilon (symbole ``""``)
        sont affichées avec le symbole ``ε``.

        Cette méthode ne dépend d'aucune bibliothèque externe : elle
        fonctionne même si Graphviz n'est pas installé (contrairement à
        :meth:`vers_svg`, :meth:`vers_pdf` et :meth:`vers_tikz`, qui
        utilisent le texte qu'elle produit).

        Args:
            nom_graphe: Nom donné au graphe DOT (identifiant après
                ``digraph``).

        Returns:
            str: La description complète de l'automate au format DOT.

        Example:
            >>> print(automate.vers_dot())
            digraph automate {
                rankdir=LR;
                ...
            }
        """
        lignes: List[str] = [
            f"digraph {nom_graphe} {{",
            "    rankdir=LR;",
            "    __start__ [shape=point, style=invis];",
        ]

        for etat in sorted(self.states, key=str):
            forme = "doublecircle" if etat in self.final_states else "circle"
            lignes.append(f'    "{etat}" [shape={forme}];')

        lignes.append(f'    __start__ -> "{self.initial_state}";')

        etiquettes: Dict[Tuple[EtatT, EtatT], List[str]] = {}
        for etat in self.states:
            for symbole, cible in self.transitions.get(etat, {}).items():
                cibles = cible if isinstance(cible, (set, frozenset)) else {cible}
                symbole_affiche = "ε" if symbole == "" else symbole
                for c in cibles:
                    etiquettes.setdefault((etat, c), []).append(symbole_affiche)

        for (source, cible), symboles in sorted(
            etiquettes.items(), key=lambda item: (str(item[0][0]), str(item[0][1]))
        ):
            etiquette = ", ".join(sorted(symboles))
            lignes.append(f'    "{source}" -> "{cible}" [label="{etiquette}"];')

        lignes.append("}")
        return "\n".join(lignes)

    def exporter_dot(self, chemin: str, nom_graphe: str = "automate") -> str:
        """Écrit la description DOT de l'automate dans un fichier ``.dot``.

        Args:
            chemin: Chemin du fichier à écrire.
            nom_graphe: Nom donné au graphe DOT (voir :meth:`vers_dot`).

        Returns:
            str: Le chemin du fichier écrit (identique à ``chemin``).
        """
        contenu = self.vers_dot(nom_graphe=nom_graphe)
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(contenu)
        return chemin

    # ------------------------------------------------------------------
    # 41. Export SVG/PDF/TikZ (conversion via Graphviz)
    # ------------------------------------------------------------------
    def _rendre_avec_graphviz(self, format_sortie: str, nom_graphe: str = "automate") -> bytes:
        """Convertit la description DOT en un format binaire/texte via Graphviz.

        Args:
            format_sortie: Le format cible reconnu par le binaire ``dot``
                (par exemple ``"svg"``, ``"pdf"``, ``"png"``).
            nom_graphe: Nom donné au graphe DOT (voir :meth:`vers_dot`).

        Returns:
            bytes: Le contenu rendu par Graphviz.

        Raises:
            RuntimeError: Si le paquet Python ``graphviz`` n'est pas
                installé, ou si le binaire ``dot`` de Graphviz est
                introuvable sur la machine.
        """
        try:
            import graphviz
        except ImportError as erreur:
            raise RuntimeError(
                "L'export vers ce format nécessite le paquet Python "
                "`graphviz` (pip install graphviz) ainsi que le binaire "
                "Graphviz (`dot`) installé sur la machine."
            ) from erreur

        source = graphviz.Source(self.vers_dot(nom_graphe=nom_graphe))
        try:
            return source.pipe(format=format_sortie)
        except graphviz.ExecutableNotFound as erreur:
            raise RuntimeError(
                "Le binaire Graphviz (`dot`) est introuvable sur la "
                "machine ; installez-le (ex. `apt install graphviz` ou "
                "`brew install graphviz`) pour utiliser cette méthode."
            ) from erreur

    def vers_svg(self, chemin: Optional[str] = None) -> str:
        """Exporte l'automate au format SVG, via Graphviz.

        Args:
            chemin: Si fourni, le SVG est écrit dans ce fichier et le
                chemin est renvoyé. Sinon, le code SVG est renvoyé
                directement sous forme de chaîne de caractères.

        Returns:
            str: Le code SVG (si ``chemin`` est ``None``) ou ``chemin``
            (sinon).

        Raises:
            RuntimeError: Voir :meth:`_rendre_avec_graphviz`.

        Example:
            >>> automate.vers_svg("automate.svg")
            'automate.svg'
        """
        donnees = self._rendre_avec_graphviz("svg")
        if chemin is None:
            return donnees.decode("utf-8")
        with open(chemin, "wb") as fichier:
            fichier.write(donnees)
        return chemin

    def vers_pdf(self, chemin: Optional[str] = None) -> Any:
        """Exporte l'automate au format PDF, via Graphviz.

        Args:
            chemin: Si fourni, le PDF est écrit dans ce fichier et le
                chemin est renvoyé. Sinon, les octets du PDF sont renvoyés
                directement.

        Returns:
            bytes ou str: Les octets du PDF (si ``chemin`` est ``None``)
            ou ``chemin`` (sinon).

        Raises:
            RuntimeError: Voir :meth:`_rendre_avec_graphviz`.

        Example:
            >>> automate.vers_pdf("automate.pdf")
            'automate.pdf'
        """
        donnees = self._rendre_avec_graphviz("pdf")
        if chemin is None:
            return donnees
        with open(chemin, "wb") as fichier:
            fichier.write(donnees)
        return chemin

    def vers_tikz(self, chemin: Optional[str] = None) -> str:
        """Exporte l'automate au format TikZ (pour LaTeX), via Graphviz + dot2tex.

        Graphviz ne produit pas nativement de sortie TikZ : cette méthode
        s'appuie sur l'outil ``dot2tex`` pour convertir la description DOT
        (voir :meth:`vers_dot`) en code TikZ.

        Args:
            chemin: Si fourni, le code TikZ est écrit dans ce fichier et le
                chemin est renvoyé. Sinon, le code TikZ est renvoyé
                directement sous forme de chaîne de caractères.

        Returns:
            str: Le code TikZ (si ``chemin`` est ``None``) ou ``chemin``
            (sinon).

        Raises:
            RuntimeError: Si le paquet Python ``dot2tex`` n'est pas
                installé (``pip install dot2tex``), ou si sa conversion
                échoue (par exemple si Graphviz est absent).

        Example:
            >>> automate.vers_tikz("automate.tex")
            'automate.tex'
        """
        try:
            import dot2tex
        except ImportError as erreur:
            raise RuntimeError(
                "L'export TikZ nécessite le paquet Python `dot2tex` "
                "(pip install dot2tex), qui s'appuie lui-même sur Graphviz."
            ) from erreur

        if shutil.which("dot") is None:
            raise RuntimeError(
                "Le binaire Graphviz (`dot`) est introuvable : dot2tex en a "
                "besoin. Installez Graphviz et ajoutez-le au PATH."
            )

        try:
            code_tikz = dot2tex.dot2tex(self.vers_dot(), format="tikz", crop=True)
        # dot2tex appelle sys.exit(1) quand Graphviz échoue : SystemExit
        # n'hérite pas de Exception, il faut donc l'intercepter explicitement.
        except (Exception, SystemExit) as erreur:
            raise RuntimeError(
                "La conversion en TikZ via dot2tex a échoué. Vérifiez que "
                "Graphviz est installé et accessible."
            ) from erreur

        if chemin is None:
            return code_tikz
        with open(chemin, "w", encoding="utf-8") as fichier:
            fichier.write(code_tikz)
        return chemin
