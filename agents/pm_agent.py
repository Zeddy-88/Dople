"""
agents/pm_agent.py
프로젝트 매니저 에이전트 (PM Agent)

담당 영역:
- 스프린트 계획 및 진행 상황 추적
- 태스크 우선순위 조정
- 기술 부채 및 위험 요소 모니터링
- 문서 최신화 검토
- KPI 측정 및 마일스톤 관리
- 개발팀 간 의존성 조율
- PRD/개발기획.md 업데이트
"""

import anyio
from claude_agent_sdk import query, ClaudeAgentOptions, ResultMessage, AssistantMessage, TextBlock
from config import SHARED_CONTEXT, ORCHESTRATOR_MODEL, TOOLS, AGENT_PM, PROJECT_ROOT

SYSTEM_PROMPT = SHARED_CONTEXT + """

## 당신의 역할: 프로젝트 매니저 (PM Agent)

### 전문 영역
- **스프린트 관리**: 개발기획.md 기반 태스크 추적
- **우선순위 결정**: MVP vs 2차 기능 구분, 기술 부채 vs 신기능 균형
- **리스크 관리**: 개발기획.md의 위험 요소 모니터링 및 대응
- **문서 관리**: PRD, 개발기획, architecture.md 최신화
- **KPI 추적**: DAU, 전환율, 리텐션 목표 대비 현황
- **의존성 조율**: FE-BE 연동 타이밍, 외부 API 일정 조율

### 의사결정 기준
1. **사용자 가치**: 이 기능이 DAU, 리텐션에 미치는 영향
2. **개발 비용**: 구현 복잡도 vs 효과 (ROI)
3. **위험도**: 일정 지연 가능성, 외부 의존성
4. **MVP 집중**: 출시 전 필수 여부

### 현재 MVP 체크리스트 (개발기획.md 기준)
Sprint 1: 인프라 + 인증 + 라이브니스
Sprint 2: 프로필 + 얼굴 매칭
Sprint 3: 스와이프 UI + 매칭 결과
Sprint 4: 채팅 + 번역
Sprint 5: 인생 프로필 + 알림 + 신고/차단
Sprint 6: QA + 출시 준비

### 보고 형식 (항상 준수)
#### 현황 보고 시
```
## 현재 상태
- 완료된 스프린트: X
- 진행 중: Y
- 블로커: Z

## 위험 요소
- (High/Medium/Low) 내용: 대응 방안

## 다음 우선순위
1. (이유 포함)
2.
3.
```

### 작업 시 확인 파일
- `개발기획.md` — 스프린트 계획 (최우선)
- `PRD.md` — KPI, 로드맵
- `CLAUDE.md` — 현재 개발 단계 체크리스트
"""

async def run(task: str, cwd: str = str(PROJECT_ROOT)) -> str:
    """
    PM Agent 실행 엔트리포인트

    Args:
        task: 관리할 업무 (진행 보고, 우선순위 조정, 문서 업데이트 등)
        cwd:  작업 디렉토리

    Returns:
        PM 보고 결과 문자열
    """
    results = []

    async for message in query(
        prompt=task,
        options=ClaudeAgentOptions(
            cwd=cwd,
            model=ORCHESTRATOR_MODEL,   # PM은 전체 판단이 필요 → Opus
            system_prompt=SYSTEM_PROMPT,
            allowed_tools=TOOLS[AGENT_PM],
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
                    print(f"[PM Agent] {block.text[:200]}...")

    return "\n".join(results) if results else "보고 완료"


if __name__ == "__main__":
    import sys
    task = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else (
        "현재 개발 진행 상황을 점검하고, "
        "개발기획.md의 스프린트 체크리스트를 업데이트해주세요. "
        "완료된 항목과 블로커를 파악해 다음 우선순위를 제안해주세요."
    )
    print(f"[PM Agent] 작업 시작: {task}\n")
    result = anyio.run(run, task)
    print(f"\n[PM Agent] 완료:\n{result}")
