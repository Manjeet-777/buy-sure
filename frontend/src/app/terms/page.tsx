import { Footer } from "@/components/footer";
import { Navbar } from "@/components/navbar";

export default function TermsPage() {
  return (
    <div className="flex min-h-screen flex-col bg-white text-[#17231F]">
      <Navbar />
      <main className="mx-auto w-full max-w-3xl flex-1 px-4 py-14 sm:px-6">
        <h1 className="text-2xl font-semibold tracking-tight sm:text-3xl">
          Terms of Use
        </h1>
        <div className="mt-6 space-y-4 text-sm leading-relaxed text-[#68736E]">
          <p>
            BuySure provides product metadata and evidence summaries strictly for
            informational purposes. Product analysis is not a guarantee of
            product quality, warranty validity, or seller fulfillment.
          </p>
          <p>
            Prices, stock availability, and bank offers can change at any time on
            the underlying marketplace. Always confirm the final details on the
            official retailer page before placing an order.
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
