"""Évalue le RAG DocuFlow sur des questions et documents synthétiques."""

import argparse
import math
import os
import time
from uuid import uuid4

import httpx

from app.ai.ollama import catalog, model_tag
from app.core.config import settings
from app.evaluation.reports import write
from app.evaluation.samples import load_corpus, render

QUESTIONS = [
    ("invoice-en-5", "What is the invoice number?", "The invoice number is {invoice_number}."),
    ("receipt-en-5", "Which payment method was used?", "The payment method was {payment_method}."),
    ("contract-en-5", "What is the condition for renewing the contract?", "Renewal is {renewal}."),
    ("form-en-5", "What is the form reference?", "The form reference is {reference}."),
    ("cv-en-5", "What skills are listed?", "The listed skills are Python and SQL."),
]


def _request(client, method, path, **kwargs):
    response = client.request(method, path, **kwargs)
    response.raise_for_status()
    return response.json()


def _observations(base_url, limit, username, password):
    corpus = {item["id"]: item for item in load_corpus() if item["split"] == "test"}
    group = "RAGAS-synthetic-" + uuid4().hex[:8]
    cfg = settings()
    with httpx.Client(base_url=base_url, timeout=max(cfg.ai_timeout * 2 + 15, 45), trust_env=False) as client:
        access = _request(client, "POST", "/api/auth/login", data={"username": username, "password": password})
        client.headers["Authorization"] = "Bearer " + access["access_token"]
        files = [
            ("files", (name + ".pdf", render(corpus[name]), "application/pdf")) for name, _, _ in QUESTIONS[:limit]
        ]
        batch = _request(
            client, "POST", "/api/batches", files=files, data={"collection": group, "mode": "full", "synthetic": "true"}
        )
        if len(batch["documents"]) != len(files):
            raise RuntimeError("Import incomplet du jeu RAGAS")
        for doc in batch["documents"]:
            deadline = time.monotonic() + max(120, limit * cfg.ai_timeout * 4)
            while True:
                status = _request(client, "GET", "/api/documents/" + doc["id"])
                if status["status"] == "review":
                    break
                if status["status"] in {"failed", "cancelled"} or time.monotonic() > deadline:
                    raise RuntimeError("Traitement RAGAS indisponible")
                time.sleep(1)
        observed = []
        for name, question, reference in QUESTIONS[:limit]:
            result = _request(
                client,
                "POST",
                "/api/ask",
                json={"query": question, "collection": group, "limit": min(5, limit + 1), "semantic": True},
            )
            # La réponse et le contexte proviennent du service évalué. Une abstention reste explicite.
            observed.append(
                {
                    "source": name,
                    "user_input": question,
                    "reference": reference.format(**corpus[name]["fields"]),
                    "response": result.get("answer") or "",
                    "status": result["status"],
                    "retrieved_contexts": [item["excerpt"] for item in result.get("hits", [])],
                    "mode": result["mode"],
                    "vector_store": result.get("vector_store"),
                }
            )
    return observed


def evaluate_local(base_url, limit, judge, username, password):
    """Calcule les quatre métriques RAGAS en utilisant uniquement Ollama."""
    os.environ["RAGAS_DO_NOT_TRACK"] = "true"
    os.environ["LANGSMITH_TRACING"] = "false"
    os.environ["LANGCHAIN_TRACING_V2"] = "false"
    from langchain_ollama import ChatOllama, OllamaEmbeddings
    from ragas import EvaluationDataset, SingleTurnSample, evaluate
    from ragas.embeddings import LangchainEmbeddingsWrapper
    from ragas.llms import LangchainLLMWrapper
    from ragas.metrics import Faithfulness, LLMContextPrecisionWithReference, LLMContextRecall, ResponseRelevancy
    from ragas.run_config import RunConfig

    cfg = settings()
    available = catalog()["models"]
    base = {
        "synthetic": True,
        "judge_model": judge,
        "embedding_model": cfg.embedding_model,
        "system_model": cfg.llm_model,
        "sample_count": limit,
        "suite": "holdout-en-v1",
    }
    if any(model_tag(model) not in available for model in (judge, cfg.embedding_model, cfg.llm_model)):
        return base | {"status": "unavailable", "reason": "Installer les trois modèles configurés dans Ollama"}
    observed = _observations(base_url, limit, username, password)
    runner = RunConfig(timeout=max(cfg.ai_timeout * 2, 90), max_retries=1, max_workers=1)
    llm = LangchainLLMWrapper(
        ChatOllama(
            model=judge,
            base_url=cfg.ollama_url,
            temperature=0,
            format="json",
            num_ctx=4096,
            num_predict=750,
            keep_alive="10m",
        ),
        run_config=runner,
    )
    embeddings = LangchainEmbeddingsWrapper(OllamaEmbeddings(model=cfg.embedding_model, base_url=cfg.ollama_url))
    metrics = [Faithfulness(), ResponseRelevancy(strictness=2), LLMContextPrecisionWithReference(), LLMContextRecall()]
    dataset = EvaluationDataset(
        samples=[
            SingleTurnSample(**{key: row[key] for key in ("user_input", "response", "reference", "retrieved_contexts")})
            for row in observed
        ]
    )
    result = evaluate(
        dataset,
        metrics=metrics,
        llm=llm,
        embeddings=embeddings,
        run_config=runner,
        raise_exceptions=False,
        show_progress=True,
    )
    scores = {}
    per_sample = []
    for row, score in zip(observed, result.scores, strict=True):
        per_sample.append(
            {
                "source": row["source"],
                "question": row["user_input"],
                "response": row["response"],
                "status": row["status"],
                "mode": row["mode"],
                "contexts": len(row["retrieved_contexts"]),
                "scores": {
                    key: (float(value) if value is not None and math.isfinite(value) else None)
                    for key, value in score.items()
                },
            }
        )
    for metric in metrics:
        values = [row["scores"].get(metric.name) for row in per_sample]
        finite = [value for value in values if value is not None]
        scores[metric.name] = {"mean": sum(finite) / len(finite) if finite else None, "evaluated": len(finite)}
    complete = all(score["evaluated"] == len(observed) for score in scores.values())
    import ragas

    return base | {
        "status": "passed" if complete else "partial",
        "ragas_version": ragas.__version__,
        "vector_store": "chroma" if any(row["vector_store"] == "chroma" for row in observed) else None,
        "grounded_answers": sum(row["status"] == "grounded" for row in observed),
        "metrics": scores,
        "samples": per_sample,
    }


def main():
    """Exécute l'évaluation contre l'instance locale et conserve son statut."""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--api", default=os.getenv("DOCUFLOW_API_URL", "http://127.0.0.1:8000"))
    parser.add_argument("--limit", type=int, choices=range(1, len(QUESTIONS) + 1), default=3)
    parser.add_argument("--judge", default=settings().ragas_judge_model)
    args = parser.parse_args()
    cfg = settings()
    username = os.getenv("DOCUFLOW_TEST_USERNAME", cfg.admin_username)
    password = os.getenv("DOCUFLOW_TEST_PASSWORD", cfg.admin_password)
    try:
        result = evaluate_local(args.api, args.limit, args.judge, username, password)
    except Exception as exc:
        result = {"status": "failed", "reason": type(exc).__name__, "synthetic": True, "judge_model": args.judge}
        write("ragas", result)
        raise
    write("ragas", result)
    if result["status"] == "unavailable":
        raise SystemExit(result["reason"])
    print(result["status"], result["metrics"])


if __name__ == "__main__":
    main()
