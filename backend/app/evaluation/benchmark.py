"""Évaluation reproductible sur des gabarits synthétiques disjoints."""

import argparse
import json
import statistics
import tempfile
from collections import Counter, defaultdict
from pathlib import Path
from time import perf_counter
from types import SimpleNamespace

from app.ai import ocr, ollama, providers, rules
from app.core.config import settings
from app.evaluation.samples import load_corpus, render
from app.services.index import chunks, terms


def distance(a, b):
    """Calcule une distance de Levenshtein avec mémoire linéaire."""
    previous = list(range(len(b) + 1))
    for i, left in enumerate(a, 1):
        current = [i]
        for j, right in enumerate(b, 1):
            current.append(min(previous[j] + 1, current[-1] + 1, previous[j - 1] + (left != right)))
        previous = current
    return previous[-1]


def ratio(a, b):
    """Retourne un ratio, nul si aucune observation n'existe."""
    return a / b if b else None


def average(values):
    """Retourne la moyenne mesurée, ou l'absence de mesure."""
    return statistics.mean(values) if values else None


def f1(tp, fp, fn):
    """Calcule F1 à partir des effectifs réels."""
    return ratio(2 * tp, 2 * tp + fp + fn)


def run(include_ocr=False, include_models=False):
    """Compare les sorties aux champs annotés et sonde les fournisseurs disponibles."""
    rows = [row for row in load_corpus() if row["split"] == "test"]
    cfg = settings()
    labels = sorted({row["kind"] for row in rows})
    confusion = {label: dict.fromkeys(labels, 0) for label in labels}
    exact = norm = expected = predicted = 0
    timings = defaultdict(list)
    texts = {}
    model_rows = []
    model_catalog = ollama.catalog() if include_models else {"models": {}}
    for row in rows:
        start = perf_counter()
        kind = rules.classify(row["text"])
        confusion[row["kind"]][kind] += 1
        fields, _ = rules.extract(kind, row["text"])
        timings["rules"].append((perf_counter() - start) * 1000)
        expected += len(row["fields"])
        predicted += sum(fields.get(key) is not None for key in row["fields"])
        exact += sum(fields.get(key) == value for key, value in row["fields"].items())
        norm += sum(
            rules.normalized(fields.get(key)) == rules.normalized(value) for key, value in row["fields"].items()
        )
        texts[row["id"]] = row["text"]
        if include_models and ollama.model_tag(cfg.llm_model) in model_catalog["models"]:
            start = perf_counter()
            model_fields, state = ollama.extract_with_model(row["kind"], [{"number": 1, "text": row["text"]}])
            model_rows.append(
                {
                    "id": row["id"],
                    "status": state["status"],
                    "ms": (perf_counter() - start) * 1000,
                    "matches": sum(model_fields.get(k) == v for k, v in row["fields"].items()) if model_fields else 0,
                    "expected": len(row["fields"]),
                }
            )
    matrix_f1 = {
        key: f1(
            confusion[key][key],
            sum(row[key] for row in confusion.values()) - confusion[key][key],
            sum(confusion[key].values()) - confusion[key][key],
        )
        for key in labels
    }
    retrieval = []
    lexical = {key: [text for _, _, text in chunks([{"number": 1, "text": value}])] for key, value in texts.items()}
    for row in rows:
        ranking = sorted(
            lexical, key=lambda key: max(len(terms(part) & terms(row["query"])) for part in lexical[key]), reverse=True
        )
        retrieval.append(ranking.index(row["id"]) + 1)
    if include_models:
        keys = list(texts)
        vectors, model = ollama.embed(list(texts.values()) + [row["query"] for row in rows])
        ranks = []
        if vectors:
            for row, query in zip(rows, vectors[len(keys) :]):
                ranking = sorted(
                    range(len(keys)), key=lambda index: sum(a * b for a, b in zip(query, vectors[index])), reverse=True
                )
                ranks.append(ranking.index(keys.index(row["id"])) + 1)
        semantic = {
            "status": "measured" if ranks else "unavailable",
            "model": model,
            "samples": len(ranks),
            "recall_at_3": average([position <= 3 for position in ranks]),
            "mrr": average([1 / position for position in ranks]),
        }
    else:
        semantic = {"status": "not_requested"}
    ocr_rows = []
    if include_ocr:
        for row in rows:
            with ocr.pymupdf.open(stream=render(row), filetype="pdf") as pdf:
                image = ocr._pdf_image(pdf[0], 2000)
            runtime = ocr.tesseract_info(cfg.tesseract_cmd)
            wanted = {"en": "eng", "fr": "fra", "ar": "ara"}[row["language"]]
            for name, fn in (("tesseract", ocr.tesseract), ("paddle", providers.paddle_ocr)):
                if name == "tesseract" and wanted not in runtime["languages"]:
                    continue
                if name == "paddle" and (
                    not providers.paddle_info()["ready"] or cfg.paddle_language != row["language"]
                ):
                    continue
                for profile in ("speed", "quality"):
                    durations = []
                    value = ""
                    try:
                        for _ in range(2):
                            start = perf_counter()
                            blocks, meta = fn(image, profile)
                            durations.append((perf_counter() - start) * 1000)
                            value = "\n".join(block["text"] for block in blocks)
                        actual, reference = rules.normalized(value), rules.normalized(row["text"])
                        ocr_rows.append(
                            {
                                "id": row["id"],
                                "language": row["language"],
                                "provider": name,
                                "profile": profile,
                                "version": meta.get("version"),
                                "status": "ok" if actual else "empty",
                                "cer": ratio(distance(actual, reference), len(reference)),
                                "wer": ratio(distance(actual.split(), reference.split()), len(reference.split())),
                                "first_ms": durations[0],
                                "repeat_ms": durations[-1],
                            }
                        )
                    except Exception as exc:
                        ocr_rows.append(
                            {"id": row["id"], "provider": name, "profile": profile, "status": type(exc).__name__}
                        )
    layout = providers.layout_info()
    if include_models and layout["ready"]:
        # Le rendu public du classificateur est réutilisé avec une pièce temporaire isolée.
        from unittest.mock import patch

        counts = Counter()
        with tempfile.TemporaryDirectory() as work, patch("app.ai.ocr.original", lambda key: Path(work) / key):
            for row in rows:
                doc = SimpleNamespace(id=row["id"], media_type="application/pdf")
                (Path(work) / doc.id).write_bytes(render(row))
                pages = ocr.read_pages(doc)
                started = perf_counter()
                try:
                    prediction = providers.layout_classify(doc, pages, layout)
                    counts["correct"] += prediction == row["kind"]
                    counts["completed"] += 1
                except Exception:
                    counts["failed"] += 1
                timings["layout"].append((perf_counter() - started) * 1000)
        layout = layout | {
            "accuracy": ratio(counts["correct"], len(rows)),
            "counts": dict(counts),
            "average_ms": average(timings["layout"]),
        }
    return {
        "synthetic": True,
        "split": "test",
        "samples": len(rows),
        "rules_version": rules.RULE_VERSION,
        "classification": {
            "accuracy": ratio(sum(confusion[key][key] for key in labels), len(rows)),
            "macro_f1": average([value for value in matrix_f1.values() if value is not None]),
            "confusion": confusion,
        },
        "extraction": {
            "annotated_fields": expected,
            "exact_match": ratio(exact, expected),
            "normalized_match": ratio(norm, expected),
            "precision": ratio(norm, predicted),
            "recall": ratio(norm, expected),
            "f1": f1(norm, predicted - norm, expected - norm),
        },
        "lexical": {
            "recall_at_3": average([rank <= 3 for rank in retrieval]),
            "mrr": average([1 / rank for rank in retrieval]),
        },
        "semantic": semantic,
        "rules_latency_ms": {"first": timings["rules"][0], "average": average(timings["rules"])},
        "ocr": {
            "requested": include_ocr,
            "tesseract": ocr.tesseract_info(cfg.tesseract_cmd),
            "paddle": providers.paddle_info(),
            "runs": ocr_rows,
        },
        "layout": layout,
        "llm": {
            "requested": include_models,
            "model": cfg.llm_model,
            "runs": model_rows,
            "success_rate": average([row["status"] == "used" for row in model_rows]),
            "exact_match": ratio(sum(row["matches"] for row in model_rows), sum(row["expected"] for row in model_rows)),
        },
    }


def main():
    """Enregistre les résultats effectifs en JSON."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=Path("../data/evaluation/benchmark.json"))
    parser.add_argument("--ocr", action="store_true")
    parser.add_argument("--models", action="store_true")
    args = parser.parse_args()
    report = run(args.ocr, args.models)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"{report['samples']} documents synthétiques : {args.output}")


if __name__ == "__main__":
    main()
