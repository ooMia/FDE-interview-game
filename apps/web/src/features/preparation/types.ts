/** Display fields only. Full JobProfile validation belongs to the server. */
export interface ProfileSummary {
  profile_id: string;
  profile_version: string;
  company: string | null;
  title: string | null;
  persona_role: string;
}
export interface ProfileDetail {
  profile_id: string;
  profile_version: string;
  job: { company: string | null; title: string | null };
  source: { url: string | null; accessed_on: string };
  persona: { fictional: true; role: string; objective: string };
  disclaimer: string;
}
