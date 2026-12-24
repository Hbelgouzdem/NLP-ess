"""Rassemble les rapports et résume les résultats réels des jobs."""

import json
import os
import shutil
from pathlib import Path


def main():
    """Préserve les chemins attendus par le laboratoire et publie le statut CI."""
    reports = Path(os.environ["EVALUATION_DIR"])
    reports.mkdir(parents=True, exist_ok=True)
    for artifact in sorted(Path("ci-artifacts").glob("docuflow-report-*")):
        if artifact.name == "docuflow-report-playwright":
            for folder, destination in (
                ("data/evaluation", reports),
                ("frontend/test-results", Path("frontend/test-results")),
            ):
                source = artifact / folder
                if source.is_dir():
                    shutil.copytree(source, destination, dirs_exist_ok=True)
        else:
            shutil.copytree(artifact, reports, dirs_exist_ok=True)

    results = {
        name: job["result"]
        for name, job in json.loads(os.environ["JOB_RESULTS"]).items()
    }
    optional = {"sonar", "ragas"}
    passed = all(
        result == "success" or (name in optional and result == "skipped")
        for name, result in results.items()
    )
    status = "success" if passed else "failure"
    report = {
        "status": status,
        "sha": os.environ["GITHUB_SHA"],
        "run_id": os.environ["GITHUB_RUN_ID"],
        "repository": os.environ["GITHUB_REPOSITORY"],
        "workflow": os.environ["GITHUB_WORKFLOW"],
        "jobs": results,
    }
    (reports / "ci.json").write_text(
        json.dumps(report, indent=2) + "\n", encoding="utf-8"
    )

    with Path(os.environ["GITHUB_STEP_SUMMARY"]).open("a", encoding="utf-8") as summary:
        summary.write(
            "## Vérifications DocuFlow\n\n| Job | Résultat |\n| --- | --- |\n"
        )
        summary.writelines(
            f"| {name} | {result} |\n" for name, result in results.items()
        )
        summary.write(
            "\nLes rapports et les exécutions MLflow figurent dans l’artefact `docuflow-quality`.\n"
        )
    with Path(os.environ["GITHUB_OUTPUT"]).open("a", encoding="utf-8") as output:
        output.write(f"status={status}\n")


if __name__ == "__main__":
    main()
