# 발행현황 자동정리 AI (DART Issuance Tracker)

DART 전자공시의 전환사채(CB)·교환사채(EB)·신주인수권부사채(BW) 발행결정 공시와
유상증자 결정 공시를 자동으로 수집해, 기획안에서 정의한 표준 항목으로 정리하는
프로토타입입니다. (한양대 캡스톤 프로젝트, 2022024666 강은서)

## 지금 동작하는 범위

- **CB / BW / EB 발행결정 공시 수집·구조화**: OpenDART 공식 API(`OpenDartReader`
  패키지)로 기업명 기준 공시를 가져와 사모/공모 구분, 회차, 업종, 이사회결의일,
  납입일, 만기일 등 표준 항목으로 정리합니다.
- **유상증자 결정 공시 수집·구조화**: 발행방식, 이사회결의일, 모집가액, 증자비율,
  대표주간사 등을 정리합니다.
- **Put/Call Option 등 비정형 텍스트 추출 (AI 적용 부분)**: 공시의 자유 서술형
  항목에서 Put/Call 옵션 조건을 뽑아냅니다. `ANTHROPIC_API_KEY`가 설정되어
  있으면 Claude API로 추출하고, 없으면 키워드 기반 규칙으로 자동 대체합니다.
  (`src/dart_issuance_tracker/extractor.py`)
- **단위 테스트 통과**: OpenDART 응답을 흉내 낸 fixture 데이터로 수집→매핑→AI
  추출까지 이어지는 파이프라인 전체가 끝까지 동작하는 것을 `pytest`로 검증했습니다
  (`tests/`, 8개 테스트 통과).

## 아직 구현되지 않은 부분 (다음 단계)

- 유상증자의 **청약결과 공시 ↔ 배정현황 자동 대사(對査)** 기능은 스키마상
  자리만 마련해두었고(`subscription_result_note`) 실제 매칭 로직은 미구현입니다.
- **실제 OpenDART 키로 받은 라이브 응답으로는 아직 확인하지 못했습니다.** 이
  코드를 작성한 샌드박스 환경에서 `opendart.fss.or.kr` 로 나가는 네트워크 자체가
  막혀 있었기 때문입니다. `OpenDartReader`의 공식 README에 나온 인터페이스
  (`dart.event(corp, event, start, end)`)를 기준으로 작성했고, 파이프라인 로직은
  그 응답 형태를 흉내 낸 fixture로 테스트했습니다. **처음 실제 키로 돌려볼 때는
  아래 `--dump-columns` 옵션으로 실제 컬럼명을 먼저 확인하는 것을 권장합니다.**
  컬럼명이 `field_mapper.py`의 키워드 매칭과 다르게 나오면 `BOND_KEYWORD_MAP` /
  `RIGHTS_ISSUE_KEYWORD_MAP` 에 키워드만 추가하면 됩니다. (원본 응답은 `raw_`
  접두사로 전부 보존되므로 무엇이 안 잡혔는지 바로 확인 가능합니다.)
- 알림/대시보드 등 기획안의 UI 부분은 이번 과제 범위(코드 업로드)에는 포함하지
  않았습니다. (발표자료의 와이어프레임 참고)

## 설치

```bash
pip install -r requirements.txt
cp .env.example .env   # 발급받은 키를 .env에 채워 넣기
```

- **DART_API_KEY (필수)**: https://opendart.fss.or.kr 에서 회원가입 후 무료로
  즉시 발급받을 수 있습니다.
- **ANTHROPIC_API_KEY (선택)**: 없어도 전체 파이프라인은 동작합니다. 설정하면
  Put/Call 옵션 추출이 규칙 기반 대신 Claude API 기반으로 전환됩니다.

## 실행

```bash
export DART_API_KEY=발급받은키

# 먼저 실제 컬럼명을 확인하고 싶다면
python -m dart_issuance_tracker.cli --corp 삼성전자 --dump-columns

# 실제 수집·정리 실행 (CB_*.csv, BW_*.csv, EB_*.csv, RIGHTS_ISSUE_*.csv 생성)
python -m dart_issuance_tracker.cli --corp 삼성전자 --start 2026-01-01 --end 2026-11-30 --out output
```

## 테스트

```bash
pip install -r requirements.txt
PYTHONPATH=tests:src pytest tests/ -v
```

## 구조

```
src/dart_issuance_tracker/
  dart_client.py    # OpenDartReader 래퍼 (테스트 시 가짜 reader 주입 가능)
  field_mapper.py   # OpenDART 원본 컬럼 -> 표준 항목 키워드 기반 매핑
  extractor.py       # Put/Call Option 등 비정형 텍스트 AI 추출 (LLM + 규칙 기반 폴백)
  schema.py           # CB/EB/BW, 유상증자 표준 출력 항목 정의
  pipeline.py          # 수집 -> 매핑 -> AI 추출 -> 표준 스키마 결합
  cli.py                # 명령행 진입점
tests/
  fixtures/sample_events.py  # OpenDART 응답을 흉내 낸 테스트 데이터
  test_extractor.py
  test_pipeline.py
docs/
  design_summary.md  # 설계 요약 (별도 Word 파일로도 제출)
```

## 설계 요약

`docs/design_summary.md` (또는 함께 제출한 Word 파일) 참고 — 무엇을 만들었는지,
AI를 어디에 어떻게 썼는지, 아키텍처 흐름을 1~2장으로 정리했습니다.
