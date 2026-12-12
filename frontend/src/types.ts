export type UserRole = "admin" | "recruiter" | "job_seeker";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: UserRole;
  is_active: boolean;
  created_at: string;
}

export interface ExtractedSkill {
  id: number;
  skill_name: string;
  canonical_name: string;
  category: string;
  proficiency?: string | null;
  source: string;
  is_verified: boolean;
  confidence: number;
}

export interface Education {
  id: number;
  institution: string;
  degree?: string | null;
  field_of_study?: string | null;
  start_year?: string | null;
  end_year?: string | null;
  gpa?: string | null;
  is_current: boolean;
}

export interface WorkExperience {
  id: number;
  job_title: string;
  company_name: string;
  location?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  is_current: boolean;
  duration_months?: number | null;
  description?: string | null;
}

export interface ProjectItem {
  id: number;
  title: string;
  description?: string | null;
  technologies_json: string[];
  url?: string | null;
}

export interface CertificationItem {
  id: number;
  name: string;
  issuer?: string | null;
  issue_date?: string | null;
  expiry_date?: string | null;
  credential_url?: string | null;
}

export interface ResumeItem {
  id: number;
  candidate_id: number;
  original_filename: string;
  file_type: string;
  file_size_bytes: number;
  extraction_method?: string | null;
  parse_status: string;
  parse_error?: string | null;
  is_primary: boolean;
  sections_json: Record<string, string>;
  regex_entities_json: Record<string, any>;
  nlp_entities_json: Record<string, any>;
  raw_text?: string | null;
  created_at: string;
}

export interface CandidateSummary {
  id: number;
  user_id?: number | null;
  full_name: string;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  preferred_work_mode: string;
  headline?: string | null;
  total_experience_years?: number | null;
  hiring_stage: string;
  skills: ExtractedSkill[];
  education: Education[];
  created_at: string;
  updated_at: string;
}

export interface CandidateDetail extends CandidateSummary {
  linkedin_url?: string | null;
  github_url?: string | null;
  portfolio_url?: string | null;
  summary?: string | null;
  experience_evidence?: string | null;
  recruiter_notes?: string | null;
  achievements_json: string[];
  uncertain_fields_json: string[];
  work_experience: WorkExperience[];
  projects: ProjectItem[];
  certifications: CertificationItem[];
  resumes: ResumeItem[];
}

export interface JobDescription {
  id: number;
  recruiter_id: number;
  title: string;
  company_name: string;
  description: string;
  required_skills_json: string[];
  preferred_skills_json: string[];
  min_experience_years: number;
  education_requirement?: string | null;
  location?: string | null;
  work_mode: "remote" | "hybrid" | "onsite";
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency: string;
  weights_json: Record<string, number>;
  status: string;
  created_at: string;
  updated_at: string;
}

export interface JobListing {
  id: number;
  source_id: number;
  external_id?: string | null;
  title: string;
  company: string;
  description: string;
  required_skills_json: string[];
  preferred_skills_json: string[];
  min_experience_years?: number | null;
  experience_text?: string | null;
  education_requirement?: string | null;
  location: string;
  work_mode: string;
  salary_min?: number | null;
  salary_max?: number | null;
  salary_currency?: string | null;
  salary_text?: string | null;
  employment_type: string;
  posted_at?: string | null;
  expires_at?: string | null;
  application_url: string;
  source_name: string;
  is_sample: boolean;
  is_expired: boolean;
  last_verified_at: string;
}

export interface JobRecommendation {
  job: JobListing;
  overall_score: number;
  required_skill_score: number;
  preferred_skill_score: number;
  semantic_score: number;
  experience_score: number;
  education_score: number;
  location_score: number;
  category: string;
  matched_skills: string[];
  missing_skills: string[];
  preferred_matched: string[];
  explanation: string;
  is_saved: boolean;
  is_applied: boolean;
  is_hidden: boolean;
}

export interface MatchBreakdown {
  candidate_id: number;
  candidate_name?: string | null;
  candidate_headline?: string | null;
  candidate_experience_years?: number | null;
  candidate_stage?: string | null;
  job_description_id?: number | null;
  job_listing_id?: number | null;
  overall_score: number;
  required_skill_score: number;
  preferred_skill_score: number;
  semantic_score: number;
  experience_score: number;
  education_score: number;
  location_score: number;
  category: string;
  matched_skills: string[];
  missing_skills: string[];
  preferred_matched: string[];
  explanation: string;
  weights_used: Record<string, number>;
  notice: string;
}

export interface JobApplication {
  id: number;
  user_id: number;
  candidate_id: number;
  job_listing_id?: number | null;
  job_title: string;
  company: string;
  application_url?: string | null;
  status: string;
  applied_at?: string | null;
  notes?: string | null;
  timeline_json: Array<{ status: string; timestamp: string; note: string }>;
  created_at: string;
  updated_at: string;
}

export interface NotificationItem {
  id: number;
  user_id: number;
  title: string;
  message: string;
  notification_type: string;
  job_listing_id?: number | null;
  match_score?: number | null;
  application_url?: string | null;
  is_read: boolean;
  email_sent: boolean;
  email_status?: string | null;
  created_at: string;
}

export interface NotificationPreference {
  alerts_enabled: boolean;
  email_enabled: boolean;
  frequency: "daily" | "weekly";
  min_match_score: number;
  reminders_enabled: boolean;
  unsubscribe_token: string;
  last_digest_sent_at?: string | null;
}

export interface SkillDictionaryItem {
  id: number;
  canonical_name: string;
  category: string;
  synonyms_json: string[];
  description?: string | null;
  is_active: boolean;
}

export interface AutomationRun {
  id: number;
  job_name: string;
  status: string;
  started_at: string;
  finished_at?: string | null;
  items_processed: number;
  items_created: number;
  details_json: Record<string, any>;
  error_message?: string | null;
}

export interface JobSourceItem {
  id: number;
  name: string;
  provider_type: string;
  base_url?: string | null;
  is_enabled: boolean;
  is_demo: boolean;
  config_json: Record<string, any>;
  last_synced_at?: string | null;
  last_status?: string | null;
}
