import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";

export default function PrivacyPage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-14 sm:px-6">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Privacy Policy
        </h1>
        <div className="mt-6 space-y-4 text-sm leading-relaxed text-[#68736E]">
          <p>
            BuySure processes product URLs submitted by users solely to validate
            supported marketplace domains and query authorized catalog APIs from
            the backend.
          </p>
          <p>
            User-submitted URLs are sanitized and logged with their resolution
            status and timestamp for auditability. BuySure does not store third-party
            marketplace account credentials on the frontend and never scrapes
            personal or storefront HTML pages.
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
