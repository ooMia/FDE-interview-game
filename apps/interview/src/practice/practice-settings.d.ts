export type PracticeFocusId = "balanced" | "verification" | "ownership";
export interface PracticeFocus {
  id: PracticeFocusId;
  label: string;
  description: string;
  instruction: string;
}
export const practiceFocuses: PracticeFocus[];
export function practiceFocus(id: string): PracticeFocus;
export function interviewInstructions(id: string): string;
export function focusFromPrompt(prompt: string): PracticeFocusId | null;
