# MaintiDoc

Assistant documentaire pour techniciens de maintenance (pompes et moteurs électriques).
Réponses sourcées (document et page), droits d'accès par rôle.
Il ne pilote aucun équipement et ne remplace pas un technicien habilité.

## Prérequis
Python 3.13, Docker Desktop, Ollama (`ollama pull qwen2.5:3b`, `ollama pull qwen2.5vl:3b`).

## Installation
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d
```
Les PDF ne sont pas dans Git : les placer dans `data/corpus/pompes` et `data/corpus/moteurs`,
sous les noms listés dans `catalogue.json`. Puis : `python index_corpus.py`.

Le corpus PDF et users.json ne sont pas inclus et doivent etre ajoutes localement.

## Exécution
- Interface : `streamlit run app.py` (rôle fixé par `MAINTIDOC_ROLE`, `technicien` par défaut).
- API : `python -m uvicorn api:app --port 8000`, avec l'en-tête `x-api-key`.
  Les clés sont dans `users.json` (hors Git), au format `{"cle": {"user": "tech1", "role": "technicien"}}`.

## Tests
`python test_rapport.py` produit `rapport_tests.md`.

## Lancement
Prerequis : Docker, Ollama, environnement .venv active.

    docker compose up -d
    $env:MAINTIDOC_ROLE = "technicien"
    streamlit run app.py

Ticket avec approbation (MCP + LangGraph) :

    $env:MAINTIDOC_SECRET = [guid]::NewGuid().ToString()
    python workflow_ticket.py P-101 "Fuite garniture"

Bot Telegram : definir TELEGRAM_TOKEN, MAINTIDOC_TG_ID et MAINTIDOC_SECRET, puis :

    python bot.py

Commandes : /start /ask /history /tickets /create_ticket /approve /cancel, ou photo avec question en legende.

## Limites
- Utilisateurs, roles et historique simules.
- Le bot utilise FastAPI pour les questions, photos et consultations. La préparation et la décision sur les tickets passent encore par le workflow Python local.
- Reranker non adapte ; evaluation indicative du modele initial dans evaluation.md.
- Images applicatives preparees, construction Docker non validee. Evaluation sur 150 recherches extractives uniquement.
- Reponses lentes (environ 2 min par question, 4 min par photo dans le bot).
- Voir aussi limites.md.

## Evaluation documentaire

Tests locaux des metriques, sans service externe

    python -B -m unittest test_ranking_metrics -v

Pour recalculer les scores sur les questions retenues dans dataset/juges.jsonl,
demarrer Qdrant et disposer des modeles BGE-M3 et du reranker en cache, puis lancer

    python eval_rerank.py --output evaluation_nouvelle.md

Le calcul regroupe les passages par document et page. Les anciens scores de
evaluation.md proviennent du calcul precedent. Les deux rapports peuvent donc differer.

## Evaluation documentaire

Les 150 scenarios de dataset/benchmark_documentaire.jsonl sont des recherches
extractives sur des pages du corpus. Ils mesurent la recherche documentaire,
avec des questions construites depuis le texte des pages. Ils ne mesurent pas
la qualite des reponses generees ni celle des photos.

    python -B -m unittest test_ranking_metrics test_training_prep -v
    python evaluate_benchmark.py --output benchmark_resultats_v2.json

Le fichier de sortie doit etre nouveau. Les resultats precedent et suivent
eventuellement des protocoles differents. Utiliser un nom de rapport libre.

## Adaptation du reranker

La preparation utilise les exemples acceptes manuellement dans
dataset/verifies.jsonl. Les documents sont repartis de facon deterministe
entre apprentissage, validation et test. Les exemples negatifs sont tires
d'autres documents et peuvent contenir des reponses pertinentes.

    python train_reranker.py
    pip install -r requirements-training.txt
    python train_reranker.py --train --output models/reranker-v1
    python eval_rerank.py --candidate models/reranker-v1 --dataset dataset/verifies.jsonl --split test --output comparaison.md

L'entrainement exige au moins 800 questions verifiees et des partitions non
vides. Pour une comparaison finale, isoler les documents de test avec la
fonction split_for de train_reranker.py et utiliser uniquement leurs exemples
dans le fichier passe a --dataset.

## Application dans Docker

Avec Docker Desktop et Ollama disponibles sur l'hote

    docker compose -f docker-compose.yml -f docker-compose.override.yml -f compose.app.yml build api streamlit
    docker compose -f docker-compose.yml -f docker-compose.override.yml -f compose.app.yml up -d

L'API est disponible sur le port 8000 et Streamlit sur le port 8501.
Le volume model_cache conserve les modeles. La compilation de l'image
necessite un acces au registre Docker et aux paquets Python.


## Evaluation des reponses

Pour tester la generation sur les scenarios extractifs, avec Ollama et Qdrant
demarres, utiliser la commande suivante. Le traitement peut etre long et reprend
les lignes deja enregistrees dans le fichier de sortie.

    python evaluate_answers.py --limit 2
    python evaluate_answers.py

La sortie indique si la page cible figure dans les citations. Une citation
presente ne garantit pas l'exactitude de la reponse. Une verification humaine
reste necessaire pour evaluer les affirmations.

## Analyse photo via FastAPI

POST /analyze accepte un formulaire multipart avec les champs photo (fichier
image) et question (texte). La reponse contient analyse, reponse, citations,
incertitudes et demande_clarification. Le meme en-tete applicatif que /ask
est utilise.

    python -B -m unittest test_photo_api -v

Le test utilise une analyse simulee et verifie le format HTTP. Le VLM reel
necessite Ollama et le modele configure dans config.py.


## Citations et modèles

L'endpoint /ask renvoie aussi une liste citations contenant source, page et
passage. Les références produites doivent correspondre au contexte transmis au
modèle. Cette vérification établit la présence du passage, sans garantir que
chaque affirmation est justifiée. Une réponse sans référence reconnue est
remplacée par un refus.

MAINTIDOC_LLM_MODEL et MAINTIDOC_VLM_MODEL permettent de sélectionner les
modèles Ollama. OLLAMA_HOST permet de sélectionner l'adresse du service.
HF_HOME peut désigner un cache local accessible. En mode hors ligne, les
modèles doivent déjà être disponibles dans ce cache.

La génération conversationnelle utilise ChatOllama. LlamaIndex utilise
également un objet Ollama configuré pour éviter le modèle simulé implicite.
Voir architecture.md et evaluation_documentaire.md.

## OCR local

Le test réel de la page 80 de siemens-1pl6.pdf a échoué sur cette machine
car Tesseract et ses données linguistiques ne sont pas disponibles.
PyMuPDF nécessite ces composants pour l'OCR. MAINTIDOC_OCR_LANG sélectionne
les langues, par défaut fra+eng. Une fois les données installées, leur
emplacement peut être indiqué par TESSDATA_PREFIX.

    python -B -m unittest test_ocr -v

Ces tests unitaires simulent le moteur OCR. Ils ne valident pas la
reconnaissance sur une page scannée.


## Bot et backend

Démarrer l'API avec \`python -m uvicorn api:app --port 8000\`, puis le bot
avec \`python bot.py\`. Le bot utilise MAINTIDOC_API_URL, par défaut
http://127.0.0.1:8000, et MAINTIDOC_API_KEY pour les appels à l'API.
Les consultations utilisent GET /equipment/{equipment_id}/history et
GET /equipment/{equipment_id}/tickets. La préparation utilise POST /ticket-drafts
et la décision POST /ticket-drafts/{draft_id}/decision.
L'onglet Maintenance de Streamlit propose ces parcours et un test sur base
temporaire. Le test complet doit encore réussir dans cet environnement.

Les tests du client HTTP utilisent un transport simulé. Une session Telegram
réelle reste nécessaire pour valider l'intégration complète.

## Expérimentation V2

Les résultats du pilote, ses limites et les étapes de relecture figurent dans [bilan_v2.md](bilan_v2.md).

## Traitement automatique V2

Le bilan de la génération, du tri et de l’entraînement expérimental figure dans [bilan_v2_auto.md](bilan_v2_auto.md).

## Bilan V2 final

Les résultats corrigés et les limites de la validation automatique figurent dans [bilan_v2_final.md](bilan_v2_final.md).

## Bilan V3

Les essais métier et leurs limites figurent dans [bilan_v3.md](bilan_v3.md).

## Validation Docker et Maintenance

Les résultats observés et les limites restantes figurent dans [bilan_v3.md](bilan_v3.md) et [bilan_v4.md](bilan_v4.md).
