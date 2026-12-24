"""Base isolée et fixtures d'API pour les tests de bout en bout."""

import os
import tempfile
from pathlib import Path
from time import sleep

import pytest
from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient

sandbox = tempfile.TemporaryDirectory(prefix="docuflow-test-")
root = Path(sandbox.name)
os.environ.update(
    DATABASE_URL=f"sqlite:///{(root / 'test.sqlite').as_posix()}",
    STORAGE_DIR=str(root / "originals"),
    JWT_SECRET="s" * 48,
    ADMIN_PASSWORD="example-password-testing",
    ADMIN_USERNAME="testadmin",
    QUEUE_MODE="local",
    PRIVATE_MODE="true",
    OLLAMA_URL="http://127.0.0.1:1",
)


@pytest.fixture(scope="session")
def client():
    """Migre une base jetable puis démarre l'API."""
    from app.main import app

    command.upgrade(Config(str(Path(__file__).resolve().parents[1] / "alembic.ini")), "head")
    with TestClient(app) as instance:
        yield instance


@pytest.fixture(scope="session")
def headers(client):
    """Authentifie l'administrateur du scénario."""
    result = client.post("/api/auth/login", data={"username": "testadmin", "password": "example-password-testing"})
    assert result.status_code == 200, result.text
    return {"Authorization": "Bearer " + result.json()["access_token"]}


def wait_document(client, headers, doc_id, wanted=None):
    """Attend la fin d'un traitement local avec borne temporelle."""
    for _ in range(240):
        result = client.get(f"/api/documents/{doc_id}", headers=headers)
        assert result.status_code == 200, result.text
        doc = result.json()
        if doc["status"] not in {"queued", "processing"}:
            if wanted:
                assert doc["status"] == wanted, doc
            return doc
        sleep(0.1)
    pytest.fail("Traitement toujours en cours après 24 secondes")


def upload(client, headers, files, **data):
    """Téléverse une liste de fichiers avec le formulaire réel."""
    result = client.post("/api/batches", headers=headers, files=[("files", item) for item in files], data=data)
    assert result.status_code == 202, result.text
    return result.json()
