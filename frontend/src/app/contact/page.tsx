import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";

export default function ContactPage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-14 sm:px-6">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Contact
        </h1>
        <div className="mt-6 space-y-4 text-sm leading-relaxed text-[#68736E]">
          <p>
            BuySure is an India-first multi-marketplace product intelligence
            platform developed as a B.Tech final-year engineering &amp; research
            project.
          </p>
          <p>
            For API partner onboarding, dataset governance, or technical
            inquiries, configure your deployment contact channel in your project
            documentation.
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
