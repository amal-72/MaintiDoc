# Bilan V4 du déploiement local

## Résultats observés

- Les images Docker API et Streamlit ont été construites.
- L’API Docker a répondu `{"status":"ok"}` sur son point de santé.
- Streamlit a démarré dans un conteneur temporaire sur le port 8502. Le navigateur a confirmé l’affichage de Maintenance et le parcours consultation, préparation et annulation.
- Les 8 tests métier ciblés ont réussi. Plusieurs utilisent des dépendances simulées.
- Les essais Telegram déjà fournis couvrent les questions, l’historique, les tickets et une approbation réelle.

## Cache des modèles

Le démarrage Docker a nécessité le cache Hugging Face local. Le fichier facultatif `compose.cache.yml` monte ce cache en lecture seule. Le répertoire doit contenir un dossier `hub` avec les modèles nécessaires.

Sous PowerShell, depuis le projet

```powershell
$env:MAINTIDOC_HF_CACHE = Join-Path $env:USERPROFILE ".cache/huggingface"
docker compose -f docker-compose.yml -f docker-compose.override.yml -f compose.app.yml -f compose.cache.yml config --quiet
docker compose -f docker-compose.yml -f docker-compose.override.yml -f compose.app.yml -f compose.cache.yml build api streamlit
```

Le test a utilisé les fichiers Docker locaux présents sur le PC, y compris les modifications préexistantes du Dockerfile et de l’override.

## Points ouverts

Le parcours complet d’approbation V3 échoue dans le test isolé. Le déploiement signale aussi une variable d’environnement manquante. La résolution de ce point reste à la personne responsable de l’environnement.

Les essais Telegram récents de `/cancel` et d’une photo identifiable donnant une réponse sourcée restent à confirmer. L’ancienne photo de démonstration avait produit une demande de clarification.

L’API de validation a été laissée active sur le port 8000. Le conteneur Streamlit temporaire a été arrêté après les essais. L’interface préexistante sur le port 8501 n’a pas été remplacée.
