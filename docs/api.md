# Contrat HTTP

Swagger interactif sur `/docs`, contrat OpenAPI sur `/openapi.json`. Toutes les routes ci-dessous utilisent le préfixe `/api`. Après connexion, joindre `Authorization: Bearer <jeton>`.

| Routes | Usage |
|---|---|
| `POST /auth/login`, `GET /auth/me` | Identifiants en formulaire et jeton JWT, identité |
| `GET/POST /auth/users` | Gestion administrateur des comptes |
| `POST /batches`, `GET /batches` | Multipart `files`, `mode`, `collection`, `synthetic`, suivi du lot |
| `GET /documents`, `GET /documents/{id}` | Résumés paginés et détail avec pages, preuves, champs et flags |
| `GET /documents/{id}/original`, `GET /documents/{id}/pages/{n}/preview` | Original privé et rendu JPEG, `thumbnail=true` disponible |
| `POST /documents/{id}/jobs/{retry\|cancel}` | Relance d'un échec ou annulation d'un job en attente |
| `POST /documents/{id}/review`, `GET /documents/{id}/history` | Correction ou décision, historique |
| `GET /documents/{id}/export/{json\|csv\|pdf}` | Export privé des résultats |
| `PUT/DELETE /documents/{id}/share/{user_id}` | Accorder ou révoquer un partage |
| `POST /search`, `POST /ask` | JSON `query`, `document_id`, `collection`, `semantic`, `limit` |
| `GET/POST /workflows`, `PUT /workflows/{id}` | Graphes versionnés |
| `POST /workflows/{id}/run/{doc}`, `GET /workflows/runs` | Démarrage et suivi |
| `POST /workflows/runs/{id}/retry`, `GET /workflows/runs/{id}/artifacts/{name}` | Reprise et artefact |
| `GET /models`, `PUT /models/settings`, `POST /models/probe/{llm\|embedding}` | Sondes et réglages locaux |
| `GET /analytics`, `GET /audit`, `GET /audit.csv` | Métriques et audit |
| `POST /settings/test-email` | Vérifier le relais au destinataire administrateur configuré |
| `GET /lab` | Rapports d'évaluation et de qualité, réservé à l'administrateur |

L'état `review` indique une pièce à réviser. Les erreurs d'accès à une ressource répondent 404 pour limiter la divulgation. Les erreurs de validation répondent 422 et les conflits d'état ou de version 409. Les preuves portent `page`, `box=[x0,y0,x1,y1]` dans `[0,1]`, `excerpt`, fournisseur et confiance OCR éventuelle.
