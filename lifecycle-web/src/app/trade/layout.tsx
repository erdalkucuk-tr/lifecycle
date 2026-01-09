"use client";

import AuthenticatedLayout from "@/components/AuthenticatedLayout";

export default function TradeLayout({
    children,
}: {
    children: React.ReactNode
}) {
    return (
        <AuthenticatedLayout>
            {children}
        </AuthenticatedLayout>
    );
}

