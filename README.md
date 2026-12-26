# MaintiDoc : assistant documentaire (Partie I, RAG multimodal agentique)

Application de questions-reponses sur un PDF (texte, images, tableaux), avec
citations de pages, recherche d'images et agent LangChain.

## Architecture
PDF -> LlamaIndex (texte) + PyMuPDF (tableaux, figures) -> embeddings BGE-M3 -> PGVector
Figures -> CLIP (vecteurs) + descriptions par un VLM (qwen2.5vl:3b) indexees
Question -> Streamlit -> agent LangChain (outils search_text / search_images)
        -> qwen2.5:3b via Ollama -> reponse sourcee (pages)

## Prerequis
- Python 3.13, Docker Desktop, Ollama
- Modeles Ollama : `ollama pull qwen2.5:3b` et `ollama pull qwen2.5vl:3b`

## Installation
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
docker compose up -d
```

## Indexation (une seule fois)
Placer le PDF dans `data/attention.pdf`, puis :
```powershell
python run_index.py
python -m ingestion.index_images
```
Si les tables existent deja, les supprimer avant de reindexer (sinon doublons).

## Lancement
```powershell
$env:HF_HUB_OFFLINE = "1"   # evite de retelecharger les modeles
streamlit run app.py
```

## Tests
`test_extract.py`, `test_search.py`, `test_agent.py`.

## Limites connues
- Aucun tableau detecte sur le PDF de demonstration.
- Les figures du PDF sont de basse resolution (donc floues a l'affichage).
- Le filtre de figures est regle sur les pages 3 et 4 de cet article.
- Modele 3B : reponses parfois approximatives, pages parasites dans les sources.
- Fonctionne sur CPU : environ 15 a 40 s par reponse.
