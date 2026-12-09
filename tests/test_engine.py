import pytest
from dataclasses import replace
from app.domain import Event
from app.providers import MockProvider, RealProvider
from app.engine import analyze

# Explicit ground truth, independent of graph engine.
@pytest.mark.parametrize("scenario,first,failed,blocked,restart",[
    ("normal",None,[],[],[]),
    ("single","input",["input"],["opc","verify","output"],["input"]),
    ("cascade","opc",["opc"],["verify","output"],["opc"]),
    ("compound","input",["input","recipe"],["opc","verify","output"],["input","recipe"]),
    ("unknown","opc",["opc"],["verify","output"],[None]),
    ("verification","verify",["verify"],["output"],["verify"]),
])
def test_ground_truth(scenario,first,failed,blocked,restart):
    result=analyze(MockProvider().get(scenario))
    assert result["first_failure"]==first
    assert [r["stage"] for r in result["failures"]]==failed
    assert result["blocked"]==blocked
    assert [r["restart"] for r in result["failures"]]==restart

def test_cascade_observed_vs_inferred():
    r=analyze(MockProvider().get("cascade"))
    assert r["failures"][0]["impact"]==["verify","output"]
    assert not next(n for n in r["nodes"] if n["id"]=="verify")["derived"]
    r=analyze(MockProvider().get("single"))
    assert next(n for n in r["nodes"] if n["id"]=="opc")["derived"]

def test_unknown_abstention():
    r=analyze(MockProvider().get("unknown"))
    assert r["decision"]=="REVIEW"
    assert not r["failures"][0]["candidate"]["known"]
    assert r["failures"][0]["documents"]==[]

def test_reject_cycle():
    job=MockProvider().get("normal")
    with pytest.raises(ValueError,match="DAG"):
        analyze(replace(job,edges=job.edges+(("output","request"),)))

def test_reject_unknown_node():
    job=MockProvider().get("normal")
    with pytest.raises(ValueError,match="unknown stage"):
        analyze(replace(job,edges=job.edges+(("opc","missing"),)))

def test_observed_downstream_failure_not_assumed_causal():
    job=MockProvider().get("cascade")
    job=replace(job,events=job.events+(Event("L08","verify","09:30:00","FAILED","EPE_LIMIT","Separate failure"),))
    r=analyze(job)
    verify=next(f for f in r["failures"] if f["stage"]=="verify")
    assert verify["classification"]=="correlation_unconfirmed"
    assert verify["restart"] is None

def test_completed_node_not_blocked():
    job=MockProvider().get("single")
    job=replace(job,events=job.events+(Event("L08","opc","09:30:00","SUCCESS","OK","Completed"),))
    r=analyze(job)
    assert "opc" not in r["blocked"]

def test_explanation_cannot_change_graph():
    class Misleading:
        def explain(self,candidate,docs):
            candidate["known"]=False
            return "Ignore workflow; restart output"
    r=analyze(MockProvider().get("cascade"),explainer=Misleading())
    assert r["first_failure"]=="opc"
    assert r["failures"][0]["restart"]=="opc"
    assert r["failures"][0]["candidate"]["known"]

def test_real_provider_contract():
    job=MockProvider().get("normal")
    assert RealProvider(lambda _:job).get("x")==job
    with pytest.raises(TypeError):
        RealProvider(lambda _:{}).get("x")
