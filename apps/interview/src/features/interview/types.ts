export interface Question {
  question_id: string;
  bundle_id: string;
  kind: "regular" | "clarification";
  text: string;
  intent: string;
  bases: { kind: "jd" | "practice" | "resume"; ref: string }[];
}
export interface Answer {
  submission_id: string;
  question_id: string;
  text: string;
  input_mode: "manual" | "external_transcription";
  received_at?: string;
}
export type SupervisorStyle = "balanced" | "coach" | "challenger";
export type PracticeFocus = "balanced" | "verification" | "ownership";
export type ContextPolicy = "full" | "source_refs_v1";
export interface FrozenConfig {
  max_regular: number;
  max_followups: number;
  duration_seconds: number;
  supervisor_style: SupervisorStyle;
  context_policy: ContextPolicy;
}
export interface Snapshot {
  session_config?: FrozenConfig | null;
  interview_deadline?: string | null;
  server_time?: string;
  interview_id: string;
  profile_id: string;
  profile_version: string;
  status: "ready" | "generating" | "completed" | "interrupted";
  persona: { role: string };
  current_question: Question | null;
  questions: Question[];
  submitted_answers: Answer[];
  regular_question_count: number;
  last_error: { message: string; code?: string; retryable?: boolean } | null;
}
export interface Reflection {
  text: string;
  submission_id: string;
  was_known: boolean;
  useful: boolean;
}
export interface FeedbackEvidence {
  submission_id: string;
  question_id: string;
  quote: string;
}
export interface FeedbackPoint {
  message: string;
  evidence: FeedbackEvidence[];
}
export interface FinalFeedback {
  status: "not_requested" | "generating" | "ready" | "error";
  request_id: string | null;
  error: { message: string; code: string; retryable: boolean } | null;
  content: {
    summary: string;
    reviews: {
      submission_id: string;
      question_id: string;
      opinion: string;
      evidence: FeedbackEvidence[];
      criteria: {
        criterion: "specificity" | "reasoning" | "verification";
        rating: "supported" | "partial" | "not_observed";
        rationale: string;
      }[];
    }[];
    strengths: FeedbackPoint[];
    improvements: FeedbackPoint[];
    next_steps: FeedbackPoint[];
    limitations: string[];
  } | null;
}
export interface Result {
  interview_id: string;
  outcome: "deferred" | "interrupted" | "pass" | "fail";
  questions: Question[];
  submitted_answers: Answer[];
  pre_reflections: string[];
  reflections: Reflection[];
  reflection_submitted: boolean;
  final_feedback?: FinalFeedback;
  practice_feedback?: {
    question_id: string;
    submission_id: string;
    observed_quote: string;
    reflection: string;
    observation: string;
    unknowns: string;
    next_action: string;
  }[];
  decisions: {
    question_id: string;
    submission_id: string;
    action: "confirm" | "deepen" | "transition";
    observed_quote: string;
    observation: string;
    unknowns: string;
    reason: string;
    bases: { kind: string; ref: string }[];
  }[];
}
export interface Create {
  creation_id: string;
  context_policy?: ContextPolicy;
  supervisor_style?: SupervisorStyle;
  duration_seconds?: number;
  profile_id: string;
  materials_text: string;
  pre_reflections: string[];
  max_regular: number;
  max_followups: number;
  config: {
    model: string;
    system_prompt: string;
    options?: { num_ctx: number; num_predict: number };
    think?: false;
  };
}

export interface Summary {
  interview_id: string;
  profile_id: string;
  profile_version: string;
  company: string | null;
  title: string | null;
  status: Snapshot["status"];
  created_at: string;
}
