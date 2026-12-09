# OPC Flow Intelligence

OPC 공정의 최초 관측 실패, 후속 작업 영향, 해결 우선순위 및 재개 후보를 보여주는 독립 PoC입니다. **모든 데이터와 공정 구조는 합성 예시**이며 실제 설비, 공정, 회사 문서 또는 운영 시스템과 연결되지 않습니다. 자동 승인·복구·실제 Job 실행은 수행하지 않습니다.

## Quick start

Python 3.11+ / Node.js 20.19+ 또는 22.12+

터미널 1:
```bash
python -m venv .venv
# Windows PowerShell: .venv\Scripts\Activate.ps1
# Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

터미널 2:
```bash
cd frontend
npm install
npm run dev
```
http://localhost:5173 접속. API docs: http://127.0.0.1:8000/docs.
빌드: `cd frontend && npm run build`. 백엔드 테스트: 루트에서 `python -m pytest -q`.
Docker 없이 실행 가능합니다. SQLite는 기본 `data/runs.db`에 생성됩니다. `OPC_DB_PATH`로 변경할 수 있습니다.

## Demo
1. 연쇄 오류 선택 → 분석 실행: OPC 연산 실패와 검증/산출물 단계 차단 확인.
2. 그래프의 빨간 노드 선택: 원인 후보, 로그, 근거와 재개 후보 확인.
3. 복합 오류 선택: 두 독립적인 실패를 구분하고 해결 우선순위를 확인.
4. 원인 불명 선택: 원인 및 재개 판단 보류 확인.
5. 정상 선택: 오류 및 재개 후보 없음 확인.

## Architecture
```mermaid
flowchart TD
    A[React + React Flow] --> B[FastAPI]
    B --> C[JobProvider]
    C --> D[MockProvider]
    C -. future .-> E[RealProvider adapter]
    B --> F[NetworkX graph engine]
    B --> G[Analyzer / RAG / Explanation ports]
    B --> H[(SQLite analysis runs)]
    F --> A
    G --> A
```

DAG: Request → Approval → Input + Recipe → OPC → Verification → Output. 의존성은 Provider의 명시적 edge만 신뢰하며 DAG 검증 후 NetworkX로 계산합니다. 관측된 FAILED 이벤트와 파생 BLOCKED 이벤트를 분리합니다. 단순히 앞서 발생한 오류라는 이유로 다른 FAILED를 연쇄 오류로 단정하지 않습니다. 영향 범위는 구조적 후속 노드이며 실제 실패 여부와 별도로 표시합니다. 우선순위는 구조적 영향 범위 크기와 관측 시각 기준으로 정렬합니다. 재개 후보는 알려진 오류의 해당 단계이며 실제 체크포인트/권한 확인 후 사람의 승인이 필요합니다. 원인 불명 또는 상위 실패의 영향이 있는 별도 실패는 재개 판단을 보류합니다.

## Integration contracts
- `JobProvider.get(scenario)` → Job: node/edge/event 데이터. RealProvider는 신뢰된 사내 어댑터 callable 주입 필요.
- `AnalyzerPort.analyze(event)` → 원인 후보, 근거 ID, 조치 안내. MockAnalyzer는 가상 코드 매핑.
- `RagPort.search(query)` → 출처가 있는 문서 목록. MockRag는 합성 매뉴얼만 반환.
- `ExplanationPort.explain(candidate, documents)` → 설명 문자열만 반환. 실제 LLM/Milvus 클라이언트 미연동. 설명 결과가 DAG, 실패 분류, 우선순위, 재개 여부를 수정할 수 없음.
- 실제 어댑터는 계약 검증, 인증, 로그 비식별화, 재개 안전성 확인 후 별도 연결해야 합니다.

## API
- GET /api/scenarios
- POST /api/analyze {scenario}
- GET /api/runs
- GET /api/runs/{id}
- GET /health

## Evaluation
`tests/test_engine.py`: 독립적인 정답 fixture로 정상/단일/연쇄/복합/불명 시나리오, DAG 검증, 선행 실패 및 완료 노드 처리, 설명기 격리 검증.
`tests/test_api.py`: 실행 및 SQLite 저장/조회, 잘못된 요청 확인.
이 커밋 작성 시점에는 이 환경에서 신규 저장소 코드를 직접 실행하거나 npm 의존성을 다운로드할 수 없었으므로, 테스트 통과 및 빌드 성공을 주장하지 않습니다. GitHub Actions 또는 로컬 실행 결과로 검증해야 합니다.

## Security
Synthetic data only. 운영 로그·설계 데이터·접속 정보·내부 매뉴얼을 공개 저장소에 업로드하지 마세요. 실제 공정 단계 및 오류 코드는 현업 확인 필요.
