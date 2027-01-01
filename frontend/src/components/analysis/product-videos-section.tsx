"use client";

import React, { useEffect, useMemo, useState } from "react";
import { ExternalLink, Play, Video, X } from "lucide-react";
import { fetchProductVideos } from "@/lib/api";
import type {
  ProductResolveResponse,
  ProductVideosResponse,
  YouTubeVideoItem,
} from "@/lib/marketplaces";
import { formatUtcTimestamp } from "@/lib/utils";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { EvidenceSection } from "@/components/analysis/evidence-section";

const CATEGORY_LABELS: Record<string, string> = {
  all: "All Videos",
  unboxing: "Unboxing",
  full_review: "Full Review",
  camera_test: "Camera Test",
  battery_test: "Battery Test",
  gaming_performance: "Gaming & Performance",
  long_term_review: "Long-Term Review",
  benchmarks: "CPU/GPU Benchmarks",
  thermals_build: "Thermals & Build",
  display_review: "Display Review",
  productivity: "Productivity",
  gaming: "Gaming",
  stylus_accessories: "Stylus & Accessories",
  ergonomics: "Ergonomics",
  sensor_dpi_test: "Sensor & DPI",
  long_term_usage: "Long-Term Usage",
  display_colour: "Display & Colour",
  refresh_rate_test: "Refresh Rate",
  connectivity_ergonomics: "Connectivity & Ergonomics",
  performance_tests: "Performance Test",
};

function formatCategoryLabel(key: string): string {
  return CATEGORY_LABELS[key] || key.replace(/_/g, " ").replace(/\b\w/g, (c) => c.toUpperCase());
}

function formatViewCount(count: number | null | undefined): string | null {
  if (count === null || count === undefined) return null;
  if (count >= 1_000_000) return `${(count / 1_000_000).toFixed(1)}M views`;
  if (count >= 1_000) return `${(count / 1_000).toFixed(1)}K views`;
  return `${count.toLocaleString("en-IN")} views`;
}

function formatPublishedDate(iso: string | null | undefined): string | null {
  if (!iso) return null;
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return null;
  return d.toLocaleDateString("en-IN", { year: "numeric", month: "short", day: "numeric" });
}

function buildCanonicalFallbackSearchUrl(result: ProductResolveResponse): string {
  const brand = result.seed_product?.brand || result.product?.brand || "";
  const model = result.seed_product?.model || result.product?.title || "product";
  const query = [brand, model, "unboxing review"].filter(Boolean).join(" ").trim();
  return `https://www.youtube.com/results?search_query=${encodeURIComponent(query)}`;
}

export function ProductVideosSection({
  result,
  initialData,
}: {
  result: ProductResolveResponse;
  initialData?: ProductVideosResponse | null;
}) {
  const productId = result.product_id || result.seed_product?.id || null;
  const [data, setData] = useState<ProductVideosResponse | null>(initialData ?? null);
  const [loading, setLoading] = useState<boolean>(Boolean(productId && !initialData));
  const [fetchError, setFetchError] = useState<boolean>(false);
  const [selectedCategory, setSelectedCategory] = useState<string>("all");
  const [showAll, setShowAll] = useState<boolean>(false);
  const [activeVideo, setActiveVideo] = useState<YouTubeVideoItem | null>(null);
  const [embedError, setEmbedError] = useState<boolean>(false);

  useEffect(() => {
    if (initialData !== undefined) {
      setData(initialData);
      setLoading(false);
      return;
    }
    if (!productId) {
      setLoading(false);
      return;
    }

    const controller = new AbortController();
    setLoading(true);
    setFetchError(false);

    fetchProductVideos(productId, controller.signal)
      .then((res) => {
        setData(res);
      })
      .catch((err) => {
        if (!controller.signal.aborted && err?.name !== "AbortError") {
          setFetchError(true);
        }
      })
      .finally(() => {
        if (!controller.signal.aborted) {
          setLoading(false);
        }
      });

    return () => controller.abort();
  }, [productId, initialData]);

  const categories = useMemo(() => {
    if (!data) return [];
    return data.categories.filter((c) => (data.videos[c] ?? []).length > 0);
  }, [data]);

  const allVideos = useMemo(() => {
    if (!data) return [];
    if (selectedCategory === "all") {
      return Object.values(data.videos).flat();
    }
    return data.videos[selectedCategory] ?? [];
  }, [data, selectedCategory]);

  const visibleVideos = showAll ? allVideos : allVideos.slice(0, 6);
  const fallbackUrl = data?.fallback_search_url || buildCanonicalFallbackSearchUrl(result);

  return (
    <EvidenceSection
      title="Watch Before You Buy"
      subtitle="Explore real-world unboxing, detailed reviews and product demonstrations."
      sourceLabel={
        loading
          ? "Finding videos..."
          : data?.total_videos
            ? `YouTube · ${data.total_videos} video(s)`
            : "YouTube"
      }
      retrievedAt={data?.last_updated ? formatUtcTimestamp(data.last_updated) : undefined}
    >
      {loading && (
        <div className="space-y-3">
          <p className="text-xs font-medium text-[#68736E]">Finding relevant videos...</p>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {[1, 2, 3].map((idx) => (
              <div
                key={idx}
                className="animate-pulse rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-3"
              >
                <div className="aspect-video w-full rounded-[8px] bg-[#E8ECE9]" />
                <div className="mt-3 h-3.5 w-3/4 rounded bg-[#E8ECE9]" />
                <div className="mt-2 h-3 w-1/2 rounded bg-[#E8ECE9]" />
              </div>
            ))}
          </div>
        </div>
      )}

      {!loading && fetchError && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-xs">
          <div className="space-y-1">
            <p className="font-medium text-[#17231F]">Video discovery is temporarily unavailable.</p>
            <p className="text-[#68736E]">
              You can still search YouTube directly for unboxing and review videos of this model.
            </p>
          </div>
          <a
            href={fallbackUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 font-medium text-[#173D32] underline-offset-4 hover:underline"
          >
            Search on YouTube
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      )}

      {!loading && !fetchError && !productId && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-xs">
          <div className="space-y-1">
            <p className="font-medium text-[#17231F]">No exact-product videos were found.</p>
            <p className="text-[#68736E]">
              YouTube video discovery requires a resolved canonical product record.
            </p>
          </div>
          <a
            href={fallbackUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 font-medium text-[#173D32] underline-offset-4 hover:underline"
          >
            Search on YouTube
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      )}

      {!loading && !fetchError && data && data.total_videos === 0 && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-[12px] border border-[#E8ECE9] bg-[#F7F8F7] p-4 text-xs">
          <div className="space-y-1">
            <p className="font-medium text-[#17231F]">
              {data.status === "missing_api_key"
                ? "YouTube discovery setup required."
                : data.status === "quota_exceeded" || data.status === "api_unavailable"
                  ? "Video discovery is temporarily unavailable."
                  : "No exact-product videos were found."}
            </p>
            <p className="text-[#68736E]">{data.message}</p>
          </div>
          <a
            href={fallbackUrl}
            target="_blank"
            rel="noopener noreferrer"
            className="inline-flex items-center gap-1.5 font-medium text-[#173D32] underline-offset-4 hover:underline"
          >
            Search on YouTube
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      )}

      {!loading && !fetchError && data && data.total_videos > 0 && (
        <div className="space-y-4">
          {data.status === "partial" && (
            <p className="rounded-[10px] border border-[#EBD8B5] bg-[#FBF7EE] px-3 py-2 text-xs text-[#8A5A10]">
              Some video categories are unavailable right now. Showing verified matches found.
            </p>
          )}

          {/* Category-aware filter pills */}
          <div className="flex max-w-full items-center gap-2 overflow-x-auto pb-1">
            <button
              type="button"
              onClick={() => {
                setSelectedCategory("all");
                setShowAll(false);
              }}
              className={`min-h-[34px] shrink-0 rounded-full px-3.5 py-1 text-xs font-medium transition-colors ${
                selectedCategory === "all"
                  ? "bg-[#1D4ED8] text-white shadow-sm"
                  : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#475569] hover:border-[#BFDBFE] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
              }`}
            >
              All ({data.total_videos})
            </button>
            {categories.map((catKey) => (
              <button
                key={catKey}
                type="button"
                onClick={() => {
                  setSelectedCategory(catKey);
                  setShowAll(false);
                }}
                className={`min-h-[34px] shrink-0 rounded-full px-3.5 py-1 text-xs font-medium transition-colors ${
                  selectedCategory === catKey
                    ? "bg-[#1D4ED8] text-white shadow-sm"
                    : "border border-[#E2E8F0] bg-[#F8FAFC] text-[#475569] hover:border-[#BFDBFE] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
                }`}
              >
                {formatCategoryLabel(catKey)} ({(data.videos[catKey] ?? []).length})
              </button>
            ))}
          </div>

          {/* Embedded YouTube Player (Privacy-Enhanced, Autoplay Disabled) */}
          {activeVideo && (
            <div className="rounded-[12px] border border-[#C7E3D2] bg-[#F7F8F7] p-4">
              <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                <div className="space-y-0.5">
                  <p className="text-sm font-semibold text-[#17231F]">{activeVideo.title}</p>
                  <p className="text-xs text-[#68736E]">
                    {activeVideo.channel_title} · Source: YouTube
                  </p>
                </div>
                <div className="flex items-center gap-2">
                  <a
                    href={activeVideo.video_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 text-xs font-medium text-[#173D32] underline-offset-4 hover:underline"
                  >
                    Open on YouTube
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                  <Button
                    type="button"
                    variant="secondary"
                    size="sm"
                    onClick={() => {
                      setActiveVideo(null);
                      setEmbedError(false);
                    }}
                    aria-label="Close video player"
                  >
                    <X className="h-3.5 w-3.5" />
                    Close
                  </Button>
                </div>
              </div>

              {embedError || activeVideo.embeddable === false ? (
                <div className="flex flex-wrap items-center justify-between gap-3 rounded-[10px] border border-[#EBD8B5] bg-[#FBF7EE] p-4 text-xs text-[#8A5A10]">
                  <span>
                    Embedded playback is restricted for this video. Watch directly on YouTube instead.
                  </span>
                  <a
                    href={activeVideo.video_url}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="inline-flex items-center gap-1 font-medium text-[#173D32] underline-offset-4 hover:underline"
                  >
                    Open on YouTube
                    <ExternalLink className="h-3.5 w-3.5" />
                  </a>
                </div>
              ) : (
                <div className="aspect-video w-full overflow-hidden rounded-[10px] border border-[#E8ECE9] bg-black">
                  <iframe
                    src={`https://www.youtube-nocookie.com/embed/${encodeURIComponent(activeVideo.video_id)}?autoplay=0&rel=0`}
                    title={activeVideo.title}
                    className="h-full w-full"
                    allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture"
                    allowFullScreen
                    onError={() => setEmbedError(true)}
                  />
                </div>
              )}
            </div>
          )}

          {/* Responsive Cards: 1-col stacked on mobile, horizontal carousel on desktop */}
          <div className="grid grid-cols-1 gap-4 md:flex md:snap-x md:overflow-x-auto md:pb-2">
            {visibleVideos.map((video) => {
              const viewsLabel = formatViewCount(video.view_count);
              const dateLabel = formatPublishedDate(video.published_at);
              return (
                <article
                  key={video.video_id}
                  className="group flex min-w-0 flex-col justify-between rounded-[14px] border border-[#E2E8F0] bg-white p-3 shadow-sm transition-all duration-200 hover:border-[#93C5FD] hover:shadow-md md:w-[300px] md:shrink-0 md:snap-start"
                >
                  <div>
                    <div className="relative aspect-video w-full overflow-hidden rounded-[10px] border border-[#E2E8F0] bg-[#F8FAFC]">
                      {video.thumbnail_url ? (
                        // eslint-disable-next-line @next/next/no-img-element
                        <img
                          src={video.thumbnail_url}
                          alt={video.title}
                          loading="lazy"
                          className="h-full w-full object-cover transition-transform duration-200 group-hover:scale-[1.03]"
                        />
                      ) : (
                        <div className="flex h-full w-full items-center justify-center text-[#68736E]">
                          <Video className="h-6 w-6" />
                        </div>
                      )}
                      {video.duration && (
                        <span className="absolute bottom-1.5 right-1.5 rounded bg-black/80 px-1.5 py-0.5 font-mono text-[10px] font-medium text-white">
                          {video.duration}
                        </span>
                      )}
                    </div>

                    <div className="mt-2.5 flex flex-wrap items-center gap-1.5">
                      <Badge variant="default" className="text-[10px]">
                        {formatCategoryLabel(video.search_category)}
                      </Badge>
                      {video.relevance_match === "related_variant" && (
                        <Badge variant="warning" className="text-[10px]">
                          Related variant
                        </Badge>
                      )}
                    </div>

                    <h3 className="mt-2 line-clamp-2 text-xs font-semibold leading-snug text-[#17231F]">
                      {video.title}
                    </h3>
                    <p className="mt-1 text-[11px] font-medium text-[#42504A]">
                      {video.channel_title}
                    </p>
                    <p className="mt-0.5 text-[11px] text-[#68736E]">
                      {[viewsLabel, dateLabel, "YouTube"].filter(Boolean).join(" · ")}
                    </p>
                    {video.variant_note && (
                      <p className="mt-1 text-[10px] text-[#8A5A10]">{video.variant_note}</p>
                    )}
                  </div>

                  <div className="mt-3 flex items-center justify-between gap-2 border-t border-[#E8ECE9] pt-2.5">
                    <Button
                      type="button"
                      size="sm"
                      variant="secondary"
                      onClick={() => {
                        setEmbedError(false);
                        setActiveVideo(video);
                      }}
                    >
                      <Play className="h-3 w-3" />
                      Play
                    </Button>
                    <a
                      href={video.video_url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="inline-flex items-center gap-1 text-[11px] font-medium text-[#173D32] underline-offset-4 hover:underline"
                    >
                      Open on YouTube
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  </div>
                </article>
              );
            })}
          </div>

          {allVideos.length > 6 && (
            <div className="flex justify-center pt-1">
              <Button
                type="button"
                variant="secondary"
                size="sm"
                onClick={() => setShowAll((prev) => !prev)}
              >
                {showAll ? "Show fewer videos" : `Show more (${allVideos.length - 6} more)`}
              </Button>
            </div>
          )}
        </div>
      )}
    </EvidenceSection>
  );
}
