# Comparaison retro-doc / Joern — 2. Règles de jugement

Précédent : [1. Objectif et méthode](05-retro-doc-vs-joern-method.md) ·
Suivant : [3. Contrôle du comparateur](07-retro-doc-vs-joern-checks.md)

Ces règles sont des choix de méthode. Elles sont codées dans les scripts de
`comparison/scripts/`. Le fichier et la fonction sont indiqués sous le titre de chaque section,
et résumés dans le tableau ci-dessous. Elles s'appliquent de la même façon aux deux outils, sauf
mention contraire.

| Section | Ce qu'elle juge | Où c'est codé |
|---|---|---|
| [1. Texte du code](#1-texte-du-code) | Un texte fourni par un outil reproduit-il le code ? | `compare.py`, `text_matches` |
| [2. AST](#2-ast) | Chaque information de structure | `compare.py`, `compare_type`, `compare_method` |
| [3. CFG](#3-cfg) | Chaque enchaînement, et la complexité | `java_reference.py`, `compare.py`, `compare_cfg` |
| [4. Texte des points du CFG](#4-texte-des-points-du-cfg) | Le libellé de chaque point du CFG | `compare.py`, `label_check` |
| [5. Types d'altérations](#5-types-daltérations) | Classement des textes faux | `report.py`, `text_alteration_kind` |
| [6. Verdict](#6-verdict) | Quel outil l'emporte | `report.py`, `CRITERIA` |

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

Le rapport compare les deux outils sur une liste fixe de critères :

| Critère | Le meilleur est celui qui a la valeur… |
|---|---|
| Informations d'AST fournies | la plus élevée |
| Informations d'AST fournies et correctes | la plus élevée |
| Méthodes ayant un CFG | la plus élevée |
| Enchaînements de référence retrouvés | la plus élevée |
| Enchaînements impossibles | **la plus faible** |
| CFG entièrement corrects | la plus élevée |
| Textes de points altérés | **la plus faible** |
| Complexités conformes à une convention | la plus élevée |

Le rapport indique combien de critères chaque outil remporte.
