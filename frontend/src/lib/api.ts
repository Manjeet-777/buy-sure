import type {
  HealthResponse,
  MarketplacesResponse,
  ProductResolveResponse,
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
      let detailMessage = "Product URL validation failed.";
      let detailCode: string | undefined;
      try {
        const errBody = await res.json();
        if (Array.isArray(errBody?.detail) && errBody.detail.length > 0) {
          const first = errBody.detail[0];
          detailMessage = first?.msg || detailMessage;
          detailCode = first?.type || "validation_error";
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
