from dataclasses import asdict
import networkx as nx
from .domain import Job
from .integrations import MockAnalyzer, MockRag, MockExplanation

def analyze(job: Job, analyzer=None, rag=None, explainer=None) -> dict:
    analyzer = analyzer or MockAnalyzer()
    rag = rag or MockRag()
    explainer = explainer or MockExplanation()
    stage_ids = [s.id for s in job.stages]
    if len(set(stage_ids)) != len(stage_ids):
        raise ValueError("Duplicate stages")
    graph = nx.DiGraph()
    graph.add_nodes_from(stage_ids)
    if any(a not in graph or b not in graph for a,b in job.edges):
        raise ValueError("Edge references unknown stage")
    graph.add_edges_from(job.edges)
    if not nx.is_directed_acyclic_graph(graph):
        raise ValueError("Workflow must be a DAG")
    by_stage = {}
    event_ids = set()
    for event in job.events:
        if event.stage not in graph or event.id in event_ids:
            raise ValueError("Invalid event stage or duplicate event ID")
        if event.status not in {"SUCCESS","FAILED","BLOCKED","PENDING","RUNNING"}:
            raise ValueError("Invalid status")
        event_ids.add(event.id)
        by_stage.setdefault(event.stage, []).append(event)
    order = list(nx.topological_sort(graph))
    index = {n:i for i,n in enumerate(order)}
    for events in by_stage.values():
        events.sort(key=lambda e:(e.time,e.id))
    latest = {n:es[-1] for n,es in by_stage.items()}
    failed = {n for n,e in latest.items() if e.status=="FAILED"}
    observed = {n:latest[n].status if n in latest else "PENDING" for n in order}
    def sorted_nodes(nodes):
        return sorted(nodes,key=index.get)
    roots = sorted(failed,key=lambda n:(latest[n].time, index[n]))
    items=[]
    for n in roots:
        event=latest[n]
        impact=sorted_nodes(nx.descendants(graph,n))
        upstream=sorted_nodes(nx.ancestors(graph,n)&failed)
        # External integrations can supply text only; deterministic graph decisions are separate.
        raw=analyzer.analyze(event)
        candidate={"known":raw.get("known") is True,
                   "cause":str(raw.get("cause","원인 미확인")),
                   "action":str(raw.get("action","담당자 확인 필요")),
                   "evidence":[event.id]}
        docs=rag.search(event.code)
        explanation=explainer.explain(dict(candidate),docs)
        restart=n if candidate["known"] and not upstream else None
        items.append({"stage":n,"event_id":event.id,"code":event.code,"time":event.time,
                      "impact":impact,"upstream_failures":upstream,
                      "classification":"correlation_unconfirmed" if upstream else "observed_failure",
                      "candidate":candidate,"documents":docs,"explanation":str(explanation),
                      "restart":restart,"decision":"REVIEW" if restart is None else "CANDIDATE"})
    items.sort(key=lambda r:(-len(r["impact"]),r["time"],index[r["stage"]]))
    for i,r in enumerate(items,1): r["priority"]=i
    nodes=[]
    for stage in job.stages:
        n=stage.id
        blockers=sorted_nodes(nx.ancestors(graph,n)&failed)
        status=observed[n]
        derived=status=="PENDING" and bool(blockers)
        shown="BLOCKED" if derived else status
        nodes.append({**asdict(stage),"status":shown,"observed_status":status,
                      "derived":derived,"blocked_by":blockers if shown=="BLOCKED" else [],
                      "logs":[asdict(e) for e in by_stage.get(n,[])]})
    return {"job_id":job.id,"synthetic":job.id.startswith("MOCK-"),"nodes":nodes,
            "edges":[{"source":a,"target":b} for a,b in job.edges],
            "first_failure":roots[0] if roots else None,
            "failures":items,"blocked":[n["id"] for n in nodes if n["status"]=="BLOCKED"],
            "decision":"REVIEW" if any(r["decision"]=="REVIEW" for r in items) else ("CANDIDATE" if items else "NO_FAILURE")}
