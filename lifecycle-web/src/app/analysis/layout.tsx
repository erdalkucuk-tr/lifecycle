"use client";

import AuthenticatedLayout from "@/components/AuthenticatedLayout";

export default function AnalysisLayout({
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
