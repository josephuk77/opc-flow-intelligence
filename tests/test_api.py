from fastapi.testclient import TestClient
from app.main import create_app

def test_run_persistence(tmp_path):
    path=str(tmp_path/"runs.db")
    with TestClient(create_app(path)) as client:
        assert client.get("/health").json()=={"status":"ok"}
        response=client.post("/api/analyze",json={"scenario":"compound"})
        assert response.status_code==200
        run=response.json()
        assert run["result"]["first_failure"]=="input"
        assert client.get("/api/runs").json()[0]["id"]==run["id"]
    with TestClient(create_app(path)) as client:
        assert client.get("/api/runs/"+run["id"]).json()==run

def test_invalid_requests(tmp_path):
    with TestClient(create_app(str(tmp_path/"runs.db"))) as client:
        assert client.post("/api/analyze",json={"scenario":"invalid"}).status_code==404
        assert client.post("/api/analyze",json={}).status_code==422
        assert client.get("/api/runs/missing").status_code==404
        assert len(client.get("/api/scenarios").json())==6
