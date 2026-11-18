# G0 파일 수집 도구

최종 웹 구현 전에 G0 판정 자료를 수집하기 위한 작은 중간 도구다. 기존 평가 코어를 재사용하며 별도 웹·HTTP API·DB·계정 시스템은 추가하지 않는다. 웹은 후속 단계에서 Study JSON, 원자 항목, 제출 검증, 합의 계산을 재사용할 수 있다. 이 중간 도구를 최종 웹 완료로 간주하지 않는다.

## 효율 판단

<!--prettier-ignore-->
| 선택 | 추가 작업 | G0 확인까지 | 재사용 |
| --- | --- | --- | --- |
| 파일 도구 | manifest, CSV 검증·조정·export | 사람에게 바로 배포 가능 | 원자 항목·버전/hash·검증 규칙 |
| 전용 수집 웹 | 위 항목 + 화면·API·draft 저장·역할 흐름 | 웹 전체 구현 후 | 상당 부분이나 화면은 조정 가능 |
| 실제 면접 웹부터 | 세션·진행·결과·모델 원본 기록 + 평가 수집 | 더 많은 선행 구현 필요 | 제품 기능에 직접 반영 |

사용자가 중간 산출물이 충분히 쉽다면 G0 우선을 허용했다. 현재는 기존 코어 옆의 파일 도구 한 모듈이 가장 작은 추가 경계이므로 선택했다. 시간은 실측하지 않았으며 시간/일 수치로 비교하지 않는다.

평가자가 CSV를 직접 편집하기 어려우면 [대화형 라벨링 CLI](labeling-cli.md)를 사용한다. 원문·문항을 보며 선택과 이유를 입력하고, 같은 collector에서 읽을 수 있는 제출 파일을 생성한다.

## 배포와 입력

서버 폴더 `apps/server`에서 실행한다.

```sh
uv run --locked python -m server.evaluation.collection prepare \
  src/server/evaluation/fixtures/collection-study-v1.json \
  /tmp/fde-g0-review \
  --reviewers expert-a expert-b --adjudicator expert-c
```

출력 디렉토리는 없어야 한다. 기존 폴더·결과 파일은 덮어쓰지 않는다. 배포 묶음은 다음으로 구성된다.

- `study.json`: 원문 artifact와 SHA-256, rubric, 50개 원자 항목, target Dataset hash. gold/Judge 정답 없음.
- `readme.md`: 합성 JD·관찰 기준·10개 답변 상황과 원자 질문. 각 평가자에게 동일한 자료를 제공한다.
- `reviewer-expert-a.csv`, `reviewer-expert-b.csv`: 자기 파일만 독립 작성한다. 상대 CSV를 전달하거나 상대 판정을 먼저 보여주지 않는다.
- `adjudicator-expert-c.csv`: 두 실질적 판정이 다른 항목만 제3평가자가 조정한다.
- `judge.csv`: gold 확정 후 별도 Judge 판정을 가져오는 양식이다. 인간 판정을 복사해 Judge 결과로 사용하지 않는다.

50개 항목 중 critical 플래그가 있는 것은 20개다. 이는 고위험 판정 항목이라는 뜻이며 실제 정답이 오류(yes)라는 뜻이 아니다. 정답은 실제 독립 평가자가 판정하고, 사례·rubric 타당성도 검토해야 한다. 이 예제의 출처는 synthetic이며, 사람이 판정해도 사례 자체의 출처 표시는 유지한다.

CSV 필드:

<!--prettier-ignore-->
| 필드 | 입력 |
| --- | --- |
| study_hash / reviewer_id / item_id | 배포값 유지 |
| annotation_origin | 실제 사람이 작성한 판정은 `human`, 합성 테스트 판정은 `synthetic`; Judge 실행 결과는 `model` |
| label | 질문의 명제가 참이면 `yes`, 거짓이면 `no`, 결정 불가능하면 `abstain`; 빈 값은 미응답 |
| reason | 판정/유보 시 어떤 원문·규칙에 근거했는지 입력 |

원문·문항·rubric을 변경하면 Study hash가 바뀐다. 변경한 자료로 새 양식을 배포하고, 이전 제출과 혼합하지 않는다. 실제 정답 자료·이력서를 소스 저장소의 예제로 넣지 않는다.

## 합치기와 조정

```sh
uv run --locked python -m server.evaluation.collection merge \
  /tmp/fde-g0-review/study.json \
  /tmp/fde-g0-review/reviewer-expert-a.csv \
  /tmp/fde-g0-review/reviewer-expert-b.csv \
  --output /tmp/fde-g0-collection.json
```

두 판정이 동일한 yes/no인 항목만 agreed다. 한쪽이라도 미응답/유보이면 missing, 두 실질 판정이 다르면 disputed다. 둘 다 유보했다고 정답이 확정되지 않는다. 조정자는 미응답을 대신 채울 수 없다. 원 평가자에게 추가 판단을 받고 새로운 제출 revision으로 수집한다.

충돌을 조정하려면 결과의 `left_sha256`, `right_sha256`을 조정 CSV의 해당 열에 넣는다. 충돌한 항목만 label/reason/annotation_origin을 입력하고 나머지 label은 비워 둔다. 두 원본 파일은 수정하지 않는다. `--adjudication FILE`로 다시 합치고 새 결과 경로를 사용한다. 원본 파일의 바이트가 바뀌면 이전 조정 기록은 거부한다.

Judge 결과를 수집한 뒤에는 `--judge FILE`로 합친다. Judge의 reviewer_id는 이후 Dataset의 `versions.judge_version`과 정확히 일치해야 한다. Judge 입력에는 인간 gold를 노출하지 않고, held-out 자료를 Judge 튜닝에 사용하지 않았는지도 별도로 확인한다.

출력 상태 `GOLD_READY`는 원자 라벨이 합의/조정으로 채워졌다는 뜻이다. `g0_status`는 항상 `NOT_EVALUATED`다. 파일 수나 ID만으로 실제 인간 독립성·held-out·G0 성공을 자동 선언하지 않는다. 원본 CSV·출처·SHA-256·미응답/유보 구분을 결과에 보존한다.

## 기존 평가 입력 연결

예제 Study는 `collection-base-v1.json`의 정확한 snapshot에 연결돼 있다. 다음 명령은 새 Dataset을 생성한다.

```sh
uv run --locked python -m server.evaluation.collection apply \
  src/server/evaluation/fixtures/collection-base-v1.json \
  /tmp/fde-g0-collection.json \
  --dataset-version g0-collected-v2 --gold-version g0-gold-v2 \
  --output /tmp/fde-g0-dataset.json

uv run --locked python -m server.evaluation evaluate \
  /tmp/fde-g0-dataset.json --gate G0
```

`apply`는 합친 gold 필드를 신뢰하지 않고 원본 CSV에서 재계산한다. target Dataset hash, rubric, case, source artifact ID·내용, case가 실제 볼 수 있었던 source를 검사한다. 새로운 dataset/gold version을 요구하며 기존 파일은 보존한다.

원래 Dataset의 provenance·HumanProtocol.independent·held_out 선언은 자동으로 생성/승격하지 않는다. 합성 판정을 human_adjudicated Dataset으로 내보내는 것도 거부한다. 독립성 선언이 이미 있다면 실제 두 평가자/조정자와 맞아야 한다. guideline과 원본 annotation 묶음은 해시가 있는 artifact로 기록한다.

예제 base의 provenance는 synthetic, HumanProtocol은 미확정이다. 실제 사람들의 판정과 Judge 결과, SME의 rubric 검토 및 독립성/held-out 증거가 없으므로 예제의 G0가 통과했다고 주장하지 않는다. 운영자가 이 증거를 실제로 확인해 별도의 새 버전 Dataset으로 확정해야 한다. G0 gate의 최종 판정은 기존 평가 코어가 수행한다.

## 경계와 후속 웹

이번 중간 도구는 G0 원자 calibration 수집을 우선한다. 실제 면접 데이터·case의 action gold 수집·사용자 실험·웹 영속 저장은 추가 작업이다. 최종 앱에서 필요한 수집 UI를 만들 때에도 같은 Study/item ID/hash와 판단 유보 규칙을 유지한다. [평가 계약 실행 안내](evaluation.md)를 함께 따른다.
