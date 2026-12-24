"""Rapports réels de la chaîne d'évaluation et de qualité."""

from fastapi import APIRouter

from app.core.security import Actor
from app.evaluation.reports import collect, sonar_report, tracking_runs
from app.services.vectors import status

router = APIRouter(prefix="/api/lab", tags=["quality"])


@router.get("")
def lab(actor: Actor):
    """Affiche l'origine et l'état des rapports de la plateforme."""
    from app.core.security import require

    require(actor, "admin")
    reports = collect()
    sonar = sonar_report()
    if sonar:
        reports["sonar"] = {"status": "available", "data": sonar}
    reports["mlflow"] = tracking_runs()
    reports["chroma"] = {"status": "available", "data": status()}
    return reports
