from fastapi.testclient import TestClient

from narrative_rogue.api.app import create_app
from narrative_rogue.settings import load_settings


def test_health_returns_ok():
    app = create_app(load_settings({"ARBITER": "rehearsal"}), configure_logging=False)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
