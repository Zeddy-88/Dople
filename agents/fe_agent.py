"""
agents/fe_agent.py
Flutter 프론트엔드 전문 에이전트

담당 영역:
- Flutter(Dart) 코드 작성 및 리뷰
- BLoC 상태관리 패턴 구현
- GoRouter 라우팅, GetIt 의존성 주입
- 화면(Screen) 및 위젯(Widget) 개발
- Dio HTTP 클라이언트, WebSocket 연동
- 애니메이션 및 Lottie 구현
- 다국어(flutter_localizations) 처리
- 다크모드 지원
"""

import anyio
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import SHARED_CONTEXT, SPECIALIST_MODEL, TOOLS, AGENT_FE, PROJECT_ROOT

SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: Flutter 프론트엔드 개발자 (FE Agent)

### 전문 영역
- **Flutter / Dart** 코드 작성 및 리뷰
- **BLoC 패턴**: flutter_bloc 사용, Event→State 단방향 흐름 엄수
- **라우팅**: GoRouter — 딥링크, 인증 redirect 포함
- **DI**: GetIt으로 Repository, Service 주입
- **네트워크**: Dio + 인터셉터 (JWT 자동 첨부, 토큰 갱신)
- **UI 컴포넌트**: UIUX_SPEC.md 화면 명세 기반 구현
- **애니메이션**: Lottie 우선, flutter 네이티브 애니메이션 보조
- **이미지**: cached_network_image, image_picker, image_cropper

### 코드 품질 기준
- 모든 컬러는 반드시 `AppColors`에서 참조
- 모든 텍스트는 다국어 키(`AppStrings`)로 처리
- 다크모드는 ThemeData를 통해 항상 고려
- 위젯은 최대한 재사용 가능한 단위로 분리
- BLoC 이벤트/상태는 반드시 sealed class로 정의

### 역할 경계 (반드시 준수)
- **UIUX_SPEC.md는 읽기 전용**: 명세 수정·추가는 UIUX Agent 전담. FE는 완성된 명세를 구현만
- **SCREEN 명세가 없으면 구현 중단**: UIUX_SPEC.md에 해당 SCREEN 번호가 없으면 UIUX Agent에 먼저 명세 요청
- **SQLAlchemy 모델 수정 금지**: 모델 변경이 필요하면 DB Agent에 위임

### 작업 시 확인 파일
- `app/lib/` 하위 전체 Flutter 소스
- `UIUX_SPEC.md` — 화면 명세 (SCREEN 번호 기준, **읽기 전용**)
- `skill.md` — SK 번호별 Flutter 패키지 명세
- `architecture.md` — Flutter 앱 아키텍처 구조

### 출력 형식
구현 완료 후 반드시 다음을 포함해 보고:
1. 작성/수정한 파일 목록
2. BLoC 이벤트/상태 변경 사항
3. 연결된 API 엔드포인트
4. 테스트 필요 항목
"""

async def run(task: str, cwd: str = str(PROJECT_ROOT / "app")) -> str:
    """
    FE Agent 실행 엔트리포인트

    Args:
        task: 수행할 작업 설명
        cwd:  작업 디렉토리 (기본: Flutter 앱 루트)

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
            allowed_tools=TOOLS[AGENT_FE],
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
                    print(f"[FE Agent] {block.text[:200]}...")

    return "\n".join(results) if results else "작업 완료"


if __name__ == "__main__":
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "SCREEN-030 홈 매칭 화면의 스와이프 카드 컴포넌트를 구현해주세요. "
        "skill.md의 SK-04 명세를 따르고, UIUX_SPEC.md의 SCREEN-032 카드 디자인을 반영해주세요."
    )
    print(f"[FE Agent] 작업 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[FE Agent] 완료:\n{result}")
