# Règles du dépôt
- Identifiants en anglais, documentation et commentaires en français.
- Conserver les originaux et l'historique de traitement. Tester les flux avec des données synthétiques.
- Garder les actions externes privées par défaut, approuvées et auditées.
- Utiliser les commandes natives documentées. Exclure données, secrets, poids et caches.
- Produire les rapports pytest, Ruff, SonarQube, RAGAS et k6 à partir d'exécutions réelles. Conserver les paramètres et métriques dans MLflow.
- Appliquer les autorisations SQL avant toute recherche ChromaDB, puis vérifier les citations dans le texte indexé.
