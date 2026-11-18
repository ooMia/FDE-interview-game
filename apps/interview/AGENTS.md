# 면접 앱 작업 안내

이 앱이 로컬 준비·면접·회고·비교·실험 화면과 빌드를 소유한다.
프로젝트 진입은 [루트 안내](../../AGENTS.md), 실행과 이전은 [README](README.md)를 따른다.
src/practice/는 이전 practice에서 재사용한 실제 순수 로직이다.

<!--prettier-ignore-->
| 바꿀 동작                  | 담당 코드                                                                           | 가장 가까운 검증                                           |
| -------------------------- | ----------------------------------------------------------------------------------- | ---------------------------------------------------------- |
| 답변 재시도·중단 후 재개   | src/features/interview/InterviewApp.tsx, api.ts, runtimeDraft.ts                    | vp test run src/features/interview/InterviewApp.test.tsx   |
| 기존 기록·초안 복원        | src/features/archive/, src/features/interview/DraftBoundary.tsx, scripts/history.py | vp test run src/features/archive 및 npm run test:runner    |
| 같은 Baseline의 Top 3 비교 | src/features/interview/PracticeReview.tsx                                           | vp test run src/features/interview/PracticeReview.test.tsx |
| JD 순서와 지원 자료        | src/features/preparation/                                                           | vp test run src/features/preparation                       |
| 모델 실험과 탭 이동        | src/features/experiment/                                                            | vp test run src/features/experiment                        |

상호작용·현황 로그의 변환은 src/features/log/logEntries.ts, 필터·검색 UI는 ActivityLog.tsx, 조회 연결은 WorkspaceLog.tsx가 소유한다. 가까운 검사는 vp test run src/features/log다.

답변 제출 ID·기록 의미·백엔드 계약을 바꾸기 전에 호출자와 대응 회귀 테스트를 확인한다.
HTTP와 API 오류는 src/api/client.ts가 소유한다. 모델 호출·키·fallback은 서버가 소유한다.
기존 두 브라우저 저장 키와 선택 보관을 보존한다. 가져온 초안은 명시적 보관 선택 뒤 저장한다.
손상 원본과 다른 탭의 변경을 덮어쓰지 않는다. 테스트와 Git에는 합성 자료를 사용한다.
개발 도구와 버전은 package.json·lockfile이 정본이다. Vite+ 문서는 node_modules/vite-plus/docs에 있다.
검증은 vp check, vp test, vp run build, npm run test:practice, npm run test:runner를 사용한다.
레이아웃 합성 예시는 ?lab=layout에서 연다.
