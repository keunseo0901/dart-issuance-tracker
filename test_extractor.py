import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from dart_issuance_tracker.extractor import extract_put_call


def test_rule_based_detects_put_option_keyword():
    text = "25개월 경과 후 조기상환을 청구할 수 있는 풋옵션이 부여됨."
    result = extract_put_call(text, prefer_llm=False)
    assert result.has_put_call is True
    assert result.source == "rule_based"
    assert "풋옵션" in result.note


def test_rule_based_no_keyword_found():
    text = "특이사항 없음."
    result = extract_put_call(text, prefer_llm=False)
    assert result.has_put_call is False
    assert result.source == "rule_based"


def test_rule_based_empty_text():
    result = extract_put_call("", prefer_llm=False)
    assert result.has_put_call is False
    assert result.source == "none"


def test_llm_path_falls_back_without_api_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    text = "콜옵션 조항 없음."
    result = extract_put_call(text, prefer_llm=True)
    # 키가 없으니 규칙 기반으로 자동 폴백해야 한다.
    assert result.source == "rule_based"
