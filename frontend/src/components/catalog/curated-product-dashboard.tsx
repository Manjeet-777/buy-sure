"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, ExternalLink, Info, ShieldCheck, Youtube } from "lucide-react";
import {
  ApiRequestError,
  fetchCuratedIntelligence,
  fetchCuratedProduct,
  fetchCuratedScore,
  fetchProductAlternatives,
} from "@/lib/api";
import type {
  CuratedProduct,
  ProductAlternativesResponse,
  ProductIntelligenceResponse,
  ProductQualityScoreResponse,
} from "@/lib/marketplaces";
import { formatUtcTimestamp } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { EmptyState } from "@/components/analysis/empty-state";
import { ErrorState } from "@/components/analysis/error-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";

function severityBadgeVariant(severity?: string | null): "danger" | "warning" | "muted" {
  if (severity === "critical" || severity === "high") return "danger";
  if (severity === "medium") return "warning";
  return "muted";
}

export function CuratedProductDashboard({ productId }: { productId: string }) {
  const [product, setProduct] = useState<CuratedProduct | null>(null);
  const [intel, setIntel] = useState<ProductIntelligenceResponse | null>(null);
  const [score, setScore] = useState<ProductQualityScoreResponse | null>(null);
  const [alternatives, setAlternatives] = useState<ProductAlternativesResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; code?: string } | null>(null);
  const [gatedNotice, setGatedNotice] = useState<string | null>(null);
  const [retry, setRetry] = useState(0);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    setGatedNotice(null);

    fetchCuratedProduct(productId, controller.signal)
      .then(async (prod) => {
        if (controller.signal.aborted) return;
        setProduct(prod);

        try {
          const [intelRes, scoreRes, altRes] = await Promise.all([
            fetchCuratedIntelligence(productId, controller.signal),
            fetchCuratedScore(productId, "overall", controller.signal),
            fetchProductAlternatives(productId, "overall", controller.signal),
          ]);
          if (!controller.signal.aborted) {
            setIntel(intelRes);
            setScore(scoreRes);
            setAlternatives(altRes);
          }
        } catch (err) {
          if (err instanceof DOMException && err.name === "AbortError") return;
          if (err instanceof ApiRequestError && err.status === 403) {
            setGatedNotice(err.message);
          } else {
            throw err;
          }
        }
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (err instanceof ApiRequestError) {
          setError({ message: err.message, code: err.code });
        } else {
          setError({
            message: "Unable to load product intelligence. Ensure FastAPI is running on port 8000.",
            code: "network_error",
          });
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [productId, retry]);

  if (loading) return <LoadingSkeleton />;
  if (error || !product) {
    return (
      <ErrorState
        message={error?.message || "Product not found."}
        code={error?.code}
        onRetry={() => setRetry((n) => n + 1)}
      />
    );
  }

  const specEntries = Object.entries(product.specifications || {}).filter(
    ([key]) => key !== "key_specs"
  );
  const keySpecs = Array.isArray(product.specifications?.key_specs)
    ? (product.specifications.key_specs as string[])
    : [];

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <Link
          href="/#catalog"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#68736E] hover:text-[#17231F]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to curated catalogue
        </Link>
        <Link
          href={`/compare?ids=${encodeURIComponent(product.id)}`}
          className="inline-flex items-center gap-1.5 rounded-[10px] border border-[#E8ECE9] bg-white px-3 py-1.5 text-xs font-medium text-[#173D32] hover:border-[#173D32]"
        >
          Compare with similar products
          <ArrowRight className="h-3.5 w-3.5" />
        </Link>
      </div>

      {/* Product Overview + Quality/Confidence Score */}
      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <Card>
          <CardContent className="space-y-5">
            <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E8ECE9] pb-4">
              <div className="flex flex-wrap items-center gap-2">
                <Badge variant="brand">{product.category}</Badge>
                <Badge variant="live">VERIFIED PRODUCT INFORMATION</Badge>
                {score?.is_simulated && (
                  <Badge variant="warning">SIMULATED DEMONSTRATION DATA</Badge>
                )}
              </div>
              <span className="font-mono text-xs text-[#68736E]">
                Verified {formatUtcTimestamp(product.last_verified_at)}
              </span>
            </div>

            <div className="space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                {product.brand} · {product.subcategory}
              </p>
              <h1 className="text-2xl font-semibold tracking-tight text-[#17231F]">
                {product.model}
              </h1>
              <p className="text-sm text-[#68736E]">{product.variant}</p>
            </div>

            {keySpecs.length > 0 && (
              <ul className="space-y-1.5 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-sm text-[#17231F]">
                {keySpecs.map((sp) => (
                  <li key={sp} className="flex items-start gap-2">
                    <span aria-hidden="true" className="mt-2 h-1.5 w-1.5 shrink-0 rounded-full bg-[#25845C]" />
                    <span>{sp}</span>
                  </li>
                ))}
              </ul>
            )}

            <div className="flex flex-wrap items-center gap-4 pt-1 text-xs">
              <a
                href={product.manufacturer_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex items-center gap-1 font-medium text-[#173D32] hover:underline"
              >
                Official {product.brand} page
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
              {product.flipkart_url && (
                <a
                  href={product.flipkart_url}
                  target="_blank"
                  rel="noopener noreferrer"
                  className="inline-flex items-center gap-1 font-medium text-[#173D32] hover:underline"
                >
                  View on Flipkart
                  <ExternalLink className="h-3.5 w-3.5" />
                </a>
              )}
            </div>
          </CardContent>
        </Card>

        {/* Quality Score & Confidence Card */}
        <Card className="flex flex-col justify-between">
          <CardHeader>
            <div className="flex items-center justify-between gap-2">
              <h2 className="text-base font-semibold text-[#17231F]">
                Product intelligence score
              </h2>
              {intel && (
                <Badge variant={intel.recommendation.decision === "WAIT" ? "warning" : "muted"}>
                  {intel.recommendation.decision}
                </Badge>
              )}
            </div>
          </CardHeader>
          <CardContent className="space-y-4">
            {gatedNotice ? (
              <div className="rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-4 text-xs leading-relaxed text-[#8A5A10]">
                {gatedNotice}
              </div>
            ) : score ? (
              <>
                <div className="grid grid-cols-2 gap-3">
                  <div className="rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] p-4">
                    <p className="text-xs text-[#173D32]">Quality score</p>
                    <p className="mt-1 text-2xl font-semibold text-[#17231F]">
                      {score.overall_quality_score !== null && score.overall_quality_score !== undefined
                        ? `${score.overall_quality_score.toFixed(1)}/100`
                        : "Insufficient"}
                    </p>
                  </div>
                  <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4">
                    <p className="text-xs text-[#68736E]">Evidence confidence</p>
                    <p className="mt-1 text-2xl font-semibold text-[#17231F]">
                      {Math.round(score.evidence_confidence * 100)}%
                    </p>
                    <p className="text-[11px] text-[#68736E]">
                      {score.confidence_calibrated ? "Calibrated" : "Uncalibrated"} · {score.total_analyzed_reviews} reviews
                    </p>
                  </div>
                </div>

                <p className="text-xs leading-relaxed text-[#68736E]">
                  {score.score_breakdown.formula_summary}
                </p>
                <p className="text-xs leading-relaxed text-[#68736E]">
                  {score.confidence_explanation}
                </p>
                {intel && (
                  <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 text-xs text-[#68736E]">
                    <span className="font-semibold text-[#17231F]">Decision note: </span>
                    {intel.recommendation.explanation}
                  </div>
                )}
              </>
            ) : (
              <EmptyState />
            )}
          </CardContent>
        </Card>
      </div>

      {/* Feature-wise Sentiment Scores + Specifications */}
      <div className="grid gap-6 md:grid-cols-2">
        <EvidenceSection
          title="Feature-wise sentiment analysis"
          subtitle="Category-specific aspect scores (0–100) from analyzed reviews"
          sourceLabel={score?.data_source_label || "UNAVAILABLE"}
        >
          {score && score.aspect_scores.length > 0 ? (
            <div className="space-y-3">
              {score.aspect_scores.map((asp) => (
                <div key={asp.aspect_name} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-[#17231F]">{asp.aspect_name}</span>
                    <span className="font-mono text-[#68736E]">
                      {asp.score !== null && asp.score !== undefined
                        ? `${asp.score.toFixed(0)}/100`
                        : "No evidence"}
                    </span>
                  </div>
                  <div className="h-2 w-full overflow-hidden rounded-full bg-[#E8ECE9]">
                    <div
                      className="h-full rounded-full bg-[#25845C]"
                      style={{ width: `${asp.score ?? 0}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-[#68736E]">{asp.explanation}</p>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState />
          )}
        </EvidenceSection>

        <EvidenceSection
          title="Verified specifications"
          subtitle="Manufacturer-verified hardware and feature attributes"
          sourceLabel="VERIFIED PRODUCT INFORMATION"
          retrievedAt={formatUtcTimestamp(product.last_verified_at)}
        >
          <dl className="grid gap-2.5 sm:grid-cols-2">
            {specEntries.map(([key, value]) => (
              <div key={key} className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3">
                <dt className="text-[11px] uppercase tracking-wider text-[#68736E]">
                  {key.replace(/_/g, " ")}
                </dt>
                <dd className="mt-0.5 text-xs font-medium text-[#17231F]">
                  {String(value)}
                </dd>
              </div>
            ))}
          </dl>
        </EvidenceSection>
      </div>

      {/* Pros/Cons & Recurring Complaints */}
      {intel && (
        <div className="grid gap-6 md:grid-cols-2">
          <EvidenceSection
            title="Evidence-backed strengths &amp; weaknesses"
            subtitle="Extracted from aspect-level sentiment and supporting quotes"
            sourceLabel={intel.data_source_label}
          >
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] p-4">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#173D32]">
                  Strengths
                </p>
                {intel.strengths.length > 0 ? (
                  <ul className="space-y-1.5 text-xs text-[#17231F]">
                    {intel.strengths.map((s) => (
                      <li key={s}>+ {s}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-[#68736E]">None highlighted.</p>
                )}
              </div>
              <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4">
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                  Weaknesses
                </p>
                {intel.weaknesses.length > 0 ? (
                  <ul className="space-y-1.5 text-xs text-[#17231F]">
                    {intel.weaknesses.map((w) => (
                      <li key={w}>− {w}</li>
                    ))}
                  </ul>
                ) : (
                  <p className="text-xs text-[#68736E]">None highlighted.</p>
                )}
              </div>
            </div>
          </EvidenceSection>

          <EvidenceSection
            title="Recurring complaints &amp; severity"
            subtitle="Complaint frequency and severity classification across analyzed reviews"
            sourceLabel={intel.data_source_label}
          >
            {intel.recurring_issues.length > 0 ? (
              <ul className="space-y-2.5">
                {intel.recurring_issues.map((issue) => {
                  const sev = intel.complaint_severity[issue] || "low";
                  return (
                    <li
                      key={issue}
                      className="flex items-center justify-between gap-3 rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 text-xs"
                    >
                      <span className="text-[#17231F]">{issue}</span>
                      <Badge variant={severityBadgeVariant(sev)}>{sev}</Badge>
                    </li>
                  );
                })}
              </ul>
            ) : (
              <EmptyState detail="No recurring complaints detected in the analyzed review set." />
            )}
          </EvidenceSection>
        </div>
      )}

      {/* Similar Products + Video Evidence + Price Intelligence */}
      <div className="grid gap-6 md:grid-cols-2">
        <EvidenceSection
          title="Similar product alternatives"
          subtitle="Category-compatible alternatives ranked with specification similarity and trade-offs"
          sourceLabel={alternatives?.data_source_label || "CURATED_PROTOTYPE_DATA"}
        >
          {alternatives && alternatives.alternatives.length > 0 ? (
            <div className="space-y-3">
              {alternatives.alternatives.map((alt) => (
                <div
                  key={alt.product_id}
                  className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4"
                >
                  <div className="flex items-center justify-between gap-2">
                    <div>
                      <p className="text-sm font-semibold text-[#17231F]">
                        {alt.brand} {alt.model}
                      </p>
                      <p className="text-xs text-[#68736E]">{alt.variant}</p>
                    </div>
                    <Badge variant="brand">
                      {alt.overall_quality_score !== null && alt.overall_quality_score !== undefined
                        ? `${alt.overall_quality_score.toFixed(0)}/100`
                        : "N/A"}
                    </Badge>
                  </div>
                  {alt.trade_offs.length > 0 && (
                    <ul className="mt-2 space-y-1 text-xs text-[#68736E]">
                      {alt.trade_offs.map((t) => (
                        <li key={t}>• {t}</li>
                      ))}
                    </ul>
                  )}
                  <Link
                    href={`/catalog/${alt.product_id}`}
                    className="mt-2 inline-flex items-center gap-1 text-xs font-medium text-[#173D32] hover:underline"
                  >
                    Inspect {alt.model}
                    <ArrowRight className="h-3 w-3" />
                  </Link>
                </div>
              ))}
            </div>
          ) : (
            <EmptyState detail="No category-compatible alternatives linked yet." />
          )}
        </EvidenceSection>

        <div className="space-y-6">
          <EvidenceSection
            title="Verified YouTube review references"
            subtitle="Manually verified unboxing, review, and comparison videos"
            sourceLabel={product.video_references.length > 0 ? "VERIFIED_VIDEO_REFERENCES" : "UNAVAILABLE"}
          >
            {product.video_references.length > 0 ? (
              <ul className="space-y-2.5">
                {product.video_references.map((v) => (
                  <li key={v.video_id} className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 text-xs">
                    <div className="flex items-center justify-between gap-2">
                      <span className="inline-flex items-center gap-1.5 font-semibold text-[#17231F]">
                        <Youtube className="h-3.5 w-3.5 text-[#9B2C2C]" />
                        {v.title}
                      </span>
                      <Badge variant="muted">{v.video_category}</Badge>
                    </div>
                    <p className="mt-1 text-[#68736E]">{v.channel}</p>
                    <a
                      href={v.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="mt-1.5 inline-flex items-center gap-1 font-medium text-[#173D32] hover:underline"
                    >
                      Watch on YouTube
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  </li>
                ))}
              </ul>
            ) : (
              <EmptyState detail="No manually verified YouTube video references have been added for this product yet. BuySure never fabricates video links." />
            )}
          </EvidenceSection>

          <EvidenceSection
            title="Price intelligence"
            subtitle="Authorized marketplace pricing and historical observations"
            sourceLabel="UNAVAILABLE"
          >
            <div className="flex items-start gap-2.5 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-xs text-[#68736E]">
              <Info className="mt-0.5 h-4 w-4 shrink-0 text-[#173D32]" />
              <span>
                Live marketplace prices and historical price charts are not available for curated prototype entries until an authorized marketplace API is connected. BuySure never generates artificial price charts.
              </span>
            </div>
          </EvidenceSection>
        </div>
      </div>

      {/* Provenance & Limitations */}
      {score && (
        <EvidenceSection
          title="Source provenance &amp; analysis limitations"
          subtitle="Transparency report for this product intelligence page"
          sourceLabel={score.data_source_label}
        >
          <ul className="space-y-1.5 text-xs leading-relaxed text-[#68736E]">
            {score.limitations.map((lim) => (
              <li key={lim} className="flex items-start gap-2">
                <ShieldCheck className="mt-0.5 h-3.5 w-3.5 shrink-0 text-[#25845C]" />
                <span>{lim}</span>
              </li>
            ))}
          </ul>
        </EvidenceSection>
      )}
    </div>
  );
}
