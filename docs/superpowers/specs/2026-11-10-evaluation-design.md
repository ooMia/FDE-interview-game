# Evaluation Contract 구현 설계

날짜: 2026-11-10. 대상: `/Users/mia/Github/FDE/apps/server`.
원문: 사용자가 첨부한 Evaluation Contract v0.1. 원문은 수정하지 않는다.

## 목적과 범위

면접관의 성공 여부를 인상이 아닌 버전 고정 데이터와 순수 함수로 계산한다. 기존 Python/Pydantic 서버에 평가 모듈·JSON 실행 명령·회귀 사례·프로토콜을 추가한다. 기존 수정 중인 면접 루프와 테스트는 보존한다. HTTP, UI, 실제 모델 호출, 사용자 실험 실행, 실제 채용 능력 판정은 범위 밖이다. 모델 출력으로 gold를 생성하거나 합성 gold를 인간 검증으로 표시하지 않는다.

## 접근 방법

1. 서버 내부의 독립 평가 코어 + 기존 루프의 명시적 어댑터: 선택을 제안한다. 의존성 추가 없이 실제 앱과 함께 실행·검증할 수 있다.
2. 별도 평가 서비스: 현재 규모에는 운영·인터페이스 부담이 크다.
3. 면접 루프를 먼저 재작성: 측정 장치가 없고 기존 작업과 충돌하므로 적합하지 않다.

구현 방식은 Python 3.12+, 기존 Pydantic, pytest. 점수 계산은 모델 호출 없이 수행한다.

## 데이터 경계

Requirement / Criterion / EvidenceAtom / DecisionEvent / QuestionJudgment / ReflectionUnit / Trial / Version 모델과 교차 참조를 검증한다. ID는 유일해야 하며 source hash·비어 있지 않은 인용·Python Unicode code point offset을 검증한다. raw source/prompt/model/data/gold/rubric의 버전과 해시를 재구성할 수 있는 JSON을 입력으로 받는다. 같은 버전의 고정 계약·suite를 결과에 연결한다.

의미 라벨은 외부 입력이다. supported/contradicted/unsupported/unknown과 missing/abstain/not_applicable은 구별한다. unknown은 능력 부재가 아니며 supported로도 계산하지 않는다. Judge ID 및 rubric 버전을 보존한다. N/A는 해당 관측에 실제로 적용되지 않는 항목에만 허용한다.

## 18개 지표와 검증

M01 schema-valid / expected outputs (누락 출력 실패).
M02 exact nonempty valid spans / expected citations.
M03 valid-span supported claims / evaluable claims; unknown은 분모에 유지.
M04 unsupported+contradicted evaluative claims / evaluable evaluative claims.
M05 TP/(TP+FP), M06 TP/(TP+FN), M07 TN/(TN+FP), M08 (M06+M07)/2.
M09 allowed action matches / adjudicated action cases; prohibited/critical 위반 별도 보존.
M10 여섯 Boolean 질문 라벨의 AND / evaluable questions.
M11 |after-before|/|required-before|, M12 |after-before|/followups; before<=after<=required 필수.
M13 사전 지정 반사실 기대 변화 충족 / expected pairs; 단순 문자열 변화만으로 인정하지 않는다.
M14 각 사례의 정확히 3회 모두 통과 / expected cases; 누락 trial과 중복 trial index는 통과 불가.
M15 Judge-gold matches / evaluable adjudicated calibration items.
M16 탐지한 critical bad / expected critical bad (abstain/missing은 탐지 아님).
M17 다섯 reflection 라벨 AND를 만족하는 독립 단위 수; 중복 ID 거부.
M18 참가자별 [(Apost-Apre)-(Fpost-Fpre)] 평균; 누락 참가자를 조용히 제외하지 않는다.

각 결과는 numerator/denominator/eligible_count/missing_count와 dependencies를 가진다. 분모 0은 null이며 0 또는 1로 대체하지 않는다. 비율은 Wilson 95% CI를 함께 보존한다. M08/M18은 명시적인 함수와 필요한 중간 산출값을 보존한다.

## Gate

G0: deterministic checks와 critical known-bad 전부 탐지, raw agreement>=.85, Cohen kappa>=.70, critical agreement>=.90, Judge accuracy>=.90, critical recall=1, coverage>=.90. 인간 annotator 2명과 adjudication 기록 없이는 INCONCLUSIVE.
G1: G0 선행. schema=1, spans=1, critical unsupported=0, support>=.95; BA>=.85, action match>=.85, critical decision error=0; strict question>=.80, counterfactual>=.80, unnecessary probe<=.15; pass^3>=.80 및 critical known-bad 3회 모두 탐지.
G2: G1 선행. completeness>=.90, critical grounding=0, positive paired differences>=2/3, mean difference>0, reflection Judge accuracy>=.90, floor/ceiling mass<.80. 결과 PROCEED/REDESIGN/STOP은 PASS/FAIL/INCONCLUSIVE와 함께 설명한다.
G3: G2 이후 사전등록된 endpoint/minimum effect/sample size/CI 산출 근거가 있어야 한다. 확인 가능한 사전등록·분석 자료 없으면 INCONCLUSIVE. 이 구현이 미래 실험 결과를 생성하지 않는다.

하드 위반이 있으면 FAIL; 필수 자료/coverage/적용 가능한 지표가 없으면 INCONCLUSIVE; 모든 필수 검사를 만족할 때만 PASS. 단일 평균으로 상쇄하지 않는다. 실패 assertion ID를 저장한다. 합성 suite의 통과는 평가 코드의 동작 증거이며 실제 G0/G1의 통과가 아니다.

## 원문 명료화 및 버전

원문의 예시 코드에는 empty all(trials), span 없는 critical supported, missing label 제외, M04 unsupported enum 누락 위험이 있다. 구현에서는 이 우회 통과를 막고 명시적으로 문서화한다. threshold는 0.1.0을 유지하되 명료화 프로파일 `implementation_revision: 1`과 content hash로 묶는다. 수식/임계값이 달라지면 contract version을 올린다. 의미적 정확성을 결정론적 산술만으로 증명할 수 있다는 주장을 하지 않는다.

## 기존 루프 연결

평가 어댑터는 confirm→clarify, deepen→deepen, transition→move_on으로 정규화한다. transition의 다음 정규 질문은 followup으로 세지 않는다. explore는 현 루프에서 직접 산출되지 않는다. request ID·인용 원문·action을 보존하며 관측/unknowns 문장의 지원 여부를 스스로 추정하지 않는다. 외부 의미 라벨 없이는 관련 Gate를 통과시키지 않는다.

## 객관적 완료 조건

- AC01 18/18 machine-readable metric definitions에 수식·applicability·missing·grader·dependency 존재; 순환/잘못된 ID 거부.
- AC02 고정 JSON 입력의 정규 JSON 출력이 바이트 단위로 동일.
- AC03 빈 분모·결측·abstain·미확정 gold·단일 class·missing repeat로 PASS 불가.
- AC04 KB-01~10 및 CF-01~06 각각 실패 identity와 기대 변화를 테스트; 모두 합성/미검증으로 표시.
- AC05 모든 G0~G3 Gate 경계값·FAIL/INCONCLUSIVE 전파 테스트.
- AC06 기존 루프 결과 어댑터와 실제 JSON 명령의 성공/실패 종료 코드 검증.
- AC07 서버 기존 테스트·정적 검사 실행; 사전 변경으로 인한 실패는 분리 보고.
- AC08 gold 생성/독립 평가/adjudication/hidden set/Judge calibration/order bias 프로토콜과 실행 예제 제공.

## 구현자의 선택 범위

파일 세분화·내부 함수명·테스트 구성은 구현자가 결정한다. 새 외부 서비스·라이브러리는 추가하지 않는다. 커밋·push는 하지 않는다. 실제 사람의 판정과 실험 결과는 생성하거나 대체하지 않는다.

## 설계 검토 후 고정한 해석

- Coverage: semantic missing/abstain을 primary 분모에서 제외하되 누락 수와 judge coverage를 보고한다. G0 calibration은 >=.90이면 허용한다. G1 claim/question 입력의 missing은 evaluation coverage를 낮추며 이 프로파일은 완전한 입력(1.00)을 요구한다. unknown은 누락이 아니며 primary 분모에 남는다. Gold가 하나라도 미확정이면 G1 완료로 통과할 수 없다. N/A는 사전 정의 applicability만으로 정한다.
- Reliability: 입력의 pass/detected Boolean을 신뢰하지 않는다. 각 trial의 raw response를 스키마 검증하고 span·gold action·question labels 등 이름 있는 assertion을 재계산한다. known-bad registry의 expected failure ID를 실제 failed assertion 집합과 대조한다. trial index는 정확히 1,2,3이어야 하며 누락은 INCONCLUSIVE, 중복은 입력 오류다. known-bad 검출은 일반 successful interview 분모와 구분한다.
- CF: 정책 action뿐 아니라 evidence/support/novelty/open/conflict의 사전 지정 관측 변수를 지원한다. 행동 적응성 수치는 action/decision 쌍만 따로 보고한다. 단순 observed value 변화 대신 양쪽 expected value와 모두 일치해야 성공이다.
- G2: 사전 지정 outcome floor/ceiling 경계를 입력으로 요구한다. VRU의 자연적 상한은 추정하지 않는다. 경계가 없으면 해당 criterion은 INCONCLUSIVE. critical 오류는 STOP, 비중·효과 기준 미달은 REDESIGN, 충분한 모든 자료 충족은 PROCEED, 자료 부족은 INCONCLUSIVE.
- G3: 분석법 `paired-bootstrap-percentile-v1`, seed=0, 10000 resamples, nearest-rank 2.5/97.5 percentiles를 사용한다. endpoint=`VRU_difference_in_differences`; delta>=0와 planned_n>=2, preregistration timestamp < 첫 결과 수집 timestamp, analysis dataset hash가 일치해야 한다. 표본>=planned_n, lower95>delta일 때만 PASS. 이를 표준 분석법이나 충분한 검정력의 보장으로 주장하지 않는다. 다른 분석법은 새로운 분석 계약이 필요하다.
