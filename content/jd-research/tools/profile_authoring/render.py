"""Deterministic Markdown rendering, independent of audit procedures."""

from string import Template

from .io import TEMPLATE

TABLE_IGNORE = "<!--prettier-ignore-->"

KIND = {
    "context": "직무 배경",
    "responsibility": "담당 업무",
    "required": "필수 요건",
    "preferred": "우대사항",
}


def refs(ids: list[str]) -> str:
    return ", ".join(f"[{item}](#{item.lower()})" for item in ids)


def bullets(items: list[str]) -> str:
    return "\n".join(f"- {item}" for item in items)


def cell(value: str | None) -> str:
    return (
        (value if value is not None else "미확인 / 미제공")
        .replace("|", "\\|")
        .replace("\n", "<br>")
    )


def render(profile: dict) -> str:
    source, job, persona = profile["source"], profile["job"], profile["persona"]
    metadata = [
        f"- 프로필: `{profile['profile_id']}` / 버전 `{profile['profile_version']}` / 계약 `{profile['schema_version']}`",
        f"- 기준 데이터: [{profile['profile_id']}.json]({profile['profile_id']}.json)",
        f"- 출처 유형: `{source['origin']}` / 확인일: {source['accessed_on']} (Asia/Seoul)",
        f"- 원문: [공고 열기]({source['url']})"
        if source["url"]
        else "- 원문 URL: 미제공",
    ]
    if source["discovery_url"]:
        metadata.append(f"- 발견 경로: [검색 페이지]({source['discovery_url']})")
    metadata.extend(f"- 출처 메모: {note}" for note in source["notes"])
    job_facts = [
        TABLE_IGNORE,
        "| 항목 | 관찰 구역 | 원문에 표시된 값 |",
        "|---|---|---|",
        f"| 회사 | JD 표기 | {cell(job['company'])} |",
        f"| 직함 | JD 표기 | {cell(job['title'] or '직함 미상')} |",
        f"| 지원 상태 | 확인 시점 | {cell(job['application_status'])} |",
    ]
    for name, field in [("경력", "seniority"), ("지역", "location")]:
        observations = job[field] or [
            {"section": "해당 구역", "value": "미확인 / 미제공"}
        ]
        job_facts.extend(
            f"| {name} | {cell(row['section'])} | {cell(row['value'])} |"
            for row in observations
        )
    for conflict in job["discrepancies"]:
        observations = "; ".join(
            f"{row['section']}: {row['value']}" for row in conflict["observations"]
        )
        job_facts.append(
            f"\n**출처 불일치 — {conflict['field']}:** {observations}. 한 값으로 확정하지 않고 보존한다."
        )
    evidence = []
    for row in profile["evidence"]:
        location = f"원문 구역: {row['source_section']}"
        if source["research_document"] and row["research_anchor"]:
            location += f" · [조사 근거 위치](../{source['research_document']}#{row['research_anchor']})"
        evidence.append(
            f'<a id="{row["id"].lower()}"></a>\n\n### {row["id"]} · {KIND[row["kind"]]}\n\n{row["statement"]}\n\n{location}'
        )
    goals = bullets(
        [
            f"{goal['statement']} — {refs(goal['evidence_refs'])}"
            for goal in profile["role_goals"]
        ]
    )
    competencies = []
    for item in profile["competencies"]:
        priority = "핵심 평가" if item["priority"] == "essential" else "보조 평가"
        anchors = "\n".join(
            f"| {score} | {cell(item['anchors'][str(score)])} |" for score in range(5)
        )
        competencies.append(
            f"### {item['name']} (`{item['id']}`)\n\n"
            f"- 게임용 우선순위: {priority}\n- 제안 가중치: **{item['weight']}%**\n"
            f"- JD 근거: {refs(item['evidence_refs'])}\n- 설계 이유: {item['rationale']}\n\n"
            f"관찰 신호:\n\n{bullets(item['observable_signals'])}\n\n"
            f"{TABLE_IGNORE}\n| 수준 | 답변에서 관찰할 기준 |\n|---|---|\n{anchors}"
        )
    competency_names = {item["id"]: item["name"] for item in profile["competencies"]}
    priorities = " → ".join(
        competency_names[key] for key in persona["priority_competency_ids"]
    )
    persona_text = (
        f"- 면접관 ID: `{persona['persona_id']}`\n- 가상 역할: {persona['role']}\n"
        f"- 목표: {persona['objective']}\n- 말투: {' / '.join(persona['tone'])}\n"
        f"- 질문 우선순위: {priorities}\n- 역할 목표의 JD 근거: {refs(persona['evidence_refs'])}\n\n"
        f"질문 운영:\n\n{bullets(persona['questioning_style'])}\n\n"
        f"{TABLE_IGNORE}\n| 반응 | 반응을 설계한 상황 |\n|---|---|\n"
        f"| 관심 | {cell(persona['reactions']['interest'])} |\n"
        f"| 의심 | {cell(persona['reactions']['doubt'])} |\n"
        f"| 우려 | {cell(persona['reactions']['concern'])} |\n\n"
        f"확인 질문 방식: {persona['clarification_style']}"
    )
    questions = []
    for question in profile["sample_questions"]:
        names = ", ".join(competency_names[key] for key in question["competency_ids"])
        questions.append(
            f"### {question['id']} · 정규 질문 예시\n\n{question['prompt']}\n\n"
            f"- 관찰 목적: {question['observe']}\n- 평가 역량: {names}\n- JD 근거: {refs(question['evidence_refs'])}"
        )
    return Template(TEMPLATE.read_text(encoding="utf-8")).substitute(
        heading=f"{job['company'] or '회사 미상'} — {job['title'] or '직함 미상'}",
        disclaimer=profile["disclaimer"],
        metadata="\n".join(metadata),
        job_facts="\n".join(job_facts),
        evidence="\n\n".join(evidence),
        role_goals=goals,
        competencies="\n\n".join(competencies),
        persona=persona_text,
        questions="\n\n".join(questions),
        design_notes=bullets(profile["design_notes"]),
    )


def render_catalog(catalog: dict, indexed: dict, profiles: dict[str, dict]) -> str:
    statuses = {
        "ready": "공고·프로필 확인",
        "needs_review": "직무 확인 필요",
        "no_matching_role": "일치 직무 미확인",
        "blocked": "접근 차단",
    }
    result = [
        "# 최초 MVP JD 카탈로그",
        "",
        f"버전: {catalog['catalog_version']} · 확인일: {catalog['updated_on']} (Asia/Seoul)",
        "",
        "기준 데이터: [초기 MVP 카탈로그](../catalog/initial-mvp.json) · [공고 조사](../research/mvp-jd-evidence.md) · [프로필 문서 계약](profile-format.md)",
        "",
        "이 문서는 카탈로그와 프로필 JSON에서 생성한다. 지정한 여섯 회사의 채택된 JD가 최초 제공 목록이며, 사용자는 그중 1개 이상을 골라 독립 면접을 순서대로 진행한다.",
        "",
        "## 선정 원칙",
        "",
        bullets(catalog["selection_policy"]),
        "",
        "## 회사별 조사 상태",
        "",
        TABLE_IGNORE,
        "| 지정 회사 | 채택 JD 수 | 상태 | 검색 경로 |",
        "|---|---:|---|---|",
    ]
    for company in catalog["companies"]:
        result.append(
            f"| {company['requested_name']} | {len(company['profile_ids'])} | {statuses[company['status']]} | [Wanted 검색]({company['search_url']}) |"
        )
    for company in catalog["companies"]:
        source = indexed[company["company_id"]]
        result.extend(["", f"## {company['requested_name']}", "", company["note"], ""])
        jobs = {row["profile_id"]: row for row in source["jobs"]}
        if company["profile_ids"]:
            result.extend(
                [
                    TABLE_IGNORE,
                    "| 정확한 공고명 | 직무 분류 | 프로필 | 원문 |",
                    "|---|---|---|---|",
                ]
            )
            for profile_id in company["profile_ids"]:
                job = jobs[profile_id]
                match = (
                    "FDE 명시"
                    if job["role_match"] == "explicit_fde"
                    else "업무 기반 FDE 유사직무"
                )
                result.append(
                    f"| {cell(profiles[profile_id]['job']['title'])} | {match} | [문서](../profiles/{profile_id}.md) · [JSON](../profiles/{profile_id}.json) | [Wanted 공고]({job['source']['url']}) |"
                )
        for excluded in company["excluded_jobs"]:
            job = jobs[excluded["profile_id"]]
            result.extend(
                [
                    "",
                    f"제외: [{job['job']['title']}]({job['source']['url']}) — {excluded['reason']}",
                ]
            )
    result.extend(
        [
            "",
            "## 형식 검증용 참고 프로필",
            "",
            "다음 프로필은 보존하되 최초 MVP 선택 목록에는 포함하지 않는다.",
            "",
        ]
    )
    for profile_id in catalog["reference_profile_ids"]:
        job = profiles[profile_id]["job"]
        result.append(
            f"- [{job['company']} — {job['title']}](../profiles/{profile_id}.md)"
        )
    return "\n".join(result) + "\n"
