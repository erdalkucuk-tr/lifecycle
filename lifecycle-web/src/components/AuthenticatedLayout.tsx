"use client";

import { useSidebar } from "@/providers/SidebarProvider";
import NavigationSidebar from "@/components/NavigationSidebar";
import { Menu } from "lucide-react";

interface AuthenticatedLayoutProps {
    children: React.ReactNode;
    showMobileMenuButton?: boolean;
}

/**
 * Shared layout wrapper for all authenticated pages.
 * Provides consistent sidebar navigation across the app.
 */
export default function AuthenticatedLayout({ 
    children, 
    showMobileMenuButton = true 
}: AuthenticatedLayoutProps) {
    const { isMobileMenuOpen, setIsMobileMenuOpen } = useSidebar();

    return (
        <div className="min-h-screen bg-[#0B0E11] text-white flex font-sans selection:bg-binance-yellow selection:text-black">
            <NavigationSidebar 
                mobileOpen={isMobileMenuOpen} 
                setMobileOpen={setIsMobileMenuOpen} 
            />
            <div className="flex-1 lg:ml-64 flex flex-col h-screen overflow-hidden">
                {children}
            </div>
        </div>
    );
}

/**
 * Mobile menu toggle button for use in page headers
 */
export function MobileMenuButton() {
    const { isMobileMenuOpen, setIsMobileMenuOpen } = useSidebar();
    
    return (
        <button
            onClick={() => setIsMobileMenuOpen(!isMobileMenuOpen)}
            className="lg:hidden bg-white/5 p-2 rounded-lg text-gray-400 hover:text-white hover:bg-white/10 transition-colors"
            aria-label="Toggle menu"
        >
            <Menu size={20} />
        </button>
    );
}
