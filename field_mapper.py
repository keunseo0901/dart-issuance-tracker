"""OpenDART 응답 컬럼 → 기획안 표준 항목으로의 키워드 기반 자동 매핑.

OpenDartReader의 `event()` 가 보고서 유형별로 정확히 어떤 영문 컬럼명을
돌려주는지는 패키지 README에도 명시돼 있지 않고(버전에 따라 바뀔 수도 있음),
이 저장소를 작성한 환경에서는 opendart.fss.or.kr 로 네트워크 접근이 막혀
있어 실제 응답으로 직접 확인하지 못했다.

그래서 컬럼명을 하드코딩해서 맞다고 가정하는 대신, 컬럼명·값에 포함된
키워드로 "이게 이사회결의일 같다" 식으로 찾아 매핑하는 방식을 택했다.
틀리게 매핑되거나 못 찾은 항목은 None으로 남기고, 원본 컬럼은 전부
raw_ 접두사로 보존하므로 사람이 눈으로 보고 schema 를 보완할 수 있다.

실제 키로 처음 돌려본 뒤 `python -m dart_issuance_tracker.cli --dump-columns`
로 실제 컬럼명을 확인하고, 아래 KEYWORD_MAP 을 더 정확하게 고치는 것을
다음 단계 작업으로 README에 남겨두었다.
"""

from __future__ import annotations

from typing import Optional
import pandas as pd


# 표준 항목 -> 컬럼명/값에서 찾을 키워드 후보 (대소문자 무시, 부분일치)
BOND_KEYWORD_MAP = {
    "is_private": ["사모", "공모구분", "bd_tp"],
    "series": ["회차", "bd_knd", "tms"],
    "industry": ["업종", "induty"],
    "board_resolution_date": ["이사회", "bddd", "resolution"],
    "payment_date": ["납입일", "pymd", "payment"],
    "maturity_date": ["만기일", "mtd", "maturity"],
}

RIGHTS_ISSUE_KEYWORD_MAP = {
    "issue_method": ["증자방식", "발행방식", "ic_mthn"],
    "board_resolution_date": ["이사회", "bddd", "resolution"],
    "recent_report_date": ["신고서", "report"],
    "payment_date": ["납입일", "pymd", "payment"],
    "security_qty": ["증권수량", "수량", "qy"],
    "issue_ratio": ["증자비율", "비율", "rt"],
    "discount_rate": ["할인율", "discount"],
    "offer_price": ["모집가액", "발행가액", "price"],
    "par_value": ["액면가", "fv_ps"],
    "total_amount": ["모집총액", "총액", "amount"],
    "lead_underwriter": ["대표주간사", "lead"],
    "underwriters": ["인수기관", "underwrit"],
}

# Put/Call 조건이 숨어 있을 법한 자유 서술형 컬럼을 찾기 위한 키워드
FREE_TEXT_KEYWORDS = ["기타", "투자판단", "참고사항", "비고", "remark", "etc"]

# 모든 OpenDART 보고서 API 공통으로 거의 항상 존재하는 필드
ALWAYS_PRESENT = {
    "corp_name": ["corp_name", "회사명", "법인명"],
    "corp_code": ["corp_code", "고유번호"],
    "rcept_no": ["rcept_no", "접수번호"],
    "rcept_dt": ["rcept_dt", "접수일자", "접수일"],
}


def _find_column(columns: list[str], keywords: list[str]) -> Optional[str]:
    lowered = {c: c.lower() for c in columns}
    for kw in keywords:
        kw_l = kw.lower()
        for col, col_l in lowered.items():
            if kw_l in col_l:
                return col
    return None


def find_free_text_column(df: pd.DataFrame) -> Optional[str]:
    col = _find_column(list(df.columns), FREE_TEXT_KEYWORDS)
    if col:
        return col
    # 키워드로 못 찾으면, 평균 문자열 길이가 가장 긴 object 컬럼을 자유 텍스트로 추정
    object_cols = [c for c in df.columns if df[c].dtype == object]
    if not object_cols:
        return None
    avg_len = {c: df[c].astype(str).str.len().mean() for c in object_cols}
    longest = max(avg_len, key=avg_len.get)
    return longest if avg_len[longest] > 30 else None


def map_row(row: pd.Series, keyword_map: dict) -> dict:
    columns = list(row.index)
    result: dict = {}
    for std_field, keywords in ALWAYS_PRESENT.items():
        col = _find_column(columns, keywords)
        result[std_field] = row[col] if col else None
    for std_field, keywords in keyword_map.items():
        col = _find_column(columns, keywords)
        result[std_field] = row[col] if col else None
    return result
