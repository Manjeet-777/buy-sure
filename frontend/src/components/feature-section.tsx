import { IndianRupee, MessageSquareText, PlaySquare } from "lucide-react";
import { Badge } from "@/components/ui/badge";

const FEATURES = [
  {
    title: "Price intelligence",
    description:
      "Understand available marketplace pricing snapshots and observed price trends without fabricated history.",
    status: "Snapshot & live pricing supported",
    statusVariant: "live" as const,
    icon: IndianRupee,
  },
  {
    title: "Honest Review Analysis",
    description:
      "Discover sourced customer feedback, specification-backed AI assessments, and clear product pros and cons.",
    status: "Active across all 25 seeded products",
    statusVariant: "live" as const,
    icon: MessageSquareText,
  },
  {
    title: "Watch Before You Buy",
    description:
      "Explore model-matched YouTube unboxing, full review, and performance test videos directly on the dashboard.",
    status: "YouTube Data API v3 integrated",
    statusVariant: "brand" as const,
    icon: PlaySquare,
  },
];

export function FeatureSection() {
  return (
    <section id="features" className="border-b border-[#E2E8F0] bg-[#F8FAFC]">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-20">
        <div className="max-w-2xl space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#1D4ED8]">
            Buy smarter. Buy with confidence.
          </p>
          <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] sm:text-3xl">
            Know more before you spend.
          </h2>
          <p className="text-sm leading-relaxed text-[#475569] sm:text-base">
            Understand the product before you spend. Compare prices, explore
            real-world insights, and make more confident buying decisions.
          </p>
        </div>

        <div className="mt-8 grid gap-5 md:mt-10 md:grid-cols-3">
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            return (
              <div
                key={feature.title}
                className="flex flex-col justify-between rounded-[16px] border border-[#E2E8F0] bg-white p-6 shadow-sm transition-shadow hover:shadow-md"
              >
                <div className="space-y-3">
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-[12px] border border-[#BFDBFE] bg-[#EFF6FF] text-[#1D4ED8]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-[#0F172A]">
                    {feature.title}
                  </h3>
                  <p className="text-sm leading-relaxed text-[#475569]">
                    {feature.description}
                  </p>
                </div>

                <div className="mt-5 border-t border-[#E2E8F0] pt-4">
                  <Badge variant={feature.statusVariant}>{feature.status}</Badge>
                </div>
              </div>
            );
          })}
        </div>
      </div>
    </section>
  );
}
