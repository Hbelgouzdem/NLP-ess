"""Enregistre la dernière analyse SonarQube pour le laboratoire et MLflow."""

from app.evaluation.reports import sonar_report, write


def main():
    """Capture un résultat réel de l'API SonarQube."""
    report = sonar_report()
    if report is None:
        raise SystemExit("Configurer SONAR_HOST_URL et SONAR_TOKEN, puis exécuter le scanner.")
    write("sonar", report)
    print(report["quality_gate"])


if __name__ == "__main__":
    main()
