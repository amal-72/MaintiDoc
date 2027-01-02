# Automatisation des exemples V2

## Résultat

Le pipeline a extrait 912 candidats et retenu 800 couples question-passage distincts, issus de 32 manuels locaux. Il utilise des règles de formulation, puis un cross-encoder local qui compare chaque passage à trois passages concurrents. Le seuil de marge est de 0,25 sur les scores bruts.

Les labels sont automatiques. Ils ne constituent pas une validation technique humaine. Les questions sont souvent génériques, les distracteurs peuvent être imparfaits et des éditions proches peuvent se trouver dans différents ensembles.

Le jeu retenu contient 669 exemples d’entraînement, 39 de validation et 92 de test. La répartition est stable par nom de document. Le pilote a utilisé les 669 exemples d’entraînement pendant une époque. Les 39 exemples de validation n’ont pas servi à sélectionner les paramètres.

## Évaluation

Sur les 92 exemples automatiques réservés, le modèle initial et le modèle adapté obtiennent tous deux 1,000 en nDCG@5 et MRR@10. Le test est facile et dépend de la méthode de construction des labels.

Sur les huit questions naturelles du contrôle précédent, parmi dix passages par question, les résultats sont plus modestes.

| Configuration | nDCG@5 | MRR@10 |
|---|---:|---:|
| Classement lexical | 0,861 | 0,817 |
| Reranker initial | 0,929 | 0,906 |
| Reranker adapté automatique | 0,875 | 0,893 |

Le modèle adapté ne démontre pas de gain sur ce contrôle. Le modèle initial reste utilisé par l’application. Le modèle expérimental se trouve dans `models/reranker-v2-auto`.

## Reproduction locale

Avec les PDF du corpus et le modèle de base déjà disponible dans le cache local, lancer les commandes suivantes dans un environnement Python du projet.

```powershell
python -B auto_v2_extractif.py
python -B rank_v2_auto.py
python -B train_v2_pilot.py --automatic --data dataset/v2_auto_final_positifs.jsonl --output models/reranker-v2-auto
```

Les scripts refusent d’écraser les sorties existantes. Les données et les poids restent locaux. Pour une validation finale conforme à la feuille de route, faire relire un échantillon représentatif et constituer les 800 à 1 500 exemples vérifiés humainement. Une évaluation indépendante sur des questions réelles reste nécessaire.
