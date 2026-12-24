from fastapi.testclient import TestClient
from main import app


def test_health_contract():
    with TestClient(app) as client:
        response = client.get('/health')
        assert response.status_code == 200
        assert response.json() == {'status': 'ok', 'service': 'w-ai-api', 'version': app.version}


def test_unknown_route():
    with TestClient(app) as client:
        assert client.get('/not-a-route').status_code == 404
