# 실제 모델 반복 실험 수집

이 명령은 실제 앱의 면접 세션·질문 루프·Ollama 연결을 사용한다. 모델이 만든 첫 질문에 사전에 작성한 답변을 제출하고, 다음 행동/질문을 받은 뒤 의도적으로 중단한다. 완전한 사용자 면접이나 사용자 효과 실험은 아니다. 수집 완료와 평가 통과는 별개이며 보고서의 `G1_status`는 `NOT_EVALUATED`다.

## 조건 고정과 실행

`apps/server`에서 설치된 환경을 사용한다. 아래 예제 설정을 복사하고 `model`을 실제 설치된 모델명으로 바꾼다. 모델을 자동 설치하지 않는다.

```sh
cp src/server/evaluation/fixtures/mechanism-model-config-example.json /tmp/fde-model-config.json
# /tmp/fde-model-config.json의 model을 사용자가 선택한 설치 모델명으로 수정
uv run --locked python -m server.evaluation.experiments \
  src/server/evaluation/fixtures/mechanism-capture-v1.json \
  /tmp/fde-model-config.json /tmp/fde-mechanism-run

# 앞선 프로세스가 종료된 것을 확인한 후 같은 조건으로 재개/재현
uv run --locked python -m server.evaluation.experiments \
  src/server/evaluation/fixtures/mechanism-capture-v1.json \
  /tmp/fde-model-config.json /tmp/fde-mechanism-run --resume
```

자료는 합성 공고 원문·프로필·이력서·답변으로 구성한다. 실제 모델 입력은 기존 면접 루프의 프로필 JD 근거·연습 기준과 이력서·답변이다. 별도 공고 원문은 검토/평가 자료로 보존하며 모델에 공고 전문을 추가 전송하는 기능은 아니다. 답변만 바꾼 12쌍(24사례)과 일반/경계 16사례를 각 3회 실행해 총 120개 trial을 수집한다. 별도 평가 코어의 known-bad 10종은 판정기 탐지 검사이며 interviewer의 성공 사례로 세지 않는다. 모델에 같은 첫 질문을 요청하지만 실제 질문·의도·출처가 같은지는 매회 측정한다. `pair_context_checks.comparable=false/null`은 비교 가능하다는 증거가 없다는 뜻이다.

manifest는 입력 전체, 유효 프롬프트/설정, 3회 반복, 모델 digest, Python/의존성 버전, 관련 코드 13개 파일의 해시, 연결·발견·생성 제한 시간을 고정한다. 실행 중 코드나 입력을 바꾸지 않는다. 조건이 달라지면 새 폴더를 사용한다. 해시는 일관성 검증이며 작성자의 신원이나 데이터의 인간 출처를 증명하지 않는다. 자료 출처는 작성자가 선언한 값이다.

## 원본과 복구

- `manifest.json`: 고정 조건과 run hash.
- `intents/`: 모델 호출 전 시작 기록.
- `outcomes/`: 원래 상태·경과 시간·오류 종류·전체 runtime export·provider 응답을 함께 원자적으로 기록한 원본.
- `exports/`: 기존 [검토 문항 변환](runtime-review.md)에 사용할 runtime JSON.
- `receipts/`: 원본 해시와 거기서 다시 계산한 행동/누락 관측. 복구 여부는 `reconciled`로 따로 기록한다.
- `progress.json`: 진행 표시. 프로세스가 살아 있다는 증거는 아니다.
- `report.json`: 전체 분모·상태·문맥 비교·미평가 항목을 담은 봉인 보고서.

전달된 HTTP 응답 본문은 상태 코드·JSON·schema 검사 전에 실험의 비공개 원본에 보관한다. 실패 본문과 모델의 thinking이 포함될 수 있으므로 실험 폴더를 공개하지 않는다. 이는 HTTP 클라이언트가 전달한 디코딩된 본문이며 패킷 캡처가 아니다. 전송/디코딩 실패로 본문을 받지 못하면 unavailable로 남는다. 일반 앱 API의 오류 응답이나 thinking 표시 정책은 바뀌지 않는다.

중복 실행은 OS 잠금으로 막는다. 원본 outcome이 있고 receipt가 없으면 같은 원본으로 복구하며 timeout/cancel/error를 성공으로 바꾸지 않는다. intent만 남은 trial은 `missing_response`, export만 있고 outcome이 없으면 `missing_capture_metadata`다. 해당 trial을 다시 생성하거나 분모에서 빼지 않는다. 완료된 원본·receipt·보고서는 재개 시 다시 검증하며, 손상/조건 불일치는 거부한다. 모든 trial이 기록된 실행은 모델 연결 없이 재현할 수 있다. 프로그램 전체를 종료하려면 사용 중인 프로세스에 중단 신호를 보낸다. 새 실행으로 덮어쓰지 않는다.

종료 코드: `0`은 모든 의사결정 수집 완료, `1`은 기록된 생성 실패/timeout/실행 오류, `2`는 중단 또는 원본 누락, `3`은 잘못된 입력·손상·사전 연결 불가다. `0`도 G1 PASS를 뜻하지 않는다.

## 후속 평가

모든 scripted answer의 실제 출처를 보존한다. 실제 이력서와 인간 답변은 저장소 예제에 넣지 않는다. A/B 기존 원본과 고정 기준선은 변경하지 않으며 B의 합성 출처도 유지한다. [개발 평가 v0.2](development-evaluation.md)에 따른 계산상 가정은 추가 인간 응답을 기다릴 이유가 아니다.

실제 출력의 의미 원자화·criterion 매핑·독립 판정/gold가 이 수집기에 자동 포함되지는 않는다. [평가 코어](evaluation.md)와 라벨링 인터페이스에 연결할 후속 입력이며, 생성 모델의 자기 점수를 gold로 채우지 않는다. 누락된 의미 판단은 미평가로 남긴다. G2/G3 인간 검증·효과 주장은 하지 않는다.

봉인된 수집 기록을 외부 원자화·기준·의미 라벨에 연결하는 명령은 [실제 출력 판정 연결](capture-bindings.md)을 따른다.
