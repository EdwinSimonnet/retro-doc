# Comparaison retro-doc / Joern — 5. Lire les résultats

Précédent : [4. Lancer la comparaison](08-retro-doc-vs-joern-run.md)

Tout ce qui est décrit ici est produit par `scripts/run_all.sh` et peut être supprimé sans
risque : une nouvelle exécution le régénère.

## 1. Par où commencer

| Je veux… | Fichier |
|---|---|
| Les réponses aux trois questions | `results/analysis/report.md` (§ 3) |
| Le verdict d'un cas précis | `results/analysis/results.json` (§ 4) |
| Vérifier le comparateur à la main | `results/analysis/review_sheet.md` ([fichier 7](07-retro-doc-vs-joern-checks.md#3-fiche-de-relecture-humaine)) |
| Voir les graphes de Joern | `results/joern/ast_dot/`, `results/joern/cfg_dot/`, ou la copie `by-joern/` (§ 2.2) |

## 2. Les fichiers produits

### 2.1 Le dossier `testing/comparison/results/`

```
results/
├── versions.txt                 versions de Joern, javac et Python utilisées
├── joern/                       production de Joern (réponse à la question 1)
│   ├── cpg.bin                  graphe complet, format interne de Joern
│   ├── ast_dot/                 AST natifs, un fichier DOT par méthode
│   ├── cfg_dot/                 CFG natifs, un fichier DOT par méthode
│   └── graphson/export.json     graphe complet en JSON
├── reference/
│   └── javap/                   bytecode de chaque classe, en texte lisible
└── analysis/
    ├── results.json             détail de chaque comparaison
    ├── tests.json               résultat des tests du comparateur
    ├── report.md                rapport de résultats (en anglais)
    └── review_sheet.md          fiche de relecture humaine (en anglais)
```

| Fichier | Contenu | Usage |
|---|---|---|
| `versions.txt` | Versions de Joern, `javac` et Python, chemin du projet | Savoir avec quels outils les résultats ont été obtenus |
| `joern/cpg.bin` | Le *Code Property Graph* : AST, CFG, flot de données, appels… | Rouvrir le graphe dans la console Joern ; point de départ des exports |
| `joern/ast_dot/`, `joern/cfg_dot/` | Les AST et CFG tels que Joern les exporte, sans transformation. Fichiers numérotés ; le nom de la méthode figure sur la première ligne (`digraph "nom"`). Les méthodes de la bibliothèque Java appelées par le projet sont incluses. | Visualisation avec Graphviz |
| `joern/graphson/export.json` | Le graphe complet en JSON, avec toutes les propriétés des nœuds (code, ligne, type…) | **Seule donnée Joern lue par la comparaison** |
| `reference/javap/<Classe>.txt` | Le bytecode d'une classe : déclarations, instructions, sauts, tables des lignes et des exceptions. Une classe interne s'écrit `Externe$Interne.txt`. | Base de la référence ; consultable pour vérifier un cas |
| `analysis/results.json` | Le détail de chaque comparaison (§ 4) | Source unique de tous les résultats |
| `analysis/tests.json` | Pour chaque test : famille, intitulé, réussi ou non, détail en cas d'échec | Repris dans la section 1.2 du rapport |
| `analysis/report.md` | **Tous les résultats** (§ 3) | Lecture des résultats |
| `analysis/review_sheet.md` | Un échantillon d'écarts tirés au sort, avec le code concerné et des cases à cocher | Relecture humaine |

### 2.2 La copie `testing/graphs_exports/results/by-joern/`

Les graphes de Joern, rangés exactement comme l'export retro-doc voisin (`by-retro-doc/`), pour
ouvrir les deux côte à côte. Pour chaque fichier Java : un `ast.json` (paquet, imports, types,
champs, méthodes et arbre des instructions) et un `cfg/<méthode>.json` par méthode.

> **Copie pour lecture humaine uniquement : aucun résultat n'en dépend.**
> `compare.py` lit directement `results/joern/graphson/export.json`, jamais `by-joern/`, et
> `report.py` se contente de compter ses fichiers pour une ligne d'inventaire. Supprimer ce
> dossier ne change ni `results.json`, ni les verdicts du rapport (seul ce nombre de fichiers
> passerait à 0).

## 3. Le rapport `report.md`

Le rapport est écrit en anglais et suit les trois questions :

| Section du rapport | Contenu |
|---|---|
| 0. Inputs and tool versions | Projet analysé, export retro-doc, versions des outils |
| 1. Checks | **1.1** contrôles de cohérence, **1.2** tests sur cas connus (voir [fichier 7](07-retro-doc-vs-joern-checks.md)). Un échec est signalé par un avertissement en tête du rapport : les résultats ne doivent alors pas être utilisés. |
| 2. Summary | Les critères du [verdict](06-retro-doc-vs-joern-rules.md#6-verdict), les valeurs des deux outils et le gagnant de chaque critère |
| 3. Step 1 | **Question 1** : les fichiers produits par Joern |
| 4. Step 2 | **Question 2** : pour chaque type d'information fournie par retro-doc, combien sont aussi fournies par Joern, et combien sont correctes chez Joern. Liste de toutes les informations correctes chez retro-doc mais absentes ou fausses chez Joern. |
| 5. Step 3 — AST | **Question 3, AST** : présence et exactitude de chaque type d'information pour les deux outils, informations incorrectes de chaque outil avec exemples, types d'altérations du texte |
| 6. Step 3 — CFG | **Question 3, CFG** : étapes et enchaînements, complexité, textes des points du CFG, puis la **liste complète** des enchaînements impossibles et des éléments manquants, avec la ligne de code concernée |

## 4. Le détail `results.json`

Quatre parties :

| Partie | Contenu |
|---|---|
| `inputs` | Le projet analysé et les entrées utilisées |
| `checks` | Le résultat des contrôles de cohérence |
| `ast` | Une ligne par information comparée |
| `cfg` | Une ligne par méthode |

**Une ligne de `ast`** :

- `category` et `attribute` : la nature de l'information ;
- `item` : l'élément concerné ;
- `reference`, `joern` et `retro_doc` : les trois valeurs (`MISSING` si l'outil ne fournit pas
  l'information) ;
- `joern_present`, `joern_correct`, `retro_present` et `retro_correct` : les verdicts.

**Une ligne de `cfg`** :

- `method`, `file` et `lines` : la méthode et son emplacement ;
- `reference` : les étapes et enchaînements attendus, et les deux complexités ;
- `joern` et `retro_doc` : vides si l'outil n'a pas de CFG pour cette méthode. Sinon, les étapes
  et enchaînements corrects, manquants, impossibles et exceptionnels, le classement des textes
  des points (`labels_*`) et la complexité de l'outil (`cc_tool`).
