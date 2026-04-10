# architecture.md — Doppel 시스템 아키텍처

> 서비스 전체 구조, 데이터베이스 스키마, 인프라 구성, 데이터 흐름을 정의합니다.

---

## 1. 전체 시스템 구조

```
┌─────────────────────────────────────────────────────────┐
│                    클라이언트                             │
│  ┌──────────────┐          ┌──────────────┐             │
│  │  Flutter iOS │          │ Flutter Android│             │
│  └──────┬───────┘          └──────┬────────┘             │
└─────────┼────────────────────────┼───────────────────────┘
          │ HTTPS / WSS            │
┌─────────┼────────────────────────┼───────────────────────┐
│         ▼          CDN          ▼                        │
│    ┌──────────┐         ┌──────────────┐                 │
│    │ API GW   │         │ CloudFront   │  (이미지 CDN)   │
│    │ (Nginx)  │         │   + S3       │                 │
│    └────┬─────┘         └──────────────┘                 │
│         │                                                │
│    ┌────▼───────────────────────────────┐                │
│    │          FastAPI 서버               │                │
│    │  ┌────────┐ ┌──────────┐           │                │
│    │  │REST API│ │WebSocket │           │                │
│    │  └───┬────┘ └────┬─────┘           │                │
│    │      │           │                 │                │
│    │  ┌───▼───────────▼──────────────┐  │                │
│    │  │        Service Layer         │  │                │
│    │  │  FaceMatching | Translation  │  │                │
│    │  │  Liveness | Moderation       │  │                │
│    │  │  Notification | LifeMatching │  │                │
│    │  └───────────────┬──────────────┘  │                │
│    └──────────────────┼─────────────────┘                │
│                       │                                  │
│         ┌─────────────┼─────────────────┐               │
│         ▼             ▼                 ▼               │
│   ┌──────────┐  ┌──────────┐   ┌───────────────┐       │
│   │PostgreSQL│  │  Redis   │   │  외부 서비스   │       │
│   │+pgvector │  │(캐시/세션)│   │  AWS Rekognition│      │
│   └──────────┘  └──────────┘   │  DeepL / Claude│       │
│                                │  FCM / APNs    │       │
│                                └───────────────┘       │
└─────────────────────────────────────────────────────────┘
```

---

## 2. 데이터베이스 스키마

### 2.1 users

```sql
CREATE TABLE users (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    apple_sub       VARCHAR(255) UNIQUE,          -- Apple 소셜 로그인 ID
    google_sub      VARCHAR(255) UNIQUE,          -- Google 소셜 로그인 ID
    email           VARCHAR(255) UNIQUE,
    display_name    VARCHAR(100),
    subscription_tier VARCHAR(20) DEFAULT 'free', -- 'free' | 'plus' | 'premium'
    subscription_expires_at TIMESTAMPTZ,
    liveness_verified     BOOLEAN DEFAULT FALSE,
    liveness_verified_at  TIMESTAMPTZ,
    liveness_expires_at   TIMESTAMPTZ,            -- 재인증 만료일 (Free=30일, Plus=90일, Premium=180일)
    fcm_token       VARCHAR(512),                 -- 푸시 알림 토큰
    apns_token      VARCHAR(512),
    is_active       BOOLEAN DEFAULT TRUE,
    is_deleted      BOOLEAN DEFAULT FALSE,        -- 소프트 삭제
    deleted_at      TIMESTAMPTZ,
    created_at      TIMESTAMPTZ DEFAULT NOW(),
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### 2.2 user_profiles (신체 정보)

```sql
CREATE TABLE user_profiles (
    user_id         UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    height_cm       SMALLINT,
    weight_kg       SMALLINT,
    hair_color      VARCHAR(50),   -- 'black' | 'brown' | 'blonde' | 'red' | 'gray' | 'white' | 'other'
    eye_color       VARCHAR(50),   -- 'brown' | 'black' | 'blue' | 'green' | 'gray' | 'hazel'
    birth_year      SMALLINT,
    nationality     VARCHAR(10),   -- ISO 3166-1 alpha-2 코드
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### 2.3 user_photos

```sql
CREATE TABLE user_photos (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    s3_key          VARCHAR(512) NOT NULL,
    cdn_url         VARCHAR(512) NOT NULL,
    is_primary      BOOLEAN DEFAULT FALSE,        -- 대표 사진
    sort_order      SMALLINT DEFAULT 0,
    moderation_status VARCHAR(20) DEFAULT 'approved', -- 'approved' | 'rejected' | 'review'
    created_at      TIMESTAMPTZ DEFAULT NOW()
);
```

### 2.4 face_embeddings

```sql
-- pgvector 확장 필요: CREATE EXTENSION IF NOT EXISTS vector;
CREATE TABLE face_embeddings (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id         UUID NOT NULL UNIQUE REFERENCES users(id) ON DELETE CASCADE,
    embedding       vector(128) NOT NULL,          -- Rekognition 얼굴 벡터 (128차원)
    rekognition_face_id VARCHAR(255),             -- Rekognition 내부 ID
    updated_at      TIMESTAMPTZ DEFAULT NOW()
);

-- 벡터 유사도 검색용 HNSW 인덱스
CREATE INDEX ON face_embeddings USING hnsw (embedding vector_cosine_ops)
    WITH (m = 16, ef_construction = 64);
```

### 2.5 life_profiles (인생 프로필)

```sql
CREATE TABLE life_profiles (
    user_id             UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    birth_year          SMALLINT,
    sibling_order       VARCHAR(20),    -- 'first' | 'second' | 'third_plus' | 'only'
    academic_level      VARCHAR(10),    -- 'high' | 'mid' | 'low' | 'na'
    job_category        VARCHAR(30),    -- 'student' | 'employed' | 'startup' | 'freelance' | 'other'
    -- 경험형 (있다/없다)
    exp_study_abroad    BOOLEAN,
    exp_immigration     BOOLEAN,
    exp_startup         BOOLEAN,
    exp_burnout         BOOLEAN,
    exp_divorce         BOOLEAN,
    exp_bereavement     BOOLEAN,
    exp_major_illness   BOOLEAN,
    exp_religion_change BOOLEAN,
    -- 서술형 (암호화 저장)
    narrative_q1        TEXT,           -- pgcrypto로 암호화
    narrative_q2        TEXT,
    narrative_q3        TEXT,
    narrative_q4        TEXT,
    -- AI 임베딩 (사전 계산)
    narrative_embedding vector(1536),  -- Claude 임베딩 벡터
    -- 공개 범위
    privacy_settings    JSONB DEFAULT '{}',
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
```

### 2.6 swipes

```sql
CREATE TABLE swipes (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    action      VARCHAR(10) NOT NULL,  -- 'like' | 'pass'
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE (user_id, target_id)
);

CREATE INDEX ON swipes (user_id, created_at DESC);
```

### 2.7 matches

```sql
CREATE TABLE matches (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    user_id_a       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    user_id_b       UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    face_score      FLOAT NOT NULL,     -- 0.0 ~ 1.0
    life_score      FLOAT,              -- NULL = 인생 프로필 미작성
    total_score     FLOAT NOT NULL,     -- 종합 도플갱어 지수
    matched_at      TIMESTAMPTZ DEFAULT NOW(),
    CHECK (user_id_a < user_id_b)      -- 중복 방지 (항상 a < b)
);

CREATE UNIQUE INDEX ON matches (user_id_a, user_id_b);
```

### 2.8 chat_rooms & messages

```sql
CREATE TABLE chat_rooms (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    match_id    UUID NOT NULL UNIQUE REFERENCES matches(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ DEFAULT NOW()
);

CREATE TABLE messages (
    id              UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    room_id         UUID NOT NULL REFERENCES chat_rooms(id) ON DELETE CASCADE,
    sender_id       UUID NOT NULL REFERENCES users(id) ON DELETE SET NULL,
    content         TEXT NOT NULL,
    message_type    VARCHAR(20) DEFAULT 'text',  -- 'text' | 'image'
    is_read         BOOLEAN DEFAULT FALSE,
    created_at      TIMESTAMPTZ DEFAULT NOW()
);

CREATE INDEX ON messages (room_id, created_at DESC);
```

### 2.9 blocks & reports

```sql
CREATE TABLE blocks (
    user_id     UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    blocked_id  UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    created_at  TIMESTAMPTZ DEFAULT NOW(),
    PRIMARY KEY (user_id, blocked_id)
);

CREATE TABLE reports (
    id          UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    reporter_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    target_id   UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    reason      VARCHAR(50) NOT NULL,
    status      VARCHAR(20) DEFAULT 'pending',  -- 'pending' | 'reviewed' | 'dismissed'
    created_at  TIMESTAMPTZ DEFAULT NOW()
);
```

### 2.10 user_notification_settings

```sql
CREATE TABLE user_notification_settings (
    user_id             UUID PRIMARY KEY REFERENCES users(id) ON DELETE CASCADE,
    match_success       BOOLEAN DEFAULT TRUE,
    new_message         BOOLEAN DEFAULT TRUE,
    daily_card_refresh  BOOLEAN DEFAULT FALSE,
    badge_earned        BOOLEAN DEFAULT TRUE,
    anniversary         BOOLEAN DEFAULT TRUE,
    updated_at          TIMESTAMPTZ DEFAULT NOW()
);
```

---

## 3. Redis 키 설계

| 키 패턴 | TTL | 용도 |
|---------|-----|------|
| `session:{user_id}` | JWT 만료시간 | 세션 캐시 |
| `liveness_lock:{user_id}` | 600s (10분) | 라이브니스 잠금 |
| `liveness_attempt:{user_id}` | 600s | 실패 카운트 |
| `swipe_count:{user_id}:{YYYY-MM-DD}` | 자정까지 | 일일 스와이프 카운트 |
| `translate:{text_hash}:{lang}` | 3600s (1시간) | 번역 캐시 |
| `ws_connections:{room_id}` | 인메모리 | WebSocket 연결 목록 |
| `face_embedding:{user_id}` | 3600s | 임베딩 벡터 캐시 |

---

## 4. API 데이터 흐름

### 4.1 매칭 카드 요청 흐름

```
클라이언트 GET /api/v1/matching/cards?limit=10
  │
  ├─ JWT 검증 (미들웨어)
  ├─ 플랜 확인 (구독 tier)
  ├─ Redis: face_embedding:{user_id} 캐시 조회
  │         미스 → PostgreSQL face_embeddings 로드 → Redis 저장
  ├─ PostgreSQL: 코사인 유사도 쿼리 (pgvector)
  │         - 이미 스와이프한 유저 제외
  │         - 차단 유저 제외
  │         - 상위 50명 추출
  ├─ FaceMatchingAgent: 부분 특징 가중치 적용
  ├─ 커서 기반 페이지네이션 적용
  └─ 응답: { success, data: { cards: [...], next_cursor } }
```

### 4.2 실시간 채팅 흐름

```
클라이언트 A  WebSocket 연결 → /ws/chat/{room_id}
  │
  ├─ JWT 검증 (연결 수립 시)
  ├─ room_id 접근 권한 확인 (matches 테이블)
  ├─ ConnectionManager: 연결 등록
  │
  │  클라이언트 A가 메시지 전송
  ├─ 메시지 수신
  ├─ messages 테이블 INSERT (비동기)
  ├─ 같은 room의 모든 연결에 broadcast
  │    └─ 클라이언트 B 수신
  ├─ 클라이언트 B가 오프라인 시 → FCM/APNs 푸시 발송
  └─ 클라이언트 A에 확인 메시지 (confirmed)
```

### 4.3 번역 요청 흐름

```
클라이언트 POST /api/v1/chat/translate
  { text, target_language, message_id }
  │
  ├─ Redis 캐시 조회 (key: translate:{hash}:{lang})
  │   ├─ 히트 → 즉시 반환 (engine_used: "cache")
  │   └─ 미스 → 계속
  ├─ DeepL API 호출
  │   ├─ 성공 → Redis 저장 → 반환
  │   └─ 실패 (429/5xx)
  │       └─ Google Translate API 호출
  │           ├─ 성공 → Redis 저장 → 반환
  │           └─ 실패 → Premium이면 Claude API / 일반이면 에러 반환
```

---

## 5. Flutter 앱 아키텍처

```
lib/
├── main.dart
├── injection/
│   └── injection.dart          # GetIt 의존성 등록
├── core/
│   ├── constants/
│   │   ├── app_colors.dart     # UIUX_SPEC 컬러 시스템
│   │   ├── app_strings.dart    # 다국어 키 상수
│   │   └── api_urls.dart       # 엔드포인트 상수
│   ├── theme/
│   │   └── app_theme.dart      # MaterialTheme (라이트/다크)
│   ├── router/
│   │   └── app_router.dart     # GoRouter 라우트 정의
│   └── utils/
│       ├── jwt_storage.dart    # flutter_secure_storage 래퍼
│       └── image_utils.dart    # 이미지 압축/크롭 유틸
├── data/
│   ├── models/
│   │   ├── user.dart
│   │   ├── match.dart
│   │   ├── message.dart
│   │   └── translation.dart
│   ├── repositories/
│   │   ├── auth_repository.dart
│   │   ├── matching_repository.dart
│   │   ├── chat_repository.dart
│   │   └── profile_repository.dart
│   └── services/
│       ├── websocket_service.dart
│       └── notification_service.dart
└── presentation/
    ├── screens/
    │   ├── onboarding/         # SCREEN-001~003
    │   ├── liveness/           # SCREEN-010~012
    │   ├── profile/            # SCREEN-020~025
    │   ├── matching/           # SCREEN-030~033
    │   ├── chat/               # SCREEN-040~042
    │   ├── extras/             # SCREEN-050~051
    │   └── settings/           # SCREEN-060~091
    ├── widgets/
    │   ├── profile_card.dart
    │   ├── dna_bar.dart
    │   ├── translate_button.dart
    │   ├── premium_lock.dart
    │   ├── match_animation.dart
    │   ├── skeleton_loader.dart  # shimmer 스켈레톤
    │   └── report_bottom_sheet.dart
    └── blocs/
        ├── auth/               # AuthBloc
        ├── liveness/           # LivenessBloc
        ├── matching/           # MatchingBloc
        ├── chat/               # ChatBloc
        ├── profile/            # ProfilePhotoBloc, LifeProfileBloc
        └── safety/             # SafetyBloc (신고/차단)
```

### BLoC 상태 흐름 원칙
- 각 BLoC은 `Event → State` 단방향 흐름 유지
- Repository는 `abstract class`로 선언 → 테스트 시 mock 교체 가능
- 에러 상태는 반드시 `XxxError(String message)` 형태로 분리

---

## 6. 인프라 구성

### MVP 단계 (저비용 우선)

```
[DNS / SSL]
  → AWS Route 53 + ACM (무료 SSL)

[서버]
  → AWS EC2 t3.small (FastAPI, Nginx)
  → 트래픽 증가 시 t3.medium 업그레이드

[DB]
  → AWS RDS PostgreSQL 14 (db.t3.micro → db.t3.small)
  → pgvector 확장 활성화

[캐시]
  → AWS ElastiCache Redis (cache.t3.micro)

[스토리지]
  → AWS S3 (이미지) + CloudFront (CDN)

[AI / 외부 서비스]
  → AWS Rekognition (종량제)
  → DeepL API (Free 500,000자/월 → Pro 필요 시 업그레이드)
  → Anthropic Claude API (claude-haiku-4-5 사용, 저비용)
  → Firebase (FCM, Crashlytics) — 무료 티어 충분

[모니터링]
  → Sentry (에러 트래킹)
  → Firebase Performance (앱 성능)
  → AWS CloudWatch (서버/DB 메트릭)
```

### 확장 단계 (10,000 DAU 이후)

```
[서버]
  → AWS ECS Fargate (컨테이너 오토스케일링)
  → ALB (Application Load Balancer)

[DB]
  → RDS Multi-AZ (고가용성)
  → Read Replica (매칭 쿼리 분산)
  → 벡터 검색: Pinecone 또는 pgvector 전용 인스턴스 검토

[캐시]
  → ElastiCache Redis Cluster 모드

[CDN]
  → CloudFront + S3 (이미지 리사이징: Lambda@Edge)
```

---

## 7. 보안 아키텍처

```
[인증 흐름]
클라이언트 → Apple/Google 소셜 로그인 → identity_token
  → 백엔드 검증 → JWT 발급 (access: 24h, refresh: 30d)
  → flutter_secure_storage에 암호화 저장

[API 인증]
모든 요청: Authorization: Bearer {access_token}
만료 시: 자동으로 refresh_token으로 갱신 (Dio 인터셉터)

[데이터 암호화]
  - 전송: HTTPS (TLS 1.2+)
  - 저장: 서술형 텍스트 → pgcrypto AES-256
  - 얼굴 임베딩 벡터 → 컬럼 레벨 암호화
  - S3 버킷 → SSE-S3 (서버 사이드 암호화)

[접근 제어]
  - S3: 퍼블릭 접근 완전 차단, Presigned URL (5분 유효) 방식
  - RDS: VPC 내부에서만 접근 (퍼블릭 접근 비활성화)
  - Redis: VPC 내부 전용
```

---

## 8. 에러 코드 정의

| 코드 | HTTP | 설명 |
|------|------|------|
| `AUTH_INVALID_TOKEN` | 401 | JWT 만료 또는 유효하지 않음 |
| `AUTH_LIVENESS_REQUIRED` | 403 | 라이브니스 인증 필요 |
| `LIVENESS_LOCKED` | 429 | 라이브니스 실패 잠금 (10분) |
| `DAILY_LIMIT_REACHED` | 429 | 일일 스와이프 한도 초과 |
| `FACE_NOT_DETECTED` | 422 | 사진에서 얼굴 감지 실패 |
| `MODERATION_REJECTED` | 422 | 부적절한 콘텐츠 감지 |
| `SUBSCRIPTION_REQUIRED` | 403 | 해당 기능은 구독 필요 |
| `TRANSLATION_UNAVAILABLE` | 503 | 번역 서비스 일시 불가 |
| `RATE_LIMIT_EXCEEDED` | 429 | API 요청 한도 초과 |
| `USER_BLOCKED` | 403 | 차단된 사용자 |
