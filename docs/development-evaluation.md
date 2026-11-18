# 개발 평가 계약 v0.2

사용자는 B가 실제 인간의 응답이 아니라는 한계를 기록하되, **통계 계산에서는 B를 인간 평가자로 간주하는 가정** 아래 현재 자료의 통계량을 새 기준으로 정하고 개발을 재개하도록 요청했다. 이 문서와 `server.evaluation.development`가 그 개발용 실행 정책이다. v0.1의 인간 검증 요구를 추가 응답 대기의 근거로 적용하지 않는다.

## 바뀐 기준

v0.2는 현재 제출을 먼저 고정한 뒤 그 통계량을 향후 회귀 검사의 기준으로 사용한다. 기준선과 같은 데이터를 처음 평가한 PASS는 기준선 설정 결과이며 독립적인 검증이 아니다. 이후 같은 원문·규칙·평가자 역할에서 통계량이 기준선보다 나빠지는지 검사한다. 원문이나 규칙이 달라지면 새 기준 버전을 명시적으로 만들어야 한다.

<!--prettier-ignore-->
| 항목 | v0.2 개발 기준 |
| --- | --- |
| 판정쌍 비율, 중요 판정쌍 비율 | 고정한 현재 값 이상 |
| 쌍별 일치율, Cohen κ, 중요 항목 일치율 | 고정한 현재 값 이상 |
| 양성·음성 일치율 | 고정한 현재 값 이상 |
| 전체 항목 일치 비율, 합의/조정 후보 라벨 비율 | 고정한 현재 값 이상 |
| 미해결·실질 충돌 비율 | 고정한 현재 값 이하 |
| 결정론적 참조 검사, known-bad registry/recall | 실행 결과 100% 유지 |
| 독립 인간 gold·held-out·Judge calibration | 한계 및 후속 과제로 기록, 개발 G0의 선행 조건에서 제외 |

미응답과 abstain은 yes/no로 채우지 않는다. 비율의 분자·분모·해당하는 Wilson 구간, 혼동 행렬, κ와 표본 수를 함께 저장한다. 양성·음성 대칭 일치율은 가중 분모를 독립 표본 수로 취급하지 않고 원래 판정쌍 수를 기록하며 Wilson 구간을 생략한다. 부분 Judge 판정의 critical recall에는 미판정 양성의 분모와 누락 수를 보존한다. Judge가 실행되지 않았으면 정확도와 critical recall은 null이며 0% 성능으로 단정하지 않는다. 기준선은 판정 원본으로부터 재계산하여 검증하고, 원본·버전·통계·기준을 포함한 해시를 외부 인자로 고정한다. 통계만 편집하거나 평가 때마다 기준선을 자동 재생성하지 않는다.

## 출처와 가정

- A의 실제 출처는 human이어야 한다. B에만 명시적 인간 가정을 적용한다.
- 실제 `annotation_origin`과 원본 제출은 바꾸지 않는다. B가 synthetic인 사실과 `B_treated_as_human_for_statistics: true`를 별도 필드로 보존한다.
- 이 가정에 따른 일치도는 조건부 통계량이다. 실제 두 인간의 신뢰도나 검증된 전문가 gold로 주장하지 않는다.
- 현재 사례의 문맥 누락과 미해결 항목은 개선 대상으로 유지한다. 기준에 맞추기 위해 답을 고치지 않는다.

## 실행

서버 폴더에서 실행한다. 모든 출력은 새 파일이어야 한다. 실제 사용자 제출과 기준선은 소스 저장소 밖의 로컬 경로를 사용한다.

```sh
uv run --locked python -m server.evaluation.development freeze \
  /local/collection.json --version baseline-v1 \
  --assume-b-human --output /local/baseline.json

uv run --locked python -m server.evaluation.development evaluate \
  /local/baseline.json /local/collection.json /local/dataset.json \
  --baseline-sha256 BASELINE_HASH --assume-b-human \
  --gate G0 --output /local/development-report.json
```

`BASELINE_HASH`는 freeze 출력의 `baseline_hash`이다. evaluate는 이를 기준선 원본과 대조한다. `--gate G1`은 같은 개발 G0를 선행 조건으로 기존 메커니즘의 grounding·decision·question·reliability 규칙을 검사한다. 모든 의미 라벨과 반복 trial이 준비되었는지는 여전히 검사하며 누락을 임의로 통과시키지 않는다.

종료코드는 PASS=0, FAIL=1, INCONCLUSIVE=2, 잘못된 입력/파일=3이다. `gates.G0/G1`은 v0.2 개발 판정이며, 계약 버전·profile·가정·실제 출처·기준선 해시와 함께 해석한다. `legacy_human_protocol_report`는 v0.1 재현을 위한 별도 진단이며 현 개발 진행의 차단 조건이 아니다.

## 재개 범위

v0.2 G0 PASS이면 `permission.model_connection`, `web_implementation`, `G1_development`가 true가 되어 실제 면접 모델 연결·웹 구현·개발 실험을 진행할 수 있다. 합성 fixture에서의 G1 PASS는 그 fixture의 조건부 결과이며 실제 모델을 시험한 결과가 아니다. 실제 모델의 결과는 수집 후 같은 도구로 따로 평가한다.

`human_validated_claim`과 `user_effect_claim`은 false이다. G2/G3 사용자 효과나 일반화·인과 효과를 자동 허용하지 않는다. 이 구분은 개발 중단 조건이 아니라 결과를 보고할 때의 주장 범위이다.

원래 [v0.1 평가 명령](evaluation.md)의 계산 규칙과 기록은 보존한다. 현재 개발의 시작 조건은 이 v0.2 정책이며, 인간 평가자 추가 확보를 요구하지 않는다. 기준 변경의 결정은 [ADR 0001](decisions/0001-assumed-human-development-evaluation.md)에 기록했다.
