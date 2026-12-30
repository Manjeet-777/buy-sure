import React from "react";
import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductVideosSection } from "@/components/analysis/product-videos-section";
import type { ProductResolveResponse, ProductVideosResponse } from "@/lib/marketplaces";

const BASE_RESULT: ProductResolveResponse = {
  resolved: true,
  status_code: "resolved_seed_database",
  message: "Matched product.",
  marketplace_code: "flipkart",
  marketplace_name: "Flipkart",
  external_product_id: "itmc61b40459dd98",
  normalized_url: "https://www.flipkart.com/apple-iphone-17-black-256-gb/p/itmc61b40459dd98",
  product_id: "mob-apple-iphone-17-256-black",
  product: {
    marketplace_code: "flipkart",
    marketplace_name: "Flipkart",
    external_product_id: "itmc61b40459dd98",
    canonical_url: "https://www.flipkart.com/apple-iphone-17-black-256-gb/p/itmc61b40459dd98",
    title: "Apple iPhone 17 256GB (Black)",
    brand: "Apple",
    image_urls: [],
    key_specs: [],
    offers: [],
  },
  provenance: {
    data_source: "cached",
    connector_status: "disabled",
    retrieved_at: "2026-12-29T00:00:00Z",
    provider_name: "BuySure Sample Database (seed_v2)",
  },
  seed_product: {
    id: "mob-apple-iphone-17-256-black",
    category: "mobile_phone",
    brand: "Apple",
    model: "iPhone 17",
    name: "Apple iPhone 17 256GB (Black)",
    specifications: {},
    editorial: {},
    source_urls: [],
    source_records: [],
  },
};

describe("ProductVideosSection", () => {
  it("renders Watch Before You Buy with category pills, embedded player (autoplay=0), and Show More", () => {
    const videos = Array.from({ length: 7 }, (_, i) => ({
      video_id: `vid_${i}`,
      title: `Apple iPhone 17 Review Part ${i + 1}`,
      description: "Detailed video review",
      channel_title: "Tech India",
      thumbnail_url: `https://i.ytimg.com/vi/vid_${i}/hqdefault.jpg`,
      published_at: "2026-11-01T00:00:00Z",
      duration: "10:15",
      view_count: 150000,
      embeddable: true,
      video_url: `https://www.youtube.com/watch?v=vid_${i}`,
      search_category: i === 0 ? "unboxing" : "full_review",
      relevance_match: "exact_model",
      retrieved_at: "2026-12-30T10:00:00Z",
    }));

    const payload: ProductVideosResponse = {
      product_id: "mob-apple-iphone-17-256-black",
      product_name: "Apple iPhone 17",
      category: "mobile_phone",
      source: "YouTube",
      status: "success",
      message: "Found 7 relevant YouTube video(s).",
      cached: false,
      fallback_search_url: "https://www.youtube.com/results?search_query=Apple+iPhone+17+unboxing+review",
      categories: ["unboxing", "full_review"],
      videos: {
        unboxing: [videos[0]],
        full_review: videos.slice(1),
      },
      total_videos: 7,
      last_updated: "2026-12-30T10:00:00Z",
    };

    render(<ProductVideosSection result={BASE_RESULT} initialData={payload} />);

    expect(screen.getByText("Watch Before You Buy")).toBeInTheDocument();
    expect(screen.getByText("Unboxing (1)")).toBeInTheDocument();
    expect(screen.getByText("Full Review (6)")).toBeInTheDocument();
    expect(screen.getByText("Show more (1 more)")).toBeInTheDocument();

    // Expand Show More
    fireEvent.click(screen.getByText("Show more (1 more)"));
    expect(screen.getByText("Apple iPhone 17 Review Part 7")).toBeInTheDocument();

    // Play opens privacy-enhanced embed with autoplay=0
    const playButtons = screen.getAllByRole("button", { name: /Play/i });
    fireEvent.click(playButtons[0]);
    const iframe = screen.getByTitle("Apple iPhone 17 Review Part 1") as HTMLIFrameElement;
    expect(iframe.src).toContain("https://www.youtube-nocookie.com/embed/vid_0");
    expect(iframe.src).toContain("autoplay=0");
  });

  it("renders playback fallback when video embeddable is false", () => {
    const payload: ProductVideosResponse = {
      product_id: "mob-apple-iphone-17-256-black",
      product_name: "Apple iPhone 17",
      category: "mobile_phone",
      source: "YouTube",
      status: "success",
      message: "Found 1 video.",
      cached: false,
      fallback_search_url: "https://www.youtube.com/results?search_query=Apple+iPhone+17",
      categories: ["unboxing"],
      videos: {
        unboxing: [
          {
            video_id: "vid_restricted",
            title: "Apple iPhone 17 Restricted Embed",
            description: "",
            channel_title: "Creator",
            embeddable: false,
            video_url: "https://www.youtube.com/watch?v=vid_restricted",
            search_category: "unboxing",
            relevance_match: "exact_model",
            retrieved_at: "2026-12-30T10:00:00Z",
          },
        ],
      },
      total_videos: 1,
      last_updated: "2026-12-30T10:00:00Z",
    };

    render(<ProductVideosSection result={BASE_RESULT} initialData={payload} />);
    fireEvent.click(screen.getByRole("button", { name: /Play/i }));
    expect(screen.getByText(/Embedded playback is restricted for this video/i)).toBeInTheDocument();
  });

  it("renders missing API key state with canonical YouTube search fallback", () => {
    const payload: ProductVideosResponse = {
      product_id: "mob-apple-iphone-17-256-black",
      product_name: "Apple iPhone 17",
      category: "mobile_phone",
      source: "YouTube",
      status: "missing_api_key",
      message: "YouTube discovery setup required. Configure YOUTUBE_API_KEY on the backend.",
      cached: false,
      fallback_search_url: "https://www.youtube.com/results?search_query=Apple+iPhone+17+unboxing+review",
      categories: ["unboxing"],
      videos: { unboxing: [] },
      total_videos: 0,
      last_updated: "2026-12-30T10:00:00Z",
    };

    render(<ProductVideosSection result={BASE_RESULT} initialData={payload} />);
    expect(screen.getByText("YouTube discovery setup required.")).toBeInTheDocument();
    expect(screen.getByRole("link", { name: /Search on YouTube/i })).toHaveAttribute(
      "href",
      "https://www.youtube.com/results?search_query=Apple+iPhone+17+unboxing+review"
    );
  });
});
