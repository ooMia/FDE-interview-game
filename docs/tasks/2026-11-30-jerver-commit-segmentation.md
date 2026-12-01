# Jerver 변경 검토 및 커밋 분리

- 상태: in-progress (마지막 문서 커밋 직전 기록)
- 담당: ChatGPT / mia
- 갱신일: 2026-11-30
- 작업 경로: /home/mia/Github/FDE-interview-game
- 브랜치: chore/jerver-migration
- 문서 커밋 직전 HEAD: 5291343be48c2cb09cf727269e6a112424bb2755

## 목표와 범위

기존 변경을 검토하고 수정 목적과 의존성에 따라 로컬 서명 커밋으로 분리한다. 기존 119개 변경 경로 및 이 작업 기록 1개를 대상으로 한다. 제품 소스는 추가로 수정하지 않았으며, 검증 결과에 맞춘 문서 정정만 수행했다. 커밋 분리와 제품 마이그레이션 완료는 별개다. 원격 push 및 merge는 범위 밖이다.

## 근거와 결정

- 기존 설정 커밋: `390eed6` — `chore: support local-dev-mcp for jerver`. 루트 workspace의 Gradle 레시피를 사용했다.
- 최초에는 GnuPG 서명 준비 오류로 중단됐다. 사용자가 오류 해결을 알린 뒤 HEAD 및 index를 재관측했다. 인덱스는 비어 있었고 기존 변경 119개 및 작업 기록이 모두 남아 있었다.
- 기존 포맷 53개와 추가 후보 15개를 다시 검토하고 68개를 단일 포맷 커밋으로 분리했다.
- Gradle의 WebFlux 의존성과 gateway 구현을 함께 커밋했다. 원래 HEAD는 미추적 gateway 타입을 참조했으므로 모든 중간 커밋이 각각 빌드 가능한지는 검증하지 않았다.
- 전체 경로를 중복·누락 없이 분류했다. 각 커밋에서 정확한 staged 경로, HEAD, branch, index fingerprint 보호 조건을 사용했고 실제 커밋 diff 및 변경 경로를 비교했다.
- 기존 변경을 보존하는 로컬 커밋으로 요청을 해석했다. 기능 결함은 후속 항목으로 남기며 제품 완료·병합 승인을 의미하지 않는다.

## 완료 조건

- [x] 기존 변경 119개 및 작업 기록 1개 분류
- [x] GnuPG 서명 준비 오류 해소 및 서명 커밋 검증
- [x] 포맷·게이트웨이/빌드·생명주기·요청 검증·테스트 커밋의 실제 경로 검증
- [x] 최종 코드 상태 빌드 및 의존성 검사 결과 확인
- [x] 문서와 검증 범위 불일치 정정
- [ ] 마지막 문서 커밋 생성 및 최종 clean 상태 확인 (이 문서를 포함하는 커밋과 최종 응답에서 관측)
- [ ] 제품 마이그레이션 후속 결함 해결 및 재검증 (별도 작업)

## 커밋 기록

| SHA               | 메시지                                                       | 파일 수 | 검증                   |
| ----------------- | ------------------------------------------------------------ | ------: | ---------------------- |
| 390eed6           | chore: support local-dev-mcp for jerver                      |    기존 | 재개 기준              |
| 62d630c           | style: normalize Jerver Java formatting                      |      68 | 서명 및 경로 검증      |
| 5eb3630           | feat: add Ollama gateway and configure Jerver build          |      11 | 서명 및 diff/경로 검증 |
| e9bccc6           | feat: add interview question limits and dependent deletion   |       7 | 서명 및 diff/경로 검증 |
| 2f79ec0           | fix: validate nested interview reflection inputs             |       5 | 서명 및 diff/경로 검증 |
| 5291343           | test: strengthen Jerver persistence and integration coverage |      16 | 서명 및 diff/경로 검증 |
| 이 기록 포함 예정 | docs: align Jerver workflow and migration status             |      13 | 커밋 후 검증 예정      |

## 검증 결과

| 디렉터리    | 명령 또는 시나리오                                        | 결과·증거                                                                                                                                                               |
| ----------- | --------------------------------------------------------- | ----------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| apps/jerver | MCP jerver_build: ./gradlew build --console=plain         | exit 0, BUILD SUCCESSFUL. Job Tzrr7LEE5NjMikAQ33bZNGxizXKpCZ0B. 13 tasks: 2 executed, 11 up-to-date.                                                                    |
| apps/jerver | test, integrationTest, spotlessCheck                      | UP-TO-DATE. 이번 재개에서 테스트 본문이 새로 실행되지는 않았다.                                                                                                         |
| apps/jerver | build/reports/tests/test/index.html                       | 기존 보고서: 156 tests, 0 failures, 2 skipped. 주석뿐인 Model/Profile controller 테스트 7개 포함.                                                                       |
| apps/jerver | build/reports/tests/integrationTest/index.html            | 기존 보고서: 3 tests, 0 failures, 0 skipped. 목록 영속성 조회·400 검증·404 오류. 전체 면접 흐름은 미검증.                                                               |
| apps/jerver | MCP jerver_dependency_check: buildHealth                  | exit 0, BUILD SUCCESSFUL. Job 1HisBGHZ9F1f82gq_Y7i92CW-stmrq0-. 비치명적 의존성 위반 보고.                                                                              |
| apps/jerver | build/reports/dependency-analysis/build-health-report.txt | Spring Boot starter 9개 및 springdoc starter 1개 제거 권고, Jackson/Reactor/Netty/Spring 등 직접 선언 권고. starter의 런타임 역할까지 검토하기 전 자동 제거하지 않는다. |
| 저장소 루트 | guarded commit_project_changes                            | 5개 서명 커밋 생성 및 로컬 서명 검증 성공. 이전 GPG 오류 해소.                                                                                                          |
| 저장소 루트 | git diff --check 및 강제 테스트 재실행                    | 등록 레시피 없음. 미실행.                                                                                                                                               |

## 제품 마이그레이션 후속 검토 항목

1. **답변 제출 경계 조건:** `M/service/InterviewServiceImpl.java`의 submitAnswer는 제출 대상 질문을 포함한 저장 질문 수를 세고 `>= maxRegular/maxFollowups`에서 409를 낸다. maxRegular=1에 첫 질문이 존재하면 해당 답변을 거부하는 경로다. 질문 생성 한도와 이미 생성된 질문에 대한 답변 허용을 구분하는 회귀 테스트가 필요하다.
2. **생성 타임아웃:** `M/config/OllamaGatewayConfig.java`의 기본 HTTP responseTimeout은 10초이고 `M/gateway/OllamaGatewayImpl.java`의 비스트리밍 chat 제한은 120초다. 하위 HTTP 제한이 먼저 적용될 수 있어 생성과 조회의 타임아웃을 일관되게 다뤄야 한다. 지연 응답 재현 테스트는 미실행이다.
3. **연결 실패 오류 계약:** gateway는 HTTP 상태 오류를 변환하지만 연결 거부·일부 타임아웃을 ModelGatewayException으로 변환하지 않는다. 정적 검토상 새 모델 조회 경로에서 일반 500 처리로 이어질 수 있다. 실제 연결 거부 HTTP 테스트는 미실행이다.
4. **기존 검증 공백:** receivedAt 재조회 및 optimistic locking 테스트는 disabled 상태이며 대응 통합 테스트가 없다. 삭제된 FullInterviewFlowIntegrationTest는 주석뿐인 골격이었고, 새 persistence 테스트가 전체 흐름을 대신하지 않는다.
5. **계약 검토:** GenerationMetricsResponse의 기존 필드 세 개가 공급자 필드 여섯 개로 바뀐다. 현재 assembler는 빈 generationTrace를 반환하므로 실제 응답 데이터 손실은 입증하지 않았다. gateway의 요청 ID·thinking 처리도 별도 계약 검증이 필요하다.
6. **문서 불일치:** epic의 story 표가 중복되어 story 6이 todo와 in-progress로 동시에 나타나고, story 파일은 done이다. 전체 엔드포인트의 PostgreSQL 검증 및 tests-first 완료 근거는 없다. 이번 문서 커밋에서 중복 표, story 6 상태 및 검증 범위, test 명령과 buildHealth 설명, 미등록 jacocoTestReport 예시를 정정했다.
7. **역사적 계획:** `docs/superpowers/plans/2026-11-20-jerver-interview-domain-completion.md`는 완료 증거가 아니다. 현재 삭제된 전체 흐름 테스트 및 오래된 명령이 있어, 과거 계획임을 밝히고 현재 testing guide를 연결했다.

## 인계

- 서명 오류는 해결됐다. 서명 해제 또는 unsigned fallback을 사용하지 않았다.
- 마지막 문서 커밋 전까지 코드 변경 107개를 기록했다. 나머지 문서 13개는 이 기록을 포함한 단일 커밋 대상으로 분리한다.
- 이 기록의 최종 상태와 SHA는 기록 자체에 자기 참조할 수 없으므로 실제 최종 HEAD 및 clean 여부는 커밋 후 별도로 관측한다.
- 다음 제품 작업: 질문 한도 경계 조건의 회귀 테스트 및 수정, gateway 타임아웃/연결 오류 계약, PostgreSQL 전체 면접 흐름과 disabled/placeholder 테스트 보강, 의존성 조언 검토. Story 6은 in-progress이다.

## 전체 변경 경로 분류

아래 `M/`는 `apps/jerver/src/main/java/com/fde/jerver/`, `T/`는 `apps/jerver/src/test/java/com/fde/jerver/`를 뜻한다. 나머지는 저장소 루트 기준이다. 파일 삭제도 분류에 포함한다. 포맷 그룹 68개는 62d630c에 기록했다. 아래는 원래 119개 경로 분류이며 이 작업 기록 1개는 마지막 문서 커밋에 추가한다.

### 포맷 변경 (68)

- `M/JerverApplication.java`
- `M/config/JacksonConfig.java`
- `M/config/JpaAuditingConfig.java`
- `M/controller/HealthController.java`
- `M/controller/ProfileController.java`
- `M/dto/AnswerReviewResponse.java`
- `M/dto/AnswerSubmitRequest.java`
- `M/dto/AssessmentEvidenceResponse.java`
- `M/dto/CompetencyAssessmentResponse.java`
- `M/dto/FeedbackCriterionResponse.java`
- `M/dto/FeedbackEvidenceResponse.java`
- `M/dto/FeedbackPointResponse.java`
- `M/dto/FeedbackResponse.java`
- `M/dto/FinalFeedbackContentResponse.java`
- `M/dto/FinalFeedbackStateResponse.java`
- `M/dto/InterviewCreateRequest.java`
- `M/dto/InterviewResultResponse.java`
- `M/dto/InterviewSummaryResponse.java`
- `M/dto/ModelConfigRequest.java`
- `M/dto/ModelDetailResponse.java`
- `M/dto/ModelDetailsResponse.java`
- `M/dto/ModelListResponse.java`
- `M/dto/ModelShowRequest.java`
- `M/dto/PracticeFeedbackResponse.java`
- `M/dto/ProfileDetailResponse.java`
- `M/dto/ProfileSummaryResponse.java`
- `M/dto/ProviderExecutionResponse.java`
- `M/dto/ReflectionItemResponse.java`
- `M/dto/ResumeRequest.java`
- `M/dto/RuntimeProviderViewResponse.java`
- `M/dto/interview/snapshot/ApiErrorResponse.java`
- `M/dto/interview/snapshot/DecisionTraceResponse.java`
- `M/dto/interview/snapshot/GenerationTraceResponse.java`
- `M/dto/interview/snapshot/InterviewSnapshotResponse.java`
- `M/dto/interview/snapshot/PersonaViewResponse.java`
- `M/dto/interview/snapshot/QuestionResponse.java`
- `M/dto/interview/snapshot/SessionConfigViewResponse.java`
- `M/dto/interview/snapshot/SubmittedAnswerResponse.java`
- `M/exception/ApiError.java`
- `M/exception/InterviewOperationException.java`
- `M/exception/ModelGatewayException.java`
- `M/exception/ProfileCatalogUnavailableException.java`
- `M/exception/StorageUnavailableException.java`
- `M/repository/InterviewRepository.java`
- `M/service/ModelService.java`
- `M/service/ProfileService.java`
- `M/service/ProfileServiceImpl.java`
- `M/service/RuntimeService.java`
- `M/service/RuntimeServiceImpl.java`
- `T/JerverApplicationTests.java`
- `T/domain/InterviewDecisionEntityTest.java`
- `T/domain/InterviewReflectionEntityTest.java`
- `T/test/ControllerTestApplication.java`
- `M/assembler/InterviewResponseAssembler.java`
- `M/controller/InterviewController.java`
- `M/controller/ModelController.java`
- `M/controller/RuntimeController.java`
- `M/domain/Interview.java`
- `M/domain/InterviewAnswer.java`
- `M/domain/InterviewDecision.java`
- `M/domain/InterviewFeedback.java`
- `M/domain/InterviewQuestion.java`
- `M/domain/InterviewReflection.java`
- `M/mapper/InterviewMapper.java`
- `M/service/InterviewService.java`
- `T/controller/ModelControllerTest.java`
- `T/controller/ProfileControllerTest.java`
- `T/domain/InterviewQuestionEntityTest.java`

### 빌드 및 CI (2)

- `.github/workflows/ci.yml`
- `apps/jerver/build.gradle.kts`

### Ollama 게이트웨이 (9)

- `M/dto/GenerationMetricsResponse.java`
- `M/service/ModelServiceImpl.java`
- `T/service/ModelServiceTest.java`
- `M/config/OllamaGatewayConfig.java`
- `M/gateway/ChatMessage.java`
- `M/gateway/ModelExecutionRequest.java`
- `M/gateway/ModelExecutionResult.java`
- `M/gateway/OllamaGateway.java`
- `M/gateway/OllamaGatewayImpl.java`

### 면접 생명주기 및 삭제 (7)

- `M/repository/InterviewAnswerRepository.java`
- `M/repository/InterviewDecisionRepository.java`
- `M/repository/InterviewFeedbackRepository.java`
- `M/repository/InterviewQuestionRepository.java`
- `M/repository/InterviewReflectionRepository.java`
- `M/service/InterviewServiceImpl.java`
- `T/service/InterviewServiceTest.java`

### 요청 검증 및 MVC 슬라이스 (5)

- `M/dto/ReflectionSubmitRequest.java`
- `M/exception/GlobalExceptionHandler.java`
- `T/controller/HealthControllerTest.java`
- `T/controller/InterviewControllerTest.java`
- `T/controller/RuntimeControllerTest.java`

### JPA·서비스·통합 테스트 (16)

- `T/config/TestConfig.java`
- `T/domain/InterviewAnswerEntityTest.java`
- `T/domain/InterviewEntityTest.java`
- `T/domain/InterviewFeedbackEntityTest.java`
- `T/integration/ErrorHandlingIntegrationTest.java`
- `T/integration/FullInterviewFlowIntegrationTest.java`
- `T/repository/InterviewAnswerRepositoryTest.java`
- `T/repository/InterviewDecisionRepositoryTest.java`
- `T/repository/InterviewFeedbackRepositoryTest.java`
- `T/repository/InterviewQuestionRepositoryTest.java`
- `T/repository/InterviewReflectionRepositoryTest.java`
- `T/repository/InterviewRepositoryTest.java`
- `T/service/ProfileServiceTest.java`
- `T/service/RuntimeServiceTest.java`
- `T/support/BaseIntegrationTest.java`
- `T/integration/InterviewPersistenceIntegrationTest.java`

### 개발 문서 및 마이그레이션 추적 (12)

- `.github/PULL_REQUEST_TEMPLATE.md`
- `.github/agents/blast-radius.md`
- `.github/skills/shipping-a-change/SKILL.md`
- `.stories/epics/jerver-migration.md`
- `.stories/jerver-migration-6.md`
- `apps/jerver/AGENTS.md`
- `apps/jerver/README.md`
- `apps/jerver/docs/README.md`
- `apps/jerver/docs/development-workflow.md`
- `apps/jerver/docs/testing-guide.md`
- `apps/jerver/docs/troubleshooting.md`
- `docs/superpowers/plans/2026-11-20-jerver-interview-domain-completion.md`
