import { AlertTriangle, CheckCircle, Info, XCircle } from 'lucide-react';
import { ReactNode } from 'react';

interface ConfirmationModalProps {
    isOpen: boolean;
    onClose: () => void;
    onConfirm: () => void;
    title: string;
    message: string | ReactNode;
    confirmText?: string;
    cancelText?: string;
    type?: 'info' | 'warning' | 'danger' | 'success';
    confirmLoading?: boolean;
}

export default function ConfirmationModal({
    isOpen,
    onClose,
    onConfirm,
    title,
    message,
    confirmText = 'Confirm',
    cancelText = 'Cancel',
    type = 'info',
    confirmLoading = false
}: ConfirmationModalProps) {
    if (!isOpen) return null;

    const getIcon = () => {
        switch (type) {
            case 'warning':
                return <AlertTriangle className="w-12 h-12 text-yellow-500" />;
            case 'danger':
                return <XCircle className="w-12 h-12 text-red-500" />;
            case 'success':
                return <CheckCircle className="w-12 h-12 text-green-500" />;
            default:
                return <Info className="w-12 h-12 text-blue-500" />;
        }
    };

    const getConfirmButtonClass = () => {
        switch (type) {
            case 'danger':
                return 'bg-red-500 hover:bg-red-600 text-white';
            case 'warning':
                return 'bg-yellow-500 hover:bg-yellow-600 text-black';
            case 'success':
                return 'bg-green-500 hover:bg-green-600 text-white';
            default:
                return 'bg-binance-yellow hover:bg-yellow-400 text-black';
        }
    };

    return (
        <div
            className="fixed inset-0 bg-black/80 flex items-center justify-center p-6 z-[10000]"
            onClick={onClose}
        >
            <div
                className="bg-[#1a1d29] rounded-xl border border-gray-700 max-w-md w-full p-6 shadow-2xl"
                onClick={(e) => e.stopPropagation()}
            >
                {/* Icon */}
                <div className="flex justify-center mb-4">
                    {getIcon()}
                </div>

                {/* Title */}
                <h3 className="text-xl font-bold text-white text-center mb-3">
                    {title}
                </h3>

                {/* Message */}
                <div className="text-gray-400 text-center mb-6">
                    {message}
                </div>

                {/* Buttons */}
                <div className="flex gap-3">
                    <button
                        onClick={onClose}
                        disabled={confirmLoading}
                        className="flex-1 px-4 py-3 bg-gray-700 hover:bg-gray-600 text-white rounded-lg font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
                    >
                        {cancelText}
                    </button>
                    <button
                        onClick={onConfirm}
                        disabled={confirmLoading}
                        className={`flex-1 px-4 py-3 rounded-lg font-semibold transition-colors disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2 ${getConfirmButtonClass()}`}
                    >
                        {confirmLoading ? (
                            <>
                                <div className="w-5 h-5 border-2 border-current border-t-transparent rounded-full animate-spin" />
                                Processing...
                            </>
                        ) : (
                            confirmText
                        )}
                    </button>
                </div>
            </div>
        </div>
    );
}
