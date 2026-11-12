# 실제 모델 반복 실험

- 상태: in_progress
- 갱신일: 2026-11-10

## 목표와 근거

[실행 계획](../superpowers/plans/2026-11-10-live-experiments.md)과 [실행 안내](../live-experiments.md)에 따른 실제 interviewer 원본 수집. 최종 서버·웹 구현 목표는 유지한다. A/B 고정 기준·합성 출처를 보존하며 추가 인간 입력을 개발 선행 조건으로 삼지 않는다.

## 완료 조건

- [x] 실제 세션/루프/Gateway를 사용하는 수집기와 3회 반복/재개 구현.
- [x] 실패·중단·누락 분모, 원본 HTTP 본문과 상태/시간 보존, 오프라인 재검증.
- [x] 합성 40사례/12 CF쌍 fixture와 별도 공고 원문 고정.
- [x] 독립 검토의 중요 사항 RED→GREEN 및 전체 서버 461 검사 통과.
- [x] 실제 모델 소규모 수집 확인 및 전체 120 trial 기록(실패 포함 원본 보존).
- [ ] 실제 출력의 의미 판정·criterion 매핑·평가 코어 연결. 수집 성공을 G1 PASS로 대체하지 않음.

## 검증 결과

- 전체 서버: 461 passed (16.34s), 후속 타입 선언만 보완한 개발 평가 테스트: 16 passed.
- 변경 소스·평가/신규 runtime 테스트 타입 검사: 0 errors. 전체 검사의 기존 보호 테스트 오류는 별도 기록한다.
- 변경 collector/Gateway/공유 reader 테스트 Ruff/format 통과. HTTP API 오류에 private body가 노출되지 않는 회귀 포함.
- 보호된 기존 사용자 수정 3파일 해시 일치. 실제 이력서는 저장소 예제/테스트로 복사하지 않음.
- 로컬 실험 증거: /Users/mia/Documents/ChatGPT/FDE/outputs/live-experiments-2026-11-10/ (비공개 응답 원본 포함 가능).

## 인계

소규모 smoke-run 6/6 captured, 문맥 비교 3/3 일치, 오프라인 --resume 출력 byte 동일. full-run 120 trial 수집 완료: captured 117, generation_failed 3, 누락 0. 의미 판정은 미평가다. 활성 프로세스를 중복 시작하지 않고 같은 실행 핸들과 원본 진행 기록을 확인한다. 전체 수집은 사전 고정 frozen-suite.json으로 별도 full-run에서 실행한다. 코드/설정/입력 조건이 바뀌면 새 실행으로 남긴다. 실제 의미 판정과 사용자 효과는 아직 확인되지 않았다.

## 실제 실행 고정값

- 모델: gemma4:e4b-it-q4_K_M (설치 모델 digest dc35e8d9c6061baa6f0fa870975ab6932e2542b579b13ea0f199fa4bb7300c9c).
- 전체 fixture SHA256: 766104a27766b1abf7934b7ca48cdbef477ae76354933dd1b4777a5978ee9c90.
- smoke run hash: dab92f02c4b46be5442fd6c3165f8820103a586bed6e24d92998e9e1ab0851c9 (정본은 로컬 manifest; 여기의 실행 결과는 수집 동작 확인).
- 전체 타입 검사 잔여: 보호된 기존 tests/test_interview_loop.py:111의 7개 진단. 변경 소스·평가/신규 runtime 테스트 명시 검사 0 errors.

소규모 원본 6개를 기존 runtime_review/collection 공개 인터페이스로 다시 변환했다. 미판정 검토 후보 84개, 입력된 라벨 0개이며 기존 라벨링 CLI에서 재사용할 수 있다. 원자 의미 판정/criterion 매핑은 자동 완성하지 않았다. 전체 수집 이후에도 같은 방식으로 trial 분모와 원본 hash를 유지한 자료를 준비한다.

전체 Ruff는 11개 기존 진단을 보고했다(변경하지 않은 experiment_response/test_experiment_gateway와 보호된 interview_loop/test_interview_loop). 이번 collector·Gateway 관측·공유 reader·해당 평가 테스트의 명시 검사는 통과했다. 전체 검사 통과로 보고하지 않는다.

## 전체 실제 실행 결과

run hash: 4961c1923b3d6d4da1864de9f65af2bd06309d32b8cf89c2b8e9a648f9f1a8da. 전체 120 trial 원본/receipt/봉인 보고서가 남았다. 117회 의사결정 수집, general-11의 3회는 invalid_output으로 실패했다. 실패 trial의 모델 후보 6개 모두 observed_quote가 실제 제출 답변의 부분 문자열이 아니었고 서버는 이를 확정하지 않았다. 원래 실패를 유지하며 동일 trial을 다시 생성하지 않았다. 이는 안전성/의미 정확성의 포괄적 통과 주장이 아니다.

모든 CF 비교 문맥 36/36 일치. 실제 실행 프로세스 종료 코드 1은 실패 3건이 기록되었다는 명세대로의 동작이다. 수집 성공과 G1 통과를 구별한다. 후속 의미 원자화·criterion 매핑·독립 판정은 남아 있으며 추가 인간 응답을 기다리는 개발 차단으로 사용하지 않는다.

## 봉인 원본 재검증 및 후속 자료

전체 실행을 모델 연결이 금지된 환경에서 오프라인 재검증했다. 120개 trial 원본 연결과 1,656개 미판정 검토 후보, 네 역할의 빈 CSV(각 1,656행), Study hash와 작성 코드/아티팩트 hash를 확인했다. 실제 라벨은 0개다. 일반 API의 평가 점수로 사용하지 않는다.

전체 trial 경과 시간: p50 13.875285초, p95 15.928163초(첫 질문+답변 후 판단 및 재시도 포함). 실제 후속 행동은 117개 모두 deepen, 고정 문맥에서 CF 행동 변화는 0/36이었다. 후속 질문 문자열은 39개로 서로 달랐으므로 행동 enum만으로 의미 반응성을 판단하지 않는다. 의미 정확성/사용자 효과는 여전히 미검증이다.

로컬 요약: /Users/mia/Documents/ChatGPT/FDE/outputs/live-experiments-2026-11-10/result.md. 상세 통계 full-analysis/statistics.json, 검토 자료 full-analysis/review-packet/, trial-index/item-bindings와 코드/아티팩트 manifest를 함께 보존했다. 수집 프로세스와 후속 자료 생성 프로세스는 모두 종료됐다. 다음 작업은 실제 관찰 원자·criterion 매핑과 외부 의미 판단의 계약 연결이다. 추가 인간 라벨을 기다리는 개발 중단은 아니다.

실제 출력→외부 원자화/기준/판정→Dataset 연결 인터페이스와 실제 archive의 빈 판정 검증은 [연결 작업 기록](2026-11-10-capture-bindings.md)에 완료했다. 실제 의미 라벨은 아직 작성되지 않았으므로 그 기록만으로 G1 완료로 보지 않는다.
