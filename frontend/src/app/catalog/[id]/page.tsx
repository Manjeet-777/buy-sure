import React from "react";
import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";
import { CuratedProductDashboard } from "@/components/catalog/curated-product-dashboard";

export default async function CuratedProductPage({
  params,
}: {
  params: Promise<{ id: string }>;
}) {
  const { id } = await params;
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        <CuratedProductDashboard productId={id} />
      </main>
      <Footer />
    </div>
  );
}
