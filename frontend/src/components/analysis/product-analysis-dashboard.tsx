"use client";

import React, { useCallback, useEffect, useState } from "react";
import Link from "next/link";
import { useRouter, useSearchParams } from "next/navigation";
import { ArrowLeft, Check, Copy } from "lucide-react";
import { ApiRequestError, analyzeUserReviews, resolveProductUrl } from "@/lib/api";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { formatUtcTimestamp } from "@/lib/utils";
import { Button } from "@/components/ui/button";
import { ToastBanner, type ToastMessage } from "@/components/ui/toast";
import { EmptyState } from "@/components/analysis/empty-state";
import { ErrorState } from "@/components/analysis/error-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";
import { PriceHistorySection } from "@/components/analysis/price-history-section";
import { ProductOverview } from "@/components/analysis/product-overview";
import { RecommendationCard } from "@/components/analysis/recommendation-card";
import { ReviewInsights } from "@/components/analysis/review-insights";
import { ProductVideosSection } from "@/components/analysis/product-videos-section";
import { ProductUrlInput } from "@/components/product-url-input";

export function ProductAnalysisView({
  result,
  onUpdateAnalysis,
}: {
  result: ProductResolveResponse;
  onUpdateAnalysis?: (updated: Partial<ProductResolveResponse>) => void;
}) {
  const [reviewText, setReviewText] = useState("");
  const [reviewLoading, setReviewLoading] = useState(false);
  const [reviewError, setReviewError] = useState<string | null>(null);
  const [toast, setToast] = useState<ToastMessage | null>(null);
  const [copiedLink, setCopiedLink] = useState(false);

  function showToast(message: string, tone: "success" | "info" = "success") {
    const id = String(Date.now());
    setToast({ id, message, tone });
    setTimeout(() => {
      setToast((prev) => (prev?.id === id ? null : prev));
    }, 3000);
  }

  async function handleCopyShareLink() {
    if (typeof window === "undefined" || !navigator.clipboard?.writeText) return;
    try {
      await navigator.clipboard.writeText(window.location.href);
      setCopiedLink(true);
      showToast("Analysis link copied to clipboard.");
      setTimeout(() => setCopiedLink(false), 2000);
    } catch {
      showToast("Unable to copy link automatically.", "info");
    }
  }

  const product = result.product;
  const hasSpecs =
    Boolean(product?.description) ||
    (product?.key_specs?.length ?? 0) > 0 ||
    (product?.offers?.length ?? 0) > 0;

  async function handleAnalyzeReviews(e: React.FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const trimmed = reviewText.trim();
    if (!trimmed || reviewLoading) return;
    setReviewLoading(true);
    setReviewError(null);
    try {
      const updated = await analyzeUserReviews({
        raw_text: trimmed,
        marketplace_code: result.marketplace_code,
        external_product_id: result.external_product_id,
        latest_price: result.price_summary?.latest_price ?? result.product?.price?.selling_price ?? null,
        min_observed_price: result.price_summary?.min_price ?? null,
        max_observed_price: result.price_summary?.max_price ?? null,
        in_stock: result.product?.in_stock ?? null,
      });
      onUpdateAnalysis?.({
        review_insights: updated.review_insights,
        recommendation: updated.recommendation,
      });
      showToast("Reviews analyzed and recommendation updated.");
    } catch (err) {
      if (err instanceof ApiRequestError) {
        setReviewError(err.message);
      } else {
        setReviewError("Unable to analyze reviews right now. Ensure the backend API is running.");
      }
    } finally {
      setReviewLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <ToastBanner toast={toast} onDismiss={() => setToast(null)} />

      {/* Section Anchor Navigation + Share */}
      <nav
        aria-label="Analysis sections"
        className="flex flex-wrap items-center justify-between gap-2 rounded-[14px] border border-[#E2E8F0] bg-white/90 px-3 py-2 text-xs shadow-sm backdrop-blur-sm"
      >
        <div className="flex max-w-full items-center gap-1 overflow-x-auto py-0.5">
          {[
            { href: "#section-overview", label: "Overview" },
            { href: "#section-videos", label: "Watch Before You Buy" },
            { href: "#section-price-specs", label: "Price & Specs" },
            { href: "#section-reviews", label: "Review Analysis" },
            { href: "#section-sources", label: "Sources" },
          ].map((item) => (
            <a
              key={item.href}
              href={item.href}
              className="shrink-0 rounded-lg px-2.5 py-1.5 font-medium text-[#475569] transition-colors hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
            >
              {item.label}
            </a>
          ))}
        </div>
        <button
          type="button"
          onClick={handleCopyShareLink}
          className="inline-flex min-h-[34px] shrink-0 items-center gap-1.5 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-3 py-1 font-medium text-[#0F172A] transition-colors hover:border-[#93C5FD] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
        >
          {copiedLink ? <Check className="h-3.5 w-3.5 text-[#25845C]" /> : <Copy className="h-3.5 w-3.5" />}
          {copiedLink ? "Copied" : "Copy link"}
        </button>
      </nav>

      <div id="section-overview" className="grid gap-6 lg:grid-cols-[1.45fr_1fr] lg:items-stretch">
        <ProductOverview result={result} />
        <RecommendationCard result={result} />
      </div>

      <div id="section-videos">
        <ProductVideosSection result={result} />
      </div>

      <div id="section-price-specs" className="grid gap-6 md:grid-cols-2">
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

      </div>

      <div id="section-reviews" className="grid gap-6 md:grid-cols-2">
        <ReviewInsights result={result} />
      </div>

      {/* User-provided review input */}
      <EvidenceSection
        title="Analyze your own reviews"
        subtitle="Paste customer reviews (one per line) to run sentiment, aspect extraction, and update the recommendation"
        sourceLabel="USER PROVIDED"
      >
        {result.analysis_gated_reason ? (
          <p className="text-xs leading-relaxed text-[#8A5A10]">
            {result.analysis_gated_reason}
          </p>
        ) : (
          <form onSubmit={handleAnalyzeReviews} className="space-y-3">
            <textarea
              value={reviewText}
              onChange={(e) => setReviewText(e.target.value)}
              rows={4}
              placeholder={"Great battery life and bright display.\nCamera is average in low light.\nFast performance and solid build quality."}
              className="w-full rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 text-sm text-[#17231F] placeholder:text-[#68736E]/70 focus:border-[#25845C] focus:outline-none"
            />
            <div className="flex flex-wrap items-center justify-between gap-2">
              {reviewError ? (
                <p role="alert" className="text-xs font-medium text-[#9B2C2C]">
                  {reviewError}
                </p>
              ) : (
                <span className="text-xs text-[#68736E]">
                  BuySure never scrapes marketplace review pages.
                </span>
              )}
              <Button type="submit" size="sm" disabled={reviewLoading || !reviewText.trim()}>
                {reviewLoading ? "Analyzing..." : "Analyze reviews"}
              </Button>
            </div>
          </form>
        )}
      </EvidenceSection>

      {/* Source References */}
      <div id="section-sources">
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

        {result.sibling_listings?.some(
          (item) =>
            item.marketplace === "amazon_in" &&
            (!item.product_url || item.listing_kind === "marketplace_search_link_not_product_listing")
        ) && (
          <div className="mt-4 rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-3.5 text-xs text-[#8A5A10]">
            {result.sibling_listings
              .filter((item) => item.marketplace === "amazon_in")
              .map((amz) => (
                <div key={amz.id} className="flex flex-wrap items-center justify-between gap-2">
                  <span>
                    <strong className="text-[#17231F]">Amazon India:</strong> Amazon product listing not verified yet
                    {amz.data_status ? ` (${amz.data_status.replace(/_/g, " ")})` : ""}.
                  </span>
                  {amz.search_url && (
                    <a
                      href={amz.search_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-medium text-[#173D32] underline-offset-4 hover:underline"
                    >
                      Search on Amazon India
                    </a>
                  )}
                </div>
              ))}
          </div>
        )}

        {result.seed_product?.source_records && result.seed_product.source_records.length > 0 && (
          <div className="mt-4 space-y-2 border-t border-[#E8ECE9] pt-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
              Dataset sources
            </p>
            <ul className="space-y-1 text-xs text-[#42504A]">
              {result.seed_product.source_records.map((src, idx) => (
                <li key={src.id || src.url || idx} className="flex flex-wrap items-center gap-2">
                  <span className="font-medium text-[#17231F]">{src.title || src.publisher || "Source"}</span>
                  {src.url && (
                    <a
                      href={src.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="break-all text-[#1D4ED8] underline-offset-4 hover:underline"
                    >
                      {src.url}
                    </a>
                  )}
                </li>
              ))}
            </ul>
          </div>
        )}
      </EvidenceSection>
      </div>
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
        <ProductAnalysisView
          result={result}
          onUpdateAnalysis={(updated) =>
            setResult((prev) => (prev ? { ...prev, ...updated } : prev))
          }
        />
      ) : null}
    </div>
  );
}
