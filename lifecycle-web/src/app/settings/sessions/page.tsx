"use client";

import { useState, useCallback, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { useRouter } from "next/navigation";
import { Monitor, Smartphone, Tablet, MapPin, Clock, LogOut, AlertCircle, Loader2, Check } from "lucide-react";

interface Session {
    session_id: string;
    device_type: string;
    device_name: string;
    ip_address: string;
    location: string;
    last_active: string;
    is_current: boolean;
}

export default function SessionManagementPage() {
    const { user, token, isAuthenticated } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();

    const [sessions, setSessions] = useState<Session[]>([]);
    const [loading, setLoading] = useState(true);
    const [actionLoading, setActionLoading] = useState<string | null>(null);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    const fetchSessions = useCallback(async () => {
        if (!connected) return;
        setLoading(true);
        try {
            const result = await sendCommand("GET_SESSIONS", {});
            if (result.success) {
                setSessions(result.data || []);
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchSessions();
    }, [fetchSessions]);

    const handleLogoutAll = async () => {
        if (!confirm("Are you sure you want to logout from all devices? You will need to login again.")) {
            return;
        }

        setActionLoading("all");
        setError("");
        try {
            const result = await sendCommand("LOGOUT_ALL_SESSIONS", {});
            if (result.success) {
                setSuccess("Logged out from all devices successfully");
                setTimeout(() => {
                    router.push("/login");
                }, 1500);
            } else {
                throw new Error(result.error || "Failed to logout from all devices");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setActionLoading(null);
        }
    };

    const handleRevokeSession = async (sessionId: string) => {
        if (!confirm("Are you sure you want to revoke this session?")) {
            return;
        }

        setActionLoading(sessionId);
        setError("");
        try {
            const result = await sendCommand("REVOKE_SESSION", { session_id: sessionId });
            if (result.success) {
                setSuccess("Session revoked successfully");
                fetchSessions();
            } else {
                throw new Error(result.error || "Failed to revoke session");
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setActionLoading(null);
        }
    };

    const getDeviceIcon = (deviceType: string) => {
        switch (deviceType.toLowerCase()) {
            case "mobile":
                return <Smartphone className="w-6 h-6" />;
            case "tablet":
                return <Tablet className="w-6 h-6" />;
            default:
                return <Monitor className="w-6 h-6" />;
        }
    };

    const formatLastActive = (timestamp: string) => {
        const date = new Date(timestamp);
        const now = new Date();
        const diff = now.getTime() - date.getTime();
        const minutes = Math.floor(diff / 60000);
        const hours = Math.floor(minutes / 60);
        const days = Math.floor(hours / 24);

        if (minutes < 1) return "Just now";
        if (minutes < 60) return `${minutes}m ago`;
        if (hours < 24) return `${hours}h ago`;
        return `${days}d ago`;
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] text-white p-6">
            <div className="max-w-6xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <button
                        onClick={() => router.back()}
                        className="text-gray-400 hover:text-white mb-4"
                    >
                        ← Back
                    </button>
                    <div className="flex items-center justify-between">
                        <div>
                            <h1 className="text-3xl font-bold flex items-center gap-3">
                                <Monitor className="w-8 h-8 text-binance-yellow" />
                                Active Sessions
                            </h1>
                            <p className="text-gray-400 mt-2">
                                Manage your active sessions across all devices
                            </p>
                        </div>
                        <button
                            onClick={handleLogoutAll}
                            disabled={actionLoading === "all"}
                            className="bg-red-500 hover:bg-red-600 text-white px-6 py-3 rounded-xl font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                        >
                            {actionLoading === "all" ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Logging out...
                                </>
                            ) : (
                                <>
                                    <LogOut className="w-5 h-5" />
                                    Logout All Devices
                                </>
                            )}
                        </button>
                    </div>
                </div>

                {/* Error/Success Messages */}
                {error && (
                    <div className="bg-red-500/10 border border-red-500/30 p-4 rounded-xl mb-6 flex items-center gap-3">
                        <AlertCircle className="w-5 h-5 text-red-500" />
                        <p className="text-red-500">{error}</p>
                    </div>
                )}

                {success && (
                    <div className="bg-green-500/10 border border-green-500/30 p-4 rounded-xl mb-6 flex items-center gap-3">
                        <Check className="w-5 h-5 text-green-500" />
                        <p className="text-green-500">{success}</p>
                    </div>
                )}

                {/* Sessions List */}
                {loading ? (
                    <div className="flex items-center justify-center py-20">
                        <Loader2 className="w-8 h-8 animate-spin text-binance-yellow" />
                    </div>
                ) : sessions.length === 0 ? (
                    <div className="bg-[#1a1d29] p-12 rounded-xl border border-gray-800 text-center">
                        <Monitor className="w-16 h-16 text-gray-600 mx-auto mb-4" />
                        <p className="text-gray-400">No active sessions found</p>
                    </div>
                ) : (
                    <div className="grid gap-4">
                        {sessions.map((session) => (
                            <div
                                key={session.session_id}
                                className={`bg-[#1a1d29] p-6 rounded-xl border ${session.is_current ? 'border-binance-yellow' : 'border-gray-800'} hover:border-gray-700 transition-all`}
                            >
                                <div className="flex items-start justify-between">
                                    <div className="flex items-start gap-4 flex-1">
                                        <div className={`p-3 rounded-xl ${session.is_current ? 'bg-binance-yellow/20 text-binance-yellow' : 'bg-gray-800 text-gray-400'}`}>
                                            {getDeviceIcon(session.device_type)}
                                        </div>

                                        <div className="flex-1">
                                            <div className="flex items-center gap-2 mb-2">
                                                <h3 className="text-lg font-semibold">{session.device_name}</h3>
                                                {session.is_current && (
                                                    <span className="bg-binance-yellow text-black text-xs px-2 py-1 rounded-full font-semibold">
                                                        Current
                                                    </span>
                                                )}
                                            </div>

                                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm">
                                                <div className="flex items-center gap-2 text-gray-400">
                                                    <MapPin className="w-4 h-4" />
                                                    <span>{session.ip_address}</span>
                                                </div>
                                                <div className="flex items-center gap-2 text-gray-400">
                                                    <MapPin className="w-4 h-4" />
                                                    <span>{session.location || "Unknown"}</span>
                                                </div>
                                                <div className="flex items-center gap-2 text-gray-400">
                                                    <Clock className="w-4 h-4" />
                                                    <span>Active {formatLastActive(session.last_active)}</span>
                                                </div>
                                            </div>
                                        </div>
                                    </div>

                                    {!session.is_current && (
                                        <button
                                            onClick={() => handleRevokeSession(session.session_id)}
                                            disabled={actionLoading === session.session_id}
                                            className="bg-red-500/10 hover:bg-red-500/20 text-red-500 px-4 py-2 rounded-lg font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                                        >
                                            {actionLoading === session.session_id ? (
                                                <Loader2 className="w-4 h-4 animate-spin" />
                                            ) : (
                                                <>
                                                    <LogOut className="w-4 h-4" />
                                                    Revoke
                                                </>
                                            )}
                                        </button>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {/* Info Box */}
                <div className="mt-8 bg-blue-500/10 border border-blue-500/30 p-6 rounded-xl">
                    <h3 className="font-semibold mb-2 flex items-center gap-2">
                        <AlertCircle className="w-5 h-5 text-blue-500" />
                        Security Tip
                    </h3>
                    <p className="text-sm text-gray-400">
                        If you see any suspicious sessions that you don't recognize, revoke them immediately and change your password.
                        Always logout from public or shared devices.
                    </p>
                </div>
            </div>
        </div>
    );
}
