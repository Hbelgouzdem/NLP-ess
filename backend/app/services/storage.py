"""Validation des signatures et conservation des originaux privés."""

import hashlib
import io
import re
from pathlib import Path

import pymupdf
from fastapi import UploadFile
from fastapi.concurrency import run_in_threadpool
from PIL import Image, UnidentifiedImageError

from app.core.config import settings
from app.db.models import Document, identifier

MIME = {"JPEG": "image/jpeg", "PNG": "image/png", "TIFF": "image/tiff"}


class InvalidUpload(ValueError):
    """Erreur présentable liée à un fichier refusé."""


def original(doc_id: str) -> Path:
    """Résout uniquement les clés internes, indépendantes des noms transmis."""
    if not re.fullmatch("[a-f0-9]{32}", doc_id):
        raise ValueError("Identifiant de stockage invalide")
    return settings().storage_dir / doc_id


def inspect(data: bytes):
    """Vérifie le format, les limites et le chiffrement avant la mise en file."""
    cfg = settings()
    try:
        if data.startswith(b"%PDF-"):
            with pymupdf.open(stream=data, filetype="pdf") as pdf:
                if pdf.needs_pass or pdf.is_encrypted:
                    raise InvalidUpload("PDF chiffré ou protégé")
                count = len(pdf)
                media = "application/pdf"
        else:
            with Image.open(io.BytesIO(data)) as image:
                media = MIME.get(image.format)
                if not media:
                    raise InvalidUpload("Format accepté : PDF, JPEG, PNG ou TIFF")
                count = getattr(image, "n_frames", 1)
                for index in range(min(count, cfg.max_pages)):
                    image.seek(index)
                    if image.width * image.height > cfg.max_pixels:
                        raise InvalidUpload("Dimensions de page trop élevées")
                    image.load()
    except (pymupdf.FileDataError, UnidentifiedImageError, OSError, RuntimeError, Image.DecompressionBombError) as exc:
        raise InvalidUpload("Fichier illisible ou format non pris en charge") from exc
    if not 1 <= count <= cfg.max_pages:
        raise InvalidUpload(f"Nombre de pages hors limite ({cfg.max_pages})")
    return media


def filename(name: str | None) -> str:
    """Nettoie un nom d'affichage sans l'utiliser pour l'accès disque."""
    return re.sub(r"[\x00-\x1f\x7f]", "", (name or "").replace("\\", "/").split("/")[-1])[:255] or "document"


async def store(file: UploadFile, owner: str, batch: str, mode: str, collection: str, synthetic: bool):
    """Valide puis sauvegarde l'original sous une clé opaque."""
    limit = settings().max_upload_mb * 1024 * 1024
    data = await file.read(limit + 1)
    if not data or len(data) > limit:
        raise InvalidUpload(f"Fichier vide ou supérieur à {settings().max_upload_mb} Mio")
    doc_id, media, digest = await run_in_threadpool(_save_original, data)
    return Document(
        id=doc_id,
        owner_id=owner,
        batch_id=batch,
        name=filename(file.filename),
        mode=mode,
        collection=collection,
        synthetic=synthetic,
        media_type=media,
        size=len(data),
        sha256=digest,
    )


def _save_original(data: bytes) -> tuple[str, str, str]:
    media = inspect(data)
    doc_id = identifier()
    path = original(doc_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    destination = path.open("xb")
    try:
        with destination:
            destination.write(data)
    except OSError:
        path.unlink(missing_ok=True)
        raise
    return doc_id, media, hashlib.sha256(data).hexdigest()
