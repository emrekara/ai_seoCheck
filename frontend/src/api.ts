const API_BASE = "/api";

export async function startSiteAnalysis(url: string): Promise<{ job_id: number; status: string }> {
  const res = await fetch(`${API_BASE}/analyze/site`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getSiteAnalysis(jobId: number): Promise<SiteJobResponse> {
  const res = await fetch(`${API_BASE}/analyze/site/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function startKeywordsAnalysis(siteUrl: string, keywords: string[]): Promise<{ keyword_job_id: number; status: string }> {
  const res = await fetch(`${API_BASE}/analyze/keywords`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ site_url: siteUrl, keywords }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export async function getKeywordsAnalysis(jobId: number): Promise<KeywordJobResponse> {
  const res = await fetch(`${API_BASE}/analyze/keywords/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE A — Site crawl */
export interface CrawlSiteRequest {
  site_url: string;
  max_pages?: number;
  max_depth?: number;
  respect_robots?: boolean;
}

export async function startCrawl(params: CrawlSiteRequest): Promise<{ job_id: number; status: string }> {
  const res = await fetch(`${API_BASE}/crawl/site`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      site_url: params.site_url,
      max_pages: params.max_pages ?? 2000,
      max_depth: params.max_depth ?? 5,
      respect_robots: params.respect_robots ?? true,
    }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export interface CrawlPageItem {
  url: string;
  final_url: string | null;
  status_code: number | null;
  response_time_ms: number | null;
  content_type: string | null;
  depth: number;
  redirect_chain: string[];
  in_link_count: number;
  out_link_count: number;
  from_sitemap: boolean;
  is_broken: boolean;
  has_redirect_loop: boolean;
}

export interface CrawlJobResponse {
  job_id: number;
  site_url: string;
  status: string;
  error_message: string | null;
  progress_current: number;
  progress_total: number;
  result: {
    pages: CrawlPageItem[];
    redirect_chains: string[][];
    broken_links: string[];
    orphan_urls: string[];
    summary: { total_crawled: number; total_broken: number; total_orphans: number };
  } | null;
  created_at: string | null;
  updated_at: string | null;
}

export async function getCrawlResult(jobId: number): Promise<CrawlJobResponse> {
  const res = await fetch(`${API_BASE}/crawl/site/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE B — Indexability */
export async function startIndexability(crawlJobId: number): Promise<{ job_id: number; status: string }> {
  const res = await fetch(`${API_BASE}/indexability/analyze`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ crawl_job_id: crawlJobId }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export interface IndexabilityIssue {
  url: string;
  issue_type: string;
  severity: string;
  detail: string | null;
  canonical_target: string | null;
  is_duplicate: boolean;
}

export interface IndexabilityJobResponse {
  job_id: number;
  crawl_job_id: number;
  status: string;
  error_message: string | null;
  issues: IndexabilityIssue[];
  issues_count: number;
  created_at: string | null;
  updated_at: string | null;
}

export async function getIndexabilityResult(jobId: number): Promise<IndexabilityJobResponse> {
  const res = await fetch(`${API_BASE}/indexability/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE C — Technical SEO */
export async function startTechnicalSeo(crawlJobId: number): Promise<{ job_id: number; status: string }> {
  const res = await fetch(`${API_BASE}/technical-seo/run`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ crawl_job_id: crawlJobId }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export interface TechnicalSeoPage {
  url: string;
  score: number;
  issues: Array<{ type: string; severity: string; detail: string }>;
}

export interface TechnicalSeoJobResponse {
  job_id: number;
  crawl_job_id: number;
  status: string;
  error_message: string | null;
  average_score: number;
  pages: TechnicalSeoPage[];
  created_at: string | null;
}

export async function getTechnicalSeoResult(jobId: number): Promise<TechnicalSeoJobResponse> {
  const res = await fetch(`${API_BASE}/technical-seo/${jobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE D — Site structure */
export interface StructureReport {
  total_pages: number;
  orphan_count: number;
  orphan_urls: string[];
  weak_pages_count: number;
  weak_pages: Array<{ url: string | null; in_links: number; out_links: number }>;
  hub_pages_count: number;
  hub_pages: Array<{ url: string | null; in_links: number }>;
  depth_distribution: Array<{ depth: number; count: number }>;
  recommendations: string[];
}

export async function getStructureReport(crawlJobId: number): Promise<{ crawl_job_id: number; report: StructureReport }> {
  const res = await fetch(`${API_BASE}/structure/${crawlJobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE E — Change tracking */
export interface SnapshotItem {
  id: number;
  url: string;
  title: string | null;
  meta_description: string | null;
  word_count: number | null;
  captured_at: string | null;
}

export interface ChangesResponse {
  url: string;
  latest: SnapshotItem & { h1?: string; canonical?: string; noindex?: boolean; status_code?: number; internal_links_count?: number };
  snapshots: SnapshotItem[];
  changes: Array<{ field: string; old_value: unknown; new_value: unknown; summary: string }>;
}

export async function getChanges(url: string): Promise<ChangesResponse> {
  const res = await fetch(`${API_BASE}/changes/${encodeURIComponent(url)}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

/** MODULE F — Template grouping */
export interface TemplateGroup {
  pattern: string;
  name: string;
  page_count: number;
  avg_score: number | null;
  common_issues: string[];
  urls: string[];
}

export async function getTemplateGroups(crawlJobId: number): Promise<{ crawl_job_id: number; groups: TemplateGroup[] }> {
  const res = await fetch(`${API_BASE}/templates/${crawlJobId}`);
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}

export interface SiteJobResponse {
  job_id: number;
  site_url: string;
  status: string;
  result: SiteAnalysisResult | null;
  error_message: string | null;
  created_at: string | null;
  updated_at: string | null;
}

export interface SiteAnalysisResult {
  single_page_mode?: boolean;
  summary?: { score?: number; issues_count?: number; pages_with_issues_count?: number };
  robots?: { status?: number; has_sitemap?: boolean } | null;
  sitemap?: { url_count?: number } | null;
  pages?: Array<{ url: string; path?: string; title?: string; status_code?: number }>;
  pages_with_issues?: Array<{
    url: string;
    path: string;
    title: string | null;
    meta_description: string | null;
    word_count?: number;
    issues: string[];
    recommendations: string[];
  }>;
  issues?: string[];
  recommendations?: string[];
}

export interface KeywordJobResponse {
  job_id: number;
  site_url: string;
  keywords: string[];
  status: string;
  result: KeywordAnalysisResult | null;
  error_message: string | null;
  created_at: string | null;
  updated_at: string | null;
}

/** Kural tabanlı "Bu sayfa bu kelimede nasıl yükselir?" stratejisi (opsiyonel). */
export interface PageStrategy {
  why_google_selected_this_page?: string;
  content_optimization?: string[];
  keyword_placement?: string[];
  internal_link_plan?: string[];
  content_gap_analysis?: string[];
  quick_wins?: string[];
}

/** Google Selection Score: kural tabanlı "Google bu sayfayı neden seçer?" skoru. */
export interface GoogleSelectionScore {
  selection_score: number;
  intent_match_score: number;
  keyword_relevance_score: number;
  content_depth_score: number;
  structure_quality_score: number;
  internal_authority_score: number;
  summary: string;
  strengths: string[];
  weaknesses: string[];
}

export interface KeywordAnalysisResult {
  by_keyword?: Record<string, {
    positions: number[];
    in_top_100: boolean;
    matches?: Array<{ position: number; url: string; path?: string; title?: string; snippet?: string }>;
    ranking_page_summary?: { url: string; path: string; title?: string; snippet?: string; position: number; is_homepage: boolean };
    done: string[];
    todo: string[];
    competitors_preview?: Array<{ position: number; domain: string; title?: string }>;
    page_strategy?: PageStrategy;
    google_selection?: GoogleSelectionScore;
  }>;
}

/** URL – anahtar kelime eşleşmesi (sayfa kelime analizi) */
export interface PageKeywordCheckSummary {
  total_keywords: number;
  found_count: number;
  missing_count: number;
  by_placement?: { in_title: number; in_meta: number; in_h1: number; in_headings: number; in_body: number };
}

/** Kelimenin geçtiği bölümün anlamlılık değerlendirmesi (kural + semantic). */
export interface PageKeywordMeaningful {
  reason: string;
  /** Kural tabanlı level (mevcut mantık). */
  rule_level?: "yüksek" | "orta" | "düşük";
  /** Semantic benzerlik seviyesi. */
  semantic_level?: "high" | "medium" | "low";
  /** Birleşik sonuç (0.7 semantic + 0.3 kural). */
  final_level?: "yüksek" | "orta" | "düşük";
  /** Geriye uyum: eski API'de sadece level/reason vardı. */
  level?: "yüksek" | "orta" | "düşük";
  rule_score?: number;
  semantic_score?: number;
  final_score?: number;
}

/** Kelimenin bir alandaki bağlamı: snippet + anlamlılık. */
export interface PageKeywordContext {
  snippet: string;
  meaningful: PageKeywordMeaningful;
}

export interface PageKeywordPerKeyword {
  keyword: string;
  in_title: boolean;
  in_meta: boolean;
  in_h1: boolean;
  in_headings: boolean;
  in_body: boolean;
  status: "tam" | "kısmi" | "yok";
  /** Kelimenin geçtiği alanlara göre bağlam ve anlamlılık (sadece geçtiği alanlar dolu). */
  contexts?: Partial<Record<"title" | "meta" | "h1" | "headings" | "body", PageKeywordContext>>;
}

export interface PageKeywordRecommendation {
  type: string;
  keywords: string[];
  message: string;
}

export interface PageKeywordCheckResult {
  url: string;
  summary: PageKeywordCheckSummary;
  per_keyword: PageKeywordPerKeyword[];
  recommendations: PageKeywordRecommendation[];
}

export async function checkPageKeywords(url: string, keywords: string[]): Promise<PageKeywordCheckResult> {
  const res = await fetch(`${API_BASE}/page-keyword-check`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url, keywords }),
  });
  if (!res.ok) throw new Error(await res.text());
  return res.json();
}
