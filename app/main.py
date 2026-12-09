import os
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from .providers import MockProvider, SCENARIOS
from .engine import analyze
from .storage import RunStore

class AnalyzeRequest(BaseModel):
    scenario: str

def create_app(db_path=None, provider=None, analyzer=None, rag=None, explainer=None):
    app=FastAPI(title="OPC Flow Intelligence",version="0.1.0")
    source=provider or MockProvider()
    store=RunStore(db_path or os.getenv("OPC_DB_PATH","data/runs.db"))

    @app.get("/health")
    def health(): return {"status":"ok"}

    @app.get("/api/scenarios")
    def scenarios(): return [{"id":k,"label":v} for k,v in SCENARIOS.items()]

    @app.post("/api/analyze")
    def execute(body: AnalyzeRequest):
        if body.scenario not in SCENARIOS:
            raise HTTPException(404,"Unknown scenario")
        try:
            result=analyze(source.get(body.scenario),analyzer,rag,explainer)
        except (ValueError,KeyError) as exc:
            raise HTTPException(422,str(exc)) from exc
        return store.save(body.scenario,result)

    @app.get("/api/runs")
    def runs(): return store.list()

    @app.get("/api/runs/{run_id}")
    def run(run_id: str):
        result=store.get(run_id)
        if result is None: raise HTTPException(404,"Run not found")
        return result
    return app

app=create_app()
