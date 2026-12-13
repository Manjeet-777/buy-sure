import React, { Suspense } from "react";
import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";
import { LoadingSkeleton } from "@/components/analysis/loading-skeleton";
import { ProductAnalysisDashboard } from "@/components/analysis/product-analysis-dashboard";

export default function AnalyzePage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        <Suspense fallback={<LoadingSkeleton />}>
          <ProductAnalysisDashboard />
        </Suspense>
      </main>
      <Footer />
    </div>
  );
}
