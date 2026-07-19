export type InternshipType = "remote" | "in-office" | "any";
export type Availability = "full-time" | "part-time";

export type Profile = {
  id?: number | null;
  full_name: string | null;
  phone: string | null;
  city: string | null;
  current_education: string | null;
  college: string | null;
  degree: string | null;
  branch: string | null;
  graduation_year: number | null;
  skills: string[];
  preferred_domains: string[];
  internship_type: InternshipType | null;
  preferred_locations: string[];
  expected_stipend_min: number | null;
  availability: Availability | null;
  start_date: string | null;
  duration_months: number | null;
  portfolio_url: string | null;
  github_url: string | null;
  linkedin_url: string | null;
  cover_letter_base: string | null;
  extra_answers: Record<string, string>;
};

export type Resume = {
  id: number;
  original_filename: string;
  parsed_text: string | null;
  parsed_at: string | null;
};

export type Site = "internshala" | "naukri" | "unstop";

export type Credential = {
  site: Site;
  username: string;
  is_valid: boolean;
  last_login_at: string | null;
  password_masked: string;
};

export type Settings = {
  max_applications_per_run: number;
  max_results_per_site: number;
  headless: boolean;
  dry_run: boolean;
};

export type RunStatus =
  | "queued"
  | "logging_in"
  | "searching"
  | "reviewing"
  | "applying"
  | "waiting_user"
  | "completed"
  | "failed"
  | "cancelled";

export type RunStats = {
  found: number;
  applied: number;
  failed: number;
  skipped: number;
};

export type EventLevel = "info" | "warn" | "error" | "action_required";

export type RunEvent = {
  id: number;
  ts: string;
  level: EventLevel;
  site: string | null;
  message: string;
};

export type Run = {
  id: number;
  status: RunStatus;
  stats: RunStats | null;
  error: string | null;
  started_at: string | null;
  finished_at: string | null;
  created_at: string;
};

export type RunDetail = Run & { events: RunEvent[] };

export type Internship = {
  id: number;
  run_id: number | null;
  site: Site;
  external_id: string;
  title: string | null;
  company: string | null;
  url: string | null;
  location: string | null;
  stipend: string | null;
  duration: string | null;
  apply_by: string | null;
  status: string;
  skip_reason: string | null;
  created_at: string;
};

export const TERMINAL_STATUSES: RunStatus[] = ["completed", "failed", "cancelled"];

export function isActive(status: RunStatus | undefined): boolean {
  return status !== undefined && !TERMINAL_STATUSES.includes(status);
}

export const SITES: { key: Site; label: string; help: string }[] = [
  { key: "internshala", label: "Internshala", help: "Email + password" },
  { key: "naukri", label: "Naukri", help: "Email + password (OTP possible)" },
  { key: "unstop", label: "Unstop", help: "Email + password (OTP possible)" },
];
