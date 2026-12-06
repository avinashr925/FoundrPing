export interface ProjectItem {
  name: string;
  description: string;
  tech_stack: string[];
}

export interface UserProfile {
  name: string;
  college: string | null;
  degree: string | null;
  grad_year: number | null;
  skills: string[];
  interests: string[];
  target_roles: string[];
  projects: ProjectItem[];
  past_experience: string[];
  preferred_cities: string[];
  raw_summary: string | null;
  persist_opt_in: boolean;
}

export interface ParsedCVResponse {
  extracted: UserProfile;
  extraction_notes: string[];
  filename: string | null;
}

export interface Startup {
  id: string;
  name: string;
  website: string;
  one_liner: string;
  sector: string;
  stack_tags: string[];
  city: string;
  founded_year: number | null;
  stage: string;
  hiring_url: string | null;
  target_roles: string[];
  fit_rationale: string;
  quality_signals: {
    engineering_led?: boolean;
    traction_signal?: string | null;
    hiring_signal?: string | null;
  };
  source_urls: string[];
  last_verified_at: string | null;
  verified: boolean;
}

export interface EmailCandidate {
  email: string;
  pattern: string;
  confidence: "verified-public" | "pattern+MX-ok" | "unverified" | string;
  reason: string;
}

export interface Founder {
  id: string;
  startup_id: string;
  name: string;
  role: string;
  bio_facts: string[];
  education: string[];
  past_companies: string[];
  public_profile_url: string | null;
  email_status: string;
  email_candidates: EmailCandidate[];
  source_urls: string[];
  verified: boolean;
  startup: Startup;
}

export interface ScoreBreakdown {
  semantic_similarity: number;
  skill_overlap: number;
  warm_path_overlap: number;
  role_fit: number;
  startup_quality: number;
  total_score: number;
  scorer_backend: string;
}

export interface MatchedFounder {
  founder: Founder;
  score_breakdown: ScoreBreakdown;
  why_this_person: string[];
  warm_path_hints: string[];
  common_ground: string[];
}

export interface GeneratedEmail {
  id: string;
  founder_id: string;
  founder_name: string;
  startup_name: string;
  subject: string;
  body: string;
  tone: "friendly" | "formal" | "concise";
  facts_used: string[];
  validation_passed: boolean;
  validation_warnings: string[];
  word_count: number;
  generator_mode: string;
  status: "Drafted" | "Test-sent" | "Marked as sent";
  best_email_candidate: EmailCandidate | null;
}

export interface OutreachItem {
  id: string;
  founder_id: string;
  founder_name: string;
  startup_name: string;
  email_subject: string | null;
  email_body: string | null;
  status: "Drafted" | "Sent" | "Replied" | "Follow-up due" | "Closed";
  notes: string;
  last_contacted_date: string | null;
  next_followup_date: string | null;
  match_score: number | null;
  followup_suggested: boolean;
  suggested_followup_template: string | null;
}

export interface HealthInfo {
  status: string;
  startups_total: number;
  startups_verified: number;
  founders_total: number;
  founders_verified: number;
  smtp_test_send_enabled: boolean;
  real_founder_send_enabled: boolean;
  ollama_enabled: boolean;
  storage_note: string;
}

export interface EmailFinderReport {
  founder_name: string;
  website: string;
  domain: string;
  public_emails_found: string[];
  mx_records: string[];
  mx_provider: string;
  mx_ok: boolean;
  catch_all_status: string;
  smtp_probe_note: string;
  candidates: Array<{
    email: string;
    pattern: string;
    prior_likelihood: number;
    syntax_ok: boolean;
    is_role_or_disposable: boolean;
    mx_ok: boolean;
    confidence: string;
    reason: string;
  }>;
  best_confidence: string;
}
