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

/** Future backend contract for Milestone 2+ recommendation & evidence payloads. */
export interface BackendRecommendation {
  decision: RecommendationDecision;
  explanation: string;
  confidence?: number | null;
  confidence_calibrated?: boolean;
  evidence_coverage?: Array<{
    source: string;
    available: boolean;
    detail?: string;
  }>;
  limitations?: string[];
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
  summary?: string | null;
  pros?: string[];
  cons?: string[];
  recurring_concerns?: string[];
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

export interface ProductResolveResponse {
  resolved: boolean;
  status_code: string;
  message: string;
  marketplace_code: string;
  marketplace_name: string;
  external_product_id?: string | null;
  normalized_url: string;
  product?: NormalizedProduct | null;
  provenance: ProvenanceMetadata;
  recommendation?: BackendRecommendation | null;
  price_history?: PriceHistoryPoint[] | null;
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
    domains: ["www.flipkart.com", "flipkart.com", "m.flipkart.com", "dl.flipkart.com"],
  },
  {
    code: "amazon_in",
    name: "Amazon India",
    domains: ["www.amazon.in", "amazon.in", "m.amazon.in"],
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
