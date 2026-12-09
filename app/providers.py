from typing import Protocol, Callable
from .domain import Job, Stage, Event

STAGES = (
    Stage("request", "공정 신청", 0, 110),
    Stage("approval", "신청 승인", 200, 110),
    Stage("input", "입력 검증", 400, 20),
    Stage("recipe", "Recipe 검증", 400, 200),
    Stage("opc", "OPC 연산", 620, 110),
    Stage("verify", "결과 검증", 820, 110),
    Stage("output", "산출물 생성", 1020, 110),
)
EDGES = (("request","approval"),("approval","input"),("approval","recipe"),
         ("input","opc"),("recipe","opc"),("opc","verify"),("verify","output"))
SCENARIOS = {
    "normal": "정상 완료",
    "single": "입력 파일 누락",
    "cascade": "연쇄 오류 · 메모리 부족",
    "compound": "복합 오류 · 입력 + Recipe",
    "unknown": "원인 불명",
    "verification": "패턴 검증 실패",
}
# Explicit observations rather than engine-derived expected answers.
OBSERVATIONS = {
    "normal": {},
    "single": {"input": ("FAILED","INPUT_MISSING","Required layout is missing"),
               "opc": ("PENDING","","Not started"),"verify": ("PENDING","","Not started"),"output": ("PENDING","","Not started")},
    "cascade": {"opc": ("FAILED","MEM_LIMIT","Process reached mock memory limit"),
                "verify": ("BLOCKED","UPSTREAM","OPC output unavailable"),
                "output": ("BLOCKED","UPSTREAM","Verification incomplete")},
    "compound": {"input": ("FAILED","INPUT_MISSING","Required layout is missing"),
                 "recipe": ("FAILED","RECIPE_MISMATCH","Mock recipe version mismatch"),
                 "opc": ("BLOCKED","UPSTREAM","Required inputs unavailable"),
                 "verify": ("BLOCKED","UPSTREAM","OPC output unavailable"),
                 "output": ("BLOCKED","UPSTREAM","Verification incomplete")},
    "unknown": {"opc": ("FAILED","UNKNOWN","Process stopped; diagnostic details missing"),
                "verify": ("PENDING","","Not started"),"output": ("PENDING","","Not started")},
    "verification": {"verify": ("FAILED","EPE_LIMIT","Mock edge deviation exceeds threshold"),
                     "output": ("BLOCKED","UPSTREAM","Verification incomplete")},
}

class JobProvider(Protocol):
    def get(self, scenario: str) -> Job: ...

class MockProvider:
    def get(self, scenario: str) -> Job:
        if scenario not in SCENARIOS:
            raise KeyError(scenario)
        events = []
        for i, stage in enumerate(STAGES):
            status, code, message = OBSERVATIONS[scenario].get(stage.id, ("SUCCESS","OK","Stage completed"))
            events.append(Event(f"L{i+1:02}",stage.id,f"09:{i*3:02}:00",status,code,message))
        return Job(f"MOCK-{scenario.upper()}",STAGES,EDGES,tuple(events))

class RealProvider:
    """Adapter around an explicitly supplied trusted source. No production connection."""
    def __init__(self, fetch: Callable[[str], Job]):
        self.fetch = fetch
    def get(self, scenario: str) -> Job:
        job = self.fetch(scenario)
        if not isinstance(job, Job):
            raise TypeError("Adapter must return Job")
        return job
