import { createContext, useContext } from "react";
export const DraftContext = createContext<{
  seed: Record<string, unknown>;
  save: (part: string, value: unknown, dirty: boolean) => void;
}>({ seed: {}, save: () => {} });
export function useDrafts() {
  return useContext(DraftContext);
}
