"use client";

import AuthenticatedLayout from "@/components/AuthenticatedLayout";

export default function SecurityLayout({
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
