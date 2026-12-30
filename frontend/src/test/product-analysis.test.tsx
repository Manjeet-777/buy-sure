import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductAnalysisView } from "@/components/analysis/product-analysis-dashboard";
import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";
import type { ProductResolveResponse } from "@/lib/marketplaces";
import { normalizeStringList } from "@/lib/utils";

describe("ProductAnalysisView", () => {
  it("renders honest unavailable catalog state, INSUFFICIENT DATA, and empty evidence states", () => {
    const unavailableResult: ProductResolveResponse = {
      resolved: false,
      status_code: "credentials_required",
      message: "Flipkart Affiliate API credentials are not configured.",
      marketplace_code: "flipkart",
      marketplace_name: "Flipkart",
      external_product_id: "MOBSAMPLE00001",
      normalized_url: "https://www.flipkart.com/sample/p/itm1?pid=MOBSAMPLE00001",
      product: null,
      provenance: {
        data_source: "unavailable",
        connector_status: "credentials_required",
        retrieved_at: "2026-12-08T16:50:00Z",
        provider_name: "Flipkart Affiliate API v1.0",
      },
    };

    render(<ProductAnalysisView result={unavailableResult} />);

    expect(
      screen.getByText(/Catalog & price data unavailable/i)
    ).toBeInTheDocument();
    expect(screen.getAllByText("INSUFFICIENT DATA").length).toBeGreaterThan(0);
    expect(screen.getByText("Honest Review Analysis")).toBeInTheDocument();
    expect(screen.getByText("Product Pros & Cons")).toBeInTheDocument();
  });

  it("renders live catalog metadata and backend recommendation with calibrated confidence only", () => {
    const liveResult: ProductResolveResponse = {
      resolved: true,
      status_code: "resolved_live",
      message: "Resolved live product metadata.",
      marketplace_code: "flipkart",
      marketplace_name: "Flipkart",
      external_product_id: "MOBLIVE123456",
      normalized_url: "https://www.flipkart.com/phone/p/itm1?pid=MOBLIVE123456",
      product: {
        marketplace_code: "flipkart",
        marketplace_name: "Flipkart",
        external_product_id: "MOBLIVE123456",
        canonical_url: "https://www.flipkart.com/phone/p/itm1?pid=MOBLIVE123456",
        title: "Live Verified Smartphone",
        brand: "RealBrand",
        description: "Authorized catalog description.",
        category_path: "Mobiles",
        image_urls: ["https://img.fkcdn.com/image/sample.jpeg"],
        key_specs: ["8 GB RAM", "5000 mAh Battery"],
        offers: ["5% cashback on select cards"],
        price: {
          currency: "INR",
          selling_price: "24999.00",
          special_price: "22999.00",
          mrp: "27999.00",
          discount_percentage: 18,
        },
        in_stock: true,
        cod_available: true,
      },
      provenance: {
        data_source: "live_api",
        connector_status: "live",
        retrieved_at: "2026-12-08T16:50:00Z",
        provider_name: "Flipkart Affiliate API v1.0",
      },
      recommendation: {
        decision: "WAIT FOR BETTER PRICE",
        explanation: "Backend-supplied pricing signal suggests waiting.",
        confidence: 0.78,
        confidence_calibrated: true,
      },
    };

    render(<ProductAnalysisView result={liveResult} />);

    expect(screen.getByText("Live Verified Smartphone")).toBeInTheDocument();
    expect(screen.getByText("RealBrand")).toBeInTheDocument();
    expect(screen.getAllByText("WAIT FOR BETTER PRICE").length).toBeGreaterThan(0);
    expect(screen.getByText(/Calibrated confidence: 78%/i)).toBeInTheDocument();
    expect(screen.getByText("8 GB RAM")).toBeInTheDocument();
    expect(screen.getAllByText("live_api").length).toBeGreaterThan(0);
  });

  it("hides confidence when backend confidence is not marked calibrated", () => {
    const uncalibratedResult: ProductResolveResponse = {
      resolved: true,
      status_code: "resolved_live",
      message: "Resolved live product metadata.",
      marketplace_code: "flipkart",
      marketplace_name: "Flipkart",
      external_product_id: "MOBLIVE123456",
      normalized_url: "https://www.flipkart.com/phone/p/itm1?pid=MOBLIVE123456",
      product: null,
      provenance: {
        data_source: "live_api",
        connector_status: "live",
        retrieved_at: "2026-12-08T16:50:00Z",
        provider_name: "Flipkart Affiliate API v1.0",
      },
      recommendation: {
        decision: "INSUFFICIENT DATA",
        explanation: "Insufficient multi-source evidence.",
        confidence: 0.42,
        confidence_calibrated: false,
      },
    };

    render(<ProductAnalysisView result={uncalibratedResult} />);
    expect(screen.queryByText(/Calibrated confidence/i)).not.toBeInTheDocument();
  });

  it("renders seed_database product analysis with explicit DEMO, snapshot, and Amazon unverified labels", () => {
    const seedResult: ProductResolveResponse = {
      resolved: true,
      status_code: "resolved_seed_database",
      message: "Matched exact Flipkart product listing in BuySure sample database.",
      marketplace_code: "flipkart",
      marketplace_name: "Flipkart",
      external_product_id: "itm351e5b1fba4c1",
      normalized_url: "https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1",
      resolution_source: "seed_database",
      data_mode: "sample_database",
      is_live: false,
      listing_status: "historical_marketplace_snapshot_not_live",
      product_id: "mob-samsung-f07-4-64",
      listing_id: "fk-mob-samsung-f07-4-64",
      product: {
        marketplace_code: "flipkart",
        marketplace_name: "Flipkart",
        external_product_id: "itm351e5b1fba4c1",
        canonical_url: "https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1",
        title: "Samsung Galaxy F07 (4GB / 64GB, Green)",
        brand: "Samsung",
        description: "Budget 4G smartphone with 6.7-inch 90Hz display.",
        category_path: "mobile",
        image_urls: [],
        key_specs: ["Ram: 4 GB"],
        offers: [],
        price: {
          currency: "INR",
          selling_price: "7499.00",
          mrp: "9999.00",
          discount_percentage: 25,
        },
        in_stock: true,
      },
      provenance: {
        data_source: "cached",
        connector_status: "disabled",
        retrieved_at: "2026-04-12T00:00:00Z",
        provider_name: "BuySure Sample Database (seed_v2)",
      },
      recommendation: {
        decision: "INSUFFICIENT DATA",
        explanation: "Insufficient live price history or verified reviews.",
        reasons: ["Catalog specifications available."],
      },
      seed_product: {
        id: "mob-samsung-f07-4-64",
        category: "mobile",
        brand: "Samsung",
        model: "Galaxy F07",
        name: "Samsung Galaxy F07 (4GB / 64GB, Green)",
        variant: "4GB RAM / 64GB Storage / Green",
        description: "Budget 4G smartphone with 6.7-inch 90Hz display.",
        description_type: "editorial_summary_from_specifications",
        specifications: { ram: "4 GB", storage: "64 GB" },
        editorial: {
          best_for: ["Basic calls and UPI"],
          not_ideal_for: ["Heavy gaming"],
          strengths_from_specifications: ["Expandable storage"],
          tradeoffs_from_specifications: ["4G only"],
        },
        source_urls: ["https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1"],
        source_records: [
          {
            id: "src-1",
            title: "Flipkart listing snapshot",
            url: "https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1",
          },
        ],
        image_info: { url: null, fallback_label: "Mobile placeholder" },
      },
      seed_listing: {
        id: "fk-mob-samsung-f07-4-64",
        product_id: "mob-samsung-f07-4-64",
        marketplace: "flipkart",
        country: "IN",
        currency: "INR",
        product_url: "https://www.flipkart.com/samsung-galaxy-f07-green-64-gb/p/itm351e5b1fba4c1",
        current_price: "7499.00",
        mrp: "9999.00",
        discount_percent: 25,
        rating: "4.3",
        rating_count: 1412,
        written_review_count: 72,
        availability_status: "in_stock",
        checked_at: "2026-04-12T00:00:00Z",
      },
      sibling_listings: [
        {
          id: "amz-mob-samsung-f07-4-64",
          product_id: "mob-samsung-f07-4-64",
          marketplace: "amazon_in",
          country: "IN",
          currency: "INR",
          product_url: null,
          search_url: "https://www.amazon.in/s?k=Samsung+Galaxy+F07",
          listing_kind: "marketplace_search_link_not_product_listing",
          data_status: "awaiting_authorized_amazon_access",
        },
      ],
      sourced_reviews: [
        {
          id: "rev-1",
          review_text: "Smooth 90Hz display for daily tasks.",
          is_synthetic: false,
          display_label: "Paraphrased sourced summary",
          quoted_verbatim: false,
          source_url: "https://example.com/review",
          topic_tags: ["display"],
        },
      ],
      demo_reviews: [
        {
          id: "demo-1",
          review_text: "Sample DEMO test review for UI.",
          review_rating: "4",
          is_synthetic: true,
          display_label: "DEMO",
          quoted_verbatim: false,
          topic_tags: ["battery"],
        },
      ],
      demo_price_history: [
        {
          observed_at: "2026-03-01T00:00:00Z",
          price: "7999.00",
          currency: "INR",
          is_synthetic: true,
          display_label: "Illustrative demo history",
          warning: "Synthetic illustrative history for UI demonstration only.",
        },
      ],
    };

    render(<ProductAnalysisView result={seedResult} />);
    expect(screen.getByText("Sample data · Database-backed")).toBeInTheDocument();
    expect(screen.getByText(/Flipkart snapshot · 2026-04-12/i)).toBeInTheDocument();
    expect(screen.getByText("Customer rating")).toBeInTheDocument();
    expect(screen.getByText("Number of ratings")).toBeInTheDocument();
    expect(screen.getByText("Written reviews")).toBeInTheDocument();
    expect(screen.getByText("Honest Review Analysis")).toBeInTheDocument();
    expect(screen.getByText("Customer Feedback")).toBeInTheDocument();
    expect(screen.getByText("Product Pros & Cons")).toBeInTheDocument();
    expect(screen.getByText("Illustrative demo history")).toBeInTheDocument();
    expect(screen.queryByText("Synthetic DEMO reviews")).not.toBeInTheDocument();
    expect(screen.queryByText("DEMO")).not.toBeInTheDocument();
    expect(screen.getAllByText(/Amazon product listing not verified yet/i).length).toBeGreaterThan(0);
  });

  it("normalizes editorial list fields across array, string, JSON-array, null, missing, and unexpected values without crashing", () => {
    expect(normalizeStringList(["A", " B "])).toEqual(["A", "B"]);
    expect(normalizeStringList("Single string")).toEqual(["Single string"]);
    expect(normalizeStringList('["JSON one", "JSON two"]')).toEqual(["JSON one", "JSON two"]);
    expect(normalizeStringList(null)).toEqual([]);
    expect(normalizeStringList(undefined)).toEqual([]);
    expect(normalizeStringList({ unexpected: true })).toEqual([]);
    expect(normalizeStringList(true)).toEqual([]);

    const malformedEditorialResult = {
      resolved: true,
      status_code: "resolved_seed_database",
      message: "Matched exact Flipkart product listing in BuySure sample database.",
      marketplace_code: "flipkart",
      marketplace_name: "Flipkart",
      external_product_id: "itmc44c10000ad95",
      normalized_url: "https://www.flipkart.com/logitech-g102/p/itmc44c10000ad95",
      resolution_source: "seed_database",
      product: {
        marketplace_code: "flipkart",
        marketplace_name: "Flipkart",
        external_product_id: "itmc44c10000ad95",
        canonical_url: "https://www.flipkart.com/logitech-g102/p/itmc44c10000ad95",
        title: "Logitech G102 Light Sync",
        brand: "Logitech",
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
        id: "mouse-logitech-g102-lightsync",
        category: "mouse",
        brand: "Logitech",
        model: "G102",
        name: "Logitech G102 Light Sync",
        specifications: {},
        editorial: {
          best_for: "PC gaming and users who want programmable buttons",
          not_ideal_for: '["Cable-free setups", "Silent office clicks"]',
          strengths_from_specifications: ["Up to 8,000 DPI"],
          tradeoffs_from_specifications: null,
        },
        source_urls: [],
        source_records: [],
      },
    } as unknown as ProductResolveResponse;

    render(<ProductAnalysisView result={malformedEditorialResult} />);
    expect(screen.getAllByText("PC gaming and users who want programmable buttons").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Cable-free setups").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Silent office clicks").length).toBeGreaterThan(0);
    expect(screen.getAllByText("Up to 8,000 DPI").length).toBeGreaterThan(0);
  });

  it("renders Footer with Developed by Manjeet credit and Navbar navigation", () => {
    render(
      <>
        <Navbar />
        <Footer />
      </>
    );
    expect(screen.getByText("Developed by Manjeet")).toBeInTheDocument();
    expect(screen.getByRole("navigation", { name: "Primary navigation" })).toBeInTheDocument();
  });
});
