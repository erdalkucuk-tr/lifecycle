import { useEffect, useCallback } from 'react';

interface KeyboardShortcut {
    key: string;
    ctrl?: boolean;
    shift?: boolean;
    alt?: boolean;
    action: () => void;
    description: string;
}

export function useKeyboardShortcuts(shortcuts: KeyboardShortcut[]) {
    const handleKeyPress = useCallback((event: KeyboardEvent) => {
        for (const shortcut of shortcuts) {
            const ctrlMatch = shortcut.ctrl ? event.ctrlKey || event.metaKey : !event.ctrlKey && !event.metaKey;
            const shiftMatch = shortcut.shift ? event.shiftKey : !event.shiftKey;
            const altMatch = shortcut.alt ? event.altKey : !event.altKey;
            const keyMatch = event.key.toLowerCase() === shortcut.key.toLowerCase();

            if (ctrlMatch && shiftMatch && altMatch && keyMatch) {
                event.preventDefault();
                shortcut.action();
                break;
            }
        }
    }, [shortcuts]);

    useEffect(() => {
        window.addEventListener('keydown', handleKeyPress);
        return () => window.removeEventListener('keydown', handleKeyPress);
    }, [handleKeyPress]);
}

// Predefined shortcuts
export const commonShortcuts = {
    save: { key: 's', ctrl: true, description: 'Save' },
    close: { key: 'Escape', description: 'Close modal/dialog' },
    search: { key: 'k', ctrl: true, description: 'Search' },
    help: { key: '?', shift: true, description: 'Show help' },
    refresh: { key: 'r', ctrl: true, description: 'Refresh' },
};

// Keyboard shortcuts help modal component
export function KeyboardShortcutsHelp({
    shortcuts,
    isOpen,
    onClose
}: {
    shortcuts: KeyboardShortcut[];
    isOpen: boolean;
    onClose: () => void;
}) {
    if (!isOpen) return null;

    const formatShortcut = (shortcut: KeyboardShortcut) => {
        const keys = [];
        if (shortcut.ctrl) keys.push('Ctrl');
        if (shortcut.shift) keys.push('Shift');
        if (shortcut.alt) keys.push('Alt');
        keys.push(shortcut.key.toUpperCase());
        return keys.join(' + ');
    };

    return (
        <div
            className="fixed inset-0 bg-black/80 flex items-center justify-center p-6 z-[10000]"
            onClick={onClose}
        >
            <div
                className="bg-[#1a1d29] rounded-xl border border-gray-700 max-w-2xl w-full p-6 shadow-2xl max-h-[80vh] overflow-y-auto"
                onClick={(e) => e.stopPropagation()}
            >
                <h2 className="text-2xl font-bold text-white mb-6">⌨️ Keyboard Shortcuts</h2>

                <div className="space-y-3">
                    {shortcuts.map((shortcut, index) => (
                        <div
                            key={index}
                            className="flex items-center justify-between p-3 bg-[#0B0E11] rounded-lg"
                        >
                            <span className="text-gray-400">{shortcut.description}</span>
                            <kbd className="px-3 py-1 bg-gray-700 text-white rounded font-mono text-sm">
                                {formatShortcut(shortcut)}
                            </kbd>
                        </div>
                    ))}
                </div>

                <button
                    onClick={onClose}
                    className="mt-6 w-full bg-binance-yellow text-black py-3 rounded-lg font-semibold hover:bg-yellow-400 transition-colors"
                >
                    Close
                </button>
            </div>
        </div>
    );
}
