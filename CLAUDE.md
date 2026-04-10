# CLAUDE.md — 도플갱어 매칭 앱 개발 가이드

> Claude Code가 이 프로젝트를 작업할 때 반드시 읽고 따라야 할 가이드입니다.

---

## 프로젝트 개요

**서비스명**: Doppel (가칭)
**한 줄 설명**: 얼굴과 인생이 닮은 전 세계 사람들을 찾아 연결해주는 글로벌 소셜 앱
**핵심 슬로건**: "전 세계에 흩어진 나의 분신들을 발견하는 경험"

---

## 기술 스택

### 프론트엔드
- **Flutter** (Dart) — iOS + Android 동시 지원
- 최소 지원: iOS 15+, Android 8.0+

### 백엔드
- **Python 3.11+** + **FastAPI**
- 실시간 채팅: **WebSocket**
- DB: **PostgreSQL** (메인) + **Redis** (캐싱/세션)
- 스토리지: **AWS S3** (사진/영상)
- 얼굴 매칭: **AWS Rekognition** 또는 **DeepFace**
- 텍스트 임베딩: **Claude API** (인생 프로필 유사도)
- 번역: **DeepL API** (1순위) → **Google Translate API** (fallback)

---

## 폴더 구조

```
doppel/
├── app/                    # Flutter 앱
│   ├── lib/
│   │   ├── main.dart
│   │   ├── core/
│   │   │   ├── constants/      # 상수 (colors, strings, api_urls)
│   │   │   ├── theme/          # 앱 테마 설정
│   │   │   ├── router/         # GoRouter 라우팅
│   │   │   └── utils/          # 유틸리티 함수
│   │   ├── data/
│   │   │   ├── models/         # 데이터 모델 (User, Match, Message 등)
│   │   │   ├── repositories/   # API 호출 레이어
│   │   │   └── services/       # 외부 서비스 (카메라, 스토리지)
│   │   ├── presentation/
│   │   │   ├── screens/        # 화면별 폴더
│   │   │   │   ├── onboarding/
│   │   │   │   ├── liveness/
│   │   │   │   ├── profile/
│   │   │   │   ├── matching/
│   │   │   │   ├── chat/
│   │   │   │   └── extras/
│   │   │   ├── widgets/        # 공통 컴포넌트
│   │   │   └── blocs/          # 상태 관리 (flutter_bloc)
│   │   └── injection/          # 의존성 주입 (GetIt)
│   ├── assets/
│   │   ├── images/
│   │   ├── animations/         # Lottie 파일
│   │   └── fonts/
│   └── test/
│
├── backend/                # FastAPI 백엔드
│   ├── app/
│   │   ├── main.py
│   │   ├── core/
│   │   │   ├── config.py       # 환경변수 설정
│   │   │   ├── security.py     # JWT, 인증
│   │   │   └── database.py     # DB 연결
│   │   ├── api/
│   │   │   ├── v1/
│   │   │   │   ├── auth.py
│   │   │   │   ├── users.py
│   │   │   │   ├── matching.py
│   │   │   │   ├── chat.py
│   │   │   │   └── extras.py
│   │   │   └── websocket.py    # WebSocket 채팅
│   │   ├── models/             # SQLAlchemy 모델
│   │   ├── schemas/            # Pydantic 스키마
│   │   ├── services/
│   │   │   ├── face_matching.py    # 얼굴 유사도 계산
│   │   │   ├── life_matching.py    # 인생 프로필 유사도
│   │   │   ├── translation.py      # AI 번역
│   │   │   ├── liveness.py         # 라이브니스 감지
│   │   │   └── notification.py     # 푸시 알림
│   │   └── utils/
│   ├── alembic/                # DB 마이그레이션
│   ├── tests/
│   └── requirements.txt
│
├── PRD.md                  # 제품 요구사항 정의서
├── UIUX_SPEC.md            # UI/UX 작업지시서
└── CLAUDE.md               # 이 파일
```

---

## 핵심 개발 규칙

### 공통
- 모든 커밋 메시지: `[영역] 동사 + 내용` 형식
  - 예: `[flutter] feat: 스와이프 카드 컴포넌트 추가`
  - 예: `[backend] fix: 매칭 유사도 계산 버그 수정`
- 환경변수는 절대 하드코딩 금지 → `.env` 파일 사용
- API 키, 시크릿 키는 코드에 절대 포함 금지

### Flutter 규칙
- 상태관리: **flutter_bloc** (BLoC 패턴) 사용
- 라우팅: **GoRouter** 사용
- 의존성 주입: **GetIt** 사용
- 네트워크: **Dio** 사용
- 이미지 캐싱: **cached_network_image** 사용
- 애니메이션: Lottie 파일 우선, 필요 시 Flutter 네이티브 애니메이션
- 모든 텍스트는 다국어 지원 고려 (`flutter_localizations`)
- 컬러는 `AppColors` 상수에서만 참조
- 반드시 다크모드 고려

### 백엔드 규칙
- 모든 API 응답은 표준 형식 준수:
  ```json
  {
    "success": true,
    "data": {},
    "message": "성공",
    "error": null
  }
  ```
- 에러 응답:
  ```json
  {
    "success": false,
    "data": null,
    "message": "에러 메시지",
    "error": { "code": "ERROR_CODE", "detail": "..." }
  }
  ```
- 모든 엔드포인트 JWT 인증 필수 (공개 엔드포인트 명시적 예외 처리)
- 페이지네이션: cursor 기반 페이지네이션 사용
- 얼굴 관련 데이터: 암호화 저장 필수
- DB 쿼리: N+1 문제 반드시 방지 (eager loading 활용)

---

## 주요 기능 구현 가이드

### 1. 라이브니스 감지

```
구현 우선순위:
1. AWS Rekognition Face Liveness 세션 생성 (백엔드)
2. Flutter에서 카메라 스트림 → AWS로 전송
3. 결과 수신 후 인증 상태 업데이트

주의사항:
- 매번 다른 미션 조합 (랜덤화 필수)
- 3회 실패 시 10분 타임아웃
- 성공 결과는 JWT에 liveness_verified: true 포함
```

### 2. 얼굴 매칭 알고리즘

```
페이스 DNA 계산:
1. 사진 업로드 시 AWS Rekognition으로 얼굴 임베딩 벡터 추출
2. 벡터를 PostgreSQL (pgvector 확장) 또는 Redis에 캐싱
3. 매칭 요청 시 코사인 유사도로 상위 N명 추출
4. 부분 특징(눈, 코, 미소) 가중치 추가 반영

라이프 DNA 계산:
1. 수치형: 정규화 후 유클리드 거리
2. 경험형: Jaccard 유사도
3. 서술형: Claude API 임베딩 → 코사인 유사도

종합 도플갱어 지수:
face_score * face_weight + life_score * life_weight
(face_weight + life_weight = 1.0, 슬라이더 값에 따라 결정)
```

### 3. 실시간 채팅 (WebSocket)

```
연결 URL: wss://api.doppel.app/ws/chat/{room_id}
헤더: Authorization: Bearer {jwt_token}

메시지 형식:
{
  "type": "message" | "typing" | "read" | "translate_request",
  "payload": { ... }
}

번역 요청:
{
  "type": "translate_request",
  "payload": {
    "message_id": "uuid",
    "target_language": "ko"
  }
}
```

### 4. AI 번역 처리

```
우선순위:
1. DeepL API 호출
2. 실패 시 Google Translate API fallback
3. Premium: Claude API로 뉘앙스 보존 번역 추가

캐싱: 동일 텍스트 + 동일 언어 조합 Redis에 1시간 캐싱
```

### 5. 구독 및 결제

```
결제 처리:
- iOS: StoreKit 2 (In-App Purchase)
- Android: Google Play Billing Library
- 결제 검증: 백엔드에서 영수증 검증 필수 (클라이언트 검증 신뢰 금지)

구독 상태:
- user.subscription_tier: "free" | "plus" | "premium"
- 기능 접근 제어: 백엔드 API에서 tier 확인 후 응답
```

---

## 환경 변수 목록

### 백엔드 `.env`
```
DATABASE_URL=postgresql://...
REDIS_URL=redis://...
JWT_SECRET=...
JWT_EXPIRE_HOURS=24

AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
AWS_REGION=ap-northeast-2
S3_BUCKET_NAME=doppel-media

ANTHROPIC_API_KEY=...
DEEPL_API_KEY=...
GOOGLE_TRANSLATE_API_KEY=...

REKOGNITION_COLLECTION_ID=doppel-faces
APNS_KEY_ID=...
FCM_SERVER_KEY=...
```

### Flutter `.env`
```
API_BASE_URL=https://api.doppel.app
WS_BASE_URL=wss://api.doppel.app
```

---

## API 엔드포인트 목록

### 인증
| Method | Path | 설명 |
|--------|------|------|
| POST | `/api/v1/auth/register` | 회원가입 |
| POST | `/api/v1/auth/login` | 로그인 |
| POST | `/api/v1/auth/refresh` | 토큰 갱신 |
| POST | `/api/v1/auth/liveness/session` | 라이브니스 세션 생성 |
| POST | `/api/v1/auth/liveness/verify` | 라이브니스 결과 검증 |

### 프로필
| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/v1/users/me` | 내 프로필 조회 |
| PUT | `/api/v1/users/me` | 프로필 수정 |
| POST | `/api/v1/users/me/photos` | 사진 업로드 |
| PUT | `/api/v1/users/me/life-profile` | 인생 프로필 저장 |

### 매칭
| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/v1/matching/cards` | 매칭 카드 목록 조회 |
| POST | `/api/v1/matching/swipe` | 스와이프 결과 저장 |
| GET | `/api/v1/matching/matches` | 매칭된 목록 |

### 채팅
| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/v1/chat/rooms` | 채팅방 목록 |
| GET | `/api/v1/chat/rooms/{id}/messages` | 메시지 히스토리 |
| POST | `/api/v1/chat/translate` | 번역 요청 |
| WS | `/ws/chat/{room_id}` | 실시간 채팅 |

### 안전 기능
| Method | Path | 설명 |
|--------|------|------|
| POST | `/api/v1/users/{id}/report` | 사용자 신고 |
| POST | `/api/v1/users/{id}/block` | 사용자 차단 |
| DELETE | `/api/v1/users/{id}/block` | 차단 해제 |
| GET | `/api/v1/users/me/blocks` | 내 차단 목록 |
| DELETE | `/api/v1/users/me` | 계정 삭제 (soft delete + 30일 완전 삭제 스케줄) |

### 부가기능
| Method | Path | 설명 |
|--------|------|------|
| GET | `/api/v1/extras/face-report` | 얼굴 분석 리포트 |
| GET | `/api/v1/extras/celebrity-match` | 유명인 도플갱어 |
| GET | `/api/v1/extras/heatmap` | 세계 히트맵 데이터 |

---

## 중요한 UX 규칙 (개발 시 반드시 준수)

1. **번역 기능은 모든 플랜에서 무료** — 어떤 상황에서도 번역 기능에 구독 게이트 걸지 말 것
2. **채팅창 내 광고 절대 금지** — 채팅 화면에서는 어떤 광고도 표시하지 말 것
3. **라이브니스 실패 메시지는 친절하게** — 실패 사유를 명확하게, 재시도를 격려하는 톤
4. **매칭 성공 순간은 최대한 감동적으로** — 애니메이션 품질 타협 금지
5. **업셀링은 감정이 올라간 순간에만** — 매칭 직후, 일일 제한 도달 시 (평상시 배너 남발 금지)
6. **도플갱어 % 는 항상 명확하게** — 흐릿하게 처리할 경우 반드시 업그레이드 유도 문구와 함께

---

## 현재 개발 단계

**MVP 1차 목표 (현재 집중)**:
- [ ] Flutter 프로젝트 초기 설정 + 라우팅
- [ ] 온보딩 화면 (가입/로그인)
- [ ] 라이브니스 감지 화면
- [ ] 프로필 설정 화면 (사진 + 신체정보)
- [ ] 매칭 카드 스와이프 UI
- [ ] FastAPI 백엔드 기초 세팅
- [ ] 얼굴 임베딩 + 기본 매칭 API
- [ ] 채팅 기본 구현 (WebSocket)
- [ ] DeepL 번역 연동

**2차 목표 (MVP 이후)**:
- [ ] 인생 프로필 매칭
- [ ] 매칭 슬라이더
- [ ] 구독/결제 연동
- [ ] 광고 연동
- [ ] 얼굴 분석 리포트
- [ ] 유명인 도플갱어
- [ ] 세계 히트맵
- [ ] 뱃지 시스템

---

## 로컬 개발 환경 세팅

### 필요 도구
- Flutter 3.19+ (`flutter --version` 확인)
- Python 3.11+
- Docker Desktop (PostgreSQL + Redis 컨테이너)
- AWS CLI (Rekognition, S3 로컬 테스트용)

### 백엔드 시작
```bash
# 1. 인프라 실행
docker compose up -d   # PostgreSQL + Redis

# 2. 가상환경 + 의존성
cd backend
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# 3. 환경변수
cp .env.example .env   # 값 직접 채워넣기

# 4. DB 마이그레이션
alembic upgrade head

# 5. 서버 실행
uvicorn app.main:app --reload --port 8000
```

### Flutter 앱 시작
```bash
cd app
flutter pub get
# .env 파일에 API_BASE_URL=http://localhost:8000 설정
flutter run
```

### docker-compose.yml (최소 구성)
```yaml
services:
  postgres:
    image: pgvector/pgvector:pg16
    environment:
      POSTGRES_DB: doppel
      POSTGRES_USER: doppel
      POSTGRES_PASSWORD: doppel
    ports: ["5432:5432"]
  redis:
    image: redis:7-alpine
    ports: ["6379:6379"]
```

---

## 테스트 전략

### 백엔드 (pytest)
```bash
cd backend
pytest tests/ -v                    # 전체 테스트
pytest tests/unit/ -v               # 단위 테스트만
pytest tests/integration/ -v        # 통합 테스트만 (DB 필요)
pytest --cov=app --cov-report=term  # 커버리지 확인
```

- **단위 테스트** (`tests/unit/`): 유사도 계산 로직, 번역 fallback 로직, JWT 처리
- **통합 테스트** (`tests/integration/`): API 엔드포인트 전체 플로우 (실제 DB 사용, mock 금지)
- **목표 커버리지**: 핵심 서비스 레이어 80% 이상
- AWS Rekognition / DeepL 등 외부 API는 테스트 시 mock 처리 (실제 과금 방지)

### Flutter (flutter_test)
```bash
cd app
flutter test                         # 전체 테스트
flutter test test/unit/              # 단위 (BLoC, Repository)
flutter test test/widget/            # 위젯 테스트
flutter drive --target=test/e2e/     # E2E (에뮬레이터 필요)
```

- **BLoC 테스트**: `bloc_test` 패키지 사용, 각 BLoC 이벤트/상태 전환 검증
- **위젯 테스트**: 스와이프 카드, 번역 버튼, 매칭 성공 팝업
- **골든 테스트**: 주요 화면 스크린샷 비교 (시각 회귀 방지)

---

## 에러 모니터링

### 도구 선택
- **Flutter**: Firebase Crashlytics (크래시 리포트) + Firebase Performance (화면 로딩 시간)
- **백엔드**: Sentry (Python SDK) — 예외 추적, 슬로우 쿼리 알림

### 백엔드 Sentry 설정
```python
# app/main.py
import sentry_sdk
sentry_sdk.init(
    dsn=settings.SENTRY_DSN,
    environment=settings.ENV,  # "development" | "production"
    traces_sample_rate=0.2,    # 20% 트랜잭션 샘플링
)
```

### 환경변수 추가
```
# backend/.env
SENTRY_DSN=https://...@sentry.io/...
ENV=development
```

---

## API Rate Limiting

| 엔드포인트 | 제한 | 기준 |
|-----------|------|------|
| POST `/auth/register` | 5회/시간 | IP 기반 |
| POST `/auth/login` | 10회/시간 | IP 기반 |
| POST `/matching/swipe` | 플랜별 일일 한도 | 사용자 기반 |
| POST `/auth/liveness/verify` | 3회 시도 후 10분 잠금 | 사용자 기반 |
| POST `/users/me/photos` | 10회/시간 | 사용자 기반 |
- 구현: `slowapi` 라이브러리 (FastAPI용 rate limiter)
- 초과 시 응답: HTTP 429 + `Retry-After` 헤더

---

## 보안 체크리스트

- [ ] 모든 API 엔드포인트 HTTPS 강제 (HTTP → HTTPS 리다이렉트)
- [ ] JWT 시크릿 최소 256비트 랜덤 값 사용
- [ ] SQL Injection 방지: ORM(SQLAlchemy) 파라미터 바인딩만 사용, raw query 금지
- [ ] S3 버킷 퍼블릭 접근 차단, Presigned URL로만 접근
- [ ] 얼굴 임베딩 벡터 DB 저장 시 컬럼 레벨 암호화 (`pgcrypto`)
- [ ] CORS: 허용 origin 명시적 화이트리스트 (wildcard `*` 금지)
- [ ] 파일 업로드: 허용 확장자(jpg, png, webp) 및 최대 크기(10MB) 서버사이드 검증
- [ ] WebSocket 연결 시 JWT 검증 필수 (연결 수립 전)

---

## 참고 문서

- PRD: `PRD.md`
- UI/UX 상세: `UIUX_SPEC.md`
- Flutter Docs: https://docs.flutter.dev
- FastAPI Docs: https://fastapi.tiangolo.com
- DeepL API: https://www.deepl.com/docs-api
- AWS Rekognition: https://docs.aws.amazon.com/rekognition
- Claude API: https://docs.anthropic.com
