import * as React from "react";
import { cn } from "@/lib/utils";

export interface BadgeProps extends React.HTMLAttributes<HTMLSpanElement> {
  variant?: "default" | "live" | "warning" | "muted" | "danger" | "brand";
}

const variantClasses: Record<NonNullable<BadgeProps["variant"]>, string> = {
  default: "border-[#E8ECE9] bg-[#F7F8F7] text-[#17231F]",
  brand: "border-[#173D32]/20 bg-[#173D32] text-white",
  live: "border-[#C7E3D2] bg-[#EAF4EE] text-[#173D32]",
  warning: "border-[#EBD8B5] bg-[#FBF7EE] text-[#8A5A10]",
  muted: "border-[#E8ECE9] bg-[#F7F8F7] text-[#68736E]",
  danger: "border-[#EBC8C8] bg-[#FDF3F3] text-[#9B2C2C]",
};

export function Badge({
  className,
  variant = "default",
  ...props
}: BadgeProps) {
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1.5 rounded-lg border px-2.5 py-1 text-xs font-medium tracking-tight",
        variantClasses[variant],
        className
      )}
      {...props}
    />
  );
}
