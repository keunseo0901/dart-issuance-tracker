"""CB/EB/BW 및 유상증자 공시를 정리할 때 쓰는 공통 출력 스키마.

OpenDART가 구조화된 필드로 주는 값은 그대로 매핑하고, 구조화 필드가 없는
자유 텍스트(Put/Call 옵션 관련 사항 등)만 extractor.py 의 AI 단계로 보완한다.
"""

from __future__ import annotations

from dataclasses import dataclass, field, asdict
from typing import Optional


# 기획안에서 정의한 CB/EB/BW 공통 정리 항목
BOND_FIELDS = [
    "corp_name",          # 기업명
    "corp_code",          # DART 고유번호
    "report_type",        # CB / EB / BW
    "is_private",         # 사모 여부
    "series",             # 회차
    "industry",           # 업종
    "board_resolution_date",  # 이사회결의일
    "payment_date",       # 납입일
    "maturity_date",      # 만기일
    "put_call_note",      # Put/Call Option 관련 사항 (AI 추출)
    "put_call_source",    # "llm" | "rule_based" | "none"
    "rcept_no",            # 공시 접수번호
    "rcept_dt",            # 공시 접수일
    "disclosure_url",      # 원문 링크
]

# 기획안에서 정의한 유상증자 정리 항목
RIGHTS_ISSUE_FIELDS = [
    "corp_name",
    "corp_code",
    "report_type",        # 유상증자
    "issue_method",       # 발행방식: 주주배정후실권주일반공모 / 일반공모(소액) / 주주배정 / 주주우선공모
    "board_resolution_date",
    "recent_report_date",  # 최근 신고서
    "payment_date",
    "security_qty",        # 증권수량
    "issue_ratio",          # 증자비율
    "discount_rate",        # 할인율
    "offer_price",           # 모집가액
    "par_value",              # 액면가
    "total_amount",           # 모집총액
    "lead_underwriter",        # 대표주간사
    "underwriters",              # 인수기관
    "subscription_result_note",  # 청약결과 vs 배정현황 자동 대사 메모 (2단계 기능, 추후 구현)
    "rcept_no",
    "rcept_dt",
    "disclosure_url",
]


@dataclass
class BondRecord:
    corp_name: str
    corp_code: Optional[str] = None
    report_type: Optional[str] = None
    is_private: Optional[str] = None
    series: Optional[str] = None
    industry: Optional[str] = None
    board_resolution_date: Optional[str] = None
    payment_date: Optional[str] = None
    maturity_date: Optional[str] = None
    put_call_note: Optional[str] = None
    put_call_source: str = "none"
    rcept_no: Optional[str] = None
    rcept_dt: Optional[str] = None
    disclosure_url: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)


@dataclass
class RightsIssueRecord:
    corp_name: str
    corp_code: Optional[str] = None
    report_type: str = "유상증자"
    issue_method: Optional[str] = None
    board_resolution_date: Optional[str] = None
    recent_report_date: Optional[str] = None
    payment_date: Optional[str] = None
    security_qty: Optional[str] = None
    issue_ratio: Optional[str] = None
    discount_rate: Optional[str] = None
    offer_price: Optional[str] = None
    par_value: Optional[str] = None
    total_amount: Optional[str] = None
    lead_underwriter: Optional[str] = None
    underwriters: Optional[str] = None
    subscription_result_note: str = "미구현 — 청약결과 공시 자동 대사는 다음 단계 과제"
    rcept_no: Optional[str] = None
    rcept_dt: Optional[str] = None
    disclosure_url: Optional[str] = None

    def to_dict(self) -> dict:
        return asdict(self)
