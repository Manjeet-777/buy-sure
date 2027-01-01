import * as React from "react";
import { cn } from "@/lib/utils";

export interface ButtonProps
  extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "ghost";
  size?: "md" | "sm" | "lg";
}

export const Button = React.forwardRef<HTMLButtonElement, ButtonProps>(
  ({ className, variant = "primary", size = "md", ...props }, ref) => {
    const variantStyle =
      variant === "primary"
        ? "bg-[#1D4ED8] text-white shadow-sm hover:bg-[#1E40AF] active:bg-[#1E3A8A]"
        : variant === "secondary"
          ? "border border-[#E2E8F0] bg-white text-[#0F172A] hover:border-[#BFDBFE] hover:bg-[#EFF6FF]/60"
          : "text-[#475569] hover:bg-[#F1F5F9] hover:text-[#0F172A]";

    const sizeStyle =
      size === "sm"
        ? "h-9 px-3.5 text-xs"
        : size === "lg"
          ? "h-12 px-6 text-sm"
          : "h-10 px-4 text-sm";

    return (
      <button
        ref={ref}
        className={cn(
          "inline-flex items-center justify-center gap-2 rounded-[12px] font-medium transition-all duration-150 active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#2563EB] focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
          variantStyle,
          sizeStyle,
          className
        )}
        {...props}
      />
    );
  }
);
Button.displayName = "Button";
