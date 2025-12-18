"use client";

import { useState, useEffect, useCallback } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { Shield, Check, X, Eye, Loader2, AlertCircle, FileText, User } from "lucide-react";

interface KYCSubmission {
    user_id: number;
    email: string;
    kyc_level: string;
    status: string;
    submitted_at: string;
    reviewed_at: string | null;
    rejection_reason: string | null;
}

export default function AdminKYCPage() {
    const { user, token, isAuthenticated } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();

    const [submissions, setSubmissions] = useState<KYCSubmission[]>([]);
    const [loading, setLoading] = useState(true);
    const [actionLoading, setActionLoading] = useState<number | null>(null);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");
    const [selectedUser, setSelectedUser] = useState<number | null>(null);
    const [rejectionReason, setRejectionReason] = useState("");

    useEffect(() => {
        if (!isAuthenticated) {
            router.push("/login");
        }
    }, [isAuthenticated, router]);

    const fetchSubmissions = useCallback(async () => {
        if (!isAuthenticated || !connected) return;
        setLoading(true);
        try {
            const result = await sendCommand("ADMIN_GET_KYC_PENDING", {});
            if (result.success && result.data) {
                setSubmissions(result.data);
            } else {
                setSubmissions([]);
            }
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
        }
    }, [isAuthenticated, connected, sendCommand]);

    // Fetch on connect
    useEffect(() => {
        fetchSubmissions();
    }, [fetchSubmissions]);

    const handleApprove = async (userId: number) => {
        if (!confirm("Are you sure you want to approve this KYC submission?")) {
            return;
        }

        setActionLoading(userId);
        setError("");
        try {
            await sendCommand("ADMIN_APPROVE_KYC", { user_id: userId });
            setSuccess("KYC approved successfully");
            fetchSubmissions();
        } catch (err: any) {
            setError(err.message);
        } finally {
            setActionLoading(null);
        }
    };

    const handleReject = async (userId: number) => {
        if (!rejectionReason.trim()) {
            setError("Please provide a rejection reason");
            return;
        }

        setActionLoading(userId);
        setError("");
        try {
            await sendCommand("ADMIN_REJECT_KYC", { user_id: userId, reason: rejectionReason });
            setSuccess("KYC rejected successfully");
            setSelectedUser(null);
            setRejectionReason("");
            fetchSubmissions();
        } catch (err: any) {
            setError(err.message);
        } finally {
            setActionLoading(null);
        }
    };

    const getStatusColor = (status: string) => {
        switch (status) {
            case "APPROVED":
                return "bg-green-500/10 border-green-500/30 text-green-500";
            case "REJECTED":
                return "bg-red-500/10 border-red-500/30 text-red-500";
            case "PENDING":
                return "bg-yellow-500/10 border-yellow-500/30 text-yellow-500";
            default:
                return "bg-gray-500/10 border-gray-500/30 text-gray-500";
        }
    };

    return (
        <div className="min-h-screen bg-gradient-to-br from-[#0B0E11] via-[#1a1d29] to-[#0B0E11] text-white p-6">
            <div className="max-w-7xl mx-auto">
                {/* Header */}
                <div className="mb-8">
                    <button
                        onClick={() => router.back()}
                        className="text-gray-400 hover:text-white mb-4"
                    >
                        ← Back
                    </button>
                    <h1 className="text-3xl font-bold flex items-center gap-3">
                        <Shield className="w-8 h-8 text-binance-yellow" />
                        KYC Review (Admin)
                    </h1>
                    <p className="text-gray-400 mt-2">
                        Review and approve KYC submissions
                    </p>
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

                {/* Submissions List */}
                {loading ? (
                    <div className="flex items-center justify-center py-20">
                        <Loader2 className="w-8 h-8 animate-spin text-binance-yellow" />
                    </div>
                ) : submissions.length === 0 ? (
                    <div className="bg-[#1a1d29] p-12 rounded-xl border border-gray-800 text-center">
                        <FileText className="w-16 h-16 text-gray-600 mx-auto mb-4" />
                        <p className="text-gray-400">No pending KYC submissions</p>
                    </div>
                ) : (
                    <div className="grid gap-4">
                        {submissions.map((submission) => (
                            <div
                                key={submission.user_id}
                                className="bg-[#1a1d29] p-6 rounded-xl border border-gray-800 hover:border-gray-700 transition-all"
                            >
                                <div className="flex items-start justify-between">
                                    <div className="flex items-start gap-4 flex-1">
                                        <div className="p-3 bg-binance-yellow/20 rounded-xl">
                                            <User className="w-6 h-6 text-binance-yellow" />
                                        </div>

                                        <div className="flex-1">
                                            <div className="flex items-center gap-3 mb-2">
                                                <h3 className="text-lg font-semibold">{submission.email}</h3>
                                                <span className={`px-3 py-1 rounded-full text-xs font-semibold ${getStatusColor(submission.status)}`}>
                                                    {submission.status}
                                                </span>
                                            </div>

                                            <div className="grid grid-cols-1 md:grid-cols-3 gap-3 text-sm text-gray-400">
                                                <div>
                                                    <span className="font-semibold">User ID:</span> {submission.user_id}
                                                </div>
                                                <div>
                                                    <span className="font-semibold">Level:</span> {submission.kyc_level}
                                                </div>
                                                <div>
                                                    <span className="font-semibold">Submitted:</span> {new Date(submission.submitted_at).toLocaleDateString()}
                                                </div>
                                            </div>

                                            {submission.rejection_reason && (
                                                <div className="mt-3 p-3 bg-red-500/10 border border-red-500/30 rounded-lg">
                                                    <p className="text-sm text-red-500">
                                                        <strong>Rejection Reason:</strong> {submission.rejection_reason}
                                                    </p>
                                                </div>
                                            )}
                                        </div>
                                    </div>

                                    {submission.status === "PENDING" && (
                                        <div className="flex gap-2">
                                            <button
                                                onClick={() => handleApprove(submission.user_id)}
                                                disabled={actionLoading === submission.user_id}
                                                className="bg-green-500 hover:bg-green-600 text-white px-4 py-2 rounded-lg font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                                            >
                                                {actionLoading === submission.user_id ? (
                                                    <Loader2 className="w-4 h-4 animate-spin" />
                                                ) : (
                                                    <>
                                                        <Check className="w-4 h-4" />
                                                        Approve
                                                    </>
                                                )}
                                            </button>

                                            <button
                                                onClick={() => setSelectedUser(submission.user_id)}
                                                disabled={actionLoading === submission.user_id}
                                                className="bg-red-500 hover:bg-red-600 text-white px-4 py-2 rounded-lg font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
                                            >
                                                <X className="w-4 h-4" />
                                                Reject
                                            </button>
                                        </div>
                                    )}
                                </div>
                            </div>
                        ))}
                    </div>
                )}

                {/* Rejection Modal */}
                {selectedUser && (
                    <div className="fixed inset-0 bg-black/80 flex items-center justify-center p-6 z-50" onClick={() => setSelectedUser(null)}>
                        <div className="bg-[#1a1d29] rounded-xl border border-gray-800 max-w-md w-full p-6" onClick={(e) => e.stopPropagation()}>
                            <h3 className="text-xl font-bold mb-4">Reject KYC Submission</h3>

                            <div className="mb-6">
                                <label className="block text-sm text-gray-400 mb-2">
                                    Rejection Reason *
                                </label>
                                <textarea
                                    value={rejectionReason}
                                    onChange={(e) => setRejectionReason(e.target.value)}
                                    placeholder="Please provide a clear reason for rejection..."
                                    className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-3 focus:outline-none focus:border-binance-yellow resize-none"
                                    rows={4}
                                />
                            </div>

                            <div className="flex gap-3">
                                <button
                                    onClick={() => {
                                        setSelectedUser(null);
                                        setRejectionReason("");
                                    }}
                                    className="flex-1 bg-gray-800 hover:bg-gray-700 text-white py-3 rounded-xl font-semibold transition-all"
                                >
                                    Cancel
                                </button>
                                <button
                                    onClick={() => handleReject(selectedUser)}
                                    disabled={!rejectionReason.trim() || actionLoading === selectedUser}
                                    className="flex-1 bg-red-500 hover:bg-red-600 text-white py-3 rounded-xl font-semibold transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                                >
                                    {actionLoading === selectedUser ? (
                                        <>
                                            <Loader2 className="w-5 h-5 animate-spin" />
                                            Rejecting...
                                        </>
                                    ) : (
                                        "Confirm Rejection"
                                    )}
                                </button>
                            </div>
                        </div>
                    </div>
                )}

                {/* Info Box */}
                <div className="mt-8 bg-blue-500/10 border border-blue-500/30 p-6 rounded-xl">
                    <h3 className="font-semibold mb-2 flex items-center gap-2">
                        <AlertCircle className="w-5 h-5 text-blue-500" />
                        Review Guidelines
                    </h3>
                    <ul className="text-sm text-gray-400 space-y-1">
                        <li>• Verify that all documents are clear and readable</li>
                        <li>• Check that the ID document is valid and not expired</li>
                        <li>• Ensure the information matches across all documents</li>
                        <li>• For premium KYC, verify the selfie matches the ID photo</li>
                        <li>• Provide clear rejection reasons if documents are insufficient</li>
                    </ul>
                </div>
            </div>
        </div>
    );
}
