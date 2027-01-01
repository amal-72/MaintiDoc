# Architecture MAINTiDOC

## Parcours documentaire

PyMuPDF extrait le texte, les tableaux et les figures dans ingestion/.
L'OCR intervient sur certaines pages peu textuelles. LlamaIndex découpe les
documents et utilise BGE-M3 pour alimenter Qdrant. Les figures peuvent être
indexées avec CLIP et des légendes produites par le VLM Ollama.

retrieval/ recherche les passages dans Qdrant, applique le cross-encoder et fusionne les classements de figures par rang réciproque.
agent/ sélectionne les outils de recherche avec LangChain et produit la
réponse avec ChatOllama. rag/chain.py fournit une entrée compatible vers ce
même parcours. Les citations structurées indiquent les passages référencés
dans le contexte. Leur pertinence sémantique doit encore être évaluée.

## Interfaces et tickets

api.py expose /health, /ask et /analyze. app.py fournit l'interface Streamlit.
vision/ analyse une photographie avec le VLM et peut demander une clarification.
workflow_ticket.py orchestre la consultation et la préparation de brouillons
avec LangGraph et les outils du serveur MCP mcp_server.py. Le workflow attend
une décision humaine avant la création d'un ticket. Le bot Telegram utilise FastAPI pour la recherche, les photos, les consultations et les décisions sur les brouillons. Streamlit propose un onglet Maintenance avec consultation, préparation, décision et test sur base temporaire.

## Exécution

Qdrant et PostgreSQL sont déclarés dans les fichiers Compose. compose.app.yml
ajoute les services applicatifs. Ollama fonctionne sur l'hôte dans la
configuration proposée. La construction des images applicatives reste à
valider après un échec de téléchargement depuis Docker Hub.

Aucune fonction de pilotage d'équipement n'est fournie. Les réponses
documentaires nécessitent la vérification d'un technicien habilité.
