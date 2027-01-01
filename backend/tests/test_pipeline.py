"""Régressions de traitement, revue, permissions et fournisseurs dégradés."""

from datetime import date
from io import BytesIO

import pymupdf
import pytest
from conftest import upload, wait_document
from PIL import Image, ImageDraw, ImageFont

from app.ai import ollama, providers, rules
from app.ai.ocr import tesseract_info
from app.core.config import settings
from app.evaluation.samples import load_corpus, render


@pytest.fixture
def invoice():
    """Retourne un PDF synthétique natif et non modifié."""
    return render(next(row for row in load_corpus() if row["id"] == "invoice-en-2"))


def test_batch_review_workflow_and_search(client, headers, invoice):
    batch = upload(
        client,
        headers,
        [("invoice.pdf", invoice, "application/pdf"), ("broken.png", b"invalid", "image/png")],
        mode="full",
        collection="integration",
        synthetic="true",
    )
    assert len(batch["errors"]) == len(batch["documents"]) == 1
    doc = wait_document(client, headers, batch["documents"][0]["id"], "review")
    key = doc["id"]
    assert doc["kind"] == "invoice" and doc["fields"]["total"] == "55.50"
    assert doc["evidence"]["total"]["references"][0]["page"] == 1
    assert doc["providers"]["extraction"]["status"] == "offline"
    assert client.get(f"/api/documents/{key}/pages/1/preview", headers=headers).content.startswith(b"\xff\xd8")
    flow = client.post(
        "/api/workflows",
        headers=headers,
        json={
            "name": "Revue et export",
            "graph": {
                "nodes": [
                    {"id": "start", "type": "trigger"},
                    {"id": "wait", "type": "review"},
                    {"id": "file", "type": "export", "format": "csv"},
                ],
                "edges": [
                    {"source": "start", "target": "wait"},
                    {"source": "wait", "target": "file", "branch": "approved"},
                ],
            },
        },
    )
    assert flow.status_code == 201, flow.text
    url = f"/api/workflows/{flow.json()['id']}/run/{key}"
    run = client.post(url, headers=headers).json()
    assert run["status"] == "waiting"
    corrections = doc["fields"] | {"customer": "Corrected customer"}
    updated = client.post(
        f"/api/documents/{key}/review", headers=headers, json={"action": "approve", "fields": corrections}
    ).json()
    assert updated["status"] == "approved" and updated["fields"]["customer"] == "Corrected customer"
    run = client.post(url, headers=headers).json()
    assert run["status"] == "completed" and "artifact" in run["steps"]["file"]
    artifact = client.get(
        f"/api/workflows/runs/{run['id']}/artifacts/{run['steps']['file']['artifact']}", headers=headers
    )
    assert artifact.status_code == 200 and b"Corrected customer" in artifact.content
    exported = client.get(f"/api/documents/{key}/export/json", headers=headers)
    assert exported.json()["synthetic"] is True
    pdf_export = client.get(f"/api/documents/{key}/export/pdf", headers=headers)
    assert pdf_export.headers["content-type"] == "application/pdf"
    with pymupdf.open(stream=pdf_export.content, filetype="pdf") as report:
        assert "55.50" in report[0].get_text()
    result = client.post(
        "/api/search", headers=headers, json={"query": "DFREF-112Z", "collection": "integration", "semantic": False}
    )
    assert result.json()["hits"][0]["document_id"] == key
    answer = client.post(
        "/api/ask", headers=headers, json={"query": "DFREF-112Z", "document_id": key, "semantic": False}
    ).json()
    assert answer["status"] == "excerpts" and answer["citations"]
    history = client.get(f"/api/documents/{key}/history", headers=headers).json()
    assert any(row["event"] == "review.fields_changed" for row in history)
    assert client.get("/api/analytics", headers=headers).json()["corrections"] >= 1


def test_permissions_and_exact_duplicate(client, headers, invoice):
    batch = upload(
        client, headers, [("first.pdf", invoice, "application/pdf"), ("copy.pdf", invoice, "application/pdf")]
    )
    docs = [wait_document(client, headers, item["id"], "review") for item in batch["documents"]]
    assert any(flag["code"] == "duplicate_hash" for doc in docs for flag in doc["flags"])
    created = client.post(
        "/api/auth/users",
        headers=headers,
        json={"username": "reviewer1", "password": "example-reviewer", "role": "reviewer"},
    )
    assert created.status_code == 201, created.text
    login = client.post("/api/auth/login", data={"username": "reviewer1", "password": "example-reviewer"}).json()
    reviewer = {"Authorization": "Bearer " + login["access_token"]}
    key = docs[0]["id"]
    assert client.get(f"/api/documents/{key}/original", headers=reviewer).status_code == 404
    assert (
        client.post("/api/search", headers=reviewer, json={"query": "Invoice", "semantic": False}).json()["hits"] == []
    )
    assert client.put(f"/api/documents/{key}/share/{created.json()['id']}", headers=headers).status_code == 200
    assert client.get(f"/api/documents/{key}/original", headers=reviewer).content == invoice
    assert client.get(f"/api/documents/{docs[1]['id']}", headers=reviewer).status_code == 404


def test_rules_and_missing_model():
    assert rules.classify("Cashier: 4\nPayment: CASH\nTotal: 45.00 MAD") == "receipt"
    assert rules.classify("Name: Ada\nEducation: EMSI\nSkills: Python") == "cv"
    assert rules.classify("Opaque fragment") == "unknown"
    assert rules.money("١٬٢٣٤٫٥٠ MAD").as_tuple().exponent == -2
    assert rules.parse_date("١٢/٠٥/٢٠٢٦") == date(2026, 5, 12)
    assert not providers.layout_info()["ready"]


def test_invalid_model_json_falls_back(monkeypatch):
    monkeypatch.setattr(
        ollama, "catalog", lambda: {"reachable": True, "models": {ollama.model_tag(settings().llm_model): "digest"}}
    )

    def invalid(*_):
        raise ValueError("invalid JSON")

    monkeypatch.setattr(ollama, "generate", invalid)
    value, state = ollama.extract_with_model("invoice", [{"number": 1, "text": "Invoice # T1"}])
    assert value is None and state["status"] == "invalid_output" and state["attempts"] == 2


def test_encrypted_corrupt_and_signature(client, headers, invoice):
    with pymupdf.open(stream=invoice) as doc:
        encrypted = doc.tobytes(encryption=pymupdf.PDF_ENCRYPT_AES_256, user_pw="reader", owner_pw="owner")
    row = upload(
        client,
        headers,
        [
            ("sealed.pdf", encrypted, "application/pdf"),
            ("broken.pdf", b"%PDF-invalid", "application/pdf"),
            ("wrong-extension.txt", invoice, "text/plain"),
        ],
    )
    assert len(row["errors"]) == 2 and len(row["documents"]) == 1


@pytest.mark.parametrize("format", ["JPEG", "PNG", "TIFF"])
def test_actual_image_ocr(client, headers, format):
    if "eng" not in tesseract_info(settings().tesseract_cmd)["languages"]:
        pytest.skip("Tesseract eng requis")
    picture = Image.new("RGB", (1300, 850), "white")
    canvas = ImageDraw.Draw(picture)
    font = ImageFont.load_default(size=44)
    canvas.multiline_text(
        (70, 100),
        "Invoice number: OCR-22\nSupplier: Juniper Studio\nDate: 2026-05-10\nTotal: 52.00 USD",
        font=font,
        fill="black",
        spacing=36,
    )
    buffer = BytesIO()
    extra = {"save_all": True, "append_images": [picture.copy()]} if format == "TIFF" else {}
    picture.save(buffer, format, **extra)
    row = upload(client, headers, [(f"image.{format.lower()}", buffer.getvalue(), "application/octet-stream")])
    doc = wait_document(client, headers, row["documents"][0]["id"], "review")
    assert len(doc["pages"]) == (2 if format == "TIFF" else 1)
    assert doc["fields"]["total"] == "52.00" and doc["pages"][0]["blocks"][0]["source"] == "tesseract"


def test_mixed_pdf(client, headers, invoice):
    if "eng" not in tesseract_info(settings().tesseract_cmd)["languages"]:
        pytest.skip("Tesseract eng requis")
    row = next(row for row in load_corpus() if row["id"] == "receipt-en-2")
    with pymupdf.open(stream=invoice) as mixed, pymupdf.open(stream=render(row, True)) as scan:
        mixed.insert_pdf(scan)
        payload = mixed.tobytes()
    batch = upload(client, headers, [("mixed.pdf", payload, "application/pdf")])
    doc = wait_document(client, headers, batch["documents"][0]["id"], "review")
    assert [page["ocr"]["provider"] for page in doc["pages"]] == ["pdf-text", "tesseract"]
    assert "Cash" in doc["pages"][1]["text"]
