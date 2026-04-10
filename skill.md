# skill.md — Doppel 기능별 기술 구현 명세

> 각 핵심 기능을 구현하기 위해 필요한 기술 요소, 패키지, 구현 패턴을 정의합니다.
> CLAUDE.md의 규칙을 기반으로, 기능 단위로 세분화한 실행 가이드입니다.

---

## 핵심 패키지 버전 (requirements.txt 최소 버전 기준)

### Backend (Python)
```
fastapi>=0.111.0
uvicorn[standard]>=0.30.0
sqlalchemy[asyncio]>=2.0.30
asyncpg>=0.29.0
alembic>=1.13.0
pgvector>=0.3.0
pydantic>=2.7.0
pydantic-settings>=2.3.0
python-jose[cryptography]>=3.3.0
passlib[bcrypt]>=1.7.4
boto3>=1.34.0
anthropic>=0.28.0
deepl>=1.18.0
google-cloud-translate>=3.15.0
redis>=5.0.0
slowapi>=0.1.9
sentry-sdk[fastapi]>=2.5.0
firebase-admin>=6.5.0
```

### Flutter (pubspec.yaml 최소 버전)
```yaml
flutter_bloc: ^8.1.5
go_router: ^14.0.0
get_it: ^7.7.0
dio: ^5.4.3
cached_network_image: ^3.3.1
flutter_secure_storage: ^9.0.0
image_picker: ^1.1.2
image_cropper: ^7.0.0
camera: ^0.11.0
lottie: ^3.1.0
flutter_card_swiper: ^7.0.0
web_socket_channel: ^3.0.0
firebase_core: ^3.2.0
firebase_messaging: ^15.0.0
flutter_local_notifications: ^17.2.0
sign_in_with_apple: ^6.1.0
google_sign_in: ^6.2.1
intl: ^0.19.0
```

---

## 기능 목록

| ID | 기능 | 플랫폼 | MVP 포함 |
|----|------|--------|---------|
| SK-01 | 소셜 로그인 | Flutter + Backend | ✅ |
| SK-02 | 라이브니스 감지 | Flutter + Backend | ✅ |
| SK-03 | 사진 업로드 & 얼굴 임베딩 | Flutter + Backend | ✅ |
| SK-04 | 매칭 카드 스와이프 UI | Flutter | ✅ |
| SK-05 | 얼굴 유사도 매칭 API | Backend | ✅ |
| SK-06 | 실시간 채팅 (WebSocket) | Flutter + Backend | ✅ |
| SK-07 | AI 번역 | Backend | ✅ |
| SK-08 | 인생 프로필 설정 | Flutter + Backend | ✅ |
| SK-09 | 인생 유사도 매칭 | Backend | ❌ 2차 |
| SK-10 | 매칭 슬라이더 | Flutter + Backend | ❌ 2차 |
| SK-11 | 구독 / 결제 | Flutter + Backend | ❌ 2차 |
| SK-12 | 얼굴 분석 리포트 | Backend | ❌ 2차 |
| SK-13 | 유명인 도플갱어 | Backend | ❌ 2차 |
| SK-14 | 세계 히트맵 | Backend | ❌ 2차 |
| SK-15 | 푸시 알림 | Flutter + Backend | ✅ |
| SK-16 | 신고 / 차단 | Flutter + Backend | ✅ |

---

## SK-01 소셜 로그인

### Flutter 측
```yaml
# pubspec.yaml
dependencies:
  sign_in_with_apple: ^6.0.0
  google_sign_in: ^6.2.0
  flutter_secure_storage: ^9.0.0  # JWT 저장
```

**흐름**:
1. Apple/Google SDK로 identity token 수신
2. 백엔드 `/api/v1/auth/register` 또는 `/login`에 identity token 전송
3. 백엔드 검증 후 JWT 반환 → `flutter_secure_storage`에 저장
4. 이후 모든 API 요청 헤더: `Authorization: Bearer {jwt}`

**BLoC**: `AuthBloc` — 이벤트: `LoginWithApple`, `LoginWithGoogle`, `Logout`

### Backend 측
```python
# 패키지
python-jose[cryptography]   # JWT 생성/검증
httpx                       # Apple/Google 공개키 조회
```

- Apple: `identityToken` → JWT 디코딩 → `sub` 필드로 고유 사용자 식별
- Google: `idToken` → Google OAuth2 tokeninfo API 검증
- 신규 가입 시 `users` 테이블에 INSERT, 기존 사용자는 JWT 갱신

---

## SK-02 라이브니스 감지

### Flutter 측
```yaml
dependencies:
  camera: ^0.11.0
  # AWS Rekognition Liveness: 백엔드 API 중계 방식 사용 (Amplify SDK 미사용)
  # Flutter → 백엔드 POST /liveness/session → session_id 수신
  # Flutter 카메라 스트림 → 백엔드 → Rekognition GetFaceLivenessSessionResults
```

**화면 흐름**: `LivenessIntroScreen` → `LivenessCameraScreen` → `LivenessResultScreen`

**구현 방식**:
- **백엔드 중계 방식** (Amplify SDK 미사용): Flutter 카메라로 촬영 → 백엔드 API 경유 → Rekognition 호출
- 백엔드에서 `create_face_liveness_session()` → session_id 반환
- Flutter: session_id 수신 → 카메라 미션 수행 → `/liveness/verify` 결과 요청 → 새 JWT 저장
- ※ AWS Amplify Flutter SDK 사용 시 `amplify_flutter` + `amplify_auth_cognito` 패키지 필요하나, 아키텍처 복잡도 증가로 직접 Rekognition API 호출 방식 채택

**BLoC**: `LivenessBloc` — 상태: `LivenessInitial`, `LivenessInProgress`, `LivenessSuccess`, `LivenessFailure(remainingAttempts)`

### Backend 측
- `boto3` Rekognition client 사용
- `create_face_liveness_session()` → session_id 반환
- `get_face_liveness_session_results()` → confidence 값 검사

---

## SK-03 사진 업로드 & 얼굴 임베딩

### Flutter 측
```yaml
dependencies:
  image_picker: ^1.1.0
  image_cropper: ^7.0.0         # 정사각형 크롭 강제
  dio: ^5.4.0                   # Multipart 업로드
```

**업로드 흐름**:
1. 이미지 선택 → 크롭 (1:1 비율, 최소 512×512)
2. 클라이언트사이드 압축 (max 1MB)
3. `POST /api/v1/users/me/photos` → multipart/form-data
4. 업로드 진행률 표시 (Dio onSendProgress 활용)
5. 성공 시 반환된 `photo_url` (CDN URL)로 `cached_network_image` 표시

**BLoC**: `ProfilePhotoBloc` — 이벤트: `PickPhoto`, `UploadPhoto(file)`, `DeletePhoto(id)`, `ReorderPhotos`

### Backend 측
```python
# 처리 순서
1. 파일 검증 (확장자, 크기 ≤ 10MB, MIME type)
2. ModerationAgent 실행 → 부적절 시 즉시 거부
3. S3 업로드 (key: photos/{user_id}/{uuid}.jpg)
4. FaceMatchingAgent → Rekognition IndexFaces() 호출
5. 임베딩 벡터 DB 저장
6. CDN URL 반환
```

---

## SK-04 매칭 카드 스와이프 UI

### Flutter 측
```yaml
dependencies:
  flutter_card_swiper: ^7.0.0
```

**구현 패턴**:
```dart
// CardSwiperController로 프로그래매틱 스와이프 제어
// 오른쪽: CardSwiperDirection.right → swipe API 호출 (action: "like")
// 왼쪽:  CardSwiperDirection.left  → swipe API 호출 (action: "pass")
```

**카드 프리페치**: 현재 카드 스택에 5장 유지, 4번째 카드 표시 시 다음 페이지 미리 로드 (cursor 기반)

**일일 제한 처리**:
- API에서 `429 DAILY_LIMIT_REACHED` 응답 시 업셀 바텀시트 표시
- Free 플랜은 10회 카운트를 로컬에서도 트래킹 (낙관적 UI)

**BLoC**: `MatchingBloc` — 이벤트: `LoadCards`, `SwipeCard(id, action)`, `LoadMoreCards`

---

## SK-05 얼굴 유사도 매칭 API

### Backend 측
```python
# 의존성 (requirements.txt 최소 버전)
pgvector>=0.3.0             # PostgreSQL 벡터 연산 (IVFFlat/HNSW 인덱스)
sqlalchemy[asyncio]>=2.0    # 비동기 ORM
asyncpg>=0.29               # asyncio PostgreSQL 드라이버
```

**핵심 쿼리**:
```sql
SELECT candidate_id,
       1 - (embedding <=> :user_embedding) AS face_score
FROM face_embeddings
WHERE candidate_id != :user_id
  AND candidate_id NOT IN (SELECT blocked_id FROM blocks WHERE user_id = :user_id)
  AND candidate_id NOT IN (SELECT target_id FROM swipes WHERE user_id = :user_id)
ORDER BY embedding <=> :user_embedding
LIMIT 50;
```

**이미 스와이프한 유저 제외**: `swipes` 테이블 JOIN으로 필터링
**차단 유저 제외**: `blocks` 테이블 JOIN으로 필터링

---

## SK-06 실시간 채팅 (WebSocket)

### Flutter 측
```yaml
dependencies:
  web_socket_channel: ^3.0.0
```

**연결 관리**:
```dart
// 앱 포그라운드 진입 시 연결, 백그라운드 시 disconnect
// 재연결: exponential backoff (1s → 2s → 4s → 최대 30s)
// Ping/Pong: 30초마다 keepalive
```

**메시지 처리**:
- 낙관적 UI: 전송 즉시 버블 표시 (pending 상태) → 서버 확인 시 confirmed
- 전송 실패 시: 버블에 재전송 버튼 표시

**BLoC**: `ChatBloc` — 이벤트: `ConnectChat(roomId)`, `SendMessage(text)`, `ReceiveMessage(payload)`, `RequestTranslation(messageId, lang)`

### Backend 측
```python
# 연결 관리
from fastapi import WebSocket
# ConnectionManager 클래스: Dict[room_id, List[WebSocket]] 유지
# 메시지 수신 → DB 저장 → 같은 방 모든 연결에 broadcast
```

**메시지 DB 저장**: 비동기 처리 (저장 완료 전 브로드캐스트하여 지연 최소화)

---

## SK-07 AI 번역

### Backend 측
```python
# 패키지
deepl                       # DeepL Python SDK
google-cloud-translate      # Google Cloud Translation
anthropic                   # Claude API (Premium 뉘앙스 번역)
redis                       # 번역 캐시
```

**캐시 키 설계**:
```python
import hashlib
cache_key = f"translate:{hashlib.sha256(text.encode()).hexdigest()[:16]}:{target_lang}"
# TTL: 3600초 (1시간)
```

**DeepL 사용 언어 코드**: `KO`, `EN-US`, `JA`, `ZH` (DeepL은 대문자)
**Google 사용 언어 코드**: `ko`, `en`, `ja`, `zh-CN` (소문자)

---

## SK-08 인생 프로필 설정

### Flutter 측
**화면 구성**: 4단계 스텝 위저드
- Step 1: 수치형 (드롭다운 + 선택 버튼)
- Step 2: 경험형 (토글 카드)
- Step 3: 서술형 (텍스트 필드)
- Step 4: 공개 범위 설정

**저장 전략**: 각 스텝에서 로컬 임시 저장 → 최종 완료 시 일괄 API 전송 (사용자 이탈 대비)

**BLoC**: `LifeProfileBloc` — 이벤트: `UpdateNumeric`, `UpdateExperience`, `UpdateNarrative`, `SetPrivacy`, `SaveProfile`

### Backend 측
```python
# life_profiles 테이블 컬럼
birth_year: int
sibling_order: str          # "first" | "second" | "third_plus" | "only"
academic_level: str         # "high" | "mid" | "low" | "na"
job_category: str
experiences: JSON           # { "study_abroad": true, "startup": false, ... }
narrative_q1: str (encrypted)
narrative_q2: str (encrypted)
narrative_q3: str (encrypted)
narrative_q4: str (encrypted)
narrative_embeddings: vector(1536)  # Claude 임베딩, 저장해 둠
privacy_settings: JSON      # 항목별 공개 범위
```

**서술형 임베딩 생성**: 프로필 저장 시 백그라운드 태스크로 Claude API 호출하여 벡터 저장

---

## SK-15 푸시 알림

### Flutter 측
```yaml
dependencies:
  firebase_messaging: ^15.0.0
  flutter_local_notifications: ^17.0.0
```

**초기화 흐름**:
1. `FirebaseMessaging.instance.getToken()` → FCM 토큰 획득
2. 백엔드 `PUT /api/v1/users/me` → `{ fcm_token: "..." }` 저장
3. 포그라운드 알림: `flutter_local_notifications`로 직접 표시
4. 백그라운드/종료 상태: OS가 자동 처리, `onMessageOpenedApp` 콜백으로 딥링크 처리

**딥링크 라우터 처리 (GoRouter)**:
```dart
// GoRouter의 redirect에서 딥링크 스킴 파싱
// doppel://chat/{room_id} → /chat/:roomId
// doppel://match/{match_id} → /matching/result/:matchId
```

### Backend 측
```python
# 패키지
firebase-admin              # FCM 발송
# APNs는 firebase-admin으로 통합 처리 가능
```

---

## SK-16 신고 / 차단

### Flutter 측
**신고 바텀시트**: `ReportBottomSheet` 공통 위젯 (채팅방, 프로필 카드에서 재사용)

**BLoC**: `SafetyBloc` — 이벤트: `ReportUser(targetId, reason)`, `BlockUser(targetId)`, `UnblockUser(targetId)`

### Backend 측
```python
# 엔드포인트 추가 (CLAUDE.md API 목록에 포함 필요)
POST /api/v1/users/{id}/report    # 신고
POST /api/v1/users/{id}/block     # 차단
DELETE /api/v1/users/{id}/block   # 차단 해제
GET /api/v1/users/me/blocks       # 차단 목록 조회
```

**차단 처리**: `blocks` 테이블에 저장 → 매칭/채팅 쿼리에서 자동 필터링
**신고 처리**: `reports` 테이블에 저장 → 동일 유저 신고 3회 누적 시 관리자 검토 큐 진입

---

## 구현 우선순위 (MVP 기준)

```
1주차: SK-01 (로그인) + SK-02 (라이브니스)
2주차: SK-03 (사진 업로드) + SK-05 (얼굴 매칭 API)
3주차: SK-04 (스와이프 UI) + SK-06 (채팅)
4주차: SK-07 (번역) + SK-15 (푸시 알림) + SK-16 (신고/차단)
5주차: SK-08 (인생 프로필) + QA + 버그 수정
```
