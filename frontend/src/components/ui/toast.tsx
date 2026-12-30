"use client";

import React from "react";
import { CheckCircle2, Info, X } from "lucide-react";

export interface ToastMessage {
  id: string;
  message: string;
  tone?: "success" | "info";
}

export function ToastBanner({
  toast,
  onDismiss,
}: {
  toast: ToastMessage | null;
  onDismiss: () => void;
}) {
  if (!toast) return null;

  return (
    <div
      role="status"
      aria-live="polite"
      className="fixed bottom-5 right-5 z-50 flex max-w-sm items-center gap-2.5 rounded-[12px] border border-[#C7E3D2] bg-white px-4 py-3 text-xs font-medium text-[#17231F] shadow-lg"
    >
      {toast.tone === "info" ? (
        <Info className="h-4 w-4 shrink-0 text-[#173D32]" />
      ) : (
        <CheckCircle2 className="h-4 w-4 shrink-0 text-[#25845C]" />
      )}
      <span className="flex-1">{toast.message}</span>
      <button
        type="button"
        onClick={onDismiss}
        aria-label="Dismiss notification"
        className="rounded p-0.5 text-[#68736E] hover:bg-[#F7F8F7] hover:text-[#17231F]"
      >
        <X className="h-3.5 w-3.5" />
      </button>
    </div>
  );
}
