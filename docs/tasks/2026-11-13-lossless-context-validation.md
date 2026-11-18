# 무손실 문맥과 Ollama 실제 검증

- 상태: in_progress
- 담당: Codex
- 갱신일: 2026-11-13

## 목표와 범위

기존 local Ollama 우선/Groq fallback 경계를 유지하며 lab 소비자에 무손실 문맥 정책·측정치를 연결한다. 전체 이전 답변/직전 답변을 요약으로 삭제하지 않는다. 평가·성향은 연습용이며 실제 기업 채점표로 주장하지 않는다.

## 완료 조건

- [x] full 기본값과 이전 export/재개 호환; lab에서 명시적 source_refs_v1 사용
- [x] JD·이력서 중복만 참조화; 공백까지 복원 가능; reviewer 변조 거부
- [x] 측정된 입력/출력/선택적 캐시 계측만 공개; 미측정 null; raw 요청·응답 비노출
- [x] 전체 회귀 628 통과, Pyright0, 기존 Ruff11 분리
- [x] 실제 Ollama 직접 구조화 응답 및 실제900초 경계
- [ ] 동일 모델의 full/source_refs_v1 실제 토큰·질문 의미 대조
- [ ] 실제 복수 답변/9답변 종합 평가 및 성향 초점 대조

## 근거와 결정

f68bc27는 명시적 문맥 투영, e500003은 계측/정책 전달을 소유한다. 최소3축 평가/원문 인용/회고 우선 계약은 기존 감독관 평가를 재사용한다. 문맥 원문을 손실 없이 유지하되 모델 해석 동등성이나 토큰 절감률을 검증 없이 주장하지 않는다.

## 검증 결과

<!--prettier-ignore-->
| 디렉토리 | 명령/시나리오 | 결과 |
| --- | --- | --- |
| apps/server | PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -q -p no:cacheprovider | 628 passed |
| apps/server | .venv/bin/pyright --pythonpath .venv/bin/python | 0 errors / 0 warnings |
| apps/server | .venv/bin/ruff check --no-cache . | 기존11건(C9013/E5017/I0011) |
| 루트 | trail build | 인덱스 갱신 성공, 캐시는 ignored |
| lab/qa/ollama-v3 | connectivity.json | 직접 Ollama 성공; cold load273.105초/total273.825초 |
| lab/qa/ollama-v3 | deadline-live.json | 실제900.382초 경계 통과, 늦은 제출 거부·기록 보존 |
| lab | 합성 API/브라우저 9답변 회고/평가/재조회 | 계약·표시·복원 통과; 실제 모델 평가와 구분 |

프로젝트 가상환경을 생략한 최초 타입/실행기 검사에서 외부 모듈 누락이 발생했다. owning apps/server의 --pythonpath를 명시한 타입검사는0, lab 실행기 테스트는 해당 Python의 pytest로2개 통과했다. 잘못된 환경의 진단을 잔여 코드 오류로 표시하지 않는다.

## 인계

현재 신뢰 호스트가 허용된 LAN 주소로 해석되지 않는다. 공인 DNS 응답은 allowlist 밖으로 거부하며 대역을 확대하지 않았다. 과거 확인한 사설 주소도 timeout이다. Windows의 현재 LAN 주소 또는 mDNS 복구가 필요하다. 다음 검사는 lab qa/ollama-v3/live-suite.py의 readiness와 같은 합성 답변의 full/source_refs_v1 한 쌍이다. 실제 이력서/답변을 저장소 fixture에 복사하지 않는다.
