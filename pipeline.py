"""수집(OpenDART) → 매핑(키워드 기반) → AI 추출(Put/Call) → 표준 스키마 결합."""

from __future__ import annotations

from typing import Optional
import pandas as pd

from .dart_client import DartClient
from .field_mapper import (
    BOND_KEYWORD_MAP,
    RIGHTS_ISSUE_KEYWORD_MAP,
    find_free_text_column,
    map_row,
)
from .extractor import extract_put_call
from .schema import BOND_FIELDS, RIGHTS_ISSUE_FIELDS


def _disclosure_url(rcept_no: Optional[str]) -> Optional[str]:
    if not rcept_no:
        return None
    return f"https://dart.fss.or.kr/dsaf001/main.do?rcpNo={rcept_no}"


def collect_bonds(client: DartClient, corp: str, bond_type: str,
                   start: Optional[str] = None, end: Optional[str] = None,
                   use_llm: bool = True) -> pd.DataFrame:
    """CB/BW/EB 발행결정 공시를 수집해 표준 스키마 DataFrame으로 반환한다."""
    raw = client.fetch_bond_events(corp, bond_type, start, end)
    if raw.empty:
        return pd.DataFrame(columns=BOND_FIELDS)

    free_text_col = find_free_text_column(raw)
    records = []
    for _, row in raw.iterrows():
        mapped = map_row(row, BOND_KEYWORD_MAP)
        raw_text = str(row[free_text_col]) if free_text_col else ""
        extraction = extract_put_call(raw_text, prefer_llm=use_llm)
        records.append({
            "corp_name": mapped.get("corp_name"),
            "corp_code": mapped.get("corp_code"),
            "report_type": bond_type,
            "is_private": mapped.get("is_private"),
            "series": mapped.get("series"),
            "industry": mapped.get("industry"),
            "board_resolution_date": mapped.get("board_resolution_date"),
            "payment_date": mapped.get("payment_date"),
            "maturity_date": mapped.get("maturity_date"),
            "put_call_note": extraction.note if extraction.has_put_call else "해당 없음",
            "put_call_source": extraction.source,
            "rcept_no": mapped.get("rcept_no"),
            "rcept_dt": mapped.get("rcept_dt"),
            "disclosure_url": _disclosure_url(mapped.get("rcept_no")),
        })

    out = pd.DataFrame(records, columns=BOND_FIELDS)
    # 디버깅/스키마 보완용으로 원본 컬럼도 raw_ 접두사를 붙여 옆에 붙여둔다.
    raw_prefixed = raw.add_prefix("raw_").reset_index(drop=True)
    return pd.concat([out.reset_index(drop=True), raw_prefixed], axis=1)


def collect_rights_issues(client: DartClient, corp: str,
                           start: Optional[str] = None, end: Optional[str] = None) -> pd.DataFrame:
    """유상증자 결정 공시를 수집해 표준 스키마 DataFrame으로 반환한다."""
    raw = client.fetch_rights_issue_events(corp, start, end)
    if raw.empty:
        return pd.DataFrame(columns=RIGHTS_ISSUE_FIELDS)

    records = []
    for _, row in raw.iterrows():
        mapped = map_row(row, RIGHTS_ISSUE_KEYWORD_MAP)
        records.append({
            "corp_name": mapped.get("corp_name"),
            "corp_code": mapped.get("corp_code"),
            "report_type": "유상증자",
            "issue_method": mapped.get("issue_method"),
            "board_resolution_date": mapped.get("board_resolution_date"),
            "recent_report_date": mapped.get("recent_report_date"),
            "payment_date": mapped.get("payment_date"),
            "security_qty": mapped.get("security_qty"),
            "issue_ratio": mapped.get("issue_ratio"),
            "discount_rate": mapped.get("discount_rate"),
            "offer_price": mapped.get("offer_price"),
            "par_value": mapped.get("par_value"),
            "total_amount": mapped.get("total_amount"),
            "lead_underwriter": mapped.get("lead_underwriter"),
            "underwriters": mapped.get("underwriters"),
            "subscription_result_note": "미구현 — 청약결과 공시 자동 대사는 다음 단계 과제",
            "rcept_no": mapped.get("rcept_no"),
            "rcept_dt": mapped.get("rcept_dt"),
            "disclosure_url": _disclosure_url(mapped.get("rcept_no")),
        })

    out = pd.DataFrame(records, columns=RIGHTS_ISSUE_FIELDS)
    raw_prefixed = raw.add_prefix("raw_").reset_index(drop=True)
    return pd.concat([out.reset_index(drop=True), raw_prefixed], axis=1)


def collect_all(client: DartClient, corp: str,
                 start: Optional[str] = None, end: Optional[str] = None,
                 use_llm: bool = True) -> dict[str, pd.DataFrame]:
    """한 기업에 대해 CB/BW/EB + 유상증자를 전부 모아서 돌려준다."""
    return {
        "CB": collect_bonds(client, corp, "CB", start, end, use_llm),
        "BW": collect_bonds(client, corp, "BW", start, end, use_llm),
        "EB": collect_bonds(client, corp, "EB", start, end, use_llm),
        "RIGHTS_ISSUE": collect_rights_issues(client, corp, start, end),
    }
