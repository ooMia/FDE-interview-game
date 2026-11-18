import { spawn } from "node:child_process";
import { existsSync } from "node:fs";
import { dirname, join, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const root = resolve(dirname(fileURLToPath(import.meta.url)), "..");
const server = resolve(root, "../server");
const python = join(server, ".venv", "bin", "python");
const testing = process.argv.includes("--test");

if (!existsSync(python)) {
  console.error("apps/server에서 uv sync --locked를 실행한 뒤 다시 시작하세요.");
  process.exit(1);
}

const port = Number(process.env.FDE_LAB_PORT ?? 4173);
if (!Number.isInteger(port) || port < 1024 || port > 65535) {
  console.error("FDE_LAB_PORT는 1024~65535 범위여야 합니다.");
  process.exit(1);
}

let child;
let stopping = false;
for (const signal of ["SIGINT", "SIGTERM"]) {
  process.on(signal, () => {
    if (!stopping) child?.kill(signal);
    stopping = true;
  });
}

function run(program, args, cwd, env = process.env) {
  return new Promise((accept, reject) => {
    child = spawn(program, args, {
      cwd,
      env,
      stdio: "inherit",
      detached: process.platform !== "win32",
    });
    child.once("error", reject);
    child.once("exit", (code, signal) => accept(code ?? (signal && stopping ? 0 : 1)));
  });
}

const environment = {
  ...process.env,
  PYTHONPATH: join(server, "src"),
  PYTHONDONTWRITEBYTECODE: "1",
};
if (testing) {
  process.exitCode = await run(
    python,
    ["-m", "pytest", "-q", "-c", join(server, "pyproject.toml"), "tests/runner"],
    root,
    environment,
  );
} else {
  // Only the FastAPI process binds the local address and handles model calls.
  const built = await run("vp", ["run", "build"], root);
  if (built || stopping) {
    process.exitCode = built;
  } else {
    process.exitCode = await run(
      python,
      [join(root, "scripts/serve.py"), String(port)],
      server,
      environment,
    );
  }
}
