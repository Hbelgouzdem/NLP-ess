# Évaluation et qualité

Le menu **Évaluation et qualité** est réservé à l'administrateur. Il lit les rapports locaux dans `data/evaluation`, les exécutions MLflow et les mesures SonarQube lorsque le serveur et le jeton sont configurés. L'absence d'un rapport est visible. Les dates et valeurs proviennent des outils. Les rapports n'incluent que les jeux synthétiques et les traces de test.

## Analyse, couverture et navigateur

Depuis la racine, sous PowerShell.

```powershell
New-Item -ItemType Directory -Force data/evaluation
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-evaluation.txt
.\.venv\Scripts\python.exe -m ruff check backend --output-format json --output-file data/evaluation/ruff.json
.\.venv\Scripts\python.exe -m pytest -c backend/pytest.ini -q --junitxml=data/evaluation/pytest.xml --cov=backend/app --cov-config=backend/pyproject.toml --cov-report=term --cov-report=xml:data/evaluation/coverage.xml
Set-Location frontend
npm.cmd run typecheck
npm.cmd test
npx.cmd playwright install chromium
npm.cmd run test:e2e
```

Playwright requiert `DOCUFLOW_TEST_USERNAME`, `DOCUFLOW_TEST_PASSWORD`, la pile démarrée et les PDF du jeu synthétique. Il importe une pièce, vérifie la preuve par clic, corrige le client et approuve. Les captures sont conservées dans `frontend/test-results`.

## SonarQube, MLflow et k6

À la racine, démarrer les services facultatifs pour le traitement courant, requis pour le laboratoire complet.

```powershell
docker compose --profile quality up -d sonarqube mlflow
docker compose run --rm k6
```

SonarQube écoute sur <http://localhost:9000>. À la première connexion locale, finaliser l'initialisation, créer le projet `docuflow-ai` et générer un jeton d'analyse dans le compte SonarQube. Depuis la racine, avec `SONAR_HOST_URL=http://localhost:9000` et `SONAR_TOKEN` dans l'environnement, exécuter `sonar-scanner '-Dsonar.qualitygate.wait=true'`. Le scanner lit `sonar-project.properties` et importe le XML pytest. Pour les mesures en direct dans DocuFlow, renseigner `SONAR_TOKEN` dans `.env` et recréer l'API. Pour conserver le résultat sur disque, lancer `python -m app.evaluation.sonar_snapshot` depuis `backend`. Le serveur local peut demander davantage de mémoire Docker. [Import de couverture Python](https://docs.sonarsource.com/sonarqube-server/analyzing-source-code/test-coverage/python-test-coverage)

Le suivi MLflow est à <http://localhost:5000>. Depuis l'hôte, définir `MLFLOW_TRACKING_URI=http://127.0.0.1:5000` pour enregistrer les runs sur ce serveur. En natif sans serveur, l'application et le CLI partagent `data/evaluation/mlflow.sqlite`. [Suivi MLflow](https://mlflow.org/docs/latest/tracking/server/)

Pour rattacher une instance SonarQube existante à Compose, renseigner `SONAR_DATA_VOLUME` et `SONAR_EXTENSIONS_VOLUME` avec les noms de ses volumes, puis activer `SONAR_EXTERNAL_VOLUMES=true`. Arrêter l'ancienne instance avant de réutiliser les volumes.

Le scénario k6 exerce la liste, l'analytique et la recherche authentifiée sans écritures. Pour le mode natif, renseigner les identifiants du compte de test dans `DOCUFLOW_TEST_USERNAME` et `DOCUFLOW_TEST_PASSWORD`, puis exécuter `k6 run quality/k6/api.js`. Adapter `K6_DURATION` et `K6_VUS` pour des mesures comparables. Le profil court n'est pas un test de capacité de production. [Métriques intégrées k6](https://grafana.com/docs/k6/latest/using-k6/metrics/reference/)

## RAGAS et MLflow

Depuis `backend`, avec l'API et Ollama en cours d'exécution.

```powershell
..\.venv\Scripts\python.exe -m app.evaluation.benchmark --ocr --models
..\.venv\Scripts\python.exe -m app.evaluation.ragas_eval --limit 3
..\.venv\Scripts\python.exe -m app.evaluation.tracking benchmark
..\.venv\Scripts\python.exe -m app.evaluation.tracking ragas
..\.venv\Scripts\python.exe -m app.evaluation.tracking k6
```

RAGAS importe des pièces fictives dans une collection dédiée puis appelle l'assistant avec des questions et réponses de référence. Le modèle juge et le modèle d'embeddings utilisent Ollama local. L'évaluation donne la fidélité, la pertinence de la réponse, la précision et le rappel du contexte, avec le nombre de scores finis pour chacune. En cas d'abstention ou de sortie juge invalide, un score peut être indisponible. Un petit modèle et un jeu de quelques questions donnent une mesure exploratoire. `--judge` permet de sélectionner un juge plus puissant déjà installé. [RAGAS et modèles personnalisés](https://docs.ragas.io/en/v0.2.15/howtos/customizations/customize_models/)

## ChromaDB et LangChain

En natif, l'index persiste sous `data/chroma`. En Compose, il utilise un service privé et un volume dédié. Chroma préfiltre par les documents autorisés en SQL. PostgreSQL ou SQLite reste la source de vérité pour valider l'accès aux fragments. Les collections sont différentes par empreinte de modèle. Un résultat sans service vectoriel compatible passe en lexical. LangChain utilise l'adaptateur Chroma et orchestre la récupération de l'assistant. [Intégration Chroma de LangChain](https://docs.langchain.com/oss/python/integrations/vectorstores/chroma)

## GitHub Actions

Le workflow `.github/workflows/quality.yml` affiche un job pour Ruff, pytest et la couverture, chacune des trois vérifications frontend (types, tests et compilation), le benchmark synthétique, Playwright et k6. Cliquer sur un job dans le graphe pour consulter ses étapes et journaux. Le job **MLflow et rapports** réunit les résultats dans l’artefact `docuflow-quality`, ajoute une synthèse à l’exécution et journalise les mesures disponibles dans MLflow. Les rapports sous `data/evaluation` peuvent être copiés au même emplacement pour alimenter le laboratoire local. Les images de l’API et du frontend sont publiées sur GHCR lors des pushes ou publications de tags, après validation des jobs requis.

- **SonarQube** s’exécute à la demande depuis **Run workflow** en cochant l’option SonarQube. Le runner démarre une instance privée temporaire et importe les résultats et la couverture pytest. Pour utiliser un serveur existant lors des pushes, définir `DOCUFLOW_SONAR_ENABLED=true` et les secrets `SONAR_HOST_URL` et `SONAR_TOKEN` d’un serveur joignable depuis le runner.
- **RAGAS / Ollama** s’exécute à la demande depuis **Actions → DocuFlow CI/CD → Run workflow** en cochant l’option RAGAS. Le runner démarre Ollama sur son interface locale, télécharge les modèles et évalue une question sur des données synthétiques. Le job est marqué comme ignoré sur les exécutions ordinaires. La commande locale ci-dessus reste disponible.
