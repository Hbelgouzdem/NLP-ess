"""CRUD versionné, exécutions et artefacts des workflows."""

from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select, update

from app.core.config import settings
from app.core.security import DB, Actor, document, require, scope
from app.db.models import Document, Run, Workflow, WorkflowVersion
from app.services.audit import serialize
from app.workflows.engine import execute, start
from app.workflows.graph import WorkflowInput

router = APIRouter(prefix="/api/workflows", tags=["workflows"])


def _flow(db, actor, key):
    flow = db.get(Workflow, key)
    if not flow or (actor.role != "admin" and flow.owner_id != actor.id):
        raise HTTPException(404, "Workflow introuvable")
    return flow


def _output(db, flow):
    return serialize(flow) | {"graph": db.get(WorkflowVersion, (flow.id, flow.version)).graph}


@router.get("")
def list_workflows(db: DB, actor: Actor):
    """Liste les workflows que le compte peut configurer."""
    query = select(Workflow)
    if actor.role != "admin":
        query = query.where(Workflow.owner_id == actor.id)
    return [_output(db, item) for item in db.scalars(query.order_by(Workflow.name).limit(100))]


@router.get("/runs")
def list_runs(db: DB, actor: Actor):
    """Liste les exécutions liées aux documents accessibles."""
    ids = scope(actor).with_only_columns(Document.id)
    return [
        serialize(run)
        for run in db.scalars(select(Run).where(Run.document_id.in_(ids)).order_by(Run.created_at.desc()).limit(100))
    ]


@router.post("", status_code=201)
def create_workflow(body: WorkflowInput, db: DB, actor: Actor):
    """Enregistre la première version d'un graphe validé."""
    require(actor, "admin", "operator")
    flow = Workflow(owner_id=actor.id, name=body.name, enabled=body.enabled)
    db.add(flow)
    db.flush()
    db.add(WorkflowVersion(workflow_id=flow.id, version=1, graph=body.graph.model_dump(mode="json")))
    db.commit()
    return _output(db, flow)


@router.put("/{key}")
def update_workflow(key: str, body: WorkflowInput, db: DB, actor: Actor):
    """Publie une nouvelle version sans modifier les anciennes."""
    require(actor, "admin", "operator")
    flow = _flow(db, actor, key)
    revision = flow.version
    if body.version != revision:
        raise HTTPException(409, "La version a changé, rechargez le workflow")
    result = db.execute(
        update(Workflow)
        .where(Workflow.id == key, Workflow.version == revision)
        .values(name=body.name, enabled=body.enabled, version=revision + 1)
    )
    if not result.rowcount:
        raise HTTPException(409, "Version modifiée par une autre session")
    db.add(WorkflowVersion(workflow_id=key, version=revision + 1, graph=body.graph.model_dump(mode="json")))
    db.commit()
    return _output(db, flow)


@router.post("/{key}/run/{doc_id}")
def run_workflow(key: str, doc_id: str, db: DB, actor: Actor):
    """Lance un workflow sur un document traité et autorisé."""
    require(actor, "admin", "operator")
    flow, doc = _flow(db, actor, key), document(db, actor, doc_id)
    if doc.status not in {"review", "correction", "approved", "rejected"}:
        raise HTTPException(409, "Traitez le document avant de démarrer le workflow")
    if doc.owner_id != actor.id and actor.role != "admin":
        raise HTTPException(403, "Exécution réservée au propriétaire")
    return serialize(start(db, flow, doc))


@router.post("/runs/{run_id}/retry")
def retry_run(run_id: str, db: DB, actor: Actor):
    """Reprend une exécution échouée à partir de ses étapes persistées."""
    require(actor, "admin", "operator")
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(404, "Exécution introuvable")
    doc = document(db, actor, run.document_id)
    _flow(db, actor, run.workflow_id)
    if doc.owner_id != actor.id and actor.role != "admin":
        raise HTTPException(403, "Relance réservée au propriétaire")
    return serialize(execute(db, run, retry=True))


@router.get("/runs/{run_id}/artifacts/{name}")
def artifact(run_id: str, name: str, db: DB, actor: Actor):
    """Télécharge un export produit et référencé par une exécution."""
    run = db.get(Run, run_id)
    if not run:
        raise HTTPException(404, "Exécution introuvable")
    document(db, actor, run.document_id)
    if name not in {info.get("artifact") for info in run.steps.values()}:
        raise HTTPException(404, "Artefact introuvable")
    path = settings().storage_dir.parent / "exports" / run.id / name
    if not path.is_file():
        raise HTTPException(404, "Artefact indisponible")
    return FileResponse(path, filename=name, headers={"Cache-Control": "private, no-store"})
