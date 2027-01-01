import React, { Suspense } from "react";
import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";
import { ProductComparisonView } from "@/components/compare/product-comparison-view";

export default function ComparePage() {
  return (
    <div className="bg-atmospheric-analysis flex min-h-screen flex-col text-[#0F172A]">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        <Suspense fallback={<LoadingSkeleton />}>
          <ProductComparisonView />
        </Suspense>
      </main>
      <Footer />
    </div>
  );
}
