# Evaluation Contract 결정론적 검증 구현

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-10

## 목표와 범위

사용자 첨부 Evaluation Contract v0.1의 측정 코어와 실행 인터페이스를 실제 앱 서버에 통합한다. 승인된 [설계](../superpowers/specs/2026-11-10-evaluation-design.md), [계획](../superpowers/plans/2026-11-10-evaluation.md), [실행/프로토콜](../evaluation.md)을 따른다. 기존 수정 중인 루프·테스트 3개는 변경하지 않는다.

## 완료 조건

- [x] M01–M18 기계 판독 정의·산술·의존성·적용/결측 규칙
- [x] strict ID/참조·source hash·Unicode span 검증
- [x] 관측 기반 trial 판정, 정확히 3회 반복, 실패 identity
- [x] known-bad 10종 × 3회 및 CF 6쌍 × 3회
- [x] G0–G3 PASS/FAIL/INCONCLUSIVE와 임계값 검증
- [x] JSON CLI의 재현·exclusive output·스냅샷 재생
- [x] 실제 loop accepted-state 어댑터, 의미 라벨 미생성
- [x] 인간 gold/Judge calibration/사용자 실험 프로토콜
- [x] 독립 검토와 전체 검증 결과 기록

## 검증 결과

<!--prettier-ignore-->
| 디렉토리 | 검증 | 결과 |
| --- | --- | --- |
| apps/server | 변경 전 pytest 전체 | 265 passed |
| apps/server | 변경 전 Ruff 전체 | 기존 12건; 이번 작업에서 수정하지 않음 |
| apps/server | 평가 신규 테스트 RED→GREEN | 타입/수식, known-bad·Gate, CLI·어댑터·재생 순서로 실패 확인 후 구현 |
| apps/server | `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q` | 337 passed (기존 265 + 신규 72) |
| apps/server | `.venv/bin/ruff check --no-cache src/server/evaluation tests/evaluation` | 통과 |
| apps/server | `.venv/bin/pyright --pythonpath .venv/bin/python src/server/evaluation tests/evaluation` | 0 errors |
| apps/server | 전체 Pyright | 기존 수정 파일 `tests/test_interview_loop.py:111`의 7개 오류가 남음. 파일 SHA-256이 작업 시작과 동일한 것을 확인 |
| apps/server | `python -m server.evaluation self-test` | 75 trials, KB 10/10 × 3, CF 6쌍 × 3; evaluator PASS / 실제 G1 INCONCLUSIVE |
| root | `git diff --check` / 기존 수정 3파일 SHA-256 비교 | 통과 / 3파일 모두 동일 |
| root | `trail build` | 70파일 탐색 인덱스 갱신 |

## 인계

실제 인간 gold와 사용자 실험 자료는 없다. G0–G3 실제 성공을 주장하지 않는다. 현재 합성 suite는 evaluator 회귀 검증 자료다. 실제 모델 호출·HTTP/UI·commit/push는 수행하지 않는다.

## 독립 검토와 최종 수정

새 컨텍스트의 검토자가 Important 5건과 상태 구분 1건을 지적했다. 모두 실패 테스트를 먼저 실행하고 수정했다.

- invalid span이 semantic missing을 false로 덮어쓰던 문제: missing 보존, outcome source 오류는 STOP.
- 추출 단위가 없는 phase 자료가 analysis hash에서 누락: 4개 phase 원본을 모두 포함.
- 다른 사례 또는 prompt/judge 자료 인용으로 grounding 통과: 사례 입력과 근거 종류를 모두 제한.
- 편집 가능한 timestamp만으로 사전등록 인정: 등록 원본 artifact와 endpoint/효과/표본/분석법을 결합. 진짜 역사적 등록 여부는 외부 provenance 책임으로 문서화.
- critical decision 오류가 REDESIGN으로 표시: STOP으로 수정.
- 누락 반복의 reliability 하위 Gate: INCONCLUSIVE. M01은 계약대로 누락 출력을 실패로 계산.

보류한 검토 지적 없음. 설계에서 결정한 직접 구현·기존 수정 보존 방식을 유지했다. 계약의 수치·통계적/인과적 타당성은 코드만으로 새로 증명하지 않는다.
