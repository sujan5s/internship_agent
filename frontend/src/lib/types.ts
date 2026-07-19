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

export const SITES: { key: Site; label: string; help: string }[] = [
  { key: "internshala", label: "Internshala", help: "Email + password" },
  { key: "naukri", label: "Naukri", help: "Email + password (OTP possible)" },
  { key: "unstop", label: "Unstop", help: "Email + password (OTP possible)" },
];
