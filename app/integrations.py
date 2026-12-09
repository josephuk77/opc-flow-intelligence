from typing import Protocol
from .domain import Event

class AnalyzerPort(Protocol):
    def analyze(self, event: Event) -> dict: ...

class RagPort(Protocol):
    def search(self, query: str) -> list[dict]: ...

class ExplanationPort(Protocol):
    def explain(self, candidate: dict, documents: list[dict]) -> str: ...

CATALOG = {
    "INPUT_MISSING": ("필수 입력 파일 누락 후보", "파일 경로, 존재 여부 및 읽기 권한을 확인하세요."),
    "MEM_LIMIT": ("메모리 제한 초과 후보", "자원 사용량과 승인된 메모리 할당 설정을 확인하세요."),
    "RECIPE_MISMATCH": ("Recipe 버전 불일치 후보", "요청 조건과 승인된 Recipe 버전을 비교하세요."),
    "EPE_LIMIT": ("패턴 경계 편차 초과 후보", "검증 결과와 허용 기준을 확인하고 보정 조건을 검토하세요."),
}

class MockAnalyzer:
    def analyze(self, event: Event) -> dict:
        known = event.code in CATALOG
        cause, action = CATALOG.get(event.code, ("원인 미확인","추가 로그와 담당자 확인이 필요합니다."))
        return {"known":known,"cause":cause,"action":action,"evidence":[event.id]}

class MockRag:
    def search(self, query: str) -> list[dict]:
        if query not in CATALOG:
            return []
        return [{"id":f"MOCK-DOC-{query}","title":"합성 대응 매뉴얼","excerpt":CATALOG[query][1],"source":"synthetic"}]

class MockExplanation:
    def explain(self, candidate: dict, documents: list[dict]) -> str:
        return candidate["cause"] + " — " + candidate["action"]
