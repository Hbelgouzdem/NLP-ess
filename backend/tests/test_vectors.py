"""Intégration Chroma réelle avec autorisation, rappel et persistance."""

from types import SimpleNamespace

from app.services import vectors


def test_persistent_chroma_filters_sql_scope(tmp_path, monkeypatch):
    """Indexe deux vecteurs contrôlés pour vérifier stockage et filtrage."""
    cfg = vectors.settings().model_copy(update={"chroma_host": "", "storage_dir": tmp_path / "originals"})
    monkeypatch.setattr(vectors, "settings", lambda: cfg)
    model = "fixture@version"
    records = [
        SimpleNamespace(id="a", document_id="visible", page=2, text="Page autorisée", vector=[0.8, 0.6], model=model),
        SimpleNamespace(id="b", document_id="private", page=1, text="Page privée", vector=[1.0, 0.0], model=model),
    ]
    assert vectors.put(records, model) == 2
    assert (tmp_path / "chroma" / "chroma.sqlite3").is_file()
    vectors._client.cache_clear()
    result = vectors.search([1.0, 0.0], model, ["visible"], 5)
    assert [key for key, _ in result] == ["a"]
    assert not vectors.search([1.0, 0.0], model, [], 5)
    vectors.remove(["a"], model)
    assert not vectors.search([1.0, 0.0], model, ["visible"], 5)
