# 로컬 FDE 면접 연습실

저장소 루트에서 실행한다.

```sh
npm --prefix apps/interview run dev
```

브라우저에서 [면접 연습실](http://127.0.0.1:4173)을 연다. 실행기는 React 빌드를 만들고
같은 주소에서 FastAPI의 /api와 화면을 제공한다. 종료는 Ctrl+C다.
사전 설치는 apps/server의 uv sync --locked, 이 앱의 vp install --frozen-lockfile이다.
React·TypeScript·Vite+와 기존 lockfile을 사용한다.

## 면접 흐름

준비에서 15개 JD 중 연습 순서를 정하고 이력서를 입력하거나 UTF-8 텍스트 파일을 연결한다.
각 면접 시작 때 JD·이력서·사전 인식·모델·정규1~3/후속0~2·질문 초점·감독관 설정을 고정한다.
다음 JD에서는 새 자료와 설정을 선택할 수 있다. 이전 면접의 Baseline은 기록에서 다시 연다.

답변은 편집한 원문대로 보낸다. 전송 결과가 불분명하면 동일 제출 ID로 재전송한다.
서버가 15분 상한을 적용하며 중단된 면접은 사용자 선택으로 재개한다.
종료 후 본인 회고를 제출하면 질문·답변·판단·인용 타임라인과 사전 인식/Top 3 비교를 연다.
회고 순서를 바꿔 다음 준비 순위를 정할 수 있다. 감독관 평가는 명시적으로 요청한다.
저장된 평가·기록 재조회와 내보내기는 생성 호출을 하지 않는다.

모델 실험은 실험 탭에서 실행하며 탭을 옮겨도 진행 요청과 최신 결과가 유지된다.
?lab=layout은 합성 예시를 쓰는 레이아웃 미리보기다.
결과의 ‘로컬 연습 기록·검증 보기’에서 이전 practice Baseline·수동 면접·ChatGPT 후속 질문·
타임라인·Top 3·검증 체크리스트와 실패/미해결 기록을 이어간다.

상호작용과 검증 현황은 사이드바의 ‘기록’에서 찾는다.
현재 면접의 질문·답변·인용·판단, 기존 연습의 발견/검증/미해결을 유형·검색어·순서로 조회한다.
저장된 호출·재시도는 요청 ID·공급자·토큰·실패 상태로 구분하며 계측 누락은 미측정으로 표시한다.
검증 체크리스트에서 성공 기준·근거·미해결·다음 작은 작업을 기존 기록에 추가할 수 있다.

## 기존 기록과 설정

첫 실행 전에 이전 practice와 web 서버를 종료한다. 첫 실행은 이전 practice DB와 서버에
설정된 web DB를 읽기 전용으로 열어 var/interviews.sqlite3에 한 번 합친다.
원본 DB는 그대로 두며 동일 ID·동일 내용은 한 번만 가져온다.
같은 ID의 다른 내용이 있으면 그 실행의 이전을 전부 취소하고 안내한다.
통합 DB의 새 변경과 삭제 기록은 다음 실행 때 이전 원본으로 되돌리지 않는다.
새 DB는 소유자 전용 권한으로 생성되며 Git에서 제외한다.

Provider 설정은 FDE_PROVIDER_ENV_FILE 명시값, apps/interview/.env, 기존
apps/practice/.env 순서로 찾는다. Windows Ollama 우선과 Groq 예비 호출은 서버가 처리한다.
서버의 기존 설정 파일은 기존 위치에서 읽는다. /api/runtime은 설정 조회다.

같은 브라우저의 http://127.0.0.1:4173에서는 이전 practice 저장 키를 읽는다.
기존 web의 fde.interview.drafts.v1 초안도 같은 origin에서는 복원 여부를 선택한다.
다른 origin에 보관했다면 이전 주소로 초안 내보내기 화면을 연다.
다음 예의 origin은 실제 사용했던 주소로 지정한다.

```sh
npm --prefix apps/interview run transfer:drafts -- --origin http://localhost:5173
```

그 origin의 /draft-transfer.html에서 파일을 내보내고, 새 앱의 ‘초안 옮기기’로 가져온다.
이전 파일에는 지원 자료와 미제출 답변이 포함될 수 있다.
가져온 자료는 화면 전환을 확인한 뒤 메모리에서 열며 ‘입력 자동 보관’을 선택해야 저장된다.
손상 기록은 원본 내보내기를 제공하고 자동으로 덮어쓰지 않는다.

## 복구

통합 실행기를 Ctrl+C로 종료한다. 기존 DB 하나를 직접 선택해 열 수 있다.

```sh
FDE_INTERVIEW_DB_PATH=/absolute/path/to/interviews.sqlite3 npm --prefix apps/interview run dev
```

이 설정은 이전 자료 합치기를 건너뛴다. 전환 전 화면까지 복구할 경우
Git의 전환 전 커밋 fa33f5f에서 기존 앱 소스를 별도 폴더로 복원해 원래 DB 복사본으로 실행한다.
전환 이후 기록은 통합 DB에도 있으므로 함께 백업한다.
개인 파일은 별도로 보존한다.

## 검증과 코드 안내

이 앱에서 vp check, vp test, vp run build,
npm run test:practice, npm run test:runner를 실행한다.
브라우저·SQLite 합성 검증과 각 작업 결과는 [통합 작업 기록](../../docs/tasks/2026-11-15-unified-interview.md),
이전 실측 결과는 [이전 검증 기록](docs/validation.md)에 있다.
담당 코드와 가장 가까운 테스트는 [AGENTS.md](AGENTS.md)를 따른다.
