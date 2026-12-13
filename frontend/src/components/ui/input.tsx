import * as React from "react";
import { cn } from "@/lib/utils";

export type InputProps = React.InputHTMLAttributes<HTMLInputElement>;

export const Input = React.forwardRef<HTMLInputElement, InputProps>(
  ({ className, ...props }, ref) => {
    return (
      <input
        ref={ref}
        className={cn(
          "flex h-11 w-full rounded-[10px] border border-[#E8ECE9] bg-white px-3.5 py-2 text-sm text-[#17231F] placeholder:text-[#68736E]/70 transition-colors focus:border-[#25845C] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32]/20 disabled:cursor-not-allowed disabled:bg-[#F7F8F7] disabled:opacity-60",
          className
        )}
        {...props}
      />
    );
  }
);
Input.displayName = "Input";
