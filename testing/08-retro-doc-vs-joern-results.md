# Comparaison retro-doc / Joern — 4. Lire les résultats

Précédent : [3. Lancer la comparaison](07-retro-doc-vs-joern-run.md)

Tout ce qui est décrit ici est produit par `scripts/run_all.sh` et peut être supprimé sans
risque : une nouvelle exécution le régénère.

## 1. Par où commencer

| Je veux… | Fichier |
|---|---|
| Savoir quel outil est meilleur sur quoi | `results/analysis/report.md`, section Verdict, en tête (§ 3) |
| Les scores et les conclusions | `results/analysis/report.md`, section 2 (§ 3) |
| Savoir ce que Joern ne retrouve pas de retro-doc | `results/analysis/report.md`, section 3 (§ 3) |
| Les scores sous forme exploitable par un programme | `results/analysis/metrics.json` (§ 5) |
| Le jugement d'un cas précis | `results/analysis/results.json` (§ 4) |
| Voir les graphes de Joern | `results/joern/ast_dot/`, `results/joern/cfg_dot/`, ou la copie `by-joern/` (§ 2.2) |

## 2. Les fichiers produits

### 2.1 Le dossier `testing/comparison/results/`

```
results/
├── versions.txt                 versions de Joern, javac et Python utilisées (et versions attendues)
├── joern/                       production de Joern (réponse à la question 1)
│   ├── cpg.bin                  graphe complet, format interne de Joern
│   ├── ast_dot/                 AST natifs, un fichier DOT par méthode
│   ├── cfg_dot/                 CFG natifs, un fichier DOT par méthode
│   └── graphson/export.json     graphe complet en JSON
├── reference/
│   └── javap/                   bytecode de chaque classe, en texte lisible
└── analysis/
    ├── results.json             jugement de chaque information
    ├── metrics.json             précision, rappel, F-mesure, inclusion
    └── report.md                rapport de résultats (en anglais)
```

| Fichier | Contenu | Usage |
|---|---|---|
| `versions.txt` | Versions de Joern, `javac` et Python, versions attendues, chemin du projet | Savoir avec quels outils les résultats ont été obtenus |
| `joern/cpg.bin` | Le *Code Property Graph* : AST, CFG, flot de données, appels… | Rouvrir le graphe dans la console Joern ; point de départ des exports |
| `joern/ast_dot/`, `joern/cfg_dot/` | Les AST et CFG tels que Joern les exporte, sans transformation. Fichiers numérotés ; le nom de la méthode figure sur la première ligne (`digraph "nom"`). Les méthodes de la bibliothèque Java appelées par le projet sont incluses. | Visualisation avec Graphviz |
| `joern/graphson/export.json` | Le graphe complet en JSON, avec toutes les propriétés des nœuds (code, ligne, type…) | **Seule donnée Joern lue par la comparaison** |
| `reference/javap/<Classe>.txt` | Le bytecode d'une classe : déclarations, instructions, sauts, tables des lignes et des exceptions. Une classe interne s'écrit `Externe$Interne.txt`. | Base de la référence ; consultable pour vérifier un cas |
| `analysis/results.json` | Le jugement de chaque information (§ 4) | Source de toutes les métriques |
| `analysis/metrics.json` | Les métriques (§ 5) | Source des tableaux de scores du rapport |
| `analysis/report.md` | **Tous les résultats** (§ 3) | Lecture des résultats |

### 2.2 La copie `testing/graphs_exports/results/by-joern/`

Les graphes de Joern, rangés exactement comme l'export retro-doc voisin (`by-retro-doc/`), pour
ouvrir les deux côte à côte. Pour chaque fichier Java : un `ast.json` (paquet, imports, types,
champs, méthodes et arbre des instructions) et un `cfg/<méthode>.json` par méthode.

> **Copie pour lecture humaine uniquement : aucun résultat n'en dépend.**
> `compare.py` lit directement `results/joern/graphson/export.json`, jamais `by-joern/`, et
> `report.py` se contente de compter ses fichiers pour une ligne d'inventaire. Supprimer ce
> dossier ne change ni `results.json`, ni `metrics.json`, ni les scores du rapport (seul ce
> nombre de fichiers passerait à 0).

## 3. Le rapport `report.md`

Le rapport est écrit en anglais :

| Section du rapport | Contenu |
|---|---|
| Verdict: which tool is better at what | En tête du rapport, une phrase par critère qui nomme l'outil le meilleur (ou l'égalité), choisie par règle fixe à partir de `metrics.json` : score global, F-mesure de chaque famille, F-mesure de chaque type d'information d'AST, compteurs CFG (pour les erreurs, le moins est le mieux). Aucun seuil : le moindre écart désigne un meilleur outil. |
| 0. Inputs and tool versions | Projet analysé, export retro-doc, versions des outils |
| 1. Consistency checks | Contrôles de cohérence (voir [fichier 7](07-retro-doc-vs-joern-run.md#4-contrôles-automatiques)). Un échec est signalé par un avertissement en tête du rapport : les résultats ne doivent alors pas être utilisés. |
| 2. Summary | **Questions 2 et 3** : précision, rappel et F-mesure de chaque outil pour les cinq familles, moyenne des F-mesures, taux d'inclusion dans les deux sens, conclusions choisies par règle |
| 3. Does Joern find what retro-doc finds? | **Question 2** en détail : chaque élément juste chez retro-doc mais absent ou faux chez Joern, famille par famille |
| 4. AST in detail | Scores par type d'information d'AST, informations fournies, informations fausses de chaque outil avec exemples, types d'altérations du texte |
| 5. CFG in detail | Méthodes couvertes, enchaînements (y compris neutres), libellés, complexité, **liste complète** des enchaînements impossibles (faux positifs), des étapes et enchaînements manquants, et des méthodes sans CFG |
| 6. Files produced by Joern | **Question 1** : les fichiers produits par Joern |

**Lire les scores.** Une précision basse signifie que l'outil affirme des choses fausses ; un
rappel bas, qu'il en oublie. La F-mesure résume les deux. Les définitions exactes sont dans le
[fichier 6](06-retro-doc-vs-joern-rules.md#6-métriques).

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
- `joern_present`, `joern_correct`, `retro_present` et `retro_correct` : les jugements.

**Une ligne de `cfg`** :

- `method`, `file` et `lines` : la méthode et son emplacement ;
- `reference` : les étapes et enchaînements attendus, et les deux complexités ;
- `joern` et `retro_doc` : vides si l'outil n'a pas de CFG pour cette méthode. Sinon, les étapes
  et enchaînements corrects, manquants, impossibles et exceptionnels, le classement des textes
  des points (`labels_*`, dont `labels_ok_steps` : les étapes portant un libellé juste) et la
  complexité de l'outil (`cc_tool`).

## 5. Les métriques `metrics.json`

| Partie | Contenu |
|---|---|
| `families` | Une entrée par famille (`ast`, `cfg_steps`, `cfg_edges`, `cfg_labels`, `complexity`) : nombre d'éléments de référence, puis pour `joern` et `retro_doc` les valeurs `tp`, `fp`, `fn` (VP, FP, FN), `precision`, `recall`, `f1` ; `inclusion` (taux dans les deux sens) ; `retro_doc_only` (éléments justes chez retro-doc seulement) ; `joern_only_count` |
| `macro_f1` | Moyenne des F-mesures des cinq familles, par outil |
| `conclusions` | Les résultats des règles de conclusion (familles où chaque outil a la meilleure F1, Joern trouve-t-il tout ce que trouve retro-doc) |
| `ast_detail` | Les mêmes mesures par type d'information d'AST |
| `cfg_counts` | Compteurs bruts des CFG par outil (méthodes couvertes, enchaînements neutres, libellés…) |

Les valeurs sont arrondies à 4 décimales. `null` signifie « non défini » (par exemple une
précision quand l'outil ne fournit rien).
