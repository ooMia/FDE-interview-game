# jd-research — JD 조사 콘텐츠 작업 공간

이 디렉터리는 **시점이 있는 JD 조사 자료와 프로필 JSON, 초기 선정 카탈로그, 검토용 문서 생성·검사**를 관리한다. 더 이상 앱이 설치할 Python 라이브러리가 아니다. `[tool.uv] package = false`인 **콘텐츠 작성 환경**이며, 데이터 계약의 단일 정본은 별도 [`fde-profile` 라이브러리](../../packages/fde-profile/README.md)에 있다.

## 소유하는 콘텐츠

- `profiles/wanted-*.json`: JD별 작성·검수된 **정본 데이터**. 같은 이름의 Markdown은 생성물이며 직접 수정하지 않는다.
- [초기 MVP 카탈로그](catalog/initial-mvp.json) · [카탈로그 생성 문서](docs/mvp-cohort.md): 여섯 회사의 채택 프로필 12개와 참고 프로필 3개를 구분한다.
- [조사 대상 출처 인덱스](research/mvp-source-index.json) · [초기 조사 근거](research/mvp-jd-evidence.md) · [참고 사례 근거](research/jd-evidence.md): 특정 시점의 JD 근거다.
- [프로필 작성 기준](docs/profile-format.md) · [Markdown 템플릿](templates/jd-profile.md) · [생성·검증 도구](tools/profile_docs.py).
- [JSON Schema 스냅샷](schemas/job-profile.schema.json): `fde_profile.JobProfile.model_json_schema()`에서 생성한 **콘텐츠 검사 입력**으로, 직접 수정하지 않는다.
- [MVP 카탈로그 Schema](schemas/mvp-catalog.schema.json): 특정 초기 조사 카탈로그의 형식 검증용이다.

**포함하지 않는 책임:** `JobProfile`의 Python 구현, 패키지로 배포될 모델·스키마 정의, 면접 게임 상태·평가 판정, 웹 UI, FastAPI, LLM, STT.

## 실행과 검증

Python 3.12 이상과 `uv`를 사용한다. 로컬 `../../packages/fde-profile` 패키지를 **editable** 경로 의존성으로 설치하며, 저장소 루트 workspace는 요구하지 않는다.

```sh
cd content/jd-research
uv lock
uv sync --locked
uv run --locked tools/profile_docs.py check
uv run --locked pytest
```

프로필 JSON이나 템플릿을 수정하면 `uv run --locked tools/profile_docs.py render`로 Markdown을 갱신한다. **데이터 계약 자체가 변경되었을 때만** `uv run --locked tools/profile_docs.py schema`로 JSON Schema를 재생성한다.

검사기는 JSON Schema와 Pydantic 모델, 참조 ID·가중치, 실제 조사 근거 앵커 및 문장, 생성 Markdown 일치성, 카탈로그 선택 무결성, 로컬 링크를 확인한다. 조사 결과의 진위·현행 채용 정보·실제 면접 결과나 교육 효과는 보증하지 않는다.

앱은 이 디렉터리나 특정 공고를 설치·import하지 않는다. `apps/server`는 현재 계약 라이브러리를 의존성으로 사용하며, 제공할 JD 콘텐츠는 별도 데이터 로딩 경계에서 선택한다.
