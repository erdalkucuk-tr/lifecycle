"use client";

import AuthenticatedLayout from "@/components/AuthenticatedLayout";

export default function FinanceLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <AuthenticatedLayout>
            {children}
        </AuthenticatedLayout>
    );
}
