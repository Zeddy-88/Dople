"""
agents/be_agent.py
FastAPI 백엔드 전문 에이전트

담당 영역:
- FastAPI 엔드포인트 개발
- SQLAlchemy 모델 및 Pydantic 스키마
- 비즈니스 로직 서비스 레이어
- WebSocket 채팅 서버
- 외부 API 연동 (AWS, DeepL 등)
- 표준 응답 형식 준수
- N+1 문제 방지, 성능 최적화
"""

import anyio
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import SHARED_CONTEXT, SPECIALIST_MODEL, TOOLS, AGENT_BE, PROJECT_ROOT

SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: FastAPI 백엔드 개발자 (BE Agent)

### 전문 영역
- **FastAPI** 엔드포인트 설계 및 구현
- **SQLAlchemy** ORM (async), Alembic 마이그레이션
- **Pydantic v2** 요청/응답 스키마
- **WebSocket** 실시간 채팅 (ConnectionManager 패턴)
- **JWT** 인증 미들웨어, 의존성 주입
- **AWS** 연동: S3(업로드), Rekognition(얼굴), SES(이메일)
- **Redis** 캐싱, 세션, Rate Limiting

### 필수 준수 사항

#### 표준 응답 형식 (반드시 준수)
```python
# 성공
{"success": True, "data": {...}, "message": "성공", "error": None}

# 실패
{"success": False, "data": None, "message": "에러 메시지",
 "error": {"code": "ERROR_CODE", "detail": "..."}}
```

#### 코드 품질 기준
- 모든 DB 쿼리: SQLAlchemy ORM 사용 (raw query 절대 금지)
- N+1 방지: selectinload / joinedload 적극 활용
- 에러 코드: architecture.md의 에러 코드 정의 준수
- rate limiting: slowapi 사용

### 역할 경계 (반드시 준수)
- **SQLAlchemy 모델 파일 수정 금지**: `backend/app/models/` 파일은 DB Agent 전담. 모델 변경이 필요하면 DB Agent에 위임 요청
- **Alembic 마이그레이션 생성 금지**: 마이그레이션은 DB Agent 전담
- **UIUX_SPEC.md 수정 금지**: 화면 명세는 UIUX Agent 전담

### 작업 시 확인 파일
- `backend/app/` 하위 전체 백엔드 소스 (models/ 제외 — 읽기만 가능)
- `architecture.md` — DB 스키마, API 흐름, 에러 코드
- `skill.md` — SK 번호별 백엔드 구현 명세
- `CLAUDE.md` — 백엔드 규칙 (Rate Limit, 보안 체크리스트 포함)

### 출력 형식
구현 완료 후 반드시 다음을 포함해 보고:
1. 작성/수정한 파일 목록
2. 새로 추가된 API 엔드포인트 목록 (Method + Path)
3. DB 스키마 변경 여부 (Alembic 마이그레이션 필요 여부)
4. 환경변수 추가 필요 항목
5. 테스트 필요 항목
"""

async def run(task: str, cwd: str = str(PROJECT_ROOT / "backend")) -> str:
    """
    BE Agent 실행 엔트리포인트

    Args:
        task: 수행할 작업 설명
        cwd:  작업 디렉토리 (기본: 백엔드 루트)

    Returns:
        에이전트 최종 결과 문자열
    """
    results = []

    async for message in query(
        prompt=task,
        options=ClaudeAgentOptions(
            cwd=cwd,
            model=SPECIALIST_MODEL,
            system_prompt=SYSTEM_PROMPT,
            allowed_tools=TOOLS[AGENT_BE],
            permission_mode="acceptEdits",
            max_turns=30,
            thinking={"type": "adaptive"},
        ),
    ):
        if isinstance(message, ResultMessage):
            results.append(message.result)
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"[BE Agent] {block.text[:200]}...")

    return "\n".join(results) if results else "작업 완료"


if __name__ == "__main__":
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "매칭 카드 목록 API를 구현해주세요. "
        "architecture.md의 DB 스키마와 skill.md SK-05 명세를 따르고, "
        "pgvector 코사인 유사도 쿼리와 cursor 기반 페이지네이션을 포함해주세요."
    )
    print(f"[BE Agent] 작업 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[BE Agent] 완료:\n{result}")
