"use client";

import React, { useState } from "react";
import type { ProductResolveResponse, SeedReviewRecord } from "@/lib/marketplaces";
import { formatUtcTimestamp, normalizeStringList } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { EvidenceSection } from "@/components/analysis/evidence-section";

function ExpandableReviewCard({ review }: { review: SeedReviewRecord }) {
  const [expanded, setExpanded] = useState(false);
  const text = review.review_text || "";
  const isLong = text.length > 160;
  const shownText = expanded || !isLong ? text : `${text.slice(0, 157).trimEnd()}...`;

  return (
    <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5 text-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <Badge variant="default">
            {review.display_label || "Paraphrased sourced feedback"}
          </Badge>
          {review.sentiment && <Badge variant="muted">{review.sentiment}</Badge>}
          {review.review_rating !== null && review.review_rating !== undefined && (
            <span className="text-xs font-medium text-[#17231F]">
              Rating: {review.review_rating} / 5
            </span>
          )}
          {review.review_date_label && (
            <span className="font-mono text-xs text-[#68736E]">
              {review.review_date_label}
            </span>
          )}
        </div>
        {review.source_url && (
          <a
            href={review.source_url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-xs font-medium text-[#173D32] underline-offset-4 hover:underline"
          >
            Source attribution
          </a>
        )}
      </div>

      {review.review_title && (
        <p className="mt-2 font-medium text-[#17231F]">{review.review_title}</p>
      )}
      <p className="mt-1 text-xs leading-relaxed text-[#42504A]">{shownText}</p>

      <div className="mt-2 flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap gap-1.5">
          {(review.topic_tags ?? []).map((tag) => (
            <Badge key={tag} variant="muted" className="text-[10px]">
              {tag.replace(/_/g, " ")}
            </Badge>
          ))}
        </div>
        {isLong && (
          <button
            type="button"
            onClick={() => setExpanded((prev) => !prev)}
            className="text-xs font-medium text-[#173D32] underline-offset-4 hover:underline"
          >
            {expanded ? "Show less" : "Read full summary"}
          </button>
        )}
      </div>
    </div>
  );
}

export function ReviewInsights({ result }: { result: ProductResolveResponse }) {
  const insights = result.review_insights;
  const sourcedReviews = result.sourced_reviews ?? [];
  const seedProduct = result.seed_product;
  const seedListing = result.seed_listing;
  const editorial = seedProduct?.editorial;

  const hasSourcedReviews = sourcedReviews.length > 0;
  const hasUserOrSourcedInsights =
    Boolean(insights?.summary) ||
    (insights?.pros?.length ?? 0) > 0 ||
    (insights?.cons?.length ?? 0) > 0 ||
    (insights?.recurring_concerns?.length ?? 0) > 0;

  const aiStrengths = normalizeStringList(
    editorial?.key_strengths?.length
      ? editorial.key_strengths
      : editorial?.strengths_from_specifications
  );
  const aiDisadvantages = normalizeStringList(
    editorial?.main_disadvantages?.length
      ? editorial.main_disadvantages
      : editorial?.tradeoffs_from_specifications
  );
  const aiUseCases = normalizeStringList(
    editorial?.best_use_cases?.length ? editorial.best_use_cases : editorial?.best_for
  );
  const aiWhoShouldBuy = normalizeStringList(editorial?.who_should_buy);
  const aiWhoShouldAvoid = normalizeStringList(
    editorial?.who_should_avoid?.length ? editorial.who_should_avoid : editorial?.not_ideal_for
  );
  const aiBuyingConsiderations = normalizeStringList(editorial?.buying_considerations);
  const aiQuestions = normalizeStringList(editorial?.questions_to_consider);
  const hasAiAssessment = Boolean(
    editorial &&
      (editorial.overview ||
        aiStrengths.length > 0 ||
        aiDisadvantages.length > 0 ||
        aiUseCases.length > 0 ||
        editorial.performance_assessment ||
        editorial.final_recommendation)
  );

  const combinedPros = [
    ...(insights?.pros ?? []).map((text) => ({ text, source: "Sourced customer feedback" })),
    ...aiStrengths.map((text) => ({ text, source: "AI-generated product assessment" })),
  ];
  const combinedCons = [
    ...(insights?.cons ?? []).map((text) => ({ text, source: "Sourced customer feedback" })),
    ...aiDisadvantages.map((text) => ({ text, source: "AI-generated product assessment" })),
  ];

  const positiveSourced = sourcedReviews.filter((r) =>
    ["positive", "mixed"].includes((r.sentiment || "").toLowerCase())
  );
  const negativeSourced = sourcedReviews.filter((r) =>
    ["negative", "mixed"].includes((r.sentiment || "").toLowerCase())
  );

  return (
    <>
      <EvidenceSection
        title="Honest Review Analysis"
        subtitle="Verified customer feedback separated cleanly from specification-based AI assessment"
        sourceLabel={
          hasSourcedReviews
            ? `${sourcedReviews.length} sourced feedback record(s)`
            : hasAiAssessment
              ? editorial?.assessment_source_label || "AI-generated product assessment"
              : insights?.source_label || "No review source"
        }
        retrievedAt={
          insights?.retrieved_at
            ? formatUtcTimestamp(insights.retrieved_at)
            : undefined
        }
      >
        <div className="space-y-6">
          {/* 1. Customer Feedback */}
          <div className="space-y-3">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#17231F]">
                Customer Feedback
              </h3>
              {seedListing && (
                <span className="text-xs text-[#68736E]">
                  {seedListing.rating_count != null
                    ? `${seedListing.rating_count.toLocaleString("en-IN")} ratings`
                    : "Rating count unavailable"}
                  {" · "}
                  {seedListing.written_review_count != null
                    ? `${seedListing.written_review_count.toLocaleString("en-IN")} written reviews`
                    : "Written review count unavailable"}
                </span>
              )}
            </div>

            {hasSourcedReviews ? (
              <div className="space-y-3">
                {sourcedReviews.map((rev) => (
                  <ExpandableReviewCard key={rev.id} review={rev} />
                ))}
              </div>
            ) : (
              <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-xs leading-relaxed text-[#42504A]">
                <p className="font-medium text-[#17231F]">
                  Sourced customer feedback is not available for this model yet.
                </p>
                <p className="mt-1 text-[#68736E]">
                  BuySure does not fabricate customer reviews or sentiment percentages. See the{" "}
                  <span className="font-medium text-[#17231F]">AI Product Assessment</span> below
                  for specification-grounded strengths, limitations, and buying guidance.
                </p>
              </div>
            )}
          </div>

          {/* 2. What Customers Appreciate & Common Concerns + Positive / Negative Insights */}
          {(hasSourcedReviews || hasUserOrSourcedInsights) && (
            <div className="grid gap-4 sm:grid-cols-2">
              <div className="rounded-[12px] border border-[#C7E3D2] bg-[#F5FBF7] p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#173D32]">
                  What Customers Appreciate · Positive Insights
                </h3>
                {positiveSourced.length > 0 || (insights?.pros?.length ?? 0) > 0 ? (
                  <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-[#17231F]">
                    {(insights?.pros ?? []).map((pro) => (
                      <li key={pro}>+ {pro}</li>
                    ))}
                    {positiveSourced
                      .filter((r) => !(insights?.pros ?? []).includes(r.review_title || r.review_text))
                      .map((r) => (
                        <li key={r.id}>+ {r.review_title || r.review_text}</li>
                      ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-xs text-[#68736E]">
                    No positive customer feedback excerpts available in sourced records.
                  </p>
                )}
              </div>

              <div className="rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8A5A10]">
                  Common Concerns · Negative Insights
                </h3>
                {negativeSourced.length > 0 ||
                (insights?.cons?.length ?? 0) > 0 ||
                (insights?.recurring_concerns?.length ?? 0) > 0 ? (
                  <ul className="mt-2.5 space-y-1.5 text-xs leading-relaxed text-[#17231F]">
                    {(insights?.recurring_concerns ?? []).map((concern) => (
                      <li key={concern}>− {concern}</li>
                    ))}
                    {(insights?.cons ?? [])
                      .filter((con) => !(insights?.recurring_concerns ?? []).includes(con))
                      .map((con) => (
                        <li key={con}>− {con}</li>
                      ))}
                  </ul>
                ) : (
                  <p className="mt-2 text-xs text-[#68736E]">
                    No recurring customer complaints recorded in the available sourced feedback.
                  </p>
                )}
              </div>
            </div>
          )}

          {insights?.aspects && Object.keys(insights.aspects).length > 0 && (
            <div className="space-y-2">
              <h3 className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                Category-Specific Feedback Themes
              </h3>
              <div className="flex flex-wrap gap-2">
                {Object.entries(insights.aspects).map(([aspect, sentiment]) => (
                  <Badge key={aspect} variant="default">
                    {aspect}: {sentiment}
                  </Badge>
                ))}
              </div>
            </div>
          )}

          {insights?.summary && (
            <p className="text-xs leading-relaxed text-[#68736E]">
              {insights.summary}
              {insights.limitations ? ` ${insights.limitations}` : ""}
            </p>
          )}

          {/* 3. AI Product Assessment */}
          {hasAiAssessment && (
            <div className="space-y-4 border-t border-[#E8ECE9] pt-5">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h3 className="text-sm font-semibold text-[#17231F]">
                  AI Product Assessment
                </h3>
                <Badge variant="default">
                  {editorial?.assessment_source_label || "AI-generated product assessment"}
                </Badge>
              </div>

              {editorial?.overview && (
                <p className="text-xs leading-relaxed text-[#42504A]">{editorial.overview}</p>
              )}

              <div className="grid gap-3 sm:grid-cols-2">
                {editorial?.performance_assessment && (
                  <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                      Performance Assessment
                    </p>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#17231F]">
                      {editorial.performance_assessment}
                    </p>
                  </div>
                )}
                {editorial?.build_quality_assessment && (
                  <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                      Build Quality Assessment
                    </p>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#17231F]">
                      {editorial.build_quality_assessment}
                    </p>
                  </div>
                )}
                {editorial?.feature_usability_assessment && (
                  <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                      Feature &amp; Usability Assessment
                    </p>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#17231F]">
                      {editorial.feature_usability_assessment}
                    </p>
                  </div>
                )}
                {editorial?.value_for_money && (
                  <div className="rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                      Value for Money
                    </p>
                    <p className="mt-1.5 text-xs leading-relaxed text-[#17231F]">
                      {editorial.value_for_money}
                    </p>
                  </div>
                )}
              </div>

              {(aiUseCases.length > 0 || aiWhoShouldBuy.length > 0 || aiWhoShouldAvoid.length > 0) && (
                <div className="grid gap-3 md:grid-cols-3">
                  {aiUseCases.length > 0 && (
                    <div className="rounded-[10px] border border-[#E8ECE9] bg-white p-3.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#17231F]">
                        Best Use Cases
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#42504A]">
                        {aiUseCases.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {aiWhoShouldBuy.length > 0 && (
                    <div className="rounded-[10px] border border-[#C7E3D2] bg-[#F5FBF7] p-3.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#173D32]">
                        Who Should Buy
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#17231F]">
                        {aiWhoShouldBuy.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {aiWhoShouldAvoid.length > 0 && (
                    <div className="rounded-[10px] border border-[#EBD8B5] bg-[#FBF7EE] p-3.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#8A5A10]">
                        Who Should Avoid
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#17231F]">
                        {aiWhoShouldAvoid.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {(aiBuyingConsiderations.length > 0 || aiQuestions.length > 0) && (
                <div className="grid gap-3 sm:grid-cols-2">
                  {aiBuyingConsiderations.length > 0 && (
                    <div className="rounded-[10px] border border-[#E8ECE9] bg-white p-3.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                        Buying Considerations
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#42504A]">
                        {aiBuyingConsiderations.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {aiQuestions.length > 0 && (
                    <div className="rounded-[10px] border border-[#E8ECE9] bg-white p-3.5">
                      <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                        Questions Before Buying
                      </p>
                      <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#42504A]">
                        {aiQuestions.map((item) => (
                          <li key={item}>{item}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                </div>
              )}

              {editorial?.final_recommendation && (
                <div className="rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] p-3.5">
                  <p className="text-[11px] font-semibold uppercase tracking-wider text-[#173D32]">
                    Final Product Assessment Verdict
                  </p>
                  <p className="mt-1 text-xs font-medium leading-relaxed text-[#17231F]">
                    {editorial.final_recommendation}
                  </p>
                </div>
              )}
            </div>
          )}
        </div>
      </EvidenceSection>

      {/* 4. Product Pros & Cons */}
      <EvidenceSection
        title="Product Pros & Cons"
        subtitle="Combined evidence-grounded advantages and trade-offs with source provenance"
        sourceLabel={
          hasSourcedReviews && hasAiAssessment
            ? "Sourced feedback + AI assessment"
            : hasAiAssessment
              ? "AI-generated product assessment"
              : insights?.source_label || "No review source"
        }
      >
        {combinedPros.length > 0 || combinedCons.length > 0 ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] p-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#173D32]">
                Advantages
              </p>
              <ul className="space-y-2 text-xs leading-relaxed text-[#17231F]">
                {combinedPros.map((item) => (
                  <li key={`${item.source}-${item.text}`} className="flex flex-col gap-0.5">
                    <span>+ {item.text}</span>
                    <span className="text-[10px] text-[#68736E]">{item.source}</span>
                  </li>
                ))}
              </ul>
            </div>
            <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                Disadvantages &amp; Trade-offs
              </p>
              <ul className="space-y-2 text-xs leading-relaxed text-[#17231F]">
                {combinedCons.map((item) => (
                  <li key={`${item.source}-${item.text}`} className="flex flex-col gap-0.5">
                    <span>− {item.text}</span>
                    <span className="text-[10px] text-[#68736E]">{item.source}</span>
                  </li>
                ))}
              </ul>
            </div>
          </div>
        ) : (
          <p className="text-xs text-[#68736E]">
            Evidence not available yet. Submit customer reviews above to extract pros and cons.
          </p>
        )}
      </EvidenceSection>
    </>
  );
}
