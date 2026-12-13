import React from "react";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { formatUtcTimestamp } from "@/lib/utils";
import { EmptyState } from "@/components/analysis/empty-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";

export function ReviewInsights({ result }: { result: ProductResolveResponse }) {
  const insights = result.review_insights;

  return (
    <>
      <EvidenceSection
        title="Customer reviews"
        subtitle="Authorized buyer feedback and recurring product concerns"
        sourceLabel={insights?.source_label || "No review source"}
        retrievedAt={
          insights?.retrieved_at
            ? formatUtcTimestamp(insights.retrieved_at)
            : undefined
        }
      >
        {insights?.summary || (insights?.recurring_concerns?.length ?? 0) > 0 ? (
          <div className="space-y-4 text-sm text-[#17231F]">
            {insights?.summary && (
              <p className="leading-relaxed text-[#68736E]">{insights.summary}</p>
            )}
            {insights?.recurring_concerns && insights.recurring_concerns.length > 0 && (
              <div>
                <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                  Recurring concerns
                </p>
                <ul className="space-y-1.5">
                  {insights.recurring_concerns.map((item) => (
                    <li key={item} className="text-sm text-[#17231F]">
                      • {item}
                    </li>
                  ))}
                </ul>
              </div>
            )}
            {insights?.limitations && (
              <p className="text-xs text-[#68736E]">{insights.limitations}</p>
            )}
          </div>
        ) : (
          <EmptyState detail="BuySure only analyzes authorized or user-provided reviews and never generates synthetic review scores." />
        )}
      </EvidenceSection>

      <EvidenceSection
        title="Pros and cons"
        subtitle="Evidence-grounded strengths and drawbacks extracted from verified feedback"
        sourceLabel={insights?.source_label || "No review source"}
      >
        {(insights?.pros?.length ?? 0) > 0 || (insights?.cons?.length ?? 0) > 0 ? (
          <div className="grid gap-4 sm:grid-cols-2">
            <div className="rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] p-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#173D32]">
                Strengths
              </p>
              <ul className="space-y-1.5 text-sm text-[#17231F]">
                {(insights?.pros ?? []).map((pro) => (
                  <li key={pro}>+ {pro}</li>
                ))}
              </ul>
            </div>
            <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4">
              <p className="mb-2 text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                Drawbacks
              </p>
              <ul className="space-y-1.5 text-sm text-[#17231F]">
                {(insights?.cons ?? []).map((con) => (
                  <li key={con}>− {con}</li>
                ))}
              </ul>
            </div>
          </div>
        ) : (
          <EmptyState />
        )}
      </EvidenceSection>
    </>
  );
}
