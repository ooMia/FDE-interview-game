import { createServer } from "node:http";
import { readFile } from "node:fs/promises";

const args = process.argv.slice(2);
if (args.length !== 2 || args[0] !== "--origin") {
  throw new Error("기존 주소를 지정하세요. 예: --origin http://localhost:5173");
}
const origin = new URL(args[1]);
if (
  origin.protocol !== "http:" ||
  !["localhost", "127.0.0.1", "[::1]"].includes(origin.hostname) ||
  origin.username ||
  origin.password ||
  origin.pathname !== "/" ||
  origin.search ||
  origin.hash
) {
  throw new Error("기존 웹의 로컬 HTTP origin을 지정하세요.");
}
const html = await readFile(new URL("../public/draft-transfer.html", import.meta.url));
const http = createServer((request, response) => {
  if (
    request.headers.host !== origin.host ||
    request.url !== "/draft-transfer.html" ||
    !["GET", "HEAD"].includes(request.method)
  ) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, {
    "Content-Type": "text/html; charset=utf-8",
    "Cache-Control": "no-store",
    "X-Content-Type-Options": "nosniff",
  });
  response.end(request.method === "GET" ? html : undefined);
});
http.on("error", (error) => {
  console.error("기존 주소에서 초안 이전 화면을 열 수 없습니다.", error.code);
  process.exitCode = 1;
});
http.listen(Number(origin.port || 80), origin.hostname.replace(/^\[|\]$/g, ""), () => {
  console.log(origin.origin + "/draft-transfer.html");
});
