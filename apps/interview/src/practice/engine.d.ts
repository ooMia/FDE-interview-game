import type { Session } from "../features/archive/types";
export function createSession(now?: number): Session;
export function remainingSeconds(session: Session, now?: number): number;
export function recordAnswer(session: Session, text: string, now?: number): Session;
export function advanceQuestion(
  session: Session,
  options?: { followup?: boolean; customText?: string; now?: number },
): Session;
export function finishSession(session: Session, now?: number, reason?: string): Session;
export function confirmGap(session: Session, id: string, text: string, now?: number): Session;
export function resolveCandidate(session: Session, id: string, now?: number): Session;
