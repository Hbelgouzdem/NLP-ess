# DocuFlow AI — Master prompt for Codex (VS Code)

## 1. Mission and working rules

Act as a senior AI engineer, full-stack architect, QA engineer and product designer. Build **DocuFlow AI — Intelligent Document Processing & Business Automation** from scratch in the current empty VS Code workspace. This is a real engineering project for an NLP and Generative AI module at EMSI, not a UI mockup or tutorial. Reimplement the capabilities of the previous DocuFlow v1–v8 described below and improve them. Do not assume any previous code exists. Create the actual source/configuration files directly, execute available tests, fix defects and produce a runnable application. Never generate a shell script whose purpose is to create the project or start the application.

Use English identifiers and consistent naming; document and comment code in clear French. The UI should be French-first with English localization. Use real processing and clearly labeled synthetic examples. Never invent extraction results, metrics, model availability or passing tests.

## 2. Technology and project architecture

- React + TypeScript + Vite + Tailwind + shadcn/ui; Lucide, Recharts, React Flow; Framer Motion only where useful.
- FastAPI, Python, Pydantic, SQLAlchemy, Alembic, PostgreSQL; Redis + Celery for durable background jobs.
- OCR: Tesseract CPU baseline, PaddleOCR configurable quality/speed profiles, optional EasyOCR only if useful and supported. OpenCV/Pillow and PDF text extraction/rendering.
- Local Ollama LLM (Qwen 2.5 configurable default; smaller quantized model for CPU, Llama/Mistral optional), multilingual local embeddings (`bge-m3` default), optional LayoutLMv3 with a real compatible classification checkpoint. Do not require external paid AI APIs or API keys. Use n8n as an optional webhook integration, not a dependency for normal operation.
- Docker Compose with persistent volumes and health checks; Windows-friendly VS Code development experience. Keep model downloads separate from application startup, explain disk/RAM requirements, and make missing models actionable instead of crashing.

Create a clean modular monorepo resembling this structure (adjust where technically justified, avoid duplicate architecture):

```text
DocuFlow-AI/
├── .vscode/                 # launch.json, tasks.json, extensions.json
├── backend/
│   ├── app/
│   │   ├── main.py          # FastAPI entry point
│   │   ├── core/            # config, security, logging, dependencies
│   │   ├── api/             # routes and API dependencies
│   │   ├── db/              # session, models, repositories
│   │   ├── schemas/         # typed API and extraction contracts
│   │   ├── services/        # documents, validation, search, email, audit
│   │   ├── ai/              # OCR, preprocessing, classification, extraction,
│   │   │                    # local LLM, embeddings, RAG, provider registry
│   │   ├── workflows/       # graph validation and execution
│   │   ├── workers/         # Celery app and tasks
│   │   └── evaluation/      # reproducible benchmarks
│   ├── migrations/
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/
│   ├── src/
│   │   ├── app/             # router, providers, layout
│   │   ├── components/      # reusable UI and shared components
│   │   ├── features/        # feature-specific screens, components, hooks
│   │   ├── api/             # typed client
│   │   ├── hooks/           # shared hooks
│   │   ├── types/           # shared TypeScript contracts
│   │   ├── lib/             # utilities, formatting, localization
│   │   └── styles/          # theme and globals
│   ├── tests/
│   ├── package.json
│   └── Dockerfile
├── samples/                # synthetic documents and ground truth
├── research/               # LayoutLMv3 training/evaluation notebook, if applicable
├── docs/                   # architecture, API, AI, testing, VS Code setup
├── compose.yaml
├── .env.example
├── .gitignore
├── AGENTS.md
├── PLAN.md
└── README.md
```

Use small, cohesive files; typed interfaces; dependency injection; reusable components; clear boundaries between routes, services, models, and AI providers. Add a French module docstring/header to all authored source files, document public classes/functions/hooks/props (parameters, returns, exceptions where relevant), and comment meaningful logic blocks, preprocessing, model configuration, algorithms, fallback and security decisions. Do not dump everything into one file. Document environment keys and major dependencies. Never commit secrets, uploaded documents or generated model weights.

## 3. Essential end-to-end processing (restore v1–v8 capabilities)

Implement: upload → secure original storage/hash → queue → page extraction/preprocessing → OCR → classification → structured extraction → field evidence → business checks → human review → workflow → search/analytics.

- Single and batch drag-and-drop PDF, JPEG, PNG, multi-page TIFF; file signature, size/page limits, safe internal filenames. Batch progress and per-file status/errors, retries and cancellation where safe; one worker at a time by default on CPU, configurable bounded concurrency. Preserve successes if another file fails.
- Extract embedded PDF text page by page, fall back to OCR for scanned or insufficient-text regions/pages; handle mixed PDFs, image rotation, EXIF, JPEG/PNG single frames (never assume `n_frames` exists), corrupted files and encrypted PDFs explicitly. Preprocessing: deskew, denoise and adaptive contrast where beneficial. Preserve originals.
- Support FR/EN/AR (including RTL); explicitly report installed language/model availability. Store all recognized text, page numbers, normalized bounding boxes, OCR confidence when provided, provider, durations and error history. Never discard raw text merely because a field schema is small.
- Classify invoices, receipts/tickets, contracts, CVs, forms, general administrative and unknown documents. Detect receipts without the word “receipt”. Unknown documents use a general schema, not failure. Rule baseline plus optional genuine LayoutLMv3 inference with readiness/configuration checks, label mapping, image/words/boxes and version metadata. Provide a small labeled synthetic dataset (at least 24 varied documents) and reproducible training/evaluation notebook, with template-separated splits and honest limitations; untrained or missing checkpoints stay unavailable. Never simulate a trained classifier.
- Quick mode: deterministic local rules without LLM/embedding calls; Full mode: local LLM schema-constrained JSON, Pydantic validation, bounded retries, rule fallback and explicit degraded status. Missing data must remain null. Support configurable model, context budget, timeouts and low temperature; reuse loaded models and clients. Treat document text as untrusted data, ignore instructions embedded in it, and validate every output before actions.
- Typed schemas: invoice number/supplier/customer/dates/subtotal/tax/total/currency/line items; receipt merchant/date/time/items/totals/payment method; contract parties/dates/renewal/obligations; CV name/contact/education/skills/experience; form requester/reference/date/service; general labeled fields and full text. Support MAD, EUR and USD without guessing currency. Show every relevant extracted field, not just email or two generic fields. Allow reclassification, refreshing extraction and manual corrections without losing original/history.
- Confidence is evidence-based (OCR quality, textual/region support and validation rules), not an invented calibrated probability. Link fields to verified page/region evidence; keep unsure or unsupported fields for review. Use Decimal for monetary checks, flag subtotal + tax vs total mismatches, line-item discrepancies, missing fields, invalid dates and exact/semantic duplicate candidates; explain each flag. Human approval is required before sensitive external actions.

## 4. Innovative functional modules

1. **Overview / Command Center:** real KPIs, live queue, throughput, processing time, confidence/evidence coverage, pending reviews and recent activity. Time savings are clearly labeled estimates from configurable baseline.
2. **Documents and Batches:** searchable/filterable table, collections, bulk actions, preview, JSON/CSV export; progress timeline and batch summary. Store audit trail and document permissions.
3. **AI Review Studio:** split-screen original PDF/image with zoom, page navigation and OCR overlays on left; editable typed fields, confidence, missing fields, evidence and warnings on right. Clicking a field highlights its source. Approve, reject, request correction, reclassify and refresh fields.
4. **Ask Your Documents:** local RAG for individual documents and authorized collections. Index page-aware chunks covering entire documents, not only the beginning. Hybrid lexical + multilingual embeddings with cosine retrieval and optional ranking. Stream answers if practical, cite verified page/excerpt links, refuse unsupported answers, lexical fallback if Ollama is offline; never leak another user's documents.
5. **Semantic Search and Smart Risk:** search by meaning/keywords, exact hash and supplier/invoice duplicates, configurable similarity threshold for compatible embeddings, explainable risk/validation signals. Provide actionable review prioritization rather than fictional AI scores.
6. **Workflow Builder:** React Flow editable DAG with trigger, classification, condition, review, notification, export, archive and webhook nodes. Validate cycles/configuration; persist versions and executions; handle branching, approval resume, idempotency, failures and retries. Native workflow works without n8n. Optional n8n webhook and SMTP email on new approval requests; test-email UI, no duplicate email on retry, no sensitive document content by default. Private mode disables outbound integrations unless explicitly enabled.
7. **AI Model Center:** settings for OCR, LLM, embeddings and Document AI providers; supported profiles, model identifiers/versions, health, readiness, selected model and successful/failed fallback per job. Benchmark actual available Tesseract/PaddleOCR profiles, rules vs LayoutLMv3, LLM extraction and semantic retrieval. Display unavailable honestly. No hard-coded successful model status.
8. **Analytics & Audit:** document-type distributions, extracted business data, reviewer corrections, stage latency, model failure rates, workflow performance, accessible event history, CSV exports. Admin/operator/reviewer roles and server-side access enforcement.

## 5. Exceptional original UI/UX

Create a distinctive **document intelligence command center** instead of a generic dashboard template. Premium dark theme with optional light theme: midnight #090D17, graphite #111827, primary electric teal #2DD4BF, violet #8B5CF6 for AI, amber #F59E0B for review, readable neutral text. Use Inter/Geist and local fonts, generous spacing, narrow borders, strong typography, crisp charts, subtle motion, consistent status colors and keyboard-accessible interactions. Brand: abstract folded-page/scan mark, original identity. No copied proprietary interfaces, filler marketing text, excessive glass effects or emoji icons.

Sidebar: Overview, Documents, Batches, AI Review, Workflows, AI Assistant, Model Center, Analytics, Logs, Settings. Add global search/command palette, notifications, model readiness status and responsive collapsible navigation. Design polished loading/empty/error states with actionable messages. Make document evidence editing and workflow canvas excellent, not only the dashboard. Every visible control must work or be explicitly disabled with a reason. Connect all screens to real API data; label synthetic demo records. Use visual regression/screenshot review at desktop and narrow widths when available; fix clipped labels, inconsistent layouts and unreadable contrast.

## 6. Performance, security and scientific evaluation

Use PDF text-first, per-page processing, thumbnail/lazy preview, bounded concurrency, model reuse, hashed cache keyed by provider/version/settings, chunking instead of sending entire huge documents, selective retries, pagination/indexes and request timeouts. Record real stage-level and end-to-end latency. Keep AI inference local by default. Enforce auth, JWT/RBAC, strong password hashing, safe file access, CORS, upload limits, permission-scoped queries, secret management, sanitized logs, outbound webhook allowlists and approval gates. Never expose private files directly.

Build a reproducible evaluation using ground-truth synthetic and optionally legitimately sourced public/consented scans (FR/EN/AR, mixed layouts). Measure OCR CER/WER, classification accuracy/macro-F1/confusion matrix, extraction exact/normalized field match and precision/recall/F1, retrieval Recall@k/MRR, cold/warm latency and success rate. Keep training/test independent. Previous v7 reported 12/12 rule-extraction fields and 4/4 rule classifications on only four synthetic English PDFs: historical baseline, not a target to hard-code or evidence of general accuracy. Display actual measured results, dataset size and model/version/config; separate synthetic from real data. Document limitations, confidence calibration and failures. Include tests covering uploads, JPEG/PNG/TIFF, scanned/mixed PDFs, CV/receipt, missing Ollama/checkpoint, invalid JSON, partial batch failures, review, permissions and approval notifications.

## 7. Launch directly in VS Code; no launch scripts

Create actual runnable entry files and declarative configuration, **not** PowerShell/BAT/Bash startup files or generator scripts. Include `backend/app/main.py`, `frontend/src/main.tsx`, Celery application entry, `compose.yaml`, Dockerfiles, migrations, Python requirements and npm package files. Provide `.vscode/launch.json` and `.vscode/tasks.json` with named configurations for FastAPI debug, Vite frontend, Celery worker where supported, and Compose dev stack; use native executable/module commands. Provide a compound debug launch only if it is actually compatible. `docker compose up --build` from project root should start the core stack once configured; document native Windows prerequisites and exact direct commands for installing dependencies, creating the `.env`, starting Ollama, pulling selected models, migrations, debugging and tests. No custom launch scripts. Do not delete Docker volumes or user data. Add concise troubleshooting for missing models, unreachable Ollama (host vs container addressing), missing Compose config and upload failures. Include `.env.example` without secrets, health/readiness endpoints, a README in French, Mermaid architecture, API contracts, AI methodology, tests and a 5-minute demonstration guide.

## 8. Execution discipline and token budget

Create a concise `AGENTS.md` containing durable repo rules and `PLAN.md` with milestones and verified status. Work in order: (1) scaffold + stack + auth + upload, (2) genuine extraction and review, (3) batches/model center + regression fixes, (4) workflows/search/assistant, (5) UI polish + benchmarks + documentation. Build the vertical slice first; test each milestone; use focused file reads/search/diffs, never repeatedly print full code or scan node_modules, venv, model caches or generated assets. Reuse modules and avoid boilerplate, broad rewrites and dependencies without value. Keep updates short. Take sensible defaults, ask only for a genuine blocking decision. Record key decisions and remaining tasks in PLAN.md so a new Codex session can continue cheaply. Prioritize correctness, speed, modularity, readable documentation and polished UX over speculative features. If any environment capability is missing, keep the relevant integration honest, explain how to verify it locally, and continue independent work.

Acceptance: a fresh workspace contains a well-structured, fully wired application; upload a real sample, process it, inspect evidence, correct/approve, execute a workflow, export, test batch failure isolation and query a supported local model. Verify backend tests, frontend typecheck/build and relevant integration tests; distinguish tests actually run from tests blocked. Do not claim perfection or production readiness without verification. Finish with a brief French summary (max 200 words): implemented, exact VS Code startup instructions, test results, remaining limitations. Begin by creating the project files now; do not stop at a plan.
