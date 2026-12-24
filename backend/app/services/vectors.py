"""Index LangChain/Chroma local, cloisonné par les identifiants SQL autorisés."""

import hashlib
import logging
from functools import lru_cache
from threading import RLock

from app.core.config import settings

logger = logging.getLogger(__name__)
_lock = RLock()


@lru_cache(maxsize=8)
def _client(host, port, location):
    import chromadb
    from chromadb.config import Settings

    parameters = Settings(anonymized_telemetry=False)
    if host:
        return chromadb.HttpClient(host=host, port=port, settings=parameters)
    return chromadb.PersistentClient(path=location, settings=parameters)


def client():
    """Ouvre le client local persistant ou le service privé de Compose."""
    cfg = settings()
    return _client(cfg.chroma_host, cfg.chroma_port, str(cfg.storage_dir.parent / "chroma"))


def _name(model):
    return "docuflow-" + hashlib.sha256(model.encode()).hexdigest()[:26]


def put(entries, model):
    """Indexe les vecteurs déjà calculés et identifiés par le digest Ollama."""
    items = [entry for entry in entries if entry.vector and entry.model == model]
    if not items:
        return 0
    try:
        with _lock:
            collection = client().get_or_create_collection(
                _name(model), metadata={"hnsw:space": "cosine"}, embedding_function=None
            )
            for begin in range(0, len(items), 128):
                batch = items[begin : begin + 128]
                collection.upsert(
                    ids=[entry.id for entry in batch],
                    embeddings=[entry.vector for entry in batch],
                    documents=[entry.text for entry in batch],
                    metadatas=[
                        {"doc_id": entry.document_id, "page": entry.page, "chunk_id": entry.id} for entry in batch
                    ],
                )
        return len(items)
    except Exception as exc:
        logger.warning("Index Chroma indisponible (%s)", type(exc).__name__)
        return 0


def remove(ids, model):
    """Retire les fragments devenus obsolètes, sans toucher aux voisins."""
    if not ids or not model:
        return
    try:
        with _lock:
            client().get_collection(_name(model), embedding_function=None).delete(ids=ids)
    except Exception as exc:
        logger.warning("Nettoyage Chroma indisponible (%s)", type(exc).__name__)


def search(vector, model, authorized, limit):
    """Retourne les identifiants Chroma préfiltrés, avec distance cosinus."""
    if not authorized:
        return []
    from langchain_chroma import Chroma

    matches = {}
    try:
        with _lock:
            store = Chroma(collection_name=_name(model), client=client(), create_collection_if_not_exists=False)
            for start in range(0, len(authorized), 500):
                group = authorized[start : start + 500]
                for document, distance in store.similarity_search_by_vector_with_relevance_scores(
                    vector, k=limit, filter={"doc_id": {"$in": group}}
                ):
                    key = document.metadata.get("chunk_id")
                    if key and document.metadata.get("doc_id") in group:
                        matches[key] = max(1 - float(distance), matches.get(key, -1))
        return sorted(matches.items(), key=lambda item: item[1], reverse=True)[:limit]
    except Exception as exc:
        logger.debug("Recherche Chroma indisponible (%s)", type(exc).__name__)
        return []


def status():
    """Sonde le moteur vectoriel local sans télécharger de modèles."""
    try:
        from importlib.metadata import version

        client().heartbeat()
        return {
            "ready": True,
            "engine": "ChromaDB",
            "version": version("chromadb"),
            "adapter": "LangChain " + version("langchain-core"),
        }
    except Exception as exc:
        return {"ready": False, "engine": "ChromaDB", "reason": type(exc).__name__}
