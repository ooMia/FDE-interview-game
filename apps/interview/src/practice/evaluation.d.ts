import type { Session } from "../features/archive/types";
import type { FinalFeedback } from "../features/interview/types";
export function validateEvaluation(
  result: unknown,
  session: Session,
): { feedback: FinalFeedback; reflectionSubmitted: boolean; outcome: string; interviewId: string };
