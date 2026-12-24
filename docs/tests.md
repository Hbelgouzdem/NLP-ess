# Tests et vérification

Depuis la racine, utiliser `npm.cmd --prefix frontend run typecheck`, `npm.cmd --prefix frontend run build` et `npm.cmd --prefix frontend test`. Dans `backend`, lancer `..\.venv\Scripts\python.exe -m pytest -q`.

Les tests API utilisent une base SQLite migrée et temporaire. Ils couvrent notamment une facture réelle, une erreur isolée dans un lot, les preuves, la revue, l'export, l'exécution conditionnelle, le cloisonnement, le chiffrement et les dégradations. Les cas OCR marquent un skip sans le pack anglais. Les tests de SMTP capturent les appels localement. Pour vérifier le relais réel, utiliser l'action dédiée après avoir réglé le destinataire dans `.env`.

Le scénario navigateur Playwright requiert la pile démarrée et le Chromium de Playwright ou Edge. Vérifier le bureau et le format étroit. Les rapports et captures à usage local restent exclus du contrôle de version.
