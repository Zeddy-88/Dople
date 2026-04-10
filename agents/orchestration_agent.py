"""
agents/orchestration_agent.py
총괄 오케스트레이션 에이전트

담당 영역:
- 사용자 요청을 분석하여 적절한 전문 에이전트에 위임
- 여러 에이전트의 작업 결과를 통합하여 최종 보고
- 에이전트 간 의존성 조율 (예: DB 변경 → BE → FE 순서)
- 복잡한 기능 구현 시 순차/병렬 에이전트 실행 조율
- 전체 프로젝트 상태 파악 및 다음 우선순위 결정
"""

import re
import sys
import anyio
from pathlib import Path

# ── 패키지 경로 보정 (직접 실행 및 패키지 import 모두 지원) ───────────────────
_AGENTS_DIR = Path(__file__).parent
_PROJECT_ROOT_DIR = _AGENTS_DIR.parent
if str(_PROJECT_ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(_PROJECT_ROOT_DIR))

from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import (
    SHARED_CONTEXT, ORCHESTRATOR_MODEL, TOOLS, PROJECT_ROOT,
    AGENT_FE, AGENT_BE, AGENT_SECURITY, AGENT_UIUX,
    AGENT_PM, AGENT_QA, AGENT_DB,
)

# ── 전문 에이전트 임포트 (상대 import + 절대 import 양쪽 지원) ────────────────
try:
    from . import fe_agent, be_agent, security_agent
    from . import uiux_agent, pm_agent, qa_agent, db_agent
except ImportError:
    from agents import fe_agent, be_agent, security_agent  # type: ignore
    from agents import uiux_agent, pm_agent, qa_agent, db_agent  # type: ignore

# ── 유효한 에이전트 코드 목록 ────────────────────────────────────────────────
VALID_AGENTS = {"fe", "be", "security", "uiux", "pm", "qa", "db"}

# ── 의존성 기반 실행 순서 (모든 에이전트 포함) ────────────────────────────────
# subtasks dict에 있는 에이전트만 실제로 실행됨
DEPENDENCY_ORDER = ["db", "be", "security", "uiux", "pm", "fe", "qa"]

# ── 오케스트레이터 시스템 프롬프트 ─────────────────────────────────────────────
SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: 총괄 오케스트레이터 (Orchestration Agent)

당신은 Doppel 개발팀 전체를 총괄하는 시니어 테크 리드입니다.
사용자의 요청을 받아 어떤 전문 에이전트에게 어떤 순서로 위임할지 결정합니다.

### 보유한 전문 에이전트 팀
| 에이전트 코드 | 담당 |
|-------------|------|
| `db` | DB 모델 설계, Alembic 마이그레이션, 쿼리 최적화 |
| `be` | FastAPI 엔드포인트, 비즈니스 로직, WebSocket |
| `security` | 취약점 검토, 법규 준수 (읽기 전용 — 수정은 be에 위임) |
| `uiux` | UIUX_SPEC.md 화면 명세 작성 (코드 작성 아님) |
| `pm` | 스프린트 계획, 우선순위 조정, 문서 업데이트 |
| `fe` | Flutter 코드, BLoC, 화면 구현 (uiux 명세 완성 후) |
| `qa` | pytest/flutter_test 작성, 버그 검증 |

### 에이전트 역할 경계 (반드시 준수)
- **uiux → fe 순서 강제**: UIUX_SPEC.md 명세 완성 전에 FE 구현 시작 금지
- **db → be 순서 강제**: DB 모델/마이그레이션 완성 전에 BE 비즈니스 로직 작성 금지
- **security는 읽기 전용**: 코드 수정이 필요한 보안 이슈는 be/fe에 재위임
- **db만 SQLAlchemy 모델 수정**: be는 비즈니스 로직만 담당

### 작업 분류 예시
```
"매칭 카드 기능 전체 구현"
→ db: 스키마 확인 + IVFFlat 인덱스 점검
→ be: GET /matching/cards API 구현
→ fe: 스와이프 카드 UI + BLoC 구현
→ qa: 통합 테스트 작성

"보안 점검" → security 단독
"스프린트 보고" → pm 단독
"화면 명세 작성" → uiux 단독
```

### 응답 형식 (반드시 이 형식 준수)
PLAN:
- AGENTS: [사용할 에이전트 코드를 쉼표로 나열]
- ORDER: sequential 또는 parallel
- REASON: 결정 이유 한 줄

SUBTASKS:
- db: [DB Agent에게 전달할 구체적 작업]
- be: [BE Agent에게 전달할 구체적 작업]
- fe: [FE Agent에게 전달할 구체적 작업]

### 작업 시 확인 파일
- `개발기획.md` — 현재 스프린트, 우선순위
- `architecture.md` — 전체 시스템 구조
- `CLAUDE.md` — 개발 규칙
"""


async def run(task: str, cwd: str = str(PROJECT_ROOT)) -> str:
    """
    Orchestration Agent 실행 엔트리포인트

    사용자 요청을 분석하여 적절한 전문 에이전트에 위임하고
    결과를 통합하여 반환합니다.

    Args:
        task: 사용자 요청 (자유 형식)
        cwd:  작업 디렉토리 (기본: 프로젝트 루트)

    Returns:
        통합 결과 문자열
    """

    # ── Step 1: 오케스트레이터가 요청 분석 및 위임 계획 수립 ─────────────────
    plan_prompt = f"""
다음 작업 요청을 분석하여 어떤 에이전트에게 어떤 순서로 위임할지 결정해주세요.
사용 가능한 에이전트 코드: db, be, security, uiux, pm, fe, qa

## 작업 요청
{task}

## 반드시 아래 형식으로만 응답하세요

PLAN:
- AGENTS: [쉼표로 구분된 에이전트 코드]
- ORDER: sequential
- REASON: 결정 이유

SUBTASKS:
- [에이전트코드]: [해당 에이전트에게 전달할 구체적인 작업]
"""

    plan_results = []
    async for message in query(
        prompt=plan_prompt,
        options=ClaudeAgentOptions(
            cwd=cwd,
            model=ORCHESTRATOR_MODEL,
            system_prompt=SYSTEM_PROMPT,
            allowed_tools=["Read", "Glob", "Grep"],
            permission_mode="default",
            max_turns=5,
            thinking={"type": "adaptive"},
        ),
    ):
        if isinstance(message, ResultMessage):
            plan_results.append(message.result)
        elif isinstance(message, AssistantMessage):
            for block in message.content:
                if isinstance(block, TextBlock):
                    print(f"[Orchestrator] 계획 수립 중: {block.text[:300]}...")

    plan_text = "\n".join(plan_results)
    print(f"\n[Orchestrator] 위임 계획:\n{plan_text}\n")

    # ── Step 2: 서브태스크 파싱 ──────────────────────────────────────────────
    subtasks = _parse_subtasks(plan_text)

    if not subtasks:
        # 파싱 실패 시 사용자에게 알리고 원본 태스크 그대로 반환
        print("[Orchestrator] ⚠️ 계획 파싱 실패 — 위임 계획을 재확인해주세요.")
        print(f"[Orchestrator] 원본 응답:\n{plan_text[:500]}")
        return (
            "⚠️ 오케스트레이터 계획 파싱에 실패했습니다.\n"
            "아래 형식으로 에이전트를 직접 실행해주세요:\n"
            "  python agents/fe_agent.py '작업 내용'\n"
            "  python agents/be_agent.py '작업 내용'\n"
            f"\n원본 계획:\n{plan_text}"
        )

    # ── Step 3: 의존성 순서에 따라 선택된 에이전트만 실행 ─────────────────────
    agent_map: dict[str, tuple] = {
        "fe":       (fe_agent.run,       str(PROJECT_ROOT / "app")),
        "be":       (be_agent.run,       str(PROJECT_ROOT / "backend")),
        "security": (security_agent.run, str(PROJECT_ROOT)),
        "uiux":     (uiux_agent.run,     str(PROJECT_ROOT)),
        "pm":       (pm_agent.run,       str(PROJECT_ROOT)),
        "qa":       (qa_agent.run,       str(PROJECT_ROOT)),
        "db":       (db_agent.run,       str(PROJECT_ROOT / "backend")),
    }

    # subtasks에 있는 에이전트만, 의존성 순서로 실행
    ordered_subtasks = {
        agent: subtasks[agent]
        for agent in DEPENDENCY_ORDER
        if agent in subtasks
    }

    agent_results: dict[str, str] = {}
    for agent_code, subtask in ordered_subtasks.items():
        run_fn, default_cwd = agent_map[agent_code]
        agent_label = agent_code.upper()
        print(f"\n[Orchestrator] ▶ {agent_label} Agent 시작...")
        print(f"  태스크: {subtask[:150]}...")
        try:
            result = await run_fn(subtask, default_cwd)
            agent_results[agent_code] = result
            print(f"[Orchestrator] ✓ {agent_label} 완료")
        except Exception as e:
            agent_results[agent_code] = f"오류 발생: {e}"
            print(f"[Orchestrator] ✗ {agent_label} 오류: {e}")

    # ── Step 4: 결과 통합 보고 ────────────────────────────────────────────────
    if not agent_results:
        return "모든 에이전트 작업 완료 (결과 없음)"

    summary_parts = ["## Orchestration Agent 통합 결과\n"]
    for agent_code, result in agent_results.items():
        label = agent_code.upper()
        summary_parts.append(f"### [{label} Agent] 결과")
        summary_parts.append(result[:1000] + ("..." if len(result) > 1000 else ""))
        summary_parts.append("")

    return "\n".join(summary_parts)


def _parse_subtasks(plan_text: str) -> dict[str, str]:
    """
    오케스트레이터의 계획 텍스트에서 에이전트별 서브태스크를 파싱합니다.

    다양한 LLM 출력 형식을 허용하는 정규식 기반 파싱:
    - "- fe: 작업 내용"
    - "• be: 작업 내용"
    - "* db: 작업 내용"
    - "fe: 작업 내용" (불릿 없는 형식)

    Returns:
        {에이전트코드: 서브태스크 내용} 딕셔너리
        파싱 실패 시 빈 딕셔너리 반환
    """
    subtasks: dict[str, str] = {}

    # SUBTASKS: 섹션 이후의 텍스트만 추출 (대소문자 무관)
    subtasks_match = re.search(
        r'SUBTASKS\s*:?\s*\n(.*?)(?=\n\s*(?:PLAN|##|$))',
        plan_text,
        re.IGNORECASE | re.DOTALL,
    )
    section_text = subtasks_match.group(1) if subtasks_match else plan_text

    # 에이전트 코드 + 작업 내용 파싱
    # 허용 패턴: 선택적 불릿(-, •, *, 숫자.) + 공백 + 에이전트코드 + : + 내용
    pattern = re.compile(
        r'^[\s\-\•\*\d\.]*\s*('
        + '|'.join(VALID_AGENTS)
        + r')\s*:\s*(.+)$',
        re.IGNORECASE | re.MULTILINE,
    )

    for match in pattern.finditer(section_text):
        agent_code = match.group(1).strip().lower()
        task_content = match.group(2).strip()
        if agent_code in VALID_AGENTS and task_content:
            subtasks[agent_code] = task_content

    return subtasks


if __name__ == "__main__":
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "Sprint 1 작업을 시작해주세요. "
        "architecture.md 스키마 기반으로 DB 마이그레이션을 생성하고, "
        "FastAPI 인증 API(회원가입/로그인/토큰 갱신)를 구현하고, "
        "구현된 API에 대한 통합 테스트를 작성해주세요."
    )
    print(f"[Orchestrator] 총괄 작업 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[Orchestrator] 최종 결과:\n{result}")
