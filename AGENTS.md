# FDE 작업 진입점

FDE 면접 연습 게임. 공통 명칭은 [용어집](GLOSSARY.md), 현재 모듈 책임은 [구조 문서](docs/architecture.md), 미구현 목표는 [제품 계획 초안](docs/product-plan.md)을 따른다. 계획을 구현 상태로 간주하지 않는다.

- 작업 시작: `git status --short`로 기존 변경을 확인하고, 수정할 앱의 `AGENTS.md`를 읽는다.
- 코드 탐색: 루트에서 `trail map`; 질문은 `trail ask "질문" --source`, 전체 검색은 `trail grep "식별자"`를 사용한다. 결과가 없거나 인덱스에 없는 파일은 실제 파일을 검색한다. 그래프보다 코드·설정을 우선한다.
- 설치·실행·검증: [README](README.md)를 따른다. 의존성 정본은 각 앱의 manifest와 lockfile이다.
- 여러 단계 작업·인계: [워크플로우](docs/workflow.md)를 읽고 [작업 템플릿](docs/tasks/TEMPLATE.md)을 사용한다. 단순 수정은 대화에서 범위와 검증 결과를 남긴다.
- 모듈·데이터 계약 변경: [구조 문서](docs/architecture.md)와 [게임 용어집](GLOSSARY.md)을 확인한다. 기존 소비자와 실패 시 동작까지 확인한다. 도메인 용어의 새 정의를 다른 문서에 중복 작성하지 않는다.
- JD 프로필·면접관 페르소나: 재사용 계약은 [`packages/fde-profile`](packages/fde-profile/README.md), 조사 JSON·생성물 검증은 [`content/jd-research`](content/jd-research/README.md)가 소유한다. [작성 계약](content/jd-research/docs/profile-format.md)을 확인하고 생성 Markdown만 독립 수정하지 않는다.
- 마무리: 변경 범위에 맞는 검증을 실행하고 결과·미검증 항목·남은 작업을 보고한다. 테스트 미수집을 통과로 보고하지 않는다.

실제 이력서·음성·면접 답변은 로컬 입력으로 취급한다. 저장소의 예제·테스트·작업 기록에는 합성 데이터를 사용한다.

<!--VITE PLUS START-->

# Using Vite+, the Unified Toolchain for the Web

This project is using Vite+, a unified toolchain built on top of Vite, Rolldown, Vitest, tsdown, Oxlint, Oxfmt, and Vite Task. Vite+ wraps runtime management, package management, and frontend tooling in a single global CLI called `vp`. Vite+ is distinct from Vite, and it invokes Vite through `vp dev` and `vp build`. Run `vp help` to print a list of commands and `vp <command> --help` for information about a specific command.

Docs are local at `node_modules/vite-plus/docs` or online at https://viteplus.dev/guide/.

## Built-in Commands vs Scripts

`vp <name>` runs a built-in command. `vp run <name>` runs a `package.json` script or a `vite.config.ts` task. Scripts cannot overwrite built-ins, so `vp dev` and `vp run dev` may do different things. Check `package.json` and `vite.config.ts` first, and run `vp run <name>` when the project defines a script or task with that name.

## Running Scripts

Run TypeScript and JavaScript files with `vpx <file>`, for example `vpx ./scripts/seed.ts --dry-run`. It handles enums, decorators, JSX, and tsconfig `paths`, so do not add `tsx` or `ts-node` to run scripts. `vpx --watch <file>` reruns the file when a file it uses changes, in place of `tsx watch`. `vp node <file>` runs plain Node.js.

## Tool Versions

Run `vp toolchain` to show versions and relationships in the active Vite+
release. Add a tool name to select part of the graph. For example, run
`vp toolchain vite`. Use `--global` to ignore the local `vite-plus` package. Use
`vp why <package>` to show the package-manager dependency graph.

## Review Checklist

- [ ] Run `vp install` after pulling remote changes and before getting started.
- [ ] Run `vp check` and `vp test` to format, lint, type check and test changes.
- [ ] Check if there are `vite.config.ts` tasks or `package.json` scripts necessary for validation, run via `vp run <script>`.
- [ ] If setup, runtime, or package-manager behavior looks wrong, run `vp env doctor` and include its output when asking for help.

<!--VITE PLUS END-->
