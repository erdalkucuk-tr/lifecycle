import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import ReactQueryProvider from "@/providers/ReactQueryProvider";
import { AuthProvider } from "@/providers/AuthProvider";
import { WebSocketProvider } from "@/providers/WebSocketProvider";
import { ThemeProvider } from "@/providers/ThemeProvider";
import { ToastProvider } from "@/providers/ToastProvider";
import { BackendWebSocketProvider } from "@/providers/BackendWebSocketProvider";
import { BinanceDataProvider } from "@/providers/BinanceDataProvider";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
    title: {
        default: "Lifecycle - Sovereign Financial Operating System",
        template: "%s | Lifecycle Sovereign"
    },
    description: "Uçtan uca sovereign finansal işletim sistemi ve otonom ticaret ağı.",
    robots: {
        index: false,
        follow: false,
        googleBot: {
            index: false,
            follow: false,
        },
    },
};

export const viewport = {
    themeColor: "#0B0E11",
    width: "device-width",
    initialScale: 1,
    maximumScale: 1,
    userScalable: false,
};

import { SidebarProvider } from "@/providers/SidebarProvider";

export default function RootLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <html lang="tr" suppressHydrationWarning>
            <body className={`${inter.className} bg-[var(--background)] text-[var(--foreground)] antialiased selection:bg-binance-yellow selection:text-black`}>
                <ThemeProvider>
                    <ReactQueryProvider>
                        <AuthProvider>
                            <ToastProvider>
                                <WebSocketProvider>
                                    <BackendWebSocketProvider>
                                        <BinanceDataProvider>
                                            <SidebarProvider>
                                                {children}
                                            </SidebarProvider>
                                        </BinanceDataProvider>
                                    </BackendWebSocketProvider>
                                </WebSocketProvider>
                            </ToastProvider>
                        </AuthProvider>
                    </ReactQueryProvider>
                </ThemeProvider>
            </body>
        </html>
    );
}

