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
      "Authorized marketplace APIs return verified catalog details and pricing when credentials are active, or clearly report missing access.",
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
    <section id="how-it-works" className="border-b border-[#E8ECE9] bg-white">
      <div className="mx-auto max-w-6xl px-4 py-16 sm:px-6 sm:py-20">
        <div className="max-w-xl space-y-2">
          <p className="text-xs font-semibold uppercase tracking-wider text-[#25845C]">
            How it works
          </p>
          <h2 className="text-2xl font-semibold tracking-tight text-[#17231F] sm:text-3xl">
            Your research, simplified.
          </h2>
        </div>

        <ol className="mt-10 grid gap-6 md:grid-cols-3">
          {STEPS.map((step) => (
            <li
              key={step.number}
              className="rounded-[14px] border border-[#E8ECE9] bg-[#F7F8F7] p-6"
            >
              <span className="font-mono text-xs font-semibold tracking-wider text-[#25845C]">
                {step.number}
              </span>
              <h3 className="mt-3 text-base font-semibold text-[#17231F]">
                {step.title}
              </h3>
              <p className="mt-2 text-sm leading-relaxed text-[#68736E]">
                {step.detail}
              </p>
            </li>
          ))}
        </ol>
      </div>
    </section>
  );
}
