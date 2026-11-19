# Codebase Concerns

## Core Sections (Required)

### 1) Top Risks (Prioritized)

<!--prettier-ignore-->
| Severity | Concern | Evidence | Impact | Suggested action |
|----------|---------|----------|--------|------------------|
| High | No CI/CD pipeline or automated repository-wide gate is checked in. | Scan found no CI/CD configuration; [README.md](../../README.md) lists manual verification commands. | Regressions can reach a portfolio/demo branch without automated checks. | Add CI and require integration-test success while the project remains a portfolio. |
| High | JD/profile and interview behavior include draft or partial implementation while product docs describe later MVP phases. | [docs/product-plan.md](../../docs/product-plan.md), [docs/architecture.md](../../docs/architecture.md), [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py) | Portfolio readers can mistake proposal text or future policies for completed behavior. | Keep implementation-status labels explicit and link each portfolio claim to source/tests. |
| Medium | Real Ollama and Windows host behavior depends on environment and manual diagnostics. | [apps/server/.env.example](../../apps/server/.env.example), [apps/server/src/server/ollama_host.py](../../apps/server/src/server/ollama_host.py), [apps/server/README.md](../../apps/server/README.md) | Automated tests use mocks and cannot prove live model quality or host connectivity. | Preserve separate manual probe evidence and label live-validation status. |
| Medium | Deployment is limited to local operation unless a free cloud model can safely perform the interviewer role. | [docs/product-plan.md](../../docs/product-plan.md); repository scan found no container/orchestration files. | Hosted packaging and cross-platform operation are not reproducibly documented. | Keep local execution as the primary scope; evaluate cloud deployment only after a suitable free interviewer model is identified. |
| Medium | SQLite is local and single-process, with JSON text stored in each row. | [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py), [apps/server/var/interviews.sqlite3](../../apps/server/var/interviews.sqlite3) | A larger deployment or concurrent writers could expose scalability/locking constraints. | Define the supported single-user deployment and test concurrent/recovery behavior before scaling. |

### 2) Technical Debt

<!--prettier-ignore-->
| Debt item | Why it exists | Where | Risk if ignored | Suggested fix |
|-----------|---------------|-------|-----------------|---------------|
| Legacy references remain in repository docs and scan metadata. | Repeated migrations from practice/web implementations left historical and tool artifacts. | [docs/](../../docs), [.agents](../../.agents), [.claude](../../.claude) | Readers may follow stale paths or count tooling files as product code. | Periodically validate links and remove/archive outdated documents; this task added source-grounded codebase docs. |
| Product-plan thresholds and stop rules are proposals, not clearly one implementation contract. | The plan explicitly preserves phased proposals and unresolved policy. | [docs/product-plan.md](../../docs/product-plan.md), [GLOSSARY.md](../../GLOSSARY.md) | UI/API claims could imply hiring scoring or finished policy that does not exist. | Add or maintain status markers and implementation acceptance tests. |
| Integration-test gate is not yet automated. | pytest integration grouping exists, but no CI workflow is present. | [apps/server/README.md](../../apps/server/README.md), [apps/server/pyproject.toml](../../apps/server/pyproject.toml) | Regressions can be merged without server integration verification. | Require the integration pytest group to pass in CI and locally before release. |

### 3) Security Concerns

<!--prettier-ignore-->
| Risk | OWASP category (if applicable) | Evidence | Current mitigation | Gap |
|------|--------------------------------|----------|--------------------|-----|
| Sensitive local resume/interview text may be stored in SQLite and browser drafts. | A01/A02 (access-control/cryptographic storage) as applicable | [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py), [apps/interview/src/features/interview/runtimeDraft.ts](../../apps/interview/src/features/interview/runtimeDraft.ts) | Secure SQLite deletion mode and explicit browser restore/delete flows are implemented. | Encryption-at-rest and threat-model/documentation for shared machines are not verifiable. |
| Ollama calls may expose request text to a LAN host. | N/A | [apps/server/.env.example](../../apps/server/.env.example), [apps/server/src/server/ollama_gateway.py](../../apps/server/src/server/ollama_gateway.py) | HTTP/HTTPS protocol is configurable and env uses process local settings. | [TODO] Document trust boundaries and TLS/network exposure for production use. |
| External API/provider credentials could be mis-handled. | A02/A04 as applicable | [.env.example](../../.env.example), [apps/server/.env.example](../../apps/server/.env.example) | Files and docs warn against embedding secrets in source/chat. | Repository cannot verify a deployed secret store or credential rotation policy. |

### 4) Performance and Scaling Concerns

<!--prettier-ignore-->
| Concern | Evidence | Current symptom | Scaling risk | Suggested improvement |
|---------|----------|-----------------|-------------|-------------------------|
| Long model generations use a 300-second deadline and an in-process interview task. | [apps/server/.env.example](../../apps/server/.env.example), [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py) | Live generation can block local request work for several minutes. | Complex benchmark reporting may overstate what the portfolio can prove. | Use user feedback as the primary product-evaluation signal and document any additional performance evidence as optional, clearly separate live measurements. |
| Profile catalog loads and validates all selected JSON files on each profile request. | [apps/server/src/server/profile_catalog.py](../../apps/server/src/server/profile_catalog.py) | No detected cache and catalog size is small. | Request cost grows with profile count and filesystem latency. | Cache only after validating invalidation/restart behavior. |
| SQLite records store full JSON snapshots and model calls. | [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py) | Local use is expected. | Large histories and many model calls increase row size and backup complexity. | Add retention/size limits or normalized history only if multi-session scaling is a goal. |

### 5) Fragile/High-Churn Areas

<!--prettier-ignore-->
| Area | Why fragile | Churn signal | Safe change strategy |
|------|-------------|-------------|----------------------|
| `apps/server/src/server/interview_sessions.py` | Central orchestration for generation, retries, resume, persistence, and feedback | High central symbol/dependency count in the code graph; core session module | Keep API contract tests and synthetic session tests for every state transition. |
| `apps/server/src/server/main.py` | App assembly and exception-handler routing | 9 recent commits in scan window | Change via route-specific tests and inspect startup/shutdown behavior. |
| `apps/interview/src/features/interview/InterviewApp.tsx` | Large feature surface for interview state, retry, draft, review, and archive interaction | 50.9 KB file size and feature hub from the code graph | Split only along existing feature boundaries and add focused tests. |
| `apps/server/src/server/settings.py` / `.env.example` | Deployment settings affect discovery, timeout, and host behavior | `.env.example` and settings are each high-churn in the scan | Update paired config/type/tests and validate missing/invalid values. |
| `docs/architecture.md` | Frequently changed implementation status and module responsibility summary | 11 recent commits in scan window | Cross-check every architecture edit against source and tests. |

### 6) Resolved Portfolio Decisions

1. Deployment is primarily local. Cloud deployment becomes a candidate only if a free cloud model can perform the interviewer role without unsafe or unverifiable assumptions.
2. Performance/quality claims should prioritize user feedback. The team considers detailed benchmark interpretation difficult and does not treat benchmark complexity as the primary product evidence.
3. CI should exist, and server integration tests must pass as the mandatory integration gate.
4. SQLite interview records and browser drafts should be preserved as much as possible.

### 7) Evidence

- Repository inspection found no CI/CD, container, or security workflow configuration.
- [docs/product-plan.md](../../docs/product-plan.md)
- [docs/architecture.md](../../docs/architecture.md)
- [apps/server/src/server/interview_sessions.py](../../apps/server/src/server/interview_sessions.py)
- [apps/server/src/server/interview_storage.py](../../apps/server/src/server/interview_storage.py)
- [apps/interview/src/features/interview/InterviewApp.tsx](../../apps/interview/src/features/interview/InterviewApp.tsx)
