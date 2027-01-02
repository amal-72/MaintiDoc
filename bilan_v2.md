# Bilan expérimental V2

## Résultats obtenus

- L’analyse photo et la recherche multimodale ont été essayées dans le projet.
- Un pilote de fine-tuning a été entraîné localement sur CPU avec 1 000 exemples extractifs issus de 32 manuels. Les exemples sont synthétiques et restent à relire.
- Le découpage par nom de document contient 813 exemples d’entraînement, 68 de validation et 119 de test. Des éditions proches peuvent encore se retrouver dans des ensembles différents.
- Le modèle pilote est sauvegardé dans `models/reranker-v2-pilote`. Son chargement par CrossEncoder et deux prédictions ont réussi.

## Mesures du pilote

| Configuration | nDCG@5 | MRR@10 |
|---|---:|---:|
| Recouvrement lexical | 1,000 | 1,000 |
| Reranker initial | 0,705 | 0,668 |
| Reranker adapté | 1,000 | 1,000 |

Ces mesures portent sur 119 questions synthétiques à trous et des listes contrôlées de passages. Le score parfait du classement lexical montre que le test est trop simple pour démontrer un gain en recherche documentaire réelle. Le pilote ne doit pas être déployé comme modèle validé.

## Validation encore nécessaire

La feuille de route demande 800 à 1 500 exemples vérifiés. Le fichier historique contient deux exemples positifs relus et deux rejets. Huit questions supplémentaires ont été générées localement dans `dataset/v2_essai_relecture.jsonl` et attendent une relecture. Un exemple au moins présente une correspondance douteuse.

La commande suivante permet de reprendre la relecture sans perdre les décisions déjà enregistrées.

```powershell
python -B review_v2.py --input dataset/v2_essai_relecture.jsonl --output dataset/v2_verifies.jsonl
```

Pour produire davantage de propositions locales, utiliser `build_v2_review.py` avec un nouveau fichier de sortie ou reprendre le fichier existant. La génération dépend d’Ollama et peut être longue sur CPU. La validation technique humaine reste nécessaire.

Après constitution du jeu vérifié, entraîner une nouvelle version avec `train_reranker.py --data dataset/v2_verifies.jsonl --output models/reranker-v2-valide --train`. Comparer ensuite les trois configurations sur des questions réelles réservées, avec des passages candidats issus de la recherche documentaire. Les résultats historiques figurent dans `evaluation_nouvelle.md`.

## Reproduction du pilote

```powershell
python -B build_v2_pilot.py --output dataset/v2_pilote_extraction.jsonl
python -B train_v2_pilot.py --output models/reranker-v2-pilote
```

Les fichiers de sortie doivent être absents avant ces commandes. Le modèle de base doit déjà être disponible localement. Les données générées et les poids ne sont pas inclus dans le commit.

## Contrôle complémentaire sur questions naturelles

Douze questions ont été générées sur des documents du test. Une relecture par l’assistant a retenu huit questions et écarté quatre questions insuffisamment justifiées. Cette relecture ne remplace pas une validation technique humaine.

| Configuration | nDCG@5 | MRR@10 |
|---|---:|---:|
| Recouvrement lexical | 0,861 | 0,817 |
| Reranker initial | 0,929 | 0,906 |
| Reranker adapté pilote | 0,875 | 0,889 |

Chaque question a été classée parmi dix passages choisis localement. Ce petit test contrôlé favorise le modèle initial. Le pilote reste expérimental. Aucun changement du modèle utilisé par l’application n’a été effectué.

Le script `evaluate_v2_natural.py` reproduit le calcul à partir des fichiers locaux de questions et de décisions de relecture.
