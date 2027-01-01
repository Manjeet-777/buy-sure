"use client";

import React, { useState } from "react";
import { ChevronDown, ChevronUp, ExternalLink, Info, PackageCheck, PackageX, Tag } from "lucide-react";
import type { ConnectorStatus, ProductResolveResponse } from "@/lib/marketplaces";
import { formatInr, formatUtcTimestamp, normalizeStringList } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Card, CardContent } from "@/components/ui/card";

function connectorBadge(status: ConnectorStatus): {
  variant: "live" | "warning" | "muted";
  label: string;
} {
  if (status === "live") {
    return { variant: "live", label: "Live API" };
  }
  if (status === "credentials_required") {
    return { variant: "warning", label: "Credentials required" };
  }
  if (status === "pending_access") {
    return { variant: "muted", label: "Pending partner access" };
  }
  return { variant: "muted", label: "Disabled" };
}

function provenanceBadge(source: ProductResolveResponse["provenance"]["data_source"]): {
  variant: "live" | "warning" | "muted";
  label: string;
} {
  if (source === "live_api") return { variant: "live", label: "LIVE API" };
  if (source === "cached") return { variant: "warning", label: "CACHED" };
  if (source === "user_provided") return { variant: "muted", label: "USER PROVIDED" };
  return { variant: "muted", label: "UNAVAILABLE" };
}

export function ProductOverview({ result }: { result: ProductResolveResponse }) {
  const [showAllSpecs, setShowAllSpecs] = useState(false);
  const product = result.product;
  const isSeedDatabase = result.resolution_source === "seed_database";
  const seedProduct = result.seed_product;
  const seedListing = result.seed_listing;
  const statusMeta = connectorBadge(result.provenance.connector_status);
  const provMeta = provenanceBadge(result.provenance.data_source);
  const effectivePrice =
    product?.price?.special_price ?? product?.price?.selling_price ?? null;
  const purchaseHref = product?.affiliate_url || result.normalized_url;
  const checkedDateLabel = seedListing?.checked_at
    ? new Date(seedListing.checked_at).toISOString().slice(0, 10)
    : null;
  const editorialStrengths = normalizeStringList(seedProduct?.editorial?.strengths_from_specifications);
  const editorialTradeoffs = normalizeStringList(seedProduct?.editorial?.tradeoffs_from_specifications);
  const editorialBestFor = normalizeStringList(seedProduct?.editorial?.best_for);
  const editorialNotIdealFor = normalizeStringList(seedProduct?.editorial?.not_ideal_for);

  return (
    <Card>
      <CardContent className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E8ECE9] pb-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="brand">{result.marketplace_name}</Badge>
            {isSeedDatabase ? (
              <>
                <Badge variant="default">Sample data · Database-backed</Badge>
                <Badge variant="warning">
                  {result.marketplace_name} snapshot
                  {checkedDateLabel ? ` · ${checkedDateLabel}` : ""}
                </Badge>
              </>
            ) : (
              <>
                <Badge variant={provMeta.variant}>{provMeta.label}</Badge>
                <Badge variant={statusMeta.variant}>{statusMeta.label}</Badge>
                {result.is_stale && <Badge variant="warning">Stale price</Badge>}
              </>
            )}
            {result.external_product_id && (
              <Badge variant="default" className="font-mono">
                <Tag className="h-3 w-3 text-[#68736E]" />
                {result.external_product_id}
              </Badge>
            )}
          </div>
          <span className="font-mono text-xs text-[#68736E]">
            {formatUtcTimestamp(result.provenance.retrieved_at)}
          </span>
        </div>

        <div className="grid gap-5 sm:grid-cols-[160px_1fr] sm:gap-6">
          <div className="flex h-40 w-full items-center justify-center rounded-[14px] border border-[#E2E8F0] bg-[#F8FAFC] p-3 sm:w-40">
            {product?.image_urls?.[0] ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={product.image_urls[0]}
                alt={product.title || "Product image"}
                width={144}
                height={144}
                loading="lazy"
                className="max-h-36 w-auto object-contain transition-transform duration-200 hover:scale-[1.03]"
              />
            ) : (
              <span className="text-center text-xs text-[#64748B]">
                {seedProduct?.image_info?.fallback_label ||
                  (seedProduct?.category
                    ? `${seedProduct.category} placeholder`
                    : "Product image unavailable")}
              </span>
            )}
          </div>

          <div className="flex min-w-0 flex-col justify-between space-y-4">
            <div className="space-y-1.5">
              {product?.brand ? (
                <p className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                  {product.brand}
                </p>
              ) : (
                <p className="text-xs font-medium text-[#68736E]">
                  Brand metadata unavailable
                </p>
              )}

              <h1 className="text-xl font-semibold leading-snug text-[#17231F] sm:text-2xl">
                {product?.title || `${result.marketplace_name} listing`}
              </h1>

              {product?.category_path && (
                <p className="text-xs text-[#68736E]">
                  {product.category_path}
                  {seedProduct?.variant
                    ? ` · Variant: ${
                        typeof seedProduct.variant === "string"
                          ? seedProduct.variant
                          : Object.values(seedProduct.variant)
                              .filter((v) => v !== null && v !== undefined && v !== "")
                              .join(" / ")
                      }`
                    : ""}
                  {seedProduct?.price_segment_snapshot
                    ? ` · ${
                        typeof seedProduct.price_segment_snapshot === "string"
                          ? seedProduct.price_segment_snapshot
                          : seedProduct.price_segment_snapshot.label || ""
                      }`
                    : ""}
                </p>
              )}
            </div>

            {seedListing && (
              <div className="grid grid-cols-2 gap-2.5 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 text-xs sm:grid-cols-4">
                <div>
                  <span className="block text-[#68736E]">Customer rating</span>
                  <span className="font-semibold text-[#17231F]">
                    {seedListing.rating != null ? `${seedListing.rating} / 5` : "Not available"}
                  </span>
                </div>
                <div>
                  <span className="block text-[#68736E]">Number of ratings</span>
                  <span className="font-semibold text-[#17231F]">
                    {seedListing.rating_count != null
                      ? seedListing.rating_count.toLocaleString("en-IN")
                      : "Not available"}
                  </span>
                </div>
                <div>
                  <span className="block text-[#68736E]">Written reviews</span>
                  <span className="font-semibold text-[#17231F]">
                    {seedListing.written_review_count != null
                      ? seedListing.written_review_count.toLocaleString("en-IN")
                      : "Not available"}
                  </span>
                </div>
                <div>
                  <span className="block text-[#68736E]">Seller</span>
                  <span className="font-semibold text-[#17231F]">
                    {seedListing.seller_name || "Not specified"}
                  </span>
                </div>
              </div>
            )}

            {product?.price ? (
              <div className="flex flex-wrap items-baseline gap-3 rounded-[14px] border border-[#BFDBFE] bg-[#EFF6FF] px-4 py-3">
                <span className="text-2xl font-semibold tracking-tight text-[#0F172A]">
                  {formatInr(effectivePrice)}
                </span>
                {product.price.mrp !== null &&
                  product.price.mrp !== undefined &&
                  String(product.price.mrp) !== String(effectivePrice) && (
                    <span className="text-sm text-[#68736E] line-through">
                      MRP {formatInr(product.price.mrp)}
                    </span>
                  )}
                {product.price.discount_percentage !== null &&
                  product.price.discount_percentage !== undefined && (
                    <Badge variant="live">
                      {product.price.discount_percentage}% off
                    </Badge>
                  )}
                {product.in_stock !== null && product.in_stock !== undefined && (
                  <Badge variant={product.in_stock ? "live" : "danger"}>
                    {product.in_stock ? (
                      <>
                        <PackageCheck className="h-3.5 w-3.5" />
                        In stock
                      </>
                    ) : (
                      <>
                        <PackageX className="h-3.5 w-3.5" />
                        Out of stock
                      </>
                    )}
                  </Badge>
                )}
                {product.cod_available !== null &&
                  product.cod_available !== undefined && (
                    <span className="text-xs text-[#68736E]">
                      {product.cod_available ? "COD available" : "COD unavailable"}
                    </span>
                  )}
              </div>
            ) : (
              <div className="rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-4 text-sm text-[#8A5A10]">
                <div className="flex items-start gap-2.5">
                  <Info className="mt-0.5 h-4 w-4 shrink-0" />
                  <div className="space-y-1">
                    <p className="font-medium text-[#17231F]">
                      Catalog &amp; price data unavailable ({result.status_code})
                    </p>
                    <p className="text-xs leading-relaxed text-[#68736E]">
                      {result.message}
                    </p>
                  </div>
                </div>
              </div>
            )}

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs text-[#64748B]">
              <span className="min-w-0 max-w-full truncate font-mono">
                {result.normalized_url}
              </span>
              <a
                href={purchaseHref}
                target="_blank"
                rel={product?.affiliate_url ? "noopener noreferrer sponsored" : "noopener noreferrer"}
                className="inline-flex shrink-0 items-center gap-1 font-medium text-[#1D4ED8] underline-offset-4 hover:underline"
              >
                {product?.affiliate_url ? `Buy on ${result.marketplace_name}` : `View on ${result.marketplace_name}`}
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        </div>

        {seedProduct && (
          <div className="space-y-4 border-t border-[#E8ECE9] pt-4">
            {seedProduct.description && (
              <div className="space-y-1.5">
                <div className="flex flex-wrap items-center gap-2">
                  <h2 className="text-sm font-semibold text-[#17231F]">Product Overview</h2>
                  {seedProduct.description_type && (
                    <Badge variant="default">{seedProduct.description_type.replace(/_/g, " ")}</Badge>
                  )}
                </div>
                <p className="text-sm leading-relaxed text-[#42504A]">{seedProduct.description}</p>
                {seedProduct.editorial?.positioning && (
                  <p className="text-xs text-[#68736E]">{seedProduct.editorial.positioning}</p>
                )}
              </div>
            )}

            {(editorialBestFor.length > 0 ||
              editorialNotIdealFor.length > 0 ||
              editorialStrengths.length > 0 ||
              editorialTradeoffs.length > 0) ? (
              <div className="grid gap-3 md:grid-cols-2">
                {editorialStrengths.length > 0 ? (
                  <div className="rounded-[12px] border border-[#C7E3D2] bg-[#F5FBF7] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#173D32]">
                      Strengths (from specifications)
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#17231F]">
                      {editorialStrengths.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {editorialTradeoffs.length > 0 ? (
                  <div className="rounded-[12px] border border-[#EBD8B5] bg-[#FBF7EE] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#8A5A10]">
                      Trade-offs (from specifications)
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#17231F]">
                      {editorialTradeoffs.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {editorialBestFor.length > 0 ? (
                  <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#17231F]">
                      Best for
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#42504A]">
                      {editorialBestFor.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
                {editorialNotIdealFor.length > 0 ? (
                  <div className="rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                      Not ideal for
                    </h3>
                    <ul className="mt-2 list-disc space-y-1 pl-4 text-xs text-[#42504A]">
                      {editorialNotIdealFor.map((item) => (
                        <li key={item}>{item}</li>
                      ))}
                    </ul>
                  </div>
                ) : null}
              </div>
            ) : null}

            {Object.keys(seedProduct.specifications || {}).length > 0 && (() => {
              const entries = Object.entries(seedProduct.specifications);
              const visibleEntries = showAllSpecs ? entries : entries.slice(0, 6);
              return (
                <div className="space-y-2.5">
                  <div className="flex items-center justify-between gap-2">
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                      Verified Specifications
                    </h3>
                    {entries.length > 6 && (
                      <button
                        type="button"
                        onClick={() => setShowAllSpecs((prev) => !prev)}
                        className="inline-flex items-center gap-1 text-xs font-medium text-[#173D32] hover:underline"
                      >
                        {showAllSpecs ? (
                          <>
                            Show fewer <ChevronUp className="h-3.5 w-3.5" />
                          </>
                        ) : (
                          <>
                            Show all {entries.length} specifications <ChevronDown className="h-3.5 w-3.5" />
                          </>
                        )}
                      </button>
                    )}
                  </div>
                  <div className="grid gap-2 sm:grid-cols-2 lg:grid-cols-3">
                    {visibleEntries.map(([key, val]) => (
                      <div
                        key={key}
                        className="rounded-[10px] border border-[#E8ECE9] bg-[#FFFFFF] px-3 py-2 text-xs"
                      >
                        <span className="block capitalize text-[#68736E]">{key.replace(/_/g, " ")}</span>
                        <span className="font-medium text-[#17231F]">
                          {Array.isArray(val) ? val.join(", ") : String(val ?? "Not specified")}
                        </span>
                      </div>
                    ))}
                  </div>
                </div>
              );
            })()}

            {result.sibling_listings && result.sibling_listings.length > 0 && (
              <div className="space-y-2.5 border-t border-[#E8ECE9] pt-4">
                <h3 className="text-xs font-semibold uppercase tracking-wider text-[#68736E]">
                  Marketplace Comparison
                </h3>
                <div className="grid gap-3 sm:grid-cols-2">
                  {result.sibling_listings.map((item) => {
                    const isAmazon = item.marketplace === "amazon_in";
                    const marketplaceTitle = isAmazon ? "Amazon India" : "Flipkart";
                    const isUnverified =
                      !item.product_url ||
                      item.listing_kind === "marketplace_search_link_not_product_listing";
                    return (
                      <div
                        key={item.id}
                        className="flex flex-col justify-between rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3.5 text-xs"
                      >
                        <div className="space-y-1.5">
                          <div className="flex items-center justify-between gap-2">
                            <span className="font-semibold text-[#17231F]">{marketplaceTitle}</span>
                            <Badge variant={isUnverified ? "warning" : "default"}>
                              {isUnverified ? "Unverified listing" : "Snapshot"}
                            </Badge>
                          </div>
                          {isUnverified ? (
                            <p className="text-[#8A5A10]">
                              {isAmazon
                                ? "Amazon product listing not verified yet"
                                : "Listing URL not verified yet"}
                            </p>
                          ) : (
                            <div className="flex flex-wrap items-baseline gap-2">
                              <span className="text-sm font-semibold text-[#17231F]">
                                {formatInr(item.current_price)}
                              </span>
                              {item.rating != null && (
                                <span className="text-[#68736E]">· {item.rating}/5 rating</span>
                              )}
                            </div>
                          )}
                        </div>
                        {(item.product_url || item.search_url) && (
                          <a
                            href={(item.product_url || item.search_url) as string}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="mt-2.5 inline-flex items-center gap-1 font-medium text-[#173D32] underline-offset-4 hover:underline"
                          >
                            {item.product_url ? `Open on ${marketplaceTitle}` : `Search on ${marketplaceTitle}`}
                            <ExternalLink className="h-3 w-3" />
                          </a>
                        )}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        )}
      </CardContent>
    </Card>
  );
}
