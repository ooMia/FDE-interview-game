# Evaluation Contract Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement in this session.

**Goal:** 재현 가능한 평가 JSON과 관측 기반 G0–G3 판정을 서버에 통합한다.
**Architecture:** Pydantic 경계 → 순수 metric 함수 → Gate → CLI. 면접 루프는 읽기 전용 어댑터로 연결한다.
**Tech Stack:** Python 3.12+, Pydantic, pytest; 새 의존성 없음.
**Spec:** ../specs/2026-11-10-evaluation-design.md (사용자 승인).

## Global Constraints

- 기존 수정 파일 3개를 보존한다. commit/push하지 않는다.
- 합성 suite는 G0 증거가 아니다. 의미 라벨·인간 gold·사용자 효과를 생성하지 않는다.
- M01–M18, 0.1.0 임계값, 구현 revision 1을 고정한다.

## Review Focus

- 분모 0/단일 class/누락 repeat가 통과하는가: Task 1,2.
- 인용이 맞지만 의미가 틀린 critical claim이 통과하는가: Task 2.
- 합성 gold 또는 자기보고 pass로 G0/G1을 통과하는가: Task 2.
- counterfactual의 두 쪽 값 중 한쪽만 맞아도 통과하는가: Task 2.
- 변경한 데이터·사전등록 시점·중복 JSON key가 검증을 우회하는가: Task 1,3.

## Task 1: 타입·산술 계약

Files: src/server/evaluation/{models,metrics,contract}.py; tests/evaluation/test_metrics.py.
Interfaces: Metric(value,numerator,denominator,eligible_count,missing_count); typed Dataset.

- [x] 손으로 계산한 confusion matrix·빈 분모·set diff·불법 span·엄격 타입·hash 변조 테스트 작성.
- [x] 실패 확인 후 metric registry와 순수 함수를 구현한다.
- [x] pytest tests/evaluation/test_metrics.py 및 전체 pytest 실행.

## Task 2: 관측값 기반 판정

Files: src/server/evaluation/{engine,gates}.py; tests/evaluation/test_engine.py.
Interfaces: evaluate(dataset)->Report; 각 trial을 재계산, Gate 상태와 assertion ID 반환.

- [x] G0–G3의 FAIL/INCONCLUSIVE/PASS, KB 10종, CF 6종, 정확히 3회 반복과 누락 테스트를 작성.
- [x] 실패 확인 후 계산·Gate를 구현한다. G3는 사전등록 bootstrap 방식만 지원.
- [x] pytest tests/evaluation 및 전체 pytest 실행.

## Task 3: 실행·루프 통합·증거

Files: src/server/evaluation/{adapter,**main**}.py; tests/evaluation/test_cli_adapter.py; docs/evaluation.md; docs/tasks/2026-11-10-evaluation.md; README.md.
Interfaces: normalize_loop(engine)->loop observations; python -m server.evaluation contract|evaluate INPUT|self-test.

- [x] 실제 loop 객체/CLI 재실행·종료코드·중복 key·gold 미확정 테스트 작성 후 실패 확인.
- [x] 어댑터·canonical JSON·hash 기반 실행 기록과 예제를 구현.
- [x] 전체 265개 baseline+새 테스트, 새 파일 Ruff/Pyright, diff 검사 실행.
- [x] 독립 코드 검토 후 중요한 결함을 RED→GREEN으로 수정하고 결과 기록.

## Ledger

- Baseline: 전체 pytest 265 passed; Ruff 기존 12 issues.
- Ruling: 승인된 실제 앱 저장소에 새 파일을 추가하고 현재 변경 중인 루프는 수정하지 않는다. 별도 worktree는 현재 루프 변경과의 통합을 놓치므로 만들지 않는다.
- 사용자 승인된 구현을 계속 진행한다. 추가 실행 방식 확인은 생략하고 직접 구현 후 독립 검토를 받는다.

- Task 1 complete: 손계산 수식·strict source/type/hash RED→GREEN.
- Task 2 complete: 원자 관측·Gate·KB/CF 회귀 RED→GREEN.
- Task 3 complete: 실제 루프 어댑터·CLI·불변 snapshot 재생 RED→GREEN.
- Final review: 독립 reviewer Important 5건과 상태 구분 1건 모두 테스트 실패 확인 후 수정. 337 tests pass; 신규 소스/테스트 Ruff·Pyright clean.
- Ruling: G3 등록 artifact의 내용/해시는 코드로 검증하되 과거 등록의 진실성은 독립 외부 보관자가 증명한다. 오프라인 코드에 외부 인증 능력을 허위로 부여하지 않는다. 잘못 제공된 provenance는 여전히 잘못된 실험 주장으로 이어질 수 있으므로 실행 안내에 명시했다.
