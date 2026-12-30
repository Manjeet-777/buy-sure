"use client";

import React, { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { ArrowLeft, GitCompareArrows, Trophy } from "lucide-react";
import { ApiRequestError, compareProducts, fetchCuratedCatalog } from "@/lib/api";
import type { CuratedProduct, ProductComparisonResponse } from "@/lib/marketplaces";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader } from "@/components/ui/card";
import { ErrorState } from "@/components/analysis/error-state";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";

const CATEGORIES = ["Smartphones", "Monitors", "Headphones"] as const;

export function ProductComparisonView() {
  const searchParams = useSearchParams();
  const initialIds = useMemo(() => {
    const raw = searchParams.get("ids") || "";
    return raw
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
      .slice(0, 3);
  }, [searchParams]);

  const [catalog, setCatalog] = useState<CuratedProduct[]>([]);
  const [category, setCategory] = useState<string>("Monitors");
  const [selectedIds, setSelectedIds] = useState<string[]>(initialIds);
  const [comparison, setComparison] = useState<ProductComparisonResponse | null>(null);
  const [loadingCatalog, setLoadingCatalog] = useState(true);
  const [comparing, setComparing] = useState(false);
  const [error, setError] = useState<{ message: string; code?: string } | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    fetchCuratedCatalog(undefined, controller.signal)
      .then((res) => {
        if (controller.signal.aborted) return;
        setCatalog(res.products);
        if (initialIds.length > 0) {
          const firstMatch = res.products.find((p) => p.id === initialIds[0]);
          if (firstMatch) setCategory(firstMatch.category);
        }
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError({ message: "Unable to load curated catalogue for comparison.", code: "network_error" });
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoadingCatalog(false);
      });
    return () => controller.abort();
  }, [initialIds]);

  const categoryProducts = useMemo(
    () => catalog.filter((p) => p.category === category),
    [catalog, category]
  );

  useEffect(() => {
    if (selectedIds.length >= 2) {
      setComparing(true);
      setError(null);
      compareProducts(selectedIds)
        .then((res) => setComparison(res))
        .catch((err) => {
          if (err instanceof ApiRequestError) {
            setError({ message: err.message, code: err.code });
          } else {
            setError({ message: "Unable to run comparison right now.", code: "network_error" });
          }
          setComparison(null);
        })
        .finally(() => setComparing(false));
    } else {
      setComparison(null);
    }
  }, [selectedIds]);

  function toggleProduct(id: string) {
    setSelectedIds((prev) => {
      if (prev.includes(id)) return prev.filter((item) => item !== id);
      if (prev.length >= 3) return [...prev.slice(1), id];
      return [...prev, id];
    });
  }

  return (
    <div className="space-y-6">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <Link
          href="/"
          className="inline-flex items-center gap-1.5 text-xs font-medium text-[#68736E] hover:text-[#17231F]"
        >
          <ArrowLeft className="h-3.5 w-3.5" />
          Back to BuySure
        </Link>
      </div>

      <div className="space-y-2">
        <h1 className="text-2xl font-semibold tracking-tight text-[#17231F]">
          Smart product comparison
        </h1>
        <p className="text-sm text-[#68736E]">
          Select 2 or 3 products from the same category to compare verified specifications, aspect scores, complaint severity, and trade-offs.
        </p>
      </div>

      {/* Category & Product Selector */}
      <Card>
        <CardContent className="space-y-4">
          <div className="flex flex-wrap items-center gap-2">
            {CATEGORIES.map((cat) => (
              <Button
                key={cat}
                type="button"
                size="sm"
                variant={category === cat ? "primary" : "secondary"}
                onClick={() => {
                  setCategory(cat);
                  setSelectedIds([]);
                }}
              >
                {cat}
              </Button>
            ))}
          </div>

          {loadingCatalog ? (
            <div className="h-16 animate-pulse rounded-[10px] bg-[#F7F8F7]" />
          ) : (
            <div className="grid gap-2.5 sm:grid-cols-2 lg:grid-cols-4">
              {categoryProducts.map((item) => {
                const selected = selectedIds.includes(item.id);
                return (
                  <button
                    key={item.id}
                    type="button"
                    aria-pressed={selected}
                    onClick={() => toggleProduct(item.id)}
                    className={`rounded-[12px] border p-3 text-left transition-colors ${
                      selected
                        ? "border-[#173D32] bg-[#EAF4EE]"
                        : "border-[#E8ECE9] bg-[#F7F8F7] hover:border-[#C7E3D2]"
                    }`}
                  >
                    <p className="text-[11px] font-semibold uppercase tracking-wider text-[#68736E]">
                      {item.brand}
                    </p>
                    <p className="text-sm font-semibold text-[#17231F]">{item.model}</p>
                    <p className="text-xs text-[#68736E]">{item.variant}</p>
                  </button>
                );
              })}
            </div>
          )}

          {selectedIds.length < 2 && (
            <p className="text-xs text-[#68736E]">
              Select {2 - selectedIds.length} more {category.toLowerCase().slice(0, -1)} to compare.
            </p>
          )}
        </CardContent>
      </Card>

      {comparing && <LoadingSkeleton />}
      {error && <ErrorState message={error.message} code={error.code} />}

      {comparison && !comparing && (
        <div className="space-y-6">
          {/* Overall Winner / Summary */}
          <Card>
            <CardContent className="space-y-3">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <div className="inline-flex items-center gap-2 text-sm font-semibold text-[#17231F]">
                  <Trophy className="h-4 w-4 text-[#25845C]" />
                  <span>Comparison verdict</span>
                </div>
                <div className="flex items-center gap-2">
                  <Badge variant="brand">{comparison.category}</Badge>
                  {comparison.is_simulated && (
                    <Badge variant="warning">SIMULATED DEMONSTRATION DATA</Badge>
                  )}
                </div>
              </div>
              <p className="text-sm text-[#17231F]">{comparison.best_overall_reason}</p>
              <ul className="space-y-1 text-xs text-[#68736E]">
                {comparison.key_trade_offs.map((t) => (
                  <li key={t}>• {t}</li>
                ))}
              </ul>
            </CardContent>
          </Card>

          {/* Product Summary Cards */}
          <div className="grid gap-4 md:grid-cols-3">
            {comparison.products.map((prod) => (
              <Card key={prod.product_id}>
                <CardHeader>
                  <div className="flex items-start justify-between gap-2">
                    <div>
                      <p className="text-xs uppercase tracking-wider text-[#68736E]">{prod.brand}</p>
                      <h2 className="text-base font-semibold text-[#17231F]">{prod.model}</h2>
                      <p className="text-xs text-[#68736E]">{prod.variant}</p>
                    </div>
                    <Badge variant="live">
                      {prod.overall_quality_score !== null && prod.overall_quality_score !== undefined
                        ? `${prod.overall_quality_score.toFixed(1)}/100`
                        : "N/A"}
                    </Badge>
                  </div>
                </CardHeader>
                <CardContent className="space-y-3 text-xs">
                  <p className="text-[#68736E]">
                    <span className="font-semibold text-[#17231F]">Best for: </span>
                    {prod.best_use_case}
                  </p>
                  <p className="font-mono text-[11px] text-[#68736E]">
                    Confidence: {Math.round(prod.evidence_confidence * 100)}% (uncalibrated)
                  </p>
                  {prod.strengths.length > 0 && (
                    <div>
                      <p className="font-semibold text-[#173D32]">Strengths</p>
                      <ul className="mt-1 space-y-0.5 text-[#68736E]">
                        {prod.strengths.slice(0, 3).map((s) => (
                          <li key={s}>+ {s}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  {prod.weaknesses.length > 0 && (
                    <div>
                      <p className="font-semibold text-[#9B2C2C]">Weaknesses</p>
                      <ul className="mt-1 space-y-0.5 text-[#68736E]">
                        {prod.weaknesses.slice(0, 3).map((w) => (
                          <li key={w}>− {w}</li>
                        ))}
                      </ul>
                    </div>
                  )}
                  <Link
                    href={`/catalog/${prod.product_id}`}
                    className="inline-flex items-center gap-1 font-medium text-[#173D32] hover:underline"
                  >
                    <GitCompareArrows className="h-3 w-3" />
                    Full product analysis
                  </Link>
                </CardContent>
              </Card>
            ))}
          </div>

          {/* Aspect-level Comparison Table */}
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-[#17231F]">
                Aspect-level score comparison (0–100)
              </h2>
            </CardHeader>
            <CardContent className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-[#E8ECE9] text-[#68736E]">
                    <th className="py-2 pr-4 font-semibold">Aspect</th>
                    {comparison.products.map((p) => (
                      <th key={p.product_id} className="py-2 px-3 font-semibold text-[#17231F]">
                        {p.model}
                      </th>
                    ))}
                  </tr>
                </thead>
                <tbody className="divide-y divide-[#E8ECE9]">
                  {comparison.aspect_comparison.map((row) => (
                    <tr key={row.aspect_name}>
                      <td className="py-2.5 pr-4 font-medium text-[#17231F]">{row.aspect_name}</td>
                      {comparison.products.map((p) => {
                        const val = row.scores_by_product[p.product_id];
                        const isBest = row.best_product_id === p.product_id;
                        return (
                          <td
                            key={p.product_id}
                            className={`py-2.5 px-3 font-mono ${
                              isBest ? "font-semibold text-[#25845C]" : "text-[#68736E]"
                            }`}
                          >
                            {val !== null && val !== undefined ? `${val.toFixed(0)}/100` : "—"}
                          </td>
                        );
                      })}
                    </tr>
                  ))}
                </tbody>
              </table>
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
