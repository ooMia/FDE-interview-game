import type { Create, Answer } from "../interview/types";
import type { ProfileSummary } from "../preparation/types";
export interface Baseline {
  id?: string;
  jdId: string;
  locked: boolean;
  areas: string[];
  resumeHash: string;
  resume?: { name: string; size: number };
  profile?: {
    company: string;
    role: string;
    jdVersion?: string;
    jdRequirements?: string[];
    jdUrl?: string | null;
    persona?: { role: string };
  };
}
export interface Entry {
  id: string;
  text: string;
  type: string;
  at: number;
  body?: string;
  criterion?: string;
  evidence?: string;
  source?: string;
  status?: string;
  rationale?: string;
  unknowns?: string;
  unresolved?: string;
  nextAction?: string;
}
export interface Session {
  evaluation?: unknown;
  gapOrder?: string[];
  backendId?: string;
  mode?: string;
  profileVersion?: string;
  backendStatus?: string;
  questionIndex: number;
  followups: number[];
  startedAt: number;
  finishedAt: number | null;
  status: "active" | "finished";
  currentQuestion: { id: string; text: string; answered: boolean };
  events: Entry[];
  candidates: { id: string; status: string; evidence: string; area: string }[];
  answers: { id: string; text: string }[];
  gaps: {
    id: string;
    title: string;
    evidence: string;
    criterion: string;
    nextAction?: string;
    novel?: boolean;
    useful?: boolean;
  }[];
  frozenBaseline?: Baseline;
  unsubmittedDraft?: string;
  settings?: PracticeConfig;
  practiceFocus?: string;
}
interface PracticeConfig {
  durationSeconds?: number;
  maxRegular: number;
  maxFollowups: number;
  supervisorStyle: string;
  contextPolicy?: string;
}
export interface PracticeRecord {
  schema: number;
  baseline: Baseline;
  session: Session | null;
  archives: Session[];
  manualEvents: Entry[];
  checks: Record<string, boolean>;
  gapOrder: string[];
  draft: string;
  resumeText: string;
  resumeVerified: boolean;
  noDiscovery?: boolean;
  practice?: PracticeConfig;
  backend?: {
    pendingCreate?: Create | null;
    pendingAnswer?: Answer | null;
    catalog?: ProfileSummary[];
    runtime?: { primary_model?: string };
    focus?: string;
  };
}
