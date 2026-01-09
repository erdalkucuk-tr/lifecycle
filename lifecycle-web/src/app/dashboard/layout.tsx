
import Link from 'next/link';

export default function DashboardLayout({
    children,
}: {
    children: React.ReactNode;
}) {
    return (
        <div className="flex min-h-screen">
            {/* Sidebar */}
            <aside className="w-64 bg-zinc-900 border-r border-zinc-800 hidden md:block">
                <div className="p-6">
                    <h1 className="text-xl font-bold tracking-tight text-white">LIFECYCLE</h1>
                    <p className="text-xs text-zinc-500 mt-1">Sovereign Protocol</p>
                </div>
                <nav className="mt-6 px-4 space-y-2">
                    <NavLink href="/dashboard">Overview</NavLink>
                    <NavLink href="/dashboard/trading">Trading</NavLink>
                    <NavLink href="/dashboard/analysis">Analysis</NavLink>
                    <NavLink href="/dashboard/wallet">Wallet</NavLink>
                    <NavLink href="/dashboard/settings">Settings</NavLink>
                </nav>
            </aside>

            {/* Main Content */}
            <div className="flex-1 flex flex-col">
                <header className="h-16 border-b border-zinc-800 bg-zinc-900/50 backdrop-blur flex items-center px-6">
                    <div className="ml-auto flex items-center gap-4">
                        <div className="h-2 w-2 rounded-full bg-green-500 animate-pulse"></div>
                        <span className="text-sm font-medium text-zinc-400">System Normal</span>
                    </div>
                </header>
                <main className="flex-1 p-8 overflow-y-auto">
                    {children}
                </main>
            </div>
        </div>
    );
}

function NavLink({ href, children }: { href: string; children: React.ReactNode }) {
    return (
        <Link
            href={href}
            className="block px-4 py-2 rounded-md text-sm font-medium text-zinc-400 hover:text-white hover:bg-zinc-800 transition-colors"
        >
            {children}
        </Link>
    );
}
