"""Classification et extraction déterministes FR, EN et AR."""

import re
import unicodedata
from datetime import date, datetime
from decimal import Decimal, InvalidOperation

from app.schemas.contracts import SCHEMAS

TABLE = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹٫٬", "01234567890123456789.,")
DATE = r"(?:\d{4}[-/]\d{1,2}[-/]\d{1,2}|\d{1,2}[-/.]\d{1,2}[-/.]\d{4})"
NUMBER = r"[-+]?\d+(?:[.,\u00a0 ]\d+)*"
RULE_VERSION = "1.0"

LABELS = {
    "supplier": r"supplier|vendor|fournisseur|vendeur|المورد",
    "customer": r"customer|client|bill to|العميل",
    "merchant": r"merchant|magasin|commerce|المتجر",
    "date": r"date(?: de facture| d'achat)?|invoice date|purchase date|التاريخ",
    "due_date": r"due date|échéance|date d'échéance|تاريخ الاستحقاق",
    "invoice_number": r"(?:invoice|facture)\s*(?:n[°ºo.]|number|numéro|#)|رقم الفاتورة",
    "subtotal": r"sub[ -]?total|sous[ -]?total|total ht|المجموع الفرعي",
    "tax": r"tax(?: amount)?|tva|الضريبة",
    "total": r"total(?: ttc| due| amount)?|amount due|montant total|الإجمالي",
    "payment_method": r"payment(?: method)?|mode de paiement|paiement|طريقة الدفع",
    "time": r"time|heure|الوقت",
    "parties": r"parties|الأطراف",
    "start_date": r"start date|effective date|date de début|تاريخ البدء",
    "end_date": r"end date|date de fin|تاريخ الانتهاء",
    "renewal": r"renewal|renouvellement|التجديد",
    "obligations": r"obligations|duties|الالتزامات",
    "name": r"name|nom(?: complet)?|الاسم",
    "phone": r"phone|téléphone|tel|الهاتف",
    "education": r"education|formation|études|التعليم",
    "skills": r"skills|compétences|المهارات",
    "experience": r"experience|expérience|الخبرة",
    "requester": r"requester|applicant|demandeur|طالب",
    "reference": r"reference|référence|réf\.?|المرجع",
    "service": r"service|department|الخدمة",
}

SIGNALS = {
    "invoice": [
        (r"\b(?:invoice|facture)\b|فاتورة", 4),
        (r"\b(?:supplier|fournisseur|bill to|due date|total ht)\b|المورد", 1),
    ],
    "receipt": [
        (r"\b(?:receipt|reçu|ticket de caisse|cash sale|point of sale|pos transaction)\b|إيصال", 4),
        (
            r"\b(?:change due|cashier|card ending|caisse|rendu monnaie|merchant|terminal|merci de votre visite)\b|المتجر|أمين الصندوق",
            3,
        ),
        (r"\b(?:payment|paiement|tendered)\b|طريقة الدفع", 2),
    ],
    "contract": [
        (r"\b(?:contract|contrat|agreement|convention)\b|عقد", 4),
        (r"\b(?:obligations|parties|renouvellement|renewal|clause)\b|الأطراف", 2),
    ],
    "cv": [
        (r"\b(?:curriculum vitae|résumé|cv)\b|السيرة الذاتية", 5),
        (r"\b(?:education|skills|experience|formation|compétences|expérience)\b|المهارات|التعليم", 3),
    ],
    "form": [
        (r"\b(?:application form|formulaire|registration form|demande de)\b|استمارة", 4),
        (r"\b(?:requester|demandeur|applicant)\b|طالب", 3),
    ],
    "administrative": [
        (
            r"\b(?:attestation|certificate|certificat|avis administratif|administrative notice|notification officielle)\b|شهادة|إشعار",
            4,
        )
    ],
}


def classify(text: str):
    """Retourne la classe soutenue par les indices, ou unknown."""
    scores = {
        kind: sum(weight for pattern, weight in signals if re.search(pattern, text, re.I))
        for kind, signals in SIGNALS.items()
    }
    best = max(scores, key=scores.get)
    return best if scores[best] >= 3 else "unknown"


def money(value: str):
    """Lit une valeur décimale FR/EN/AR sans supposer de devise."""
    match = re.search(NUMBER, value.translate(TABLE))
    if match is None:
        return None
    text = re.sub(r"\s", "", match.group())
    places = [text.rfind(","), text.rfind(".")]
    index = max(places)
    if index >= 0:
        tail = text[index + 1 :]
        both = min(places) >= 0
        if len(tail) == 3 and not both:
            text = text.replace(",", "").replace(".", "")
        else:
            text = text[:index].replace(",", "").replace(".", "") + "." + tail
    try:
        return Decimal(text)
    except InvalidOperation:
        return None


def parse_date(value: str):
    """Accepte les formes ISO et jour/mois/année avec chiffres latins ou arabes."""
    match = re.search(DATE, value.translate(TABLE))
    if not match:
        return None
    text = re.sub(r"[/.]", "-", match.group())
    for fmt in ("%Y-%m-%d", "%d-%m-%Y"):
        try:
            return datetime.strptime(text, fmt).date()
        except ValueError:
            pass
    return None


def _label(text, key):
    return re.search(rf"^\s*(?:{LABELS[key]})\s*(?::|=|#|[–—]|\s)\s*([^\n]+)", text, re.I | re.M)


def _list(value):
    return [item.strip() for item in re.split(r"[;,،|]", value) if item.strip()] or None


def _items(text):
    rows = []
    for line in text.splitlines():
        columns = line.strip(" |").split("|")
        parts = [part.strip() for column in columns for part in re.split(r"\t+", column.strip())]
        if len(parts) in (2, 4) and re.fullmatch(NUMBER, parts[-1].translate(TABLE)):
            quantity, unit = (money(parts[1]), money(parts[2])) if len(parts) == 4 else (None, None)
            rows.append({"description": parts[0], "quantity": quantity, "unit_price": unit, "amount": money(parts[-1])})
    return rows or None


def extract(kind: str, text: str):
    """Extrait des valeurs justifiables et des signaux sur les entrées invalides."""
    fields, warnings = {}, []
    for key in SCHEMAS[kind].model_fields:
        if key not in LABELS or not (match := _label(text, key)):
            continue
        value = match[1].strip()
        if key in {"total", "subtotal", "tax"}:
            fields[key] = money(value)
        elif key == "date" or key.endswith("_date"):
            fields[key] = parse_date(value)
            if fields[key] is None:
                warnings.append(
                    {"code": "invalid_date", "field": key, "detail": "Date présente mais invalide ou ambiguë"}
                )
        elif key == "time":
            parsed = re.search(r"\b(?:[01]?\d|2[0-3]):[0-5]\d(?::[0-5]\d)?\b", value.translate(TABLE))
            if parsed:
                fields[key] = parsed.group().zfill(5)
        elif key in {"parties", "obligations", "skills", "experience", "education"}:
            fields[key] = _list(value)
        else:
            fields[key] = value
    if kind in {"invoice", "receipt"}:
        tokens = set(re.findall(r"\b(MAD|EUR|USD|DH|DHS)\b|([€])|(?:US\$)", text, re.I))
        currencies = {
            "EUR" if symbol else {"DH": "MAD", "DHS": "MAD", "": "USD"}.get(code.upper(), code.upper())
            for code, symbol in tokens
        }
        fields["currency"] = currencies.pop() if len(currencies) == 1 else None
        fields["items"] = _items(text)
        if kind == "invoice" and fields.get("invoice_number"):
            fields["invoice_number"] = re.sub(r"^\s*[:#]\s*", "", fields["invoice_number"])
    if kind == "cv":
        email = re.search(r"\b[\w.+-]+@[\w.-]+\.[a-zA-Z]{2,}\b", text)
        fields["email"] = email.group() if email else None
        if fields.get("phone") is None:
            phone = re.search(r"(?<!\d)\+\d[\d .()\-]{7,17}\d", text)
            fields["phone"] = phone.group() if phone else None
    if kind in {"unknown", "administrative"}:
        fields["labels"] = {
            key.strip(): value.strip() for key, value in re.findall(r"^([^:\n]{2,40}):\s*([^\n]{1,220})$", text, re.M)
        } or None
    return SCHEMAS[kind].model_validate(fields).model_dump(mode="json"), warnings


def normalized(value):
    """Canonise les preuves et les textes utilisés pour la comparaison."""
    return " ".join(
        "".join(
            c
            for c in unicodedata.normalize("NFKD", str(value).translate(TABLE).casefold())
            if not unicodedata.combining(c)
        ).split()
    )


def _supports(key, value, line):
    canonical = normalized(line)
    if key in {"subtotal", "tax", "total", "amount", "unit_price", "quantity"}:
        return any(money(item) == Decimal(str(value)) for item in re.findall(NUMBER, line.translate(TABLE)))
    if key == "date" or key.endswith("_date"):
        return any(
            parse_date(item) == date.fromisoformat(str(value)) for item in re.findall(DATE, line.translate(TABLE))
        )
    if key == "currency":
        aliases = {"MAD": r"\b(?:mad|dh|dhs)\b", "EUR": r"\beur\b|€", "USD": r"\busd\b|us\$"}
        return bool(re.search(aliases[value], canonical))
    if key == "time":
        return str(value)[:5] in canonical
    return re.search(rf"(?<!\w){re.escape(normalized(value))}(?!\w)", canonical) is not None


def _values(key, value):
    if isinstance(value, dict):
        return [part for child, entry in value.items() for part in _values(child, entry)]
    if isinstance(value, list):
        return [part for entry in value for part in _values(key, entry)]
    return [(key, value)] if value is not None and value != "" else []


def evidence(fields, pages):
    """Lie les valeurs aux pages et régions, en privilégiant les libellés."""
    result = {}
    for key, value in fields.items():
        references, missing = [], 0
        for leaf, entry in _values(key, value):
            candidates = []
            for page in pages:
                for block in page["blocks"]:
                    if not _supports(leaf, entry, block["text"]):
                        continue
                    label = bool(leaf in LABELS and _label(block["text"], leaf))
                    label_conflict = leaf in {"subtotal", "tax", "total"} and not label
                    if label_conflict:
                        continue
                    confidence = block["confidence"]
                    rank = (label, confidence if confidence is not None else 1)
                    candidates.append(
                        (
                            rank,
                            {
                                "page": page["number"],
                                "box": block["box"],
                                "excerpt": block["text"],
                                "ocr_confidence": confidence,
                                "provider": block.get("source", "pdf-text"),
                            },
                        )
                    )
            if not candidates and key == "items":
                # Un article peut être éclaté en plusieurs blocs d'une même page.
                for page in pages:
                    for block in page["blocks"]:
                        if _supports(leaf, entry, block["text"]):
                            candidates.append(
                                (
                                    (False, 0),
                                    {
                                        "page": page["number"],
                                        "box": block["box"],
                                        "excerpt": block["text"],
                                        "ocr_confidence": block["confidence"],
                                        "provider": block.get("source", "pdf-text"),
                                    },
                                )
                            )
            if candidates:
                reference = max(candidates, key=lambda item: item[0])[1]
                if reference not in references:
                    references.append(reference)
            else:
                missing += 1
        if references or missing:
            weak = any(ref["ocr_confidence"] is not None and ref["ocr_confidence"] < 0.65 for ref in references)
            result[key] = {
                "support": "partial"
                if missing and references
                else "unsupported"
                if missing
                else "weak"
                if weak
                else "supported",
                "references": references,
            }
    return result
