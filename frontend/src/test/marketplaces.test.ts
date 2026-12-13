import { describe, expect, it } from "vitest";
import { detectMarketplaceFromInput } from "@/lib/marketplaces";
import { formatInr } from "@/lib/utils";

describe("detectMarketplaceFromInput", () => {
  it("detects all six supported Indian marketplaces", () => {
    expect(detectMarketplaceFromInput("https://www.flipkart.com/item/p/itm1?pid=MOB123456789").marketplaceCode).toBe("flipkart");
    expect(detectMarketplaceFromInput("https://www.amazon.in/dp/B0CHX1W1XY").marketplaceCode).toBe("amazon_in");
    expect(detectMarketplaceFromInput("https://www.myntra.com/shoes/b/t/123456/buy").marketplaceCode).toBe("myntra");
    expect(detectMarketplaceFromInput("https://www.meesho.com/item/p/5abcde").marketplaceCode).toBe("meesho");
    expect(detectMarketplaceFromInput("https://www.croma.com/item/p/301234").marketplaceCode).toBe("croma");
    expect(detectMarketplaceFromInput("https://www.reliancedigital.in/item/p/493838383").marketplaceCode).toBe("reliance_digital");
  });

  it("rejects non-HTTPS and spoofed domains", () => {
    expect(detectMarketplaceFromInput("http://www.flipkart.com/p/itm1").valid).toBe(false);
    expect(detectMarketplaceFromInput("https://evil-flipkart.com/p/itm1").valid).toBe(false);
    expect(detectMarketplaceFromInput("https://127.0.0.1/dp/B0CHX1W1XY").valid).toBe(false);
    expect(detectMarketplaceFromInput("https://localhost/dp/B0CHX1W1XY").valid).toBe(false);
    expect(detectMarketplaceFromInput("https://www.flipkart.com:8443/p/itm1").valid).toBe(false);
    expect(detectMarketplaceFromInput("https://www.flipkart.com/p/itm 1").valid).toBe(false);
  });
});

describe("formatInr", () => {
  it("formats Indian Rupee amounts cleanly", () => {
    expect(formatInr(19999)).toContain("19,999");
    expect(formatInr(null)).toBe("—");
  });
});
