import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { ProductUrlInput } from "@/components/product-url-input";
import { MarketplaceIndicators } from "@/components/marketplace-indicators";

const pushMock = vi.fn();

vi.mock("next/navigation", () => ({
  useRouter: () => ({ push: pushMock }),
}));

describe("ProductUrlInput", () => {
  beforeEach(() => {
    pushMock.mockReset();
  });

  it("navigates to /analyze with encoded URL on valid submission", () => {
    render(<ProductUrlInput />);
    const input = screen.getByLabelText("Product URL");
    fireEvent.change(input, {
      target: {
        value: "https://www.flipkart.com/sample/p/itm1?pid=MOBSAMPLE00001",
      },
    });
    expect(screen.getByText(/Recognized Flipkart link/i)).toBeInTheDocument();

    fireEvent.submit(input.closest("form")!);
    expect(pushMock).toHaveBeenCalledWith(
      "/analyze?url=https%3A%2F%2Fwww.flipkart.com%2Fsample%2Fp%2Fitm1%3Fpid%3DMOBSAMPLE00001"
    );
  });

  it("shows validation error and blocks navigation for unsupported URL", () => {
    render(<ProductUrlInput />);
    const input = screen.getByLabelText("Product URL");
    fireEvent.change(input, { target: { value: "http://evil.example.com/item" } });
    fireEvent.submit(input.closest("form")!);

    expect(pushMock).not.toHaveBeenCalled();
    expect(screen.getByRole("alert")).toHaveTextContent(
      /Only HTTPS product URLs are accepted/i
    );
  });
});

describe("MarketplaceIndicators", () => {
  beforeEach(() => {
    vi.restoreAllMocks();
  });

  it("renders marketplaces returned by GET /api/v1/marketplaces", async () => {
    vi.spyOn(globalThis, "fetch").mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          total: 2,
          marketplaces: [
            {
              code: "flipkart",
              name: "Flipkart",
              country_code: "IN",
              currency: "INR",
              allowed_domains: ["www.flipkart.com"],
              connector_status: "live",
              integration_type: "Flipkart Affiliate API v1.0",
            },
            {
              code: "amazon_in",
              name: "Amazon India",
              country_code: "IN",
              currency: "INR",
              allowed_domains: ["www.amazon.in"],
              connector_status: "credentials_required",
              integration_type: "Amazon Creators API",
            },
          ],
        }),
        { status: 200, headers: { "Content-Type": "application/json" } }
      )
    );

    render(<MarketplaceIndicators />);
    await waitFor(() => {
      expect(screen.getByText("Flipkart")).toBeInTheDocument();
      expect(screen.getByText(/Live API/i)).toBeInTheDocument();
      expect(screen.getByText("Amazon India")).toBeInTheDocument();
      expect(screen.getByText(/Credentials required/i)).toBeInTheDocument();
    });
  });

  it("shows honest retry state when backend is unreachable", async () => {
    vi.spyOn(globalThis, "fetch").mockRejectedValueOnce(new Error("Offline"));
    render(<MarketplaceIndicators />);
    await waitFor(() => {
      expect(
        screen.getByText(/Marketplace connector status is currently unreachable/i)
      ).toBeInTheDocument();
      expect(screen.getByRole("button", { name: /retry/i })).toBeInTheDocument();
    });
  });
});
