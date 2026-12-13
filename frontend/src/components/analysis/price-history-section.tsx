import React from "react";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { formatInr, formatUtcTimestamp } from "@/lib/utils";
import { EmptyState } from "@/components/analysis/empty-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";

export function PriceHistorySection({
  result,
}: {
  result: ProductResolveResponse;
}) {
  const history = result.price_history;
  const currentPrice = result.product?.price;

  return (
    <EvidenceSection
      title="Price history"
      subtitle="Authorized price snapshots and historical trend observations"
      sourceLabel={
        history && history.length > 0
          ? "Authorized price history"
          : currentPrice
            ? "Single live snapshot"
            : "No price source"
      }
      retrievedAt={
        currentPrice
          ? formatUtcTimestamp(result.provenance.retrieved_at)
          : undefined
      }
    >
      <div className="space-y-4">
        {currentPrice && (
          <div className="grid grid-cols-2 gap-3 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 sm:grid-cols-3">
            <div>
              <p className="text-xs text-[#68736E]">Selling price</p>
              <p className="mt-0.5 text-sm font-semibold text-[#17231F]">
                {formatInr(
                  currentPrice.special_price ?? currentPrice.selling_price
                )}
              </p>
            </div>
            <div>
              <p className="text-xs text-[#68736E]">MRP</p>
              <p className="mt-0.5 text-sm font-semibold text-[#17231F]">
                {formatInr(currentPrice.mrp)}
              </p>
            </div>
            <div>
              <p className="text-xs text-[#68736E]">Currency</p>
              <p className="mt-0.5 font-mono text-sm font-semibold text-[#17231F]">
                {currentPrice.currency}
              </p>
            </div>
          </div>
        )}

        {history && history.length > 0 ? (
          <ul className="divide-y divide-[#E8ECE9] rounded-[12px] border border-[#E8ECE9]">
            {history.map((point) => (
              <li
                key={`${point.observed_at}-${point.price}`}
                className="flex items-center justify-between px-4 py-2.5 text-sm"
              >
                <span className="font-mono text-xs text-[#68736E]">
                  {formatUtcTimestamp(point.observed_at)}
                </span>
                <span className="font-medium text-[#17231F]">
                  {formatInr(point.price)}
                </span>
              </li>
            ))}
          </ul>
        ) : (
          <EmptyState detail="Historical multi-day price trends require an authorized pricing intelligence provider." />
        )}
      </div>
    </EvidenceSection>
  );
}
