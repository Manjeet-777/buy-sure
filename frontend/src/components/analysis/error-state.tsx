import React from "react";
import Link from "next/link";
import { AlertCircle, RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";

export interface ErrorStateProps {
  title?: string;
  message: string;
  code?: string;
  onRetry?: () => void;
}

export function ErrorState({
  title = "Unable to analyze this product link",
  message,
  code,
  onRetry,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="rounded-[14px] border border-[#EBC8C8] bg-[#FDF3F3] p-6 text-[#17231F]"
    >
      <div className="flex items-start gap-3">
        <AlertCircle
          aria-hidden="true"
          className="mt-0.5 h-5 w-5 shrink-0 text-[#9B2C2C]"
        />
        <div className="flex-1 space-y-2">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <h2 className="text-base font-semibold text-[#9B2C2C]">{title}</h2>
            {code && (
              <span className="rounded-md border border-[#EBC8C8] bg-white px-2 py-0.5 font-mono text-xs text-[#9B2C2C]">
                {code}
              </span>
            )}
          </div>
          <p className="text-sm leading-relaxed text-[#68736E]">{message}</p>
          <div className="flex flex-wrap items-center gap-3 pt-2">
            {onRetry && (
              <Button type="button" variant="secondary" size="sm" onClick={onRetry}>
                <RotateCcw className="h-3.5 w-3.5" />
                Retry analysis
              </Button>
            )}
            <Link
              href="/"
              className="text-xs font-medium text-[#173D32] underline-offset-4 hover:underline"
            >
              Back to homepage
            </Link>
          </div>
        </div>
      </div>
    </div>
  );
}
