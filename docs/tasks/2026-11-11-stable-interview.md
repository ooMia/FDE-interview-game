# 이력서 면접의 생성 계약과 오류 복구 검증 — 2026-11-11

실제 이력서로 면접을 시작할 때 원문에 없는 인용이 생성되어 검증에 실패했던 사례를 다뤘다. 현재 작업 트리에 이미 있던 source-ID 계약·원문 복원·일시 오류 재시도 구현을 유지하고, 생성 스키마와 면접 루프의 공백 문자열 판정 불일치를 수정했다. 이번 추가 변경은 `interview_sources.py`의 네 필드 제약과 `test_interview_source_boundary.py`다. 기존의 다수 미커밋 변경을 이번 작업 전체로 간주하지 않는다.

## 검증할 계약

정본은 `wire_model()`의 Pydantic 모델과 여기서 생성한 JSON Schema다. 모델은 원문을 다시 작성하는 대신 `source_catalog`의 JD·이력서·답변 ID를 선택한다. 서버는 검증된 ID를 원문 구절로 복원하고 모델의 raw response는 그대로 남긴다. 공개 면접 API의 근거 표현은 변경하지 않았다.

<!--prettier-ignore-->
| 경계 | 지켜야 할 동작 | 증거 |
| --- | --- | --- |
| 생성 제약 | `text`, `intent`, `observation`, `reason`은 비공백 문자를 포함 | 수정 전 4 failed → 수정 후 4 passed |
| 근거 | 없는 ID와 원문 대신 작성한 인용 거부 | 실제 Gateway를 통과하는 합성 HTTP 오류 주입 |
| 출력 잘림 | `done_reason=length` 결과를 질문·결정으로 확정하지 않음 | 첫 질문·답변 단계 모두 검증 |
| 복구 | 잘못된 출력 2회 후에도 동일 세션에서 `ready`, retryable 오류 유지 | `/retry` 후 동일 interview ID로 성공 |
| 입력 보존 | CRLF·유니코드·양끝 공백 보존, 동일 제출 중복 방지 | 원문 및 질문·답변·결정 수 확인 |
| 실제 UI | 원문 파일 첨부 후 실제 모델의 첫 질문 표시 | ego-browser와 실제 Windows Ollama 두 모델 |

단순 JSON 모양 검증으로 질문의 의미적 타당성이 보장되지는 않는다. 참조 가능한 값의 enum, 원문 복원, 도메인 검증을 함께 유지한다. 이후에도 실패 사례 → 계약상 허용/금지 값 → 수정 전 실패 테스트 → 최소 수정 → 실제 Gateway/API → 브라우저 순서로 확인한다.

## 실행 결과

- 신규 경계 테스트 10개. 기존 source 계약과 합쳐 12 passed.
- 서버 전체 529 passed (40.71초).
- 변경 Python 파일 Ruff 통과, Pyright 0 errors. `git diff --check` 통과.
- 웹 51 passed, `vp check`, `vp run build` 통과.

서버 검증은 `apps/server`에서 `.venv/bin/python -m pytest` 및 `.venv/bin/python -m pytest tests/test_interview_source_boundary.py tests/test_source_contract.py`로 실행했다. 정적 검사는 변경 파일에 대해 `.venv/bin/ruff check --no-cache`와 `.venv/bin/pyright --pythonpath .venv/bin/python`을 사용했다. 웹 검증은 `apps/web`에서 위 `vp` 명령으로 실행했다.

실제 이력서 4,478바이트를 UI에서 첨부하고 JD `wanted-369421`을 선택했다. 서버에 전달된 원문 해시가 원본과 일치했다. 개인 원문은 저장소에 추가하지 않았다.

<!--prettier-ignore-->
| 모델 | 결과 | 실제 호출 수 | Gateway 호출 구간 |
| --- | --- | --- | --- |
| qwen3.5:4b-q4_K_M | 첫 질문 ready, 오류 없음 | 1 | 13.946초 |
| gemma4:e4b-it-q4_K_M | 첫 질문 ready, 오류 없음 | 1 | 22.514초 |

두 질문 모두 JD·이력서 근거를 포함하고 이력서 근거가 실제 원문 구절이며 질문 본문에 내부 source ID가 없음을 확인했다. 사용자 답변·회고는 제출하지 않았다. Qwen은 캡처 뒤 의도적으로 중단했고 Gemma는 이어갈 수 있도록 화면을 남겼다.

설정은 `num_ctx=32768`, `num_predict=1024`, `think=false`, `truncate=false`, `shift=false`였다. 기존 실패와 동일한 문서·JD·Gemma 모델이지만 생성 설정까지 동일한 대조 실험은 아니다. Gateway 구간은 클릭부터 화면 표시까지의 지연 측정이 아니다. 일시 장애는 합성 공급자 HTTP 전송으로 검증했으며 Windows 서버를 실제로 중단하지 않았다. 전체 면접의 의미적 품질이나 장기 부하 안정성을 입증한 결과로 확대하지 않는다.

## 재현 자료

이 실행의 로컬 증거와 ego-browser 재현 절차는 `/Users/mia/Documents/ChatGPT/FDE 면접 게임/outputs/source-contract-fix-2026-11-11/README.md`에 있다. `result.json`은 요약, `private/`는 원문을 포함하는 비공개 export·화면·격리 DB다. 기존 실패 기록은 별도 `resume-browser-e2e-2026-11-11` 폴더에 보존했다. 다음 실행은 고유 runId와 별도 증거 폴더를 사용하고, 불명확한 시작 요청을 다시 보내기 전에 세션을 대조한다.
