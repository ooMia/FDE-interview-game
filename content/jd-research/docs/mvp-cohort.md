# 최초 MVP JD 카탈로그

버전: 1.0.0 · 확인일: 2026-11-07 (Asia/Seoul)

기준 데이터: [초기 MVP 카탈로그](../catalog/initial-mvp.json) · [공고 조사](../research/mvp-jd-evidence.md) · [프로필 문서 계약](profile-format.md)

이 문서는 카탈로그와 프로필 JSON에서 생성한다. 지정한 여섯 회사의 채택된 JD가 최초 제공 목록이며, 사용자는 그중 1개 이상을 골라 독립 면접을 순서대로 진행한다.

## 선정 원칙

- 최초 MVP는 사용자가 지정한 마키나락스·사이오닉에이아이·베슬에이아이·제논·로앤컴퍼니·인포시즈의 FDE 엔지니어 직무를 중심으로 구성한다.
- 제목 또는 본문에서 FDE 엔지니어 역할이 확인된 공고를 채택한다. FDE팀 소속만 확인되는 관리직 등 인접 역할은 선정 근거와 함께 제외한다.
- 같은 회사라도 분야·레벨·지역이 다른 별도 공고는 각각 보존한다. 사용자가 1개 이상 선택하면 JD별 독립 면접을 순서대로 진행한다.
- 인재풀·경력·지역·숫자 누락 등 출처의 상태와 불일치를 보존한다. 가상 면접관과 평가값은 연습용 설계다.
- 기존 세 형식 검증 사례는 참고용으로 보존한다. 임의 JD를 추가할 수 있는 계약은 유지하되 폴더의 모든 프로필을 최초 MVP로 자동 등록하지 않는다.

## 회사별 조사 상태

<!--prettier-ignore-->
| 지정 회사 | 채택 JD 수 | 상태 | 검색 경로 |
|---|---:|---|---|
| 마키나락스 | 6 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EB%A7%88%ED%82%A4%EB%82%98%EB%9D%BD%EC%8A%A4&search_method=direct&tab=position) |
| 사이오닉에이아이 | 1 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EC%82%AC%EC%9D%B4%EC%98%A4%EB%8B%89%EC%97%90%EC%9D%B4%EC%95%84%EC%9D%B4&search_method=direct&tab=position) |
| 베슬에이아이 | 2 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EB%B2%A0%EC%8A%AC%EC%97%90%EC%9D%B4%EC%95%84%EC%9D%B4&search_method=direct&tab=position) |
| 제논 | 1 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EC%A0%9C%EB%85%BC&search_method=direct&tab=position) |
| 로앤컴퍼니 | 1 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EB%A1%9C%EC%95%A4%EC%BB%B4%ED%8D%BC%EB%8B%88&search_method=direct&tab=position) |
| 인포시즈 | 1 | 공고·프로필 확인 | [Wanted 검색](https://www.wanted.co.kr/search?query=%EC%9D%B8%ED%8F%AC%EC%8B%9C%EC%A6%88&search_method=direct&tab=position) |

## 마키나락스

요청한 정확한 검색에서 지연 로딩을 포함한 24개 포지션을 모두 확인했다. Forward Deployed Engineer를 제목에 명시한 LLM(창원)·LLM·LLM Quantization·Vision·Lead(창원)·ML 6개를 모두 선정했다. 서울/창원·전문분야·레벨을 임의로 합치지 않았다. Field Engineer·Solution Architect·PM·다른 비FDE 직함은 명시 FDE 엔지니어 모집과 구분해 제외했다. 모두 원티드 회사 8221의 마키나락스로 표시된다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| Forward Deployed Engineer - LLM (창원) | FDE 명시 | [문서](../profiles/wanted-369421.md) · [JSON](../profiles/wanted-369421.json) | [Wanted 공고](https://www.wanted.co.kr/wd/369421) |
| Forward Deployed Engineer - LLM | FDE 명시 | [문서](../profiles/wanted-225016.md) · [JSON](../profiles/wanted-225016.json) | [Wanted 공고](https://www.wanted.co.kr/wd/225016) |
| Forward Deployed Engineer - LLM Quantization | FDE 명시 | [문서](../profiles/wanted-327404.md) · [JSON](../profiles/wanted-327404.json) | [Wanted 공고](https://www.wanted.co.kr/wd/327404) |
| Forward Deployed Engineer - Vision | FDE 명시 | [문서](../profiles/wanted-335420.md) · [JSON](../profiles/wanted-335420.json) | [Wanted 공고](https://www.wanted.co.kr/wd/335420) |
| Forward Deployed Engineer Lead (창원) | FDE 명시 | [문서](../profiles/wanted-369427.md) · [JSON](../profiles/wanted-369427.json) | [Wanted 공고](https://www.wanted.co.kr/wd/369427) |
| Forward Deployed Engineer - ML | FDE 명시 | [문서](../profiles/wanted-396814.md) · [JSON](../profiles/wanted-396814.json) | [Wanted 공고](https://www.wanted.co.kr/wd/396814) |

## 사이오닉에이아이

요청한 정확한 검색에서 7개 포지션을 모두 확인했고 명시 FDE 제목 1개를 선정했다. 다른 개발·영업 직무는 제외했다. 선정 공고는 상시 인재풀이라는 제한을 유지한다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| Forward Deployed Engineer(FDE) 상시 인재풀 | FDE 명시 | [문서](../profiles/wanted-394288.md) · [JSON](../profiles/wanted-394288.json) | [Wanted 공고](https://www.wanted.co.kr/wd/394288) |

## 베슬에이아이

요청한 정확한 검색에서 18개 포지션을 끝까지 확인하고 제목에 FDE를 명시한 Senior·Junior 2개를 모두 선정했다. 원티드 회사 20417의 표시명은 베슬에이아이(VESSL AI)이며 Technical Account Manager·SRE·다른 인프라 직무와 임의로 통합하지 않는다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| Forward Deployed Engineer(Senior) | FDE 명시 | [문서](../profiles/wanted-388715.md) · [JSON](../profiles/wanted-388715.json) | [Wanted 공고](https://www.wanted.co.kr/wd/388715) |
| Forward Deployed Engineer (Junior) | FDE 명시 | [문서](../profiles/wanted-388716.md) · [JSON](../profiles/wanted-388716.json) | [Wanted 공고](https://www.wanted.co.kr/wd/388716) |

## 제논

요청한 정확한 검색에서 14개 포지션을 모두 확인했으며 명시 FDE 제목 1개를 선정했다. 회사 탭에는 7개 관련 결과가 표시됐으나 본 공고 상단 회사 제논(원티드 company 2091)을 기준으로 삼았다. 다른 AI 연구·QA·PM 역할은 이 명시 엔지니어 공고와 구분해 제외했다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| 풀스택_FDE(Forward Deployed Engineer) | FDE 명시 | [문서](../profiles/wanted-289537.md) · [JSON](../profiles/wanted-289537.json) | [Wanted 공고](https://www.wanted.co.kr/wd/289537) |

## 로앤컴퍼니

요청한 정확한 검색의 9개 포지션에서 FDE팀 직함 2개를 확인했다. Full Stack Engineer는 고객용 직접 구현·통합 및 배포·운영 책임 근거가 있어 explicit_fde로 선정했다. Project Manager(팀장)는 관리 역할이므로 adjacent로 별도 보존하며 초기 엔지니어 면접 대상과 구분한다. 다른 영업·CX·제품 개발 직무는 제외했다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| FDE팀 Full Stack Engineer | FDE 명시 | [문서](../profiles/wanted-393805.md) · [JSON](../profiles/wanted-393805.json) | [Wanted 공고](https://www.wanted.co.kr/wd/393805) |

제외: [FDE팀 Project Manager(팀장)](https://www.wanted.co.kr/wd/393846) — FDE팀 소속 PM/팀장으로 계약·SLA·일정·리소스·딜리버리 관리가 중심이고 개발자 배경은 우대다. 역할 자체가 엔지니어인 FDE와 구분해 초기 엔지니어 면접 목록에서 제외한다.

## 인포시즈

요청한 정확한 검색에서 11개 포지션을 모두 확인하고 명시 FDE 엔지니어 공고 1개를 선정했다. Security Customer Engineer와 연구·플랫폼 개발 등 다른 제목의 역할은 이 명시 FDE 모집과 구분해 제외했다. 동명의 해외 Infosys로 추정하지 않고 원티드 회사 45460과 이 공고의 관찰값을 사용한다.

<!--prettier-ignore-->
| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |
|---|---|---|---|
| Forward Deployed Engineer (FDE) | FDE 명시 | [문서](../profiles/wanted-361641.md) · [JSON](../profiles/wanted-361641.json) | [Wanted 공고](https://www.wanted.co.kr/wd/361641) |

## 형식 검증용 참고 프로필

다음 프로필은 보존하되 최초 MVP 선택 목록에는 포함하지 않는다.

- [코리아포트원 — FDE(Forward Deployed Engineer, 3년이상)](../profiles/wanted-375402.md)
- [디플리 — Forward Deployed Engineer (FDE)](../profiles/wanted-341560.md)
- [인딥에이아이 — AX Engineer / FDE](../profiles/wanted-392765.md)
