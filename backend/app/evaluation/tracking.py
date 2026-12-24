"""Journalise paramètres, métriques et rapports dans MLflow."""

import argparse
import json
import os
import re

from app.core.config import settings
from app.evaluation.reports import REPORTS, flatten_metrics


def client():
    """Retourne un client vers le suivi MLflow local configuré."""
    from mlflow.tracking import MlflowClient

    cfg = settings()
    if cfg.mlflow_tracking_uri:
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_TIMEOUT", "5")
        os.environ.setdefault("MLFLOW_HTTP_REQUEST_MAX_RETRIES", "0")
        os.environ.setdefault("MLFLOW_SUPPRESS_PRINTING_URL_TO_STDOUT", "true")
        return MlflowClient(tracking_uri=cfg.mlflow_tracking_uri)
    cfg.evaluation_dir.mkdir(parents=True, exist_ok=True)
    return MlflowClient(
        tracking_uri="sqlite:///" + str(cfg.evaluation_dir.resolve() / "mlflow.sqlite").replace("\\", "/")
    )


def log(name, target):
    """Journalise un rapport et les comparaisons de fournisseurs observées."""
    tracker = client()
    experiment = tracker.get_experiment_by_name("docuflow-quality")
    artifact_location = (
        None if settings().mlflow_tracking_uri else (settings().evaluation_dir / "mlflow-artifacts").resolve().as_uri()
    )
    identifier = (
        experiment.experiment_id
        if experiment
        else tracker.create_experiment("docuflow-quality", artifact_location=artifact_location)
    )
    report = json.loads(target.read_text(encoding="utf-8-sig"))
    series = [(name, report, {"source": name, "synthetic": str(report.get("synthetic", "unknown"))})]
    if name == "benchmark":
        rows = report.get("ocr", {}).get("runs", [])
        for provider, profile in sorted({(row["provider"], row["profile"]) for row in rows}):
            from statistics import mean

            group = [row for row in rows if row["provider"] == provider and row["profile"] == profile]
            successful = [row for row in group if row["status"] == "ok"]
            numbers = {"samples": len(group), "success_rate": len(successful) / len(group)}
            if successful:
                numbers.update(
                    {key: mean(row[key] for row in successful) for key in ("cer", "wer", "first_ms", "repeat_ms")}
                )
            series.append(
                (
                    "OCR " + provider + " " + profile,
                    numbers,
                    {"source": "benchmark", "provider": provider, "profile": profile},
                )
            )
        for label, key in (
            ("Classification règles", "classification"),
            ("Extraction règles", "extraction"),
            ("Ollama extraction", "llm"),
            ("Récupération lexicale", "lexical"),
            ("Récupération sémantique", "semantic"),
            ("LayoutLMv3", "layout"),
        ):
            values = report[key]
            series.append(
                (label, values, {"source": "benchmark", "provider": key, "model": str(values.get("model", "rules"))})
            )
    identifiers = []
    for title, data, params in series:
        run = tracker.create_run(identifier, run_name=title)
        key = run.info.run_id
        try:
            for parameter, value in params.items():
                tracker.log_param(key, parameter, value)
            for parameter in ("split", "judge_model", "embedding_model", "vector_store", "status"):
                if data.get(parameter) is not None:
                    tracker.log_param(key, parameter, str(data[parameter]))
            for metric, value in flatten_metrics(data):
                sanitized = re.sub(r"[^\w. /-]", "_", metric)
                tracker.log_metric(key, sanitized, value)
            tracker.log_artifact(key, str(target), artifact_path="reports")
            tracker.set_terminated(key, "FINISHED")
        except Exception:
            tracker.set_terminated(key, "FAILED")
            raise
        identifiers.append(key)
    return identifiers


def main():
    """Enregistre un résultat déjà produit par un outil."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("name", choices=("benchmark", "ragas", "k6", "sonar", "ci"))
    args = parser.parse_args()
    path = settings().evaluation_dir / REPORTS[args.name]
    print("\n".join(log(args.name, path)))


if __name__ == "__main__":
    main()
