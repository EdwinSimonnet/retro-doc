# Comparaison retro-doc / Joern — 2. Règles de jugement et métriques

Précédent : [1. Objectif et méthode](05-retro-doc-vs-joern-method.md) ·
Suivant : [3. Lancer la comparaison](07-retro-doc-vs-joern-run.md)

Ce fichier explique **comment le programme de comparaison décide** qu'une information donnée par
un outil est juste ou fausse, puis **comment il en tire les métriques** (précision, rappel,
F-mesure, taux d'inclusion).

---

## Vue d'ensemble

Chaque information produite par **Joern** et par **retro-doc** est comparée à la **référence**
(le bytecode produit par `javac` et le code source, voir le
[fichier 5](05-retro-doc-vs-joern-method.md#3-principe--un-arbitre-indépendant)). Ce fichier
donne les règles de cette comparaison.

Le traitement se fait en deux étapes :

```text
 ÉTAPE 1 — Juger chaque information, une par une (sections 1 à 4)          compare.py

   Section 1 — Texte du code : règle commune, ne produit aucun compteur.
   Elle dit si un texte recopié par un outil est fidèle au code.
            │                                                 │
            │ appliquée au texte                              │ appliquée au libellé
            │ des instructions                                │ des points
            ▼                                                 ▼
   ┌──────────────────┐  ┌──────────────────────┐  ┌──────────────────────┐
   │ Section 2 — AST  │  │ Section 3 — CFG      │  │ Section 4 — Texte    │
   │ structure        │  │ étapes, enchaîne-    │  │ des points du CFG    │
   │ du code          │  │ ments, complexité    │  │                      │
   │                  │  │ (aucun texte jugé :  │  │                      │
   │                  │  │ pas de section 1)    │  │                      │
   └────────┬─────────┘  └──────────┬───────────┘  └──────────┬───────────┘
            │                       │                         │
            └───────────────────────┼─────────────────────────┘
                                    │  chaque information reçoit un classement :
                                    │  « correcte », « fausse », « non fournie »,
                                    │  « impossible », « neutre »
                                    ▼
 ÉTAPE 2 — Section 6, Métriques : pour chaque famille et chaque outil,         metrics.py
           vrais positifs, faux positifs, faux négatifs, puis précision,
           rappel, F-mesure ; taux d'inclusion retro-doc → Joern

 En parallèle : Section 5, Types d'altérations = classement des textes faux par type d'erreur.
                Sert à expliquer les erreurs dans le rapport, n'intervient pas dans les métriques.
```

Lecture du schéma :

- Une flèche partant de la section 1 signifie « applique la règle de la section 1 ». Seules les
  sections 2 et 4 jugent du texte recopié du code ; elles sont les seules à l'utiliser.
- La section 3 ne juge aucun texte : elle ne regarde que l'ordre des instructions et la
  complexité. Elle n'utilise donc ni la section 1, ni la section 2.
- Les sections 2, 3 et 4 sont **indépendantes entre elles** : chacune juge un aspect différent et
  fournit ses propres classements aux métriques.

Points importants :

- Les sections 1 à 4 **ne calculent aucun score**. Elles ne font que classer.
- Seule la section 6 calcule les métriques et compare les deux outils.
- Les règles sont **les mêmes pour les deux outils**, avec une seule exception, signalée au § 2
  (et elle avantage retro-doc).
- Ces règles sont des **choix de méthode** : on aurait pu en faire d'autres. Elles sont codées
  dans les scripts de `comparison/scripts/` ; l'emplacement exact est donné en fin de chaque
  section.

| Section | Question à laquelle elle répond | Utilisée par |
|---|---|---|
| [1. Texte du code](#1-texte-du-code) | Ce texte recopie-t-il bien le code ? | § 2 et § 4 |
| [2. AST](#2-ast) | Chaque information de structure est-elle donnée, et juste ? | § 6 |
| [3. CFG](#3-cfg) | Les enchaînements entre instructions sont-ils justes ? La complexité est-elle juste ? | § 6 |
| [4. Texte des points du CFG](#4-texte-des-points-du-cfg) | Le libellé de chaque point du CFG reproduit-il le code ? | § 6 |
| [5. Types d'altérations](#5-types-daltérations) | Quand un texte est faux, de quelle façon l'est-il ? | rapport seulement |
| [6. Métriques](#6-métriques) | Quelle précision, quel rappel, quelle F-mesure pour chaque outil ? Joern retrouve-t-il ce que trouve retro-doc ? | rapport |

---

## 1. Texte du code

**À quoi ça sert.** Les deux outils recopient des morceaux de code (le texte d'une instruction,
le libellé d'un point du CFG). Cette section dit quand une telle recopie est acceptée. C'est une
**règle outil** : elle ne produit aucun compteur seule, elle est appelée par le § 2 et le § 4.

**La règle.** Le texte donné par l'outil est **fidèle** s'il est un **extrait** de
l'instruction telle qu'elle est écrite dans le source. Il peut aussi être plus long et contenir
toute l'instruction : par exemple, pour une boucle, certains outils recopient tout le corps.

On **ne tient pas compte** des petites différences de présentation suivantes :

| Différence ignorée | Exemple accepté |
|---|---|
| Espaces et retours à la ligne | `a=b+1` pour `a = b + 1` |
| Le `;` final | `x = 0` pour `x = 0;` |
| Les paramètres génériques (entre `< >`) | `List` pour `List<Shape>` |
| Le préfixe `this.` | `total = 0` pour `this.total = 0;` |

**Toute autre différence** rend le texte faux. Par exemple, `x = y` pour `x += y;` est faux : ce
n'est pas un extrait du code, et le sens a changé.

*Codé dans : `compare.py`, fonction `text_matches`.*

---

## 2. AST

**À quoi ça sert.** L'AST est le « plan » du programme : classes, méthodes, champs, types,
lignes… Cette section donne la **liste des informations** qu'on attend de chaque outil, et pour
chacune la **règle** qui dit si elle est juste.

### 2.1 Les trois états possibles d'une information

Pour chaque information attendue, chaque outil se retrouve dans **un seul** de ces trois états :

| État | Signification |
|---|---|
| **non fournie** | L'outil ne donne pas cette information. |
| **fournie et correcte** | L'outil la donne et elle respecte la règle. |
| **fournie mais fausse** | L'outil la donne mais elle ne respecte pas la règle. |

Distinguer « non fournie » et « fournie mais fausse » est important : un outil qui ne dit rien
n'est pas jugé comme un outil qui se trompe : une information fausse baisse la précision **et**
le rappel, une information non fournie ne baisse que le rappel (voir § 6).

### 2.2 Les règles, information par information

Rappel de vocabulaire :

- **modificateurs** : les mots-clés placés devant une déclaration (`public`, `private`,
  `static`, `final`, `abstract`…) ;
- **nom qualifié** : le nom complet avec le paquet (`com.exemple.AbstractShape`), par opposition
  au **nom simple** (`AbstractShape`).

| Information | Quand est-elle correcte ? | Pourquoi |
|---|---|---|
| **Modificateurs** d'une classe ou d'une méthode | Ils contiennent tous ceux écrits dans le source, et aucun qui serait faux pour le compilateur. | Le compilateur ajoute parfois des mots-clés sous-entendus. Exemple : une méthode d'interface est `abstract` même si ce n'est pas écrit ; un outil qui l'indique n'a pas tort. |
| **Modificateurs** d'un champ | Exactement ceux du source, ni plus ni moins. | Pour les champs, il n'y a pas d'ambiguïté de ce genre. |
| **Types** (retour, paramètres, champs) | Le bon type, sans regarder les génériques. | `java.util.List` est accepté pour `List<Shape>`. |
| **Classe mère et interfaces** | retro-doc : le nom simple suffit. Joern : le nom qualifié exact est exigé. | retro-doc ne fournit que le nom simple. **C'est la seule règle différente entre les deux outils**, et elle avantage retro-doc. |
| **Classe déclarée avec un mauvais nom qualifié** | Elle est quand même comptée comme **présente** si une classe de même nom simple existe dans le même fichier. Son nom qualifié est compté **à part** comme une erreur. | Pour ne pas pénaliser deux fois la même erreur (classe « absente » + nom faux). |
| **Ligne de début** | La ligne de la déclaration, ou celle de sa première annotation (`@Override`…). | Les deux conventions existent ; aucune n'est fausse. |
| **Ligne de fin** | Obligatoirement la ligne de l'accolade fermante `}`. | |
| **Instructions** | Seules les lignes qui portent du code réellement exécuté (d'après le bytecode) sont examinées. Leur texte est jugé avec la règle du § 1. | `double x;` (déclaration sans valeur) ne produit aucun code exécuté : ce n'est pas une instruction. |

### 2.3 Exemple

Une méthode commence ligne 12 et se termine ligne 20 :

| Information | L'outil donne | État | Raison |
|---|---|---|---|
| Ligne de fin | 20 | fournie et correcte | c'est bien la ligne de `}` |
| Ligne de fin | 19 | fournie mais fausse | ce n'est pas la ligne de `}` |
| Ligne de fin | rien | non fournie | |
| Modificateurs d'un champ `private final` | `private` | fournie mais fausse | pour un champ, il faut l'égalité exacte |
| Texte de l'instruction `x += y;` | `x = y` | fournie mais fausse | pas un extrait du code (§ 1) |

*Codé dans : `compare.py`, fonctions `compare_type` (classes et champs) et `compare_method`
(méthodes et instructions).*

---

## 3. CFG

**À quoi ça sert.** Le CFG d'une méthode dit **dans quel ordre** ses instructions peuvent
s'exécuter. Cette section vérifie deux choses : les **enchaînements** (§ 3.1) et la
**complexité cyclomatique** (§ 3.2).

Rappel du [fichier 5](05-retro-doc-vs-joern-method.md#5-ramener-les-cfg-au-même-niveau-de-détail) :
les trois CFG (Joern, retro-doc, référence) ont été ramenés au même niveau de détail. Une
**étape** est une instruction ; un **enchaînement** est un passage possible d'une étape à la
suivante ; chaque méthode a une ENTRÉE et une SORTIE.

### 3.1 Enchaînements

On prend chaque enchaînement et on le compare à ceux du bytecode, qui sert de référence :

| Classement | Signification | Effet sur l'outil |
|---|---|---|
| **correct** | L'enchaînement de l'outil existe aussi dans le bytecode. | Compté comme retrouvé |
| **exceptionnel** | Il n'existe dans le bytecode que comme saut vers un `catch` (en cas d'erreur). | Accepté s'il est présent, pas pénalisé s'il est absent |
| **impossible** | L'outil le dessine, mais il n'existe pas du tout dans le bytecode. | Erreur |
| **manquant** | Il existe dans le bytecode (hors sauts vers un `catch`), mais l'outil ne le dessine pas. | Erreur |

Les sauts vers un `catch` sont seulement « acceptés » parce qu'en théorie presque chaque
instruction peut provoquer une erreur ; exiger tous ces sauts n'aurait pas de sens.

**Exemple.** Soit la méthode :

```java
int abs(int a) {      // ligne 1
    if (a < 0)        // ligne 2
        a = -a;       // ligne 3
    return a;         // ligne 4
}
```

La référence contient : ENTRÉE → 2, 2 → 3 (si `a` est négatif), 2 → 4 (sinon), 3 → 4, 4 → SORTIE.

- Un outil qui dessine 2 → 3 : **correct**.
- Un outil qui dessine 3 → SORTIE : **impossible** (après la ligne 3, on passe forcément par le
  `return` de la ligne 4).
- Un outil qui ne dessine pas 2 → 4 : il lui manque un enchaînement, compté **manquant**.

**Deux cas particuliers :**

- À la fin d'un bloc `finally`, `javac` ajoute de lui-même du code qui relance l'erreur en
  cours. Ce saut n'est écrit nulle part dans le source : il est classé **exceptionnel** (accepté,
  pas exigé).
- retro-doc dessine des flèches marquées `exception` qui partent de la ligne du `try` lui-même,
  et non de l'instruction qui pourrait échouer. Elles ne sont pas exactes, mais pas absurdes non
  plus : elles sont comptées à part, comme **approximatives**, et non comme impossibles.

**CFG entièrement correct.** Le CFG d'une méthode est dit *entièrement correct* s'il ne lui
manque aucune étape (aucune instruction oubliée), aucun enchaînement, et s'il n'a aucun
enchaînement impossible.

*Codé dans : `java_reference.py`, méthode `Method.raw_line_cfg` (enchaînements de référence, y
compris le cas du `finally`) ; `compare.py`, fonctions `joern_cfg_edges` et `retro_cfg_edges`
(lecture des graphes des outils) et `compare_cfg` (classement).*

### 3.2 Complexité cyclomatique

La complexité cyclomatique compte, en gros, le nombre de chemins différents dans une méthode.
Il existe deux façons courantes de la calculer ; les deux sont acceptées :

| Convention | Calcul | Pour la méthode `abs` ci-dessus |
|---|---|---|
| **classique** | 1, plus 1 pour chaque `if`, `for`, `while`, `case`, `catch` et `?:` | 1 + 1 (`if`) = 2 |
| **étendue** | comme la classique, plus 1 pour chaque `&&` et `\|\|` | 2 (pas de `&&` ni de `\|\|`) |

D'où vient la valeur de chaque outil :

- **Joern** ne donne pas cette valeur directement : on la calcule à partir de son graphe avec
  la formule habituelle *nombre de flèches − nombre de points + 2* ;
- **retro-doc** la fournit dans son export : on la prend telle quelle.

La valeur d'un outil est **conforme** si elle est égale à l'une des deux conventions.

*Codé dans : `java_reference.py`, fonction `mccabe` (les deux conventions) ; `compare.py`,
fonction `joern_cfg_edges` (valeur de Joern) et `compare_cfg` (valeur de retro-doc).*

---

## 4. Texte des points du CFG

**À quoi ça sert.** Chaque point d'un CFG porte un libellé (par exemple `a = -a`). Le § 3 ne
regarde que les flèches ; cette section regarde **ce qui est écrit sur les points**.

Chaque point est rangé dans **une** de ces catégories :

| Catégorie | Signification | Exemple | Compté comme erreur ? |
|---|---|---|---|
| **fidèle** | Le libellé respecte la règle du § 1 pour l'instruction de sa ligne. | `a = -a` pour `a = -a;` | non |
| **élément implicite rendu explicite** | L'outil écrit en clair ce que le code sous-entend. | `this` ajouté ; `Compteur.total` pour un champ statique écrit `total` ; `int a = 1, b = 2;` découpé en deux points | non |
| **technique** | Point inventé par l'outil pour ses besoins internes, sans texte correspondant dans le source. | variable interne `$idx0`, `<lambda>`, point sans numéro de ligne | non |
| **altéré** | Tous les autres cas : le libellé ne correspond pas au code. | `x = y` pour `x += y;` | **oui** |

Les deux catégories du milieu ne sont pas des erreurs : l'outil ajoute de l'information, il ne
déforme pas le code.

*Codé dans : `compare.py`, fonction `label_check`.*

---

## 5. Types d'altérations

**À quoi ça sert.** Quand un texte est jugé faux (instruction de l'AST au § 2, ou point
**altéré** au § 4), il est utile de savoir *comment* il a été déformé. Cette section range
automatiquement chaque texte faux dans une famille. On essaie les familles **dans l'ordre** ; la
première qui correspond est retenue :

| # | Famille | Exemple |
|---|---|---|
| 1 | Un morceau d'expression remplacé par un mot générique | `BinaryOperation` à la place de `a + b` |
| 2 | Affectation composée perdue | `x = y` pour `x += y` |
| 3 | Nom d'objet ou de classe remplacé par `str.` | `str.length()` pour `nom.length()` |
| 4 | Nombre transformé en texte | `"0"` pour `0` |
| 5 | Indice de tableau perdu | `tab` pour `tab[i]` |
| 6 | Négation `!` perdue | `estVide()` pour `!estVide()` |
| 7 | Autre différence | |

**Cette section ne compte pas dans les métriques.** Elle sert seulement à expliquer les erreurs
dans le rapport.

*Codé dans : `report.py`, fonction `text_alteration_kind`.*

---

## 6. Métriques

**À quoi ça sert.** C'est la **phase de test** : elle transforme les classements des sections 2
à 4 en scores comparables entre les deux outils. C'est ici, et seulement ici, que les deux outils
sont comparés.

### 6.1 Vrais positifs, faux positifs, faux négatifs

Pour chaque **famille** d'éléments et chaque outil, chaque élément est compté dans une case :

- **VP** (vrai positif) : un élément de la référence que l'outil donne **correctement** ;
- **FP** (faux positif) : un élément que l'outil donne mais qui est **faux** ou **impossible**
  d'après la référence ;
- **FN** (faux négatif) : un élément de la référence que l'outil **ne retrouve pas
  correctement** (non fourni, faux, ou méthode pour laquelle l'outil n'a pas de CFG).

Une information fournie mais fausse compte donc à la fois en FP (l'outil a affirmé quelque chose
de faux) et en FN (l'information juste n'a pas été trouvée).

| Famille | Unité | VP | FP | FN | Neutre (ni compté, ni pénalisé) |
|---|---|---|---|---|---|
| **Faits d'AST** (§ 2) | une information | fournie et correcte | fournie mais fausse | non fournie, ou fausse | — |
| **Étapes du CFG** (§ 3.1) | une instruction de la référence | étape présente | étape qui n'existe pas dans la référence | étape absente, ou méthode sans CFG | ENTRÉE et SORTIE (ce ne sont pas des instructions) |
| **Enchaînements du CFG** (§ 3.1) | un enchaînement de la référence | **correct** | **impossible** | **manquant**, ou méthode sans CFG | **exceptionnels** (vers un `catch`) et **approximatifs** (depuis le `try`) |
| **Libellés du CFG** (§ 4) | une instruction de la référence | l'instruction porte au moins un libellé **fidèle** ou **implicite rendu explicite** | chaque libellé **altéré** | instruction sans libellé fidèle, ou méthode sans CFG | libellés **techniques** |
| **Complexité** (§ 3.2) | une méthode | valeur **conforme** | valeur donnée mais non conforme | valeur non conforme ou absente | — |

### 6.2 Précision, rappel, F-mesure

À partir de ces trois nombres, pour chaque famille et chaque outil :

| Mesure | Formule | Ce qu'elle dit |
|---|---|---|
| **Précision** | VP / (VP + FP) | Quand l'outil affirme quelque chose, a-t-il raison ? |
| **Rappel** | VP / (VP + FN) | L'outil trouve-t-il tout ce qu'il y a à trouver ? |
| **F-mesure (F1)** | 2 × précision × rappel / (précision + rappel) | Une seule note qui n'est bonne que si les deux le sont |

Les trois valeurs vont de 0 à 1 (1 = parfait). Si un outil ne fournit rien dans une famille, sa
précision n'est pas définie (notée « – ») et sa F-mesure vaut 0.

**Exemple** (méthode `abs` du § 3.1, 5 enchaînements de référence). Un outil qui dessine
ENTRÉE → 2, 2 → 3, 3 → SORTIE et 4 → SORTIE a 3 VP (ENTRÉE → 2, 2 → 3, 4 → SORTIE), 1 FP
(3 → SORTIE, impossible) et 2 FN (2 → 4 et 3 → 4, manquants). Précision = 3/4 = 0,75 ;
rappel = 3/5 = 0,60 ; F1 = 2 × 0,75 × 0,60 / 1,35 ≈ 0,67.

Le rapport donne aussi :

- les mêmes mesures pour **chaque type d'information d'AST** (modificateurs, lignes de fin,
  texte des instructions…), pour voir où se trouvent les erreurs ;
- la **moyenne des cinq F-mesures** de chaque outil (moyenne « macro » : chaque famille pèse
  autant, quel que soit son nombre d'éléments).

### 6.3 Taux d'inclusion : Joern trouve-t-il ce que trouve retro-doc ?

Pour chaque famille, on prend les éléments que **retro-doc donne correctement** (ses VP) et on
regarde combien sont **aussi donnés correctement par Joern** :

> inclusion retro-doc → Joern = |VP retro-doc ∩ VP Joern| / |VP retro-doc|

Un taux de 100 % signifie que Joern retrouve, juste, tout ce que retro-doc trouve juste. Le
rapport liste **chaque élément** juste chez retro-doc mais absent ou faux chez Joern. Le taux
inverse (Joern → retro-doc) est aussi donné.

### 6.4 Conclusions automatiques

Les phrases de conclusion du rapport sont choisies par des règles fixes, sans intervention
humaine :

| Conclusion | Règle |
|---|---|
| « Joern trouve tout ce que retro-doc trouve correctement » | inclusion retro-doc → Joern = 100 % dans **toutes** les familles. Sinon, le rapport indique le nombre d'exceptions et les familles concernées. |
| « Joern a une meilleure F1 dans : … » | familles où F1 Joern > F1 retro-doc |
| « retro-doc a une meilleure F1 dans : … » | familles où F1 retro-doc > F1 Joern |
| « Même F1 dans : … » | familles où les deux F1 sont égales |

*Codé dans : `metrics.py` (toutes les mesures, écrites dans `metrics.json`) ; `report.py`
(tableaux et phrases de conclusion).*
