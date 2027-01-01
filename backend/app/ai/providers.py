"""Intégrations facultatives avec PaddleOCR et LayoutLMv3 locaux."""

import hashlib
import json
from functools import lru_cache
from importlib.metadata import PackageNotFoundError, version
from pathlib import Path
from threading import RLock

import cv2
import numpy as np

from app.core.config import settings
from app.schemas.contracts import SCHEMAS

_lock = RLock()


def package_version(name):
    """Retourne la version installée lorsqu'elle existe."""
    try:
        return version(name)
    except PackageNotFoundError:
        return None


def paddle_info():
    """Vérifie les paquets et chemins configurés pour un profil Paddle."""
    cfg = settings()
    paths = _paddle_paths(cfg.ocr_profile)
    ready = bool(
        package_version("paddlepaddle")
        and package_version("paddleocr")
        and all(_paddle_model_present(path) for path in paths)
    )
    return {
        "ready": ready,
        "version": package_version("paddleocr"),
        "profile": cfg.ocr_profile,
        "language": cfg.paddle_language,
        "profiles": ["speed", "quality"],
        "reason": None if ready else "Installer PaddleOCR et configurer les répertoires de modèles locaux",
    }


def _paddle_paths(profile):
    cfg = settings()
    return getattr(cfg, f"paddle_{profile}_det_dir"), getattr(cfg, f"paddle_{profile}_rec_dir")


def _paddle_model_present(path):
    """Vérifie la présence du graphe et des poids d’inférence."""
    if not path:
        return False
    folder = Path(path)
    return (folder / "inference.pdiparams").is_file() and any(
        (folder / name).is_file() for name in ("inference.json", "inference.pdmodel")
    )


@lru_cache(maxsize=2)
def _paddle(profile, language, det, rec):
    import yaml
    from paddleocr import PaddleOCR

    def model_name(directory):
        config = Path(directory) / "inference.yml"
        if config.is_file():
            return yaml.safe_load(config.read_text(encoding="utf-8")).get("Global", {}).get("model_name")
        return None

    return PaddleOCR(
        device="cpu",
        lang=language,
        text_detection_model_dir=det,
        text_recognition_model_dir=rec,
        text_detection_model_name=model_name(det),
        text_recognition_model_name=model_name(rec),
        use_doc_orientation_classify=False,
        use_doc_unwarping=False,
        use_textline_orientation=False,
        enable_mkldnn=False,
        text_det_limit_side_len=960 if profile == "speed" else 1536,
    )


def paddle_ocr(image, profile=None):
    """Retourne les lignes et coordonnées produites par le modèle Paddle configuré."""
    cfg = settings()
    profile = profile or cfg.ocr_profile
    det, rec = _paddle_paths(profile)
    if not all(_paddle_model_present(path) for path in (det, rec)):
        raise RuntimeError("Modèles Paddle locaux absents")
    img = cv2.cvtColor(np.asarray(image), cv2.COLOR_RGB2BGR)
    with _lock:
        model = _paddle(profile, cfg.paddle_language, det, rec)
        results = list(model.predict(img))
    blocks = []
    for result in results:
        for text, score, box in zip(result["rec_texts"], result["rec_scores"], result["rec_boxes"]):
            blocks.append(
                {
                    "text": text,
                    "confidence": float(score),
                    "box": [
                        round(max(0.0, min(1.0, float(v) / d)), 5) for v, d in zip(box, (image.width, image.height) * 2)
                    ],
                }
            )
    return blocks, {
        "provider": "paddle",
        "version": package_version("paddleocr"),
        "profile": profile,
        "language": cfg.paddle_language,
    }


def layout_info():
    """Contrôle architecture, poids locaux et correspondance complète des classes."""
    cfg = settings()
    try:
        if not cfg.layout_checkpoint or not package_version("transformers") or not package_version("torch"):
            raise ValueError
        path = Path(cfg.layout_checkpoint)
        raw = (path / "config.json").read_bytes()
        config = json.loads(raw)
        labels = json.loads(cfg.layout_labels) if cfg.layout_labels else config["id2label"]
        weights = path / "model.safetensors"
        indices = {str(i) for i in range(len(config["id2label"]))}
        if (
            "LayoutLMv3ForSequenceClassification" not in config.get("architectures", [])
            or not weights.is_file()
            or not indices
            or set(labels) != indices
            or not set(labels.values()) <= set(SCHEMAS)
            or not (path / "preprocessor_config.json").exists()
        ):
            raise ValueError
        fingerprint = hashlib.sha256(raw + str(weights.stat().st_mtime_ns).encode()).hexdigest()[:12]
        return {"ready": True, "model": path.name, "version": fingerprint, "labels": labels}
    except (ValueError, OSError, TypeError, KeyError):
        return {
            "ready": False,
            "reason": "Checkpoint de classification LayoutLMv3 local, poids et labels compatibles requis",
        }


@lru_cache(maxsize=1)
def _layout(path, fingerprint):
    from transformers import AutoProcessor, LayoutLMv3ForSequenceClassification

    processor = AutoProcessor.from_pretrained(path, apply_ocr=False, local_files_only=True)
    model = LayoutLMv3ForSequenceClassification.from_pretrained(path, local_files_only=True).eval()
    return processor, model


def layout_classify(doc, pages, info):
    """Effectue l'inférence avec l'image, les mots et leurs boîtes OCR."""
    import torch

    from app.ai.ocr import page_image

    page = next((item for item in pages if item["blocks"]), None)
    if page is None:
        raise ValueError("Aucune page exploitable")
    image = page_image(doc, page["number"], 1000)
    words, boxes = [], []
    for block in page["blocks"]:
        for word in block["text"].split():
            words.append(word)
            boxes.append([round(value * 1000) for value in block["box"]])
    with _lock, torch.inference_mode():
        processor, model = _layout(settings().layout_checkpoint, info["version"])
        batch = processor(image, words, boxes=boxes, truncation=True, max_length=512, return_tensors="pt")
        result = model(**batch)
    return info["labels"][str(int(result.logits.argmax(-1).item()))]
