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
        ? "bg-[#173D32] text-white hover:bg-[#1E4E40] active:bg-[#133229]"
        : variant === "secondary"
          ? "border border-[#E8ECE9] bg-white text-[#17231F] hover:bg-[#F7F8F7]"
          : "text-[#68736E] hover:bg-[#F7F8F7] hover:text-[#17231F]";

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
          "inline-flex items-center justify-center gap-2 rounded-[10px] font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32] focus-visible:ring-offset-2 disabled:pointer-events-none disabled:opacity-50",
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
