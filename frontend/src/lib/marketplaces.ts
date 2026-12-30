export type ConnectorStatus =
  | "live"
  | "credentials_required"
  | "pending_access"
  | "disabled";

export type DataSourceType =
  | "live_api"
  | "cached"
  | "user_provided"
  | "unavailable";

export type RecommendationDecision =
  | "BUY"
  | "WAIT"
  | "BUY NOW"
  | "WAIT FOR BETTER PRICE"
  | "AVOID"
  | "INSUFFICIENT DATA";

export interface MarketplaceInfo {
  code: string;
  name: string;
  country_code: string;
  currency: string;
  allowed_domains: string[];
  connector_status: ConnectorStatus;
  integration_type: string;
  notes?: string | null;
}

export interface MarketplacesResponse {
  marketplaces: MarketplaceInfo[];
  total: number;
}

export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  environment: string;
  database_connected: boolean;
  database_dialect: string;
  connectors_summary: Record<string, ConnectorStatus>;
  timestamp: string;
}

export interface ProvenanceMetadata {
  data_source: DataSourceType;
  connector_status: ConnectorStatus;
  retrieved_at: string;
  provider_name: string;
  notes?: string | null;
}

export interface NormalizedPrice {
  currency: string;
  selling_price?: string | number | null;
  special_price?: string | number | null;
  mrp?: string | number | null;
  discount_percentage?: number | null;
}

export interface NormalizedProduct {
  marketplace_code: string;
  marketplace_name: string;
  external_product_id?: string | null;
  canonical_url: string;
  affiliate_url?: string | null;
  title?: string | null;
  brand?: string | null;
  description?: string | null;
  category_path?: string | null;
  image_urls: string[];
  key_specs: string[];
  offers: string[];
  price?: NormalizedPrice | null;
  in_stock?: boolean | null;
  cod_available?: boolean | null;
}

/** Backend contract for recommendation & evidence payloads. */
export interface BackendRecommendation {
  decision: RecommendationDecision;
  explanation: string;
  reasons?: string[];
  confidence?: number | null;
  confidence_calibrated?: boolean;
  evidence_coverage?: Array<{
    source: string;
    available: boolean;
    detail?: string;
  }>;
  limitations?: string[];
}

export interface PriceSummary {
  observation_count: number;
  latest_price?: number | string | null;
  min_price?: number | string | null;
  max_price?: number | string | null;
  average_price?: number | string | null;
  currency?: string;
  sufficient_history: boolean;
  note?: string;
}

export interface PriceHistoryPoint {
  observed_at: string;
  price: number | string;
  currency?: string;
  source?: string;
}

export interface ReviewInsightsPayload {
  source_label?: string;
  retrieved_at?: string;
  review_count?: number;
  positive_count?: number;
  neutral_count?: number;
  negative_count?: number;
  sentiment_score?: number | null;
  summary?: string | null;
  pros?: string[];
  cons?: string[];
  recurring_concerns?: string[];
  aspects?: Record<string, string>;
  limitations?: string | null;
}

export interface VideoInsightItem {
  video_id: string;
  title: string;
  channel_title?: string;
  published_at?: string;
  thumbnail_url?: string;
  transcript_source?: string | null;
  key_points?: string[];
}

export interface CuratedVideoReference {
  video_id: string;
  title: string;
  channel: string;
  url: string;
  video_category: string;
  verified_at: string;
}

export interface CuratedProduct {
  id: string;
  brand: string;
  model: string;
  variant: string;
  category: string;
  subcategory: string;
  manufacturer_url: string;
  flipkart_pid?: string | null;
  flipkart_url?: string | null;
  amazon_asin?: string | null;
  amazon_url?: string | null;
  specifications: Record<string, unknown>;
  source_urls: string[];
  image_references: string[];
  alternative_product_ids: string[];
  video_references: CuratedVideoReference[];
  provenance_label: string;
  verification_status: string;
  last_verified_at: string;
}

export interface CuratedCatalogResponse {
  products: CuratedProduct[];
  total: number;
}

export interface ReviewEvidenceQuote {
  review_id: string;
  quote: string;
}

export interface AspectFindingResult {
  aspect_name: string;
  sentiment: string;
  mention_count: number;
  positive_mentions: number;
  negative_mentions: number;
  neutral_mentions: number;
  confidence?: number | null;
  supporting_review_ids: string[];
  evidence_quotes: ReviewEvidenceQuote[];
}

export interface ReviewThemeResult {
  theme_type: string;
  label: string;
  mention_count: number;
  severity?: string | null;
  frequency_ratio?: number | null;
  supporting_review_ids: string[];
  evidence_quotes: ReviewEvidenceQuote[];
}

export interface ProductIntelligenceResponse {
  product_id: string;
  brand: string;
  model: string;
  variant: string;
  category: string;
  data_source_label: string;
  is_simulated: boolean;
  provenance_notes: string;
  total_analyzed_reviews: number;
  evidence_confidence?: number | null;
  confidence_calibrated: boolean;
  confidence_explanation: string;
  complaint_severity: Record<string, string>;
  strengths: string[];
  weaknesses: string[];
  recurring_issues: string[];
  aspect_findings: AspectFindingResult[];
  themes: ReviewThemeResult[];
  review_insights: ReviewInsightsPayload;
  recommendation: BackendRecommendation;
}

export interface AspectScoreItem {
  aspect_name: string;
  score?: number | null;
  weight: number;
  positive_mentions: number;
  negative_mentions: number;
  neutral_mentions: number;
  status: string;
  explanation: string;
}

export interface ProductQualityScoreResponse {
  product_id: string;
  brand: string;
  model: string;
  variant: string;
  category: string;
  subcategory: string;
  overall_quality_score?: number | null;
  scale: string;
  evidence_confidence: number;
  confidence_calibrated: boolean;
  confidence_explanation: string;
  data_source_label: string;
  is_simulated: boolean;
  total_analyzed_reviews: number;
  score_breakdown: {
    weighted_aspect_score?: number | null;
    severity_penalty: number;
    covered_aspects: number;
    total_category_aspects: number;
    formula_summary: string;
  };
  aspect_scores: AspectScoreItem[];
  strengths: string[];
  weaknesses: string[];
  recurring_complaints: string[];
  complaint_severity: Record<string, string>;
  limitations: string[];
}

export interface ComparisonProductSummary {
  product_id: string;
  brand: string;
  model: string;
  variant: string;
  subcategory: string;
  overall_quality_score?: number | null;
  evidence_confidence: number;
  data_source_label: string;
  is_simulated: boolean;
  specifications: Record<string, unknown>;
  strengths: string[];
  weaknesses: string[];
  recurring_complaints: string[];
  complaint_severity: Record<string, string>;
  best_use_case: string;
}

export interface ProductComparisonResponse {
  category: string;
  data_source_label: string;
  is_simulated: boolean;
  products: ComparisonProductSummary[];
  aspect_comparison: Array<{
    aspect_name: string;
    scores_by_product: Record<string, number | null>;
    best_product_id?: string | null;
  }>;
  key_trade_offs: string[];
  best_overall_product_id?: string | null;
  best_overall_reason: string;
  limitations: string[];
}

export interface PreferenceRecommendResponse {
  category: string;
  priority: string;
  decision: string;
  recommended_product_id?: string | null;
  explanation: string;
  weights_used: Record<string, number>;
  ranked_products: Array<{
    product_id: string;
    brand: string;
    model: string;
    variant: string;
    preference_score?: number | null;
    overall_quality_score?: number | null;
    evidence_confidence: number;
    data_source_label: string;
    is_simulated: boolean;
    reasons: string[];
    trade_offs: string[];
  }>;
  limitations: string[];
}

export interface ProductAlternativesResponse {
  product_id: string;
  category: string;
  priority: string;
  data_source_label: string;
  is_simulated: boolean;
  alternatives: Array<{
    product_id: string;
    brand: string;
    model: string;
    variant: string;
    subcategory: string;
    overall_quality_score?: number | null;
    evidence_confidence: number;
    spec_similarity_score: number;
    shared_specs: string[];
    trade_offs: string[];
    recommended_for: string;
  }>;
  limitations: string[];
}

export interface SeedProductDetails {
  id: string;
  category: string;
  brand: string;
  model: string;
  name: string;
  variant?: Record<string, unknown> | string | null;
  description?: string | null;
  description_type?: string | null;
  specifications: Record<string, unknown>;
  editorial: {
    assessment_source_label?: string;
    overview?: string;
    positioning?: string;
    best_for?: string[];
    not_ideal_for?: string[];
    best_use_cases?: string[];
    who_should_buy?: string[];
    who_should_avoid?: string[];
    key_strengths?: string[];
    main_disadvantages?: string[];
    strengths_from_specifications?: string[];
    tradeoffs_from_specifications?: string[];
    performance_assessment?: string;
    build_quality_assessment?: string;
    feature_usability_assessment?: string;
    value_for_money?: string;
    buying_considerations?: string[];
    questions_to_consider?: string[];
    final_recommendation?: string;
    tags?: string[];
    content_origin?: string;
  };
  price_segment_snapshot?: { label?: string; basis?: string; as_of?: string } | string | null;
  availability_of_data?: Record<string, unknown>;
  source_urls: string[];
  source_records: Array<{
    id?: string;
    source_type?: string;
    title?: string;
    url?: string;
    publisher?: string;
    checked_at?: string;
  }>;
  image_info?: {
    url?: string | null;
    image_status?: string;
    usage_rights_status?: string;
    fallback_label?: string;
  };
}

export interface SeedMarketplaceListingDetails {
  id: string;
  product_id: string;
  marketplace: string;
  country: string;
  currency: string;
  product_url?: string | null;
  search_url?: string | null;
  current_price?: number | string | null;
  mrp?: number | string | null;
  discount_percent?: number | null;
  rating?: number | string | null;
  rating_count?: number | null;
  written_review_count?: number | null;
  availability_status?: string | null;
  seller_name?: string | null;
  checked_at?: string | null;
  data_status?: string | null;
  listing_kind?: string | null;
  listing_url_status?: string | null;
  price_status?: string | null;
  rating_status?: string | null;
}

export interface SeedReviewRecord {
  id: string;
  marketplace?: string | null;
  review_rating?: number | string | null;
  review_title?: string | null;
  review_text: string;
  review_date_label?: string | null;
  verified_purchase?: boolean | null;
  sentiment?: string | null;
  is_synthetic: boolean;
  review_record_type?: string | null;
  display_label?: string | null;
  quoted_verbatim: boolean;
  source_url?: string | null;
  topic_tags: string[];
}

export interface SeedPricePointRecord {
  observed_at: string;
  price: number | string;
  currency: string;
  is_synthetic: boolean;
  history_type?: string | null;
  display_label?: string | null;
  warning?: string | null;
}

export interface YouTubeVideoItem {
  video_id: string;
  title: string;
  description: string;
  channel_title: string;
  channel_id?: string | null;
  thumbnail_url?: string | null;
  published_at?: string | null;
  duration?: string | null;
  duration_iso?: string | null;
  view_count?: number | null;
  like_count?: number | null;
  embeddable?: boolean | null;
  video_url: string;
  search_category: string;
  relevance_match: string;
  variant_note?: string | null;
  retrieved_at: string;
}

export interface ProductVideosResponse {
  product_id: string;
  product_name: string;
  category: string;
  source: string;
  status: "success" | "partial" | "no_results" | "missing_api_key" | "quota_exceeded" | "api_unavailable" | string;
  message: string;
  cached: boolean;
  fallback_search_url: string;
  categories: string[];
  videos: Record<string, YouTubeVideoItem[]>;
  total_videos: number;
  last_updated: string;
}

export interface ProductResolveResponse {
  resolved: boolean;
  status_code: string;
  message: string;
  marketplace_code: string;
  marketplace_name: string;
  external_product_id?: string | null;
  normalized_url: string;
  is_stale?: boolean;
  analysis_gated_reason?: string | null;
  resolution_source?: string | null;
  data_mode?: string | null;
  is_live?: boolean;
  listing_status?: string | null;
  product_id?: string | null;
  listing_id?: string | null;
  matched_url?: string | null;
  product?: NormalizedProduct | null;
  provenance: ProvenanceMetadata;
  recommendation?: BackendRecommendation | null;
  price_history?: PriceHistoryPoint[] | null;
  seed_product?: SeedProductDetails | null;
  seed_listing?: SeedMarketplaceListingDetails | null;
  sibling_listings?: SeedMarketplaceListingDetails[] | null;
  sourced_reviews?: SeedReviewRecord[] | null;
  demo_reviews?: SeedReviewRecord[] | null;
  demo_price_history?: SeedPricePointRecord[] | null;
  price_summary?: PriceSummary | null;
  review_insights?: ReviewInsightsPayload | null;
  video_insights?: VideoInsightItem[] | null;
}

export interface ClientURLDetection {
  valid: boolean;
  marketplaceCode?: string;
  marketplaceName?: string;
  hostname?: string;
  reason?: string;
}

const CLIENT_ALLOWLIST: Array<{
  code: string;
  name: string;
  domains: string[];
}> = [
  {
    code: "flipkart",
    name: "Flipkart",
    domains: ["www.flipkart.com", "1.www.flipkart.com", "flipkart.com", "m.flipkart.com", "dl.flipkart.com", "fkrt.it"],
  },
  {
    code: "amazon_in",
    name: "Amazon India",
    domains: ["www.amazon.in", "amazon.in", "m.amazon.in", "amzn.in", "amzn.to"],
  },
  {
    code: "myntra",
    name: "Myntra",
    domains: ["www.myntra.com", "myntra.com", "m.myntra.com"],
  },
  {
    code: "meesho",
    name: "Meesho",
    domains: ["www.meesho.com", "meesho.com", "m.meesho.com"],
  },
  {
    code: "croma",
    name: "Croma",
    domains: ["www.croma.com", "croma.com"],
  },
  {
    code: "reliance_digital",
    name: "Reliance Digital",
    domains: ["www.reliancedigital.in", "reliancedigital.in"],
  },
];

export function detectMarketplaceFromInput(rawUrl: string): ClientURLDetection {
  const trimmed = rawUrl.trim();
  if (!trimmed) {
    return { valid: false };
  }

  if (trimmed.length > 2048) {
    return { valid: false, reason: "URL exceeds the 2048-character maximum limit." };
  }

  if (/[\x00-\x1f\x7f\s]/.test(trimmed)) {
    return { valid: false, reason: "Product URL cannot contain whitespace or control characters." };
  }

  let parsed: URL;
  try {
    parsed = new URL(trimmed);
  } catch {
    return { valid: false, reason: "Enter a complete HTTPS product URL (for example, https://www.flipkart.com/...)." };
  }

  if (parsed.protocol !== "https:") {
    return { valid: false, reason: "Only HTTPS product URLs are accepted." };
  }

  if (parsed.username || parsed.password) {
    return { valid: false, reason: "Embedded credentials in URLs are not permitted." };
  }

  if (parsed.port && parsed.port !== "443") {
    return { valid: false, reason: "Non-standard ports are not permitted." };
  }

  const host = parsed.hostname.toLowerCase().replace(/\.$/, "");
  if (
    host === "localhost" ||
    host.endsWith(".local") ||
    host.endsWith(".internal") ||
    host.endsWith(".localhost") ||
    /^\d{1,3}(?:\.\d{1,3}){3}$/.test(host) ||
    host.includes(":")
  ) {
    return { valid: false, reason: "Localhost, internal, and IP address URLs are not permitted." };
  }
  for (const entry of CLIENT_ALLOWLIST) {
    if (entry.domains.includes(host)) {
      return {
        valid: true,
        marketplaceCode: entry.code,
        marketplaceName: entry.name,
        hostname: host,
      };
    }
  }

  return {
    valid: false,
    hostname: host,
    reason: `"${host}" is not a supported marketplace domain.`,
  };
}
