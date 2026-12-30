"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { ArrowRight, GitCompareArrows, Headphones, Monitor, Smartphone, Sparkles } from "lucide-react";
import { fetchCuratedCatalog } from "@/lib/api";
import type { CuratedProduct } from "@/lib/marketplaces";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

const CATEGORIES = ["All", "Smartphones", "Monitors", "Headphones"] as const;

const FEATURED_COMPARISONS = [
  {
    title: "Gaming Monitors: LG UltraGear vs Acer Nitro",
    subtitle: "144Hz G-SYNC IPS vs 180Hz DCI-P3 value panel",
    href: "/compare?ids=lg-ultragear-27gn800-b-27,acer-nitro-vg271u-m3-27",
    category: "Monitors",
  },
  {
    title: "ANC Headphones: Sony XM5 vs Sennheiser Accentum vs JBL 770NC",
    subtitle: "Flagship noise cancellation vs 50h–70h battery endurance",
    href: "/compare?ids=sony-wh-1000xm5,sennheiser-accentum-wireless,jbl-tune-770nc",
    category: "Headphones",
  },
  {
    title: "Smartphones: OnePlus 13R vs Samsung A55 vs Nothing Phone (2a)",
    subtitle: "Performance & fast charging vs build quality & clean OS",
    href: "/compare?ids=oneplus-13r-12gb-256gb,samsung-galaxy-a55-5g-8gb-128gb,nothing-phone-2a-8gb-128gb",
    category: "Smartphones",
  },
];

function categoryIcon(category: string) {
  if (category === "Smartphones") return Smartphone;
  if (category === "Monitors") return Monitor;
  return Headphones;
}

export function CatalogDiscoverySection() {
  const [selectedCategory, setSelectedCategory] = useState<(typeof CATEGORIES)[number]>("All");
  const [products, setProducts] = useState<CuratedProduct[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    const controller = new AbortController();
    setLoading(true);
    setError(null);
    fetchCuratedCatalog(selectedCategory === "All" ? undefined : selectedCategory, controller.signal)
      .then((res) => {
        if (!controller.signal.aborted) {
          setProducts(res.products);
        }
      })
      .catch((err) => {
        if (err instanceof DOMException && err.name === "AbortError") return;
        setError("Curated catalogue is currently unreachable. Ensure the FastAPI backend is running.");
      })
      .finally(() => {
        if (!controller.signal.aborted) setLoading(false);
      });

    return () => controller.abort();
  }, [selectedCategory]);

  return (
    <section id="catalog" className="border-b border-[#E8ECE9] bg-[#F7F8F7]">
      <div className="mx-auto max-w-6xl space-y-10 px-4 py-16 sm:px-6">
        <div className="flex flex-col justify-between gap-4 md:flex-row md:items-end">
          <div className="space-y-2">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#25845C]">
              Curated Indian-market catalogue
            </p>
            <h2 className="text-2xl font-semibold tracking-tight text-[#17231F] sm:text-3xl">
              Explore verified products &amp; intelligence
            </h2>
            <p className="max-w-2xl text-sm leading-relaxed text-[#68736E]">
              Inspect manufacturer-verified specifications, aspect-level review intelligence
              (clearly labelled <span className="font-mono text-xs text-[#17231F]">SIMULATED_TEST_REVIEWS</span>),
              and transparent trade-offs across 12 curated devices.
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-2">
            <Link
              href="/compare"
              className="inline-flex h-9 items-center gap-1.5 rounded-[10px] border border-[#E8ECE9] bg-white px-3.5 text-xs font-medium text-[#17231F] transition-colors hover:border-[#173D32]"
            >
              <GitCompareArrows className="h-3.5 w-3.5 text-[#25845C]" />
              Compare products
            </Link>
            <Link
              href="/recommend"
              className="inline-flex h-9 items-center gap-1.5 rounded-[10px] bg-[#173D32] px-3.5 text-xs font-medium text-white transition-colors hover:bg-[#1E4E40]"
            >
              <Sparkles className="h-3.5 w-3.5" />
              Find best match
            </Link>
          </div>
        </div>

        {/* Category Filter Tabs */}
        <div className="flex flex-wrap items-center gap-2" role="tablist" aria-label="Product categories">
          {CATEGORIES.map((cat) => {
            const active = selectedCategory === cat;
            return (
              <button
                key={cat}
                type="button"
                role="tab"
                aria-selected={active}
                onClick={() => setSelectedCategory(cat)}
                className={`rounded-[10px] border px-3.5 py-1.5 text-xs font-medium transition-colors ${
                  active
                    ? "border-[#173D32] bg-[#173D32] text-white"
                    : "border-[#E8ECE9] bg-white text-[#68736E] hover:text-[#17231F]"
                }`}
              >
                {cat}
              </button>
            );
          })}
        </div>

        {/* Catalogue Grid */}
        {loading ? (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {Array.from({ length: 6 }).map((_, idx) => (
              <div
                key={idx}
                className="h-44 animate-pulse rounded-[14px] border border-[#E8ECE9] bg-white"
              />
            ))}
          </div>
        ) : error ? (
          <div className="rounded-[14px] border border-[#E8ECE9] bg-white p-6 text-sm text-[#68736E]">
            {error}
          </div>
        ) : (
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {products.map((item) => {
              const Icon = categoryIcon(item.category);
              const specs = Array.isArray(item.specifications?.key_specs)
                ? (item.specifications.key_specs as string[])
                : [];
              return (
                <Card
                  key={item.id}
                  className="group flex flex-col justify-between transition-all duration-200 hover:-translate-y-0.5 hover:border-[#C7E3D2] hover:shadow-md"
                >
                  <CardContent className="flex flex-1 flex-col justify-between space-y-4">
                    <div className="space-y-2.5">
                      <div className="flex items-center justify-between gap-2">
                        <Badge variant="muted" className="gap-1">
                          <Icon className="h-3 w-3" />
                          {item.category}
                        </Badge>
                        <span className="font-mono text-[11px] text-[#68736E]">
                          {item.subcategory}
                        </span>
                      </div>
                      <div>
                        <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                          {item.brand}
                        </p>
                        <h3 className="text-base font-semibold text-[#17231F] transition-colors group-hover:text-[#173D32]">
                          {item.model}
                        </h3>
                        <p className="text-xs text-[#68736E]">{item.variant}</p>
                      </div>
                      {specs[0] && (
                        <p className="line-clamp-2 text-xs leading-relaxed text-[#68736E]">
                          {specs[0]}
                        </p>
                      )}
                    </div>

                    <div className="flex items-center justify-between border-t border-[#E8ECE9] pt-3">
                      <span className="text-[11px] font-medium text-[#25845C]">
                        Verified specs
                      </span>
                      <Link
                        href={`/catalog/${item.id}`}
                        className="inline-flex items-center gap-1 text-xs font-medium text-[#173D32] transition-transform group-hover:translate-x-0.5 hover:underline"
                      >
                        Inspect intelligence
                        <ArrowRight className="h-3.5 w-3.5" />
                      </Link>
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        )}

        {/* Featured Comparisons */}
        <div className="space-y-4 pt-2">
          <h3 className="text-sm font-semibold uppercase tracking-wider text-[#68736E]">
            Featured side-by-side comparisons
          </h3>
          <div className="grid gap-4 md:grid-cols-3">
            {FEATURED_COMPARISONS.map((fc) => (
              <Link
                key={fc.href}
                href={fc.href}
                className="group rounded-[14px] border border-[#E8ECE9] bg-white p-5 transition-colors hover:border-[#25845C]"
              >
                <Badge variant="brand" className="mb-2">
                  {fc.category}
                </Badge>
                <p className="text-sm font-semibold text-[#17231F] group-hover:text-[#173D32]">
                  {fc.title}
                </p>
                <p className="mt-1 text-xs text-[#68736E]">{fc.subtitle}</p>
                <span className="mt-3 inline-flex items-center gap-1 text-xs font-medium text-[#25845C]">
                  Open comparison
                  <ArrowRight className="h-3.5 w-3.5" />
                </span>
              </Link>
            ))}
          </div>
        </div>
      </div>
    </section>
  );
}
