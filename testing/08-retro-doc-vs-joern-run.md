# Comparaison retro-doc / Joern — 4. Lancer la comparaison

Précédent : [3. Contrôle du comparateur](07-retro-doc-vs-joern-checks.md) ·
Suivant : [5. Lire les résultats](09-retro-doc-vs-joern-results.md)

## 1. Prérequis

| Élément | Emplacement utilisé | Variable pour le changer |
|---|---|---|
| Joern (installation : [guide 3](03-joern.md)) | `C:\Developpement\Joern-cli` | `JOERN_HOME` |
| JDK Java 21 (`javac`, `javap`) | dans le `PATH` | — |
| Python 3, sans bibliothèque supplémentaire | dans le `PATH` | — |
| Git Bash (Windows) | — | — |
| Projet de test | `testing/repos_test/JavaTest` | `JAVATEST_SRC` |
| Export retro-doc du projet (produit selon le [guide 2](02-export-graphs.md)) | `testing/graphs_exports/results/by-retro-doc/JavaTest` | `RETRO_DOC_EXPORT` |

## 2. Une seule commande

Depuis Git Bash, dans le dossier `testing/comparison` :

```bash
bash scripts/run_all.sh
```

> **Attention.** La commande **supprime** `comparison/results/` et
> `graphs_exports/results/by-joern/`, puis les régénère entièrement. Une fiche de relecture
> remplie doit être sauvegardée ailleurs avant.

Si un emplacement diffère, il suffit de le préciser devant la commande, par exemple :

```bash
JOERN_HOME=/c/joern/joern-cli bash scripts/run_all.sh
```

> **Windows.** Sous Git Bash, les commandes Joern sans extension (`joern-parse`…) échouent. Le
> script appelle donc les versions `.bat` avec des chemins Windows complets.

## 3. Ce que fait la commande, étape par étape

| Étape | Commande exécutée | Produit |
|---|---|---|
| 0 | Suppression de `results/`, relevé des versions des outils | `results/versions.txt` |
| 1 | `joern-parse.bat <projet> --language javasrc` | `results/joern/cpg.bin` |
| 2 | `joern-export.bat --repr ast --format dot`, puis `--repr cfg` | `results/joern/ast_dot/`, `results/joern/cfg_dot/` |
| 3 | `joern-export.bat --repr all --format graphson` | `results/joern/graphson/export.json` |
| 4 | Suppression de l'ancien dossier, puis `python ../graphs_exports/scripts/export_graphs_joern.py` | `graphs_exports/results/by-joern/` (copie pour lecture humaine, non utilisée par la comparaison) |
| 5 | `javac -g -parameters` dans un dossier temporaire, puis `javap -p -v -c -l` pour chaque classe | `results/reference/javap/` |
| 6 | `python scripts/compare.py` | `results/analysis/results.json` |
| 7 | `python scripts/tests.py` (en cas d'échec, la suite continue mais la commande finit avec le code 1) | `results/analysis/tests.json` |
| 8 | `python scripts/report.py` | `results/analysis/report.md`, `results/analysis/review_sheet.md` |

Les chemins `results/` sont relatifs à `testing/comparison/`. Le détail de chaque fichier produit
est dans le [fichier 9](09-retro-doc-vs-joern-results.md).

## 4. Reproductibilité

Deux exécutions successives produisent des fichiers identiques octet par octet, à deux
exceptions près : `cpg.bin` et `export.json`, les fichiers internes de Joern, changent à chaque
exécution. Leur contenu est cependant équivalent : tous les fichiers qui en sont tirés sont
identiques (DOT, `by-joern`, `results.json`, `tests.json`, `report.md`, `review_sheet.md`).

## 5. Les scripts

Dans `testing/comparison/scripts/`, sauf mention contraire. Les scripts sont rédigés en anglais
(noms, commentaires, messages).

| Script | Étape | Ce qu'il fait | Lit | Écrit |
|---|---|---|---|---|
| `run_all.sh` | toutes | Le seul script à lancer. Vide les dossiers de sortie, lance Joern, `javac`, `javap` et les scripts Python dans l'ordre du § 3. | — | tout `results/`, `by-joern/` |
| `config.py` | — | Définit les emplacements des entrées (modifiables par variables d'environnement) et des sorties. | — | — |
| `joern_graph.py` | — | Charge le graphe complet de Joern et permet de le parcourir : nœuds par type, enfants, parent, méthodes du projet. | `graphson/export.json` | — |
| `java_reference.py` | — | **Source** : début et fin des méthodes, lignes portant une instruction, première ligne d'une instruction sur plusieurs lignes, complexité cyclomatique. **Bytecode** : déclarations exactes et plan de circulation de chaque méthode. Contient aussi la règle commune de mise au même niveau des CFG. | sources, `javap/` | — |
| `testing/graphs_exports/scripts/export_graphs_joern.py` | 4 | Range les AST et CFG de Joern comme l'export retro-doc. Rangé à côté de `export_graphs_retro-doc.py` ; utilise `config.py` et `joern_graph.py`. | `graphson/export.json` | `by-joern/` |
| `compare.py` | 6 | Applique les [règles de jugement](06-retro-doc-vs-joern-rules.md) à chaque information d'AST et à chaque CFG, et fait les [contrôles de cohérence](07-retro-doc-vs-joern-checks.md#1-contrôles-de-cohérence). | `export.json`, `javap/`, sources, export retro-doc | `results.json` |
| `tests.py` | 7 | Vérifie que le comparateur juge correctement des [cas connus](07-retro-doc-vs-joern-checks.md#2-tests-sur-des-cas-connus) de `JavaTest`. Code de sortie 1 si un test échoue. | `results.json`, `javap/` | `tests.json` |
| `report.py` | 8 | Calcule tous les totaux, tableaux, listes et verdicts, reprend le résultat des tests, et tire au sort l'échantillon de la fiche de relecture. | `results.json`, `tests.json`, sources, `results/joern/` | `report.md`, `review_sheet.md` |
