# Comparaison retro-doc / Joern — 2. Règles de jugement

Précédent : [1. Objectif et méthode](05-retro-doc-vs-joern-method.md) ·
Suivant : [3. Contrôle du comparateur](07-retro-doc-vs-joern-checks.md)

Ces règles sont des choix de méthode. Elles sont codées dans les scripts de
`comparison/scripts/`. Le fichier et la fonction sont indiqués sous le titre de chaque section,
et résumés dans le tableau ci-dessous. Elles s'appliquent de la même façon aux deux outils, sauf
mention contraire.

| Section | Ce qu'elle juge | Où c'est codé |
|---|---|---|
| [1. Texte du code](#1-texte-du-code) | Un texte fourni par un outil reproduit-il le code ? | `compare.py`  |
| [2. AST](#2-ast) | Chaque information de structure | `compare.py`  |
| [3. CFG](#3-cfg) | Chaque enchaînement, et la complexité | `java_reference.py` / `compare.py`  |
| [4. Texte des points du CFG](#4-texte-des-points-du-cfg) | Le libellé de chaque point du CFG | `compare.py`  |
| [5. Types d'altérations](#5-types-daltérations) | Classement des textes faux | `report.py`  |
| [6. Verdict](#6-verdict) | Quel outil l'emporte | `report.py`  |

---

## 1. Texte du code

*Codé dans : `compare.py`, fonction `text_matches`.*

Un texte fourni par un outil est jugé **fidèle** s'il est un extrait du texte de l'instruction
dans le source. Il peut aussi contenir l'instruction entière, comme pour une boucle dont l'outil
recopie tout le corps.

La comparaison ignore :

- les espaces et retours à la ligne ;
- le `;` final ;
- les paramètres de types génériques (`List<Shape>` est accepté pour `List`) ;
- le préfixe `this.`.

Toute autre différence rend le texte incorrect.

Cette règle sert à la fois pour le texte des instructions de l'AST (§ 2) et pour le texte des
points du CFG (§ 4).

## 2. AST

*Codé dans : `compare.py`, fonctions `compare_type` (types et champs) et `compare_method`
(méthodes et instructions).*

| Information | Règle |
|---|---|
| **Modificateurs** d'un type ou d'une méthode | Corrects s'ils contiennent tous ceux écrits dans le source, et rien qui ne soit faux pour le compilateur. Par exemple, `abstract` est accepté sur une méthode d'interface même s'il n'est pas écrit. |
| **Modificateurs** d'un champ | Égalité stricte avec le source. |
| **Types** (retour, paramètres, champs) | Comparés sans leurs paramètres génériques (`java.util.List`). |
| **Classe mère et interfaces** | Pour retro-doc, le nom simple est accepté (`AbstractShape`), car c'est tout ce qu'il fournit. Pour Joern, le nom qualifié exact est exigé. C'est **la seule règle qui diffère entre les deux outils**, et elle est favorable à retro-doc. |
| **Type déclaré avec un nom qualifié erroné** | S'il existe dans le même fichier sous le même nom simple, il est compté comme présent, et son nom qualifié est compté comme une erreur à part. |
| **Ligne de début** | La ligne de la déclaration ou celle de sa première annotation sont acceptées. |
| **Ligne de fin** | La ligne de l'accolade fermante est exigée. |
| **Instructions** | Seules les lignes portant une instruction exécutable selon le bytecode sont examinées. Une déclaration sans valeur, comme `double x;`, n'en est pas une. Le texte est jugé selon le § 1. |

Le tableau ci-dessus fait deux choses :

- il donne la **liste des informations examinées** (modificateurs, types, classe mère, lignes,
  instructions…) ;
- pour chacune, il donne la **règle** qui dit si elle est correcte.

Chaque information attendue est donc, pour chaque outil, dans l'un de ces trois états :

| État | Signification |
|---|---|
| **non fournie** | L'outil ne donne pas cette information. |
| **fournie et correcte** | L'outil la donne, et elle respecte la règle ci-dessus. |
| **fournie mais fausse** | L'outil la donne, mais elle ne respecte pas la règle. |

Exemple pour une méthode déclarée ligne 12 et fermée ligne 20 :

| Information | L'outil donne | État |
|---|---|---|
| Ligne de fin | 20 | fournie et correcte (c'est l'accolade fermante) |
| Ligne de fin | 19 | fournie mais fausse |
| Modificateurs d'un champ `private final` | `private` | fournie mais fausse (égalité stricte exigée) |
| Texte de l'instruction `x += y;` | `x = y` | fournie mais fausse (pas un extrait du code, § 1) |
| Ligne de fin | rien | non fournie |

Ces états servent aux deux premiers critères du verdict (§ 6).

## 3. CFG

### 3.1 Enchaînements

*Codé dans : `java_reference.py`, méthode `Method.raw_line_cfg` (enchaînements de référence tirés
du bytecode, y compris le cas du `finally`) ; `compare.py`, fonctions `joern_cfg_edges` et
`retro_cfg_edges` (lecture des graphes des outils) et `compare_cfg` (classement).*

Chaque enchaînement est classé par rapport au bytecode :

| Classement | Signification | Effet |
|---|---|---|
| **correct** | L'enchaînement de l'outil existe dans le bytecode. | — |
| **exceptionnel** | Il n'existe que par la table des exceptions (vers un `catch`). | Accepté, mais pas exigé. |
| **impossible** | Il n'existe pas du tout dans le bytecode. | Erreur de l'outil. |
| **manquant** | Il existe dans le bytecode (hors exceptions), mais pas chez l'outil. | Erreur de l'outil. |

Deux cas particuliers :

- La relance d'erreur générée par `javac` à la fin d'un bloc `finally` est classée
  **exceptionnelle** : elle ne correspond à aucun `throw` écrit dans le code.
- Les arêtes marquées `exception` par retro-doc partent du `try` lui-même. Elles sont comptées à
  part, comme **approximatives**, et non comme impossibles.

Un CFG est **entièrement correct** s'il n'a ni étape manquante, ni enchaînement manquant, ni
enchaînement impossible.

### 3.2 Complexité cyclomatique

*Codé dans : `java_reference.py`, fonction `mccabe` (références classique et étendue) ;
`compare.py`, fonction `joern_cfg_edges` (valeur de Joern) et `compare_cfg` (valeur de
retro-doc).*

| Valeur | Comment elle est obtenue |
|---|---|
| Référence, convention **classique** | Calculée sur le source : 1, plus 1 pour chaque `if`, `for`, `while`, `case`, `catch` et `?:`. |
| Référence, convention **étendue** | Comme la classique, plus 1 pour chaque `&&` et `\|\|`. |
| Joern | Calculée sur son graphe complet : arêtes − nœuds + 2. |
| retro-doc | La valeur fournie dans son export. |

La valeur d'un outil est jugée conforme si elle est égale à l'une des deux conventions.

## 4. Texte des points du CFG

*Codé dans : `compare.py`, fonction `label_check`.*

Chaque point du CFG est classé dans l'une des catégories suivantes :

| Catégorie | Signification |
|---|---|
| **fidèle** | Son texte respecte la règle du § 1 pour l'instruction de sa ligne. |
| **élément implicite rendu explicite** | L'outil écrit ce que le code sous-entend : `this`, `Classe.champ` pour un champ statique, ou une déclaration multiple découpée. |
| **technique** | Un point créé par l'outil sans texte dans le source : variable interne `$idx0`, `<lambda>`, point sans numéro de ligne. |
| **altéré** | Tous les autres cas. |

## 5. Types d'altérations

*Codé dans : `report.py`, fonction `text_alteration_kind`.*

Les textes jugés faux (instructions de l'AST et points du CFG) sont classés automatiquement, par
la première règle qui s'applique :

1. sous-expression remplacée par un mot générique (`BinaryOperation`…) ;
2. affectation composée perdue (`x += y` devenu `x = y`) ;
3. nom d'objet ou de classe remplacé par `str.` ;
4. nombre transformé en texte (`0` devenu `"0"`) ;
5. indice de tableau perdu ;
6. négation `!` perdue ;
7. autre différence.

## 6. Verdict

*Codé dans : `report.py`, liste `CRITERIA`.*

Les sections 1 à 4 ne donnent pas de résultat final : elles classent chaque élément (correct,
faux, manquant…) et produisent des compteurs. Le verdict reprend 8 de ces compteurs et compare
les deux outils critère par critère :

| Critère | Règles utilisées | Le meilleur est celui qui a la valeur… |
|---|---|---|
| Informations d'AST fournies | § 2, liste des informations examinées. On compte celles que l'outil fournit, qu'elles soient correctes ou fausses. Aucune règle de correction n'est appliquée, donc le § 1 n'intervient pas. | la plus élevée |
| Informations d'AST fournies et correctes | § 2, règles de correction, et § 1 pour le texte des instructions. On ne compte que les informations correctes. | la plus élevée |
| Méthodes ayant un CFG | § 3 | la plus élevée |
| Enchaînements de référence retrouvés | § 3.1, classement **correct** | la plus élevée |
| Enchaînements impossibles | § 3.1, classement **impossible** | **la plus faible** |
| CFG entièrement corrects | § 3.1, définition de « entièrement correct » | la plus élevée |
| Textes de points altérés | § 4, catégorie **altéré**, avec la règle du § 1 | **la plus faible** |
| Complexités conformes à une convention | § 3.2 | la plus élevée |

L'écart entre les deux premiers critères est le nombre d'informations d'AST fausses.

Le § 5 (types d'altérations) n'entre dans aucun critère : il sert seulement à expliquer les
erreurs dans le rapport.

Pour chaque critère, l'outil qui a la meilleure valeur gagne le critère. Si les deux valeurs
sont égales, le critère est compté comme une égalité. Le rapport indique combien de critères
chaque outil remporte, par exemple : « Joern est meilleur sur 5 critères, retro-doc sur 2,
égalité sur 1 ».

Ce décompte n'utilise **aucune pondération** : tous les critères ont le même poids. **L'écart
entre les valeurs n'est pas pris en compte** : gagner un critère de peu ou de beaucoup rapporte
la même chose.
