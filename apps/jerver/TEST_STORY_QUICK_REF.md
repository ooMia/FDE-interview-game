# Test Story Quick Reference

## One-Line Story Formula

> **As a** `<role>` **I want** `<capability>` **so that** `<outcome>`

<!--prettier-ignore-->
| Role Examples | Capability Examples | Outcome Examples |
|---------------|---------------------|------------------|
| system | globally unique ID | track interviews across services |
| candidate | start interview immediately | begin practice without delay |
| dashboard | paginated history | browse efficiently |
| evaluator | accurate timing data | analyze response latency |
| cleanup job | find stale interviews | mark INTERRUPTED automatically |
| API consumer | consistent error format | handle errors programmatically |

---

## Boundary Connection Patterns

<!--prettier-ignore-->
| Layer Boundary | Data Flow | Test Verifies |
|----------------|-----------|---------------|
| Domain → Repository | Entity with PK, timestamps, version | `save()` returns populated entity |
| Repository → Service | Optional, List, Page, count | Query returns expected shape |
| Service → Controller | DTO/Response objects | Mapper/Assembler produces correct JSON |
| Controller → Client | HTTP status + JSON body | MockMvc asserts status + body |
| Service → External Gateway | Request/Response DTOs | Mock gateway called with correct params |

---

## AssertJ Patterns by Layer

<!--prettier-ignore-->
| Layer | Pattern | Example |
|-------|---------|---------|
| **Domain** | Field-level assertions | `assertThat(entity.getId()).isNotNull()` |
| **Repository** | Collection/query assertions | `assertThat(results).hasSize(3).first().hasField("status", READY)` |
| **Service** | Behavior + mapping assertions | `assertThat(response.getQuestions()).hasSize(5)` |
| **Controller** | HTTP + JSON assertions | `assertThat(mvc.post(...)).hasStatus(202).bodyJson().hasField("interviewId")` |
| **Integration** | End-to-end flow assertions | `assertThat(fullFlowResult).hasNoNullFields()` |

---

## Risk Statement Templates

<!--prettier-ignore-->
| Risk Type | Template |
|-----------|----------|
| Data Corruption | "Without this test, **<specific corruption>** could occur, leading to **<consequence>**" |
| Logic Error | "Without this test, **<business rule>** could be violated, causing **<user impact>**" |
| Contract Break | "Without this test, **<API contract>** could change silently, breaking **<client behavior>**" |
| Performance | "Without this test, **<query pattern>** could regress to **<bad complexity>**, causing **<symptom>**" |
| Security | "Without this test, **<vulnerability>** could allow **<attack>**, exposing **<data>**" |

---

## Checklist Before Marking Test Complete

- [ ] Story written in "As a... I want... so that..." format
- [ ] Story ID matches TDD_PLAN.md (e.g., 1.1.1, 2.3.2)
- [ ] What/Why/Boundary/Risk all filled in
- [ ] Test method name follows pattern: `methodName_scenario_expectedOutcome`
- [ ] Uses AssertJ fluent assertions
- [ ] Annotations correct for layer (`@DataJpaTest`, `@WebMvcTest`, `@SpringBootTest`)
- [ ] No private method testing
- [ ] Mockito mocks only for external dependencies (not internal layers)
- [ ] Test runs in < 3 seconds (unit) or < 18 seconds (integration suite)
