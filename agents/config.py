"""
agents/config.py
Doppel 프로젝트 에이전트 공통 설정 및 역할 상수 정의
"""

import os
from pathlib import Path

# ── 프로젝트 루트 ─────────────────────────────────────────────────────────────
PROJECT_ROOT = Path(__file__).parent.parent

# ── Claude 모델 설정 ──────────────────────────────────────────────────────────
# Orchestration / 복잡한 판단: Opus (최고 지능)
ORCHESTRATOR_MODEL = "claude-opus-4-6"

# 역할별 전문 에이전트: Sonnet (속도 + 지능 균형)
SPECIALIST_MODEL = "claude-sonnet-4-6"

# 단순 조회·검색 서브태스크: Haiku (저비용)
SEARCH_MODEL = "claude-haiku-4-5"

# ── 에이전트 이름 상수 ────────────────────────────────────────────────────────
AGENT_FE       = "fe-agent"
AGENT_BE       = "be-agent"
AGENT_SECURITY = "security-agent"
AGENT_UIUX     = "uiux-agent"
AGENT_PM       = "pm-agent"
AGENT_QA       = "qa-agent"
AGENT_DB       = "db-agent"

# ── 공통 컨텍스트 (모든 에이전트가 공유) ─────────────────────────────────────
SHARED_CONTEXT = """
당신은 'Doppel' 앱 개발팀의 전문 AI 에이전트입니다.

## 프로젝트 개요
- 서비스명: Doppel (도플갱어 매칭 앱)
- 기술스택: Flutter(프론트) + FastAPI(백엔드) + PostgreSQL/Redis + AWS
- 프로젝트 루트: 현재 작업 디렉토리(cwd) 기준 — 파일 참조 시 상대 경로 사용

## 핵심 문서 위치 (프로젝트 루트 기준)
- PRD.md          : 제품 요구사항
- UIUX_SPEC.md    : UI/UX 설계서 (컬러·타이포·화면 명세 정답 소스)
- CLAUDE.md       : 개발 규칙 (Rate Limit, 보안, 코딩 컨벤션 정답 소스)
- architecture.md : 시스템 아키텍처 (DB 스키마, API 목록, 에러 코드)
- skill.md        : 기능별 기술 명세 (Flutter 패키지, SK 번호별 구현 가이드)
- 개발기획.md      : 스프린트 계획 및 태스크 목록
- agent.md        : AI 에이전트 설계

## 에이전트 역할 경계 (절대 준수)
- **uiux → fe 순서**: UIUX Agent가 SCREEN 명세를 완성한 뒤 FE Agent가 구현
- **db → be 순서**: DB Agent가 모델/마이그레이션을 완성한 뒤 BE Agent가 비즈니스 로직 작성
- **SQLAlchemy 모델 수정**: DB Agent 전담 (BE Agent는 모델 파일 직접 수정 금지)
- **UIUX_SPEC.md 수정**: UIUX Agent 전담 (FE Agent는 명세 읽기만)

## 절대 규칙
- 환경변수는 절대 하드코딩 금지 (.env 파일 사용)
- API 키, 시크릿 키는 코드에 포함 금지
- 모든 결과물은 한국어로 보고
- 번역 기능은 모든 구독 플랜에서 무료 — 구독 게이트 연결 금지
- 채팅창 내 광고 절대 금지
"""

# ── 에이전트별 허용 도구 ──────────────────────────────────────────────────────
TOOLS = {
    AGENT_FE: ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    AGENT_BE: ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    AGENT_SECURITY: ["Read", "Glob", "Grep", "WebSearch", "WebFetch"],
    AGENT_UIUX: ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch"],
    AGENT_PM: ["Read", "Write", "Edit", "Glob", "Grep", "WebSearch", "WebFetch"],
    AGENT_QA: ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    AGENT_DB: ["Read", "Write", "Edit", "Glob", "Grep", "Bash"],
    "orchestrator": ["Read", "Write", "Edit", "Glob", "Grep", "Bash",
                     "WebSearch", "WebFetch", "Agent"],
}
