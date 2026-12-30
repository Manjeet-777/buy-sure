import type {
  BackendRecommendation,
  CuratedCatalogResponse,
  CuratedProduct,
  HealthResponse,
  MarketplacesResponse,
  PreferenceRecommendResponse,
  ProductAlternativesResponse,
  ProductComparisonResponse,
  ProductIntelligenceResponse,
  ProductQualityScoreResponse,
  ProductResolveResponse,
  ProductVideosResponse,
  ReviewInsightsPayload,
} from "./marketplaces";

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL?.replace(/\/$/, "") ||
  "http://localhost:8000";

const DEFAULT_TIMEOUT_MS = 10_000;

export class ApiRequestError extends Error {
  status: number;
  code?: string;

  constructor(message: string, status: number, code?: string) {
    super(message);
    this.name = "ApiRequestError";
    this.status = status;
    this.code = code;
  }
}

async function fetchWithTimeout(
  input: string,
  init: RequestInit & { timeoutMs?: number } = {}
): Promise<Response> {
  const { timeoutMs = DEFAULT_TIMEOUT_MS, signal: externalSignal, ...rest } = init;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort("timeout"), timeoutMs);

  const onExternalAbort = () => controller.abort(externalSignal?.reason);
  if (externalSignal) {
    if (externalSignal.aborted) {
      controller.abort(externalSignal.reason);
    } else {
      externalSignal.addEventListener("abort", onExternalAbort, { once: true });
    }
  }

  try {
    return await fetch(input, { ...rest, signal: controller.signal });
  } catch (err) {
    if (controller.signal.aborted && controller.signal.reason === "timeout") {
      throw new ApiRequestError(
        "The BuySure backend took too long to respond. Please retry.",
        408,
        "request_timeout"
      );
    }
    throw err;
  } finally {
    clearTimeout(timer);
    externalSignal?.removeEventListener("abort", onExternalAbort);
  }
}

async function parseErrorAndThrow(res: Response, fallbackMessage: string): Promise<never> {
  let detailMessage = fallbackMessage;
  let detailCode: string | undefined;
  try {
    const errBody = await res.json();
    if (Array.isArray(errBody?.detail) && errBody.detail.length > 0) {
      detailMessage = errBody.detail[0]?.msg || detailMessage;
      detailCode = errBody.detail[0]?.type || "validation_error";
    } else if (errBody?.detail && typeof errBody.detail === "object") {
      detailMessage = errBody.detail.message || detailMessage;
      detailCode = errBody.detail.code;
    } else if (typeof errBody?.detail === "string") {
      detailMessage = errBody.detail;
    }
  } catch {
    // keep fallback error message
  }
  throw new ApiRequestError(detailMessage, res.status, detailCode);
}

export async function fetchHealth(signal?: AbortSignal): Promise<HealthResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/health`, {
    method: "GET",
    cache: "no-store",
    signal,
  });
  if (!res.ok) {
    throw new ApiRequestError("Backend health check failed.", res.status);
  }
  return res.json();
}

export async function fetchMarketplaces(
  signal?: AbortSignal
): Promise<MarketplacesResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/marketplaces`, {
    method: "GET",
    cache: "no-store",
    signal,
  });
  if (!res.ok) {
    throw new ApiRequestError("Unable to load supported marketplaces.", res.status);
  }
  return res.json();
}

const inFlightResolutions = new Map<string, Promise<ProductResolveResponse>>();

export async function resolveProductUrl(
  url: string,
  signal?: AbortSignal
): Promise<ProductResolveResponse> {
  const normalizedKey = url.trim();
  if (!signal && inFlightResolutions.has(normalizedKey)) {
    return inFlightResolutions.get(normalizedKey)!;
  }

  const requestPromise = (async () => {
    const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/products/resolve`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url: normalizedKey }),
      signal,
    });

    if (!res.ok) {
      await parseErrorAndThrow(res, "Product URL validation failed.");
    }

    return res.json();
  })();

  if (!signal) {
    inFlightResolutions.set(normalizedKey, requestPromise);
    try {
      return await requestPromise;
    } finally {
      inFlightResolutions.delete(normalizedKey);
    }
  }

  return requestPromise;
}

export interface AnalyzeReviewsInput {
  raw_text: string;
  marketplace_code?: string;
  external_product_id?: string | null;
  source_label?: string;
  latest_price?: string | number | null;
  min_observed_price?: string | number | null;
  max_observed_price?: string | number | null;
  in_stock?: boolean | null;
}

export async function analyzeUserReviews(
  payload: AnalyzeReviewsInput,
  signal?: AbortSignal
): Promise<{ review_insights: ReviewInsightsPayload; recommendation: BackendRecommendation }> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/products/analyze-reviews`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });

  if (!res.ok) {
    await parseErrorAndThrow(res, "Unable to analyze submitted reviews.");
  }

  return res.json();
}

export async function fetchCuratedCatalog(
  category?: string,
  signal?: AbortSignal
): Promise<CuratedCatalogResponse> {
  const qs = category ? `?category=${encodeURIComponent(category)}` : "";
  const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/catalog${qs}`, {
    method: "GET",
    cache: "no-store",
    signal,
  });
  if (!res.ok) await parseErrorAndThrow(res, "Unable to load curated catalogue.");
  return res.json();
}

export async function fetchCuratedProduct(
  productId: string,
  signal?: AbortSignal
): Promise<CuratedProduct> {
  const res = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1/catalog/${encodeURIComponent(productId)}`,
    { method: "GET", cache: "no-store", signal }
  );
  if (!res.ok) await parseErrorAndThrow(res, "Unable to load product details.");
  return res.json();
}

export async function fetchCuratedIntelligence(
  productId: string,
  signal?: AbortSignal
): Promise<ProductIntelligenceResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1/catalog/${encodeURIComponent(productId)}/intelligence`,
    { method: "GET", cache: "no-store", signal }
  );
  if (!res.ok) await parseErrorAndThrow(res, "Unable to load product review intelligence.");
  return res.json();
}

export async function fetchCuratedScore(
  productId: string,
  priority = "overall",
  signal?: AbortSignal
): Promise<ProductQualityScoreResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1/catalog/${encodeURIComponent(productId)}/score?priority=${encodeURIComponent(priority)}`,
    { method: "GET", cache: "no-store", signal }
  );
  if (!res.ok) await parseErrorAndThrow(res, "Unable to load product quality score.");
  return res.json();
}

export async function fetchProductAlternatives(
  productId: string,
  priority = "overall",
  signal?: AbortSignal
): Promise<ProductAlternativesResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1/catalog/${encodeURIComponent(productId)}/alternatives?priority=${encodeURIComponent(priority)}`,
    { method: "GET", cache: "no-store", signal }
  );
  if (!res.ok) await parseErrorAndThrow(res, "Unable to load similar product alternatives.");
  return res.json();
}

export async function compareProducts(
  productIds: string[],
  customWeights?: Record<string, number>,
  signal?: AbortSignal
): Promise<ProductComparisonResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/products/compare`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ product_ids: productIds, custom_weights: customWeights }),
    signal,
  });
  if (!res.ok) await parseErrorAndThrow(res, "Unable to compare selected products.");
  return res.json();
}

export async function recommendProducts(
  payload: {
    category: string;
    priority: string;
    custom_weights?: Record<string, number>;
    min_confidence?: number;
  },
  signal?: AbortSignal
): Promise<PreferenceRecommendResponse> {
  const res = await fetchWithTimeout(`${API_BASE_URL}/api/v1/products/recommend`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
    signal,
  });
  if (!res.ok) await parseErrorAndThrow(res, "Unable to compute preference recommendation.");
  return res.json();
}

export async function fetchProductVideos(
  productId: string,
  signal?: AbortSignal
): Promise<ProductVideosResponse> {
  const res = await fetchWithTimeout(
    `${API_BASE_URL}/api/v1/products/${encodeURIComponent(productId)}/videos`,
    {
      method: "GET",
      cache: "no-store",
      signal,
    }
  );
  if (!res.ok) {
    await parseErrorAndThrow(res, "Unable to load YouTube product videos.");
  }
  return res.json();
}
