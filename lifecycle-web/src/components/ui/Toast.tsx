"use client";

import { X, CheckCircle, AlertCircle, Info } from "lucide-react";
import { useEffect, useState } from "react";

export type ToastType = "success" | "error" | "info" | "warning";

export interface ToastProps {
    id: string;
    message: string;
    type: ToastType;
    duration?: number;
    onClose: (id: string) => void;
}

export const Toast = ({ id, message, type, duration = 3000, onClose }: ToastProps) => {
    useEffect(() => {
        const timer = setTimeout(() => {
            onClose(id);
        }, duration);
        return () => clearTimeout(timer);
    }, [id, duration, onClose]);

    const styles = {
        success: "bg-trade-green/10 border-trade-green text-trade-green",
        error: "bg-trade-red/10 border-trade-red text-trade-red",
        info: "bg-blue-500/10 border-blue-500 text-blue-500",
        warning: "bg-yellow-500/10 border-yellow-500 text-yellow-500"
    };

    const icons = {
        success: <CheckCircle size={18} />,
        error: <AlertCircle size={18} />,
        info: <Info size={18} />,
        warning: <AlertCircle size={18} />
    };

    return (
        <div className={`flex items-center gap-3 px-4 py-3 rounded-lg border backdrop-blur-md shadow-lg mb-2 animate-in slide-in-from-right-full transition-all ${styles[type]}`}>
            {icons[type]}
            <p className="text-sm font-medium">{message}</p>
            <button onClick={() => onClose(id)} className="opacity-70 hover:opacity-100 transition-opacity">
                <X size={16} />
            </button>
        </div>
    );
};
