# Comparaison retro-doc / Joern — 3. Contrôle du comparateur

Précédent : [2. Règles de jugement](06-retro-doc-vs-joern-rules.md) ·
Suivant : [4. Lancer la comparaison](08-retro-doc-vs-joern-run.md)

Les verdicts sont produits par un programme. Pour pouvoir s'y fier, ce programme est lui-même
contrôlé à trois niveaux, du plus général au plus précis :

| Niveau | Question posée | Automatique ? | Où en lire le résultat |
|---|---|---|---|
| [1. Contrôles de cohérence](#1-contrôles-de-cohérence) | Les entrées et la référence sont-elles complètes et cohérentes ? | oui | `report.md`, section 1.1 |
| [2. Tests sur cas connus](#2-tests-sur-des-cas-connus) | Le comparateur arrive-t-il à la bonne conclusion sur des cas vérifiés à la main ? | oui | `report.md`, section 1.2 |
| [3. Fiche de relecture](#3-fiche-de-relecture-humaine) | Le comparateur juge-t-il bien des cas qu'on n'a pas prévus ? | non, humain | `review_sheet.md` |

---

## 1. Contrôles de cohérence

Faits par `compare.py`. Ils sont **génériques** : ils doivent être vrais pour n'importe quel
projet, et pour chaque fichier, classe ou méthode. Ils vérifient par exemple que :

- chaque fichier Java a été compilé en au moins une classe ;
- chaque ligne citée par le bytecode contient du code dans le source ;
- Joern a analysé chaque fichier Java, et l'export retro-doc couvre chaque fichier Java ;
- chaque étape du CFG de référence se trouve dans sa méthode ;
- chaque CFG de référence a au moins un chemin vers la sortie.

Ils garantissent que les entrées sont valables, mais ne disent pas si le comparateur **juge**
correctement. C'est le rôle des tests.

## 2. Tests sur des cas connus

Faits par `tests.py`. Ils vérifient, sur des endroits précis du code de `JavaTest`, que le
comparateur arrive à la conclusion attendue.

**D'où viennent les valeurs attendues.** Elles ont été établies une fois, en lisant le code Java
et son bytecode, pendant la mise au point de la première version de l'outil
(`testing/comparison-beta/scripts/verify.py`). Elles sont écrites dans le script et revérifiées
automatiquement à chaque exécution. Elles ne produisent aucun résultat de l'étude : le rapport
n'en retient que « réussi » ou « échoué ».

| Famille | Ce qui est vérifié | Exemples |
|---|---|---|
| Référence (6 tests) | La référence tirée du bytecode correspond au code source | 17 types et 121 méthodes ; le CFG de `gcd` est exactement celui qu'on lit dans le code ; la relance d'erreur générée par `javac` pour un `finally` n'est pas exigée |
| Vraies erreurs de retro-doc (14 tests) | Des erreurs de retro-doc vérifiées dans le code sont bien détectées, et Joern n'est pas accusé à tort | l'arête 44 → 47 de `gcd` est impossible ; `e >>= 1` noté `e = 1` est faux ; le corps du `do … while` de `sqrtNewton` est manquant ; le texte `if (swapped)` pour `if (!swapped)` est altéré ; aucun texte de Joern n'est altéré |
| Faux positifs corrigés (8 tests) | Des cas jugés faux à tort pendant la mise au point restent jugés corrects | instruction écrite sur plusieurs lignes ; `this.` ajouté par Joern ; `double previous;` (déclaration sans valeur) ; une seule information correcte de retro-doc absente de Joern (`default`) |
| Tolérance de forme (5 tests) | Les réécritures neutres sont acceptées, les altérations refusées | `List` pour `List<Shape>` accepté ; `str.abs` pour `Math.abs` refusé |

La première version comptait 36 tests. Les 3 qui ne figurent pas ici sont devenus des contrôles
de cohérence génériques (§ 1) : chaque ligne exécutée existe dans le source, chaque étape de la
référence est dans sa méthode, chaque méthode a un chemin vers la sortie.

**Les tests sont propres à `JavaTest`.** Pour un autre projet (`JAVATEST_SRC`), ils sont notés
« non applicables » dans le rapport.

## 3. Fiche de relecture humaine

Les tests ne couvrent que des cas connus à l'avance. La fiche `review_sheet.md` complète ce
contrôle : elle permet à une personne de vérifier le programme sur un **échantillon tiré au
sort**. Elle contient :

- des enchaînements jugés impossibles ;
- des textes d'instructions jugés faux ;
- des textes de points du CFG jugés altérés ;
- des **témoins**, c'est-à-dire des enchaînements jugés corrects, pour vérifier que le
  programme n'approuve pas n'importe quoi.

Le tirage est reproductible : la même graine redonne les mêmes cas. Pour chaque cas, la fiche
montre l'extrait de code et le jugement du programme.

**Comment l'utiliser.**

1. Pour chaque cas, cocher *Confirmed* (confirmé) ou *Disputed* (contesté).
2. Remplir le bilan en fin de fiche.
3. **Conserver la fiche remplie à part** : chaque exécution régénère une fiche vierge.

Cette relecture est la seule étape humaine. Elle ne produit aucun résultat : elle sert à
contrôler le programme.

## 4. En cas d'échec

Si un contrôle de cohérence ou un test échoue :

- le rapport est quand même écrit, mais avec un **avertissement en tête** et le détail de
  l'échec dans sa section 1 ;
- si c'est un test qui échoue, `run_all.sh` se termine en plus avec le code 1.

Les résultats ne doivent pas être utilisés avant d'avoir compris la cause. Causes habituelles :
export retro-doc régénéré, autre version de Joern, ou règle du comparateur modifiée.
