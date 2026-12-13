import React from "react";
import { ExternalLink, Info, PackageCheck, PackageX, Tag } from "lucide-react";
import type { ConnectorStatus, ProductResolveResponse } from "@/lib/marketplaces";
import { formatInr, formatUtcTimestamp } from "@/lib/utils";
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

export function ProductOverview({ result }: { result: ProductResolveResponse }) {
  const product = result.product;
  const statusMeta = connectorBadge(result.provenance.connector_status);
  const effectivePrice =
    product?.price?.special_price ?? product?.price?.selling_price ?? null;

  return (
    <Card>
      <CardContent className="space-y-5">
        <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[#E8ECE9] pb-4">
          <div className="flex flex-wrap items-center gap-2">
            <Badge variant="brand">{result.marketplace_name}</Badge>
            <Badge variant={statusMeta.variant}>{statusMeta.label}</Badge>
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

        <div className="grid gap-6 sm:grid-cols-[160px_1fr]">
          <div className="flex h-40 w-full items-center justify-center rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3 sm:w-40">
            {product?.image_urls?.[0] ? (
              // eslint-disable-next-line @next/next/no-img-element
              <img
                src={product.image_urls[0]}
                alt={product.title || "Product image"}
                width={144}
                height={144}
                loading="lazy"
                className="max-h-36 w-auto object-contain"
              />
            ) : (
              <span className="text-center text-xs text-[#68736E]">
                Product image unavailable
              </span>
            )}
          </div>

          <div className="flex flex-col justify-between space-y-4">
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
                <p className="text-xs text-[#68736E]">{product.category_path}</p>
              )}
            </div>

            {product?.price ? (
              <div className="flex flex-wrap items-baseline gap-3 rounded-[12px] border border-[#C7E3D2] bg-[#EAF4EE] px-4 py-3">
                <span className="text-2xl font-semibold tracking-tight text-[#17231F]">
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

            <div className="flex flex-wrap items-center justify-between gap-2 pt-1 text-xs text-[#68736E]">
              <span className="max-w-full truncate font-mono">
                {result.normalized_url}
              </span>
              <a
                href={result.normalized_url}
                target="_blank"
                rel="noopener noreferrer"
                className="inline-flex shrink-0 items-center gap-1 font-medium text-[#173D32] underline-offset-4 hover:underline"
              >
                View on {result.marketplace_name}
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
            </div>
          </div>
        </div>
      </CardContent>
    </Card>
  );
}
