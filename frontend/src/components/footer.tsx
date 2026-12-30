import Link from "next/link";

export function Footer() {
  return (
    <footer className="border-t border-[#E8ECE9] bg-white">
      <div className="mx-auto max-w-6xl px-4 py-12 sm:px-6">
        <div className="flex flex-col justify-between gap-8 border-b border-[#E8ECE9] pb-8 md:flex-row md:items-start">
          <div className="max-w-sm space-y-2.5">
            <Link href="/" className="inline-flex items-center gap-2.5">
              <span
                aria-hidden="true"
                className="flex h-7 w-7 items-center justify-center rounded-lg bg-[#173D32] text-[11px] font-semibold text-white"
              >
                BS
              </span>
              <span className="text-base font-semibold tracking-tight text-[#17231F]">
                BuySure
              </span>
            </Link>
            <p className="text-sm leading-relaxed text-[#68736E]">
              India-first product intelligence powered by verified specifications,
              transparent review provenance, and explainable buying insights.
            </p>
          </div>

          <div className="grid grid-cols-2 gap-8 text-sm sm:grid-cols-3">
            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#17231F]">
                Platform
              </p>
              <ul className="space-y-2 text-[#68736E]">
                <li>
                  <Link href="/#about" className="transition-colors hover:text-[#17231F]">
                    About BuySure
                  </Link>
                </li>
                <li>
                  <Link href="/#how-it-works" className="transition-colors hover:text-[#17231F]">
                    How it works
                  </Link>
                </li>
                <li>
                  <Link href="/analyze" className="transition-colors hover:text-[#17231F]">
                    Analyze a product
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#17231F]">
                Tools
              </p>
              <ul className="space-y-2 text-[#68736E]">
                <li>
                  <Link href="/#catalog" className="transition-colors hover:text-[#17231F]">
                    Catalogue
                  </Link>
                </li>
                <li>
                  <Link href="/compare" className="transition-colors hover:text-[#17231F]">
                    Compare products
                  </Link>
                </li>
                <li>
                  <Link href="/recommend" className="transition-colors hover:text-[#17231F]">
                    Find best match
                  </Link>
                </li>
              </ul>
            </div>

            <div className="space-y-2.5">
              <p className="text-xs font-semibold uppercase tracking-wider text-[#17231F]">
                Governance
              </p>
              <ul className="space-y-2 text-[#68736E]">
                <li>
                  <Link href="/privacy" className="transition-colors hover:text-[#17231F]">
                    Privacy policy
                  </Link>
                </li>
                <li>
                  <Link href="/terms" className="transition-colors hover:text-[#17231F]">
                    Terms
                  </Link>
                </li>
                <li>
                  <Link href="/contact" className="transition-colors hover:text-[#17231F]">
                    Contact
                  </Link>
                </li>
              </ul>
            </div>
          </div>
        </div>

        <div className="space-y-4 pt-6 text-xs leading-relaxed text-[#68736E]">
          <p>
            <strong className="font-medium text-[#17231F]">
              Informational Disclaimer:
            </strong>{" "}
            BuySure presents product information retrieved from authorized
            marketplace connectors and user-initiated URL checks for
            informational purposes only. It does not guarantee product quality,
            seller authenticity, or final checkout pricing. Always verify terms
            directly on the official marketplace before purchasing.
          </p>

          <div className="flex flex-col items-start justify-between gap-2 border-t border-[#E8ECE9] pt-4 sm:flex-row sm:items-center">
            <span>© {new Date().getFullYear()} BuySure. All rights reserved.</span>
            <span className="font-medium tracking-tight text-[#17231F]">
              Developed by Manjeet
            </span>
          </div>
        </div>
      </div>
    </footer>
  );
}
