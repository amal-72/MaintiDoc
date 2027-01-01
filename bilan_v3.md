
## Parcours V3

Le test `test_v3_parcours` vérifie l’annulation sans création de ticket et la séparation des brouillons de deux équipements. Les consultations y sont simulées. Le test `test_draft_workflow` couvre la préparation et l’interruption du graphe.

Pour lancer ces tests avec les tests API métier

```powershell
python -B -m unittest test_v3_parcours test_draft_workflow test_ticket_api -v
```

L’essai local avec MCP réel et une base temporaire peut être lancé séparément

```powershell
python -B -m unittest integration_v3_mcp -v
```

## Résultats de la poursuite V3

Cinq tests fonctionnels ont réussi avec des dépendances simulées. L’essai MCP réel a échoué à la consultation des tickets avec le message « Acces refuse ». La validation de bout en bout reste ouverte.

Les essais Telegram fournis précédemment montrent une approbation et une création de ticket sur la version alors exécutée. Ils ne remplacent pas un nouvel essai complet de cette version.
