import React from "react";
import { render, screen } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { ProductAnalysisView } from "@/components/analysis/product-analysis-dashboard";
import type { ProductResolveResponse } from "@/lib/marketplaces";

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
    expect(screen.getAllByText("Evidence not available yet.").length).toBeGreaterThan(0);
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
});
