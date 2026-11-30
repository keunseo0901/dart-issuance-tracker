"""비정형 텍스트에서 Put/Call Option 등 세부 조건을 뽑아내는 "AI" 단계.

OpenDART의 주요사항보고서 API는 이사회결의일·납입일·전환가액처럼 이미
구조화된 필드는 바로 내려주지만, "기타 투자판단에 참고할 사항" 같은 자유
서술형 텍스트에는 Put/Call Option 조건이 문장으로만 적혀 있는 경우가 많다.
이 모듈은 그 자유 텍스트만 골라 LLM(Claude API)에게 구조화를 맡긴다.

- ANTHROPIC_API_KEY 환경변수가 설정되어 있으면: Claude API로 실제 추출.
- 설정되어 있지 않으면: 키워드 기반 규칙(rule-based)으로 대체.
  → 오늘 당장 키 없이도 파이프라인 전체가 끝까지 동작하도록 하기 위한 폴백이며,
    실제 제출용 "AI 활용" 포인트는 LLM 경로다. (설계 요약 문서 참고)

두 경로 모두 결과 모양은 동일하게 맞춘다: {"has_put_call": bool, "note": str, "source": "llm"|"rule_based"}
"""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Optional


PUT_CALL_KEYWORDS = [
    "콜옵션", "풋옵션", "매도청구권", "매수청구권",
    "조기상환청구권", "조기상환", "Put", "Call", "put option", "call option",
]

_SYSTEM_PROMPT = (
    "너는 한국 상장사 공시(전환사채/신주인수권부사채/교환사채 발행결정)의 "
    "자유 서술형 텍스트에서 Put/Call Option 관련 조건만 뽑아 간단히 요약하는 "
    "보조 도구야. 조건이 없으면 has_put_call=false 로 답해. "
    "반드시 JSON 한 줄로만 답해: "
    '{"has_put_call": true|false, "note": "한 문장 요약"}'
)


@dataclass
class ExtractionResult:
    has_put_call: bool
    note: str
    source: str  # "llm" | "rule_based" | "none"


def _rule_based_extract(raw_text: str) -> ExtractionResult:
    if not raw_text or not raw_text.strip():
        return ExtractionResult(has_put_call=False, note="", source="none")

    hit = [kw for kw in PUT_CALL_KEYWORDS if kw.lower() in raw_text.lower()]
    if not hit:
        return ExtractionResult(has_put_call=False, note="", source="rule_based")

    # 키워드 주변 60자 정도를 잘라 간단한 근거 스니펫으로 남긴다.
    idx = raw_text.lower().find(hit[0].lower())
    start = max(0, idx - 20)
    end = min(len(raw_text), idx + 40)
    snippet = raw_text[start:end].strip()
    return ExtractionResult(
        has_put_call=True,
        note=f"[규칙기반 감지] 키워드 '{hit[0]}' 주변: ...{snippet}...",
        source="rule_based",
    )


def _llm_extract(raw_text: str, model: str = "claude-opus-4-5") -> Optional[ExtractionResult]:
    """Claude API로 실제 구조화 추출. 키가 없거나 호출이 실패하면 None을 돌려줘서
    상위에서 규칙 기반으로 폴백하게 한다.
    """
    api_key = os.environ.get("ANTHROPIC_API_KEY")
    if not api_key:
        return None

    try:
        import anthropic  # type: ignore
        import json

        client = anthropic.Anthropic(api_key=api_key)
        resp = client.messages.create(
            model=model,
            max_tokens=200,
            system=_SYSTEM_PROMPT,
            messages=[{"role": "user", "content": raw_text[:4000]}],
        )
        text = resp.content[0].text.strip()
        data = json.loads(text)
        return ExtractionResult(
            has_put_call=bool(data.get("has_put_call", False)),
            note=str(data.get("note", "")),
            source="llm",
        )
    except Exception:
        # 네트워크 오류, 키 오류, JSON 파싱 실패 등 — 조용히 규칙 기반으로 폴백.
        return None


def extract_put_call(raw_text: str, prefer_llm: bool = True) -> ExtractionResult:
    """공시 자유 텍스트에서 Put/Call Option 조건을 추출한다.

    prefer_llm=True 이고 ANTHROPIC_API_KEY가 설정돼 있으면 LLM 경로를 먼저
    시도하고, 실패하거나 키가 없으면 규칙 기반으로 폴백한다.
    """
    if prefer_llm:
        result = _llm_extract(raw_text)
        if result is not None:
            return result
    return _rule_based_extract(raw_text)
