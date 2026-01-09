'use client';

import { Inter } from 'next/font/google';
import { AlertTriangle, RefreshCw, Home } from 'lucide-react';

const inter = Inter({ subsets: ['latin'] });

export default function GlobalError({
    error,
    reset,
}: {
    error: Error & { digest?: string };
    reset: () => void;
}) {
    return (
        <html lang="tr">
            <body className={`${inter.className} bg-[#0B0E11] antialiased`}>
                <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] flex items-center justify-center p-6">
                    <div className="max-w-md w-full bg-[#181A20] rounded-3xl border border-red-500/30 p-8 shadow-2xl">
                        <div className="flex items-center justify-center mb-6">
                            <div className="w-20 h-20 bg-red-500/20 rounded-full flex items-center justify-center">
                                <AlertTriangle className="w-10 h-10 text-red-500" />
                            </div>
                        </div>

                        <h2 className="text-2xl font-black text-white text-center mb-4 uppercase tracking-tight">
                            Kritik Hata
                        </h2>

                        <p className="text-gray-400 text-center mb-6">
                            Uygulama kritik bir hatayla karşılaştı. Lütfen sayfayı yenileyin.
                        </p>

                        <div className="flex gap-3">
                            <button
                                onClick={reset}
                                className="flex-1 bg-yellow-500 text-black py-4 rounded-xl font-black uppercase text-xs tracking-widest hover:bg-yellow-400 transition-colors flex items-center justify-center gap-2"
                            >
                                <RefreshCw className="w-5 h-5" />
                                Tekrar Dene
                            </button>
                            <button
                                onClick={() => window.location.href = '/'}
                                className="flex-1 bg-gray-700 text-white py-4 rounded-xl font-black uppercase text-xs tracking-widest hover:bg-gray-600 transition-colors flex items-center justify-center gap-2"
                            >
                                <Home className="w-5 h-5" />
                                Ana Sayfa
                            </button>
                        </div>
                    </div>
                </div>
            </body>
        </html>
    );
}
