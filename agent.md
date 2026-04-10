# agent.md — Doppel AI 에이전트 설계 문서

> 이 문서는 두 가지 에이전트 레이어를 정의합니다.
>
> **Part 1 — 서비스 AI 에이전트**: 앱 내에서 동작하는 AI 기능 에이전트 (얼굴 매칭, 번역 등)
> **Part 2 — 개발팀 AI 에이전트**: Claude Agent SDK 기반 개발 자동화 에이전트 (FE, BE, PM 등)

---

# Part 2 — 개발팀 AI 에이전트 시스템

> `agents/` 폴더의 Python 파일로 구현된 Claude Agent SDK 기반 개발 자동화 팀.
> 각 에이전트는 독립 실행 가능하며, Orchestration Agent가 전체를 총괄합니다.

## 개발팀 에이전트 구조

```
Orchestration Agent (claude-opus-4-6)   ← 총괄 지휘
├── PM Agent        (claude-opus-4-6)   ← 스프린트 계획, 문서, KPI
├── FE Agent        (claude-sonnet-4-6) ← Flutter 코드, BLoC, 화면
├── BE Agent        (claude-sonnet-4-6) ← FastAPI 엔드포인트, 비즈니스 로직
├── DB Agent        (claude-sonnet-4-6) ← 마이그레이션, 쿼리 최적화
├── UIUX Agent      (claude-sonnet-4-6) ← 화면 명세, 디자인 시스템
├── Security Agent  (claude-sonnet-4-6) ← 취약점 검토, 법규 준수
└── QA Agent        (claude-sonnet-4-6) ← 테스트 작성, 버그 검증
```

## 파일 구조

```
agents/
├── config.py               # 공통 설정 (모델, 도구 목록, 공유 컨텍스트)
├── orchestration_agent.py  # 총괄 오케스트레이터
├── pm_agent.py             # PM 에이전트
├── fe_agent.py             # Flutter 프론트엔드 에이전트
├── be_agent.py             # FastAPI 백엔드 에이전트
├── db_agent.py             # 데이터베이스 에이전트
├── uiux_agent.py           # UI/UX 디자이너 에이전트
├── security_agent.py       # 보안 전문 에이전트
└── qa_agent.py             # QA 엔지니어 에이전트
```

## 에이전트별 상세 명세

### Orchestration Agent (`orchestration_agent.py`)

**모델**: `claude-opus-4-6`
**권한**: `default` (계획 수립만, 수정은 전문 에이전트에 위임)
**도구**: Read, Write, Edit, Glob, Grep, Bash, WebSearch, WebFetch, Agent

**역할**
- 사용자 요청을 분석하여 적절한 전문 에이전트에 위임
- 에이전트 간 실행 순서 결정 (의존성 고려: DB → BE → FE → QA)
- 여러 에이전트 결과를 통합하여 최종 보고

**위임 결정 로직**
```
단일 도메인 → 해당 전문 에이전트 1개
전체 기능 구현 → DB → BE → FE → QA 순차 실행
독립 작업 병렬화 → 여러 에이전트 동시 실행 가능
보안 검토 → 구현 완료 후 Security Agent 추가 실행
```

**실행 예시**
```bash
python agents/orchestration_agent.py "Sprint 1 인증 API를 전체 구현해주세요"
```

---

### PM Agent (`pm_agent.py`)

**모델**: `claude-opus-4-6` (전략적 판단 → 최고 지능 모델)
**권한**: `acceptEdits` (문서 수정 자동 수락)
**도구**: Read, Write, Edit, Glob, Grep, WebSearch, WebFetch

**역할**
- 개발기획.md 스프린트 체크리스트 업데이트
- KPI(DAU, 리텐션, 전환율) 목표 대비 현황 추적
- 블로커·위험 요소 식별 및 대응 방안 제시
- PRD.md, architecture.md 문서 최신화

**실행 예시**
```bash
python agents/pm_agent.py "현재 스프린트 진행 상황을 점검하고 다음 우선순위를 알려주세요"
```

---

### FE Agent (`fe_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `acceptEdits`
**도구**: Read, Write, Edit, Glob, Grep, Bash
**작업 디렉토리**: `{PROJECT_ROOT}/app`

**역할**
- Flutter(Dart) 화면 구현 (UIUX_SPEC.md 기준)
- BLoC 이벤트/상태 설계 및 구현 (`sealed class` 필수)
- GoRouter 라우팅, GetIt DI 설정
- Dio HTTP 클라이언트, WebSocket 연동
- Lottie 애니메이션, 다국어(AppStrings), 다크모드

**코드 품질 기준**
- 모든 컬러 → `AppColors`에서 참조
- 모든 텍스트 → 다국어 키(`AppStrings`)로 처리
- BLoC 이벤트/상태 → `sealed class`로 정의

**실행 예시**
```bash
python agents/fe_agent.py "SCREEN-030 홈 매칭 화면의 스와이프 카드를 구현해주세요"
```

---

### BE Agent (`be_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `acceptEdits`
**도구**: Read, Write, Edit, Glob, Grep, Bash
**작업 디렉토리**: `{PROJECT_ROOT}/backend`

**역할**
- FastAPI 엔드포인트 설계 및 구현
- SQLAlchemy Async ORM + Alembic 마이그레이션
- Pydantic v2 요청/응답 스키마
- WebSocket ConnectionManager 패턴
- AWS 연동: S3, Rekognition, SES
- Redis 캐싱, slowapi Rate Limiting

**필수 응답 형식** (절대 준수)
```python
{"success": True, "data": {...}, "message": "성공", "error": None}
{"success": False, "data": None, "message": "에러", "error": {"code": "ERR_CODE", "detail": "..."}}
```

**실행 예시**
```bash
python agents/be_agent.py "매칭 카드 목록 API를 pgvector 코사인 유사도와 cursor 페이지네이션으로 구현해주세요"
```

---

### DB Agent (`db_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `acceptEdits`
**도구**: Read, Write, Edit, Glob, Grep, Bash
**작업 디렉토리**: `{PROJECT_ROOT}/backend`

**역할**
- Alembic 마이그레이션 스크립트 생성·관리
- pgvector IVFFlat 인덱스 설계
- SQLAlchemy 모델 N+1 방지 (selectinload/joinedload)
- Redis 키 패턴 및 TTL 전략
- pgcrypto 컬럼 암호화 설정
- EXPLAIN ANALYZE 기반 쿼리 최적화

**마이그레이션 원칙**
1. `downgrade()` 반드시 구현
2. `CREATE INDEX CONCURRENTLY` (테이블 락 방지)
3. 배포 순서: DB 마이그레이션 → 백엔드 배포

**실행 예시**
```bash
python agents/db_agent.py "architecture.md 스키마로 초기 Alembic 마이그레이션을 생성해주세요"
```

---

### UIUX Agent (`uiux_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `acceptEdits`
**도구**: Read, Write, Edit, Glob, Grep, WebSearch, WebFetch

**역할**
- UIUX_SPEC.md 화면 명세 작성/보완 (SCREEN 번호 기준)
- 컬러 시스템 정의 및 다크모드 팔레트
- Lottie 애니메이션 명세 (타이밍, 커브)
- 접근성 검토 (WCAG AA 대비비, Dynamic Type)
- 에러/빈 상태 화면 명세

**컬러 시스템**: `UIUX_SPEC.md` 섹션 1 컬러 팔레트가 유일한 정답 소스 — 이 파일에 중복 정의하지 않음

**실행 예시**
```bash
python agents/uiux_agent.py "UIUX_SPEC.md의 다크모드 컬러 팔레트를 정의해주세요"
```

---

### Security Agent (`security_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `default` ← **수정 전 사람 확인 필요** (보안 에이전트 특성)
**도구**: Read, Glob, Grep, WebSearch, WebFetch (쓰기 도구 없음 — 읽기 전용 검토)

**역할**
- 코드 보안 취약점 탐지 (SQL Injection, XSS, IDOR, 인증 우회)
- GDPR/CCPA/BIPA 법규 준수 검토
- JWT 시크릿 강도, pgcrypto 암호화 적용 여부
- S3 퍼블릭 접근 차단, Presigned URL 방식 확인
- CORS wildcard(*) 금지 확인
- flutter_secure_storage 사용 여부 (SharedPreferences 금지)

**취약점 분류**
- Critical: 즉시 배포 중단 및 수정
- High: 다음 스프린트 내 수정
- Medium: 백로그 추가
- Low: 문서화 후 추후 개선

**실행 예시**
```bash
python agents/security_agent.py "백엔드 인증 코드의 JWT 처리 부분을 보안 검토해주세요"
```

---

### QA Agent (`qa_agent.py`)

**모델**: `claude-sonnet-4-6`
**권한**: `acceptEdits`
**도구**: Read, Write, Edit, Glob, Grep, Bash

**역할**
- pytest 통합/단위 테스트 작성 및 실행
- flutter_test / bloc_test 작성
- API 응답 형식·에러 코드 일관성 점검
- 테스트 커버리지 분석 (목표: 핵심 서비스 80%+)
- 버그 재현 스크립트 작성

**테스트 원칙**
- Given-When-Then 패턴 엄수
- 외부 API(AWS, DeepL) Mock 처리 필수
- DB 테스트는 실제 테스트 DB 사용 (mock 금지)
- 각 테스트는 독립적 (setUp/tearDown 철저)

**실행 예시**
```bash
python agents/qa_agent.py "인증 API 전체 플로우에 대한 통합 테스트를 작성해주세요"
```

---

## 에이전트 실행 방법

### 개별 에이전트 직접 실행
```bash
# 프로젝트 루트에서
python agents/fe_agent.py "작업 내용"
python agents/be_agent.py "작업 내용"
python agents/db_agent.py "작업 내용"
python agents/security_agent.py "검토 범위"
python agents/qa_agent.py "테스트 범위"
python agents/uiux_agent.py "설계 작업"
python agents/pm_agent.py "관리 작업"
```

### 오케스트레이터를 통한 통합 실행
```bash
# 복잡한 기능 전체 구현 (오케스트레이터가 에이전트 자동 선택·조율)
python agents/orchestration_agent.py "매칭 카드 기능을 전체 구현해주세요"
```

### Python 코드에서 호출
```python
import anyio
from agents import fe_agent, be_agent, orchestration_agent

# 단일 에이전트
result = anyio.run(fe_agent.run, "스와이프 카드 구현")

# 오케스트레이터
result = anyio.run(orchestration_agent.run, "Sprint 1 전체 구현")
```

---

## config.py 모델 및 도구 설정

```python
# 모델 계층
ORCHESTRATOR_MODEL = "claude-opus-4-6"   # PM + Orchestrator (복잡한 판단)
SPECIALIST_MODEL   = "claude-sonnet-4-6" # FE/BE/DB/UIUX/Security/QA
SEARCH_MODEL       = "claude-haiku-4-5"  # 단순 조회 서브태스크

# 에이전트별 허용 도구
TOOLS = {
    "fe-agent":       ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    "be-agent":       ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    "security-agent": ["Read", "Glob", "Grep", "WebSearch", "WebFetch"],  # 쓰기 없음
    "uiux-agent":     ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch"],
    "pm-agent":       ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch"],
    "qa-agent":       ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    "db-agent":       ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    "orchestrator":   ["Read", "Write", "Edit", "Glob", "Grep", "Bash",
                       "WebSearch", "WebFetch", "Agent"],
}
```

---

# Part 1 — 서비스 AI 에이전트 (앱 내 동작)

> 앱 내에서 동작하는 AI 기능 에이전트들의 역할, 입출력 명세, 호출 흐름을 정의합니다.

---

## 서비스 에이전트 구조 개요

```
Doppel AI 에이전트 레이어
├── FaceMatchingAgent       # 얼굴 유사도 계산
├── LifeMatchingAgent       # 인생 프로필 유사도 계산
├── TranslationAgent        # 다국어 번역 (DeepL → Google → Claude)
├── LivenessAgent           # 딥페이크 방지 본인 인증
├── ModerationAgent         # 부적절 콘텐츠 필터링
└── NotificationAgent       # 푸시 알림 발송 조율
```

---

## 1. FaceMatchingAgent

### 역할
사진 업로드 시 얼굴 임베딩 벡터를 추출하고, 매칭 요청 시 유사도를 계산하여 도플갱어 후보를 반환.

### 구현 위치
`backend/app/services/face_matching.py`

### 호출 흐름

```
[사진 업로드]
  → S3에 원본 저장
  → AWS Rekognition IndexFaces() 호출
  → 얼굴 임베딩 벡터 추출 (128차원)
  → PostgreSQL face_embeddings 테이블에 저장 (pgvector)

[매칭 카드 요청]
  → 현재 유저의 face_embedding 로드
  → pgvector 코사인 유사도로 상위 50명 추출
  → 부분 특징 가중치 적용 (눈 35%, 코 25%, 미소 20%, 전체 20%)
  → 신체 특징 보정 (머리색/눈동자색 일치 시 +2%)
  → face_score 반환 (0.0 ~ 1.0)
```

### 입력 / 출력

```python
# 임베딩 저장
input:  user_id: str, s3_photo_key: str
output: face_embedding_id: str, vector_dim: int

# 매칭
input:  user_id: str, limit: int = 20, offset_cursor: str | None
output: List[FaceMatchResult]
  # FaceMatchResult: { candidate_id, face_score, partial_scores: { eyes, nose, smile } }
```

### 주의사항
- Rekognition Collection ID: `REKOGNITION_COLLECTION_ID` 환경변수에서 읽기
- 얼굴이 감지되지 않으면 `FaceNotDetectedError` 발생 → 클라이언트에 재업로드 요청
- 사진 1장당 최대 1개 얼굴만 허용 (그룹 사진 업로드 시 거부)
- 임베딩 벡터 자체는 암호화 후 저장 (`pgcrypto` 적용)

---

## 2. LifeMatchingAgent

### 역할
인생 프로필(수치형·경험형·서술형) 기반 유사도를 계산하여 라이프 DNA 점수 반환.

### 구현 위치
`backend/app/services/life_matching.py`

### 유사도 계산 방식

```
수치형 (출생연도, 형제 순서, 성적, 직업군)
  → 각 항목 정규화 → 유클리드 거리 → 점수화
  → 가중치: 출생연도 30%, 직업군 30%, 형제 순서 20%, 성적 20%

경험형 (유학, 창업, 번아웃 등 8개 항목)
  → Jaccard 유사도: 공통 경험 수 / 전체 항목 합집합
  → 민감 항목(사별, 이혼 등)은 공개 동의한 경우에만 포함

서술형 (4개 자유 텍스트)
  → Claude API (claude-haiku-4-5) 임베딩 생성 → **1536차원 벡터** (architecture.md vector(1536) 컬럼 저장)
  → 코사인 유사도 계산
  → 4개 질문 가중치: 인생 전환점 30%, 한 문장 표현 25%, 힘든 순간 25%, 현재 원하는 것 20%
```

### 종합 라이프 점수

```python
life_score = (
    numeric_score * 0.30 +
    experience_score * 0.35 +
    narrative_score * 0.35
)
```

### 입력 / 출력

```python
input:  user_id_a: str, user_id_b: str
output: LifeMatchResult
  # { life_score: float, breakdown: { numeric, experience, narrative } }
```

### 주의사항
- 서술형 임베딩은 프로필 저장 시 사전 계산하여 캐싱 (매 요청마다 Claude API 호출 금지)
- 인생 프로필 미작성 시 life_score = None (0이 아님), 매칭 시 face_score만 사용
- 비공개 항목은 유사도 계산에서 제외 (공개 설정 확인 필수)

---

## 3. TranslationAgent

### 역할
채팅 메시지 번역 요청을 처리. DeepL → Google → Claude 순으로 fallback.

### 구현 위치
`backend/app/services/translation.py`

### 호출 흐름

```
[번역 요청]
  1. Redis 캐시 조회 (key: translate:{sha256(text)}:{target_lang})
     → 캐시 히트 시 즉시 반환 (TTL 1시간)
  2. DeepL API 호출
     → 성공 시 캐시 저장 후 반환
  3. DeepL 실패(429/5xx) → Google Translate API fallback
     → 성공 시 캐시 저장 후 반환
  4. Google 실패 → **전 플랜 공통**: "번역 서비스를 일시적으로 이용할 수 없습니다" 안내 메시지 반환
     → Premium 플랜: Claude API (claude-haiku-4-5) 추가 fallback 시도 후 실패 시 동일 메시지
     → ⚠️ 구독 플랜에 따른 번역 기능 차단 절대 금지 (PRD.md + CLAUDE.md 규칙)
```

### 입력 / 출력

```python
input:
  text: str
  source_language: str | None  # None이면 자동 감지
  target_language: str          # BCP-47 코드 (ko, en, ja 등)
  tier: str                     # "free" | "plus" | "premium"

output: TranslationResult
  # { translated_text, source_language_detected, engine_used, cached: bool }
```

### 지원 언어
MVP 기준: `ko`, `en`, `ja`, `zh` (간체)
2차 확장: `es`, `pt`, `fr`, `de`

### 주의사항
- 동일 텍스트 + 언어 조합은 반드시 캐시 (DeepL 과금 절감)
- 번역 결과에 원문 삭제 금지 — 원문 + 번역문 함께 반환
- Claude 번역(Premium)은 뉘앙스/문화적 맥락 보존 프롬프트 사용:
  ```
  "다음 메시지를 {target_lang}으로 번역하세요. 직역보다 자연스러운 표현을 우선하고,
   감정의 뉘앙스와 문화적 맥락을 최대한 보존하세요."
  ```

---

## 4. LivenessAgent

### 역할
AWS Rekognition Face Liveness 세션을 관리하고 딥페이크 여부를 검증.

### 구현 위치
`backend/app/services/liveness.py`

### 호출 흐름

```
[세션 생성]
  POST /api/v1/auth/liveness/session
  → Rekognition CreateFaceLivenessSession() 호출
  → session_id 반환 + Redis에 TTL 5분으로 저장
  → 미션 랜덤 조합 생성 (3개): 표정·방향·제스처 중 선택

[결과 검증]
  POST /api/v1/auth/liveness/verify
  → Rekognition GetFaceLivenessSessionResults() 호출
  → confidence >= 90.0 → 인증 성공
  → confidence < 90.0  → 실패 카운트 +1
  → 실패 3회 → Redis에 10분 잠금 저장 (key: liveness_lock:{user_id})
  → 성공 시 JWT 재발급 (liveness_verified: true, liveness_at: timestamp)
```

### 입력 / 출력

```python
# 세션 생성
output: { session_id: str, missions: List[str], expires_in: int }

# 결과 검증
input:  session_id: str, user_id: str
output: { verified: bool, confidence: float, remaining_attempts: int }
```

### 주의사항
- 세션 ID는 서버사이드에서만 생성 (클라이언트 생성 불가)
- 실패 잠금 중 API 호출 시 즉시 `429 Too Many Requests` 반환
- 재인증 주기: Free 30일, Plus 90일, Premium 180일 — JWT 만료 전 앱에서 경고

---

## 5. ModerationAgent

### 역할
사진 업로드 시 부적절 콘텐츠 자동 탐지.

### 구현 위치
`backend/app/services/moderation.py`

### 호출 흐름

```
[사진 업로드 시 자동 실행]
  → AWS Rekognition DetectModerationLabels() 호출
  → 결과 분류:
    - "Explicit Nudity" / "Violence" → 즉시 업로드 거부 + MODERATION_REJECTED 에러
    - "Suggestive" → 경고 플래그만 저장 (수동 검토 큐 추가)
    - 미성년자 의심(Rekognition EstimateAge < 18) → 계정 임시 잠금 + 관리자 알림
```

### 입력 / 출력

```python
input:  s3_photo_key: str
output: ModerationResult
  # { approved: bool, labels: List[str], action: "approve" | "reject" | "review" }
```

---

## 6. NotificationAgent

### 역할
이벤트 발생 시 FCM(Android) / APNs(iOS)를 통해 푸시 알림 발송.

### 구현 위치
`backend/app/services/notification.py`

### 이벤트별 알림 명세

| 이벤트 | 제목 | 본문 | 딥링크 |
|--------|------|------|--------|
| 상호 매칭 성공 | "새 도플갱어 발견!" | "{상대 이름}님과 {score}% 일치해요" | `doppel://match/{match_id}` |
| 새 메시지 | "{상대 이름}" | 메시지 미리보기 (50자) | `doppel://chat/{room_id}` |
| 일일 카드 갱신 | "오늘의 도플갱어" | "새로운 카드가 도착했어요" | `doppel://home` |
| 재인증 필요 | "본인 인증 갱신" | "인증이 만료됩니다. 지금 갱신하세요" | `doppel://liveness` |
| 뱃지 획득 | "새 뱃지 획득!" | "{뱃지 이름} 뱃지를 획득했어요" | `doppel://profile/badges` |

### 주의사항
- 사용자별 알림 설정 (`user_notification_settings` 테이블) 확인 후 발송
- 알림 권한 없는 기기에는 발송 시도하지 않음 (디바이스 토큰 없음으로 판단)
- 새 메시지 알림: 앱이 포그라운드인 경우 WebSocket으로만 전달, 푸시 미발송
