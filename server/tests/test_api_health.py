from fastapi.testclient import TestClient

from worlds_into_games.api.app import create_app
from worlds_into_games.settings import load_settings


def test_health_returns_ok():
    app = create_app(load_settings({"ARBITER": "rehearsal"}), configure_logging=False)
    response = TestClient(app).get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}
