const STEPS = [
  {
    number: "01",
    title: "Paste a product link.",
    detail:
      "BuySure validates the URL against strict marketplace domain allowlists and extracts the product identifier locally without scraping.",
  },
  {
    number: "02",
    title: "We gather available product evidence.",
    detail:
      "Database-backed snapshots, authorized marketplace connectors, and YouTube Data API v3 surface verified details cleanly.",
  },
  {
    number: "03",
    title: "Explore the findings and make your decision.",
    detail:
      "Review source labels, retrieval timestamps, and evidence coverage so you have a clearer picture before checkout.",
  },
];

export function HowItWorks() {
  return (
    <section id="how-it-works" className="border-b border-[#E2E8F0] bg-white">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6 sm:py-20">
        <div className="max-w-xl space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#1D4ED8]">
            How it works
          </p>
          <h2 className="text-2xl font-semibold tracking-tight text-[#0F172A] sm:text-3xl">
            Your research, simplified.
          </h2>
        </div>

        <ol className="mt-8 grid gap-5 md:mt-10 md:grid-cols-3 md:gap-6">
          {STEPS.map((step) => (
            <li
              key={step.number}
              className="rounded-[16px] border border-[#E2E8F0] bg-[#F8FAFC] p-6"
            >
              <span className="inline-flex h-7 items-center rounded-md bg-[#EFF6FF] px-2 font-mono text-xs font-semibold tracking-wider text-[#1D4ED8]">
                {step.number}
              </span>
              <h3 className="mt-3 text-base font-semibold text-[#0F172A]">
                {step.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[#475569]">
                {step.detail}
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
