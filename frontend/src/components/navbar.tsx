"use client";

import React, { useState } from "react";
import Link from "next/link";
import { Menu, X } from "lucide-react";

const NAV_LINKS = [
  { href: "/#how-it-works", label: "How it works" },
  { href: "/#features", label: "Features" },
  { href: "/#about", label: "About" },
];

export function Navbar() {
  const [mobileOpen, setMobileOpen] = useState(false);

  return (
    <header className="sticky top-0 z-30 border-b border-[#E8ECE9] bg-white">
      <div className="mx-auto flex h-16 max-w-6xl items-center justify-between px-4 sm:px-6">
        <Link
          href="/"
          className="inline-flex items-center gap-2.5 rounded-lg py-1 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32]"
        >
          <span
            aria-hidden="true"
            className="flex h-8 w-8 items-center justify-center rounded-[10px] bg-[#173D32] text-xs font-semibold tracking-tight text-white"
          >
            BS
          </span>
          <span className="text-[17px] font-semibold tracking-tight text-[#17231F]">
            BuySure
          </span>
        </Link>

        <nav
          aria-label="Primary navigation"
          className="hidden items-center gap-8 md:flex"
        >
          {NAV_LINKS.map((item) => (
            <Link
              key={item.href}
              href={item.href}
              className="text-sm font-medium text-[#68736E] transition-colors hover:text-[#17231F]"
            >
              {item.label}
            </Link>
          ))}
        </nav>

        <div className="hidden items-center md:flex">
          <Link
            href="/#analyze"
            className="inline-flex h-9 items-center justify-center rounded-[10px] bg-[#173D32] px-4 text-sm font-medium text-white transition-colors hover:bg-[#1E4E40] focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-[#173D32] focus-visible:ring-offset-2"
          >
            Analyze a product
          </Link>
        </div>

        <button
          type="button"
          aria-expanded={mobileOpen}
          aria-label={mobileOpen ? "Close navigation menu" : "Open navigation menu"}
          onClick={() => setMobileOpen((prev) => !prev)}
          className="inline-flex h-9 w-9 items-center justify-center rounded-[10px] border border-[#E8ECE9] text-[#17231F] hover:bg-[#F7F8F7] md:hidden"
        >
          {mobileOpen ? <X className="h-4 w-4" /> : <Menu className="h-4 w-4" />}
        </button>
      </div>

      {mobileOpen && (
        <div className="border-t border-[#E8ECE9] bg-white px-4 py-4 md:hidden">
          <nav aria-label="Mobile navigation" className="flex flex-col gap-3">
            {NAV_LINKS.map((item) => (
              <Link
                key={item.href}
                href={item.href}
                onClick={() => setMobileOpen(false)}
                className="rounded-lg px-2 py-1.5 text-sm font-medium text-[#68736E] hover:bg-[#F7F8F7] hover:text-[#17231F]"
              >
                {item.label}
              </Link>
            ))}
            <Link
              href="/#analyze"
              onClick={() => setMobileOpen(false)}
              className="mt-1 inline-flex h-10 items-center justify-center rounded-[10px] bg-[#173D32] px-4 text-sm font-medium text-white hover:bg-[#1E4E40]"
            >
              Analyze a product
            </Link>
          </nav>
        </div>
      )}
    </header>
  );
}
