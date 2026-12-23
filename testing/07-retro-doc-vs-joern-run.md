# Comparaison retro-doc / Joern — 3. Lancer la comparaison

Précédent : [2. Règles de jugement et métriques](06-retro-doc-vs-joern-rules.md) ·
Suivant : [4. Lire les résultats](08-retro-doc-vs-joern-results.md)

## 1. Prérequis

| Élément | Version exigée | Emplacement utilisé | Variable pour le changer |
|---|---|---|---|
| Joern (installation : [guide 3](03-joern.md)) | **4.0.697** | `C:\Developpement\Joern-cli` | `JOERN_HOME` |
| JDK Java (`javac`, `javap`) | **21** (version majeure) | dans le `PATH` | — |
| Python 3, sans bibliothèque supplémentaire | — | dans le `PATH` | — |
| Git Bash (Windows) | — | — | — |
| Projet de test | — | `testing/repos_test/JavaTest` | `JAVATEST_SRC` |
| Export retro-doc du projet (produit selon le [guide 2](02-export-graphs.md)) | — | `testing/graphs_exports/results/by-retro-doc/JavaTest` | `RETRO_DOC_EXPORT` |

Les versions de Joern et de `javac` sont **figées** (voir le
[fichier 5](05-retro-doc-vs-joern-method.md#7-versions-figées)) : si celles qui sont installées
diffèrent, la commande s'arrête avant de toucher à quoi que ce soit.

## 2. Une seule commande

Depuis Git Bash, dans le dossier `testing/comparison` :

```bash
bash scripts/run_all.sh
```

> **Attention.** La commande **supprime** `comparison/results/` et
> `graphs_exports/results/by-joern/`, puis les régénère entièrement.

Depuis PowerShell (par exemple avec le venv Python déjà activé), dans le même dossier :

```powershell
& "C:\Program Files\Git\bin\bash.exe" scripts/run_all.sh
```

Git Bash hérite alors du `PATH` de PowerShell, donc du `python` du venv.

> **Pièges sous PowerShell.**
> - `.\scripts\run_all.sh` ne lance **pas** le script : Windows ouvre le fichier avec le
>   programme associé à l'extension `.sh`, et rien ne s'affiche.
> - `bash scripts/run_all.sh` peut appeler le bash de **WSL** (`C:\Windows\System32\bash.exe`)
>   au lieu de Git Bash. Le script échoue alors, car `cygpath` et les chemins `/c/...` n'y
>   existent pas. `Get-Command bash` indique lequel est utilisé.

Si un emplacement diffère, il suffit de le préciser devant la commande, par exemple (Git Bash) :

```bash
JOERN_HOME=/c/joern/joern-cli bash scripts/run_all.sh
```

ou, depuis PowerShell :

```powershell
$env:JOERN_HOME = "/c/joern/joern-cli"; & "C:\Program Files\Git\bin\bash.exe" scripts/run_all.sh
```

> **Windows.** Sous Git Bash, les commandes Joern sans extension (`joern-parse`…) échouent. Le
> script appelle donc les versions `.bat` avec des chemins Windows complets.

La commande se termine avec le **code 0** si tout s'est bien passé, avec le **code 1** si les
versions ne sont pas les bonnes ou si un contrôle de cohérence a échoué (§ 4).

## 3. Ce que fait la commande, étape par étape

| Étape | Commande exécutée | Produit |
|---|---|---|
| 0 | Vérification des versions de Joern et de `javac` ; arrêt immédiat si elles diffèrent | — |
| 1 | Suppression de `results/`, relevé des versions des outils | `results/versions.txt` |
| 2 | `joern-parse.bat <projet> --language javasrc` | `results/joern/cpg.bin` |
| 3 | `joern-export.bat --repr ast --format dot`, puis `--repr cfg` | `results/joern/ast_dot/`, `results/joern/cfg_dot/` |
| 4 | `joern-export.bat --repr all --format graphson` | `results/joern/graphson/export.json` |
| 5 | Suppression de l'ancien dossier, puis `python ../graphs_exports/scripts/export_graphs_joern.py` | `graphs_exports/results/by-joern/` (copie pour lecture humaine, au même format que l'export retro-doc, non utilisée par la comparaison) |
| 6 | `javac -g -parameters` dans un dossier temporaire, puis `javap -p -v -c -l` pour chaque classe | `results/reference/javap/` |
| 7 | `python scripts/compare.py` : jugement de chaque information et contrôles de cohérence | `results/analysis/results.json` |
| 8 | `python scripts/metrics.py` : **phase de test** (précision, rappel, F-mesure, inclusion) | `results/analysis/metrics.json` |
| 9 | `python scripts/report.py` : rapport | `results/analysis/report.md` |

Les chemins `results/` sont relatifs à `testing/comparison/`. Le détail de chaque fichier produit
est dans le [fichier 8](08-retro-doc-vs-joern-results.md).

## 4. Contrôles automatiques

Aucun contrôle n'est fait par une personne. Deux garde-fous automatiques protègent les résultats :

**La vérification des versions** (étape 0). Avec Joern, `javac` et l'export retro-doc fixés, le
comparateur donne toujours le même résultat.

**Les contrôles de cohérence**, faits par `compare.py`. Ils sont **génériques** : ils doivent
être vrais pour n'importe quel projet, et pour chaque fichier, classe ou méthode. Ils vérifient
que :

- chaque fichier Java a été compilé en au moins une classe ;
- chaque ligne citée par le bytecode contient du code dans le source ;
- Joern a analysé chaque fichier Java, et l'export retro-doc couvre chaque fichier Java ;
- chaque étape du CFG de référence se trouve dans sa méthode ;
- chaque CFG de référence a au moins un chemin vers la sortie.

Si un contrôle échoue, le rapport est quand même écrit, mais avec un **avertissement en tête**
et le détail de l'échec dans sa section 1, et la commande se termine avec le code 1. Les
résultats ne doivent pas être utilisés avant d'avoir compris la cause (export retro-doc
incomplet, projet qui ne compile pas…).

## 5. Changer de version de Joern ou de javac

Pour faire porter l'étude sur une autre version :

1. installer la nouvelle version ;
2. lancer la comparaison en précisant les versions attendues, par exemple :
   `EXPECTED_JOERN_VERSION=4.0.700 bash scripts/run_all.sh` (ou `EXPECTED_JAVAC_VERSION=25`) ;
3. comparer le nouveau `report.md` à l'ancien. Un écart important sur une famille, en
   particulier un outil qui passe à « non fourni » sur tout un type d'information, signale
   souvent un **changement de format** des fichiers de l'outil, que les scripts ne savent pas
   encore lire, plutôt qu'un vrai changement de qualité ;
4. une fois les résultats compris, inscrire les nouvelles versions par défaut en tête de
   `scripts/run_all.sh` et dans le tableau du § 1.

## 6. Reproductibilité

Deux exécutions successives produisent des fichiers identiques octet par octet, à deux
exceptions près : `cpg.bin` et `export.json`, les fichiers internes de Joern, changent à chaque
exécution. Leur contenu est cependant équivalent : tous les fichiers qui en sont tirés sont
identiques (DOT, `by-joern`, `results.json`, `metrics.json`, `report.md`).

## 7. Les scripts

Dans `testing/comparison/scripts/`, sauf mention contraire. Les scripts sont rédigés en anglais
(noms, commentaires, messages).

| Script | Étape | Ce qu'il fait | Lit | Écrit |
|---|---|---|---|---|
| `run_all.sh` | toutes | Le seul script à lancer. Vérifie les versions, vide les dossiers de sortie, lance Joern, `javac`, `javap` et les scripts Python dans l'ordre du § 3. | — | tout `results/`, `by-joern/` |
| `config.py` | — | Définit les emplacements des entrées (modifiables par variables d'environnement) et des sorties. | — | — |
| `joern_graph.py` | — | Charge le graphe complet de Joern et permet de le parcourir : nœuds par type, enfants, parent, méthodes du projet. | `graphson/export.json` | — |
| `java_reference.py` | — | **Source** : début et fin des méthodes, lignes portant une instruction, première ligne d'une instruction sur plusieurs lignes, complexité cyclomatique. **Bytecode** : déclarations exactes et plan de circulation de chaque méthode. Contient aussi la règle commune de mise au même niveau des CFG. | sources, `javap/` | — |
| `testing/graphs_exports/scripts/export_graphs_joern.py` | 5 | Range les AST et CFG de Joern comme l'export retro-doc. Rangé à côté de `export_graphs_retro-doc.py` ; utilise `config.py` et `joern_graph.py`. | `graphson/export.json` | `by-joern/` |
| `compare.py` | 7 | Applique les [règles de jugement](06-retro-doc-vs-joern-rules.md) à chaque information d'AST et à chaque CFG, et fait les contrôles de cohérence (§ 4). | `export.json`, `javap/`, sources, export retro-doc | `results.json` |
| `metrics.py` | 8 | Calcule les [métriques](06-retro-doc-vs-joern-rules.md#6-métriques) : VP, FP, FN, précision, rappel, F-mesure par famille et par type d'information d'AST, taux d'inclusion, conclusions. | `results.json` | `metrics.json` |
| `report.py` | 9 | Met en forme tous les tableaux, listes et conclusions. | `results.json`, `metrics.json`, sources, `results/joern/` | `report.md` |
