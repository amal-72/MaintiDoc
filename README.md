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
- Le bot appelle les fonctions Python directement, sans passer par FastAPI.
- Reranker non adapte, pas de metriques nDCG@5 / MRR@10.
- Application non conteneurisee, pas d'evaluation sur 150 scenarios.
- Reponses lentes (environ 2 min par question, 4 min par photo dans le bot).
- Voir aussi limites.md.
  

Le corpus PDF et users.json ne sont pas inclus et doivent etre ajoutes localement.
