import { IndianRupee, MessageSquareText, PlaySquare } from "lucide-react";
import { Badge } from "@/components/ui/badge";

const FEATURES = [
  {
    title: "Price intelligence",
    description:
      "Understand available pricing information and historical price trends.",
    status: "Catalog price live on Flipkart when keyed · History upcoming",
    statusVariant: "live" as const,
    icon: IndianRupee,
  },
  {
    title: "Customer insights",
    description:
      "Discover strengths, complaints, and recurring product concerns from authorized reviews.",
    status: "Upcoming in Milestone 2+",
    statusVariant: "muted" as const,
    icon: MessageSquareText,
  },
  {
    title: "Independent research",
    description:
      "Explore relevant product demonstrations and expert opinions from available video sources.",
    status: "Upcoming in Milestone 2+",
    statusVariant: "muted" as const,
    icon: PlaySquare,
  },
];

export function FeatureSection() {
  return (
    <section id="features" className="border-b border-[#E8ECE9] bg-[#F7F8F7]">
      <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="max-w-2xl space-y-3">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#25845C]">
            Buy smarter. Buy with confidence.
          </p>
          <h2 className="text-2xl font-semibold tracking-tight text-[#17231F] sm:text-3xl">
            Know more before you spend.
          </h2>
          <p className="text-base leading-relaxed text-[#68736E]">
            Understand the product before you spend. Compare prices, explore
            real-world insights, and make more confident buying decisions.
          </p>
        </div>

        <div className="mt-10 grid gap-5 md:grid-cols-3">
          {FEATURES.map((feature) => {
            const Icon = feature.icon;
            return (
              <div
                key={feature.title}
                className="flex flex-col justify-between rounded-[14px] border border-[#E8ECE9] bg-white p-6"
              >
                <div className="space-y-3">
                  <div className="inline-flex h-10 w-10 items-center justify-center rounded-[10px] border border-[#E8ECE9] bg-[#F7F8F7] text-[#173D32]">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h3 className="text-base font-semibold text-[#17231F]">
                    {feature.title}
                  </h3>
                  <p className="text-sm leading-relaxed text-[#68736E]">
                    {feature.description}
                  </p>
                </div>

                <div className="mt-5 border-t border-[#E8ECE9] pt-4">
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
