import { createContext, useContext } from "react";

import type { DraftParts } from "../archive/draftTransfer";

export const DraftContext = createContext<{
  seed: DraftParts;
  save: (part: string, value: unknown, dirty: boolean) => void;
  currentParts: () => DraftParts;
  requestRestore: (parts: DraftParts) => void;
}>({ seed: {}, save: () => {}, currentParts: () => ({}), requestRestore: () => {} });

export function useDrafts() {
  return useContext(DraftContext);
}
