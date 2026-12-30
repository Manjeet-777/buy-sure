import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { CatalogDiscoverySection } from "@/components/catalog-discovery-section";
import { CuratedProductDashboard } from "@/components/catalog/curated-product-dashboard";
import { ProductComparisonView } from "@/components/compare/product-comparison-view";
import { PreferenceRecommendView } from "@/components/recommend/preference-recommend-view";

vi.mock("next/navigation", () => ({
  useSearchParams: () => new URLSearchParams(""),
}));

describe("Phase 4 Dashboard & Intelligence Views", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders curated catalogue discovery and handles category filter", async () => {
    const fetchMock = vi.spyOn(globalThis, "fetch").mockResolvedValue(
      new Response(
        JSON.stringify({
          total: 1,
          products: [
            {
              id: "lg-ultragear-27gn800-b-27",
              brand: "LG",
              model: "UltraGear 27GN800-B",
              variant: "27-inch QHD 144Hz IPS",
              category: "Monitors",
              subcategory: "Gaming / QHD",
              manufacturer_url: "https://www.lg.com/in",
              specifications: { key_specs: ["27-inch QHD 144Hz IPS"] },
              source_urls: ["https://www.lg.com/in"],
              image_references: [],
              alternative_product_ids: [],
              video_references: [],
              provenance_label: "VERIFIED_PRODUCT_INFORMATION",
              verification_status: "manufacturer_verified",
              last_verified_at: "2026-12-29T00:00:00Z",
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<CatalogDiscoverySection />);
    await waitFor(() => {
      expect(screen.getByText("UltraGear 27GN800-B")).toBeInTheDocument();
    });

    fireEvent.click(screen.getByRole("tab", { name: "Monitors" }));
    await waitFor(() => {
      expect(fetchMock).toHaveBeenCalledTimes(2);
    });
  });

  it("renders CuratedProductDashboard with provenance badges and empty video/price states", async () => {
    vi.spyOn(globalThis, "fetch")
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            id: "lg-ultragear-27gn800-b-27",
            brand: "LG",
            model: "UltraGear 27GN800-B",
            variant: "27-inch QHD 144Hz IPS",
            category: "Monitors",
            subcategory: "Gaming / QHD",
            manufacturer_url: "https://www.lg.com/in",
            specifications: { panel_type: "IPS", key_specs: ["144Hz QHD IPS"] },
            source_urls: ["https://www.lg.com/in"],
            image_references: [],
            alternative_product_ids: [],
            video_references: [],
            provenance_label: "VERIFIED_PRODUCT_INFORMATION",
            verification_status: "manufacturer_verified",
            last_verified_at: "2026-12-29T00:00:00Z",
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            product_id: "lg-ultragear-27gn800-b-27",
            brand: "LG",
            model: "UltraGear 27GN800-B",
            variant: "27-inch QHD 144Hz IPS",
            category: "Monitors",
            data_source_label: "SIMULATED_TEST_REVIEWS",
            is_simulated: true,
            provenance_notes: "Prototype reviews",
            total_analyzed_reviews: 6,
            evidence_confidence: 0.24,
            confidence_calibrated: false,
            confidence_explanation: "Uncalibrated 0.24",
            complaint_severity: {},
            strengths: ["Refresh Rate praised in 2 review(s)."],
            weaknesses: ["Ergonomics flagged in 2 review(s)."],
            recurring_issues: [],
            aspect_findings: [],
            themes: [],
            review_insights: { source_label: "SIMULATED_TEST_REVIEWS", review_count: 6 },
            recommendation: { decision: "INSUFFICIENT DATA", explanation: "Small simulated sample." },
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            product_id: "lg-ultragear-27gn800-b-27",
            brand: "LG",
            model: "UltraGear 27GN800-B",
            variant: "27-inch QHD 144Hz IPS",
            category: "Monitors",
            subcategory: "Gaming / QHD",
            overall_quality_score: 83.3,
            scale: "0-100",
            evidence_confidence: 0.24,
            confidence_calibrated: false,
            confidence_explanation: "Uncalibrated 0.24",
            data_source_label: "SIMULATED_TEST_REVIEWS",
            is_simulated: true,
            total_analyzed_reviews: 6,
            score_breakdown: {
              weighted_aspect_score: 89.3,
              severity_penalty: 6.0,
              covered_aspects: 6,
              total_category_aspects: 7,
              formula_summary: "89.3 - 6.0 = 83.3",
            },
            aspect_scores: [
              {
                aspect_name: "Refresh Rate",
                score: 100,
                weight: 0.18,
                positive_mentions: 2,
                negative_mentions: 0,
                neutral_mentions: 0,
                status: "scored",
                explanation: "2 positive -> 100/100",
              },
            ],
            strengths: [],
            weaknesses: [],
            recurring_complaints: [],
            complaint_severity: {},
            limitations: ["SIMULATED_TEST_REVIEWS limitation"],
          }),
          { status: 200 }
        )
      )
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            product_id: "lg-ultragear-27gn800-b-27",
            category: "Monitors",
            priority: "overall",
            data_source_label: "SIMULATED_TEST_REVIEWS",
            is_simulated: true,
            alternatives: [],
            limitations: [],
          }),
          { status: 200 }
        )
      );

    render(<CuratedProductDashboard productId="lg-ultragear-27gn800-b-27" />);
    await waitFor(() => {
      expect(screen.getByText("UltraGear 27GN800-B")).toBeInTheDocument();
      expect(screen.getAllByText("VERIFIED PRODUCT INFORMATION").length).toBeGreaterThan(0);
      expect(screen.getByText("SIMULATED DEMONSTRATION DATA")).toBeInTheDocument();
      expect(screen.getByText("83.3/100")).toBeInTheDocument();
      expect(screen.getByText(/No manually verified YouTube video references/i)).toBeInTheDocument();
    });
  });

  it("renders PreferenceRecommendView and handles insufficient evidence state", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          category: "Smartphones",
          priority: "battery",
          decision: "INSUFFICIENT_EVIDENCE",
          recommended_product_id: null,
          explanation: "No Smartphones product met the minimum confidence threshold.",
          weights_used: { Battery: 0.4 },
          ranked_products: [],
          limitations: [],
        }),
        { status: 200 }
      )
    );

    render(<PreferenceRecommendView />);
    await waitFor(() => {
      expect(screen.getByText("INSUFFICIENT_EVIDENCE")).toBeInTheDocument();
      expect(screen.getByText(/No Smartphones product met the minimum confidence threshold/i)).toBeInTheDocument();
    });
  });

  it("renders ProductComparisonView error state cleanly when backend is offline", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("Offline"));
    render(<ProductComparisonView />);
    await waitFor(() => {
      expect(screen.getByRole("alert")).toHaveTextContent(
        /Unable to load curated catalogue for comparison/i
      );
    });
  });
});
