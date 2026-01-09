import type { Config } from "tailwindcss";

const config: Config = {
    content: [
        "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
        "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
        "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
    ],
    theme: {
        extend: {
            screens: {
                '3xl': '1920px',
                '4k': '3840px', // Wall Street Mode
            },
            colors: {
                background: "var(--background)",
                foreground: "var(--foreground)",
                "binance-black": "#0B0E11",
                "binance-gray": "#1E2329",
                "binance-yellow": "#F3BA2F", // Sovereign Gold (Absolute Sovereign)
                "trade-green": "#0ECB81",
                "trade-red": "#F6465D",
            },
        },
    },
    plugins: [],
};
export default config;
