# 평가자용 재사용 라벨링 인터페이스

- 상태: done
- 갱신일: 2026-11-10

## 요청과 선택

사용자가 재사용 가능한 라벨링 WebUI 또는 CLI 제작을 요청했다. 기존 Study/CSV 계약을 재사용하는 대화형 CLI를 선택했다. 새 API·웹·의존성 없이 평가자가 원문·문항을 읽고 판정·이유만 입력하도록 한다.

## 완료 조건

- [x] 임의 Study의 문항·현재 원문·대상·판정 질문 표시
- [x] 판정과 필수 이유, 초안 자동 저장·이전/다음·미응답 이동
- [x] 종료/EOF/Ctrl+C 후 같은 명령으로 재개
- [x] 누락 제출 거부와 최종 확인, 기존 collector CSV 호환
- [x] 제출 원본 보존, 동시 실행·타인 폴더·초안 불일치 방지
- [x] 제출 중단 시 부분 CSV를 남기지 않는 원자적 확정
- [x] 실제 합성 CLI 실행과 사용자 안내
- [x] 최종 전체 테스트·정적 검사 기록

## 독립 검토

제출 CSV의 직접 쓰기가 중단되면 재개가 막히는 Important 결함을 재현 후 수정했다. 임시 파일 fsync 후 no-overwrite 원자적 확정으로 변경했다. 해결 방법이 불명확한 오류 안내도 안전한 문구로 구분했다. 중단/재개와 CLI 오류 안내 테스트를 RED→GREEN으로 확인했다.

## 검증

<!--prettier-ignore-->
| 검증 | 결과 |
| --- | --- |
| 신규 라벨링 테스트 | 14 passed |
| 전체 서버 pytest | 376 passed (baseline 362 + 신규 14), 4.87초 |
| 신규 평가 소스·테스트 Ruff | 통과 |
| 신규 평가 소스·테스트 Pyright | 0 errors |
| 실제 합성 명령 실행 | 문항 표시→입력→제출, 종료코드 0; origin=synthetic |
| 중단된 제출 쓰기·재개 회귀 | 부분 CSV 없음, 같은 명령으로 제출 가능 |
| 기존 수정 3파일 SHA-256 | 작업 시작 시점과 모두 동일 |
| 문서 링크 / git diff --check / trail build | 통과 / 통과 / 74파일 갱신 |

검증 위치는 apps/server다. 명령은 `PYTHONDONTWRITEBYTECODE=1 .venv/bin/python -m pytest -p no:cacheprovider -q`, `.venv/bin/ruff check --no-cache src/server/evaluation tests/evaluation`, `.venv/bin/pyright --pythonpath .venv/bin/python src/server/evaluation tests/evaluation`이다. 기존 전체 정적 검사 오류가 있는 파일은 변경하지 않았다. 실제 Windows 실행은 미검증이다. commit/push는 하지 않았다.
