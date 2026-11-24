from unittest.mock import Mock

from fastapi.testclient import TestClient

from main import app, get_table

client = TestClient(app)


def clear_dependency_overrid():
    yield
    app.dependency_overrides.clear()


def test_health():
    response = client.get("/health")

    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_get_item(monkeypatch):
    fake_table = Mock()
    fake_table.get_item.return_value = {}

    monkeypatch.setitem(app.dependency_overrides, get_table, lambda: fake_table)

    response = client.get("/incidents/missing")

    assert response.status_code == 404
    assert response.json() == {"detail": "Incident not found"}
