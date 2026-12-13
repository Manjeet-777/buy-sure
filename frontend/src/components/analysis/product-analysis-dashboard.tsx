"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft } from "lucide-react";
import { ApiRequestError, resolveProductUrl } from "@/lib/api";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { formatUtcTimestamp } from "@/lib/utils";
import { EmptyState } from "@/components/analysis/empty-state";
import { ErrorState } from "@/components/analysis/error-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";
import { PriceHistorySection } from "@/components/analysis/price-history-section";
import { ProductOverview } from "@/components/analysis/product-overview";
import { RecommendationCard } from "@/components/analysis/recommendation-card";
import { ReviewInsights } from "@/components/analysis/review-insights";
import { VideoInsights } from "@/components/analysis/video-insights";
import { ProductUrlInput } from "@/components/product-url-input";

export function ProductAnalysisView({
  result,
}: {
  result: ProductResolveResponse;
}) {
  const product = result.product;
  const hasSpecs =
    Boolean(product?.description) ||
    (product?.key_specs?.length ?? 0) > 0 ||
    (product?.offers?.length ?? 0) > 0;

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-[1.45fr_1fr] lg:items-stretch">
        <ProductOverview result={result} />
        <RecommendationCard result={result} />
      </div>

      <div className="grid gap-6 md:grid-cols-2">
        <PriceHistorySection result={result} />

        <EvidenceSection
          title="Product specifications"
          subtitle="Structured catalog details returned by the marketplace connector"
          sourceLabel={
            hasSpecs ? result.provenance.provider_name : "No spec source"
          }
          retrievedAt={formatUtcTimestamp(result.provenance.retrieved_at)}
        >
          {hasSpecs ? (
            <div className="space-y-4">
              {product?.description && (
                <p className="text-sm leading-relaxed text-[#68736E]">
                  {product.description}
                </p>
              )}

              {product?.key_specs && product.key_specs.length > 0 && (
                <div>
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                    Specifications
                  </p>
                  <ul className="grid gap-1.5 text-sm text-[#17231F]">
                    {product.key_specs.map((spec) => (
                      <li key={spec} className="flex items-start gap-2">
                        <span
                          aria-hidden="true"
                          className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#25845C]"
                        />
                        <span>{spec}</span>
                      </li>
                    ))}
                  </ul>
                </div>
              )}

              {product?.offers && product.offers.length > 0 && (
                <div>
                  <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                    Marketplace offers
                  </p>
                  <ul className="space-y-1 text-sm text-[#68736E]">
                    {product.offers.map((offer) => (
                      <li key={offer}>• {offer}</li>
                    ))}
                  </ul>
                </div>
              )}
            </div>
          ) : (
            <EmptyState />
          )}
        </EvidenceSection>

        <ReviewInsights result={result} />

        <VideoInsights result={result} />
      </div>

      {/* Source References */}
      <EvidenceSection
        title="Source references"
        subtitle="Audit metadata and provenance for this product lookup"
        sourceLabel={result.provenance.data_source}
        retrievedAt={formatUtcTimestamp(result.provenance.retrieved_at)}
      >
        <dl className="grid gap-4 text-sm sm:grid-cols-2 lg:grid-cols-4">
          <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
            <dt className="text-xs text-[#68736E]">Provider</dt>
            <dd className="mt-1 font-medium text-[#17231F]">
              {result.provenance.provider_name}
            </dd>
          </div>
          <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
            <dt className="text-xs text-[#68736E]">Data source</dt>
            <dd className="mt-1 font-mono text-xs font-medium text-[#17231F]">
              {result.provenance.data_source}
            </dd>
          </div>
          <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
            <dt className="text-xs text-[#68736E]">Connector status</dt>
            <dd className="mt-1 font-mono text-xs font-medium text-[#17231F]">
              {result.provenance.connector_status}
            </dd>
          </div>
          <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
            <dt className="text-xs text-[#68736E]">Resolution status</dt>
            <dd className="mt-1 font-mono text-xs font-medium text-[#17231F]">
              {result.status_code}
            </dd>
          </div>
        </dl>
        {result.provenance.notes && (
          <p className="mt-3 text-xs text-[#68736E]">{result.provenance.notes}</p>
        )}
      </EvidenceSection>
    </div>
  );
}

export function ProductAnalysisDashboard() {
  const router = useRouter();
  const searchParams = useSearchParams();
  const activeUrl = (searchParams.get("url") || "").trim();

  const [result, setResult] = useState<ProductResolveResponse | null>(null);
  const [error, setError] = useState<{ message: string; code?: string } | null>(
    null
  );
  const [loading, setLoading] = useState(false);
  const [retryCount, setRetryCount] = useState(0);

  const runRetry = useCallback(() => {
    setRetryCount((n) => n + 1);
  }, []);

  const handleDashboardSubmit = useCallback(
    (submittedUrl: string) => {
      if (loading) return;
      if (submittedUrl === activeUrl) {
        if (error) {
          runRetry();
        }
        return;
      }
      router.push(`/analyze?url=${encodeURIComponent(submittedUrl)}`);
    },
    [activeUrl, error, loading, router, runRetry]
  );

  useEffect(() => {
    if (!activeUrl) {
      setResult(null);
      setError(null);
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    setError(null);

    resolveProductUrl(activeUrl, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) {
          setResult(data);
        }
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") {
          return;
        }
        if (err instanceof ApiRequestError) {
          setError({ message: err.message, code: err.code });
        } else {
          setError({
            message:
              "Unable to reach the BuySure backend API. Ensure FastAPI is running on port 8000.",
            code: "network_error",
          });
        }
        setResult(null);
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [activeUrl, retryCount]);

  return (
    <div className="space-y-8">
      <div className="space-y-4">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#68736E] hover:text-[#17231F]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to BuySure
        </Link>

        <div className="rounded-[14px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 sm:p-5">
          <ProductUrlInput
            key={activeUrl}
            initialUrl={activeUrl}
            compact
            loading={loading}
            onSubmitUrl={handleDashboardSubmit}
          />
        </div>
      </div>

      {!activeUrl ? (
        <div className="rounded-[14px] border border-[#E8ECE9] bg-white p-8 text-center">
          <h1 className="text-lg font-semibold text-[#17231F]">
            Paste a product link to begin
          </h1>
          <p className="mx-auto mt-1.5 max-w-md text-sm text-[#68736E]">
            Enter an HTTPS URL from a supported Indian marketplace above to
            inspect catalog availability, pricing, and source provenance.
          </p>
        </div>
      ) : loading ? (
        <LoadingSkeleton />
      ) : error ? (
        <ErrorState
          message={error.message}
          code={error.code}
          onRetry={runRetry}
        />
      ) : result ? (
        <ProductAnalysisView result={result} />
      ) : null}
    </div>
  );
}
