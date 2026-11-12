# 실제 출력의 외부 의미 판정 연결

- 상태: done
- 갱신일: 2026-11-10

## 목표와 근거

[승인된 평가 설계](../superpowers/specs/2026-11-10-evaluation-design.md)의 외부 의미 라벨·원문/버전·결측 계약을 실제 [120회 캡처](2026-11-10-live-experiments.md)에 연결한다. [세부 계획](../superpowers/plans/2026-11-10-capture-bindings.md), [실행 안내](../capture-bindings.md)를 따른다. 최종 서버·웹 목표와 기존 A/B 개발 기준은 유지한다.

## 완료 조건

- [x] 봉인된 원본의 오프라인 검증과 빈 판정 자료 준비.
- [x] 정확한 원자 범위·기준·실제 모델 인용·외부 분류/지원 라벨을 Dataset으로 연결.
- [x] 실패/시간 초과 상태·모든 case/trial·null/unknown 구별·원래 행동 보존.
- [x] 실행 명령과 기존 결과 덮어쓰기 방지, 동일 입력의 동일 출력.
- [x] 전체 검사·정적 검사·독립 검토.
- [x] 실제 120회 원본에 적용하고 미판정과 현재 한계를 기록.

## 검증 기록

준비 기능 4개, 초기 연결 기능 18개, 명령/실패/질문 22개 검사를 차례로 확인했다. 추가 경계 검사에서 결정이 저장된 timeout이 성공 출력으로 바뀌는 문제를 RED 재현했고, 원래 상태가 captured인 trial만 정상 평가 출력으로 변환하도록 고쳤다. 이후 26개 통과. 현재 CLI 재현성과 Unicode codepoint 범위를 포함한 28개 통과, 전체 서버/정적 검사 실행 중.

실제 모델 재호출이나 기존 120회/이력서/A/B 기준선 수정은 없다. 캡처의 13개 source hash 파일을 수정하지 않았다. source scope가 다른 실제 참가자 자료는 자동 synthetic 변환하지 않는다.

## 인계

준비/연결 모듈 구현됨. 전체 검사와 독립 검토 후 실제 archive에 빈 판정을 적용한다. 실제 의미 라벨은 자동 채우지 않는다. CF 사전 기대값·독립 gold·calibration·oracle 증거가 미완성이면 그대로 보고한다. 추가 인간 응답을 기다리는 개발 중단 조건으로 사용하지 않는다.

## 최종 검증

- 독립 검토 Important 2건(다시 읽은 receipt hash 검증 누락, 조회 중 숨은 reconciliation)을 모두 RED 재현 후 한 번의 수정 과정으로 해결했다. _identity + 순수 _replay만 사용하고 receipt payload hash를 재계산한다. 재검토는 요청하지 않았다. Critical/Minor 없음.
- 새 연결부 검사 30개 통과(10.37s), 전체 서버 491개 통과(26.05s). 명시 Ruff/format 및 서버 설정의 엄격한 Pyright 0 errors. 이전 전체 검사에 남았던 보호 파일/기존 정적 진단을 전체 통과로 바꾸어 보고하지 않는다.
- 실제 archive: 원본 484파일 내용 무변경, 120개 판정 행, captured 117/generation_failed 3 유지. 수정 전후 prepared payload byte 동일. 판정자 정보 2개와 원자화 117개가 비어 INCOMPLETE, Dataset 미생성, G1 NOT_EVALUATED.
- 연습 Criterion 1개는 기존 합성 profile에서 가져온 정의다. gold 미판정 40사례, formal CF 기대값 12쌍 누락도 보존한다. 이 한계를 성공 기준 완화나 인간 대기 조건으로 사용하지 않는다.
- 증거: /Users/mia/Documents/ChatGPT/FDE/outputs/capture-bindings-2026-11-10/verification.json, prepared-final/, initial-binding-final/ 및 review-red.log/review-green.log/server-tests.log.
- 계획의 각 Ruling과 검토에서 판정을 유보한 범위를 같은 계획의 ledger에 기록했다. 실제 의미 진위·인간 인증·formal CF·참가자 원본 변환은 완료한 것으로 보지 않는다.
- 저장소 HEAD가 병행 작업으로 d1952f8로 갱신되어 이 연결부의 초기 코드가 커밋되었다. 이 에이전트는 commit/push/branch 변경을 실행하지 않았다. 최종 수정은 현재 working tree에 남아 있다.

이 작업의 완료는 판정 연결 인터페이스와 실제 자료의 미판정 검증까지다. 상위 서버·웹 목표와 실제 G1은 완료되지 않았다. 다음 단계는 실제 모델 출력의 의미 라벨을 명시적 출처로 작성·동결하고 기존 평가 코어에 연결하는 작업이다. 합성 B로 작성한다면 실제 인간 데이터로 표시하지 않으며 이전 A/B 기준선은 보존한다. 불가피한 제품/평가 기준 선택이 생기면 사용자에게 묻는다.
