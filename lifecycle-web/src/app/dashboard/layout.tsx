import { Metadata } from "next";

export const metadata: Metadata = {
    title: "Dashboard | Lifecycle.AI",
    robots: {
        index: false,
        follow: false,
        noarchive: true,
        nosnippet: true,
    }
};

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return children;
}
