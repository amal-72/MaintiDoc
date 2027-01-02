# Evaluation documentaire

## Recherche sur 150 pages

Protocole : 150 questions extractives generees depuis le corpus local.
La cible est une paire document-page. Les passages de la meme page sont regroupes.

| Configuration | nDCG@5 | MRR@10 |
|---|---:|---:|
| Recherche dense | 0.439 | 0.413 |
| Reranker initial | 0.549 | 0.516 |

Resultats complets dans benchmark_resultats.json.

## Limites

Les questions reprennent des mots des pages et ne representent pas toutes les
questions posees par les techniciens. Ce test evalue le classement des pages.
Il ne mesure pas la justesse des reponses, l'OCR ou la reconnaissance de photos.

L'evaluation sur les 10 questions filtrees de dataset/juges.jsonl est disponible
separement dans evaluation_nouvelle.md. Seules deux questions positives ont ete
verifiees manuellement dans les donnees actuelles. Aucun reranker adapte n'a ete
entraine.

## Generation

Deux questions extractives ont ete envoyees a l'assistant. Une reponse
mentionne la page cible. Les resultats et durees figurent dans
benchmark_reponses.jsonl. Ce petit essai ne permet pas de conclure sur la
justesse des reponses.

## Deploiement

La configuration Compose a ete validee. La construction des images a echoue
deux fois pendant la recuperation de l'image Python depuis Docker Hub
(delai TLS). Le fonctionnement des conteneurs applicatifs reste a tester.
