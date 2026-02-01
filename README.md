# SolarStage

대학교 강의계획서 PDF를 업로드하면 AI가 자동으로 정보를 추출하고, 교수별 비교 및 마감 집중 주간 분석을 제공하는 웹 애플리케이션입니다.

## 주요 기능

### 1. 강의계획서 업로드 및 자동 추출
- PDF 드래그 앤 드롭으로 다중 파일 업로드
- Upstage Document Parse API로 PDF를 HTML/Markdown으로 변환
- Upstage Information Extract API로 구조화된 정보 추출
- 근거 자료(Evidence) 자동 연결 — 페이지, 인용문, 위치 정보 저장

### 2. 강의계획서 비교 (Compare)
- 두 강의계획서의 개요, 성적 배점, 주간 계획을 표로 비교
- Solar Pro2가 차이점을 한국어로 요약
- Groundedness Check로 AI 요약의 근거 검증

### 3. 마감 집중 주간 분석 (Deadline Peak)
- 여러 과목의 과제, 시험, 발표 일정을 주간별로 집계
- 가중치 기반 부하 계산 (시험=5, 프로젝트=4, 발표=3, 과제=2, 퀴즈=2)
- 피크 주간 Top 3 식별 및 AI 요약

### 4. 시간표 충돌 감지
- 업로드된 과목들의 수업 시간을 시간표로 시각화
- 시간 겹침 자동 감지 및 경고

### 5. AI 채팅 도우미
- 자연어로 비교 분석, 마감 분석, 근거 조회 요청 가능
- SSE 스트리밍 기반 실시간 응답
- LangGraph ReAct 에이전트가 도구를 자동 선택하여 실행

---

## Upstage API 활용

SolarStage는 Upstage의 4가지 API를 핵심 파이프라인에 활용합니다.

### Document Parse API
- **용도**: 업로드된 강의계획서 PDF를 구조화된 텍스트로 변환
- **엔드포인트**: `https://api.upstage.ai/v1/document-ai/document-parse`
- **처리 방식**: PDF 파일을 전송하면 레이아웃(표, 단락 등)을 감지하고 읽기 순서대로 HTML과 Markdown을 반환

### Information Extract API (Universal Extraction)
- **용도**: PDF에서 강의명, 교수 정보, 성적 배점, 주간 계획, 시험/과제 일정 등을 JSON 스키마 기반으로 추출
- **엔드포인트**: `https://api.upstage.ai/v1/information-extraction/chat/completions`
- **모델**: `information-extract`
- **처리 방식**: PDF를 base64로 인코딩하여 전송, `response_format`에 JSON Schema를 지정하면 스키마에 맞는 구조화 데이터를 반환

### Solar Pro2 (LLM)
- **용도**: AI 채팅 에이전트, 비교 요약 생성, 마감 분석 요약, IE API fallback 추출
- **엔드포인트**: `https://api.upstage.ai/v1/solar/chat/completions`
- **모델**: `solar-pro2`
- **활용 위치**:
  - `agent_graph` — ReAct 에이전트의 추론 및 도구 호출 (`langchain-upstage` ChatUpstage 사용)
  - `comparison_graph`의 `summarize` 노드 — 두 강의계획서 비교 결과 한국어 요약
  - `deadline_graph`의 `summarize` 노드 — 마감 피크 주간 분석 요약

### Upstage API 파이프라인 흐름

```
PDF 업로드
    │
    ▼
[Document Parse API] ─── PDF → HTML/Markdown 변환
    │
    ▼
[Information Extract API] ─── PDF → JSON 구조화 추출
    │                          (실패 시 Solar Pro2 fallback)
    ▼
DB 저장 (SyllabusExtract)
    │
    ├──── 비교 요청 ────► [Solar Pro2] 요약 생성
    │                         │
    │                         ▼
    │                    [Groundedness Check] 근거 검증
    │
    ├──── 마감 분석 ────► [Solar Pro2] 요약 생성
    │                         │
    │                         ▼
    │                    [Groundedness Check] 근거 검증
    │
    └──── 채팅 ─────────► [Solar Pro2] ReAct 에이전트
                              (도구: compare, deadline, evidence)
```

---

## 기술 스택

| 구분 | 기술 |
|------|------|
| **Frontend** | Next.js (App Router), TypeScript, Tailwind CSS, React Markdown |
| **Backend** | FastAPI, SQLAlchemy (async), Pydantic |
| **AI Orchestration** | LangGraph, LangChain, langchain-upstage |
| **Upstage API** | Document Parse, Information Extract, Solar Pro2, Groundedness Check |
| **Database** | SQLite (aiosqlite) |

---

## 아키텍처

```
[Frontend - Next.js]
  ├── / (Home)         → 업로드 + 문서관리 + 시간표 + 채팅
  ├── /compare?a=&b=   → 비교 결과
  └── /deadline?ids=   → 마감 피크 분석
          │
          │  HTTP / SSE
          ▼
[Backend - FastAPI]
  ├── POST /api/upload/syllabus   → syllabus_graph
  ├── POST /api/compare           → comparison_graph
  ├── POST /api/deadline          → deadline_graph
  ├── GET  /api/evidence/{ref}    → DB 조회
  └── POST /api/chat (SSE)        → agent_graph (ReAct)
          │
          │  ainvoke / astream
          ▼
[LangGraph Workflows]
  ├── syllabus_graph:    parse → extract → evidence
  ├── comparison_graph:  compare → summarize → groundedness
  ├── deadline_graph:    extract_events → compute_loads → summarize → groundedness
  └── agent_graph:       agent ⇄ tools (compare_syllabi, analyze_deadlines, get_evidence)
          │
          ▼
[Upstage AI]  ←→  [SQLite DB]
```

---

## 설치 및 실행

### 사전 요구사항
- Python 3.11+
- Node.js 18+
- Upstage API Key ([발급](https://console.upstage.ai/))

### 환경 변수

`backend/.env` 파일을 생성합니다:

```env
UPSTAGE_API_KEY=your_api_key_here
```

### Backend

```bash
cd backend
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend

```bash
cd frontend
npm install
npm run dev
```

브라우저에서 `http://localhost:3000`으로 접속합니다.

---

## 사용 방법

1. **PDF 업로드** — 홈페이지에서 강의계획서 PDF를 드래그 앤 드롭 (여러 파일 동시 가능)
2. **문서 선택** — 업로드된 문서 목록에서 비교할 문서를 체크
3. **비교 분석** — 2개 선택 후 "Compare" 버튼 클릭
4. **마감 분석** — 1개 이상 선택 후 "Deadline Peak" 버튼 클릭
5. **AI 채팅** — 채팅창에 자연어로 질문 (예: "두 과목 비교해줘", "마감 일정 분석해줘")

---

## DB 모델

| 테이블 | 설명 |
|--------|------|
| `sessions` | 세션 관리 (여러 문서를 하나의 세션으로 그룹화) |
| `documents` | 업로드된 PDF 문서 정보 및 파싱 결과 |
| `syllabus_extracts` | 추출된 구조화 데이터 (JSON) |
| `evidence_index` | 근거 자료 인덱스 (페이지, 인용문, bbox) |
