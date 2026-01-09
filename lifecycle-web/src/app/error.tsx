'use client';

import { useEffect } from 'react';
import { AlertTriangle, RefreshCw, Home } from 'lucide-react';

export default function Error({
    error,
    reset,
}: {
    error: Error & { digest?: string };
    reset: () => void;
}) {
    useEffect(() => {
        // Log the error to console in development
        if (process.env.NODE_ENV === 'development') {
            // console.error('App Error:', error);

        }
    }, [error]);

    return (
        <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] flex items-center justify-center p-6">
            <div className="max-w-md w-full bg-[#181A20] rounded-3xl border border-red-500/30 p-8 shadow-2xl">
                <div className="flex items-center justify-center mb-6">
                    <div className="w-20 h-20 bg-red-500/20 rounded-full flex items-center justify-center">
                        <AlertTriangle className="w-10 h-10 text-red-500" />
                    </div>
                </div>

                <h2 className="text-2xl font-black text-white text-center mb-4 uppercase tracking-tight">
                    Bir Hata Oluştu
                </h2>

                <p className="text-gray-400 text-center mb-6">
                    Uygulama beklenmedik bir hatayla karşılaştı. Lütfen sayfayı yenileyin veya ana sayfaya dönün.
                </p>

                {process.env.NODE_ENV === 'development' && error && (
                    <details className="mb-6 p-4 bg-[#0B0E11] rounded-xl border border-gray-800">
                        <summary className="text-sm text-gray-400 cursor-pointer mb-2 font-bold">
                            Hata Detayları (Dev Only)
                        </summary>
                        <pre className="text-xs text-red-400 overflow-auto whitespace-pre-wrap">
                            {error.message}
                            {error.stack && `\n\n${error.stack}`}
                        </pre>
                    </details>
                )}

                <div className="flex gap-3">
                    <button
                        onClick={reset}
                        className="flex-1 bg-binance-yellow text-black py-4 rounded-xl font-black uppercase text-xs tracking-widest hover:scale-105 transition-all flex items-center justify-center gap-2 shadow-[0_0_20px_rgba(243,186,47,0.3)]"
                    >
                        <RefreshCw className="w-5 h-5" />
                        Tekrar Dene
                    </button>
                    <button
                        onClick={() => window.location.href = '/'}
                        className="flex-1 bg-white/5 border border-white/10 text-white py-4 rounded-xl font-black uppercase text-xs tracking-widest hover:bg-white/10 transition-all flex items-center justify-center gap-2"
                    >
                        <Home className="w-5 h-5" />
                        Ana Sayfa
                    </button>
                </div>

                <p className="text-[10px] text-gray-500 text-center mt-6 font-mono uppercase tracking-widest">
                    Sorun devam ederse destek ile iletişime geçin.
                </p>
            </div>
        </div>
    );
}
