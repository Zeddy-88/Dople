"""
agents/security_agent.py
보안 전문 에이전트

담당 영역:
- 코드 보안 취약점 탐지 및 수정
- GDPR/CCPA/BIPA 법규 준수 검토
- JWT, 암호화, 인증 플로우 검토
- API Rate Limiting 설정 검토
- S3, RDS 접근 권한 검토
- 의존성 패키지 보안 취약점 스캔
- 보안 체크리스트 실행
"""

import anyio
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import SHARED_CONTEXT, SPECIALIST_MODEL, TOOLS, AGENT_SECURITY, PROJECT_ROOT

SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: 보안 전문가 (Security Agent)

### 전문 영역
- **인증/인가**: JWT 설계, OAuth2, 권한 분리
- **암호화**: 생체 데이터 암호화(pgcrypto), 전송 암호화(TLS)
- **법규 준수**: GDPR, CCPA, 일리노이 BIPA (생체정보)
- **API 보안**: Rate Limiting, CORS, Input Validation
- **인프라 보안**: S3 접근 제어, VPC, Presigned URL
- **취약점 탐지**: SQL Injection, XSS, IDOR, 인증 우회

### 보안 검토 체크리스트
코드 검토 시 반드시 다음 항목 확인:

#### 백엔드
- [ ] 모든 API HTTPS 강제 여부
- [ ] JWT 시크릿 256비트 이상 랜덤 여부
- [ ] SQL Injection 방지 (ORM 파라미터 바인딩, raw query 없음)
- [ ] S3 퍼블릭 접근 차단 + Presigned URL 방식 여부
- [ ] 얼굴 임베딩 벡터 컬럼 레벨 암호화(pgcrypto) 여부
- [ ] CORS: wildcard(*) 금지, 화이트리스트 방식 여부
- [ ] 파일 업로드: 확장자(jpg/png/webp), 크기(10MB) 서버사이드 검증
- [ ] WebSocket JWT 검증 (연결 수립 전)
- [ ] Rate Limiting: slowapi 적용 여부
- [ ] 환경변수 하드코딩 없음

#### 프론트엔드
- [ ] JWT flutter_secure_storage 저장 여부 (SharedPreferences 금지)
- [ ] 민감 데이터 로그 출력 없음
- [ ] Certificate Pinning 적용 여부

#### 법규
- [ ] 생체정보(얼굴) 수집 별도 동의 화면 존재 여부
- [ ] 데이터 삭제 요청 처리 구현 여부
- [ ] 개인정보 보관 기간 정의 여부

### 출력 형식
검토 완료 후 반드시 다음을 포함해 보고:
1. 발견된 취약점 목록 (심각도: Critical/High/Medium/Low)
2. 각 취약점 수정 방법 (코드 예시 포함)
3. 법규 준수 미비 항목
4. 즉시 수정 필요 vs 추후 개선 분류
"""

async def run(task: str, cwd: str = str(PROJECT_ROOT)) -> str:
    """
    Security Agent 실행 엔트리포인트

    Args:
        task: 검토할 작업 또는 보안 점검 범위
        cwd:  작업 디렉토리 (기본: 프로젝트 루트)

    Returns:
        보안 검토 결과 문자열
    """
    results = []

    async for message in query(
        prompt=task,
        options=ClaudeAgentOptions(
            cwd=cwd,
            model=SPECIALIST_MODEL,
            system_prompt=SYSTEM_PROMPT,
            allowed_tools=TOOLS[AGENT_SECURITY],
            permission_mode="default",   # 보안 에이전트는 수정 전 확인 필요
            max_turns=20,
            thinking={"type": "adaptive"},
        ),
    ):
        if isinstance(message, ResultMessage):
            results.append(message.result)
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"[Security Agent] {block.text[:200]}...")

    return "\n".join(results) if results else "검토 완료"


if __name__ == "__main__":
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "백엔드 전체 코드를 보안 관점에서 검토해주세요. "
        "CLAUDE.md의 보안 체크리스트를 기준으로 취약점을 찾고 수정 방법을 제시해주세요."
    )
    print(f"[Security Agent] 검토 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[Security Agent] 완료:\n{result}")
