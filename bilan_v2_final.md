# Bilan final du travail expérimental V2

## Livrables réalisés

- Analyse d’images avec le VLM et sortie structurée Pydantic.
- Recherche multimodale avec fusion des classements et reranking.
- Jeu de 800 questions et passages normalisés distincts, issus de 32 manuels. Les labels ont été produits automatiquement.
- Audit des pages sources sans échec de correspondance. Aucun document présent dans plusieurs ensembles. Aucun quasi-doublon inter-ensembles détecté au seuil de Jaccard de 0,75 sur les groupes de quatre mots.
- Fine-tuning local et modèle expérimental sauvegardé dans `models/reranker-v2-final`.
- Comparaison des classements et décision de conserver le reranker initial dans l’application.

## Résultats

Le découpage contient 669 exemples d’entraînement, 38 de validation et 93 de test. Les paramètres sont fixés avant le test. Les 38 exemples de validation ne sont pas utilisés pour choisir les paramètres.

| Contrôle | Configuration | nDCG@5 | MRR@10 |
|---|---|---:|---:|
| 93 exemples automatiques | Lexical | 0,985 | 0,986 |
| 93 exemples automatiques | Initial | 0,996 | 0,995 |
| 93 exemples automatiques | Adapté | 1,000 | 1,000 |
| 8 questions naturelles | Lexical | 0,861 | 0,817 |
| 8 questions naturelles | Initial | 0,929 | 0,906 |
| 8 questions naturelles | Adapté | 0,875 | 0,891 |

Le premier contrôle favorise les questions construites à partir du texte des passages. Le second porte sur huit questions naturelles relues par l’assistant, avec dix passages par question. Il est trop petit pour établir un gain général. Le modèle initial obtient le meilleur résultat sur ce contrôle.

## Photographie réelle

L’analyse de `data/photos/test.jpg` a identifié une pompe et un moteur, avec le texte lisible « FPT » et des anomalies incertaines. Cette lecture seule ne permet pas de garantir l’identification précise du modèle. Le parcours de clarification a également été essayé précédemment dans l’interface.

## Reproduction

Les sorties existantes sont protégées contre l’écrasement. Utiliser un espace local sans les fichiers de sortie ou choisir d’autres chemins avec les options des scripts.

```powershell
python -B auto_v2_extractif.py
python -B rank_v2_auto.py
python -B select_v2_auto.py
python -B audit_v2.py --data dataset/v2_auto_dedup_positifs.jsonl --output dataset/v2_auto_dedup_audit.json
python -B train_v2_pilot.py --automatic --data dataset/v2_auto_dedup_positifs.jsonl --output models/reranker-v2-final
```

Les poids et les jeux restent locaux. Les vérifications automatiques établissent la présence des passages dans les pages et limitent les doublons. Elles ne remplacent pas une validation technique humaine de chaque réponse. Si une validation humaine est requise pour la soutenance, elle reste à obtenir.
