"use client";

import React, { useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { AlertCircle, ArrowRight, CheckCircle2, ClipboardPaste, Link2, Loader2, X } from "lucide-react";
import { detectMarketplaceFromInput } from "@/lib/marketplaces";
import { Button } from "@/components/ui/button";
import { cn } from "@/lib/utils";

const SAMPLE_QUICK_URLS = [
  {
    label: "Apple iPhone 17",
    url: "https://www.flipkart.com/apple-iphone-17-black-256-gb/p/itmc61b40459dd98",
  },
  {
    label: "HP Victus 15",
    url: "https://www.flipkart.com/hp-victus-ai-amd-ryzen-7-octa-core-260-16-gb-1-tb-ssd-windows-11-home-8-gb-graphics-nvidia-geforce-rtx-5050-15-fb3102ax-gaming-laptop/p/itm4258682d8b436",
  },
  {
    label: "Logitech G102",
    url: "https://www.flipkart.com/logitech-g102-wired-ambidextrous-optical-gaming-mouse-upto-8000-dpi-6-programmable-buttons-lightsync-rgb-16-8m-colors-metal-spring-button-tensioning-1000hz-polling-rate-2m-cable/p/itmc44c10000ad95",
  },
];

export interface ProductUrlInputProps {
  initialUrl?: string;
  compact?: boolean;
  loading?: boolean;
  onSubmitUrl?: (normalizedUrl: string) => void;
}

export function ProductUrlInput({
  initialUrl = "",
  compact = false,
  loading = false,
  onSubmitUrl,
}: ProductUrlInputProps) {
  const router = useRouter();
  const [url, setUrl] = useState(initialUrl);
  const [submittedError, setSubmittedError] = useState<string | null>(null);
  const [navigating, setNavigating] = useState(false);

  const isBusy = navigating || loading;
  const detection = useMemo(() => detectMarketplaceFromInput(url), [url]);
  const trimmed = url.trim();
  const hasInput = trimmed.length > 0;

  function handleSubmit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    if (isBusy) {
      return;
    }

    if (!trimmed) {
      setSubmittedError("Paste a product link from a supported marketplace.");
      return;
    }

    if (!detection.valid) {
      setSubmittedError(
        detection.reason || "Enter a valid HTTPS product link from a supported marketplace."
      );
      return;
    }

    setSubmittedError(null);
    if (onSubmitUrl) {
      onSubmitUrl(trimmed);
      return;
    }

    setNavigating(true);
    router.push(`/analyze?url=${encodeURIComponent(trimmed)}`);
  }

  async function handlePasteFromClipboard() {
    if (isBusy || typeof navigator === "undefined" || !navigator.clipboard?.readText) {
      return;
    }
    try {
      const clip = await navigator.clipboard.readText();
      if (clip.trim()) {
        setUrl(clip.trim());
        setSubmittedError(null);
      }
    } catch {
      // Clipboard permission denied — user can paste manually with Cmd/Ctrl+V
    }
  }

  return (
    <div className="w-full">
      <form
        onSubmit={handleSubmit}
        noValidate
        className={cn(
          "flex flex-col gap-2.5 rounded-[16px] border border-[#E2E8F0] bg-white p-2 shadow-[0_2px_12px_rgba(37,99,235,0.06)] transition-all duration-150 focus-within:border-[#2563EB] focus-within:ring-4 focus-within:ring-[#DBEAFE]/70 sm:flex-row sm:items-center",
          compact ? "p-1.5" : "p-2"
        )}
      >
        <div className="relative flex min-w-0 flex-1 items-center">
          <Link2
            aria-hidden="true"
            className="pointer-events-none absolute left-3.5 h-4 w-4 text-[#64748B]"
          />
          <input
            id="analyze"
            type="url"
            inputMode="url"
            autoComplete="off"
            spellCheck={false}
            aria-label="Product URL"
            aria-invalid={Boolean(submittedError || (hasInput && !detection.valid && detection.reason))}
            placeholder="Paste an Amazon or Flipkart product link..."
            value={url}
            onChange={(e) => {
              setUrl(e.target.value);
              if (submittedError) setSubmittedError(null);
            }}
            disabled={isBusy}
            className={cn(
              "min-w-0 w-full rounded-[10px] bg-transparent pl-10 pr-16 text-[#0F172A] placeholder:text-[#64748B]/80 focus:outline-none disabled:opacity-60",
              compact ? "h-10 text-sm" : "h-11 text-sm sm:h-12 sm:text-[15px]"
            )}
          />
          <div className="absolute right-2 flex items-center gap-1">
            {hasInput ? (
              <button
                type="button"
                onClick={() => {
                  setUrl("");
                  setSubmittedError(null);
                }}
                aria-label="Clear URL"
                className="rounded-md p-1.5 text-[#64748B] transition-colors hover:bg-[#F1F5F9] hover:text-[#0F172A]"
              >
                <X className="h-3.5 w-3.5" />
              </button>
            ) : (
              <button
                type="button"
                onClick={handlePasteFromClipboard}
                aria-label="Paste URL from clipboard"
                className="inline-flex items-center gap-1 rounded-lg border border-[#E2E8F0] bg-[#F8FAFC] px-2.5 py-1 text-[11px] font-medium text-[#475569] transition-colors hover:border-[#BFDBFE] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
              >
                <ClipboardPaste className="h-3 w-3" />
                <span className="hidden sm:inline">Paste</span>
              </button>
            )}
          </div>
        </div>

        <Button
          type="submit"
          size={compact ? "md" : "lg"}
          disabled={isBusy || !hasInput}
          className="w-full shrink-0 sm:w-auto sm:min-w-[140px]"
        >
          {isBusy ? (
            <>
              <Loader2 className="h-4 w-4 animate-spin" />
              Analyzing
            </>
          ) : (
            <>
              Analyze
              <ArrowRight className="h-4 w-4" />
            </>
          )}
        </Button>
      </form>

      {/* Inline detection or validation message */}
      <div className="mt-2.5 min-h-[20px]" aria-live="polite">
        {submittedError ? (
          <p role="alert" className="inline-flex items-center gap-1.5 text-xs font-medium text-[#9B2C2C]">
            <AlertCircle className="h-3.5 w-3.5 shrink-0" />
            <span>{submittedError}</span>
          </p>
        ) : hasInput && detection.valid ? (
          <p className="inline-flex items-center gap-1.5 text-xs font-medium text-[#059669]">
            <CheckCircle2 className="h-3.5 w-3.5 shrink-0" />
            <span>
              Recognized {detection.marketplaceName} link ({detection.hostname})
            </span>
          </p>
        ) : hasInput && detection.reason ? (
          <p className="inline-flex items-center gap-1.5 text-xs text-[#92400E]">
            <AlertCircle className="h-3.5 w-3.5 shrink-0" />
            <span>{detection.reason}</span>
          </p>
        ) : !compact ? (
          <div className="flex flex-wrap items-center gap-2 text-xs text-[#64748B]">
            <span>Try sample listing:</span>
            {SAMPLE_QUICK_URLS.map((sample) => (
              <button
                key={sample.label}
                type="button"
                onClick={() => {
                  setUrl(sample.url);
                  setSubmittedError(null);
                }}
                className="rounded-full border border-[#E2E8F0] bg-white px-3 py-1 text-[11px] font-medium text-[#0F172A] shadow-sm transition-colors hover:border-[#93C5FD] hover:bg-[#EFF6FF] hover:text-[#1D4ED8]"
              >
                {sample.label}
              </button>
            ))}
          </div>
        ) : null}
      </div>
    </div>
  );
}
