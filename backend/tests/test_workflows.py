"""Validation du graphe, notifications idempotentes et contrôle privé."""

import ssl
from unittest.mock import MagicMock

import pytest
from pydantic import ValidationError

from app.db.models import Document
from app.db.session import factory
from app.workflows import engine
from app.workflows.graph import Graph
from app.workflows.integrations import check_url, once


def test_cycle_and_invalid_webhook():
    with pytest.raises(ValidationError, match="cycle"):
        Graph.model_validate(
            {
                "nodes": [{"id": "s", "type": "trigger"}, {"id": "r", "type": "review"}],
                "edges": [{"source": "s", "target": "r"}, {"source": "r", "target": "r"}],
            }
        )
    with pytest.raises(ValueError, match="HTTPS"):
        check_url("http://127.0.0.1/admin", resolve=False)


def test_notification_deduplication(client, headers, monkeypatch):
    calls = []
    config = engine.settings().model_copy(update={"private_mode": False, "review_email": "review@example.invalid"})
    monkeypatch.setattr(engine, "settings", lambda: config)
    monkeypatch.setattr(engine, "send_email", lambda *args: calls.append(args))
    owner = client.get("/api/auth/me", headers=headers).json()["id"]
    with factory()() as db:
        from app.db.models import Batch

        batch = Batch(owner_id=owner)
        db.add(batch)
        db.flush()
        doc = Document(
            owner_id=owner,
            batch_id=batch.id,
            name="synthetic",
            size=10,
            sha256="a" * 64,
            media_type="application/pdf",
            mode="quick",
            status="review",
        )
        db.add(doc)
        db.commit()
        engine.notify_review(db, doc)
        engine.notify_review(db, doc)
    assert len(calls) == 1 and "synthetic" not in calls[0][2]


def test_uncertain_delivery_is_never_repeated(client):
    calls = []

    def bad():
        calls.append(1)
        raise OSError

    with factory()() as db:
        with pytest.raises(OSError):
            once(db, "test-uncertain", bad)
        with pytest.raises(RuntimeError):
            once(db, "test-uncertain", bad)
    assert calls == [1]


def test_smtp_requires_verified_tls_for_credentials(monkeypatch):
    """Vérifie le transport et l'ordre TLS puis authentification, sans envoi réseau."""
    from app.workflows import integrations

    cfg = integrations.settings().model_copy(
        update={
            "private_mode": False,
            "smtp_host": "mail.example.invalid",
            "smtp_from": "docuflow@example.invalid",
            "smtp_username": "test",
            "smtp_starttls": False,
        }
    )
    monkeypatch.setattr(integrations, "settings", lambda: cfg)
    transport = MagicMock()
    monkeypatch.setattr(integrations.smtplib, "SMTP", transport)
    with pytest.raises(ValueError, match="STARTTLS"):
        integrations.send_email("review@example.invalid", "Revue", "Exemple")
    transport.assert_not_called()
    cfg.smtp_starttls = True
    integrations.send_email("review@example.invalid", "Revue", "Exemple")
    connection = transport.return_value.__enter__.return_value
    context = connection.starttls.call_args.kwargs["context"]
    assert context.verify_mode == ssl.CERT_REQUIRED and context.check_hostname
    assert [call[0] for call in connection.method_calls] == ["starttls", "login", "send_message"]
