import type { Metadata } from "next";
import { Inter } from "next/font/google";
import "./globals.css";
import ReactQueryProvider from "@/providers/ReactQueryProvider";
import { AuthProvider } from "@/providers/AuthProvider";
import { WebSocketProvider } from "@/providers/WebSocketProvider";
import { ThemeProvider } from "@/providers/ThemeProvider";
import { ToastProvider } from "@/providers/ToastProvider";
import { BackendWebSocketProvider } from "@/providers/BackendWebSocketProvider";

const inter = Inter({ subsets: ["latin"] });

export const metadata: Metadata = {
    title: {
        default: "Lifecycle Scalping AI Trading Bot",
        template: "%s | Lifecycle Scalping AI"
    },
    description: "Profesyonel kripto otomasyon platformu.",
};

export const viewport = {
    themeColor: "#0B0E11",
    width: "device-width",
    initialScale: 1,
    maximumScale: 1,
    userScalable: false, // Prevent zooming for app feel
};

export default function RootLayout({
    children,
}: Readonly<{
    children: React.ReactNode;
}>) {
    return (
        <html lang="tr" suppressHydrationWarning>
            <body className={`${inter.className} bg-[var(--background)] text-[var(--foreground)] antialiased selection:bg-binance-yellow selection:text-black`}>
                <ThemeProvider>
                    <ReactQueryProvider>
                        <AuthProvider>
                            <ToastProvider>
                                <WebSocketProvider>
                                    <BackendWebSocketProvider>
                                        {children}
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

