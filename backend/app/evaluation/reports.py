"""Lecture des rapports natifs et publication dans le laboratoire."""

import json
import math
import os
import tempfile
from datetime import datetime, timezone
from pathlib import Path
from xml.etree import ElementTree

import httpx

from app.core.config import settings

REPORTS = {
    "benchmark": "benchmark.json",
    "ragas": "ragas.json",
    "k6": "k6.json",
    "ruff": "ruff.json",
    "pytest": "pytest.xml",
    "coverage": "coverage.xml",
    "sonar": "sonar.json",
    "ci": "ci.json",
}


def write(name, content):
    """Écrit atomiquement le rapport produit par un outil exécuté."""
    folder = settings().evaluation_dir
    folder.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=folder, delete=False) as temporary:
        json.dump(content, temporary, indent=2, ensure_ascii=False, allow_nan=False)
    try:
        os.replace(temporary.name, folder / REPORTS.get(name, name))
    finally:
        Path(temporary.name).unlink(missing_ok=True)


def flatten_metrics(data, prefix=""):
    """Transforme les nombres finis d'un rapport en métriques MLflow."""
    for key, value in data.items():
        key = f"{prefix}{key}"
        if isinstance(value, dict):
            yield from flatten_metrics(value, key + ".")
        elif type(value) in (float, int) and math.isfinite(value):
            yield key, value


def _json(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def _read(name, path):
    if name == "pytest":
        suite = ElementTree.parse(path).getroot()
        if suite.tag == "testsuites":
            suite = suite.find("testsuite")
        return {
            key: float(suite.get(key, 0)) if key == "time" else int(suite.get(key, 0))
            for key in ("tests", "errors", "failures", "skipped", "time")
        }
    if name == "coverage":
        root = ElementTree.parse(path).getroot()
        return {
            "line_rate": float(root.get("line-rate")),
            "branch_rate": float(root.get("branch-rate")),
            "lines_covered": int(root.get("lines-covered")),
            "lines_valid": int(root.get("lines-valid")),
        }
    data = _json(path)
    if name == "ruff":
        return {"findings": len(data), "rules": sorted({row["code"] for row in data}), "details": data[:30]}
    return data


def collect():
    """Retourne l'état et le résultat réellement observé pour chaque outil."""
    results = {}
    cfg = settings()
    for name, filename in REPORTS.items():
        path = cfg.evaluation_dir / filename
        if not path.is_file():
            results[name] = {"status": "missing"}
            continue
        try:
            data = _read(name, path)
            status = "available"
            if isinstance(data, dict) and data.get("status") in {"unavailable", "failed", "partial", "passed"}:
                status = data["status"]
            results[name] = {
                "status": status,
                "at": datetime.fromtimestamp(path.stat().st_mtime, timezone.utc).isoformat(),
                "data": data,
            }
        except (OSError, ValueError, TypeError, AttributeError, ElementTree.ParseError):
            results[name] = {"status": "invalid"}
    return results


def sonar_report():
    """Lit le dernier quality gate et les mesures du projet SonarQube."""
    cfg = settings()
    if not cfg.sonar_host_url or not cfg.sonar_token:
        return None
    auth = (cfg.sonar_token, "")
    with httpx.Client(base_url=cfg.sonar_host_url, auth=auth, timeout=5, trust_env=False) as client:
        try:
            gate = client.get("/api/qualitygates/project_status", params={"projectKey": cfg.sonar_project_key})
            current = client.get(
                "/api/measures/component",
                params={
                    "component": cfg.sonar_project_key,
                    "metricKeys": "coverage,lines_to_cover,ncloc,violations,duplicated_lines_density",
                },
            )
            gate.raise_for_status()
            current.raise_for_status()
            return {
                "project": cfg.sonar_project_key,
                "quality_gate": gate.json()["projectStatus"]["status"],
                "measures": {item["metric"]: item["value"] for item in current.json()["component"]["measures"]},
            }
        except (httpx.HTTPError, ValueError, KeyError):
            return None


def tracking_runs():
    """Lit paramètres et métriques MLflow en local ou sur le serveur privé."""
    try:
        if settings().mlflow_tracking_uri.startswith(("http://", "https://")):
            return _remote_runs(settings().mlflow_tracking_uri)
        from app.evaluation.tracking import client

        tracker = client()
        experiment = tracker.get_experiment_by_name("docuflow-quality")
        rows = tracker.search_runs([experiment.experiment_id], max_results=15) if experiment else []
        return {
            "status": "available" if rows else "missing",
            "data": [
                {
                    "id": row.info.run_id,
                    "name": row.info.run_name,
                    "status": row.info.status,
                    "parameters": row.data.params,
                    "metrics": row.data.metrics,
                    "at": datetime.fromtimestamp(row.info.start_time / 1000, timezone.utc).isoformat(),
                }
                for row in rows
            ],
        }
    except Exception as exc:
        return {"status": "unavailable", "reason": type(exc).__name__}


def _remote_runs(uri):
    with httpx.Client(base_url=uri, timeout=5, trust_env=False) as client:
        experiment = client.get(
            "/api/2.0/mlflow/experiments/get-by-name", params={"experiment_name": "docuflow-quality"}
        )
        if experiment.status_code == 404:
            return {"status": "missing", "data": []}
        experiment.raise_for_status()
        response = client.post(
            "/api/2.0/mlflow/runs/search",
            json={"experiment_ids": [experiment.json()["experiment"]["experiment_id"]], "max_results": 15},
        )
        response.raise_for_status()
        rows = []
        for row in response.json().get("runs", []):
            info, data = row["info"], row.get("data", {})
            rows.append(
                {
                    "id": info["run_id"],
                    "name": info.get("run_name"),
                    "status": info["status"],
                    "parameters": {item["key"]: item["value"] for item in data.get("params", [])},
                    "metrics": {item["key"]: item["value"] for item in data.get("metrics", [])},
                    "at": datetime.fromtimestamp(info["start_time"] / 1000, timezone.utc).isoformat(),
                }
            )
        return {"status": "available" if rows else "missing", "data": rows}
