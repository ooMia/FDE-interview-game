# fde-profiles — JD 기반 가상 면접관 프로필

JD에서 확인한 사실과 이를 바탕으로 설계한 **연습용 평가 기준·가상 면접관 페르소나**를 관리하는 독립 Python 모듈이다. 현재의 책임은 **JD 프로필 작성·유효성 검증·카탈로그 및 검토용 문서 생성**이다. 저장소의 초기 JD 콘텐츠도 여기서 함께 관리한다. 자동 JD 추출이나 면접 실행은 아직 제공하지 않는다. FDE 모노레포 안에서는 게임의 공통 용어를 루트 `GLOSSARY.md`가, 제품 상태를 루트 `README.md`가 소유한다. 이 모듈은 두 문서에 의존하지 않고 독립적으로 검증할 수 있다.

## 모듈 경계

| 이 모듈에 둔다 | 이 모듈에 두지 않는다 |
| --- | --- |
| JD에서 확인한 출처 사실·근거 앵커와 보존된 프로필 데이터 | 면접 세션·시계·질문 묶음 상태와 합격/탈락 판정 |
| 프로필 필드·스키마·버전 및 평가축·가상 페르소나 설정 | 웹 화면·FastAPI 라우터·Ollama/STT 호출과 실행 설정 |
| 초기 제공 JD의 선정 카탈로그, JSON 생성 문서·검증 도구 | 제품 전체 로드맵·시스템 아키텍처·타 모듈 기술 조사 |

**배치 기준:** 특정 JD의 근거 또는 `JobProfile` 계약을 작성·검증·제공하는 데 필요한 자료만 둔다. 게임 동작·사용자 경험·운영 정책은 루트 `docs/`와 담당 앱이 소유한다. 따라서 패키지의 `docs/`에는 프로필 계약과 패키지 데이터에서 생성한 목록만 존재한다. `src/fde_profiles`는 자료형과 메모리 내 검증을 맡으며 면접 상태를 관리하지 않는다.


## 기준 데이터와 생성물

- `profiles/wanted-*.json`: JD별 기준 데이터. 같은 이름의 Markdown은 검토용 **생성물**이며 직접 수정하지 않는다.
- [초기 MVP 카탈로그](catalog/initial-mvp.json): 여섯 회사의 채택 프로필 12개와 참고 프로필 3개를 구분하는 기준 데이터.
- [MVP 카탈로그 문서](docs/mvp-cohort.md): 위 카탈로그에서 생성한 사람이 읽는 선정 목록.
- [MVP 출처 인덱스](research/mvp-source-index.json): 조사 후보 및 채택·제외 사실을 대조하는 기계 판독 입력.
- [MVP 조사 근거](research/mvp-jd-evidence.md) · [참고 사례 근거](research/jd-evidence.md): 공고에서 관찰한 사실과 근거 앵커.
- [Python 모델](src/fde_profiles/models.py) · [JSON Schema](schemas/job-profile.schema.json): 자료형·참조 제약의 기준과 파생 스키마.
- [프로필 작성 계약](docs/profile-format.md): 출처 사실과 설계값의 구분, 버전·작성·검증 규칙.
- [문서 템플릿](templates/jd-profile.md) · [생성·검증 도구](tools/profile_docs.py): JSON에서 Markdown을 만들고 일치성을 검증한다.

## 독립 실행 및 검증

패키지 루트(`packages/fde-profiles`)에서 Python 3.12 이상과 `uv`를 사용한다. 의존성은 해당 디렉터리의 `pyproject.toml`·`uv.lock`을 기준으로 한다.

```sh
uv sync --locked
uv run --locked tools/profile_docs.py check
uv run --locked pytest
```

프로필 JSON 또는 템플릿을 수정하면 `uv run --locked tools/profile_docs.py render`로 Markdown을 갱신한다. Python 모델을 변경한 경우 `uv run --locked tools/profile_docs.py schema`로 JSON Schema를 먼저 갱신한다.

검증기는 스키마·참조·가중치·원문 앵커·생성 결과·로컬 링크·초기 카탈로그 소속을 검사한다. 조사 내용의 사실성이나 실제 채용 결과·면접 품질은 증명하지 않는다. 상위 `apps/server`와의 런타임 연결도 아직 구현되지 않았다.
