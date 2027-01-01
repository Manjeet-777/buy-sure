import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "live" | "warning" | "muted" | "danger" | "brand";
}

const variantClasses: Record<NonNullable<BadgeProps["variant"]>, string> = {
  default: "border-[#E2E8F0] bg-[#F1F5F9] text-[#0F172A]",
  brand: "border-[#1D4ED8]/20 bg-[#1D4ED8] text-white",
  live: "border-[#A7F3D0] bg-[#ECFDF5] text-[#065F46]",
  warning: "border-[#FDE68A] bg-[#FFFBEB] text-[#92400E]",
  muted: "border-[#E2E8F0] bg-[#F8FAFC] text-[#475569]",
  danger: "border-[#FECACA] bg-[#FEF2F2] text-[#991B1B]",
};

export function Badge({
  className,
  variant = "default",
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex max-w-full items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium tracking-tight",
        variantClasses[variant],
        className
      )}
      {...props}
    />
  );
}
