# DocuFlow AI — Analyse Complète et Audit Technique

**Date de l'audit** : 1er janvier 2027  
**Projet** : DocuFlow AI — *Intelligent Document Processing & Business Automation* (Groupe 1 · EMSI Marrakech)  
**Périmètre** : Audit complet en lecture seule de l'ensemble du dépôt (`c:\Users\houss\Desktop\NLP-ess`). Aucun fichier source existant n'a été modifié, supprimé ou déplacé.  
**Objectif** : Évaluer l'implémentation réelle, la qualité logicielle, les composants NLP / IA générative, les tests, la sécurité, le déploiement et la maturité académique en vue de la soumission finale et de la soutenance.

---

## 1. Résumé exécutif

DocuFlow AI est un projet de fin d'études **remarquablement structuré et ingénierieusement conçu** pour le traitement intelligent de documents (IDP) en mode local/privé. Contrairement à de nombreux projets académiques qui simulent des pipelines IA ou exposent de simples appels API distants, DocuFlow AI implémente réellement :

- un pipeline complet d'ingestion, validation binaire (PDF/JPEG/PNG/TIFF), prétraitement OpenCV, lecture PDF native (PyMuPDF) et OCR (Tesseract 5 opérationnel + intégration PaddleOCR facultative) ;
- un moteur de classification et d'extraction multilingue déterministe (**FR / EN / AR**, incluant chiffres arabes orientaux `٠-٩`) avec liaison géométrique des **preuves (bounding boxes)** ;
- un client **Ollama** local (`qwen2.5:1.5b` pour l'extraction JSON contrainte par schéma Pydantic et le RAG citationnel ; `bge-m3` pour les embeddings normalisés) avec **repli gracieux explicite** ;
- un index vectoriel **ChromaDB** + adaptateur **LangChain** avec recherche **hybride** (lexicale + sémantique, fusion par Reciprocal Rank Fusion) et cloisonnement strict des droits SQL ;
- un backend **FastAPI + SQLAlchemy + Alembic** (PostgreSQL en Compose, SQLite en dev natif), une file asynchrone **Celery + Redis** avec bail (`heartbeat`) et reprise sur incident, ainsi qu'un frontend **React 19 + TypeScript + Vite + Tailwind CSS 4** soigné et bilingue (FR/EN) ;
- une chaîne CI/CD GitHub Actions complète (Ruff, pytest, Coverage, Vitest, Playwright, k6, SonarQube, RAGAS, MLflow, build Docker/GHCR).

Cependant, l'audit met en évidence **plusieurs écarts critiques et limites majeures** à corriger ou à assumer explicitement avant la soumission :

1. **Incohérence critique entre la documentation et le code (`pipeline.py:39-41`)** : le `README.md` (ligne 104) affirme que « *les valeurs proposées par Ollama doivent être étayées par le texte avant de remplacer celles issues des règles* ». En réalité, le code écrase systématiquement les valeurs issues des règles par toute valeur non nulle retournée par Ollama, **sans vérifier au préalable `rules.evidence(...)`**. La preuve n'est calculée qu'après coup (ligne 44) pour signaler un flag de revue.
2. **Faiblesse expérimentale majeure du benchmark et de RAGAS** :
   - `data/evaluation/benchmark.json` ne couvre que **14 documents synthétiques** (2 par classe).
   - **Les 28 exécutions OCR Tesseract ont toutes échoué avec `ImportError`** dans `benchmark.json` (aucun CER/WER réel n'y est donc mesuré).
   - Le modèle LLM local **`qwen2.5:1.5b`** n'atteint qu'un **`exact_match` de 0,4615 (46,2 %)** sur l'extraction des 52 champs annotés (latence moyenne ~14,6 s/doc), bien inférieur aux règles déterministes (1,0 sur gabarits synthétiques).
   - La recherche sémantique `bge-m3` obtient un **`recall@3` de 0,4286 (42,9 %)** et un **MRR de 0,4236** sur ce jeu synthétique (contre 1,0 en lexical).
   - `data/evaluation/ragas.json` n'évalue qu'**un seul échantillon (`sample_count: 1`)** et utilise le **même modèle comme juge et système évalué (`qwen2.5:1.5b`)**, introduisant un fort biais d'auto-évaluation.
3. **Incomplétude de la soumission académique (`README.md`)** : la répartition des tâches (lignes 117-118 : `contributions individuelles à compléter`) et le lien vidéo Google Drive (ligne 122 : `[INSÉRER ICI LE LIEN GOOGLE DRIVE DE LA VIDÉO]`) sont encore vides.
4. **Résidus massifs de la fonctionnalité Workflow supprimée côté UI** : si l'interface React a bien retiré la navigation `/workflows`, tout le module backend (`app/api/workflows.py`, `app/workflows/`, tables SQL `workflows`/`workflow_versions`/`workflow_runs`/`deliveries`, hooks dans `pipeline.py:128` et `review.py:130,183`, tests `test_workflows.py`) reste actif, ainsi que deux références mineures côté frontend (`Operations.tsx:62` et `contracts.ts:21`).
5. **Incohérence de trace de test** : `data/evaluation/pytest-soutenance.xml` mentionne 16 tests dont `test_unverified_model_value_keeps_rules`, absent du code actuel de `backend/tests/test_pipeline.py` (15 tests exécutés et réussis lors de cet audit).

**Score global : 78 / 100**  
**Verdict final : Prêt avec corrections mineures** *(avant dépôt final : corriger la règle de fusion Ollama/règles ou ajuster le README, compléter les champs manquants du README, relancer un benchmark OCR + RAGAS multi-échantillons, et clarifier le statut des workflows résiduels lors de la soutenance).*

---

## 2. Présentation générale de DocuFlow AI

DocuFlow AI est une plateforme web privée d'automatisation et de traitement intelligent de documents (*Intelligent Document Processing — IDP*). Elle permet d'importer des lots de documents (PDF natifs, PDF scannés/mixtes, JPEG, PNG, TIFF multi-pages), d'en extraire le texte avec coordonnées géométriques, de classifier le type documentaire (7 classes : `invoice`, `receipt`, `contract`, `cv`, `form`, `administrative`, `unknown`), d'extraire des champs structurés conformes à des schémas Pydantic stricts, de lier chaque valeur à sa preuve visuelle dans le document source, de réaliser une revue humaine assistée (*human-in-the-loop*), d'interroger le corpus via un assistant RAG citationnel et d'exporter les résultats en JSON, CSV ou PDF.

**Équipe projet** (selon `README.md:128-130`) :
- **Groupe 1 · EMSI Marrakech**
- Houssam Belgouzdem (Représentant)
- Zineb Zioual (Membre)

---

## 3. Arborescence du projet

Vue synthétique des répertoires et fichiers significatifs (hors `node_modules/`, `.git/`, `.venv/`, `__pycache__/`, `dist/`) :

```text
NLP-ess/
├── .env / .env.example            # Variables d'environnement (secrets non exposés dans ce rapport)
├── compose.yaml                   # Orchestration Docker Compose (db, redis, chroma, migrate, api, worker, beat, frontend + profils quality/load)
├── compose.models.yaml            # Surcharge Docker pour activer PaddleOCR et LayoutLMv3 en lecture seule
├── README.md                      # Documentation principale académique
├── sonar-project.properties       # Configuration SonarQube
├── .github/
│   ├── workflows/quality.yml      # Pipeline CI/CD complète (Ruff, pytest, frontend, benchmark, playwright, k6, sonar, ragas, mlflow, GHCR)
│   ├── actions/backend/action.yml # Action réutilisable backend
│   └── scripts/                   # Scripts CI (collect-ci-reports.py, start-ci-api.sh, start-ci-sonar.sh)
├── backend/
│   ├── Dockerfile                 # Image API/worker (Python 3.12-slim + Tesseract fra/eng/ara + uv)
│   ├── Dockerfile.models          # Surcouche CPU avec PyTorch, transformers, safetensors, paddlepaddle, paddleocr
│   ├── requirements.txt           # Dépendances runtime (FastAPI, SQLAlchemy, PyMuPDF, OpenCV, Tesseract, ChromaDB, LangChain...)
│   ├── requirements-dev.txt       # pytest, pytest-cov, ruff, reportlab
│   ├── requirements-evaluation.txt# langchain-ollama, ragas, mlflow-skinny
│   ├── alembic.ini / pyproject.toml / pytest.ini
│   ├── migrations/versions/0001_schema_initial.py
│   ├── app/
│   │   ├── main.py                # Application FastAPI, CORS, lifespan, /health, /ready
│   │   ├── core/                  # config.py (Pydantic Settings + overrides JSON), security.py (Argon2 + JWT + RBAC)
│   │   ├── db/                    # models.py (11 tables ORM), session.py (PostgreSQL/SQLite WAL)
│   │   ├── schemas/contracts.py   # Schémas Pydantic d'extraction (7 types) et mutations API
│   │   ├── ai/                    # ocr.py, ollama.py, providers.py (PaddleOCR + LayoutLMv3), rules.py (FR/EN/AR)
│   │   ├── services/              # pipeline.py, validation.py, index.py, vectors.py, storage.py, audit.py
│   │   ├── api/                   # auth.py, documents.py, review.py, search.py, operations.py, lab.py, workflows.py
│   │   ├── workers/               # celery_app.py, dispatch.py (Celery/ThreadPool), tasks.py (heartbeat atomique)
│   │   ├── workflows/             # engine.py, graph.py, integrations.py (résiduel côté UI, actif côté API)
│   │   └── evaluation/            # benchmark.py, ragas_eval.py, reports.py, samples.py, sonar_snapshot.py, tracking.py
│   └── tests/                     # conftest.py, test_pipeline.py, test_quality.py, test_vectors.py, test_workflows.py
├── frontend/
│   ├── Dockerfile / nginx.conf    # Build Node 24 -> Nginx Alpine (proxy /api/, SPA fallback)
│   ├── package.json / vite.config.ts / tsconfig.json / playwright.config.ts
│   ├── src/
│   │   ├── main.tsx / app/App.tsx # Router, Login, Workspace, Sidebar, Palette Ctrl+K, Notifications
│   │   ├── api/client.ts          # Client fetch authentifié (Bearer JWT en sessionStorage)
│   │   ├── types/contracts.ts     # Types TypeScript alignés sur FastAPI
│   │   ├── hooks/useQuery.ts      # Polling périodique
│   │   ├── lib/locale.tsx / utils.ts
│   │   ├── components/ui.tsx      # Primitives UI (Button, Panel, Modal, Badge, etc.)
│   │   └── features/              # Overview.tsx, Documents.tsx, Review.tsx, Assistant.tsx, Operations.tsx, QualityLab.tsx
│   └── tests/                     # contracts.test.ts (Vitest), e2e/review.spec.ts (Playwright)
├── deploy/azure/                  # compose.yaml (ajout service Ollama) et start.sh
├── docs/                          # ai.md, api.md, architecture.md, azure.md, installation.md, quality.md, tests.md
├── quality/k6/api.js              # Scénario de charge k6
├── research/train_layoutlmv3.ipynb# Notebook de fine-tuning LayoutLMv3 (4 cellules)
├── samples/                       # corpus.json (42 entrées synthétiques FR/EN/AR), pdf/ (3 démos), README.md
├── presentation/                  # CHECKLIST_SOUTENANCE.md, PLAN_DE_TOURNAGE.md, REPARTITION_INTERVENTIONS.md, SCRIPT_VIDEO_FR.md, STORYBOARD.md
└── data/                          # docuflow.sqlite, chroma/, originals/, exports/, models/ (PP-OCRv5 + layout-rvl ~493 Mo), evaluation/, logs
```

---

## 4. Technologies réellement utilisées

Vérification directe dans `backend/requirements*.txt`, `frontend/package.json`, `compose*.yaml` et les imports source :

| Catégorie | Technologie | Statut réel | Preuve / Fichier |
|---|---|---|---|
| **Frontend** | React 19, TypeScript 5.8, Vite 7, Tailwind CSS 4 | **Implémenté et actif** | `frontend/package.json` |
| **UI / Data viz** | Lucide React, Radix Dialog, Recharts 3, React Router 7 | **Implémenté et actif** | `frontend/package.json`, `frontend/src/app/App.tsx` |
| **Backend** | FastAPI, Uvicorn, Pydantic v2 (`pydantic-settings`) | **Implémenté et actif** | `backend/requirements.txt`, `backend/app/main.py` |
| **ORM & Migrations** | SQLAlchemy 2, Alembic | **Implémenté et actif** | `backend/app/db/models.py`, `backend/migrations/versions/0001_schema_initial.py` |
| **Base de données** | PostgreSQL 16 (Compose) / SQLite WAL (dev natif) | **Implémenté et actif** | `compose.yaml:24-34`, `backend/app/db/session.py:16-30` |
| **Sécurité** | Argon2 (`argon2-cffi`), JWT HS256 (`PyJWT`), RBAC | **Implémenté et actif** | `backend/app/core/security.py` |
| **PDF & Image** | PyMuPDF (`pymupdf`), Pillow, OpenCV headless | **Implémenté et actif** | `backend/app/ai/ocr.py`, `backend/app/services/storage.py` |
| **OCR principal** | Tesseract 5 (`pytesseract`, packs `fra`, `eng`, `ara`, `osd`) | **Implémenté et actif** | `backend/Dockerfile:5`, `backend/app/ai/ocr.py:107-143` |
| **OCR alternatif** | PaddleOCR 3 (`PP-OCRv5_mobile_det`, `latin_PP-OCRv5_mobile_rec`) | **Optionnel (code + poids présents localement)** | `backend/app/ai/providers.py`, `compose.models.yaml`, `data/models/` |
| **Document AI** | LayoutLMv3 (`LayoutLMv3ForSequenceClassification`, RVL-CDIP 480 Mo) | **Optionnel (code + poids présents localement)** | `backend/app/ai/providers.py:105-167`, `data/models/layout-rvl/` |
| **IA Générative / LLM** | Ollama local (`qwen2.5:1.5b` par défaut) via `httpx` | **Implémenté (repli règles si hors ligne)** | `backend/app/ai/ollama.py`, `.env.example:7-8` |
| **Embeddings** | Ollama `bge-m3` | **Implémenté (repli lexical si hors ligne)** | `backend/app/ai/ollama.py:106-130` |
| **Vector Store & RAG** | ChromaDB 1.3.7 + `langchain-chroma` + `langchain-core` | **Implémenté et actif** | `backend/app/services/vectors.py`, `backend/app/services/index.py` |
| **File de tâches** | Celery 5 + Redis 7 (Compose) / `ThreadPoolExecutor` (dev local) | **Implémenté et actif** | `backend/app/workers/celery_app.py`, `dispatch.py`, `tasks.py` |
| **Évaluation IA** | RAGAS 0.4.4, `langchain-ollama`, MLflow 3.9, benchmark maison | **Implémenté (exécution limitée)** | `backend/app/evaluation/`, `data/evaluation/` |
| **Qualité & Tests** | pytest, Coverage.py, Ruff, Vitest, Playwright, k6, SonarQube | **Implémenté et actif** | `.github/workflows/quality.yml`, `backend/tests/`, `frontend/tests/` |
| **Déploiement** | Docker, Docker Compose, Nginx, GHCR, config Azure VM | **Implémenté** | `compose.yaml`, `frontend/nginx.conf`, `deploy/azure/compose.yaml` |
| **Donut** | *Non présent* | **Absent** | Aucune référence dans le code |

---

## 5. Architecture générale

L'architecture repose sur une séparation claire entre présentation (React/Nginx), API synchrone (FastAPI), traitement asynchrone (Celery + Redis + Worker avec bail), persistance relationnelle (PostgreSQL / SQLite), stockage vectoriel (ChromaDB) et inférence IA locale (Ollama, Tesseract, et en option PaddleOCR / LayoutLMv3).

```mermaid
flowchart LR
    User["Utilisateur / Navigateur"] -->|"HTTP :5173"| Nginx["Frontend React + Nginx"]
    Nginx -->|"/api/* proxy"| API["FastAPI (uvicorn :8000)"]
    API -->|"SQLAlchemy"| DB[("PostgreSQL 16\nou SQLite WAL")]
    API -->|"Fichiers bruts (SHA-256)"| Storage["Volume originals/"]
    API -->|"Tâche docuflow.process"| Redis[("Redis 7 Broker")]
    Beat["Celery Beat\n(recover 45s)"] -->|"docuflow.recover"| Redis
    Redis --> Worker["Celery Worker\n(concurrency=1)"]
    Worker --> DB
    Worker --> Storage
    Worker -->|"OCR"| Tesseract["Tesseract 5 / PaddleOCR*"]
    Worker -->|"Classif. multimodale*"| Layout["LayoutLMv3 RVL-CDIP*"]
    Worker -->|"JSON Schema / Embeddings"| Ollama["Ollama local\n(qwen2.5:1.5b / bge-m3)"]
    Worker -->|"Upsert vecteurs"| Chroma[("ChromaDB 1.3.7")]
    API -->|"Search / Ask (RAG)"| Chroma
    API -->|"Génération citationnelle"| Ollama
    API -.->|"Rapports / Métriques"| Eval["data/evaluation/\nMLflow / SonarQube"]
```

*\*Composants optionnels activables via `compose.models.yaml` et `backend/Dockerfile.models`.*

---

## 6. Pipeline de traitement documentaire

Cycle de vie réel d'un document depuis l'import jusqu'à la visualisation des résultats :

```mermaid
flowchart TD
    A["POST /api/batches\n(1 à 50 fichiers, multipart)"] --> B["storage.inspect()\nVérification signature PDF/JPEG/PNG/TIFF,\npages <= 60, pixels <= 25M, taille <= 25 Mo"]
    B -->|"Valide"| C["Stockage opaque UUID4\n+ SHA-256 + INSERT documents (queued)"]
    B -->|"Refusé"| B1["Ajout batch.errors\n(autres fichiers acceptés)"]
    C --> D["dispatch()\nCelery apply_async ou ThreadPool local"]
    D --> E["run_document()\nVerrou atomique queued -> processing\n+ thread heartbeat (30s)"]
    E --> F{"Cache OCR\nprocessing_cache ?"}
    F -->|"Hit (Tesseract uniquement)"| G["Réutilisation doc.pages"]
    F -->|"Miss"| H["ocr.read_pages()\nPyMuPDF texte natif + image_regions >= 2%\nSin. rendu 2600px + Tesseract/PaddleOCR"]
    G --> I{"Texte non vide ?"}
    H --> I
    I -->|"Non"| F1["status = failed\nprocessing.failed"]
    I -->|"Oui"| J["Classification\nrules.classify() FR/EN/AR\n+ LayoutLMv3 si prêt (si accord ou unknown)"]
    J --> K["Extraction refresh_fields()\nrules.extract() puis Ollama qwen2.5:1.5b\nsi mode=full (écrasement non filtré !)"]
    K --> L["rules.evidence()\nPreuves géométriques normalisées [0,1]"]
    L --> M["index.rebuild()\nDécoupage 1000 car. / overlap 160\nEmbeddings bge-m3 + ChromaDB upsert"]
    M --> N["validation.business() + duplicates()\nComplétude, arithmétique +/-0.02, dates,\nSHA-256, n° facture, cosinus >= 0.90"]
    N --> O["status = review\nAudit processing.completed\nHook workflows.on_processed()"]
    O --> P["Revue humaine (/review/:id)\nCorrection, approbation, export JSON/CSV/PDF"]
```

```mermaid
sequenceDiagram
    actor U as Utilisateur
    participant FE as Frontend React
    participant API as FastAPI
    participant W as Worker Celery
    participant OCR as PyMuPDF / Tesseract
    participant LLM as Ollama
    participant DB as SQL + ChromaDB

    U->>FE: Dépose PDF/Image(s) (mode quick/full)
    FE->>API: POST /api/batches (JWT)
    API->>DB: Sauve Batch + Documents (queued) + Original
    API->>W: dispatch(doc_id, attempt)
    API-->>FE: 202 Accepted (batch + errors éventuels)
    W->>DB: UPDATE status=processing (bail atomique)
    W->>OCR: read_pages() (texte natif / OCR)
    OCR-->>W: pages + blocks + boxes [0,1]
    opt mode == full et Ollama disponible
        W->>LLM: /api/generate (JSON Schema strict, temp=0)
        LLM-->>W: Champs extraits validés Pydantic
        W->>LLM: /api/embed (bge-m3)
        LLM-->>W: Vecteurs normalisés L2
    end
    W->>DB: Enregistre pages, fields, evidence, flags, chunks, vecteurs (status=review)
    FE->>API: Polling GET /api/documents/{id}
    API-->>FE: Résultats + boîtes OCR + flags
    U->>FE: Vérifie preuve -> Approuve / Exporte PDF
    FE->>API: POST /api/documents/{id}/review
    API->>DB: status=approved + Audit + resume workflows
```

**Goulots d'étranglement et scénarios de panne** :
- **Concurrence worker par défaut = 1** (`compose.yaml:73`) : un document scanné lourd ou une inférence LLM de ~15–30 s bloque toute la file.
- **Inférence Ollama CPU** : `benchmark.json` mesure entre 4,8 s et 31,9 s par document avec `qwen2.5:1.5b` (jusqu'à 2 tentatives en cas de JSON invalide).
- **Profil OCR `quality`** (`ocr.py:30-45, 127-138`) : applique `fastNlMeansDenoising`, `CLAHE`, transformée de Hough et peut ré-exécuter Tesseract sur 3 rotations supplémentaires (`0/90/180/270°`), multipliant fortement le temps CPU.
- **Timeout par page Tesseract** : 35 s (`ocr.py:85`), OSD 8 s (`ocr.py:121`).
- **Bail de reprise** : 5 minutes d'inactivité (`dispatch.py:55`), avec renouvellement toutes les 30 s (`tasks.py:21`).
- **Absence de suppression définitive** : les originaux et vecteurs s'accumulent (mentionné dans `README.md:112`).

---

## 7. Analyse détaillée des composants NLP

| Composant | Type | Implémentation & Fichiers | Entrée → Sortie | État réel | Forces & Limites |
|---|---|---|---|---|---|
| **Prétraitement image** | Vision / OpenCV | `ocr.py:28-46` : niveaux de gris ; en profil `quality` : Canny + HoughLinesP (redressement ≤ 8°), `fastNlMeansDenoising(h=8)`, `CLAHE`. Orientation `image_to_osd` (`ocr.py:119-125`). | Image RGB → Image prétraitée + matrice inverse pour recaler les boîtes. | **Fonctionnel** | Recalage exact des boîtes après rotation (`_rotate_box`). Coût CPU élevé en profil `quality`. |
| **OCR & lecture PDF** | OCR / Parsing | `ocr.py:146-279` : texte natif PyMuPDF (`blocks`). Si < 32 alphanumériques OU région image ≥ 2 % de la page → rendu 2600px + Tesseract/PaddleOCR + dédoublonnage IoU/recouvrement ≥ 55 %. | PDF/JPEG/PNG/TIFF → `pages[]` (texte, blocs, `box [0,1]`, confiance, durée). | **Fonctionnel (Tesseract) / Optionnel (PaddleOCR)** | Gère très bien les PDF mixtes et TIFF multi-pages. `CER/WER` non mesurés dans `benchmark.json` (erreur `ImportError`). |
| **Nettoyage & normalisation** | NLP classique | `rules.py:10, 173-181` : translation chiffres arabes/persans (`٠-٩`, `۰-۹`, `٫`, `٬`), décomposition Unicode `NFKD`, suppression des diacritiques, `casefold()`, normalisation espaces. | Texte brut FR/EN/AR → Texte canonique. | **Fonctionnel** | Indispensable pour l'arabe et les formats numériques européens/arabes. |
| **Tokenisation** | NLP classique | `index.py:17-27` : regex `\w+` après normalisation Unicode + filtrage stop-words trilingues (FR, EN, AR). | Texte → Ensemble de tokens uniques. | **Fonctionnel** | Simple et multilingue ; pas de lemmatisation/stemming (limitation lexicale sur les flexions arabes/françaises). |
| **Classification de documents** | Règles + Deep Learning optionnel | `rules.py:42-78` : score pondéré par regex FR/EN/AR (seuil ≥ 3). `providers.py:105-167` : `LayoutLMv3ForSequenceClassification` (RVL-CDIP) si checkpoint présent. | Texte + (image/mots/boîtes si LayoutLMv3) → 1 des 7 classes. | **Fonctionnel (règles) / Optionnel (LayoutLMv3)** | Transparent et rapide (8,8 ms moy.). LayoutLMv3 n'est activé que s'il **confirme** les règles ou si les règles disent `unknown` (`pipeline.py:76`). |
| **Extraction d'information / NER** | Règles (regex) + LLM | `rules.py:15-40, 128-170` : labels multilingues FR/EN/AR, `money()`, `parse_date()`, items tabulaires, email/téléphone CV, devises (`MAD/DH/EUR/USD`). `ollama.py:72-103` : extraction typée JSON. | Texte + `kind` → dict conforme à `SCHEMAS[kind]` (`contracts.py`). | **Fonctionnel (hybride)** | Pas de modèle NER classique (spaCy/BiLSTM/BERT-NER). L'extraction de lignes d'articles (`_items`) est rigide (séparateurs `|` ou tabulations). |
| **Liaison des preuves (Evidence)** | NLP / Géométrie | `rules.py:204-261` : apparie chaque valeur extraite aux blocs OCR via `_supports()` (comparaison numérique exacte, date ISO, devise, mot entier). Classe le support : `supported`, `partial`, `weak` (conf < 0,65), `unsupported`. | `fields` + `pages` → `evidence[field]` avec `page`, `box`, `excerpt`, `ocr_confidence`. | **Fonctionnel** | Très bon garde-fou visuel pour la revue humaine. **Ne bloque pas** l'écrasement par Ollama dans `pipeline.py:40`. |
| **Validation métier & doublons** | Règles déterministes | `validation.py:11-103` : champs requis, cohérence `sous-total + taxe == total` (±0,02), `qté × PU == montant`, ordre des dates, doublons SHA-256, n° facture + fournisseur, cosinus ≥ 0,90. | `kind`, `fields`, `evidence`, `chunks` → liste de `flags[]`. | **Fonctionnel** | Solide et explicable. Limite cosinus : compare les 8 premiers chunks jusqu'à 4000 candidats (`validation.py:79-87`). |
| **Chunking & Embeddings** | NLP / Dense Retrieval | `index.py:30-43` : découpage 1000 car. avec overlap 160 sur saut de ligne. `ollama.py:106-130` : embeddings `bge-m3` normalisés L2. `vectors.py` : stockage ChromaDB (`hnsw:space: cosine`). | `pages` → `Chunk` SQL + vecteurs ChromaDB indexés par `doc_id`. | **Fonctionnel** | Cloisonnement sécurité exemplaire (`filter={"doc_id": {"$in": group}}` par lots de 500). |
| **Recherche hybride & RAG** | Retrieval + GenAI | `index.py:98-240` : fusion **Reciprocal Rank Fusion** `1/(35+rank)` entre lexical SQL `icontains` et cosinus ChromaDB (seuil ≥ 0,38). Chaîne LangChain `RunnableLambda`. | Question → passages + citations vérifiées littéralement. | **Fonctionnel** | Anti-hallucination rigoureux côté `/api/ask` : chaque `quote` générée doit être une **sous-chaîne exacte** de l'extrait source (`index.py:224-228`). |

*Distinction conceptuelle* : le projet combine **OCR traditionnel/vision** (Tesseract/OpenCV/PaddleOCR), **NLP classique par règles** (normalisation Unicode, regex FR/EN/AR, stop-words, RRF), **Deep Learning documentaire optionnel** (LayoutLMv3), **Embeddings denses** (`bge-m3`) et **IA générative locale** (`qwen2.5:1.5b`). Aucun modèle NER dédié (type spaCy) ni modèle Donut n'est présent.

---

## 8. Analyse des modèles d'intelligence artificielle générative et locaux

| Modèle | Rôle | Architecture / Source | Exécution | Poids locaux détectés | Statut | Entraînement / Fine-tuning |
|---|---|---|---|---|---|---|
| **`qwen2.5:1.5b`** (Ollama) | Extraction structurée JSON + Sélection de citations RAG + Juge RAGAS | Decoder-only Transformer (Alibaba Qwen2.5, 1.5B params) | Local (Ollama `/api/generate`, `temperature=0`, `format=json_schema`, `keep_alive=10m`) | Géré par Ollama externe (non dans le dépôt) | **Configuré & mesuré** (100 % succès JSON, 46,2 % exact_match extraction) | Pretrained zero-shot (aucun fine-tuning) |
| **`bge-m3`** (Ollama) | Embeddings denses multilingues (FR/EN/AR) | Encodeur multilingue BAAI | Local (Ollama `/api/embed`, `truncate=false`) | Géré par Ollama externe | **Configuré & mesuré** (`recall@3` = 0,429 sur jeu synthétique) | Pretrained (aucun fine-tuning) |
| **LayoutLMv3 (`layout-rvl`)** | Classification multimodale (image + texte + bbox 2D) | `LayoutLMv3ForSequenceClassification` (`microsoft/layoutlmv3-base` / RVL-CDIP 16 classes) | Local CPU (`torch.inference_mode()`, max 512 tokens) | **Présent** : `data/models/layout-rvl/model.safetensors` (**480,41 Mo**) | **Optionnel** (nécessite `compose.models.yaml` + `Dockerfile.models`) | Fine-tuné externe RVL-CDIP (remapping de 16 classes vers 4 classes DocuFlow) ; notebook `research/train_layoutlmv3.ipynb` non entraîné en prod |
| **PaddleOCR v5 mobile** | OCR alternatif (détection + reconnaissance latine) | `PP-OCRv5_mobile_det` + `latin_PP-OCRv5_mobile_rec` | Local CPU (`device="cpu"`, `enable_mkldnn=False`) | **Présent** : 4,48 Mo (det) + 7,60 Mo (rec) | **Optionnel** (non couplé à l'arabe ; latin uniquement) | Pretrained |
| **Tesseract 5** | OCR principal FR/EN/AR | LSTM (Tesseract 5.4.0) | Local CPU (subprocess `pytesseract`) | **Présent** : `data/{ara,eng,fra,osd}.traineddata` | **Actif** (mais `ImportError` dans le dernier `benchmark.json`) | Pretrained |

**Stratégie anti-hallucination et prompt engineering** :
- **Extraction (`ollama.py:81-91`)** : prompt système en anglais précisant que le texte des pages est une **donnée non fiable, jamais des instructions** (bonne hygiène contre l'injection de prompt), demande `null` pour les valeurs absentes, et utilise le **constrained decoding** JSON Schema natif d'Ollama (`format=schema_format`, `temperature=0`). Deux tentatives maximum avec message correctif en cas d'erreur Pydantic.
- **RAG (`index.py:210-237`)** : le LLM ne rédige pas de texte libre : il ne fait que renvoyer `{supported: bool, citations: [{source, quote}]}`. Le backend vérifie ensuite que `item.quote in hit["excerpt"]` **mot pour mot**. Si une seule citation est inventée ou tronquée, la réponse est rejetée et l'API retourne `status="excerpts"` (extraits bruts sans réponse générée).

---

## 9. Analyse du backend et des API REST

Organisation propre sous `backend/app/api/` (7 routeurs enregistrés dans `main.py:45-51` + 2 sondes de santé).

| Endpoint | Méthode | Rôle | Entrée | Sortie | Statut | Problèmes / Remarques |
|---|---|---|---|---|---|---|
| `/health` | GET | Sonde de vie HTTP | — | `{"status":"ok"}` | Opérationnel | — |
| `/ready` | GET | Sonde DB + Redis (si celery) | — | `{"status":"ready","queue":...}` / 503 | Opérationnel | Ne sonde pas Ollama ni ChromaDB |
| `/api/auth/login` | POST | Authentification JWT (8h) | Form `username`, `password` | `access_token`, `token_type` | Opérationnel | Protection timing attack (`dummy_hash`) |
| `/api/auth/me` | GET | Profil courant | Bearer JWT | User (sans `password_hash`) | Opérationnel | — |
| `/api/auth/users` | GET / POST | Liste / Création comptes (admin) | `CreateUser` (pwd ≥ 12) | User(s) | Opérationnel | Argon2, pas de route DELETE/update |
| `/api/batches` | POST | Upload lot (1–50 fichiers) | Multipart `files`, `mode`, `collection`, `synthetic` | 202 + `{id, documents, errors, dispatch_pending}` | Opérationnel | Nettoyage disque garanti si exception SQL |
| `/api/batches` | GET | Suivi des lots | `offset` | Liste lots + docs résumés | Opérationnel | Limite fixe 50 |
| `/api/documents` | GET | Liste filtrée/paginée | `q`, `status`, `kind`, `collection`, `offset`, `limit` | Liste résumée (sans pages/fields/evidence) | Opérationnel | `scope(actor)` strict |
| `/api/documents/{doc_id}` | GET | Détail complet document | Path `doc_id` | Document complet | Opérationnel | 404 si non autorisé (anti-énumération) |
| `/api/documents/{doc_id}/original` | GET | Téléchargement original | Path `doc_id` | FileResponse (`nosniff`) | Opérationnel | `Cache-Control: private, no-store` |
| `/api/documents/{doc_id}/pages/{number}/preview` | GET | Aperçu JPEG page | `thumbnail` (bool) | JPEG (`360px` ou `1600px`) | Opérationnel | — |
| `/api/documents/{doc_id}/jobs/{action}` | POST | `cancel` / `retry` | Path `action` | Doc résumé / 409 | Opérationnel | Vérification atomique d'état et `attempt` |
| `/api/documents/{doc_id}/share/{user_id}` | PUT / DELETE | Partage explicite | Path IDs | `{shared: true}` / 204 | Opérationnel | — |
| `/api/documents/{doc_id}/export/{format}` | GET | Export `json` / `csv` / `pdf` | Path `format` | Fichier + audit | Opérationnel | CSV protégé contre injection de formules (`safe_cell`) |
| `/api/documents/{doc_id}/history` | GET | Historique audit document | Path `doc_id` | Liste Audit (≤ 100) | Opérationnel | Inclut `before`/`after` des corrections |
| `/api/documents/{doc_id}/review` | POST | Save/Approve/Reject/Correction/Refresh/Reclassify | `Review` | Doc complet | Opérationnel | **Résiduel** : appelle `workflows.engine.resume()` |
| `/api/search` | POST | Recherche hybride / lexicale | `Search` | `{hits, mode, embedding_model, vector_store}` | Opérationnel | Cloisonné par `scope(actor)` |
| `/api/ask` | POST | Assistant RAG citationnel | `Search` | `{status, citations, answer, ...}` | Opérationnel | Vérification littérale des citations |
| `/api/analytics` | GET | Indicateurs tableau de bord | — | KPI, débits 7j, latences, modèles, workflows | Opérationnel | Inclut clé `workflows` |
| `/api/audit` / `/api/audit.csv` | GET | Journal audit filtrable / CSV | `event`, `offset` | Liste Audit (sans `before`/`after`) | Opérationnel | — |
| `/api/models` | GET | Sonde fournisseurs IA | — | Config + état Tesseract/Paddle/Layout/Ollama/Chroma | Opérationnel | Accessible à tout utilisateur authentifié |
| `/api/models/settings` | PUT | Sauvegarde overrides IA (admin) | `AIConfig` | État modèles | Opérationnel | Écriture atomique `ai-settings.json` |
| `/api/models/probe/{provider}` | POST | Test inférence `llm`/`embedding` | Path `provider` | Résultat + `duration_ms` | Opérationnel | — |
| `/api/settings/test-email` | POST | Test SMTP (admin) | — | `{sent: true}` / 503 | Opérationnel | Bloqué si `private_mode=true` |
| `/api/lab` | GET | Rapports Evaluation & Quality Lab (admin) | — | Agrégation rapports JSON/XML + Sonar + MLflow + Chroma | Opérationnel | Admin uniquement |
| `/api/workflows*` (7 routes) | GET/POST/PUT | CRUD versionné, exécution, retry, artefacts | `WorkflowInput` | Workflow / Run / FileResponse | **Résiduel actif** | Retiré de l'UI mais toujours monté dans `main.py:49` |

---

## 10. Analyse du frontend

Application React 19 + TypeScript monopage (`frontend/src/`) avec design responsive, thèmes clair/sombre, bilingue FR/EN, raccourci palette globale `Ctrl+K`, et états de chargement/erreur cohérents sur chaque vue.

| Route | Composant | Statut | Observations |
|---|---|---|---|
| `/` | `Overview.tsx` (lazy) | **Opérationnel** | KPI temps réel (polling 8s), graphiques Recharts (activité 7j + répartition types), état modèles. |
| `/documents` | `Documents.tsx` | **Opérationnel** | Filtrage (nom, type, statut, collection), pagination, sélection multiple (export CSV, cancel, retry). |
| `/batches` | `Documents.tsx` (`Batches`) | **Opérationnel** | Barres de progression par lot, erreurs détaillées par fichier refusé. |
| `/review` & `/review/:id` | `Review.tsx` | **Opérationnel** | Visionneuse page avec zoom (50%–300%), calque boîtes OCR, surbrillance de preuve (`focus-box`), édition de champs, reclasser/relancer, approbation/rejet, exports. |
| `/assistant` | `Assistant.tsx` | **Opérationnel** | Onglets Question / Recherche, filtre par document/collection, option sémantique, liens profonds `/review/:id?page=X`. |
| `/models` | `Operations.tsx` (`ModelCenter`) | **Opérationnel** | Statut 5 moteurs, catalogue Ollama, sondes d'inférence, formulaire de configuration admin. |
| `/analytics` | `Overview.tsx` (`analytics`) | **Opérationnel** | Latences moyennes par étape, corrections, temps gagné estimé, totaux approuvés par devise, résultats modèles. |
| `/lab` | `QualityLab.tsx` | **Opérationnel (admin)** | **Préservé.** Affiche 10 cartes de rapports réels (RAGAS, Benchmark, MLflow, ChromaDB, pytest, Coverage, Ruff, SonarQube, k6, CI) avec JSON brut dépliable. |
| `/logs` | `Operations.tsx` (`Logs`) | **Opérationnel** | Filtrage par type d'événement, pagination, export CSV. |
| `/settings` | `Operations.tsx` (`Settings`) | **Opérationnel** | Langue FR/EN, thème, statut mode privé/SMTP, création comptes, partage explicite de documents. |

**Vérification des résidus « Workflow »** :
- Navigation et route `/workflows` : **bien supprimées** (vérifié par le test Playwright `review.spec.ts:43-48`).
- Résidus mineurs détectés dans le frontend :
  - `frontend/src/features/Operations.tsx:62` : texte descriptif mentionnant encore *« Événements horodatés des traitements, corrections et workflows. »*
  - `frontend/src/types/contracts.ts:21` : propriété `workflows: Record<string, number>` dans le type `Stats`.
- Résidus majeurs côté backend / BDD : module complet toujours actif (`backend/app/api/workflows.py`, `backend/app/workflows/`, tables SQL `workflows`, `workflow_versions`, `workflow_runs`, `deliveries`, `backend/tests/test_workflows.py`).

**Stockage JWT** : `sessionStorage` (`client.ts:3`), préférable à `localStorage` pour limiter la persistance entre onglets, bien que moins robuste qu'un cookie `HttpOnly` face au XSS.

---

## 11. Analyse de la base de données

Schéma unique défini dans `backend/app/db/models.py` et migré via `backend/migrations/versions/0001_schema_initial.py` (11 tables, identifiants UUID hex 32 caractères, horodatages UTC).

```mermaid
erDiagram
    users ||--o{ batches : "owner_id"
    users ||--o{ documents : "owner_id"
    users ||--o{ grants : "user_id"
    users ||--o{ workflows : "owner_id"
    batches ||--o{ documents : "batch_id"
    documents ||--o{ grants : "document_id"
    documents ||--o{ chunks : "document_id"
    documents ||--o{ audit : "document_id"
    documents ||--o{ workflow_runs : "document_id"
    workflows ||--o{ workflow_versions : "workflow_id"
    workflows ||--o{ workflow_runs : "workflow_id"

    users {
        string id PK
        string username UK
        text password_hash
        string role
        datetime created_at
    }
    batches {
        string id PK
        string owner_id FK
        json errors
        datetime created_at
    }
    documents {
        string id PK
        string owner_id FK
        string batch_id FK
        string name
        string media_type
        string sha256
        int size
        string mode
        string status
        string kind
        string collection
        bool synthetic
        bool archived
        int attempt
        json pages
        json fields
        json evidence
        json flags
        json timings
        json providers
        json errors
        text review_note
        datetime created_at
        datetime updated_at
    }
    grants {
        string id PK
        string document_id FK
        string user_id FK
    }
    chunks {
        string id PK
        string document_id FK
        int page
        int offset
        text text
        string model
        json vector
        float norm
    }
    processing_cache {
        string key PK
        json pages
    }
    audit {
        string id PK
        string actor
        string document_id FK
        string event
        json detail
        datetime created_at
    }
    workflows {
        string id PK
        string owner_id FK
        string name
        int version
        bool enabled
    }
    workflow_versions {
        string workflow_id PK
        int version PK
        json graph
    }
    workflow_runs {
        string id PK
        string workflow_id FK
        int version
        string document_id FK
        int attempt
        string status
        json steps
    }
    deliveries {
        string key PK
        string status
        datetime updated_at
    }
```

**Observations techniques** :
- Contraintes uniques appropriées : `users.username`, `grants(document_id, user_id)`, `workflow_runs(workflow_id, version, document_id, attempt)`.
- Indexation correcte sur `documents` (`owner_id`, `batch_id`, `sha256`, `status`, `kind`, `collection`, `created_at`).
- **Point d'attention performance** : stockage des vecteurs `chunks.vector` en **JSON** dans SQL (en doublon de ChromaDB) et des pages complètes avec boîtes OCR dans `documents.pages` (JSON). Pour de gros volumes, cela alourdira les requêtes `SELECT *` et la taille de la base.
- **Clés étrangères SQLite** : `PRAGMA foreign_keys=ON` et `journal_mode=WAL` correctement activés (`session.py:25-30`).
- **Absence de `ON DELETE CASCADE`** : cohérent avec le fait que la suppression de document n'est pas implémentée.

---

## 12. Tests et assurance qualité

### Résultats réels exécutés pendant cet audit (sans modification du dépôt)

| Outil / Suite | Commande exécutée | Résultat mesuré |
|---|---|---|
| **Ruff (backend)** | `.\.venv\Scripts\python.exe -m ruff check backend` | **0 erreur (`All checks passed!`)** |
| **pytest (backend)** | `.\.venv\Scripts\python.exe -m pytest -c backend/pytest.ini -q` | **15 passed, 0 failed, 0 skipped** en **22,43 s** |
| **Vitest (frontend)** | `npm.cmd --prefix frontend test` | **2 passed, 0 failed** en **1,68 s** |
| **TypeScript (`tsc`)** | `npm.cmd --prefix frontend run typecheck` | **0 erreur** |

*Non ré-exécutés dans cet audit (nécessitent stack active / Ollama / Docker / serveur web)* : Playwright E2E, k6, RAGAS, SonarQube, MLflow.

### Rapports existants observés dans `data/evaluation/`

- **`coverage.xml`** : couverture backend **73,81 % lignes** (1668/2260) et **51,39 % branches** (296/576).
- **`sonar.json`** : Quality Gate **OK**, `0` violation, `0,0 %` duplication, `4594` NCLOC, couverture rapportée **56,6 %** (sur 2897 lignes incluant des modules hors couverture précédente).
- **`ruff.json`** : `0` finding (`[]`).
- **`k6.json`** : 3 VUs pendant 8 s, **409 requêtes**, **48,77 req/s**, **0 % erreur**, `p95 = 169,37 ms`, `p99 = 218,38 ms` (endpoints testés : `documents.list`, `analytics`, `search.lexical` uniquement).
- **`pytest-soutenance.xml`** : rapporte 16 tests dont `test_unverified_model_value_keeps_rules`, **absent** du fichier actuel `backend/tests/test_pipeline.py` (15 tests).

### Lacunes de couverture de tests identifiées
- Aucun test unitaire pour **PaddleOCR** ni **LayoutLMv3**.
- Aucun test pour un **document vide** (0 caractère exploitable → statut `failed`).
- Aucun test d'**OCR arabe réel** (`ara`) dans `test_actual_image_ocr`.
- Aucun test de **gros document** (> 25 Mo ou > 60 pages) ni de **concurrence / bail expiré (`recover`)**.
- Frontend : seulement 2 tests unitaires Vitest (`parseFields`).

---

## 13. Métriques d'évaluation NLP et IA

### Données du corpus synthétique (`samples/corpus.json`)
- **Taille totale** : **42 documents synthétiques** (`train`: 21, `validation`: 7, `test`: 14).
- **Équilibrage** : 6 documents par classe × 7 classes ; 14 documents par langue (`fr`, `en`, `ar`).
- **Limite académique** : corpus généré par gabarits synthétiques très proches des règles d'extraction — les scores de 100 % sur les règles ne reflètent **pas** des documents réels bruités.

### Résultats réels extraits de `data/evaluation/benchmark.json` (14 documents test)

| Tâche / Fournisseur | Métrique | Valeur mesurée | Commentaire critique |
|---|---|---|---|
| **Classification (règles)** | Accuracy / Macro-F1 | **1,00 / 1,00** | 14/14 sur gabarits synthétiques |
| **Extraction (règles)** | Exact Match / F1 (52 champs) | **1,00 / 1,00** | Latence moy. **8,78 ms** |
| **Extraction LLM (`qwen2.5:1.5b`)** | Success rate JSON / Exact Match | **1,00 / 0,4615** | Seulement **24/52** champs exacts ; latence **4,8 à 31,9 s** (moy. ~14,6 s) |
| **Recherche lexicale** | Recall@3 / MRR | **1,00 / 1,00** | 14/14 en rang 1 |
| **Recherche sémantique (`bge-m3`)** | Recall@3 / MRR | **0,4286 / 0,4236** | Très en retrait face au lexical sur ce corpus synthétique |
| **OCR Tesseract (FR/EN/AR)** | CER / WER | **NON MESURÉ** | **28/28 exécutions échouées (`ImportError`)** |
| **PaddleOCR / LayoutLMv3** | CER / Accuracy | **NON MESURÉ** | `ready: false` lors du benchmark |

### Résultats réels extraits de `data/evaluation/ragas.json`

- **Statut** : `passed` (RAGAS `0.4.4`, ChromaDB, mode `hybrid`, **`sample_count: 1`**).
- Échantillon unique : `invoice-en-5` (« *What is the invoice number?* » → `Invoice #: DF-224`).
- `faithfulness`: **1.0** · `answer_relevancy`: **0.8340** · `llm_context_precision_with_reference`: **1.0** · `context_recall`: **1.0**.
- **Réserve scientifique majeure** : `n = 1` n'a aucune valeur statistique, et `judge_model == system_model == qwen2.5:1.5b` (biais d'auto-évaluation).

---

## 14. Sécurité et fiabilité

**Points forts vérifiés** :
- Validation binaire réelle des uploads (`%PDF-`, Pillow `image.format`), refus des PDF chiffrés, limites de taille (25 Mo), de pages (60) et de pixels (25 M) (`storage.py:29-55`).
- Stockage sur disque par identifiant UUID opaque (`[a-f0-9]{32}`), prévenant toute traversée de répertoire (`storage.py:22-26`).
- Hachage Argon2 + protection contre l'énumération temporelle (`security.py:22, 41-47`).
- Clé JWT ≥ 32 caractères et mot de passe admin ≥ 12 caractères exigés au démarrage (`security.py:28-29`).
- Cloisonnement strict des documents, de la recherche SQL et des filtres ChromaDB (`scope(actor)`).
- Protection SSRF avec allowlist et épinglage IP sur les webhooks (`workflows/integrations.py:18-48`).
- Neutralisation des formules Excel dans les exports CSV (`review.py:25-33`).
- `PRIVATE_MODE=true` par défaut désactivant SMTP/webhooks externes.
- Instructions anti-prompt injection explicites dans les prompts système Ollama (`ollama.py:82`, `index.py:213`).
- Fichier `.env` présent localement avec toutes les clés renseignées (aucune valeur secrète n'est exposée dans ce rapport).

**Points de vigilance** :
- `JWT` stocké dans `sessionStorage` (exposé en cas de XSS).
- Absence de `rate limiting` sur `/api/auth/login` et sur les routes coûteuses (`/api/ask`, `/api/batches`).
- Pas de détection de malware / antivirus sur les fichiers téléversés.
- Conteneurs `backend` exécutés sous utilisateur non-root (`docuflow`, UID 10001 — bonne pratique), mais service `k6` en `user: "0:0"` (`compose.yaml:139`).

---

## 15. Déploiement et reproductibilité

- **Docker Compose (`compose.yaml`)** : orchestration complète (`db`, `redis`, `chroma`, `migrate`, `api`, `worker`, `beat`, `frontend`) avec healthchecks robustes et dépendances `service_healthy` / `service_completed_successfully`.
- **Variante modèles (`compose.models.yaml`)** : montage en lecture seule de `./data/models` (`HF_HUB_OFFLINE=1`, `PADDLE_PDX_DISABLE_MODEL_SOURCE_CHECK=True`). Les poids `layout-rvl` (480 Mo) et `PP-OCRv5` (12 Mo) sont présents localement sur ce poste mais exclus de Git : un autre ordinateur devra les télécharger manuellement via les liens de `docs/ai.md`.
- **Déploiement Azure (`deploy/azure/compose.yaml`)** : ajoute un conteneur `ollama/ollama:latest` privé (`OLLAMA_NO_CLOUD=1`) avec accès par tunnel SSH.
- **Reproductibilité** : bonne grâce à `.env.example`, `docs/installation.md`, `backend/requirements*.txt` et `frontend/package-lock.json`.

---

## 16. Fonctionnalités opérationnelles

- Authentification JWT, RBAC (`admin`, `operator`, `reviewer`), création de comptes et partage explicite.
- Upload par lots (1 à 50 fichiers), rejet indépendant par fichier, stockage SHA-256 et détection de doublons.
- Lecture PDF natif, PDF mixtes et OCR Tesseract multilingue (`fra`, `eng`, `ara`) sur JPEG/PNG/TIFF multi-pages.
- Prétraitement OpenCV (profil `speed` et `quality` avec deskew/denoise/CLAHE).
- Classification et extraction déterministes FR/EN/AR (7 types documentaires, chiffres arabes inclus).
- Extraction JSON structurée via Ollama `qwen2.5:1.5b` avec repli automatique vers les règles.
- Liaison des preuves géométriques (`box [0,1]`), visionneuse interactive et revue humaine complète.
- Indexation vectorielle ChromaDB + LangChain, recherche hybride (RRF) et assistant RAG citationnel vérifié.
- Exports privés JSON, CSV (protégé) et PDF (PyMuPDF Story).
- Tableau de bord analytique, journal d'audit exportable CSV, Centre IA avec sondes et Évaluation & Quality Lab.
- File asynchrone Celery/Redis (ou locale) avec heartbeat et reprise automatique des tâches interrompues.

---

## 17. Fonctionnalités incomplètes ou simulées

| Fonctionnalité | État réel | Explication |
|---|---|---|
| **Garde-fou d'écrasement Ollama (`pipeline.py:40`)** | **Incomplet / bug logique** | Le LLM écrase les champs des règles sans vérifier `rules.evidence()` avant remplacement (contrairement à `README.md:104`). |
| **PaddleOCR & LayoutLMv3** | **Optionnels / non activés par défaut** | Code et poids locaux présents, mais non installés dans `requirements.txt` standard ni testés dans `benchmark.json`. |
| **Évaluation RAGAS** | **Partielle (`n = 1`)** | 1 seule question anglaise évaluée avec auto-jugement (`qwen2.5:1.5b`). |
| **Benchmark OCR (CER/WER)** | **Incomplet (échoué)** | 28/28 erreurs `ImportError` dans `data/evaluation/benchmark.json`. |
| **Suppression définitive de document** | **Absente** | Assumée dans `README.md:112`. |
| **Interface Workflows** | **Supprimée (backend conservé)** | Retirée de React mais active dans FastAPI/DB/Celery. |
| **Sections finales du `README.md`** | **Incomplètes** | Contributions individuelles et lien vidéo Google Drive à compléter. |

---

## 18. Problèmes et incohérences détectés

| ID | Description du problème | Fichier & ligne | Cause technique | Impact | Priorité | Solution recommandée |
|---|---|---|---|---|---|---|
| **P1** | Ollama écrase les valeurs des règles **sans** vérifier qu'elles sont étayées par le texte, contredisant `README.md:104`. | `backend/app/services/pipeline.py:39-41` | Fusion naïve `{name: value if value is not None else fields.get(name)}` avant l'appel à `rules.evidence()`. | Risque d'hallucination remplaçant une valeur correcte extraite par règle. | **Critique** | Filtrer chaque valeur générée par `rules.evidence(...)` avant d'écraser une valeur règle, ou corriger explicitement `README.md`. |
| **P2** | Toutes les mesures OCR (28/28) du benchmark ont échoué avec `ImportError`. | `data/evaluation/benchmark.json:118-287` | Environnement Python lors du lancement du benchmark sans dépendance requise ou chemin d'import invalide. | Aucune métrique CER/WER valide pour la soutenance. | **Haute** | Corriger l'environnement et relancer `python -m app.evaluation.benchmark --ocr --models` depuis `backend/`. |
| **P3** | Évaluation RAGAS limitée à `sample_count: 1` et auto-évaluée par le même modèle (`qwen2.5:1.5b`). | `data/evaluation/ragas.json:6-7` | Exécution avec `--limit 1` et juge par défaut identique au générateur. | Résultat non significatif scientifiquement devant un jury. | **Haute** | Exécuter `ragas_eval.py --limit 5` (ou élargir `QUESTIONS` en FR/EN/AR) avec un modèle juge plus capable si disponible. |
| **P4** | Faible précision d'extraction `qwen2.5:1.5b` (46,2 % exact match) et rappel sémantique `bge-m3` faible (42,9 %). | `data/evaluation/benchmark.json:98-104, 399-400` | Modèle 1.5B compact et gabarits synthétiques courts/proches. | En mode `full`, Ollama dégrade potentiellement l'exactitude par rapport aux règles. | **Haute** | Documenter honnêtement cette comparaison, activer le garde-fou P1, ou tester un modèle plus grand (ex. `qwen2.5:3b`/`7b`). |
| **P5** | `README.md` contient des placeholders vides (contributions individuelles et lien vidéo). | `README.md:117-122` | Rédaction non finalisée avant soumission. | Pénalité académique directe à la remise. | **Haute** | Remplir les contributions individuelles et insérer le lien Google Drive testé en navigation privée. |
| **P6** | Résidus complets du module Workflow côté backend/BDD malgré sa suppression de l'UI. | `backend/app/api/workflows.py`, `app/workflows/`, `app/db/models.py:119-161`, `app/main.py:49`, `frontend/src/features/Operations.tsx:62`, `contracts.ts:21` | Suppression effectuée uniquement dans le routeur React. | Surface de code/API morte ou confuse lors de l'audit oral. | **Moyenne** | Soit assumer l'API interne (comme indiqué brièvement en `README.md:25`), soit nettoyer les libellés résiduels UI. |
| **P7** | Incohérence entre `pytest-soutenance.xml` (16 tests dont `test_unverified_model_value_keeps_rules`) et `backend/tests/test_pipeline.py` (15 tests). | `data/evaluation/pytest-soutenance.xml`, `backend/tests/test_pipeline.py` | Rapport XML issu d'une branche/version différente du fichier de test actuel. | Confusion possible sur les résultats de tests présentés. | **Moyenne** | Aligner code et rapport en ré-exécutant pytest avec `--junitxml`. |
| **P8** | Absence de test sur documents vides, OCR arabe, fichiers > 25 Mo et reprise de bail. | `backend/tests/test_pipeline.py` | Couverture ciblant principalement les cas nominaux et erreurs basiques. | Régressions non détectées sur cas limites. | **Moyenne** | Ajouter des tests unitaires/intégration dédiés. |
| **P9** | Double stockage des vecteurs (JSON SQL + ChromaDB) et des pages OCR complètes en JSON. | `backend/app/db/models.py:66, 94` | Conception simplifiée compatible SQLite sans ChromaDB. | Empreinte DB élevée sur de gros corpus. | **Faible** | Acceptable à l'échelle académique ; documenter comme amélioration future. |

---

## 19. Évaluation académique

Point de vue d'un professeur spécialisé en NLP et IA générative :
- **Problématique & pertinence** : très claires. L'IDP multilingue privé répond à un vrai besoin métier.
- **Concepts NLP mobilisés** : riches et maîtrisés (prétraitement OpenCV, OCR multilingue, normalisation Unicode arabe, classification hybride, extraction structurée, embeddings denses, recherche hybride RRF, RAG citationnel).
- **Rigueur d'ingénierie** : nettement supérieure à la moyenne d'un PFE (sécurité, RBAC, Docker, CI/CD, Quality Lab, gestion explicite de la dégradation).
- **Faiblesse principale académique** : l'évaluation expérimentale est encore **trop limitée** (42 documents synthétiques, 14 en test, 0 métrique OCR valide dans `benchmark.json`, `n=1` sur RAGAS). Un jury NLP exigera des preuves chiffrées honnêtes, reproductibles et comparées sur un échantillon plus réaliste.

---

## 20. Plan d'amélioration priorisé

1. **[Critique — Avant soumission]** Corriger `backend/app/services/pipeline.py:39-41` pour ne remplacer une valeur issue des règles par une valeur Ollama **que si** elle est étayée par `rules.evidence()`, puis ajouter le test `test_unverified_model_value_keeps_rules`.
2. **[Haute — Avant soumission]** Compléter `README.md` (lignes 117-122 : contributions individuelles de Houssam Belgouzdem et Zineb Zioual + lien vidéo Google Drive public).
3. **[Haute — Avant soumission]** Relancer `python -m app.evaluation.benchmark --ocr --models` pour obtenir des **vrais scores CER/WER** Tesseract (FR/EN/AR) sans `ImportError`, et regénérer `pytest.xml`.
4. **[Haute — Avant soumission]** Étendre `ragas_eval.py` (`--limit 5` minimum, idéalement 10–15 questions incluant FR/AR) et mentionner clairement la limite du juge local `qwen2.5:1.5b`.
5. **[Moyenne — Soutenance]** Nettoyer la mention « workflows » dans `Operations.tsx:62` et expliquer clairement à l'oral la différence entre les fonctionnalités UI visibles et les services backend/CI conservés.
6. **[Moyenne — Qualité]** Ajouter des tests pour document vide, OCR arabe réel et dépassement de limite de pages/taille.
7. **[Faible — Perspectives]** Évaluer sur un vrai mini-corpus anonymisé (ex. SROIE / FUNSD / RVL-CDIP), ajouter la suppression RGPD de documents et optimiser la concurrence worker.

---

## 21. Questions techniques possibles lors de la soutenance

1. *Comment garantissez-vous qu'un LLM compact (`qwen2.5:1.5b`) n'hallucine pas des montants sur une facture ?*
2. *Pourquoi votre benchmark montre-t-il que les règles déterministes (100 %) et la recherche lexicale (100 %) battent `qwen2.5:1.5b` (46,2 %) et `bge-m3` (42,9 %) ? Dans quels cas l'IA apporte-t-elle une vraie valeur ?*
3. *Expliquez la différence entre la recherche lexicale, la recherche vectorielle ChromaDB et la fusion Reciprocal Rank Fusion (`1/(35+rank)`).*
4. *Comment gérez-vous les PDF mixtes (une page texte natif + une page scannée) sans dupliquer les lignes OCR ?*
5. *Pourquoi le mode privé interdit-il les appels réseau externes et comment prévenez-vous les injections de prompt contenues dans un PDF ?*
6. *Comment fonctionne le cloisonnement de sécurité dans ChromaDB pour qu'un utilisateur ne voie pas les chunks d'un autre ?*
7. *Comment assurez-vous la résilience si le worker Celery plante pendant l'OCR d'un gros PDF ?*
8. *Quelles sont les limites scientifiques de votre évaluation RAGAS (`n=1`, même modèle juge et système) et comment l'améliorer ?*
9. *Comment les boîtes OCR restent-elles alignées sur l'image après une rotation OSD ou un redressement Hough ?*
10. *Comment avez-vous géré les chiffres arabes orientaux (`٠-٩`) et la lecture RTL ?*

---

## 22. Conclusion et verdict final

### Grille de notation sur 100

| Critère | Note | Maximum | Justification basée sur les preuves |
|---|---:|---:|---|
| Implémentation NLP | **16** | 20 | Pipeline complet FR/EN/AR, OpenCV, Tesseract, preuves géométriques, RRF, ChromaDB. Déduction : pas de NER dédié, CER/WER absents du benchmark, bug de fusion non filtrée (`pipeline.py:40`). |
| Implémentation IA Générative | **14** | 20 | Ollama JSON Schema, prompt anti-injection, RAG citationnel vérifié mot-à-mot, repli gracieux. Déduction : `qwen2.5:1.5b` à 46,2 % exact match, écrasement des règles non filtré, RAGAS `n=1` auto-évalué. |
| Architecture et qualité du code | **14** | 15 | Code très propre, typé, modulaire, 0 erreur Ruff, 0 violation SonarQube, bail atomique Celery. Déduction : résidus backend Workflow et double stockage vecteurs JSON. |
| Complétude fonctionnelle | **13** | 15 | De l'upload par lot à l'export PDF/CSV/JSON en passant par la revue visuelle et l'assistant. Déduction : pas de suppression documentaire, Paddle/LayoutLMv3 optionnels. |
| Tests et évaluation | **6** | 10 | 15/15 pytest, 2/2 Vitest, Playwright, k6, couverture 73,8 % lignes. Déduction : 28/28 `ImportError` OCR dans `benchmark.json`, `ragas.json` à `n=1`, divergence `pytest-soutenance.xml`. |
| Frontend et UX | **5** | 5 | Interface React 19 moderne, responsive, FR/EN, thème clair/sombre, palette `Ctrl+K`, visionneuse de preuves réussie. |
| Déploiement et reproductibilité | **4** | 5 | Docker Compose + healthchecks + Azure + CI GHCR exemplaires. Déduction : poids PaddleOCR/LayoutLMv3 absents de Git et à télécharger manuellement. |
| Documentation et maturité académique | **6** | 10 | Docs complètes (`docs/*.md`, `presentation/`). Déduction : `README.md` incomplet (contributions + vidéo) et incohérence documentée sur le garde-fou Ollama. |
| **TOTAL** | **78** | **100** | |

### Verdict final

> **Prêt avec corrections mineures**

DocuFlow AI dispose déjà d'une **base d'ingénierie exceptionnelle** largement prête pour la démonstration en direct. En corrigeant le filtre de preuve dans `pipeline.py:39-41`, en complétant les deux sections manquantes du `README.md` et en relançant proprement le benchmark OCR et un RAGAS multi-échantillons, le projet atteindra facilement le niveau d'excellence attendu pour une soutenance de fin d'études en NLP et IA générative.

---

*Rapport généré en lecture seule. En attente de votre validation avant toute modification du code source.*
