import { request } from "../../api/client";
import type { ProfileDetail, ProfileSummary } from "./types";

export const profileApi = {
  list: (): Promise<ProfileSummary[]> => request("/profiles"),
  detail: (profileId: string): Promise<ProfileDetail> =>
    request(`/profiles/${encodeURIComponent(profileId)}`),
};
