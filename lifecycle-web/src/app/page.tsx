import { Metadata } from "next";
import LandingPage from "./landing/page";

export const metadata: Metadata = {
    title: "Lifecycle Scalping AI Trading Bot",
    description: "Profesyonel kripto otomasyon platformu.",
};

// Root page now shows the landing page
export default function Home() {
    return <LandingPage />;
}
