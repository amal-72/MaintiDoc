# Bilan de progression

## V1

La chaîne RAG historique délègue désormais au parcours commun de l'agent.
Les citations structurées associent les références reconnues à des passages
du contexte. Une référence reconnue ne démontre pas à elle seule la justesse
de chaque affirmation.

Un essai réel sur la question d'amorçage a produit deux citations et les pages
30 et 32. Dans Streamlit, une première réponse a été refusée. Après passage à
une sortie structurée, la même question a donné une réponse avec pages sources.
Le refus hors corpus et l'analyse photo avec clarification ont aussi été observés.
La stabilité reste à mesurer sur un ensemble représentatif.

L'OCR réel de la page 80 de siemens-1pl6.pdf n'a pas abouti faute de
Tesseract et de données linguistiques disponibles.

## V2

La recherche de figures combine désormais CLIP et la recherche textuelle
des légendes par fusion des rangs. Une recherche réelle a retourné deux
figures. Les métriques historiques sur 150 recherches restent celles de
benchmark_resultats.json, avant cette nouvelle fusion.

La comparaison historique donne nDCG@5 de 0,439 à 0,549 et MRR@10 de
0,413 à 0,516. Ce sont des mesures de recherche extractive. Aucun reranker
adapté n'a été entraîné, faute de données vérifiées suffisantes.

## V3

Les composants LangGraph et MCP sont présents. Une tentative réelle de
consultation MCP a retourné « Acces refuse ». La consultation et le
workflow complet restent à valider dans l'environnement prévu.

## V4

Le client Telegram utilise maintenant FastAPI pour les questions, les
photos, l'historique et les tickets ouverts. La préparation et la décision
sur les brouillons restent locales au bot. Aucun nouvel essai Telegram réel
n'a été exécuté.

La configuration Compose a été validée. La construction des images a échoué
sur un délai de connexion au registre Docker Hub.

## Tests

22 tests unitaires réussis. Plusieurs utilisent des composants simulés.
La fusion de figures et une réponse documentaire ont aussi été essayées
avec les services locaux réels.

## Publication

Branche locale observée : etape3-agent. Les modifications restent locales.
Des commits locaux ont été créés avec le nom Amal Jawhari. L'adresse Git
configurée correspond à celle d'un commit public existant attribué à amal-72.
Le statut actuel de vérification de l'adresse dans le compte n'a pas été
consulté. Aucun push n'a été réalisé. Les données de corpus et les réponses
de démonstration restent hors des commits.
Les contrôles de cybersécurité demandés ne font pas partie des travaux réalisés.


## Essai dans l'interface

Streamlit a été ouvert sur http://localhost:8501. Les onglets Assistant,
Base de connaissances, Architecture et Photo ont été consultés. La question
sur l'amorçage a affiché les pages sources après correction. La question
sur la pizza a été refusée. La photo test.jpg a conduit à une demande de
plaque signalétique. Le test de préparation du brouillon LangGraph utilise
des consultations simulées.

## Mise à jour des quatre étapes

- V1 — Parcours documentaire observé dans Streamlit avec citations et refus hors corpus.
- V2 — Fusion multimodale essayée. OCR réel indisponible sans Tesseract. Aucun fine-tuning réalisé faute de données vérifiées suffisantes.
- V3 — Consultation et annulation d'un brouillon observées dans Streamlit. Le test complet sur base temporaire échoue sur un refus de consultation. La création réelle reste à valider.
- V4 — Préparation et décision des tickets exposées par FastAPI et utilisées par le client Telegram. Les 23 tests unitaires passent, avec des composants simulés. Aucun nouvel échange Telegram réel validé. La construction Docker reste bloquée par un délai de connexion au registre.

Les données de benchmark locales restent hors des commits.
