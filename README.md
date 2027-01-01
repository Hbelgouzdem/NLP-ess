# DocuFlow AI — Traitement et revue de documents

**Groupe 1 · EMSI Marrakech**

DocuFlow AI est une application web qui transforme des factures, formulaires et autres PDF ou images en données structurées. Elle combine OCR, classification et extraction de champs avec une revue humaine. L’utilisateur peut vérifier chaque preuve disponible dans le document, corriger les données et exporter le résultat en PDF, JSON ou CSV.

## Démonstration sur Azure

- [Ouvrir DocuFlow AI](https://docuflow-demo-hbelgouzdem.belgiumcentral.cloudapp.azure.com/)
- [Vérifier la disponibilité de l’API](https://docuflow-demo-hbelgouzdem.belgiumcentral.cloudapp.azure.com/ready)
- [Consulter la procédure de déploiement](docs/azure.md)

La connexion nécessite un compte transmis par l’équipe en privé. Pour la démonstration, utilisez les documents synthétiques fournis dans `samples/pdf/`.

## 1. Présentation

DocuFlow AI transforme des documents bruts en données structurées, vérifiables et exportables. L'interface relie chaque champ étayé à sa source et soumet les décisions métier à une revue humaine.

## 2. Contexte et problématique

La saisie manuelle de factures et de formulaires prend du temps et rend difficile la vérification de l'origine des valeurs. Les PDF textuels, les scans et les photos nécessitent des mécanismes de lecture différents.

## 3. Objectifs

Automatiser la lecture, conserver les originaux, rendre les erreurs visibles et fournir des résultats exportables avec un historique des opérations.

## 4. Fonctionnalités implémentées

- Import par lots de PDF, PNG, JPEG et TIFF, avec validation du contenu et retour par fichier.
- Tableau de bord alimenté par l'API, suivi des lots depuis le parcours d'import, recherche documentaire et revue.
- Lecture de PDF textuels, OCR de pages numérisées, extraction de champs, preuves et corrections.
- Téléchargement de l'original et exports JSON, CSV et PDF des champs structurés.
- Historique et contrôle d'accès SQL. Automatisation interne et outils de QA accessibles via les API et la CI.

## 5. Architecture générale

React → Nginx → FastAPI → PostgreSQL, avec Redis et Celery pour les tâches en arrière-plan. Ollama exécute l'inférence et les embeddings sur l'hôte qui héberge le modèle. ChromaDB conserve les vecteurs. Consultez [l'architecture](docs/architecture.md) et [l'API](docs/api.md).

## 6. Pipeline documentaire

Import → contrôle et prétraitement → lecture PDF ou OCR → classification → extraction par règles et, en mode complet, par Ollama → vérification des champs et des preuves → stockage, revue et export. Une pièce dont aucun texte n'est exploitable passe en échec. Les erreurs de page restent visibles dans une pièce partiellement exploitable.

## 7. Technologies

React, TypeScript, Vite, Tailwind CSS et Lucide. FastAPI, Pydantic, SQLAlchemy, Alembic et PyMuPDF. PostgreSQL en Compose, SQLite en développement natif, Redis, Celery, Tesseract, Ollama, LangChain et ChromaDB. pytest, Ruff, Vitest, Playwright, SonarQube, RAGAS, k6, MLflow et GitHub Actions assurent les vérifications. PaddleOCR et LayoutLMv3 demandent une installation et des poids compatibles.

## 8. Structure du dépôt

| Dossier | Contenu |
|---|---|
| `frontend/` | Application React et tests navigateur |
| `backend/` | API, migrations, traitement et tests |
| `deploy/azure/` | Configuration et démarrage sur Azure |
| `docs/` | Architecture, installation, API et qualité |
| `presentation/` | Script et préparation de la soutenance |
| `samples/` | Corpus synthétique et PDF de démonstration |
| `.github/`, `quality/` | CI et test de charge |

## 9. Prérequis

Docker Desktop ou Docker Engine avec Compose v2, Ollama pour le mode complet et assez de mémoire pour les modèles. Le développement natif requiert Python 3.11/3.12, Node.js 22.12+ ou 24 et Tesseract 5.

## 10. Variables d'environnement

Copier `.env.example` vers `.env`. Définir une valeur aléatoire d'au moins 32 caractères pour `JWT_SECRET`, un `ADMIN_PASSWORD` d'au moins 12 caractères et `POSTGRES_PASSWORD`. Garder `.env` privé. `PRIVATE_MODE=true` désactive les intégrations externes par défaut. `COMPOSE_OLLAMA_URL` désigne le serveur Ollama depuis les conteneurs.

## 11. Installation et lancement

Depuis la racine, sous PowerShell.

```powershell
Copy-Item .env.example .env
# Renseigner les trois secrets dans .env avant le démarrage.
docker compose up -d --build --wait
docker compose ps
```

Ouvrir <http://127.0.0.1:5173> et vérifier <http://127.0.0.1:8000/ready>. Voir [installation](docs/installation.md) et [Azure](docs/azure.md) pour les variantes.

## 12. Modèle local

Démarrer Ollama, puis précharger les modèles.

```powershell
ollama pull qwen2.5:1.5b
ollama pull bge-m3
```

Qwen extrait des champs et peut répondre à partir d'extraits autorisés. BGE-M3 sert aux embeddings. L'application utilise les règles et la recherche lexicale lorsque les modèles sont indisponibles.

## 13. Guide d'utilisation

Se connecter, importer une pièce dans **Documents**, puis l'ouvrir dans **Traitement et extraction**. Consulter le texte et les preuves, corriger les champs si nécessaire et exporter le résultat. **Historique** présente les événements. La recherche globale ouvre l'assistant et **Paramètres** permet d'ajuster la langue ou le thème.

## 14. Exemples

Importer `samples/pdf/invoice-en-2.pdf` comme donnée synthétique. Vérifier le total attendu de **55,50**, ouvrir sa preuve et retrouver la référence `DFREF-112Z` via la recherche. Les valeurs démontrées proviennent de cette facture.

## 15. Tests

```powershell
.\.venv\Scripts\python.exe -m ruff check backend
.\.venv\Scripts\python.exe -m pytest -c backend/pytest.ini
npm.cmd --prefix frontend test
npm.cmd --prefix frontend run build
```

La [procédure qualité](docs/quality.md) décrit Playwright, les rapports, SonarQube, RAGAS, k6 et MLflow. La CI publie des images sur GHCR. La mise à jour de la VM s'effectue avec Compose.

## 16. Difficultés et solutions

Les PNG transparents sont composités sur fond blanc. Les PDF mixtes combinent texte natif et OCR. Les erreurs de lecture sont rattachées à la page concernée. Les valeurs proposées par Ollama doivent être étayées par le texte avant de remplacer celles issues des règles. Une empreinte sert à signaler les doublons tout en conservant les originaux et l'historique.

## 17. Limites et améliorations

La lecture dépend de la qualité du scan, des langues OCR et des modèles installés. Certains documents restent à corriger humainement. La classification couvre les types déclarés dans les schémas et les règles. Le PDF exporte une synthèse de champs. L'interface ne propose pas la suppression définitive des documents.

## 18. Répartition des tâches

- Houssam Belgouzdem — **contributions individuelles à compléter**.
- Zineb Zioual — **contributions individuelles à compléter**.

La [répartition des interventions](presentation/REPARTITION_INTERVENTIONS.md) propose un déroulé oral indépendant des contributions à confirmer.

## 19. Vidéo de présentation

**[INSÉRER ICI LE LIEN GOOGLE DRIVE DE LA VIDÉO]**

Vérifier depuis une fenêtre privée que le professeur peut ouvrir la vidéo sans demande d'autorisation. Le [script de tournage](presentation/SCRIPT_VIDEO_FR.md) prépare la vidéo.

## 20. Informations du groupe

- **Groupe 1 · EMSI Marrakech**
- **Houssam Belgouzdem** — Représentant
- **Zineb Zioual** — Membre
