import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dart_issuance_tracker.dart_client import DartClient
from dart_issuance_tracker.pipeline import collect_bonds, collect_rights_issues
from fixtures.sample_events import (
    cb_events_korean_labels,
    cb_events_english_abbrev,
    rights_issue_events,
    empty_events,
)


class FakeReader:
    """OpenDartReader 대신 쓰는 테스트용 더미. event() 하나만 흉내 낸다."""

    def __init__(self, table):
        self._table = table

    def event(self, corp, event, start=None, end=None):
        return self._table


def test_collect_bonds_with_korean_label_columns_maps_fields_and_finds_put_call():
    client = DartClient(reader=FakeReader(cb_events_korean_labels()))
    df = collect_bonds(client, "한빛전자", "CB", use_llm=False)

    assert len(df) == 2
    row = df.iloc[0]
    assert row["corp_name"] == "한빛전자"
    assert row["report_type"] == "CB"
    assert row["is_private"] == "사모"
    assert row["board_resolution_date"] == "2026-10-02"
    assert row["payment_date"] == "2026-10-20"
    assert row["maturity_date"] == "2029-10-20"
    assert "풋옵션" in row["put_call_note"]
    assert row["put_call_source"] == "rule_based"
    assert row["disclosure_url"].endswith("20261002000001")

    # 두 번째 레코드는 Put/Call 특이사항이 없어야 한다
    row2 = df.iloc[1]
    assert row2["put_call_note"] == "해당 없음"


def test_collect_bonds_with_english_abbrev_columns_still_maps_via_keywords():
    client = DartClient(reader=FakeReader(cb_events_english_abbrev()))
    df = collect_bonds(client, "대성정밀", "CB", use_llm=False)

    assert len(df) == 1
    row = df.iloc[0]
    assert row["corp_name"] == "대성정밀"
    assert row["board_resolution_date"] == "2026-10-05"
    assert row["payment_date"] == "2026-10-24"
    assert row["maturity_date"] == "2029-10-24"
    # 원본 컬럼도 raw_ 접두사로 보존되어야 한다
    assert "raw_bd_knd" in df.columns


def test_collect_bonds_empty_result_returns_schema_only():
    client = DartClient(reader=FakeReader(empty_events()))
    df = collect_bonds(client, "없는회사", "BW", use_llm=False)
    assert len(df) == 0
    assert "put_call_note" in df.columns


def test_collect_rights_issues_maps_fields():
    client = DartClient(reader=FakeReader(rights_issue_events()))
    df = collect_rights_issues(client, "서진인터내셔널")

    assert len(df) == 1
    row = df.iloc[0]
    assert row["issue_method"] == "주주배정후실권주일반공모"
    assert row["offer_price"] == "3,200"
    assert row["lead_underwriter"] == "A증권"
    assert row["subscription_result_note"].startswith("미구현")
