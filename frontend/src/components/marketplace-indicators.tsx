"use client";

import React, { useCallback, useEffect, useState } from "react";
import { RefreshCw } from "lucide-react";
import { fetchMarketplaces } from "@/lib/api";
import type { ConnectorStatus, MarketplaceInfo } from "@/lib/marketplaces";

function statusPresentation(status: ConnectorStatus): {
  label: string;
  dotClass: string;
  pillClass: string;
} {
  if (status === "live") {
    return {
      label: "Live API",
      dotClass: "bg-[#25845C]",
      pillClass: "border-[#C7E3D2] bg-[#EAF4EE] text-[#173D32]",
    };
  }
  if (status === "credentials_required") {
    return {
      label: "Credentials required",
      dotClass: "bg-[#B7791F]",
      pillClass: "border-[#EBD8B5] bg-[#FBF7EE] text-[#8A5A10]",
    };
  }
  return {
    label: "Pending access",
    dotClass: "bg-[#9AA39E]",
    pillClass: "border-[#E8ECE9] bg-[#F7F8F7] text-[#68736E]",
  };
}

export function MarketplaceIndicators() {
  const [marketplaces, setMarketplaces] = useState<MarketplaceInfo[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [loading, setLoading] = useState(true);

  const loadMarketplaces = useCallback(async (signal?: AbortSignal) => {
    setLoading(true);
    setError(null);
    try {
      const data = await fetchMarketplaces(signal);
      setMarketplaces(data.marketplaces);
    } catch (err) {
      if (err instanceof DOMException && err.name === "AbortError") return;
      setError("Marketplace connector status is currently unreachable.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();
    void loadMarketplaces(controller.signal);
    return () => controller.abort();
  }, [loadMarketplaces]);

  if (loading) {
    return (
      <div
        aria-label="Loading supported marketplaces"
        className="flex flex-wrap items-center gap-2"
      >
        {Array.from({ length: 4 }).map((_, idx) => (
          <span
            key={idx}
            className="h-7 w-28 animate-pulse rounded-lg border border-[#E8ECE9] bg-[#F7F8F7]"
          />
        ))}
      </div>
    );
  }

  if (error || !marketplaces) {
    return (
      <div className="flex flex-wrap items-center gap-3 text-xs text-[#68736E]">
        <span>{error}</span>
        <button
          type="button"
          onClick={() => void loadMarketplaces()}
          className="inline-flex items-center gap-1 font-medium text-[#173D32] underline-offset-4 hover:underline"
        >
          <RefreshCw className="h-3 w-3" />
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-2">
        {marketplaces.map((mp) => {
          const meta = statusPresentation(mp.connector_status);
          return (
            <div
              key={mp.code}
              title={`${mp.integration_type}${mp.notes ? ` — ${mp.notes}` : ""}`}
              className={`inline-flex items-center gap-2 rounded-lg border px-2.5 py-1 text-xs ${meta.pillClass}`}
            >
              <span
                aria-hidden="true"
                className={`h-1.5 w-1.5 rounded-full ${meta.dotClass}`}
              />
              <span className="font-medium">{mp.name}</span>
              <span className="opacity-80">· {meta.label}</span>
            </div>
          );
        })}
      </div>
      <p className="text-xs text-[#68736E]">
        Marketplace support reflects live backend connector status. Pending connectors validate links without scraping storefronts.
      </p>
    </div>
  );
}
