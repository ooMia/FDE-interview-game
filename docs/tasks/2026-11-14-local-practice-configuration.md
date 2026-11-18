# 로컬 면접 연습의 JD·질문 한도·감독관 설정

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-14

## 목표와 범위

로컬 연습 앱이 제공된 모든 JD와 기존 질문 상한 설정을 사용할 수 있게 한다. 사용자의
로컬 전용 지시를 따르며 공개 네트워크 배포를 추가하지 않는다. 현재15개 정본 프로필은
초기 채택12개와 참고3개다. 제외된 PM 공고는 작성된 프로필 JSON이 없어 새로 만들지 않는다.

## 근거와 결정

`load_profiles`는 기존 카탈로그를 정본으로 유지한다. `profile_catalog_scope` 기본selected는
기존소비자 동작을 보존하고, 로컬 실행기는 all을 명시한다. 초기1~3개·주제별후속0~2개·
전체60~900초 범위는 그대로 두며 고정값을 클라이언트에서 추정하지 않게 한다.
`session_config`에 비공개 입력을 포함하지 않는다. 과거 설정 누락은null로 표시하고
저장된 configuration이 있으면 정확히 복원한다. 감독관 성향은 서버 소유 프리셋이며
질문하는 면접관의 JD별 가상 페르소나와 역할을 구분한다. 실제 기업 성향은 미검증이다.

## 완료 조건

- [x] all 카탈로그는 채택·참고15개를 명시적 순서로 제공하고 참고 JD의 상세/면접 생성 가능
- [x] 임의 파일·제외 직무 자동 포함 금지 및 참고 파일 오류 시 부분 목록 반환 금지
- [x] 초기/후속/시간/문맥/감독관 설정의 snapshot·저장 재조회 보존
- [x] 감독관 스타일3종이 피드백 초점에 전달되고 기존원문근거·3축·점수미생성 유지
- [x] 테스트에서 실행 환경의 실제 Groq 키를 상속하지 않음
- [x] 전체 회귀·타입·변경파일린트 및 문서검사 통과 후 단위커밋

## 검증 결과

신규12개 회귀를 추가했다. 카탈로그·설정·성향을 구현하기 전11개 실패를 확인했고,
기존offline 피드백 테스트가 실행 환경의 실제Groq예비키를 상속해 ready가 되는 문제를
별도회귀로 재현했다. autouse테스트환경에서 Groq키/기존LLM변수를 제거해 테스트를 격리했다.
실제설정과키는변경하지 않았다. 관련86개 검사는 통과했다. 과거snapshot 회귀의JSON입력은 strict계약에 맞춰 model_validate_json으로 바로잡았다.

<!--prettier-ignore-->
| 위치 | 검사 | 결과 |
| --- | --- | --- |
| apps/server | PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider | 640 passed / 42.65s |
| apps/server | .venv/bin/pyright --pythonpath .venv/bin/python | 0 errors / 0 warnings |
| apps/server | 변경파일8개 ruff check | All checks passed |
| apps/server | .venv/bin/ruff check --no-cache . | 기존11건 유지, 새진단없음 |
| 루트 | git diff --check | 통과 |

합성 피드백 모델의 매개변수명이 프로토콜과 달라 최초 타입검사1건이 발생했다. body로 일치시킨 뒤 전체타입0을 확인했다. 새 API snapshot은 비공개 원문이나 프롬프트를 노출하지 않는다.

## 인계

lab 실행기는 FDE_PROFILE_CATALOG_SCOPE=all을 전달한다. 웹은 snapshot.session_config를
정본으로 사용한다. 감독관 성향은 생성 요청의 supervisor_style로 전달하며 이미 시작한
면접·재개·보관된 피드백의 설정을 새 화면 선택으로 바꾸지 않는다. 실제 모델의 성향
효과나 의미 정확성은 API 계약 테스트와 별도로 검증한다.
