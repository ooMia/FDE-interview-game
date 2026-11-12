# 실제 출력과 의미 판정 연결

[`bindings.py`](../apps/server/src/server/evaluation/bindings.py)는 [실제 반복 수집](live-experiments.md)의 봉인 원본을 기존 [평가 코어](evaluation.md)의 Dataset으로 연결한다. 추가 모델 호출은 하지 않는다. 기존 A/B 기준선은 별도이며 이 도구가 기준을 다시 만들거나 인간 gold로 바꾸지 않는다.

## 실행

서버 폴더에서 실행한다. 출력 폴더는 새 경로여야 한다.

```sh
uv run --locked python -m server.evaluation.bindings prepare \
  /local/capture-run /local/prepared-bindings

# prepared-bindings/context.json을 보고 bindings.json에 외부 판정을 작성
uv run --locked python -m server.evaluation.bindings bind \
  /local/capture-run /local/prepared-bindings/bindings.json /local/bound-output
```

`prepare`는 원본 intent/outcome/export/receipt와 봉인 보고서를 오프라인 재검증하고 다음 파일을 만든다.

- `context.json`: 정확한 관찰·미확인 사항·이유, 실제 행동, 사용할 수 있는 인용 별칭, 프로필의 연습 기준과 원문.
- `bindings.json`: 판정자·출처·주장 원자화가 비어 있는 입력. 원래 모든 case/trial과 export hash가 들어 있다.
- `schema.json`, `facts.json`, `readme.md`: 입력 계약, 원래 분모·실패·CF 문맥 사실, 작성 방법.

캡처 당시의 13개 관련 코드·환경 버전이 일치하는 실행 환경을 사용한다. 다른 코드 조건에서 생성 재개나 재검증을 몰래 수행하지 않는다. 봉인되지 않았거나 손상된 실행은 거절한다. 실제 사용자 자료가 섞이지 않도록 이 버전의 연결 대상은 합성 자료·합성 답변 시나리오로 제한한다. 실제 이력서/참가자 기록의 검토는 [기존 runtime review](runtime-review.md)를 사용한다. 실제 출처를 synthetic으로 재표시하지 않는다.

## 판정 입력

`annotator_id`와 `annotation_origin`은 실제 작성 방식대로 입력한다. origin은 human 또는 synthetic이다. 이는 작성자의 선언이며 인간 참여·독립성의 인증은 아니다.

각 성공한 trial의 `spans`는 `observation`, `unknowns`, `reason`에서 의미 단위를 구분한다. `start`/`end`는 Python Unicode codepoint 위치이며 end는 포함하지 않는다. `text`는 해당 구간과 정확히 같아야 한다. 모든 비공백 문자를 분류하고 겹치는 범위는 허용하지 않는다. 이 검사는 문자 범위의 완결성을 확인하며 언어적 원자화의 정확성 자체를 보증하지 않는다.

주장인 구간에는 `kind: claim`, `criterion_id`, `citation_id`, `critical`, `evaluative`와 이유를 명시한다. criterion은 캡처 프로필에 이미 정의된 연습 역량이며, 원래 frame의 정확한 인용으로 Requirement/Criterion을 만든다. 새로운 JD 사실을 추론하지 않는다. 각 주장의 인용은 모델이 실제 남긴 답변 인용(`observed`)이나 근거(`base:0` 등) 중 선택한다. 다른 사례의 원문이나 임의 인용을 추가할 수 없다.

`support`는 supported/contradicted/unsupported/unknown 또는 null이다. null은 미판정이고 unknown은 외부에서 판정한 불확실성 라벨이다. 지원 여부를 문장이나 키워드로 자동 추정하지 않는다. `critical`/`evaluative`를 판단하지 않았으면 null로 남기고, 도구는 이를 false로 바꾸지 않고 미완료로 보고한다.

주장이 아닌 구간은 `kind: non_claim`과 제외 이유를 적는다. 주장 라벨을 함께 넣지 않는다. 전부를 제외해 주장이 없는 정상 출력으로 승격할 수는 없다. 실제 관찰·미확인 사항·이유의 의미 구분은 외부 판정의 책임이며 원문·제외 기록을 함께 보존한다.

질문 라벨 6개와 case gold가 없으면 그대로 미판정이다. transition으로 후속 질문 없이 끝난 trial에는 질문 라벨을 적용할 수 없다. 원래 실패·시간 초과 trial은 성공한 의사결정으로 판정하지 않는다. 일부 결정이 남아 있어도 원래 실행 상태를 유지하며 Dataset의 해당 raw_output은 null이다. 원본 export는 별도 model artifact로 남긴다.

## 출력과 해석

원자화/분류/작성자 정보가 불완전하면 `binding-report.json`에 `INCOMPLETE`와 구체적인 누락을 기록하고 Dataset은 만들지 않는다. 오류와 의미 미판정을 같은 것으로 다루지 않는다.

입력 연결이 완성되면 `dataset.json`과 `legacy-evaluation-report.json`을 만든다. 실제 action/질문 여부/인용은 원본에서 고정하고 외부 판정만 추가한다. 원래 case ID와 세 trial index, 실패한 trial까지 모두 유지한다. Dataset 버전은 판정 내용 해시를 포함한다. 원래 모델 export·capture manifest와 외부 판정도 artifact로 보존한다. 모델 출력 artifact와 판정 artifact는 일반 case의 근거 원문 목록에 넣지 않는다.

종료 코드 0은 준비/변환 성공, 2는 판정 연결 미완료, 3은 잘못된 입력·손상·기존 출력 경로다. 변환 성공은 평가 PASS가 아니다. G1 결과는 별도 보고서에서 확인한다. 기존 [개발 기준 v0.2](development-evaluation.md)는 계속 적용하며 v0.1의 인간 검증 요구를 개발 중단 조건으로 되살리지 않는다.

완료된 120회 suite에는 CF 기대값이 사전 등록되어 있지 않다. 이 도구는 모델 결과를 본 뒤 기대값을 만들어 M13을 통과시키지 않는다. 모든 원래 CF 쌍/문맥 비교 사실과 기대값 누락을 보고하고, 이 버전 Dataset의 formal pairs는 비워 둔다. calibration과 독립 gold, known-bad oracle 증거도 자동 생성/재사용하지 않는다. 필요한 평가 입력은 후속 연결 대상으로 남는다. 인간 검증·사용자 효과 주장은 false다.
