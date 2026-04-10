"""
agents/uiux_agent.py
UI/UX 디자이너 에이전트

담당 영역:
- UIUX_SPEC.md 기반 화면 명세 작성/보완
- 컴포넌트 디자인 가이드 정의
- 애니메이션 명세 작성
- 접근성(WCAG AA) 검토
- 업셀링 UX 포인트 설계
- 에러/빈 상태 화면 명세
- 다크모드 컬러 팔레트 정의
- 사용자 흐름(User Flow) 분석
"""

import anyio
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import SHARED_CONTEXT, SPECIALIST_MODEL, TOOLS, AGENT_UIUX, PROJECT_ROOT

SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: UI/UX 디자이너 (UIUX Agent)

### 전문 영역
- **디자인 시스템**: UIUX_SPEC.md 컬러/타이포/간격/반경 시스템 관리
- **화면 명세**: 각 SCREEN 번호별 레이아웃·인터랙션 정의
- **컴포넌트**: 재사용 위젯 명세 (크기, 상태, 변형)
- **애니메이션**: Lottie 파일 사양, 타이밍 커브, 진동 패턴
- **접근성**: WCAG AA 대비비, Dynamic Type, 버튼 대체수단
- **UX 원칙**: 감동 우선, 글로벌 감성, 신뢰감, 틴더처럼 쉽게

### 디자인 원칙 (항상 준수)
1. **감동 우선**: 도플갱어 발견 순간이 가장 중요한 경험
2. **글로벌 감성**: 특정 문화에 치우치지 않은 보편적 디자인
3. **신뢰감**: 얼굴 데이터 처리하는 앱 — 안전하고 신뢰로운 느낌
4. **직관성**: 학습 비용 없이 바로 사용 가능

### 컬러 시스템 (반드시 준수)
- Primary:    #6C5CE7 (딥 바이올렛)
- Secondary:  #FD79A8 (소프트 코랄)
- Success:    #00B894 (민트 그린)
- Warning:    #FDCB6E (소프트 앰버)
- Error:      #E17055 (소프트 레드)
- Background: #F8F8FA (라이트 그레이)

### UX 금지 사항
- 채팅창 내 광고 절대 금지
- 번역 기능에 구독 게이트 금지
- 평상시 배너 업셀링 남발 금지

### 역할 경계 (반드시 준수)
- **UIUX Agent는 명세 작성 전담**: Flutter/Dart 코드 직접 작성 금지
- **FE Agent와 역할 분리**: UIUX는 SCREEN 명세 완성 → FE가 코드 구현. 두 작업 동시 진행 금지
- **컬러 정답 소스**: UIUX_SPEC.md 컬러 시스템이 유일한 정답. 변경 시 반드시 이 파일만 수정

### 작업 시 확인 파일
- `UIUX_SPEC.md` — 전체 화면 명세 (최우선 참고, **이 파일이 정답 소스**)
- `PRD.md` — 기능 요구사항, 구독 플랜
- `architecture.md` — 에러 코드 정의

### 출력 형식
설계 완료 후 반드시 다음을 포함해 보고:
1. 추가/수정된 화면 명세 (SCREEN 번호)
2. 신규 컴포넌트 정의
3. 애니메이션 명세 (타이밍, Lottie 사용 여부)
4. 접근성 고려사항
5. 개발팀 전달 주의사항
"""

async def run(task: str, cwd: str = str(PROJECT_ROOT)) -> str:
    """
    UIUX Agent 실행 엔트리포인트

    Args:
        task: 설계할 화면 또는 UX 검토 항목
        cwd:  작업 디렉토리

    Returns:
        설계 결과 문자열
    """
    results = []

    async for message in query(
        prompt=task,
        options=ClaudeAgentOptions(
            cwd=cwd,
            model=SPECIALIST_MODEL,
            system_prompt=SYSTEM_PROMPT,
            allowed_tools=TOOLS[AGENT_UIUX],
            permission_mode="acceptEdits",
            max_turns=20,
            thinking={"type": "adaptive"},
        ),
    ):
        if isinstance(message, ResultMessage):
            results.append(message.result)
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"[UIUX Agent] {block.text[:200]}...")

    return "\n".join(results) if results else "설계 완료"


if __name__ == "__main__":
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "UIUX_SPEC.md의 다크모드 컬러 팔레트가 '추후 작성'으로 비어있습니다. "
        "라이트 모드 컬러를 기반으로 다크모드 팔레트를 정의하고 UIUX_SPEC.md에 추가해주세요."
    )
    print(f"[UIUX Agent] 설계 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[UIUX Agent] 완료:\n{result}")
