"""Vérifie l'ingestion des vrais formats de rapports du laboratoire."""

from app.evaluation import reports


def test_lab_report_absence_and_report_values(tmp_path, monkeypatch):
    cfg = reports.settings().model_copy(update={"evaluation_dir": tmp_path})
    monkeypatch.setattr(reports, "settings", lambda: cfg)
    assert reports.collect()["ragas"]["status"] == "missing"
    reports.write("ragas", {"status": "partial", "metrics": {"faithfulness": {"mean": 0.75, "evaluated": 2}}})
    (tmp_path / "pytest.xml").write_text(
        '<testsuites><testsuite tests="20" errors="0" failures="1" skipped="2" time="4.2"/></testsuites>'
    )
    (tmp_path / "coverage.xml").write_text(
        '<coverage line-rate="0.9" branch-rate="0.8" lines-covered="9" lines-valid="10"/>'
    )
    results = reports.collect()
    assert results["ragas"]["data"]["metrics"]["faithfulness"]["mean"] == 0.75
    assert results["pytest"]["data"]["failures"] == 1
    assert results["coverage"]["data"]["line_rate"] == 0.9
    assert results["sonar"]["status"] == "missing"
