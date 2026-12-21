# Comparaison retro-doc / Joern — 1. Objectif et méthode

| # | Fichier | Contenu |
|---|---|---|
| **5** | **Objectif et méthode** (ce fichier) | Ce qu'on cherche à savoir, comment on compare |
| 6 | [Règles de jugement](06-retro-doc-vs-joern-rules.md) | Comment chaque information est jugée correcte ou non |
| 7 | [Contrôle du comparateur](07-retro-doc-vs-joern-checks.md) | Comment on s'assure que le programme de comparaison juge bien |
| 8 | [Lancer la comparaison](08-retro-doc-vs-joern-run.md) | Prérequis, commande unique, étapes, scripts |
| 9 | [Lire les résultats](09-retro-doc-vs-joern-results.md) | Fichiers produits, rapport, fiche de relecture |

> **Ces documents ne contiennent aucun résultat.** Ils expliquent ce qui est fait, comment, et
> comment le refaire. Tous les chiffres, tableaux, exemples et verdicts sont dans
> `comparison/results/analysis/report.md`, un fichier écrit entièrement par un programme et
> régénéré à l'identique à chaque exécution. Aucun résultat ne provient d'une analyse faite à la
> main ou par un assistant.

---

## 1. Objectif

**retro-doc** produit, pour un dossier de code, des graphes AST, CFG et DFG.

**Joern** est un outil open source qui produit lui aussi des AST et des CFG, ainsi que beaucoup
d'autres graphes.

La demande comporte trois questions :

1. produire avec Joern les AST et CFG d'un projet de test ;
2. vérifier que les AST et CFG de Joern contiennent les informations trouvées par retro-doc ;
3. déterminer lesquels sont les meilleurs : ceux de Joern ou ceux de retro-doc.

**Périmètre**

- Le projet de test est `testing/repos_test/JavaTest`, un petit projet **Java**.
- Seuls l'**AST** et le **CFG** sont comparés. Le **DFG** ne l'est pas : Joern n'en produit pas
  directement, mais il en possède un équivalent (les dépendances de données) qui pourrait faire
  l'objet d'une étude similaire.

## 2. Notions

- **AST** (*arbre syntaxique abstrait*) : le **plan** du programme. Il dit quels fichiers,
  classes et méthodes existent, ce que chaque méthode reçoit et renvoie, et quelles instructions
  elle contient.
- **CFG** (*graphe de flot de contrôle*) : le **plan de circulation** d'une méthode. Il dit dans
  quel ordre les instructions peuvent s'exécuter, où le programme choisit un chemin (`if`), où il
  répète (boucles) et où il s'arrête (`return`, `throw`).
- **Bytecode** : la forme compilée d'un programme Java, celle que la machine exécute. Il est
  produit par le compilateur officiel `javac` et peut être lu en clair avec `javap`.
- **Complexité cyclomatique** : le nombre de chemins indépendants dans une méthode. Plus il est
  élevé, plus la méthode est difficile à comprendre et à tester.

## 3. Principe : un arbitre indépendant

Quand deux outils ne sont pas d'accord, il faut un arbitre. Aucun des deux outils n'est pris
comme vérité : chaque information est comparée à une **référence indépendante**, construite à
partir du projet lui-même.

| Source | D'où elle vient |
|---|---|
| **Joern** | Le graphe complet produit par Joern sur le projet. |
| **retro-doc** | L'export JSON existant de retro-doc pour ce projet (voir [guide 2](02-export-graphs.md)). Il est utilisé tel quel et n'est pas régénéré. |
| **Référence** | Le projet compilé par `javac` puis lu avec `javap`, et son code source. |

La référence s'appuie sur deux éléments complémentaires :

- **Le bytecode** donne les déclarations exactes : classes, champs, méthodes, types, paramètres,
  héritage. Il donne aussi **tous les sauts** que la machine peut faire : instruction suivante,
  conditions, boucles, `switch`, `return`, `throw`, passage vers un `catch`. Rapportés aux
  numéros de ligne du code, ces sauts forment le **vrai plan de circulation** de chaque méthode,
  puisque c'est exactement ce qui sera exécuté.
- **Le code source** donne ce que le bytecode ne conserve pas : les mots-clés tels qu'ils sont
  écrits, les annotations, le début et la fin de chaque méthode, le texte des instructions et la
  complexité cyclomatique.

## 4. Ce qui est comparé

### 4.1 AST

Le programme relève chaque information élémentaire de structure du projet :

- paquet, imports ;
- pour chaque type : nom, nom qualifié, nature (classe, interface, enum), modificateurs, classe
  mère, interfaces, annotations, lignes de début et de fin, constantes d'enum ;
- pour chaque champ : type, modificateurs, ligne ;
- pour chaque méthode et constructeur : type de retour, nom et type de chaque paramètre,
  modificateurs, annotations, lignes de début et de fin ;
- pour chaque ligne qui porte une instruction : la présence de cette instruction et son texte.

Pour chaque information, il note la valeur de la référence, celle de Joern et celle de
retro-doc, puis juge chaque outil : **présent** ou absent et, s'il est présent, **correct** ou
non.

### 4.2 CFG

Pour chaque méthode et chaque constructeur qui contient du code, le programme compare **trois
CFG** : celui de Joern, celui de retro-doc et celui de la référence. Il vérifie aussi que le
texte affiché sur chaque point du CFG reproduit bien le code.

### 4.3 Ce qui n'est pas comparé

- Les méthodes générées par le compilateur et absentes du source : constructeur par défaut,
  `values()`/`valueOf()` des enums, initialisations statiques, méthodes de pont.
- Le corps d'une lambda, que le compilateur place dans une méthode séparée. Il n'est pas comparé
  comme une méthode, mais la ligne où la lambda est écrite reste une étape de la méthode qui la
  contient.

## 5. Ramener les CFG au même niveau de détail

Les deux outils ne découpent pas le code au même niveau de détail :

- **Joern** crée un point par morceau d'expression : dans `a = Math.abs(a)`, il crée un point
  pour `a`, un pour `Math`, un pour l'appel et un pour l'affectation ;
- **retro-doc** crée un point par instruction.

Les trois graphes (Joern, retro-doc, référence) sont donc ramenés au même niveau, avec la même
règle pour tous :

- une **étape** par instruction, repérée par sa première ligne : une instruction écrite sur
  plusieurs lignes compte pour une seule étape ;
- les lignes qui ne portent pas d'instruction propre (`}`, `else`, `try`, `catch`, `finally`,
  `do`, ligne de déclaration de la méthode) sont « traversées » : un passage A → `}` → B devient
  A → B ;
- un **enchaînement** est un passage possible d'une étape à une autre. Chaque méthode a en plus
  une ENTRÉE et une SORTIE.

Les règles qui décident ensuite si un enchaînement est correct, manquant ou impossible sont dans
le [fichier 6](06-retro-doc-vs-joern-rules.md#3-cfg).

## 6. Limites de la démarche

- **Un seul projet**, petit et en Java. Les conclusions valent pour ce projet. Un autre projet
  se compare en changeant `JAVATEST_SRC` et `RETRO_DOC_EXPORT` (voir le
  [fichier 8](08-retro-doc-vs-joern-run.md#1-prérequis)).
- **Les CFG sont comparés au niveau de l'instruction**, pas au niveau plus fin de chaque morceau
  d'expression, que retro-doc ne représente pas.
- **Les enchaînements vers un `catch` ne sont exigés d'aucun outil.** Ils sont seulement
  acceptés.
- **La référence dépend du compilateur** `javac`. Sa version est notée dans `versions.txt`.
- **L'export retro-doc est pris tel quel.** S'il est régénéré, il faut relancer la comparaison.
- **Les tests du comparateur ne couvrent que des cas connus** de `JavaTest`. Ils garantissent
  que le comparateur ne se dégrade pas sur ces cas, pas qu'il juge bien tous les autres. C'est le
  rôle de la fiche de relecture (voir le [fichier 7](07-retro-doc-vs-joern-checks.md)).
- **Le DFG n'est pas comparé** (voir § 1).
