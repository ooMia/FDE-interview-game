import InterviewApp from "./features/interview/InterviewApp";
import InterviewPrototype from "./InterviewPrototype";

export default function App() {
  return new URLSearchParams(window.location.search).get("lab") === "layout" ? (
    <>
      <p className="layout-disclosure" role="status">
        합성 예시 · 레이아웃 미리보기
      </p>
      <InterviewPrototype />
    </>
  ) : (
    <InterviewApp />
  );
}
