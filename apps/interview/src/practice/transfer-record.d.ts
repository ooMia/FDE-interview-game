import type { PracticeRecord } from "../features/archive/types";
import type { Answer, Create } from "../features/interview/types";
export function exportableState(state: PracticeRecord): PracticeRecord;
export function recoverPendingRequests(
  record: PracticeRecord,
  profileId: string,
): { pendingCreate: Create | null; pendingAnswer: Answer | null };
