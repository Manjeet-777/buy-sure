import { CatalogDiscoverySection } from "@/components/catalog-discovery-section";
import { FeatureSection } from "@/components/feature-section";
import { Footer } from "@/components/footer";
import { HeroSection } from "@/components/hero-section";
import { HowItWorks } from "@/components/how-it-works";
import { Navbar } from "@/components/navbar";
import { TrustSection } from "@/components/trust-section";

export default function HomePage() {
  return (
    <div className="bg-atmospheric-page flex min-h-screen flex-col text-[#0F172A]">
      <Navbar />
      <main className="flex-1">
        <HeroSection />
        <CatalogDiscoverySection />
        <FeatureSection />
        <HowItWorks />
        <TrustSection />
      </main>
      <Footer />
    </div>
  );
}
