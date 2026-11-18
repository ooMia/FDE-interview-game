# G0 중간 산출물의 효율 비교와 파일 수집 도구

- 상태: done
- 갱신일: 2026-11-10
- 범위: 사용자 위임에 따라 작은 파일 도구를 먼저 구현. 최종 웹 목표는 유지.

## 선택

[효율 판단과 사용법](../g0-collection.md). 전용 관리 웹을 중간 도구로 만들지 않고, 기존 평가 코어 옆에 collection 모듈·CSV·합성 문항을 추가했다. 기존 API/웹/평가 계산 규칙은 수정하지 않았다.

## 완료 조건

- [x] 원문·rubric·hash가 고정된 blind Study와 평가자별 빈 CSV
- [x] 미응답/유보/실질 판정 구분, 충돌에 한정한 제3자 조정
- [x] 원본 hash 보존, 변조된 요약·중복·누락·타 대상 자료 거부
- [x] 기존 Dataset으로 연결하며 provenance/독립성/held-out을 자동 승격하지 않음
- [x] 50개 무정답 합성 항목, 분리 배포 가능한 파일 묶음
- [x] 최종 전체 테스트·정적 검사·배포 파일 검증 기록

## 독립 검토

Important 2건(미응답의 대리 gold 생성, 다른 자료의 Dataset 선언 차용)을 실패 테스트로 재현 후 수정했다. target Dataset hash·case/source 연결을 검증하며, 조정은 두 실질 판정이 충돌한 경우만 가능하다. Judge identity와 평가 버전 일치도 검사한다. CSV field limit 오류는 INVALID/3으로 처리했다.

## 검증

<!--prettier-ignore-->
| 검증 | 결과 |
| --- | --- |
| 신규 수집 테스트 | 25 passed |
| 서버 전체 pytest | 362 passed (baseline 337 + 신규 25) |
| 신규 평가 소스·테스트 Ruff | 통과 |
| 신규 평가 소스·테스트 Pyright | 0 errors |
| 실제 CLI prepare → merge → apply → 기존 evaluate | 통과; 합성 판정은 G0 PASS가 아님을 확인 |
| 평가자 A/B 분리 ZIP | 각자 원문·Study·자기 CSV만 포함, 각 50개 라벨/출처 빈 값 |
| 기존 수정 파일 SHA-256 | 기존 3파일 모두 시작 시점과 동일 |
| git diff --check / trail build | 통과 / 72파일 인덱스 갱신 |

실행 위치는 apps/server, 명령은 `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q`, `.venv/bin/ruff check --no-cache src/server/evaluation tests/evaluation`, `.venv/bin/pyright --pythonpath .venv/bin/python src/server/evaluation tests/evaluation`이다. 실제 모델을 호출하지 않았다. 기존 전체 Ruff/Pyright 실패는 이전 작업 기록과 동일 범위에 있으며 해당 파일은 보존했다.

## 남은 외부 입력

실제 전문가 두 명의 독립 판정, 불일치 조정, 실제 Judge calibration 자료. 파일 준비가 실제 G0 PASS를 의미하지 않는다. 실제 웹 구현은 후속이며 중간 도구 완료로 대체하지 않는다.
