import React from "react";
import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";
import { PreferenceRecommendView } from "@/components/recommend/preference-recommend-view";

export default function RecommendPage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-6xl flex-1 px-4 py-8 sm:px-6 sm:py-10">
        <PreferenceRecommendView />
      </main>
      <Footer />
    </div>
  );
}
