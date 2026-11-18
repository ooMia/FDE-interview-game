# 검증실 백엔드 연결·판단·마감 계약

- 상태: done
- 담당: Codex
- 갱신일: 2026-11-13

## 목표와 범위

기존 FDE BE에서 Ollama 우선·Groq fallback을 처리하고, 검증실에 진행 중 판단·정확한 인용·실행 출처를 제공한다. 최대 15분은 서버에서도 강제한다. 실제 회사의 평가 기준·성향을 확정하지 않는다.

## 근거와 결정

- 사용자: `/Users/mia/Documents/ChatGPT/FDE 면접 게임/fde-validation-lab/.env`를 서버에서 읽고, 클라이언트 단독 모델 호출 금지. 작업별 성공 기준 후 커밋.
- `conversation-poc-acceptance-2026-11-09.md`: 직전 답변의 확인·심화·전환, 원문 인용, 본인 발견 조건.
- `content/jd-research/profiles/wanted-369421.json`: fictional FDE 리드의 tone·questioning_style·priority·reactions·clarification_style을 practice_only에 반영.
- Groq 공식 structured outputs/reasoning 문서를 Context7로 확인. 정규화 후 기존 구조화 파서로 재검증한다. 키는 서버 전용 설정에서 마스킹한다.
- 현재 Local Ollama mDNS 실패 후 실제 Groq fallback 응답 확인. 합성 입력만 사용했다. Local Ollama 실제 성공과 인간 의미·효과는 미검증이다.

## 완료 조건

- [x] Ollama 성공이면 Groq 호출 없음, 적격 오류면 Groq 1회, 취소/컨텍스트 초과/인증·429 재시도 경계 검사
- [x] 진행 중 snapshot에 판단·원문 인용·제공자 실행 출처 노출, 원문 요청/비밀값은 제외
- [x] 절대 마감, 늦은 응답 차단, 답변 보존, 만료 세션 재개 방지
- [x] 가상 면접관·여섯 질문 검토 기준을 연습용으로 전달
- [x] 새·기존 export 형식을 정확히 허용, 변조된 persona 문맥 거부
- [x] 검증실 UI와 실제 합성 대화 연결 및 배포

## 작업 순서

1. Provider 경계: `ea3baa3` (28 테스트, 해당 파일 Ruff·Pyright 통과)
2. Snapshot/마감/가상 정책·export 호환과 API runtime 등록
3. 별도 lab 저장소의 웹 투영·로컬 실행기 연결
4. 합성 브라우저·실제 작은 provider 호출과 검증 범위 보고

## 검증 결과

<!--prettier-ignore-->
| 디렉토리 | 명령 또는 시나리오 | 결과·증거 |
| --- | --- | --- |
| apps/server | 전체 pytest | 590 passed, 로컬 포트 제한 PermissionError 1건 |
| apps/server | 같은 test_single_origin_http.py 재실행(포트 허용) | 1 passed |
| apps/server | 전체 Pyright | 0 errors / 0 warnings |
| apps/server | 전체 Ruff | 기존 11 진단 유지, 새 진단 없음 |
| apps/server | 수정 계약·session·main·reviewer·신규 테스트 Ruff | 통과 |
| lab qa | 작은 실제 provider 호출 | Ollama host_resolution 실패 → Groq 구조화 응답 성공; 합성 강제 connection 실패 → Groq 성공 |

## 인계

- BE와 lab은 별도 저장소이다. BE는 `feat/ollama-groq-validation` 브랜치에서 개발한다. lab runner는 이 체크아웃의 서버를 사용한다.
- 키·실제 이력서·실제 답변을 소스·예제·테스트 기록에 넣지 않았다.
- 원본 API/기계적 검증과 실제 질문의 의미 품질·사용자 효과를 구분한다.

## 최종 연결 결과

검증실 앱 `d9baf9c`를 기존 owner-private Site에 배포했습니다: https://fde-interview-lab.hyeonhak-kim-dev.chatgpt.site . 모델 호출은 로컬 BE에서 수행하므로 lab 폴더에서 `npm run dev` 실행과 명시적 백엔드 연결이 필요합니다. 서버 코드는 이 feature 브랜치에 커밋했으며 별도 원격 push/merge는 하지 않았습니다.

합성 HTTP/browser에서 9개 답변·각 주제 후속2회·확인/심화/전환과 정확한 인용, 본인 회고·서버 저장·비교·여섯 기준 직접 검토·대기 표시를 확인했습니다. 실제 Groq에서는 합성 답변2개와 정확한 인용·transition을 확인했고 반복 질문이 관찰되어 자연스러움은 미검증/보완 대상으로 보존했습니다.

다음 최소 실제 검증: Ollama 호스트 연결 복구 후 같은 합성 답변에서 반복 없이 확인/심화가 이어지는지 검토. Site→로컬 BE 브라우저 권한과 인간 참가자 효과도 미검증입니다.
