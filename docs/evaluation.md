# FDE Evaluation Contract 실행 안내

> **현재 개발 실행 기준은 [개발 평가 계약 v0.2](development-evaluation.md)이다.** 사용자는 B를 인간 평가자로 간주하는 계산상 가정과 현재 A/B 통계량을 기준으로 모델 연결·웹 구현·개발 G1을 재개하도록 지시했다. 아래 v0.1은 인간 검증 기준의 재현용이며 현재 개발을 중단하는 조건으로 사용하지 않는다. 실제 B의 합성 출처는 보존한다.

이 문서의 실행 대상은 서버의 [`evaluation`](../apps/server/src/server/evaluation/) 모듈이다. 사용자 제공 Evaluation Contract v0.1을 Python 평가 코어·JSON 명령·원문 해시·회귀 사례로 구현했다. 의미 판단 결과를 입력받아 상위 지표와 Gate를 코드로 계산한다. 실제 지원자의 역량이나 제품 효과를 자동 입증하는 장치는 아니다.

## 실행

저장소 루트에서 다음 명령을 실행한다. 모델 서버나 실제 `.env`는 필요하지 않다.

```sh
cd apps/server
uv run --locked python -m server.evaluation contract
uv run --locked python -m server.evaluation self-test
uv run --locked python -m server.evaluation evaluate src/server/evaluation/fixtures/synthetic-v1.json
uv run --locked python -m server.evaluation evaluate input.json --gate G1 --output report.json
```

- `contract`: M01–M18 정의·수식·applicability·missing rule·grader·dependency, 고정 정책, 입력 JSON Schema, 계약 해시를 출력한다. 이 출력과 [`contract.py`](../apps/server/src/server/evaluation/contract.py)가 계산 규칙의 정본이다.
- `self-test`: 합성 25사례 × 3회 = 75 trial에서 KB-01~10, CF-01~06, 반복성과 거짓 readiness 방지를 확인한다. 결과 `PASS`의 범위는 **평가 코드의 합성 회귀 검증**이다.
- `evaluate`: 입력 JSON을 검증하고 모든 Gate를 출력한다. 선택한 Gate의 종료코드는 PASS=0, FAIL=1, INCONCLUSIVE=2, 입력/파일 오류=3이다. 기본은 G1이다.
- `--output`은 새 파일만 생성한다. 기존 보고서를 덮어쓰지 않는다. stdout과 파일에는 같은 JSON이 들어간다. `dataset_snapshot`을 별도 JSON으로 저장하여 다시 평가하면 동일 보고서를 얻는다. 모델·프롬프트·자료·gold·rubric·judge 버전, 원문과 raw output hash, 실패 assertion identity를 보존한다.

기본 합성 데이터에는 독립 인간 gold와 사용자 실험이 없다. 정상적인 `evaluate` 결과는 **G0/G1/G2/G3 INCONCLUSIVE**이며 종료코드 2다. `self-test` 성공과 시스템 평가의 Gate 통과는 다른 주장이다.

## 판정 경계

각 지표에는 `value`, `numerator`, `denominator`, `eligible_count`, `missing_count`, `dependencies`가 있다. 비율에는 Wilson 95% CI를 기록한다. M08은 두 클래스의 평균, M18은 참가자별 paired difference 평균이다. count·효율은 비율이 아니므로 1을 넘을 수 있다. 산출 불가능하면 `null`이다.

- 원문 offset은 Python Unicode code point 기준, end exclusive다. UTF-16 offset을 그대로 넣지 않는다. 빈 인용, 범위 밖 인용, 원문과 다른 인용은 실패다.
- 사례의 input_artifact_ids에 포함된 JD·이력서·대화·평가 frame만 주장 근거로 허용한다. 다른 사례 자료나 prompt/model/judge 출력은 근거가 아니다. 위치 일치와 의미 지원은 별개다. `supported` 라벨과 유효한 인용이 함께 있어야 CSR 분자에 들어간다. critical claim은 둘 중 하나라도 없으면 실패다.
- `unknown`은 관측된 의미 상태다. supported, contradicted, unsupported 어느 것으로도 치환하지 않는다. `missing`/`abstain`은 측정값 부재로 coverage에 남긴다.
- 질문이 없는 `move_on`에서 질문 지표는 구조적으로 적용되지 않는다. 필수 질문 라벨을 임의로 N/A 처리하는 입력은 제공하지 않는다.
- 누락 출력은 M01의 실패다. 반복 trial은 정확히 1,2,3이어야 하며 중복 ID는 입력 오류다. 입력의 `status: pass` 같은 자유 점수 필드는 허용하지 않는다.
- G1 primary claim/question label의 누락과 미확정 gold는 완료 판정을 차단한다. G0 calibration은 accuracy와 coverage ≥ .90을 함께 요구하므로 abstain만으로 정확도를 부풀릴 수 없다.
- known-bad와 `role: oracle_probe`는 면접관 성공률 분모에서 분리한다. CF의 양쪽 사전 기대값을 모두 만족해야 성공이다. action 쌍의 결과도 별도 기록한다.
- 실패가 확인되면 FAIL, 필요한 증거가 없으면 INCONCLUSIVE, 모든 필수 조건이 만족할 때만 PASS다. 평균으로 critical 실패를 상쇄하지 않는다.


G0 자료를 실제로 수집하려면 [파일 배포·판정·조정 도구](g0-collection.md)를 사용한다. 전용 웹을 만들기 전에도 평가자별 원문·빈 CSV를 배포하고 기존 평가 입력으로 연결할 수 있다.

## 인간 gold 생성과 Judge calibration

1. 원문 JD와 직무 분석으로 requirement/observable criterion 및 accepted/excluded evidence를 확정한다. 파일 내용·버전·해시를 고정한다.
2. 모델 개발자와 독립된 실제 직무 전문가 두 명이 각 사례의 ask_required, allowed/prohibited actions, severity와 원자 의미 라벨을 따로 기록한다. 모델이 작성한 라벨은 인간 gold가 아니다.
3. 사전 guideline과 두 평가자의 원래 annotation을 artifact로 보존한다. 불일치는 세 번째 adjudicator가 해결하며 adjudication 이전 자료를 삭제하지 않는다.
4. 개발 set과 held-out calibration/regression set을 분리한다. 실제 사람·역할·independence를 `human_protocol`에 기록하고 guideline/annotation artifact ID를 연결한다. 식별자 선언 자체는 신원이나 독립성의 인증이 아니다. 해당 자료를 관리하는 평가 운영자가 진실성을 책임진다.
5. Judge는 원자 범주만 판정한다. 양/음성·critical 사례가 모두 포함된 held-out set으로 정확도, critical recall, judge/gold/annotation coverage, raw agreement, Cohen κ를 계산한다. 개발 대상 모델의 자기 점수는 받지 않는다.
6. 순서만 교환한 동일 Judge 입력의 라벨 지도를 `judge_order_labels` 두 개로 보존한다. 키·누락·라벨 차이를 코드로 검사한다. 사후 calibration 수치만 기재하지 말고 개별 판단을 넣는다.
7. G0를 통과한 뒤에만 실제 interviewer 모델의 G1 trial을 수집한다. 같은 case 원문이 바뀌면 dataset_version을 올리고 이전 보고서는 보존한다. rubric/threshold를 결과에 맞춰 같은 버전에서 고치지 않는다.

G0는 실행된 결정론적 reference checks, 10종 critical known-bad의 매회 검출, 독립 annotation/합의/κ/Judge coverage와 정확도를 모두 요구한다. 합성 annotation으로 숫자가 계산된다는 사실은 실제 판정기의 타당성 증거가 아니다. 코드의 테스트는 [`tests/evaluation`](../apps/server/tests/evaluation/)에서 실행한다.

## 현재 면접 루프 연결

[`adapter.py`](../apps/server/src/server/evaluation/adapter.py)의 `capture_loop(loop, versions, prompt_text=...)`는 실제 accepted state의 답변·인용·관측·이유·근거와 버전을 캡처한다. `confirm → clarify`, `deepen → deepen`, `transition → move_on`으로 매핑한다. transition 다음 정규 질문은 followup으로 세지 않는다. 현재 루프는 `explore`를 직접 출력하지 않는다.

`decision_trial(captured_decision, target_criteria, trial_index=1)`로 후보 평가 입력을 만들 수 있다. criteria mapping은 호출자가 명시한다. 관측 문장은 아직 원자화되지 않은 후보이며 support는 null, 질문 의미 라벨도 비어 있다. 독립된 원자화·판정으로 교체한 뒤 평가한다. 자동으로 supported를 붙이지 않는다.

현재 루프는 raw model 응답과 원문 JD를 보관하지 않는다. 프로필의 JD 요약을 원문 JD로 둔갑시키지 않는다. 캡처 결과의 `missing_inputs`에 원문 JD·raw model output·independent gold·원자화/의미 판정·반복 trial을 명시한다. 실제 G1 준비에는 요청/응답 경계에서 해당 원본을 별도로 수집해야 한다.

## 사용자 효과 자료

M17은 중복 source span을 허용하지 않으며 다섯 라벨을 모두 요구한다. pre/post 및 fixed/adaptive의 각 원본 artifact를 참가자에 연결한다. 추출 단위가 0개인 경우에도 해당 원본이 있어야 완료 자료다. 각 단위의 의미적 독립성/신규성은 외부 Judge와 gold 검증에 의존한다. 같은 의미의 paraphrase를 코드가 스스로 판별한다고 주장하지 않는다.

G2는 participant completeness ≥ .90, critical grounding=0, positive paired differences ≥ 2/3, mean difference>0, reflection Judge accuracy/coverage ≥ .90, 사전 고정한 floor/ceiling의 최대 집중률 < .80을 요구한다. critical grounding·decision 오류와 outcome source 오류는 STOP, 다른 알려진 미달은 REDESIGN, 통과는 PROCEED, 증거 부족은 INCONCLUSIVE다. floor/ceiling은 임의로 자료에서 추정하지 않고 instrument의 경계로 사전 지정한다.

G3는 승인 설계의 `paired-bootstrap-percentile-v1`만 지원한다. 참가자 단위 paired differences, seed=0, 10,000 resamples, nearest-rank 2.5/97.5 percentile을 사용한다. 사전등록 endpoint는 `VRU_difference_in_differences`이며 계획 표본 수·최소 효과·등록/첫 결과 시점·analysis hash를 요구한다. `registration_artifact_id`로 kind=`preregistration`인 원본 JSON artifact를 연결해야 한다. 그 내용의 `registered_at`, `floor`, `ceiling`, `planned_n`, `minimum_effect`, `method`, `endpoint`가 제출된 계획과 일치하지 않으면 실패다. 원본이 없으면 INCONCLUSIVE다. analysis hash에는 추출 단위가 0개인 phase의 원본도 모두 들어간다. lower95 > 사전 최소 효과, 계획 표본 충족 및 G2 통과가 필요하다. timestamp와 provenance는 외부 운영자가 제공하는 자료이며 코드만으로 과거 등록 사실이나 충분한 검정력을 인증할 수 없다. 확증 실험에서는 독립된 외부 사전등록 보관(등록 시점·원본 해시 확인)과 검정력 설계가 추가로 필요하다. 로컬 artifact가 실제 사전등록 기록이라는 사실은 오프라인 코드가 인증하지 않는다. 이 구현은 실제 G3 실험을 수행한 결과가 아니다.

## 구현 명료화

계약 version 0.1.0, implementation revision 1이다. 원문의 예시 코드에서 빈 반복 목록의 `all([])`, invalid span에 붙은 critical supported, `unsupported` enum 누락, semantic missing의 조용한 분모 제외를 허용하지 않도록 구체화했다. 원문 첨부 파일은 수정하지 않았다. 설계 결정은 [승인 설계](superpowers/specs/2026-11-10-evaluation-design.md), 구현·검증 기록은 [작업 기록](tasks/2026-11-10-evaluation.md)을 참고한다.

실제 앱의 JSON 내보내기에는 Gateway 요청/응답이 보존된다. [기록→검토 문항 변환](runtime-review.md)으로 원문과 확정 질문/관찰을 기존 라벨링 인터페이스에 옮길 수 있다. 프로필은 공고 원문을 대신하지 않으며 원자화·의미 판정·criterion 매핑·반복 trial은 후속 입력이다.

실제 모델의 반복 기록은 [실험 수집 명령](live-experiments.md)으로 별도 수집한다. 합성 evaluator 회귀 결과와 실제 interviewer 결과의 분모를 혼합하지 않는다.
