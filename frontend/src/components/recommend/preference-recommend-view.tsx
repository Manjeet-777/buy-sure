"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowLeft, ArrowRight, Sparkles } from "lucide-react";
import { ApiRequestError, recommendProducts } from "@/lib/api";
import type { PreferenceRecommendResponse } from "@/lib/marketplaces";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent } from "@/components/ui/card";
import { ErrorState } from "@/components/analysis/error-state";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";

const CATEGORY_PRIORITIES: Record<string, Array<{ key: string; label: string }>> = {
  Smartphones: [
    { key: "overall", label: "Best overall" },
    { key: "battery", label: "Best battery life" },
    { key: "camera", label: "Best camera" },
    { key: "performance", label: "Best performance" },
    { key: "value", label: "Best value" },
  ],
  Monitors: [
    { key: "overall", label: "Best overall" },
    { key: "gaming", label: "Best gaming monitor" },
    { key: "office", label: "Best office monitor" },
    { key: "editing", label: "Best colour accuracy" },
    { key: "value", label: "Best value" },
  ],
  Headphones: [
    { key: "overall", label: "Best overall" },
    { key: "anc", label: "Best ANC" },
    { key: "comfort", label: "Best comfort" },
    { key: "battery", label: "Best battery" },
    { key: "calls", label: "Best microphone" },
  ],
};

export function PreferenceRecommendView() {
  const [category, setCategory] = useState<string>("Smartphones");
  const [priority, setPriority] = useState<string>("battery");
  const [minConfidence, setMinConfidence] = useState<number>(0);
  const [result, setResult] = useState<PreferenceRecommendResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<{ message: string; code?: string } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    recommendProducts({ category, priority, min_confidence: minConfidence }, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) setResult(res);
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        if (err instanceof ApiRequestError) {
          setError({ message: err.message, code: err.code });
        } else {
          setError({ message: "Unable to load preference recommendations.", code: "network_error" });
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });
    return () => controller.abort();
  }, [category, priority, minConfidence]);

  const priorities = CATEGORY_PRIORITIES[category] || CATEGORY_PRIORITIES.Smartphones;

  return (
    <div className="space-y-6">
      <Link
        href="/"
        className="inline-flex items-center gap-1.5 text-xs font-medium text-[#68736E] hover:text-[#17231F]"
      >
        <ArrowLeft className="h-3.5 w-3.5" />
        Back to BuySure
      </Link>

      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight text-[#17231F]">
          Preference-based product finder
        </h1>
        <p className="text-sm text-[#68736E]">
          Choose your category and top priority to rank curated products using transparent aspect weights and available evidence.
        </p>
      </div>

      <Card>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            {Object.keys(CATEGORY_PRIORITIES).map((cat) => (
              <Button
                key={cat}
                type="button"
                size="sm"
                variant={category === cat ? "primary" : "secondary"}
                onClick={() => {
                  setCategory(cat);
                  setPriority(CATEGORY_PRIORITIES[cat][0].key);
                }}
              >
                {cat}
              </Button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-2">
            {priorities.map((p) => (
              <button
                key={p.key}
                type="button"
                onClick={() => setPriority(p.key)}
                className={`rounded-[10px] border px-3 py-1.5 text-xs font-medium transition-colors ${
                  priority === p.key
                    ? "border-[#25845C] bg-[#EAF4EE] text-[#173D32]"
                    : "border-[#E8ECE9] bg-white text-[#68736E] hover:text-[#17231F]"
                }`}
              >
                {p.label}
              </button>
            ))}
          </div>

          <div className="flex flex-wrap items-center gap-3 pt-1 text-xs text-[#68736E]">
            <label htmlFor="min-conf-select" className="font-medium text-[#17231F]">
              Minimum evidence confidence:
            </label>
            <select
              id="min-conf-select"
              value={minConfidence}
              onChange={(e) => setMinConfidence(Number(e.target.value))}
              className="rounded-lg border border-[#E8ECE9] bg-white px-2.5 py-1 text-xs text-[#17231F]"
            >
              <option value={0}>Any (include prototype simulated data)</option>
              <option value={0.5}>50%+ (requires real user/authorized reviews)</option>
              <option value={0.8}>80%+ (strict high confidence)</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {loading && <LoadingSkeleton />}
      {error && <ErrorState message={error.message} code={error.code} />}

      {result && !loading && (
        <div className="space-y-4">
          <Card>
            <CardContent className="space-y-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <span className="inline-flex items-center gap-1.5 text-sm font-semibold text-[#17231F]">
                  <Sparkles className="h-4 w-4 text-[#25845C]" />
                  Recommendation summary
                </span>
                <Badge variant={result.decision === "RECOMMENDED" ? "live" : "warning"}>
                  {result.decision}
                </Badge>
              </div>
              <p className="text-sm text-[#17231F]">{result.explanation}</p>
            </CardContent>
          </Card>

          <div className="grid gap-4 md:grid-cols-2">
            {result.ranked_products.map((item, idx) => {
              const isWinner = result.recommended_product_id === item.product_id;
              return (
                <Card key={item.product_id} className={isWinner ? "border-[#25845C]" : ""}>
                  <CardContent className="space-y-3">
                    <div className="flex items-start justify-between gap-2">
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                          #{idx + 1} · {item.brand}
                        </p>
                        <h2 className="text-base font-semibold text-[#17231F]">{item.model}</h2>
                        <p className="text-xs text-[#68736E]">{item.variant}</p>
                      </div>
                      <div className="text-right">
                        <Badge variant={isWinner ? "live" : "muted"}>
                          {item.preference_score !== null && item.preference_score !== undefined
                            ? `${item.preference_score.toFixed(1)}/100`
                            : "N/A"}
                        </Badge>
                        {item.is_simulated && (
                          <p className="mt-1 font-mono text-[10px] text-[#8A5A10]">
                            SIMULATED_TEST_REVIEWS
                          </p>
                        )}
                      </div>
                    </div>

                    {item.reasons.length > 0 && (
                      <ul className="space-y-1 text-xs text-[#17231F]">
                        {item.reasons.map((r) => (
                          <li key={r}>+ {r}</li>
                        ))}
                      </ul>
                    )}
                    {item.trade_offs.length > 0 && (
                      <ul className="space-y-1 text-xs text-[#68736E]">
                        {item.trade_offs.map((t) => (
                          <li key={t}>− {t}</li>
                        ))}
                      </ul>
                    )}

                    <Link
                      href={`/catalog/${item.product_id}`}
                      className="inline-flex items-center gap-1 text-xs font-medium text-[#173D32] hover:underline"
                    >
                      Inspect full intelligence
                      <ArrowRight className="h-3.5 w-3.5" />
                    </Link>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      )}
    </div>
  );
}
