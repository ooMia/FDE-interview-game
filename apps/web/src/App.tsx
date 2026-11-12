import InterviewPrototype from "./InterviewPrototype";
import InterviewApp from "./features/interview/InterviewApp";

export default function App() {
  return new URLSearchParams(window.location.search).get("lab") === "layout" ? (
    <InterviewPrototype />
  ) : (
    <InterviewApp />
  );
}
