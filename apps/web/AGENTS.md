# 웹 작업 안내

설치·실행·검증은 [루트 README](../../README.md), 서버와의 책임 분리는 [구조 문서](../../docs/architecture.md)를 따른다.
준비·면접·결과·실험은 실제 API를 호출한다. 면접 변경 시 `src/features/interview/`의 화면·상태·API·테스트를 확인한다. 준비는 `src/features/preparation/`, 실험은 `src/features/experiment/`가 소유한다. 레이아웃 PoC는 `?lab=layout`으로 보존한다. 공용 HTTP 경계 `src/api/client.ts` 변경 시 세 기능의 회귀 테스트와 [사용 안내](README.md)를 확인한다.
테스트는 Vite+ 내장 도구를 사용한다. 테스트 미수집은 통과가 아니다.
화면의 질문·답변·평가·판정 명칭은 [게임 용어집](../../GLOSSARY.md)의 의미와 맞춘다. 표시 규칙이나 UI 상태를 용어집에 정의하지 않는다.

<!--VITE PLUS START-->

# Using Vite+, the Unified Toolchain for the Web

This project is using Vite+, a unified toolchain built on top of Vite, Rolldown, Vitest, tsdown, Oxlint, Oxfmt, and Vite Task. Vite+ wraps runtime management, package management, and frontend tooling in a single global CLI called `vp`. Vite+ is distinct from Vite, and it invokes Vite through `vp dev` and `vp build`. Run `vp help` to print a list of commands and `vp <command> --help` for information about a specific command.

Docs are local at `node_modules/vite-plus/docs` or online at https://viteplus.dev/guide/.

## Built-in Commands vs Scripts

`vp <name>` runs a built-in command. `vp run <name>` runs a `package.json` script or a `vite.config.ts` task. Scripts cannot overwrite built-ins, so `vp dev` and `vp run dev` may do different things. Check `package.json` and `vite.config.ts` first, and run `vp run <name>` when the project defines a script or task with that name.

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
