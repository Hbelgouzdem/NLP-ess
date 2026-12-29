# DocuFlow AI

DocuFlow AI est une application EMSI de traitement documentaire local. Elle conserve les originaux, vérifie des champs structurés à partir de preuves, et exécute des workflows après revue humaine. Interface française avec bascule anglaise.

Le [guide de soutenance](output/pdf/DocuFlow-guide-soutenance.pdf) rassemble les preuves de test, les repères de code, le déploiement Azure et les commandes GitHub Actions.

## Démarrer avec Docker Desktop

1. Ouvrir le dossier racine `NLP-ess` dans VS Code.
2. Copier `.env.example` dans `.env`. Renseigner `JWT_SECRET` (32 caractères aléatoires minimum), `ADMIN_PASSWORD` (12 caractères minimum) et `POSTGRES_PASSWORD`. Un `.env` local déjà présent peut servir à la démonstration.
3. Démarrer Docker Desktop, puis choisir **Terminal → Exécuter la tâche → DocuFlow · Compose dev stack** ou lancer `docker compose up --build` à la racine.
4. Ouvrir <http://localhost:5173> et se connecter avec les valeurs `ADMIN_USERNAME` et `ADMIN_PASSWORD`. Swagger est disponible sur <http://localhost:8000/docs>.

Pour lancer Compose pendant que le mode natif utilise déjà les ports par défaut, définir `API_PORT=8001` et `WEB_PORT=5174` dans l'environnement du terminal avant `docker compose up --build`.

## Déboguer en natif sous Windows

Prérequis Python 3.11/3.12, Node.js 22.12+ ou 24 et Tesseract 5 avec `eng`, `fra`, `ara` et `osd`. Ajouter Tesseract au PATH ou définir `TESSERACT_CMD=C:/Program Files/Tesseract-OCR/tesseract.exe`. Pour des packs installés dans un autre dossier, renseigner son chemin absolu dans `TESSDATA_PREFIX`. Le mode natif par défaut utilise SQLite et un worker borné dans le processus API.

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
```

Sélectionner `.venv/Scripts/python.exe` via **Python: Select Interpreter**. Démarrer **DocuFlow · FastAPI**, puis **DocuFlow · Vite (navigateur)** dans **Exécuter et déboguer**. Utiliser `QUEUE_MODE=celery` et un Redis accessible avant de lancer **DocuFlow · Celery (solo)**. La plateforme Windows native est utilisée pour le développement. Compose fournit PostgreSQL et Celery avec reprise de la file.

## Déployer sur Azure

La [procédure Azure](docs/azure.md) reprend la pile Docker Compose sur une VM Ubuntu. L'interface de démonstration s'ouvre via un tunnel SSH.

## Ollama local

Démarrer Ollama via l'application ou `ollama serve`, puis installer les modèles séparément.

```powershell
ollama pull qwen2.5:1.5b
ollama pull bge-m3
```

Ces deux modèles occupent environ 2,2 Go, hors cache, conteneurs et bases. Prévoir au moins 8 Go de RAM pour le développement natif et 16 Go pour utiliser Docker et Ollama ensemble. Les besoins réels augmentent avec le contexte, le nombre de modèles chargés et la concurrence. Pour Docker, `COMPOSE_OLLAMA_URL` pointe par défaut vers `http://host.docker.internal:11434`. Si la connexion échoue, vérifier cette adresse et l'interface d'écoute d'Ollama dans le réseau privé. Le mode rapide traite les documents sans Ollama.

## Démonstration en cinq minutes

1. Ouvrir `samples/pdf` pour les trois pièces de démonstration. Depuis `backend`, lancer `..\.venv\Scripts\python.exe -m app.evaluation.samples --output ../data/samples` pour rendre le corpus complet.
2. Importer `invoice-en-2.pdf` et un fichier volontairement invalide dans un même lot. Cocher **Données synthétiques** et saisir une collection.
3. Ouvrir la facture, cliquer sur la source du total, corriger le client et conserver une note. Créer un workflow avec le graphe proposé, lui donner un nom et l'exécuter. Approuver la pièce, puis vérifier l'exécution et télécharger l'export.
4. Rechercher `DFREF-112Z` dans l'assistant et ouvrir la page source. Interroger le modèle local sur le total. Le Centre IA expose aussi des sondes LLM et embeddings.
5. Vérifier l'activité, les indicateurs et l'historique d'une correction.

## Diagnostic

- **Configuration Compose introuvable** — exécuter la commande dans le dossier contenant `compose.yaml`, ou utiliser la tâche VS Code.
- **Connexion refusée** — vérifier `/ready`, les migrations, les ports 5173/8000 et la configuration de l'administrateur.
- **Téléversement refusé** — ouvrir le lot pour lire le motif. Vérifier le format réel, la taille, le nombre de pages et le chiffrement.
- **Pas de texte sur une numérisation** — vérifier `tesseract --list-langs` et le Centre IA. Les PDF avec texte intégré restent exploitables si le moteur OCR manque.

## Contribuer

Écrire les identifiants en anglais et la documentation et les commentaires en français. Utiliser les exemples synthétiques pour les tests. Garder les originaux, l'historique de traitement et les secrets dans les emplacements privés prévus. Les actions externes nécessitent une approbation et laissent une trace d'audit. Appliquer le périmètre SQL avant toute recherche ChromaDB et vérifier les citations dans le texte indexé.

Voir [architecture](docs/architecture.md), [API](docs/api.md), [méthodologie IA](docs/ai.md), [tests](docs/tests.md) et [laboratoire d'évaluation et qualité](docs/quality.md).
