"""OpenDART 공시 수집 래퍼.

실제 API 호출은 FinanceData/OpenDartReader 패키지(OpenDartReader)를 사용한다.
(https://github.com/FinanceData/OpenDartReader)

이 모듈은 OpenDartReader 인스턴스를 직접 들고 있지 않고 생성자에서 주입받는다.
그래야 네트워크 접근이 없는 환경(이 저장소의 테스트 포함)에서도 FakeReader를
넣어 나머지 파이프라인을 그대로 검증할 수 있다.

주의: 이 저장소를 작성한 샌드박스 환경에서는 opendart.fss.or.kr 로 나가는
네트워크 자체가 막혀 있어 실제 API 응답으로 테스트하지 못했다. 아래 코드는
OpenDartReader 의 공식 README에 기술된 인터페이스(dart.event(corp, event,
start, end))를 기준으로 작성했으며, 실제 키로 처음 돌려보는 것은 사용자 쪽에서
한 번 확인이 필요하다. (README.md '현재 구현 범위' 참고)
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Optional, Protocol

import pandas as pd


# 기획안의 "CB/EB/BW" 용어 ↔ OpenDartReader 의 event 키 매핑
EVENT_KEY_MAP = {
    "CB": "전환사채발행",
    "BW": "신주인수권부사채발행",
    "EB": "교환사채발행",
    "RIGHTS_ISSUE": "유상증자",
}


class SupportsEvent(Protocol):
    """OpenDartReader가 제공하는 인터페이스 중 우리가 쓰는 부분만 뽑은 타입.

    실제로는 OpenDartReader 인스턴스가 들어오지만, 테스트에서는 이 모양만
    흉내 낸 FakeReader를 넣는다.
    """

    def event(self, corp: str, event: str, start: Optional[str] = None, end: Optional[str] = None) -> pd.DataFrame:
        ...


@dataclass
class DartClient:
    reader: SupportsEvent

    @classmethod
    def from_api_key(cls, api_key: str) -> "DartClient":
        """실제 OpenDART 키로 클라이언트를 만든다. (운영 환경에서 사용)

        OpenDART 키는 https://opendart.fss.or.kr 에서 무료로 즉시 발급받을 수 있다.
        """
        try:
            import OpenDartReader  # type: ignore
        except ImportError as exc:  # pragma: no cover
            raise RuntimeError(
                "OpenDartReader 패키지가 설치되어 있지 않습니다. "
                "`pip install -r requirements.txt` 를 먼저 실행하세요."
            ) from exc
        return cls(reader=OpenDartReader(api_key))

    def fetch_bond_events(self, corp: str, bond_type: str, start: Optional[str] = None, end: Optional[str] = None) -> pd.DataFrame:
        """CB/BW/EB 발행결정 공시를 가져온다.

        bond_type: "CB" | "BW" | "EB"
        """
        if bond_type not in ("CB", "BW", "EB"):
            raise ValueError(f"알 수 없는 사채 종류: {bond_type}")
        event_key = EVENT_KEY_MAP[bond_type]
        df = self.reader.event(corp, event_key, start, end)
        if df is None or len(df) == 0:
            return pd.DataFrame()
        df = df.copy()
        df["report_type"] = bond_type
        return df

    def fetch_rights_issue_events(self, corp: str, start: Optional[str] = None, end: Optional[str] = None) -> pd.DataFrame:
        """유상증자(일반공모/주주배정 등) 결정 공시를 가져온다."""
        event_key = EVENT_KEY_MAP["RIGHTS_ISSUE"]
        df = self.reader.event(corp, event_key, start, end)
        if df is None or len(df) == 0:
            return pd.DataFrame()
        df = df.copy()
        df["report_type"] = "유상증자"
        return df
