# Architecture

```mermaid
flowchart LR
  Web[React et Vite] --> API[FastAPI et JWT]
  API --> DB[(PostgreSQL ou SQLite)]
  API --> Store[(Volume privé des originaux)]
  API --> Queue[(Redis)]
  Queue --> Worker[Celery]
  Worker --> Store
  Worker --> OCR[Tesseract et PaddleOCR]
  Worker --> NLP[Règles et LayoutLMv3 facultatif]
  NLP --> Ollama[Ollama local]
  Ollama --> Chroma[(ChromaDB)]
  API --> Chroma
  API --> Lab[Laboratoire qualité]
  Lab --> Reports[pytest · Ruff · SonarQube · RAGAS · k6 · GitHub Actions]
  Lab --> MLflow[(MLflow)]
  Worker --> DB
  API --> Review[Revue et versions]
  Review --> DAG[DAG et journal des exécutions]
  DAG --> Integrations[SMTP et webhook HTTPS facultatifs]
```

Les fichiers sont nommés par une clé interne et conservés dans un volume privé, avec une empreinte SHA-256. La remise au worker intervient après le commit. Un lot persiste chaque succès et les erreurs individuelles. Chaque tentative acquiert le job par mise à jour conditionnelle et rafraîchit son bail pendant l'inférence. La file locale est adaptée à une seule instance de développement. En mode Compose, Redis persiste la file et Beat redistribue les entrées en attente ou les tentatives dont le bail a expiré.

Les documents sont limités au compte, aux destinataires d'un partage explicite ou à l'administrateur. Les jointures de recherche, pièces, exports et historiques reprennent ce périmètre. Les requêtes de liste sont paginées. Les originaux et aperçus passent toujours par le contrôle d'accès.

Un workflow utilise une version immuable du DAG. Les actions externes attendent l'approbation, utilisent HTTPS ou SMTP configuré, et sont désactivées par défaut. Les webhooks filtrent les noms DNS, épinglent une IP publique et n'acceptent pas les redirections. Une émission incertaine est conservée dans le registre d'envoi et ne se répète pas automatiquement.

## Paramètres

- `DATABASE_URL`, `STORAGE_DIR`, `REDIS_URL`, `QUEUE_MODE`, `WORKER_CONCURRENCY` définissent base, stockage et exécution.
- `JWT_SECRET`, `ADMIN_USERNAME`, `ADMIN_PASSWORD`, `CORS_ORIGINS` contrôlent l'accès initial.
- `MAX_UPLOAD_MB`, `MAX_PAGES`, `MAX_PIXELS` limitent les fichiers.
- `OCR_PROVIDER`, `OCR_PROFILE`, `OCR_LANGUAGES`, `TESSERACT_CMD`, `PADDLE_LANGUAGE`, `PADDLE_SPEED_DET_DIR`, `PADDLE_SPEED_REC_DIR`, `PADDLE_QUALITY_DET_DIR`, `PADDLE_QUALITY_REC_DIR` contrôlent l'OCR. Les chemins Paddle doivent exister dans le processus worker.
- `LAYOUT_CHECKPOINT` et `LAYOUT_LABELS` configurent le classificateur optionnel. Le second accepte un objet JSON ID → type.
- `OLLAMA_URL`, `COMPOSE_OLLAMA_URL`, `LLM_MODEL`, `EMBEDDING_MODEL`, `AI_TIMEOUT`, `CONTEXT_CHARS`, `SIMILARITY_THRESHOLD` contrôlent l'IA locale.
- `BASELINE_SECONDS` est la référence manuelle de l'estimation de temps gagné.
- `PRIVATE_MODE`, `WEBHOOK_ALLOWLIST`, `SMTP_HOST`, `SMTP_PORT`, `SMTP_USERNAME`, `SMTP_PASSWORD`, `SMTP_FROM`, `SMTP_STARTTLS` et `REVIEW_EMAIL` contrôlent les intégrations.

Un relais SMTP authentifié exige STARTTLS. La connexion TLS vérifie le certificat et le nom du serveur avant l'authentification.
