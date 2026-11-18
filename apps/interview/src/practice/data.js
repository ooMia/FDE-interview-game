// Sanitized, dated evidence. No resume body, participant answer, or credential.
export const evidenceFacts = [
  {
    id: "loop",
    title: "판단 루프 · 확인 → 심화 → 전환",
    status: "partial",
    summary: "질문 한도와 근거 연결은 구현·회귀 검증. 실제 대화의 의미 품질은 미검증.",
    date: "2026-11-12",
    source: "docs/conversation-poc-acceptance-2026-11-09.md",
    details: [
      "정규 질문 1~3개, 주제별 후속 질문 0~2개를 제한합니다.",
      "미언급·모호함을 역량 부족으로 확정하지 않는 의미적 판단은 별도 검토가 필요합니다.",
      "실제 이력서 검증은 첫 질문까지만 진행했고 사용자 답변은 0개입니다.",
    ],
  },
  {
    id: "api",
    title: "API · 원문 보존과 동일 세션 복구",
    status: "verified",
    summary: "FastAPI·Gateway 경계에서 잘못된 근거, 출력 잘림, 재시도를 합성 응답으로 확인.",
    date: "2026-11-11",
    source: "docs/tasks/2026-11-11-stable-interview.md",
    details: [
      "신규 경계 10개, 기존 source 계약과 합쳐 12개 테스트 통과.",
      "잘못된 출력 이후 ready/retryable 유지, 원문·질문·제출 ID 보존과 중복 방지를 확인했습니다.",
      "일시 장애는 합성 HTTP 응답으로 주입했습니다. 실제 Windows 서버를 중단한 검증은 아닙니다.",
    ],
  },
  {
    id: "web-live",
    title: "웹 연결 · 실제 이력서 첫 질문",
    status: "partial",
    summary: "실제 파일 첨부 → JD 선택 → Windows Ollama 첫 질문 표시를 두 모델로 확인.",
    date: "2026-11-11",
    source: "outputs/source-contract-fix-2026-11-11/result.json",
    details: [
      "서버가 받은 4,478바이트 이력서의 해시가 원본과 일치했습니다.",
      "Qwen 13.946초, Gemma 22.514초는 Gateway 호출 구간이며 클릭부터 표시까지의 지연이 아닙니다.",
      "첫 질문만 검증했습니다. 실제 사용자 답변·후속 대화·회고·Top 3 효과는 확인하지 않았습니다.",
    ],
  },
  {
    id: "deadline",
    title: "15분 상한 · 연결 BE에서 강제",
    status: "verified",
    summary: "절대 마감·늦은 응답 차단·답변 보존을 합성 검사로 확인. 기존 null 기록과 구분.",
    date: "2026-11-13",
    source: "tests/test_lab_deadline.py · commit 162cb3c",
    details: [
      "이전 11월 12일 버전의 deadline null 이력은 보존합니다. 연결한 개발 BE는 실제 interview_deadline을 반환합니다.",
      "마감 후 제출/재시도/재개를 거부하고 늦은 응답을 차단합니다. 브라우저 타이머만의 제한이 아닙니다.",
      "서버 합성 검사가 통과했습니다. 실제 15분 동안의 인간 면접 완주 효과는 미검증입니다.",
    ],
  },
  {
    id: "regression",
    title: "회귀 검사 · 서버 538 / 웹 56",
    status: "verified",
    summary: "11월 12일 실행 기록 기준. 웹 검사와 빌드도 통과.",
    date: "2026-11-12",
    source: "docs/tasks/2026-11-12-supervisor-feedback.md",
    details: [
      "서버 전체 pytest 538 passed, 웹 56 passed.",
      "웹 vp check는 포맷·린트·타입 오류와 경고 없음, vp run build 성공.",
      "이 앱 제작 중 전체 회귀를 다시 실행한 결과는 아닙니다. 기존 실행 기록을 읽어 확인했습니다.",
    ],
  },
  {
    id: "ruff",
    title: "남은 린트 · Ruff 11개",
    status: "failed",
    summary: "11월 12일 전체 재검사 실패. 변경 파일 검사 통과와 구분.",
    date: "2026-11-12",
    source: "apps/server · ruff check --no-cache .",
    details: [
      "이번 조사에서 읽기 전용으로 다시 실행했습니다. 종료 코드 1, 총 11개 진단입니다.",
      "복잡도 C901 3개, 줄 길이 E501 7개, import 순서 I001 1개.",
      "위치: experiment_response.py:32; interview_loop.py:36,39,40,314,328,353,354,355; test_experiment_gateway.py:100; test_interview_loop.py:3.",
    ],
  },
  {
    id: "types",
    title: "타입 검사 · 현재 오류 0개",
    status: "verified",
    summary: "11월 12일 서버 전체 Pyright 재검사 통과. 과거 7개 진단은 현재 잔여가 아닙니다.",
    date: "2026-11-12",
    source: "apps/server · pyright --pythonpath .venv/bin/python",
    details: [
      "이번 조사에서 서버의 가상환경을 지정해 직접 실행했습니다.",
      "0 errors, 0 warnings, 0 informations; 종료 코드 0.",
      "11월 10일 test_interview_loop.py:111의 7개 진단은 역사적 기록으로만 보존합니다.",
    ],
  },
  {
    id: "feedback",
    title: "종합 피드백 · 합성 E2E 검증",
    status: "partial",
    summary: "회고 → 연결 실패 → 재시도 → 결과 → 재조회·내보내기를 확인.",
    date: "2026-11-12",
    source: "outputs/supervisor-feedback-2026-11-12/README.md",
    details: [
      "합성 답변 2개와 실제 FastAPI/Gateway를 사용했습니다. Windows Ollama 호출은 하지 않았습니다.",
      "원문 근거 연결·실패 시 완료 기록 보존·같은 면접 재시도·새로고침·export를 확인했습니다.",
      "초기 브라우저 fixture의 profile ID 불일치가 보존되어 있어 그 export를 evaluation 입력으로 사용하지 않습니다.",
      "실제 모델의 복수 답변 종합 품질·출력 길이·지연은 미검증입니다.",
    ],
  },
  {
    id: "initial-failure",
    title: "보존된 실패 · 첫 질문 invalid_output",
    status: "failed",
    summary: "11월 11일 초기 실제 실행 실패. 이후 수정·성공 기록과 함께 보존.",
    date: "2026-11-11",
    source: "outputs/resume-browser-e2e-2026-11-11/result.json",
    details: [
      "첫 응답의 이력서 인용이 원문의 정확한 구절이 아니어서 거부됐습니다. 다음 시도도 invalid_output으로 실패했습니다.",
      "accepted 첫 질문 0개, 실제 사용자 답변·회고 0개. 원문 전달 자체는 일치했습니다.",
      "후속 source ID 계약·공백 제약 수정 후 두 모델의 첫 질문 성공을 확인했습니다. 생성 설정까지 동일한 대조 실험은 아닙니다.",
    ],
  },
  {
    id: "batch",
    title: "반복 수집 · 117 / 120",
    status: "partial",
    summary: "합성 40사례를 3회씩 수집. 생성 실패 3건, 누락 0건.",
    date: "2026-11-10",
    source: "outputs/live-experiments-2026-11-10/result.md",
    details: [
      "성공 117회의 행동은 모두 deepen이었고, 비교 가능한 CF 행동 변화는 0/36이었습니다.",
      "실패는 general-11의 직전 답변 밖 인용으로 발생했습니다. 실패 원본을 보존했습니다.",
      "수집률은 의미 정확성이 아닙니다. 실제 출력의 의미 판정과 사용자 효과는 미검증입니다.",
    ],
  },
  {
    id: "user-value",
    title: "신규 발견 · 사용자 가치 검증 전",
    status: "unverified",
    summary: "실제 지원자가 대화로 새 준비 공백을 발견했는지 아직 확인하지 않았습니다.",
    date: "2026-11-12",
    source: "docs/conversation-poc-acceptance-2026-11-09.md · V1/V2",
    details: [
      "사용자가 자기 말로 발견을 적고, 실제 질문·답변을 연결해야 합니다.",
      "사전 인식에 없었고 준비에 유용하다고 사용자가 확인한 경우만 유효 신규 발견 후보가 됩니다.",
      "모델의 요약이나 생성 과제 수를 사용자의 발견으로 대신하지 않습니다.",
    ],
  },
  {
    id: "evaluation",
    title: "연습용 최소 정책 · 실제 성향 미검증",
    status: "unverified",
    summary: "문서의 가상 FDE 리드·여섯 질문 검토 기준을 구현. 실제 회사 평가·성향은 미검증.",
    date: "2026-11-12",
    source: "profiles/wanted-369421.json · disclaimer/design_notes",
    details: [
      "직무 관련성·문맥 반영·열린 질문·추가 정보 가치·근거성·결핍 단정 회피를 본인이 검토합니다.",
      "가중치·통과선·실제 기업 페르소나는 미정 또는 미검증으로 유지합니다.",
      "채용 판정이나 합격률을 산출하지 않습니다.",
    ],
  },
];

evidenceFacts.unshift({
  id: "provider-v2",
  title: "Ollama 우선 · 실제 Groq fallback 확인",
  status: "partial",
  summary: "11월 13일 합성 입력에서 Local 호스트 조회 실패 → Groq 구조화 응답 성공.",
  date: "2026-11-13",
  source: "qa/live-provider-smoke-v2.json · ea3baa3",
  details: [
    "키 값은 서버에서만 읽고 정적 소스·브라우저·내보내기에 포함하지 않습니다.",
    "이 기록 당시 Ollama 연결은 실패해 원격 예비 모델을 사용했습니다. 이후 직접 Ollama 성공과 LAN 조회 재실패는 별도 항목에 보존합니다.",
    "실제 Groq 면접에서 답변 2개와 정확한 인용·판단을 기록했습니다. 두 판단은 transition이었으며 반복 질문을 관찰했습니다.",
    "기계적 인용·출처 검증을 의미 품질 통과로 확대하지 않습니다. 확인·심화 UI 전체 흐름은 합성 HTTP로 별도 검사합니다.",
  ],
});

evidenceFacts.unshift({
  id: "checks-v2",
  title: "이번 연결 검사 · 서버 591 / 랩 34",
  status: "verified",
  summary:
    "서버 590개 통과 후 포트 제한 1개를 허용된 실행 조건에서 재검사해 통과. 랩 34개와 실행기 2개 통과.",
  date: "2026-11-13",
  source: "docs/validation.md · 162cb3c",
  details: [
    "서버 전체 Pyright 오류·경고 0개. 전체 Ruff는 기존 11 진단을 유지하며 새 진단은 없습니다.",
    "합성 HTTP 브라우저에서 초기 3개·각 후속 2회, 답변 9개와 confirm/deepen/transition·정확한 인용 연결을 확인했습니다.",
    "본인 회고의 새로움·유용성·Top 3 비교와 같은 서버 면접에 회고 저장을 확인했습니다. 이는 합성 자료이며 인간 효과 검증이 아닙니다.",
  ],
});

evidenceFacts.unshift(
  {
    id: "checks-v3",
    title: "11월 13일 검사 · 서버 628 / 랩 61",
    status: "verified",
    summary:
      "전체 서버 628개, 랩 61개, 실행기 2개와 문법 검사 통과. 타입 오류 0개, 기존 린트 11건.",
    date: "2026-11-13",
    source: "docs/validation.md · f68bc27 / e500003",
    details: [
      "무손실 문맥 복원·이전 export·정책 변조·계측값 누락/오류/캐시 보존을 검사했습니다.",
      "같은 면접의 오래된 조회가 새 회고·생성·완료 평가를 덮어쓰는 실패를 재현하고 수정했습니다.",
      "기존 Ruff 11건(C901 3/E501 7/I001 1)은 남아 있으며 새 계측·문맥 변경의 추가 오류는 없습니다.",
    ],
  },
  {
    id: "ollama-live-v3",
    title: "직접 Ollama · 실제 900초 경계 확인",
    status: "partial",
    summary: "Groq 없이 구조화 응답과 첫 질문을 수신. 실제 900.382초 후 늦은 제출 거부·기록 보존.",
    date: "2026-11-13",
    source: "qa/ollama-v3/connectivity.json · deadline-live.json",
    details: [
      "gemma4:e4b-it-q4_K_M 직접 응답에서 입력34/출력15토큰. 첫 호출273.825초 중 로딩273.105초였습니다.",
      "별도 실제900초 검사에서 첫 질문14.07초, 늦은 제출 거부·답변수0 유지·현재 질문 제거·원래 마감 보존을 확인했습니다.",
      "재개 후 신뢰 LAN 주소 조회가 다시 실패했습니다. 복수 답변 대화·감독관 평가·9답변 출력은 실제 Ollama로 아직 검증하지 못했습니다.",
      "합성 입력 검사이며 실제 인간의15분 면접 완주나 의미 정확성 통과를 뜻하지 않습니다.",
    ],
  },
  {
    id: "evaluation-v3",
    title: "본인 회고 이후 · 답변별 세 기준 평가",
    status: "partial",
    summary:
      "구체성·판단 근거·검증 방법을 모든 답변의 원문 인용과 연결. 합성9답변 브라우저 복원 확인.",
    date: "2026-11-13",
    source: "dist/evaluation.js · docs/validation.md",
    details: [
      "발견 없음 포함 본인 회고를 먼저 확정하고 평가를 직접 요청합니다. 새로고침은 상태 조회만 수행합니다.",
      "잘못된 인용·다른 답변의 근거·빠진 기준/답변·채용 점수를 거부합니다. 미관찰은 능력 부족이 아닙니다.",
      "연습 초점을 시작 전에 선택하고 고정하며 재면접 전에 변경할 수 있습니다. 실제 기업 성향과 질문 효과는 미검증입니다.",
    ],
  },
  {
    id: "context-v3",
    title: "문맥 중복 제거 · 실제 토큰 비교 대기",
    status: "partial",
    summary: "이전 답변 전체를 보존하고 중복 JD·이력서만 참조화. 토큰 절감률·동등 품질은 미검증.",
    date: "2026-11-13",
    source: "server/interview_context.py · f68bc27",
    details: [
      "JD·이력서 공백까지 무손실로 복원하고 최신·이전 답변 원문을 유지합니다. 원래 기록을 요약으로 교체하지 않습니다.",
      "입력/출력/캐시 토큰은 공급자가 반환한 값만 표시하며 미측정은0으로 만들지 않습니다.",
      "다음 최소 검사: 현재 Windows LAN 연결 확인 후 같은 모델·같은 답변의 full/source_refs_v1 한 쌍에서 토큰수·정확한 인용·질문 의미를 함께 검토합니다.",
    ],
  },
);

evidenceFacts.unshift(
  {
    id: "checks-v4",
    title: "로컬 연습 검사 · 서버 653 / 랩 93",
    status: "verified",
    summary: "전체 서버653·랩93·실행기2·문법·타입 검사 통과. 기존 Ruff11건은 남아 있습니다.",
    date: "2026-11-14",
    source: "docs/validation.md · f13d0c7 / 7351422 / a2aa65c",
    details: [
      "전체 JD15개, 질문 상한, 감독관 프리셋, 세션 설정 보존·복원 계약을 검사했습니다.",
      "반복 질문 거부·원본 답변 보존, 조회 시계 차이에 의한 타임라인 순서 오류를 재현하고 수정했습니다.",
      "참고 JD의 합성4답변 면접→회고→평가→복원, 새 JD 전환 후 이전 기준 보존,390px 화면과 손상 기록 보호를 브라우저에서 확인했습니다.",
    ],
  },
  {
    id: "ollama-live-v4",
    title: "실제 Ollama · 9답변 면접과 평가·복원",
    status: "partial",
    summary:
      "초기3·후속 각2·답변9개 완료. 정확한 인용·출처·상한과 저장 후 평가 복원을 확인했습니다.",
    date: "2026-11-14",
    source: "qa/ollama-v4/postfix-full/live-suite.json",
    details: [
      "gemma4:e4b-it-q4_K_M, 합성 자료만 사용했고 Groq fallback은 사용하지 않았습니다.",
      "같은 문장 반복 없음, 원문 인용·출처·질문 상한 통과. 면접 중 검증 실패 후 명시적 재시도1회로 회복했습니다.",
      "평가 첫 시도 invalid_output, 두 번째47.268초에 모든9답변의 구체성·판단 근거·검증 방법과 원문 인용을 연결했습니다.",
      "독립 저장소 재로딩·export에서9답변과 완료 평가 보존. 인간의 발견 효과나 일반적인 의미 품질 통과는 아닙니다.",
    ],
  },
  {
    id: "diversity-v4",
    title: "15개 JD · 질문 구성과 가상 성향 선택",
    status: "partial",
    summary: "참고JD 포함15개, 초기1~3·후속0~2, 질문 초점3종·감독관3종을 로컬에서 선택합니다.",
    date: "2026-11-14",
    source: "docs/superpowers/specs/2026-11-14-local-practice-design.md",
    details: [
      "선택한 JD의 가상 페르소나와 출처를 표시합니다. 감독관 성향은 균형형·코칭형·검증형이며 모든 성향에 같은 세 기준과 인용 규칙을 적용합니다.",
      "실제 Ollama에서 참고JD wanted-375402의 초기2·후속0·코칭형 면접 완료, 평가 재시도 후 성공과 저장·설정 복원을 확인했습니다.",
      "같은 답변의 질문 초점 대조에서 차이는 관찰했으나 주도성·협업 효과가 약했습니다. 실제 회사 성향과 스타일의 일반적 효과는 미검증입니다.",
    ],
  },
  {
    id: "context-v4",
    title: "문맥 입력 토큰 10.86% 감소 · 품질 동등성 미확인",
    status: "partial",
    summary:
      "한 쌍의 같은 모델·5개 이전 답변·같은 최신 답변에서3968→3537토큰. 압축 쪽 반복 질문으로 품질 동등성은 미통과.",
    date: "2026-11-14",
    source: "qa/ollama-v4/postfix-suite.json · f13d0c7",
    details: [
      "원문 무손실 복원과 정확한 소유 인용은 두 요청 모두 통과했습니다. 문맥을 요약해 이전 답변을 버리지 않습니다.",
      "압축 응답의 반복 질문을 발견해 새 응답의 정확한 반복을 거부하도록 수정했습니다. 수정 후9답변 검증은 재시도 포함 성공했습니다.",
      "기존 한 쌍의431토큰 절감을 재시도 비용을 포함한 전체 효율이나 동등한 답변 품질로 확대하지 않습니다.",
      "다음 최소 기술 검증: 새 반복 방어를 포함한 고정 대조 사례에서 재시도 포함 전체 토큰과 질문의 추가 정보 가치를 함께 비교합니다.",
    ],
  },
  {
    id: "failure-v4",
    title: "보존된 실패 · 근거 ID 폭증과 평가 응답 오류",
    status: "failed",
    summary:
      "수정 전6번째 답변 판단에서 출력 길이 실패. 근거 참조 상한 수정 후9답변 완료했으나 재시도 필요 사례는 남았습니다.",
    date: "2026-11-14",
    source: "qa/ollama-v4/live-suite.json · postfix-full/live-suite.json",
    details: [
      "이전 basis_ids 반복으로 출력 예산이 소모됐습니다. 새 생성은1~6개 고유 참조만 허용하며 과거 원본 기록은 유지합니다.",
      "새 최대 구성에서 후속 질문 누락·반복 응답은 거부하고 제한 재시도했습니다. 최종 평가도 첫 시도 실패를 보존합니다.",
      "실패를 자동으로 정상 결과로 바꾸지 않고 답변 보존·사용자 재시도·미검증 범위를 구분합니다.",
    ],
  },
);

export const sourceProfile = {
  company: "마키나락스",
  role: "Forward Deployed Engineer - LLM (창원)",
  jdUrl: "https://www.wanted.co.kr/wd/369421",
  jdId: "wanted-369421",
  jdObserved: "2026-11-07",
  resumeName: "현재 이력서 초안",
  resumeDate: "2026-11-10",
  resumeBytes: 4478,
  resumeHash: "af9ccdb41589d80d039424d15e23a6c3e9b546e12417f608ccd761c4f8acc9c4",
  resumeClaims: [
    "기재된 경험·역량은 지원자의 자기 서술입니다. 외부 사실 확인은 미검증입니다.",
    "원문은 배포물에 포함하지 않았습니다. 실제 면접에는 이 해시와 일치하는 로컬 문서를 사용하세요.",
  ],
  jdRequirements: [
    "산업 데이터를 분석해 문제를 정의하고 Agent·LLM을 현장에 적용",
    "Python으로 실제 문제를 해결하는 코드 구현",
    "최신 AI·LLM 연구를 이해하고 서비스·시스템에 적용",
    "동료와 문제 정의부터 결과 완성까지 협업",
    "LLM/VLM·RAG 파이프라인 평가 경험은 우대 사항",
  ],
};

export const nextCheck = {
  title: "실제 답변 1개로 후속 질문의 연결 확인",
  steps: [
    "같은 JD와 해시가 일치하는 이력서로 Baseline을 고정한다.",
    "사용자가 사전 인식과 실제 답변 1개를 직접 입력한다.",
    "답변 근거 → 확인/심화 판단 → 후속 질문 1개의 연결을 기록한다.",
    "모델 요약 전에 사용자가 새 설명 공백과 계기 발화를 직접 적는다.",
    "사전 인식과 비교하고 새로움·유용성·남은 불확실성을 표시한다.",
  ],
  acceptance:
    "질문·답변·후속 질문의 근거가 연결되고 사용자가 새로움과 유용성을 직접 판단한다. 발견이 없으면 없음으로 기록한다. 한 번의 확인을 전체 면접·평가 품질 통과로 확대하지 않는다.",
};
