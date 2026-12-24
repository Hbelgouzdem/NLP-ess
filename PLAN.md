# Jalons

1. Socle et téléversement. Migration initiale appliquée, authentification et imports vérifiés sur SQLite.
2. OCR et revue. PDF natif et mixte, JPEG, PNG, TIFF multipage, preuves, correction, approbation et export vérifiés avec Tesseract réel.
3. Lots et modèles. Échec partiel isolé. Qwen 2.5 1.5B et BGE-M3 testés localement. PaddleOCR et LayoutLMv3 restent optionnels et conditionnés par leurs poids.
4. Workflows et recherche. Attente puis reprise après approbation, export et repli lexical vérifiés dans le test API.
5. Interface et évaluation. TypeScript, 3 tests Vitest et build Vite validés. Parcours bureau et mobile vérifié dans Edge, laboratoire inclus. Corpus de 42 PDF, benchmark sur 14 pièces de test avec 28 observations OCR et inférence locale.
6. LangChain et ChromaDB. Index persistant vérifié par test réel, recherche hybridée après filtrage SQL et citations vérifiées.
7. Qualité et livraison. 15 tests pytest, couverture de 73,81 % des lignes et 51,39 % des branches. Ruff sans constat. k6 en natif a exécuté 322 requêtes, avec un p95 de 364 ms. k6 sur Compose a exécuté 409 requêtes, avec un p95 de 169 ms. Les deux essais ont donné zéro erreur HTTP. Les images Docker, leurs sondes et la chaîne PostgreSQL, Celery, ChromaDB, OCR et frontend sont vérifiées sur un lot réel de démonstration. Le workflow GitHub a été validé en YAML.
8. Évaluation locale. Benchmark et comparaisons des fournisseurs journalisés dans MLflow, en natif et sur le serveur Compose. RAGAS a mesuré les quatre métriques sur une question synthétique. La réponse sourcée a utilisé ChromaDB et Ollama. La page Laboratoire lit les résultats dans `data/evaluation`.

SonarQube a importé la couverture et le rapport pytest. Les trois constats initiaux ont été corrigés et le dernier Quality Gate est passé avec 56,6 % de couverture globale et zéro constat ouvert. Le laboratoire a affiché le résultat SonarQube et les 409 requêtes k6 dans Edge, et l'API Compose a retourné 11 exécutions MLflow. Le workflow GitHub Actions reste à exécuter dans un dépôt distant. Les poids de PaddleOCR et LayoutLMv3 sont indépendants du démarrage et n'ont pas été chargés durant cette validation.
