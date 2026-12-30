"use client";

import React, { useState } from "react";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { formatInr, formatUtcTimestamp } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { EmptyState } from "@/components/analysis/empty-state";
import { EvidenceSection } from "@/components/analysis/evidence-section";

interface ChartPoint {
  dateLabel: string;
  priceNum: number;
}

function InteractivePriceChart({
  points,
  strokeColor,
  fillColor,
  label,
}: {
  points: ChartPoint[];
  strokeColor: string;
  fillColor: string;
  label: string;
}) {
  const [hoveredIdx, setHoveredIdx] = useState<number | null>(null);

  if (points.length < 2) return null;

  const width = 420;
  const height = 128;
  const padX = 16;
  const padY = 18;
  const minVal = Math.min(...points.map((p) => p.priceNum));
  const maxVal = Math.max(...points.map((p) => p.priceNum));
  const span = maxVal - minVal || 1;

  const coords = points.map((pt, idx) => {
    const x = padX + (idx / (points.length - 1)) * (width - padX * 2);
    const y = padY + (1 - (pt.priceNum - minVal) / span) * (height - padY * 2);
    return { ...pt, x, y };
  });

  const linePath = coords.map((c, idx) => `${idx === 0 ? "M" : "L"} ${c.x} ${c.y}`).join(" ");
  const areaPath = `${linePath} L ${coords[coords.length - 1].x} ${height - padY} L ${coords[0].x} ${height - padY} Z`;
  const activePoint = hoveredIdx !== null ? coords[hoveredIdx] : coords[coords.length - 1];

  return (
    <div className="rounded-[10px] border border-[#E8ECE9] bg-white p-3">
      <div className="mb-1.5 flex items-center justify-between text-[11px]">
        <span className="font-medium text-[#68736E]">{label}</span>
        {activePoint && (
          <span className="font-mono font-semibold text-[#17231F]">
            {activePoint.dateLabel}: {formatInr(activePoint.priceNum)}
          </span>
        )}
      </div>
      <svg
        viewBox={`0 0 ${width} ${height}`}
        role="img"
        aria-label={`${label} interactive price trend chart`}
        className="h-32 w-full overflow-visible"
      >
        <path d={areaPath} fill={fillColor} />
        <path d={linePath} fill="none" stroke={strokeColor} strokeWidth="2.2" strokeLinejoin="round" />
        {coords.map((c, idx) => (
          <g key={`${c.dateLabel}-${idx}`}>
            <circle
              cx={c.x}
              cy={c.y}
              r={hoveredIdx === idx ? 5 : 3.2}
              fill={hoveredIdx === idx ? strokeColor : "#FFFFFF"}
              stroke={strokeColor}
              strokeWidth="2"
              tabIndex={0}
              role="button"
              aria-label={`${c.dateLabel}: ${formatInr(c.priceNum)}`}
              onMouseEnter={() => setHoveredIdx(idx)}
              onMouseLeave={() => setHoveredIdx(null)}
              onFocus={() => setHoveredIdx(idx)}
              onBlur={() => setHoveredIdx(null)}
              className="cursor-pointer outline-none"
            />
          </g>
        ))}
      </svg>
    </div>
  );
}

export function PriceHistorySection({
  result,
}: {
  result: ProductResolveResponse;
}) {
  const history = result.price_history;
  const demoHistory = result.demo_price_history;
  const summary = result.price_summary;
  const currentPrice = result.product?.price;

  const realChartPoints: ChartPoint[] = (history ?? [])
    .map((pt) => ({
      dateLabel: pt.observed_at.slice(0, 10),
      priceNum: Number(pt.price),
    }))
    .filter((pt) => Number.isFinite(pt.priceNum));

  const demoChartPoints: ChartPoint[] = (demoHistory ?? [])
    .map((pt) => ({
      dateLabel: pt.observed_at.slice(0, 10),
      priceNum: Number(pt.price),
    }))
    .filter((pt) => Number.isFinite(pt.priceNum));

  return (
    <EvidenceSection
      title="Price history"
      subtitle="Authorized price snapshots and historical trend observations"
      sourceLabel={
        history && history.length > 0
          ? `${history.length} BuySure observation(s)`
          : currentPrice
            ? "Single snapshot"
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
              <p className="text-xs text-[#68736E]">
                {result.provenance.data_source === "cached" ? "Last observed price" : "Current price"}
              </p>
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

        {summary && summary.sufficient_history && (
          <div className="grid grid-cols-3 gap-3 rounded-[12px] border border-[#E8ECE9] bg-white p-3.5 text-center">
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[#68736E]">Observed low</p>
              <p className="mt-0.5 text-sm font-semibold text-[#25845C]">{formatInr(summary.min_price)}</p>
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[#68736E]">Average</p>
              <p className="mt-0.5 text-sm font-semibold text-[#17231F]">{formatInr(summary.average_price)}</p>
            </div>
            <div>
              <p className="text-[11px] uppercase tracking-wider text-[#68736E]">Observed high</p>
              <p className="mt-0.5 text-sm font-semibold text-[#9B2C2C]">{formatInr(summary.max_price)}</p>
            </div>
          </div>
        )}

        {realChartPoints.length >= 2 && (
          <InteractivePriceChart
            points={realChartPoints}
            strokeColor="#25845C"
            fillColor="rgba(37, 132, 92, 0.12)"
            label="Observed BuySure price trend"
          />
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
          <EmptyState detail={summary?.note || "BuySure never invents historical prices. Trends appear as observations are recorded."} />
        )}

        {demoHistory && demoHistory.length > 0 && (
          <div className="space-y-3 rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-4">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <span className="text-xs font-semibold uppercase tracking-wider text-[#8A5A10]">
                  Illustrative demo history
                </span>
                <Badge variant="warning">DEMO · Synthetic</Badge>
              </div>
              <span className="text-[11px] text-[#8A5A10]">
                {demoHistory.length} synthetic points
              </span>
            </div>
            {demoHistory[0]?.warning && (
              <p className="text-xs leading-relaxed text-[#8A5A10]">
                {demoHistory[0].warning}
              </p>
            )}
            {demoChartPoints.length >= 2 && (
              <InteractivePriceChart
                points={demoChartPoints}
                strokeColor="#B7791F"
                fillColor="rgba(183, 121, 31, 0.12)"
                label="Illustrative demo trend (hover points)"
              />
            )}
            <ul className="divide-y divide-[#EBD8B5]/60 rounded-[10px] border border-[#EBD8B5] bg-white">
              {demoHistory.map((point) => (
                <li
                  key={`${point.observed_at}-${point.price}`}
                  className="flex items-center justify-between px-3.5 py-2 text-xs"
                >
                  <span className="font-mono text-[#68736E]">
                    {point.observed_at.slice(0, 10)}
                  </span>
                  <span className="font-medium text-[#17231F]">
                    {formatInr(point.price)}
                  </span>
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </EvidenceSection>
  );
}
