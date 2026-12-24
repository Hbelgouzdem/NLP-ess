"""Rendu page par page et OCR avec preuves géométriques."""

import io
import shutil
from collections import defaultdict
from functools import lru_cache
from time import perf_counter

import cv2
import numpy as np
import pymupdf
import pytesseract
from PIL import Image, ImageOps

from app.core.config import settings
from app.services.storage import original


class ProcessingError(RuntimeError):
    """Échec explicable du rendu ou du traitement OCR."""


def _normalized(box, width, height):
    return [
        round(max(0.0, min(1.0, value / dimension)), 5) for value, dimension in zip(box, (width, height, width, height))
    ]


def _ocr_image(image, profile):
    gray = cv2.cvtColor(np.array(image), cv2.COLOR_RGB2GRAY)
    if profile == "quality":
        # Estime une légère inclinaison sans retirer les bordures de l'image.
        edges = cv2.Canny(gray, 80, 180)
        lines = cv2.HoughLinesP(edges, 1, np.pi / 180, 70, minLineLength=gray.shape[1] // 6, maxLineGap=15)
        angles = [
            np.degrees(np.arctan2(y2 - y1, x2 - x1))
            for x1, y1, x2, y2 in ([] if lines is None else lines[:, 0])
            if x2 > x1
        ]
        angles = [angle for angle in angles if abs(angle) <= 8]
        if len(angles) >= 3 and abs(np.median(angles)) > 0.4:
            matrix = cv2.getRotationMatrix2D((image.width / 2, image.height / 2), float(np.median(angles)), 1)
            gray = cv2.warpAffine(gray, matrix, image.size, borderValue=255)
            inverse = cv2.invertAffineTransform(matrix)
        else:
            inverse = None
        gray = cv2.fastNlMeansDenoising(gray, h=8)
        gray = cv2.createCLAHE(clipLimit=2, tileGridSize=(8, 8)).apply(gray)
        return gray, inverse
    return gray, None


@lru_cache(maxsize=8)
def tesseract_info(command: str):
    """Sonde la version et les packs réellement utilisables."""
    pytesseract.pytesseract.tesseract_cmd = command or "tesseract"
    if not (shutil.which(pytesseract.pytesseract.tesseract_cmd) or settings().tesseract_cmd):
        return {"ready": False, "languages": [], "reason": "Installer Tesseract ou configurer TESSERACT_CMD"}
    try:
        languages = pytesseract.get_languages()
        return {
            "ready": bool(set(languages) - {"osd"}),
            "version": str(pytesseract.get_tesseract_version()),
            "languages": languages,
        }
    except (OSError, pytesseract.TesseractError):
        return {"ready": False, "languages": [], "reason": "Tesseract ou le dossier tessdata est indisponible"}


def _rotate_box(box, inverse, size, rotated_size, angle):
    x0, y0, x1, y1 = box
    corners = np.array([[[x0, y0], [x1, y0], [x0, y1], [x1, y1]]], dtype=np.float32)
    if inverse is not None:
        corners = cv2.transform(corners, inverse)
    points = corners[0] - np.array(rotated_size) / 2
    theta = np.radians(angle)
    transform = np.array([[np.cos(theta), -np.sin(theta)], [np.sin(theta), np.cos(theta)]])
    points = points @ transform.T + np.array(size) / 2
    return _normalized([*points.min(axis=0), *points.max(axis=0)], *size)


def _recognize(image, languages, profile, angle):
    rotated = image.rotate(angle, expand=True, fillcolor="white") if angle else image
    gray, inverse = _ocr_image(rotated, profile)
    data = pytesseract.image_to_data(
        gray, lang=languages, config="--psm 3", output_type=pytesseract.Output.DICT, timeout=35
    )
    groups = defaultdict(list)
    for index, item in enumerate(data["text"]):
        if item.strip() and float(data["conf"][index]) >= 0:
            groups[tuple(data[key][index] for key in ("block_num", "par_num", "line_num"))].append(index)
    blocks = []
    for indices in groups.values():
        x0 = min(data["left"][i] for i in indices)
        y0 = min(data["top"][i] for i in indices)
        x1 = max(data["left"][i] + data["width"][i] for i in indices)
        y1 = max(data["top"][i] + data["height"][i] for i in indices)
        blocks.append(
            {
                "text": " ".join(data["text"][i] for i in indices),
                "confidence": round(sum(float(data["conf"][i]) for i in indices) / len(indices) / 100, 3),
                "box": _rotate_box((x0, y0, x1, y1), inverse, image.size, rotated.size, angle),
            }
        )
    return blocks


def _quality(blocks):
    return sum(len(block["text"]) * (block["confidence"] or 0) ** 2 for block in blocks)


def tesseract(image, profile=None):
    """Reconnaît les lignes et ramène les boîtes au repère du document."""
    cfg = settings()
    info = tesseract_info(cfg.tesseract_cmd)
    wanted = cfg.ocr_languages.split("+")
    active = [language for language in wanted if language in info["languages"]]
    if not active:
        raise ProcessingError("OCR indisponible : installer Tesseract et les packs fra, eng ou ara")
    angle = 0
    if "osd" in info["languages"]:
        try:
            rotation = pytesseract.image_to_osd(image, output_type=pytesseract.Output.DICT, timeout=8)
            if rotation["orientation_conf"] >= 5:
                angle = -rotation["rotate"]
        except (pytesseract.TesseractError, RuntimeError):
            pass
    selected = profile or cfg.ocr_profile
    blocks = _recognize(image, "+".join(active), selected, angle)
    if selected == "quality" and (not blocks or _quality(blocks) < max(20, sum(len(b["text"]) for b in blocks) * 0.5)):
        blocks = max(
            [
                blocks,
                *(
                    _recognize(image, "+".join(active), selected, turn)
                    for turn in (0, 90, 180, 270)
                    if (turn - angle) % 360
                ),
            ],
            key=_quality,
        )
    return blocks, {
        "provider": "tesseract",
        "version": info["version"],
        "profile": selected,
        "languages": active,
        "missing_languages": sorted(set(wanted) - set(active)),
    }


def _pdf_image(page, maximum):
    scale = min(maximum / max(page.rect.width, page.rect.height), 4)
    pixmap = page.get_pixmap(matrix=pymupdf.Matrix(scale, scale), alpha=False)
    return Image.frombytes("RGB", (pixmap.width, pixmap.height), pixmap.samples)


def _pdf_text(page):
    blocks = []
    for x0, y0, x1, y1, value, _, block_type in page.get_text("blocks", sort=True):
        if block_type == 0 and value.strip():
            rect = pymupdf.Rect(x0, y0, x1, y1) * page.rotation_matrix
            blocks.append(
                {
                    "text": value.strip(),
                    "box": _normalized(rect, page.rect.width, page.rect.height),
                    "confidence": None,
                    "source": "pdf-text",
                }
            )
    return blocks


def _image_regions(page):
    area = page.rect.get_area()
    return [
        pymupdf.Rect(item["bbox"]) * page.rotation_matrix
        for item in page.get_image_info()
        if pymupdf.Rect(item["bbox"]).get_area() >= area * 0.02
    ]


def _image_frame(source, index, maximum):
    source.seek(index)
    frame = ImageOps.exif_transpose(source).convert("RGB")
    frame.thumbnail((maximum, maximum), Image.Resampling.LANCZOS)
    return frame


def page_image(doc, number, maximum=2000):
    """Retourne le rendu d'une page numérotée à partir de 1."""
    if number < 1:
        raise IndexError(number)
    with original(doc.id).open("rb") as source:
        if doc.media_type == "application/pdf":
            with pymupdf.open(stream=source.read(), filetype="pdf") as pdf:
                return _pdf_image(pdf[number - 1], maximum)
        with Image.open(source) as image:
            try:
                return _image_frame(image, number - 1, maximum)
            except EOFError as exc:
                raise IndexError(number) from exc


def render_page(doc, number, maximum):
    """Encode la page à la demande pour une prévisualisation autorisée."""
    output = io.BytesIO()
    page_image(doc, number, maximum).save(output, "JPEG", quality=85)
    return output.getvalue()


def _recognize_page(image):
    if settings().ocr_provider == "paddle":
        from app.ai.providers import paddle_ocr

        try:
            return paddle_ocr(image)
        except Exception as exc:
            blocks, meta = tesseract(image)
            return blocks, meta | {"fallback": type(exc).__name__, "requested": "paddle"}
    return tesseract(image)


def _page(number, start, blocks, meta, errors=None):
    return {
        "number": number,
        "text": "\n".join(block["text"] for block in blocks),
        "blocks": blocks,
        "duration_ms": round((perf_counter() - start) * 1000),
        "ocr": meta,
        "errors": errors or [],
    }


def read_pages(doc):
    """Extrait le texte de toutes les pages et conserve les erreurs partielles."""
    output = []
    path = original(doc.id)
    if doc.media_type == "application/pdf":
        with pymupdf.open(path) as pdf:
            for number, page in enumerate(pdf, 1):
                start = perf_counter()
                embedded = _pdf_text(page)
                regions = _image_regions(page)
                enough = sum(sum(c.isalnum() for c in b["text"]) for b in embedded) >= 32
                if enough and not regions:
                    output.append(
                        _page(number, start, embedded, {"provider": "pdf-text", "version": pymupdf.VersionBind})
                    )
                    continue
                try:
                    ocr, meta = _recognize_page(_pdf_image(page, 2600))
                    # Écarte les lignes OCR qui recouvrent du texte natif.
                    for line in ocr:
                        rect = pymupdf.Rect(line["box"])
                        if embedded and any(
                            (rect & pymupdf.Rect(item["box"])).get_area() >= 0.55 * rect.get_area() for item in embedded
                        ):
                            continue
                        embedded.append(line | {"source": meta["provider"]})
                    embedded.sort(key=lambda item: (round(item["box"][1], 2), item["box"][0]))
                    output.append(_page(number, start, embedded, meta))
                except (ProcessingError, RuntimeError, pytesseract.TesseractError) as exc:
                    reason = str(exc) if isinstance(exc, ProcessingError) else "Échec OCR ou délai dépassé"
                    output.append(
                        _page(
                            number, start, embedded, {"provider": "pdf-text" if embedded else "unavailable"}, [reason]
                        )
                    )
    else:
        with Image.open(path) as image:
            for index in range(getattr(image, "n_frames", 1)):
                start = perf_counter()
                try:
                    blocks, meta = _recognize_page(_image_frame(image, index, 2600))
                    output.append(_page(index + 1, start, [b | {"source": meta["provider"]} for b in blocks], meta))
                except (ProcessingError, RuntimeError, pytesseract.TesseractError) as exc:
                    reason = str(exc) if isinstance(exc, ProcessingError) else "Échec OCR ou délai dépassé"
                    output.append(_page(index + 1, start, [], {"provider": "unavailable"}, [reason]))
    return output
