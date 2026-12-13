import type { Config } from "tailwindcss";

const config: Config = {
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      colors: {
        canvas: "#FFFFFF",
        surface: "#F7F8F7",
        ink: {
          DEFAULT: "#17231F",
          muted: "#68736E",
        },
        brand: {
          DEFAULT: "#173D32",
          accent: "#25845C",
          soft: "#EAF4EE",
        },
        line: "#E8ECE9",
      },
      fontFamily: {
        sans: [
          "Inter",
          "Geist",
          "ui-sans-serif",
          "system-ui",
          "-apple-system",
          "BlinkMacSystemFont",
          "Segoe UI",
          "Roboto",
          "sans-serif",
        ],
        mono: [
          "ui-monospace",
          "SFMono-Regular",
          "Menlo",
          "Monaco",
          "Consolas",
          "monospace",
        ],
      },
      borderRadius: {
        card: "12px",
        panel: "14px",
      },
      boxShadow: {
        subtle: "0 1px 2px 0 rgba(23, 35, 31, 0.04)",
      },
    },
  },
  plugins: [],
};

export default config;
