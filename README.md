# automata-etendu

[![Licence : MIT](https://img.shields.io/badge/licence-MIT-green.svg)](LICENSE)
[![Python 3.9+](https://img.shields.io/badge/python-3.9%2B-blue.svg)](https://www.python.org/)
[![Basé sur automata-lib](https://img.shields.io/badge/bas%C3%A9%20sur-automata--lib-informational.svg)](https://github.com/caleb531/automata)

**`automata_extensions`** est un package Python qui **étend** la bibliothèque
[`automata-lib`](https://github.com/caleb531/automata) (projet *Automata* de
Caleb Evans) avec de nombreux algorithmes de théorie des automates :
parcours, émondage, complétion, minimisation, tests sur les langages,
conversions regex ↔ automate ↔ grammaire, export Graphviz/TikZ, etc.

L'extension repose sur l'**héritage multiple et les mixins** : les classes
`ExtendedDFA` et `ExtendedNFA` héritent à la fois de `DFA`/`NFA` (de
`automata-lib`) et de cinq mixins thématiques. **Aucun fichier de
`automata-lib` n'est modifié.**

---

## Sommaire

- [Fonctionnalités](#fonctionnalités)
- [Installation](#installation)
- [Démarrage rapide](#démarrage-rapide)
- [Exemples](#exemples)
- [Architecture du projet](#architecture-du-projet)
- [Points d'attention](#points-dattention)
- [Tests](#tests)
- [Documentation complète](#documentation-complète)
- [Crédits et licences](#crédits-et-licences)

---

## Fonctionnalités

Les numéros entre crochets renvoient à la liste de référence du cahier des
charges du projet (62 opérations de théorie des automates).

| Mixin (`automata_extensions.mixins`) | Méthodes principales |
|---|---|
| **`ParcoursMixin`** (`parcours.py`) | `dfs_iteratif` / `dfs_recursif` [1], `bfs` [2], `calculer_etats_accessibles` [3], `est_etat_accessible` [4] |
| **`TransformationMixin`** (`transformation.py`) | `trim` [8], `est_emonde` [9], `extraire_sous_automate` [19], `completer` [21], `complementer` [22], `minimiser` [32], `determiniser` [35], `inverser` [36], `supprimer_epsilon` [37] |
| **`LangageMixin`** (`langage.py`) | `est_langage_vide` [13], `est_langage_infini` [14], `reconnait` [15], `trace_execution` [16], `est_complet` [20], `produit_cartesien` [23], `est_inclus_dans` [24], `sont_langages_egaux` [25], `est_prefixe_clos` [27], `plus_grand_prefixe_clos` [28] |
| **`ConversionMixin`** (`conversion.py`) | `derivee` / `est_annulable` / `vers_texte` [49], `automate_de_brzozowski` [50], `regex_vers_nfa` [51], `nfa_vers_dfa` [52], `vers_regex_par_elimination` [53], `vers_regex_par_equations` [54], `automate_vers_grammaire` / `grammaire_vers_automate` [55] |
| **`ExportMixin`** (`export.py`) | `vers_dot` / `exporter_dot` [40], `vers_svg` / `vers_pdf` / `vers_tikz` [41] |

Lorsqu'une fonctionnalité existe déjà dans `automata-lib` (par exemple
`minify`, `complement`, `issubset`, `accepts_input`, `NFA.from_regex`,
`NFA.to_regex`), la méthode correspondante n'est qu'un **simple wrapper** : le
comportement reste celui de la bibliothèque d'origine.

> **Couverture actuelle.** Les opérations [5], [6], [7], [17] et [18]
> (états coaccessibles, états utiles, prédécesseurs…) prévues pour
> `parcours.py` ne sont pas encore exposées publiquement ; elles existent
> toutefois sous forme d'utilitaires internes (utilisés par `trim`,
> `est_langage_vide`, etc.). Le paramètre `etat_depart` des méthodes de
> parcours couvre déjà le cas [17].

---

## Installation

### Prérequis

- Python **3.9 ou supérieur**
- [`automata-lib`](https://pypi.org/project/automata-lib/)

```bash
git clone https://github.com/<utilisateur>/<depot>.git
cd <depot>
pip install automata-lib
```

> Le dépôt contient un dossier `automata/` (copie **non modifiée** de la
> bibliothèque d'origine, voir [Crédits et licences](#crédits-et-licences)).
> Si vous préférez utiliser la version publiée sur PyPI, installez
> `automata-lib` avec `pip` et retirez ce dossier de votre `PYTHONPATH`.

### Dépendances optionnelles (export)

| Fonctionnalité | Dépendance |
|---|---|
| `vers_svg`, `vers_pdf` | paquet Python `graphviz` **et** binaire Graphviz (`dot`) |
| `vers_tikz` | paquet Python `dot2tex` (qui s'appuie sur Graphviz) |
| `pytest` | pour lancer les tests |

```bash
pip install graphviz dot2tex pytest
# Graphviz (binaire) :  sudo apt install graphviz   |   brew install graphviz
```

`vers_dot` et `exporter_dot` n'ont **aucune** dépendance externe.

---

## Démarrage rapide

```python
from automata_extensions import ExtendedDFA, ExtendedNFA

# DFA : mots binaires finissant par un nombre impair de '1'
dfa = ExtendedDFA(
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

dfa.reconnait("0111")          # True   (wrapper de accepts_input)
dfa.est_langage_infini()       # True
dfa.est_emonde()               # True
print(dfa.vers_dot())          # description Graphviz (DOT)
```

`ExtendedDFA` et `ExtendedNFA` se construisent **exactement comme** `DFA` et
`NFA` de `automata-lib` (mêmes paramètres) : `isinstance(x, DFA)` reste vrai.

---

## Exemples

### Émondage, complétion, complément

```python
dfa = ExtendedDFA(
    states={"q0", "q1", "mort"},
    input_symbols={"a"},
    transitions={"q0": {"a": "q1"}, "q1": {"a": "q1"}, "mort": {"a": "mort"}},
    initial_state="q0",
    final_states={"q1"},
)

dfa.est_emonde()        # False  ("mort" n'est pas coaccessible)
emonde = dfa.trim()     # ExtendedDFA ne contenant que q0 et q1
```

### Enchaîner après un wrapper natif : `depuis`

Les méthodes qui délèguent à `automata-lib` (`minimiser`, `complementer`,
`determiniser`, `nfa_vers_dfa`, `automate_de_brzozowski`…) renvoient un
`DFA`/`NFA` **de `automata-lib`**, qui peut être un objet standard ou une
instance de la sous-classe selon la méthode et la version de la bibliothèque
(par exemple `minify` conserve la classe de `self`, `DFA.from_nfa` non).
Appelez `depuis()` dans tous les cas : il est sans effet (sans copie) si
l'objet est déjà un `ExtendedDFA`/`ExtendedNFA`.

```python
minimal = ExtendedDFA.depuis(dfa.minimiser())
minimal.est_langage_vide()      # False
```

### Tests sur les langages

```python
un_seul_1 = ExtendedDFA(...)      # L1 : exactement un '1'
au_moins_un_1 = ExtendedDFA(...)  # L2 : au moins un '1'

un_seul_1.est_inclus_dans(au_moins_un_1)        # True   (L1 ⊆ L2)
un_seul_1.sont_langages_egaux(au_moins_un_1)    # False
```

### Conversions

```python
# regex -> NFA (syntaxe de automata-lib)
nfa = ExtendedNFA.regex_vers_nfa("a*b", {"a", "b"})

# automate -> regex (deux méthodes distinctes)
dfa.vers_regex_par_elimination()   # élimination d'états (NFA.to_regex natif)
dfa.vers_regex_par_equations()     # système d'équations + lemme d'Arden

# automate <-> grammaire régulière
grammaire = dfa.automate_vers_grammaire()
nfa_reconstruit = ExtendedNFA.grammaire_vers_automate(grammaire)
```

### Dérivées de Brzozowski (expressions régulières)

```python
from automata_extensions.mixins.conversion import (
    Concat, Etoile, Symbole, derivee, vers_texte,
)

expr = Concat(Symbole("a"), Etoile(Symbole("b")))   # a b*
vers_texte(derivee(expr, "a"))   # "(b)*"
vers_texte(derivee(expr, "b"))   # "∅"
```

### Export

```python
dfa.exporter_dot("automate.dot")
dfa.vers_svg("automate.svg")
dfa.vers_pdf("automate.pdf")
dfa.vers_tikz("automate.tex")      # nécessite dot2tex
```

---

## Architecture du projet

```
automata-etendu/
├── automata/                  # automata-lib d'origine (NON modifié, licence MIT d'origine)
├── automata_extensions/       # ce projet (licence MIT)
│   ├── __init__.py            # expose ExtendedDFA et ExtendedNFA
│   ├── classes.py             # ExtendedDFA / ExtendedNFA (DFA/NFA + 5 mixins)
│   └── mixins/
│       ├── __init__.py
│       ├── parcours.py        # ParcoursMixin
│       ├── transformation.py  # TransformationMixin
│       ├── langage.py         # LangageMixin
│       ├── conversion.py      # ConversionMixin (+ AST de regex, dérivées)
│       └── export.py          # ExportMixin
├── tests/                     # tests unitaires pytest (un fichier par module)
├── LICENSE                    # licence MIT du projet
├── THIRD_PARTY_NOTICES.md     # licence MIT du projet original (automata-lib)
└── README.md
```

L'ordre d'héritage est
`ExtendedDFA(ParcoursMixin, TransformationMixin, LangageMixin, ConversionMixin, ExportMixin, DFA)`
(idem pour `ExtendedNFA` avec `NFA`) : les mixins précèdent la classe de base.

---

## Points d'attention

- **Wrappers natifs et type de retour.** Les méthodes `complementer`,
  `minimiser`, `determiniser`, `nfa_vers_dfa`, `automate_de_brzozowski`,
  `supprimer_epsilon`, `inverser`, `regex_vers_nfa` et
  `grammaire_vers_automate` renvoient des objets construits par
  `automata-lib` (type standard ou sous-classe selon la méthode et la
  version). Utilisez `ExtendedDFA.depuis(...)` / `ExtendedNFA.depuis(...)`
  pour être sûr de retrouver les mixins. À l'inverse, `trim`, `extraire_sous_automate`,
  `completer` et `plus_grand_prefixe_clos` conservent le type de `self`.
- **Méthodes réservées à un type d'automate.** `completer`, `complementer`,
  `minimiser`, `produit_cartesien`, `est_inclus_dans` exigent un `DFA` ;
  `determiniser`, `nfa_vers_dfa`, `supprimer_epsilon` exigent un `NFA`. Un
  `TypeError` explicite est levé sinon.
- **Deux syntaxes de regex.** `regex_vers_nfa` et `vers_regex_par_elimination`
  suivent la syntaxe de `automata-lib` ; `vers_regex_par_equations` et
  `vers_texte` utilisent la notation « manuelle » (`+` pour l'union,
  juxtaposition pour la concaténation, `ε` et `∅`).
- **Compatibilité.** Le code est écrit contre l'API publique d'`automata-lib`
  (`states`, `input_symbols`, `transitions`, `initial_state`, `final_states`,
  `minify`, `complement`, `issubset`, `from_nfa`, `eliminate_lambda`,
  `from_regex`, `to_regex`, `accepts_input`, `read_input_stepwise`).

---

## Tests

```bash
pip install pytest
pytest -v
```

Un fichier de test par module : `test_parcours.py`, `test_transformation.py`,
`test_langage.py`, `test_conversion.py`, `test_export.py`, `test_classes.py`.
Les tests d'export vers SVG/PDF/TikZ sont automatiquement ignorés
(`skip`) si Graphviz ou `dot2tex` ne sont pas installés.

---

## Documentation complète

Une documentation détaillée de toutes les classes et méthodes (signatures,
paramètres, valeurs de retour, exceptions, exemples d'utilisation) est
disponible dans le fichier PDF **`Documentation_automata_extensions.pdf`**.

---

## Crédits et licences

### Projet original : *Automata* (`automata-lib`)

Ce projet **étend** [**Automata**](https://github.com/caleb531/automata) de
**Caleb Evans** et de ses contributeurs :

- Dépôt : <https://github.com/caleb531/automata>
- Paquet PyPI : <https://pypi.org/project/automata-lib/>
- Documentation : <https://caleb531.github.io/automata/>
- Licence : **MIT** — *Copyright 2016-2026 Caleb Evans*

Le dossier `automata/` de ce dépôt est une copie **non modifiée** de cette
bibliothèque. Conformément à la licence MIT, l'avis de copyright et le texte
de la licence d'origine sont reproduits dans
[`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md).

Un grand merci à Caleb Evans et à tous les contributeurs d'*Automata* pour
cette excellente bibliothèque, sans laquelle ce projet n'existerait pas.

### Ce projet

Le code du package `automata_extensions` et ses tests sont distribués sous
**licence MIT** — voir le fichier [`LICENSE`](LICENSE).

```
Copyright (c) 2026 PAVIER
```
