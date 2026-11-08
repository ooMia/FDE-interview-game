// Throwaway PoC: four B-layout combinations on /?variant=B1|B2|B3|B4.
import { useEffect, useState, type ReactNode } from "react";
import "./App.css";

const variants = [
  { id: "B1", name: "기준", questionHeight: 190, historyWidth: 288 },
  { id: "B2", name: "질문 확대", questionHeight: 230, historyWidth: 288 },
  { id: "B3", name: "기록 확대", questionHeight: 190, historyWidth: 384 },
  { id: "B4", name: "둘 다 확대", questionHeight: 230, historyWidth: 384 },
] as const;
const screens = { prepare: "준비", interview: "면접", result: "결과", experiment: "실험" };
type Screen = keyof typeof screens;
const jobs = ["예시 A · AI 솔루션 FDE", "예시 B · 플랫폼 FDE"];
const question =
  "고객의 ‘AI를 도입하고 싶다’는 요청을 받았습니다. 첫 미팅에서 무엇을 확인하고, PoC의 성공 기준을 어떻게 정하시겠어요?";

function readVariant() {
  const id = new URLSearchParams(window.location.search).get("variant");
  return Math.max(
    0,
    variants.findIndex((item) => item.id === id),
  );
}

function Panel({ area, title, children }: { area: string; title: string; children: ReactNode }) {
  return (
    <section className={`panel ${area}`} aria-label={title}>
      <h2>
        <span className="zone">{area}</span>
        {title}
      </h2>
      {children}
    </section>
  );
}

export default function InterviewPrototype() {
  const [variant, setVariant] = useState(readVariant);
  const [screen, setScreen] = useState<Screen>("interview");
  const [selected, setSelected] = useState([0]);
  const [draft, setDraft] = useState("");
  const [answers, setAnswers] = useState<string[]>([]);
  const [interrupted, setInterrupted] = useState(false);
  const current = variants[variant];

  function changeVariant(index: number) {
    const next = (index + variants.length) % variants.length;
    const url = new URL(window.location.href);
    url.searchParams.set("variant", variants[next].id);
    window.history.replaceState(null, "", url);
    setVariant(next);
  }

  useEffect(() => {
    function onKey(event: KeyboardEvent) {
      if (
        event.target instanceof HTMLElement &&
        event.target.closest("input, textarea, select, [contenteditable]")
      )
        return;
      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        changeVariant(variant + (event.key === "ArrowLeft" ? -1 : 1));
      }
    }
    function onPopState() {
      setVariant(readVariant());
    }
    window.addEventListener("keydown", onKey);
    window.addEventListener("popstate", onPopState);
    return () => {
      window.removeEventListener("keydown", onKey);
      window.removeEventListener("popstate", onPopState);
    };
  }, [variant]);

  function start() {
    setDraft("");
    setAnswers([]);
    setInterrupted(false);
    setScreen("interview");
  }

  return (
    <div className="prototype">
      <div className="lab-bar">
        <span className="eyebrow">
          LAYOUT LAB <b>02 · B 계열</b>
        </span>
        <p>
          {current.id} · 질문 높이 {current.questionHeight}px / 기록 폭 {current.historyWidth}px
        </p>
        <span className="badge">1280 × 680 · 고정 화면</span>
      </div>
      <header className="app-header">
        <div className="brand">
          <span className="brand-mark">f.</span>
          <div>
            <strong>FDE INTERVIEW</strong>
            <small>한 번의 질문, 더 나은 다음 답변.</small>
          </div>
        </div>
        <nav aria-label="화면 미리보기">
          {Object.entries(screens).map(([id, name], index) => (
            <button
              key={id}
              aria-current={screen === id ? "page" : undefined}
              onClick={() => setScreen(id as Screen)}
            >
              <span>0{index + 1}</span> {name}
            </button>
          ))}
        </nav>
        <span className="badge">THROWAWAY PoC</span>
      </header>

      {screen === "interview" && (
        <main
          className="interview-grid"
          style={{
            gridTemplateColumns: `208px 1fr ${current.historyWidth}px`,
            gridTemplateRows: `${current.questionHeight}px 1fr 100px`,
          }}
        >
          <Panel area="persona" title="면접관">
            <div className="avatar" aria-hidden="true">
              F<span>가상</span>
            </div>
            <p className="eyebrow">INTERVIEWER / 01</p>
            <h3>
              문제를 정의하는
              <br />
              기술 리드
            </h3>
            <p className="muted">{jobs[selected[0] ?? 0]}</p>
            <div className="rule" />
            <p className="persona-note">
              “기술을 고르기 전에,
              <br />
              해결할 문제부터 듣고 싶어요.”
            </p>
            <span className="badge">합성 페르소나</span>
          </Panel>
          <Panel area="question" title="현재 질문">
            <p className="eyebrow">
              정규 질문 01 <span className="muted">/ 최대 6개 · 예시</span>
            </p>
            <h1>{question}</h1>
          </Panel>
          <Panel area="clocks" title="남은 시간">
            <div className="timers">
              <div>
                <small>질문 묶음</small>
                <strong>01:12</strong>
              </div>
              <div>
                <small>전체 면접</small>
                <strong>10:42</strong>
              </div>
            </div>
            <small className="muted">정적 표시 예시 · 실제 시계 미연결</small>
          </Panel>
          <Panel area="history" title="확정 답변">
            <div className="answer-log" aria-live="polite">
              {answers.length === 0 ? (
                <div className="empty">
                  <span>↗</span>
                  <p>전송한 답변이 여기에 쌓입니다.</p>
                  <small>작성 중인 초안과 구분해서 확인하세요.</small>
                </div>
              ) : (
                answers.map((answer, index) => (
                  <article key={index}>
                    <small>답변 {String(index + 1).padStart(2, "0")} · 전송 확정</small>
                    <p>{answer}</p>
                  </article>
                ))
              )}
            </div>
          </Panel>
          <Panel area="answer" title="답변 작성">
            <label className="input-mode">
              입력 모드
              <select aria-label="입력 모드">
                <option>직접 입력</option>
                <option>외부 전사 텍스트</option>
              </select>
            </label>
            <textarea
              aria-label="답변 초안"
              value={draft}
              onChange={(event) => setDraft(event.target.value)}
              placeholder="생각을 정리하고 답변을 입력하세요. 외부 전사 앱의 텍스트도 이곳에서 수정할 수 있어요."
            />
            <div className="draft-meta">
              <small>미전송 초안</small>
              <small>{draft.length}자</small>
            </div>
            <button
              className="primary"
              disabled={!draft.trim() || interrupted}
              onClick={() => {
                setAnswers([...answers, draft]);
                setDraft("");
              }}
            >
              답변 전송 <span>↗</span>
            </button>
            <small className="muted">전송해도 시계는 멈추지 않습니다.</small>
          </Panel>
        </main>
      )}

      {screen === "prepare" && (
        <main className="prepare-grid">
          <Panel area="jobs" title="JD 선택">
            <p className="muted">선택한 순서대로 독립된 면접을 진행합니다.</p>
            {jobs.map((job, index) => (
              <label className="job" key={job}>
                <input
                  type="checkbox"
                  checked={selected.includes(index)}
                  onChange={() =>
                    setSelected(
                      selected.includes(index)
                        ? selected.filter((item) => item !== index)
                        : [...selected, index],
                    )
                  }
                />
                <span>
                  <strong>{job}</strong>
                  <small>합성 JD · 실제 카탈로그 미연결</small>
                </span>
              </label>
            ))}
            <label className="field">
              새 JD 원문
              <textarea placeholder="새 JD를 붙여넣는 구역 · 프로필 생성은 추후 연결" />
            </label>
          </Panel>
          <Panel area="materials" title="지원 자료">
            <p className="muted">선택한 JD 면접에 공통으로 사용할 텍스트</p>
            <textarea
              aria-label="지원 자료 텍스트"
              placeholder="이력서·포트폴리오 텍스트를 붙여넣으세요. PoC 확인에는 합성 데이터를 사용하세요."
            />
            <small className="muted">이 화면의 입력은 메모리에만 유지됩니다.</small>
          </Panel>
          <Panel area="queue" title="진행 순서">
            <p className="eyebrow">{selected.length}개의 독립된 면접</p>
            <ol className="queue-list">
              {selected.map((index) => (
                <li key={index}>{jobs[index]}</li>
              ))}
            </ol>
            <p className="muted">첫 번째 JD의 면접 배치를 미리 봅니다.</p>
            <button className="primary" disabled={selected.length === 0} onClick={start}>
              면접 미리보기 <span>→</span>
            </button>
          </Panel>
        </main>
      )}

      {screen === "result" && (
        <main className="result-grid">
          <Panel area="outcome" title="판정 결과">
            <p className="eyebrow">{interrupted ? "SESSION INTERRUPTED" : "SAMPLE REPORT / 01"}</p>
            <h3 className="outcome-title">{interrupted ? "사용자 중단" : "후순위 후보"}</h3>
            <p className="muted">
              {interrupted
                ? "이 PoC에서는 중단한 답변을 평가하지 않습니다."
                : "아래 내용은 입력한 답변과 무관한 합성 평가 예시입니다."}
            </p>
            <div className="score">
              {interrupted ? "—" : "68"}
              <small>{interrupted ? "미평가" : "/ 100 · 예시"}</small>
            </div>
            <button onClick={start}>다시 미리보기 →</button>
          </Panel>
          <Panel area="assessment" title="역량별 평가·근거">
            {interrupted ? (
              <p className="muted">중단 상태 · 평가 결과 없음</p>
            ) : (
              <>
                <p className="muted">누적 평가 예시 · 0점과 미평가를 구분합니다.</p>
                {[
                  ["문제 정의", "3 / 4", "업무 병목과 성공 지표를 연결했습니다."],
                  ["기술 판단", "2 / 4", "대안 사이의 선택 근거가 더 필요합니다."],
                  ["고객 협업", "미평가", "판단할 답변 근거가 없습니다."],
                ].map(([name, score, evidence]) => (
                  <article className="assessment-row" key={name}>
                    <div>
                      <strong>{name}</strong>
                      <span>{score}</span>
                    </div>
                    <p className="muted">{evidence}</p>
                  </article>
                ))}
              </>
            )}
          </Panel>
          <Panel area="feedback" title="다음 연습을 위한 피드백">
            {interrupted ? (
              <p className="muted">
                피드백은 생성하지 않았습니다. 전송한 텍스트는 면접 화면에서 확인할 수 있습니다.
              </p>
            ) : (
              <>
                <article>
                  <small>강점</small>
                  <p>모델보다 고객의 업무 흐름을 먼저 살폈습니다.</p>
                </article>
                <article>
                  <small>부족점</small>
                  <p>성공 기준을 검증할 기간과 수치가 빠졌습니다.</p>
                </article>
                <article>
                  <small>답변 개선 예시</small>
                  <p>
                    “2주간 실제 문의 100건으로 검증하고, 처리 시간 30% 감소를 성공 기준으로
                    합의하겠습니다.”
                  </p>
                </article>
                <article>
                  <small>다음 연습 행동</small>
                  <p>PoC 성공 지표 2개와 중단 기준 1개를 정해 보세요.</p>
                </article>
              </>
            )}
            <small className="muted">기록 저장·내보내기·삭제는 서버 연결 후 구현</small>
          </Panel>
        </main>
      )}

      {screen === "experiment" && (
        <main className="experiment-grid">
          <Panel area="settings" title="생성 설정">
            <p className="muted">면접 화면과 분리한 설정 배치 예시</p>
            <label className="field">
              모델
              <input defaultValue="example-model" />
            </label>
            <label className="field">
              사고 옵션
              <select defaultValue="default">
                <option value="default">모델 기본값</option>
                <option value="true">사용 요청</option>
                <option value="false">사용 안 함 요청</option>
              </select>
            </label>
            <label className="field">
              Temperature
              <input type="number" defaultValue="0.7" min="0" step="0.1" />
            </label>
            <small className="muted">모델 목록·옵션 지원 여부 미확인</small>
          </Panel>
          <Panel area="request" title="JSON 요청 편집">
            <textarea
              className="code"
              aria-label="JSON 요청 예시"
              defaultValue={
                '{\n  "model": "example-model",\n  "stream": true,\n  "messages": [\n    {\n      "role": "user",\n      "content": "합성 답변 예시"\n    }\n  ]\n}'
              }
            />
            <small className="muted">독립된 편집 예시 · 생성 설정과 동기화·실행 미연결</small>
          </Panel>
          <Panel area="raw" title="원문 응답 열람">
            <p className="muted">합성 응답 · 사고와 최종 내용을 분리합니다.</p>
            <article>
              <small>사고 출력 / thinking</small>
              <pre>고객의 목표를 구체화할{"\n"}확인 질문을 구성한다.</pre>
            </article>
            <article>
              <small>최종 내용 / content</small>
              <pre>성공 여부를 판단할 지표를{"\n"}하나만 골라 주시겠어요?</pre>
            </article>
            <small className="muted">실제 요청·응답·통계 기록은 추후 연결</small>
          </Panel>
        </main>
      )}

      <footer className="app-footer">
        <span>
          <i /> 합성 데이터 · API 미연결 · {screens[screen]} 화면
        </span>
        <span>입력은 새로고침 시 사라집니다.</span>
        {screen === "interview" && (
          <button
            disabled={interrupted}
            onClick={() => {
              setInterrupted(true);
              setScreen("result");
            }}
          >
            면접 중단
          </button>
        )}
      </footer>
      {import.meta.env.DEV && (
        <aside className="prototype-switcher" aria-label="프로토타입 선택">
          <button aria-label="이전 레이아웃" onClick={() => changeVariant(variant - 1)}>
            ←
          </button>
          {variants.map((item, index) => (
            <button
              key={item.id}
              aria-pressed={variant === index}
              onClick={() => changeVariant(index)}
            >
              {item.id}
              <span>{item.name}</span>
            </button>
          ))}
          <button aria-label="다음 레이아웃" onClick={() => changeVariant(variant + 1)}>
            →
          </button>
        </aside>
      )}
    </div>
  );
}
