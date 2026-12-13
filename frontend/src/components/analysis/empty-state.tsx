import React from "react";
import { FileQuestion } from "lucide-react";

export interface EmptyStateProps {
  title?: string;
  description?: string;
  detail?: string;
}

export function EmptyState({
  title = "Evidence not available yet.",
  description = "BuySure will show this information when a supported source becomes available.",
  detail,
}: EmptyStateProps) {
  return (
    <div className="flex flex-col items-start gap-2 rounded-[12px] border border-dashed border-[#E8ECE9] bg-[#F7F8F7] p-5">
      <div className="flex items-center gap-2 text-sm font-medium text-[#17231F]">
        <FileQuestion className="h-4 w-4 text-[#68736E]" aria-hidden="true" />
        <span>{title}</span>
      </div>
      <p className="text-sm leading-relaxed text-[#68736E]">{description}</p>
      {detail && <p className="text-xs text-[#68736E]">{detail}</p>}
    </div>
  );
}
