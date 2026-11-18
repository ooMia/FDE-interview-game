# FDE 검증 흐름 앱 — 근거와 범위

확인일: 2026-11-12 (Asia/Seoul). 배포 데이터는 `dist/data.js`에 비식별 요약만 보관한다. 이 문서는 관리용 근거 목록이며 이력서·답변 원문을 포함하지 않는다.

## 기준 자료

- 코드: `/Users/mia/Github/FDE`, 확인 시 clean, HEAD `c4508d9` (2026-11-12).
- JD: 마키나락스 Forward Deployed Engineer - LLM (창원), `wanted-369421`, profile v1.0.0.
- JD 원본: https://www.wanted.co.kr/wd/369421. 기존 조사 확인일은 2026-11-07이며 현재 채용 상태를 재확인한 것은 아니다.
- 이력서: 2026-11-10 사용자 제공 초안, 4,478바이트, SHA-256 `af9ccdb41589d80d039424d15e23a6c3e9b546e12417f608ccd761c4f8acc9c4`.
- 원문 경력 주장은 미검증이며 개인 원문을 앱 소스·예제·배포물로 복사하지 않았다. 실제 이력서 세션의 사용자 답변·사전/사후 회고는 수집되지 않았다.

## 사용한 소스

<!--prettier-ignore-->
| 앱 내 source | 실제 로컬 근거 |
| --- | --- |
| 대화 PoC 기준 | `/Users/mia/Github/FDE/docs/conversation-poc-acceptance-2026-11-09.md` |
| 원본 API 시계 | `/Users/mia/Github/FDE/apps/server/src/server/interview_sessions.py:423–424` |
| 감독관 피드백 작업·검사 기록 | `/Users/mia/Github/FDE/docs/tasks/2026-11-12-supervisor-feedback.md` |
| source 경계 검증 | `/Users/mia/Github/FDE/docs/tasks/2026-11-11-stable-interview.md` |
| 합성 피드백 E2E | `/Users/mia/Documents/ChatGPT/FDE 면접 게임/outputs/supervisor-feedback-2026-11-12/README.md`, `result.json`, `completion-audit.json` |
| 실제 이력서 수정 후 성공 | `/Users/mia/Documents/ChatGPT/FDE 면접 게임/outputs/source-contract-fix-2026-11-11/README.md`, `result.json` |
| 실제 이력서 초기 실패 | `/Users/mia/Documents/ChatGPT/FDE 면접 게임/outputs/resume-browser-e2e-2026-11-11/README.md`, `result.json` |
| 이력서 메타데이터 | `/Users/mia/Documents/ChatGPT/FDE/outputs/user-resume-intake-2026-11-10/manifest.json` |
| 반복 수집 | `/Users/mia/Documents/ChatGPT/FDE/outputs/live-experiments-2026-11-10/result.md` |
| JD 프로필 | `/Users/mia/Documents/ChatGPT/FDE/profiles/wanted-369421.json` |

## 이번 조사에서 직접 실행한 검사

실행 위치: `/Users/mia/Github/FDE/apps/server`. 파일 수정 없이 2026-11-12에 실행했다.

- `.venv/bin/ruff check --no-cache .`: exit 1, **11 errors**. C901 3개, E501 7개, I001 1개.
- 위치: `src/server/experiment_response.py:32`; `src/server/interview_loop.py:36,39,40,314,328,353,354,355`; `tests/test_experiment_gateway.py:100`; `tests/test_interview_loop.py:3`.
- `.venv/bin/pyright --pythonpath .venv/bin/python`: exit 0, **0 errors, 0 warnings, 0 informations**. 과거 `test_interview_loop.py:111`의 7개 진단을 현재 미해결로 표시하지 않는다.
- 서버 538개·웹 56개 및 웹 check/build는 11월 12일 기존 실행 기록을 확인한 결과다. 이번 조사에서 전체 회귀를 재실행하지 않았다.

## 해석 제한

원본 서버는 `question_deadline=None`, `interview_deadline=None`을 반환한다. 관리 앱의 최대 15분 상한은 새로운 브라우저 진행 관리이며 원본 API의 강제 상한 검증으로 보고하지 않는다.

11월 11일 실제 이력서·JD 연결은 첫 질문까지만 검증했다. Qwen 13.946초·Gemma 22.514초는 Gateway 호출 구간이며 웹 클릭부터 표시까지의 지연이 아니다. 앞선 invalid_output 실패 원본은 수정 후 성공 기록과 분리 보존했다.

11월 12일 감독관 피드백은 합성 응답으로 회고·연결 실패·동일 면접 재시도·재조회·내보내기를 확인했다. Windows Ollama는 사용하지 않았다. 최초 브라우저 fixture의 profile ID 불일치가 공개되어 있으며 해당 export를 evaluation 입력으로 사용하지 않는다.

11월 10일 117/120 수집 성공은 의미 정확성 점수가 아니다. 실제 후속 대화의 타당성·사용자 신규 발견·Top 3 효과는 미검증이다. 기존 A/B 통계의 별도 개발 기준선을 이 앱의 지원자 Baseline이나 실제 인간 효과 검증과 혼합하지 않는다.

평가 기준과 페르소나는 연습용 가정이다. 실제 회사의 채점표·면접관 성향·채용 판정을 재현했다고 표시하지 않는다. 실제 발견은 모델 요약 전에 사용자가 자기 말로 적고 실제 발화에 연결하며, 사전 인식 대비 새로움과 유용성을 직접 확인해야 한다.

## 다음 가장 작은 검증

고정 JD·이력서와 사전 인식 → 실제 답변 1개 → 근거에 연결된 후속 질문 1개 → 사용자 자신의 발견 기록 → 사전/사후 비교. 새로운 발견이 없다면 없음으로 남긴다. 이 검증의 성공을 전체 15분 면접이나 일반화 가능한 제품 효과의 통과로 확대하지 않는다.

## 2026-11-13 구현으로 갱신된 범위

- BE `ea3baa3`: Ollama 우선·Groq fallback, server-only provider .env, 안전한 오류·실행 출처.
- BE `162cb3c`: 진행 중 판단·인용·실행 trace, 절대 15분 제한, 가상 persona 정책과 이전/현재 export 호환.
- 이제 연결한 개발 BE는 실제 interview_deadline을 반환합니다. 위 11월 12일의 null 설명은 이전 버전의 관찰이며 현재 구현 설명이 아닙니다.
- 실제 작은 Groq 호출과 실제 Groq 기반 합성 답변 2개를 검증했습니다. Ollama 호스트 조회는 실패했고, 모델의 반복 질문을 관찰했습니다. 의미·효과를 통과로 표시하지 않습니다.
- 질문의 원래 발행 시각이 API에 없으므로 UI의 질문·판단 타임라인은 ‘서버 기록 순서’로 표시합니다. 답변은 실제 received_at을 사용합니다. 임의로 추정한 시각을 실제 발행 시각으로 표시하지 않습니다.

## 2026-11-13 추가 검증

정본 결과는 [validation.md](validation.md)의 ‘Windows Ollama 및 최소 평가 갱신’을 따른다. 직접 Ollama 응답과 실제900초 경계는 통과했다. 재개 후 신뢰 LAN 주소 조회 실패가 다시 발생해 복수 답변·평가·토큰 및 성향 대조의 실제 호출은 아직 미실행이다. 기존 실패를 통과로 덮어쓰지 않는다. source_refs_v1은 원문을 손실 없이 연결하는 구현이며 실제 토큰 절감률과 품질 동등성은 별도 검증한다.

## 2026-11-14 현재 상태

[최신 검증 기록](validation.md#로컬-연습-다양화와-실제-ollama-재검증--2026-11-14)을 따른다.
로컬15개 JD·설정 동결·감독관 프리셋을 구현했고 실제 Ollama9답변 면접·평가·저장 복원,
참고JD 코칭형2답변, 브라우저 검증형1답변과 평가 표시를 확인했다. 모든 새 실기는 합성 자료다.
과거 연결 실패와 출력 오류·재시도는 보존한다. 한 쌍의 입력 토큰10.86% 감소와 품질 동등성
미통과를 함께 보고한다. 일반적 질문 의미·성향 효과·실제 사용자 발견 효과는 미검증이다.
이번 소스는 외부 게시하지 않았으며 API 키는 BE에만 있다.
