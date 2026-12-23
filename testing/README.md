# Testing

Guides pour lancer Retro-Doc en local, exporter les graphes générés et les comparer avec Joern.

## Sommaire

| # | Guide | Contenu |
|---|---|---|
| 1 | [Lancer Retro-Doc en local](01-local-testing.md) | Configurer les `.env`, démarrer MongoDB, Gotenberg et Azurite, puis lancer le worker (port 7071), le backend (port 8000) et le front (port 4200). |
| 2 | [Exporter les graphes AST / CFG / DFG](02-export-graphs.md) | Trouver l'`_id` du dépôt analysé dans MongoDB, puis exporter ses graphes en JSON avec [`graphs_exports/scripts/export_graphs_retro-doc.py`](graphs_exports/scripts/export_graphs_retro-doc.py). |
| 3 | [Joern](03-joern.md) | Présentation de Joern, installation sous Windows, création du CPG, export des graphes avec `joern-export` et visualisation des fichiers DOT. |
| 4 | [Bug Windows : `joern cpg.bin`](04-joern-bug-windows.md) | Pourquoi `joern <chemin\vers\cpg.bin>` plante au démarrage sous Windows, comment contourner le problème et utiliser la version corrigée. |
| 5 | [Comparaison retro-doc / Joern : objectif et méthode](05-retro-doc-vs-joern-method.md) | Les trois questions posées, la référence indépendante (`javac` + source), les cinq familles comparées, la mise au même niveau des CFG, les versions figées, les limites. |
| 6 | [Comparaison : règles de jugement et métriques](06-retro-doc-vs-joern-rules.md) | Comment chaque texte, information d'AST, enchaînement de CFG et complexité est jugé, puis comment sont calculés précision, rappel, F-mesure et taux d'inclusion. Récapitulatif des choix de méthode : ce qui a été choisi, pourquoi, et quel outil en profite. |
| 7 | [Comparaison : lancer](07-retro-doc-vs-joern-run.md) | Versions exigées, la commande unique `run_all.sh`, ses étapes, les contrôles automatiques, le changement de version, le rôle de chaque script. |
| 8 | [Comparaison : lire les résultats](08-retro-doc-vs-joern-results.md) | Fichiers produits, sections du rapport (dont le verdict « quel outil est meilleur sur quoi »), structure de `results.json` et `metrics.json`, copie `by-joern/`. |

## Autres contenus du dossier

- [`repos_test/JavaTest/`](repos_test/JavaTest/) : petit projet Java (packages `math` et `geometry`) qui sert de dépôt de test.
- [`comparison/`](comparison/) : la comparaison retro-doc / Joern (guides 5 à 8) :
  - [`scripts/`](comparison/scripts/) : `run_all.sh` et les scripts Python qu'il enchaîne (rôle de chacun : [guide 7](07-retro-doc-vs-joern-run.md)) ;
  - [`results/`](comparison/results/) : tout ce que produit `run_all.sh` (`versions.txt`, `joern/`, `reference/`, `analysis/`), dont le rapport final [`analysis/report.md`](comparison/results/analysis/report.md) (détail : [guide 8](08-retro-doc-vs-joern-results.md)).
- [`graphs_exports/`](graphs_exports/) : export des graphes (AST, CFG, etc.), organisé comme [`comparison/`](comparison/) :
  - [`scripts/`](graphs_exports/scripts/) : les deux scripts d'export, qui écrivent dans `graphs_exports/results/` :
    - [`export_graphs_retro-doc.py`](graphs_exports/scripts/export_graphs_retro-doc.py) : export des graphes retro-doc depuis MongoDB (voir le guide 2) ;
    - [`export_graphs_joern.py`](graphs_exports/scripts/export_graphs_joern.py) : graphes Joern rangés comme l'export retro-doc, pour lecture côte à côte uniquement (voir le [guide 8](08-retro-doc-vs-joern-results.md#22-la-copie-testinggraphs_exportsresultsby-joern)).
  - [`results/`](graphs_exports/results/) : graphes exportés, rangés par outil, puis par fichier source :
    - [`by-retro-doc/`](graphs_exports/results/by-retro-doc/) : produit par `graphs_exports/scripts/export_graphs_retro-doc.py` ;
    - [`by-joern/`](graphs_exports/results/by-joern/) : produit par `graphs_exports/scripts/export_graphs_joern.py`. Simple copie des graphes Joern au même format que `by-retro-doc/`, pour les comparer à l'œil si besoin. La comparaison automatique ne l'utilise pas : elle lit directement le graphe complet de Joern (`comparison/results/joern/graphson/export.json`).
