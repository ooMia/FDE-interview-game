# fde-profile — JD 기반 면접 프로필 데이터 계약

**핵심 가치:** 임의의 JD에서 관찰한 출처 사실과 이를 토대로 만든 **명시적으로 가상인 면접관·평가 설계**를 동일한 버전형 데이터 계약으로 검증한다. `apps/server`는 이 계약을 API 자료형으로 재사용하며, 콘텐츠 로딩과 면접 실행 계층은 별도 구현 대상이다.

## 제공하는 것

- `fde_profile.JobProfile` 및 근거·직무·역량·가상 페르소나·질문 예시의 Pydantic 모델
- 필드·참조 ID·중복·가중치(합계 100)·출처/앵커의 일관성 검증
- `model_validate`, `model_validate_json`, `model_dump`, `model_json_schema`의 표준 계약
- `schema_version=1.0.0` 계약과 개별 `profile_version` 구분

**제공하지 않는 것:** Wanted/특정 기업의 JD, MVP 선정 카탈로그, 조사 근거 파일, 생성 Markdown, 파일 시스템 탐색, 자동 JD 추출, LLM 호출, 게임 세션·질문 진행·채점/합격 판정. 출처의 사실성이나 평가 설계의 타당성은 모델이 자동으로 보증하지 않는다.

## 앱에서의 사용

```python
from fde_profile import JobProfile

profile = JobProfile.model_validate_json(json_text)
profile_id = profile.profile_id
competencies = profile.competencies
schema = JobProfile.model_json_schema()
```

각 앱은 자신이 신뢰하는 입력(파일·API·DB 등)을 읽고 `JobProfile`에 전달한다. 프로필 자료의 저장·조회·출처 검증과 면접 실행은 소비자 책임이다. 웹 앱과 공유할 정적 JSON Schema 파일이 필요하면 `model_json_schema()`를 빌드 단계에서 직렬화한다. 별도의 TypeScript 모델은 이 패키지가 제공하지 않는다.

## 개발·검증

```sh
cd packages/fde-profile
uv lock
uv sync --locked
uv run --locked pytest
uv build
```

새 패키지는 독립 배포 가능하며 Pydantic 외의 런타임 의존성이 없다. 기존 자료의 작성·검증 환경은 [`../../content/jd-research`](../../content/jd-research/README.md)에 보존하고, 그 환경에서 이 계약 패키지를 로컬 editable 의존성으로 사용한다.

현재 `apps/server`의 API 계약 계층이 `JobProfile`을 사용하며, 해당 앱이 이 패키지를 로컬 의존성으로 선언한다. 실제 JD 콘텐츠 로딩과 면접 실행은 별도 책임이다.
