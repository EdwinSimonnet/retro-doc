# Comparaison retro-doc / Joern — 1. Objectif et méthode

| # | Fichier | Contenu |
|---|---|---|
| **5** | **Objectif et méthode** (ce fichier) | Ce qu'on cherche à savoir, comment on compare |
| 6 | [Règles de jugement et métriques](06-retro-doc-vs-joern-rules.md) | Comment chaque information est jugée, puis comment on calcule précision, rappel et F-mesure |
| 7 | [Lancer la comparaison](07-retro-doc-vs-joern-run.md) | Versions exigées, commande unique, étapes, contrôles automatiques, scripts |
| 8 | [Lire les résultats](08-retro-doc-vs-joern-results.md) | Fichiers produits, rapport, `metrics.json` |

> **Ces documents ne contiennent aucun résultat.** Ils expliquent ce qui est fait, comment, et
> comment le refaire. Tous les chiffres, tableaux, exemples et conclusions sont dans
> `comparison/results/analysis/report.md`, un fichier écrit entièrement par un programme et
> régénéré à l'identique à chaque exécution. Aucune étape n'est faite à la main ou par un
> assistant : ni le calcul, ni le contrôle, ni la rédaction des conclusions.

---

## 1. Objectif

**retro-doc** produit, pour un dossier de code, des graphes AST, CFG et DFG.

**Joern** est un outil open source qui produit lui aussi des AST et des CFG, ainsi que beaucoup
d'autres graphes.

La comparaison répond à trois questions :

1. produire avec Joern les AST et CFG d'un projet de test ;
2. **Joern trouve-t-il tout ce que retro-doc trouve ?** Mesuré par le **taux d'inclusion** :
   parmi les informations justes chez retro-doc, la part qui est aussi juste chez Joern ;
3. **Joern fait-il mieux que retro-doc ?** Mesuré par la **précision**, le **rappel** et la
   **F-mesure** de chaque outil par rapport à une référence.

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
- **Précision** : parmi ce que l'outil affirme, la part qui est juste. Un outil qui invente des
  informations a une faible précision.
- **Rappel** : parmi ce qu'il fallait trouver, la part que l'outil a trouvée juste. Un outil qui
  oublie des informations a un faible rappel.
- **F-mesure** (F1) : la moyenne harmonique de la précision et du rappel. Elle n'est élevée que
  si les deux le sont.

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

## 4. Déroulement

```text
  Joern ─────────┐
  retro-doc ─────┼──► 1. Jugement : chaque information de chaque outil est      (compare.py)
  Référence ─────┘       classée correcte, fausse, absente ou impossible
                                         │
                                         ▼
                      2. Phase de test : précision, rappel, F-mesure par      (metrics.py)
                         famille, et taux d'inclusion retro-doc → Joern
                                         │
                                         ▼
                      3. Rapport : tableaux, listes et conclusions            (report.py)
                         choisies par des règles fixes
```

## 5. Ce qui est comparé

Les informations sont regroupées en **cinq familles**, chacune notée séparément :

| Famille | Unité comptée | Question |
|---|---|---|
| **Faits d'AST** | une information élémentaire de structure | La structure du code est-elle juste ? |
| **Étapes du CFG** | une instruction | Chaque instruction est-elle présente dans le CFG ? |
| **Enchaînements du CFG** | un passage possible d'une instruction à une autre | L'ordre d'exécution est-il juste ? |
| **Libellés du CFG** | une instruction | Le texte affiché sur le point du CFG reproduit-il le code ? |
| **Complexité cyclomatique** | une méthode | La complexité donnée est-elle juste ? |

### 5.1 Faits d'AST

Le programme relève chaque information élémentaire de structure du projet :

- paquet, imports ;
- pour chaque type : nom, nom qualifié, nature (classe, interface, enum), modificateurs, classe
  mère, interfaces, annotations, lignes de début et de fin, constantes d'enum ;
- pour chaque champ : type, modificateurs, ligne ;
- pour chaque méthode et constructeur : type de retour, nom et type de chaque paramètre,
  modificateurs, annotations, lignes de début et de fin ;
- pour chaque ligne qui porte une instruction : la présence de cette instruction et son texte.

### 5.2 CFG

Pour chaque méthode et chaque constructeur qui contient du code, le programme compare **trois
CFG** : celui de Joern, celui de retro-doc et celui de la référence. Il en tire les étapes, les
enchaînements, les libellés et la complexité.

### 5.3 Ce qui n'est pas comparé

- Les méthodes générées par le compilateur et absentes du source : constructeur par défaut,
  `values()`/`valueOf()` des enums, initialisations statiques, méthodes de pont.
- Le corps d'une lambda, que le compilateur place dans une méthode séparée. Il n'est pas comparé
  comme une méthode, mais la ligne où la lambda est écrite reste une étape de la méthode qui la
  contient.

## 6. Ramener les CFG au même niveau de détail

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

## 7. Versions figées

Les résultats dépendent des versions de Joern et de `javac` : une autre version de Joern peut
produire d'autres graphes, ou les écrire dans un autre format ; une autre version de `javac` peut
compiler autrement certaines constructions. L'étude est donc **figée sur une version de chacun**
(données dans le [fichier 7](07-retro-doc-vs-joern-run.md#1-prérequis)).
`run_all.sh` vérifie ces versions **avant toute autre action** et s'arrête si elles diffèrent.

## 8. Limites de la démarche

- **Un seul projet**, petit et en Java. Les conclusions valent pour ce projet. Un autre projet
  se compare en changeant `JAVATEST_SRC` et `RETRO_DOC_EXPORT` (voir le
  [fichier 7](07-retro-doc-vs-joern-run.md#1-prérequis)).
- **Les CFG sont comparés au niveau de l'instruction**, pas au niveau plus fin de chaque morceau
  d'expression, que retro-doc ne représente pas. Plusieurs instructions écrites sur une même
  ligne comptent pour une seule étape.
- **Les enchaînements vers un `catch` ne sont exigés d'aucun outil.** Ils sont seulement
  acceptés.
- **Les scores dépendent des règles de jugement.** Ces règles sont des choix de méthode : une
  autre règle donnerait d'autres chiffres. Elles sont les mêmes pour les deux outils, sauf trois.
  Chaque choix, sa raison et l'outil qu'il avantage sont récapitulés dans le
  [fichier 6, § 7](06-retro-doc-vs-joern-rules.md#7-récapitulatif-des-choix-de-méthode).
- **La référence dépend du compilateur** `javac` et de l'analyse du source faite par
  `java_reference.py`.
- **L'export retro-doc est pris tel quel.** S'il est régénéré, il faut relancer la comparaison.
- **Le jugement du comparateur n'est pas vérifié par un humain.** Seuls des contrôles de
  cohérence automatiques et génériques sont faits (voir le
  [fichier 7](07-retro-doc-vs-joern-run.md#4-contrôles-automatiques)).
- **Seule l'exactitude est mesurée**, pas la lisibilité des graphes pour un lecteur humain.
- **Le DFG n'est pas comparé** (voir § 1).
