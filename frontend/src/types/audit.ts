import type { Platform, ContentType, Industry, Grade } from "./common";

export interface ScoreBreakdown {
  title: number;
  body: number;
  searchLayout: number;
  geoStructure: number;
  safety: number;
}

export interface AuditRequest {
  title: string;
  body: string;
  platform: Platform;
  content_type: ContentType;
  industry?: Industry;
  keywords: string[];
  geo_keywords?: string[];
}

export interface RuleResult {
  rule_id: string;
  passed: boolean;
  score: number;
  message: string;
  details: Record<string, unknown>;
  suggestions: string[];
}

export interface AuditResponse {
  id: string;
  passed: boolean;
  total_score: number;
  dso_score: number;
  seo_score: number;
  geo_score: number;
  grade: Grade;
  results: RuleResult[];
  errors: RuleResult[];
  warnings: RuleResult[];
  suggestions: string[];
  created_at: string;
}

export interface RewriteRequest {
  title: string;
  body: string;
  platform: Platform;
  content_type: ContentType;
  industry?: Industry;
  keywords: string[];
  focus_issues?: string[];
  preserve_style?: boolean;
}

export interface RewriteResponse {
  id: string;
  original_title: string;
  rewritten_title: string;
  original_body: string;
  rewritten_body: string;
  changes: Array<string | { field?: string; before?: string; after?: string; reason?: string }>;
  total_score: number;
  dso_score: number;
  seo_score: number;
  geo_score: number;
  grade: string;
  passed: boolean;
  ai_detection_score?: number | null;
  created_at: string;
}

export interface KeywordSuggestRequest {
  topic: string;
  platform: Platform;
  industry?: Industry;
  existing_keywords?: string[];
  count?: number;
}

export interface KeywordSuggestResponse {
  keywords: string[];
  hot_keywords: string[];
  long_tail_keywords: string[];
  geo_keywords: string[];
}

export interface AuditRecord {
  id: string;
  title: string;
  body: string;
  platform: Platform;
  content_type: ContentType;
  industry?: Industry;
  keywords: string[];
  total_score: number;
  grade: Grade;
  passed: boolean;
  created_at: string;
}

export interface AuditListResponse {
  items: AuditRecord[];
  total: number;
  page: number;
  page_size: number;
  pages: number;
}

export interface StatsOverview {
  total_audits: number;
  total_rewrites: number;
  avg_score: number;
  pass_rate: number;
  grade_distribution: Record<string, number>;
  platform_distribution: Record<string, number>;
}
