"use client";

import React, { useEffect, useState } from "react";
import Link from "next/link";
import { usePathname } from "next/navigation";
import { Menu, X } from "lucide-react";
import { cn } from "@/lib/utils";

const NAV_LINKS = [
  { href: "/#catalog", matchPrefix: "/catalog", label: "Catalogue" },
  { href: "/compare", matchPrefix: "/compare", label: "Compare" },
  { href: "/recommend", matchPrefix: "/recommend", label: "Find best match" },
  { href: "/#how-it-works", matchPrefix: "/#how-it-works", label: "How it works" },
];

export function Navbar() {
  const pathname = usePathname();
  const [mobileOpen, setMobileOpen] = useState(false);

  useEffect(() => {
    function onKeyDown(e: KeyboardEvent) {
      if (e.key === "Escape") setMobileOpen(false);
    }
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, []);

  return (
    <header className="sticky top-0 z-30 border-b border-[#E8ECE9] bg-white/95 backdrop-blur-md">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link
          href="/"
          className="group inline-flex items-center gap-2.5 rounded-lg py-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32]"
        >
          <span
            aria-hidden="true"
            className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#173D32] text-xs font-semibold tracking-tight text-white transition-transform duration-150 group-hover:scale-[1.03]"
          >
            BS
          </span>
          <span className="text-[17px] font-semibold tracking-tight text-[#17231F]">
            BuySure
          </span>
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-1 md:flex"
        >
          {NAV_LINKS.map((item) => {
            const isActive =
              item.matchPrefix !== "/#how-it-works" &&
              Boolean(pathname?.startsWith(item.matchPrefix));
            return (
              <Link
                key={item.href}
                href={item.href}
                aria-current={isActive ? "page" : undefined}
                className={cn(
                  "rounded-lg px-3 py-1.5 text-sm font-medium transition-colors",
                  isActive
                    ? "bg-[#EAF4EE] text-[#173D32]"
                    : "text-[#68736E] hover:bg-[#F7F8F7] hover:text-[#17231F]"
                )}
              >
                {item.label}
              </Link>
            );
          })}
        </nav>

        <div className="hidden items-center gap-2.5 md:flex">
          <Link
            href="/#analyze"
            className="inline-flex h-9 items-center justify-center rounded-[10px] bg-[#173D32] px-4 text-sm font-medium text-white shadow-subtle transition-all hover:bg-[#1E4E40] active:scale-[0.98] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32] focus-visible:ring-offset-2"
          >
            Analyze a product
          </Link>
        </div>

        <button
          type="button"
          aria-expanded={mobileOpen}
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex h-10 w-10 items-center justify-center rounded-[10px] border border-[#E8ECE9] text-[#17231F] transition-colors hover:bg-[#F7F8F7] md:hidden"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-[#E8ECE9] bg-white px-4 py-4 shadow-sm md:hidden">
          <nav aria-label="Mobile navigation" className="flex flex-col gap-1.5">
            {NAV_LINKS.map((item) => {
              const isActive =
                item.matchPrefix !== "/#how-it-works" &&
                Boolean(pathname?.startsWith(item.matchPrefix));
              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setMobileOpen(false)}
                  aria-current={isActive ? "page" : undefined}
                  className={cn(
                    "rounded-lg px-3 py-2.5 text-sm font-medium transition-colors",
                    isActive
                      ? "bg-[#EAF4EE] text-[#173D32]"
                      : "text-[#68736E] hover:bg-[#F7F8F7] hover:text-[#17231F]"
                  )}
                >
                  {item.label}
                </Link>
              );
            })}
            <Link
              href="/#analyze"
              onClick={() => setMobileOpen(false)}
              className="mt-2 inline-flex h-10 items-center justify-center rounded-[10px] bg-[#173D32] px-4 text-sm font-medium text-white hover:bg-[#1E4E40]"
            >
              Analyze a product
            </Link>
          </nav>
        </div>
      )}
    </header>
  );
}
