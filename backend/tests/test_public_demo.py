"""PUBLIC_DEMO=1 blocks deletes/demo writes and never stores visitor analyses (no model/pickle is loaded: no lifespan)."""
import importlib

from fastapi.testclient import TestClient


def test_public_demo_blocks_history_and_delete(monkeypatch):
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    import app.main as m
    importlib.reload(m)
    try:
        c = TestClient(m.app)
        assert c.delete("/api/history/1").status_code == 403
        assert c.post("/api/demo/load").status_code == 403
        assert c.get("/api/scamtrail/status").status_code == 200
    finally:
        monkeypatch.setenv("PUBLIC_DEMO", "0")
        importlib.reload(m)


def test_public_demo_does_not_persist(monkeypatch):
    from app.schemas.analysis import AnalyzeRequest
    from app.services import analyzer

    class FakeDB:  # any persistence attempt would call crud with this object
        pass
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    monkeypatch.setattr(analyzer, "run_analysis", lambda req: type("R", (), {"id": None})())
    import app.database.crud as crud
    monkeypatch.setattr(crud, "create_analysis", lambda *a, **k: (_ for _ in ()).throw(AssertionError("persisted")))
    analyzer.analyze_posting(AnalyzeRequest(job_text="x" * 40, save=True), FakeDB())
