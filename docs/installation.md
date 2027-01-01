# Installation et vérification

## Avec Docker

1. Installer Docker et activer Compose v2. Copier `.env.example` en `.env`, puis renseigner les secrets à partir du README.
2. Démarrer Ollama et charger les modèles si le mode complet est utilisé. Pour une instance Ollama sur le poste, rendre son port joignable depuis Docker en gardant l'accès privé. Le conteneur utilise `COMPOSE_OLLAMA_URL` et, par défaut, `http://host.docker.internal:11434`.
3. Depuis la racine, exécuter `docker compose up -d --build --wait`. Le service `migrate` applique le schéma à PostgreSQL avant le démarrage de l'API.
4. Ouvrir <http://127.0.0.1:5173> et vérifier <http://127.0.0.1:8000/ready>. Si les ports sont occupés, définir `WEB_PORT` et `API_PORT` dans le terminal avant de lancer Compose.

Utiliser `docker compose stop` pour préserver les volumes. Voir [Azure](azure.md) pour la VM et [qualité](quality.md) pour les services facultatifs.

## Développement natif sous Windows

```powershell
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r backend/requirements-dev.txt
npm.cmd --prefix frontend ci
.\.venv\Scripts\python.exe -m alembic -c backend/alembic.ini upgrade head
```

Lancer `..\.venv\Scripts\python.exe -m uvicorn app.main:app --port 8000` depuis `backend/`, puis `npm.cmd --prefix frontend run dev` dans un second terminal depuis la racine. Le mode natif utilise SQLite et une file locale par défaut. Si nécessaire, régler `TESSERACT_CMD` et `TESSDATA_PREFIX` pour les packs de langues installés.

## Diagnostic

- `docker compose ps` indique les services actifs.
- `docker compose logs --tail 60 api worker` aide à distinguer un problème de connexion et un échec de traitement.
- Le Centre IA depuis les réglages ou la carte des modèles affiche la disponibilité des moteurs.
- Tester avec une facture du dossier `samples/pdf`, puis consulter la preuve, l'historique et un export.
