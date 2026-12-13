import { MarketplaceIndicators } from "@/components/marketplace-indicators";
import { ProductUrlInput } from "@/components/product-url-input";

export function HeroSection() {
  return (
    <section className="border-b border-[#E8ECE9] bg-white">
      <div className="mx-auto max-w-4xl px-4 py-16 sm:px-6 sm:py-24">
        <div className="space-y-6">
          <div className="inline-flex items-center gap-2 rounded-lg border border-[#C7E3D2] bg-[#EAF4EE] px-3 py-1 text-xs font-medium text-[#173D32]">
            India-first product intelligence
          </div>

          <div className="space-y-3">
            <h1 className="text-3xl font-semibold tracking-tight text-[#17231F] sm:text-5xl sm:leading-[1.12]">
              Don&apos;t just shop. Shop smart.
            </h1>
            <p className="text-lg font-medium text-[#173D32] sm:text-xl">
              Every purchase deserves a second opinion.
            </p>
            <p className="max-w-2xl text-base leading-relaxed text-[#68736E]">
              Paste a product link and explore its pricing, product details, and
              available customer and expert insights — all in one place.
            </p>
          </div>

          <div className="pt-2">
            <ProductUrlInput />
          </div>

          <div className="space-y-3 pt-1">
            <MarketplaceIndicators />
            <p className="text-xs font-medium text-[#173D32]">
              Transparent sources. Clear evidence. No invented reviews.
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
