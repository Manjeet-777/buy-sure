import { MarketplaceIndicators } from "@/components/marketplace-indicators";
import { ProductUrlInput } from "@/components/product-url-input";

export function HeroSection() {
  return (
    <section className="bg-atmospheric-hero overflow-hidden border-b border-[#E2E8F0]">
      <div className="mx-auto max-w-4xl px-4 py-12 sm:px-6 sm:py-20 lg:py-24">
        <div className="space-y-6">
          <div className="inline-flex max-w-full items-center gap-2 rounded-full border border-[#BFDBFE] bg-white/80 px-3.5 py-1 text-xs font-medium text-[#1D4ED8] shadow-sm">
            <span aria-hidden="true" className="h-1.5 w-1.5 rounded-full bg-[#2563EB]" />
            India-first product intelligence
          </div>

          <div className="space-y-3">
            <h1 className="text-3xl font-semibold tracking-tight text-[#0F172A] sm:text-4xl lg:text-5xl lg:leading-[1.12]">
              Don&apos;t just shop. Shop smart.
            </h1>
            <p className="text-base font-medium text-[#1E40AF] sm:text-xl">
              Every purchase deserves a second opinion.
            </p>
            <p className="max-w-2xl text-sm leading-relaxed text-[#475569] sm:text-base">
              Paste a product link and explore its pricing, verified specifications,
              honest review intelligence, and relevant YouTube demonstrations — all in one place.
            </p>
          </div>

          <div className="pt-1">
            <ProductUrlInput />
          </div>

          <div className="space-y-3 pt-1">
            <MarketplaceIndicators />
            <p className="text-xs font-medium text-[#475569]">
              Transparent sources · Clear evidence · No invented reviews
            </p>
          </div>
        </div>
      </div>
    </section>
  );
}
