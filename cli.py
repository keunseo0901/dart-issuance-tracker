"""명령행 진입점.

사용 예:
    export DART_API_KEY="발급받은 키"
    python -m dart_issuance_tracker.cli --corp 삼성전자 --start 2026-01-01 --end 2026-11-30 --out output
"""

from __future__ import annotations

import argparse
import os
import sys

from .dart_client import DartClient
from .pipeline import collect_all


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="DART CB/EB/BW·유상증자 공시 자동 수집·정리")
    parser.add_argument("--corp", required=True, help="회사명 또는 종목코드 (예: 삼성전자, 005930)")
    parser.add_argument("--start", default=None, help="조회 시작일 YYYY-MM-DD")
    parser.add_argument("--end", default=None, help="조회 종료일 YYYY-MM-DD")
    parser.add_argument("--out", default="output", help="출력 파일 접두사 (CB.csv, BW.csv ... 로 저장)")
    parser.add_argument("--no-llm", action="store_true", help="LLM 호출 없이 규칙 기반 추출만 사용")
    parser.add_argument("--dump-columns", action="store_true",
                         help="매핑 전에 OpenDART 원본 응답 컬럼명을 먼저 출력하고 종료 (스키마 보완용)")
    return parser


def main(argv=None) -> int:
    args = build_parser().parse_args(argv)

    api_key = os.environ.get("DART_API_KEY")
    if not api_key:
        print(
            "ERROR: DART_API_KEY 환경변수가 설정되어 있지 않습니다.\n"
            "https://opendart.fss.or.kr 에서 무료로 즉시 발급받은 뒤 다음처럼 설정하세요:\n"
            "  export DART_API_KEY=발급받은키",
            file=sys.stderr,
        )
        return 1

    client = DartClient.from_api_key(api_key)

    if args.dump_columns:
        raw = client.fetch_bond_events(args.corp, "CB", args.start, args.end)
        print("CB 원본 응답 컬럼:", list(raw.columns))
        return 0

    results = collect_all(client, args.corp, args.start, args.end, use_llm=not args.no_llm)
    for name, df in results.items():
        path = f"{args.out}_{name}.csv"
        df.to_csv(path, index=False, encoding="utf-8-sig")
        print(f"[{name}] {len(df)}건 → {path}")

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
