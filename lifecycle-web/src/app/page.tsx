import { Metadata } from "next";
import LandingPage from "./landing/page";

export const metadata: Metadata = {
    title: "Lifecycle - Sovereign Financial Operating System",
    description: "Profesyonel kripto otomasyon platformu. Uçtan uca sovereign finansal işletim sistemi.",
    robots: {
        index: true,
        follow: true,
        googleBot: {
            index: true,
            follow: true,
        },
    },
    openGraph: {
        title: "Lifecycle - Sovereign Financial Operating System",
        description: "Profesyonel kripto otomasyon platformu.",
        url: "https://lifecycle.tr",
        siteName: "Lifecycle",
        type: "website",
    },
};

// Root page now shows the landing page
export default function Home() {
    return <LandingPage />;
}
