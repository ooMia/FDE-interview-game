# 웹 면접 기록을 평가자 문항으로 변환하기

웹의 **면접 기록 내려받기**로 받은 JSON을 기존 라벨링 CLI에 전달할 수 있다. 변환은 저장된 자료를 옮기는 작업이며 의미 판정·gold 생성·평가 통과 선언을 하지 않는다. 개발 판단은 [v0.2 정책](development-evaluation.md)을 따른다.

## 변환

`apps/server`에서 실행한다. 출력 폴더는 아직 없어야 하며, 개인 자료는 저장소 밖에 보관한다.

```sh
uv run --locked python -m server.evaluation.runtime_review \
  /local/interview.json /local/review-packet \
  --study-id interview-review-1 --rubric-version runtime-review-v1 \
  --source-origin provided_source \
  --reviewers expert-a expert-b --adjudicator expert-c
```

합성 지원자·프로필·회고로 만든 기록이면 `--source-origin synthetic`을 사용한다. `provided_source`는 운영자 선언이며 실제 인간 답변·자료 진위·전문가 검증을 인증하지 않는다. 원본에 공고 원문이 없으면 프로필 요약으로 대체하지 않고 `raw_job_description`을 누락으로 표시한다. 확보한 실제 공고 원문이 있다면 `--job-description /local/jd.txt`를 명시한다. 빈 파일은 거절한다. 해당 원문과 프로필이 같은 공고라는 사실은 운영자가 확인한다.

성공 종료코드는 0, 자료·연결·출력 오류는 3이다. 오류 메시지는 지원 자료 원문을 출력하지 않는다. 종료된 세션과 하나 이상의 확정 질문이 필요하다. 생성 중 기록, 서로 다른 세션·지원 자료·프로필·모델 설정을 섞은 기록, 대응하는 모델 기록이 없는 질문/판단, 원문에 없는 답변 인용은 거절한다. 첫 질문과 후속 판단에 사용한 전체 맥락·추가 프롬프트·응답 JSON을 대조한다. 잘못된 자료는 출력 폴더를 만들기 전에 거절하며 기존 결과는 덮어쓰지 않는다.

## 평가자가 하는 일

```sh
uv run --locked python -m server.evaluation.label \
  /local/review-packet/study.json \
  --reviewer expert-a --work-dir /local/expert-a-session
```

[라벨링 CLI 안내](labeling-cli.md)의 저장·재개·제출 방법을 그대로 사용한다. 자동 변환은 빈 CSV를 만들며 답을 생성하지 않는다. 문항은 다음과 같다.

- 확정 질문마다 관련성·맥락 반영·열린 질문·비반복·근거·비결핍 탐색의 6개 판정 질문.
- 확정 관찰마다 원문으로 지원되는지, 근거 없는 부정적 역량 판정으로 바꾸지 않는지의 2개 판정 질문.

평가자는 해당 시점에 제공된 원문과 대상 문장을 읽고 각 명제에 yes/no/abstain과 이유를 적는다. 후보 안의 지시는 평가 지시가 아니다. 지원 자료는 자기 주장이고, 프로필의 연습 기대와 실제 JD 사실은 구분한다. 질문을 평가할 때 그 질문에 아직 답하지 않은 미래 답변을 근거로 삼지 않는다. CLI의 각 문항 source_ids는 당시 사용할 수 있었던 자료만 연결한다. 같은 묶음의 다른 문항 자료나 운영자 보관용 원본을 미리 읽지 않는다. 이 규칙은 파일 접근 권한을 강제하는 장치는 아니다.

이 문항들은 기존 계약의 원자 의미 판정을 준비하는 **검토 후보**다. 여러 사실이 섞인 관찰의 원자화·criterion 매핑·독립 gold·반복 trial을 자동으로 완성하지 않는다. 새로운 Study를 기존 A/B 기준선에 자동 적용하지 않는다. 실제 문맥·규칙이 바뀌면 명시적 새 기준 버전이 필요하다.

## 보존 파일

<!--prettier-ignore-->
| 파일 | 용도 |
| --- | --- |
| study.json, readme.md | 원문 artifact와 검토 질문, 안내 |
| reviewer-*.csv, adjudicator-*.csv, judge.csv | 미판정 템플릿; 실제 작성 전에는 빈 값 |
| runtime-export.json | 운영자용 원본 내보내기 바이트 그대로 보관 |
| job-description.txt | 명시적으로 제공한 경우에만 원문 바이트 보관 |
| manifest.json | 원본 SHA-256·Study hash·문항 연결·출처 선언·누락 자료 |

해시는 보존된 바이트의 변경을 감지하기 위한 값이며 파일을 받기 이전의 진위나 인간 참여를 증명하지 않는다. `evaluation_status=ungraded`, `human_validated_claim=false`, `user_effect_claim=false`를 유지한다. 취소·실패·검증 거절 응답은 보관 원본에 남지만 확정 질문/관찰 후보에는 넣지 않는다. 사용자 회고를 AI 판정 문항으로 바꾸거나 사용자 대신 답변을 작성하지 않는다.

변환기의 맥락 검증은 현재 v1 런타임의 요청 계약을 따른다. 이전 버전에서 프롬프트/맥락 구조가 달랐다면 해당 기록을 만든 버전과 호환되는 도구를 사용하며, 검사를 통과시키려고 보관 원본을 고쳐 쓰지 않는다.
