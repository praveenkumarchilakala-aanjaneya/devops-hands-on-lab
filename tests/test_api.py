from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_home():
    response = client.get("/")

    assert response.status_code == 200

    assert response.json() == {
        "message": "Welcome to my DevOps learning journey",
        "application": "devops-python-app"
    }


def test_health():
    response = client.get("/health")

    assert response.status_code == 200

    assert response.json() == {
        "status": "healthy"
    }


def test_version():
    response = client.get("/version")

    assert response.status_code == 200

    assert response.json() == {
        "version": "1.1.0"
    }


def test_invalid_endpoint():
    response = client.get("/invalid")

    assert response.status_code == 404