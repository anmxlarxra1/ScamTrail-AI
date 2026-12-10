"""PUBLIC_DEMO=1 blocks unauthenticated data endpoints (no model/pickle is loaded: no lifespan)."""
import importlib

from fastapi.testclient import TestClient


def test_public_demo_blocks_history_and_delete(monkeypatch):
    monkeypatch.setenv("PUBLIC_DEMO", "1")
    import app.main as m
    importlib.reload(m)
    try:
        c = TestClient(m.app)
        assert c.get("/api/history").status_code == 403
        assert c.delete("/api/history/1").status_code == 403
        assert c.get("/api/scamtrail/status").status_code == 200
    finally:
        monkeypatch.setenv("PUBLIC_DEMO", "0")
        importlib.reload(m)
