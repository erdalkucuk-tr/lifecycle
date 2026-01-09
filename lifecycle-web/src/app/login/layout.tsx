import { Metadata } from "next";

export const metadata: Metadata = {
    title: "Giriş Yap | Lifecycle.AI",
    robots: {
        index: false,
        follow: false,
        noarchive: true,
        nosnippet: true,
    }
};

export default function LoginLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return children;
}
