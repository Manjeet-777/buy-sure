import { Check } from "lucide-react";

const TRUST_POINTS = [
  {
    title: "Data is presented with its source.",
    detail:
      "Every product record displays the connector provider, data source type, and exact UTC retrieval timestamp.",
  },
  {
    title: "Missing information is never fabricated.",
    detail:
      "When an API credential or partner agreement is absent, BuySure displays an honest empty or unavailable state.",
  },
  {
    title: "Customer opinions are distinguished from verified facts.",
    detail:
      "Catalog specifications and prices are kept strictly separate from user reviews and creator commentary.",
  },
  {
    title: "Recommendations require sufficient evidence.",
    detail:
      "When price history, review signals, or catalog data are missing, BuySure reports Insufficient Data rather than guessing.",
  },
  {
    title: "Informational analysis, not a quality guarantee.",
    detail:
      "BuySure helps surface evidence before checkout; final purchase verification remains with the buyer and seller listing.",
  },
];

export function TrustSection() {
  return (
    <section id="about" className="border-b border-[#E2E8F0] bg-[#F1F5F9]/75">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-20">
        <div className="grid gap-8 lg:grid-cols-[1fr_1.35fr] lg:items-start lg:gap-10">
          <div className="space-y-3">
            <p className="text-xs font-semibold uppercase tracking-wider text-[#1D4ED8]">
              Methodology &amp; Transparency
            </p>
            <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] sm:text-3xl">
              Trust the evidence, not the hype.
            </h2>
            <p className="text-sm leading-relaxed text-[#475569] sm:text-base">
              Less guesswork. Better decisions. BuySure is engineered around
              authorized data provenance and strict URL safety so you always
              know where every claim comes from.
            </p>
          </div>

          <ul className="divide-y divide-[#E2E8F0] rounded-[16px] border border-[#E2E8F0] bg-white shadow-sm">
            {TRUST_POINTS.map((point) => (
              <li key={point.title} className="flex items-start gap-3.5 p-4 sm:p-5">
                <span
                  aria-hidden="true"
                  className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-md bg-[#EFF6FF] text-[#1D4ED8]"
                >
                  <Check className="h-3.5 w-3.5" />
                </span>
                <div>
                  <h3 className="text-sm font-semibold text-[#0F172A]">
                    {point.title}
                  </h3>
                  <p className="mt-1 text-sm leading-relaxed text-[#475569]">
                    {point.detail}
                  </p>
                </div>
              </li>
            ))}
          </ul>
        </div>
      </div>
    </section>
  );
}
