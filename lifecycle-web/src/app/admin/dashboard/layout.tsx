import { Metadata } from "next";

export const metadata: Metadata = {
    title: "Super Admin Dashboard | Lifecycle.AI",
    robots: {
        index: false,
        follow: false,
        noarchive: true,
        nosnippet: true,
    }
};

export default function AdminDashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return children;
}
