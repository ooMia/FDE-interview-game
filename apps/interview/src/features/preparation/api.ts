import type { ProfileDetail, ProfileSummary } from "./types";

import { request } from "../../api/client";

export const profileApi = {
  list: (): Promise<ProfileSummary[]> => request("/profiles"),
  detail: (profileId: string): Promise<ProfileDetail> =>
    request(`/profiles/${encodeURIComponent(profileId)}`)
};
