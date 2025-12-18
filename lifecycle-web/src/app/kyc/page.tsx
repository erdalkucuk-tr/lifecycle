"use client";

import { useState, useCallback, useEffect } from "react";
import { useAuth } from "@/providers/AuthProvider";
import { useRouter } from "next/navigation";
import { useBackendWebSocket } from "@/providers/BackendWebSocketProvider";
import { ENDPOINTS } from "@/utils/endpoints";
import { FileText, Upload, Check, AlertCircle, Loader2, Shield, Camera } from "lucide-react";



export default function KYCPage() {
    const { user, token, isAuthenticated } = useAuth();
    const router = useRouter();
    const { sendCommand, connected } = useBackendWebSocket();

    const [loading, setLoading] = useState(false);
    const [status, setStatus] = useState<any>(null);
    const [error, setError] = useState("");
    const [success, setSuccess] = useState("");

    // Form state
    const [kycLevel, setKycLevel] = useState("BASIC");
    const [idDocument, setIdDocument] = useState<File | null>(null);
    const [proofOfAddress, setProofOfAddress] = useState<File | null>(null);
    const [selfie, setSelfie] = useState<File | null>(null);

    const fetchStatus = useCallback(async () => {
        if (!connected) return;
        try {
            const result = await sendCommand("GET_KYC_STATUS", {});
            if (result.success && result.data) {
                setStatus(result.data);
            }
        } catch (err) {
            console.error("Failed to fetch KYC status:", err);
        }
    }, [sendCommand, connected]);

    // Fetch on connect
    useEffect(() => {
        fetchStatus();
    }, [fetchStatus]);

    const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>, setter: (file: File | null) => void) => {
        const file = e.target.files?.[0];
        if (file) {
            // Validate file size (max 5MB)
            if (file.size > 5 * 1024 * 1024) {
                setError("File size must be less than 5MB");
                return;
            }
            // Validate file type
            if (!file.type.startsWith("image/")) {
                setError("Only image files are allowed");
                return;
            }
            setter(file);
            setError("");
        }
    };

    const handleSubmit = async (e: React.FormEvent) => {
        e.preventDefault();

        if (!idDocument) {
            setError("ID document is required");
            return;
        }

        setLoading(true);
        setError("");

        try {
            const formData = new FormData();
            formData.append("kyc_level", kycLevel);
            formData.append("id_document", idDocument);
            if (proofOfAddress) formData.append("proof_of_address", proofOfAddress);
            if (selfie) formData.append("selfie", selfie);

            const res = await fetch(ENDPOINTS.KYC.SUBMIT, {
                method: "POST",
                headers: { Authorization: `Bearer ${token}` },
                body: formData
            });

            if (!res.ok) {
                const data = await res.json();
                throw new Error(data.detail || "Failed to submit KYC");
            }

            setSuccess("KYC documents submitted successfully! We'll review them shortly.");
            setTimeout(() => {
                fetchStatus();
                setIdDocument(null);
                setProofOfAddress(null);
                setSelfie(null);
            }, 2000);
        } catch (err: any) {
            setError(err.message);
        } finally {
            setLoading(false);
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
            <div className="max-w-4xl mx-auto">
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
                        KYC Verification
                    </h1>
                    <p className="text-gray-400 mt-2">
                        Complete your identity verification to unlock all features
                    </p>
                </div>

                {/* Status Card */}
                {status && (
                    <div className={`p-6 rounded-xl mb-6 border ${getStatusColor(status.status)}`}>
                        <div className="flex items-center justify-between">
                            <div>
                                <h3 className="text-xl font-semibold">
                                    KYC Status: {status.status}
                                </h3>
                                <p className="text-gray-400 mt-1">
                                    Level: {status.kyc_level || "None"}
                                </p>
                                {status.rejection_reason && (
                                    <p className="text-red-500 mt-2">
                                        Reason: {status.rejection_reason}
                                    </p>
                                )}
                            </div>
                            <div className={`w-16 h-16 rounded-full flex items-center justify-center ${status.status === 'APPROVED' ? 'bg-green-500' : status.status === 'PENDING' ? 'bg-yellow-500' : 'bg-gray-500'}`}>
                                {status.status === 'APPROVED' ? (
                                    <Check className="w-8 h-8 text-white" />
                                ) : (
                                    <FileText className="w-8 h-8 text-white" />
                                )}
                            </div>
                        </div>
                    </div>
                )}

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

                {/* KYC Form */}
                {(!status || status.status === "NONE" || status.status === "REJECTED") && (
                    <form onSubmit={handleSubmit} className="bg-[#1a1d29] p-8 rounded-xl border border-gray-800">
                        <h2 className="text-2xl font-bold mb-6">Submit KYC Documents</h2>

                        {/* KYC Level */}
                        <div className="mb-6">
                            <label className="block text-sm text-gray-400 mb-2">
                                KYC Level
                            </label>
                            <select
                                value={kycLevel}
                                onChange={(e) => setKycLevel(e.target.value)}
                                className="w-full bg-[#0B0E11] border border-gray-800 rounded-lg px-4 py-3 focus:outline-none focus:border-binance-yellow"
                            >
                                <option value="BASIC">Basic (ID Document)</option>
                                <option value="ADVANCED">Advanced (ID + Proof of Address)</option>
                                <option value="PREMIUM">Premium (ID + Address + Selfie)</option>
                            </select>
                        </div>

                        {/* ID Document */}
                        <div className="mb-6">
                            <label className="block text-sm text-gray-400 mb-2">
                                ID Document * (Passport, Driver's License, or National ID)
                            </label>
                            <div className="relative">
                                <input
                                    type="file"
                                    accept="image/*"
                                    onChange={(e) => handleFileChange(e, setIdDocument)}
                                    className="hidden"
                                    id="id-document"
                                />
                                <label
                                    htmlFor="id-document"
                                    className="flex items-center justify-center gap-3 w-full bg-[#0B0E11] border-2 border-dashed border-gray-800 rounded-lg p-8 cursor-pointer hover:border-binance-yellow transition-all"
                                >
                                    {idDocument ? (
                                        <>
                                            <Check className="w-6 h-6 text-green-500" />
                                            <span className="text-green-500">{idDocument.name}</span>
                                        </>
                                    ) : (
                                        <>
                                            <Upload className="w-6 h-6 text-gray-400" />
                                            <span className="text-gray-400">Click to upload ID document</span>
                                        </>
                                    )}
                                </label>
                            </div>
                        </div>

                        {/* Proof of Address (Advanced/Premium) */}
                        {(kycLevel === "ADVANCED" || kycLevel === "PREMIUM") && (
                            <div className="mb-6">
                                <label className="block text-sm text-gray-400 mb-2">
                                    Proof of Address (Utility Bill, Bank Statement)
                                </label>
                                <div className="relative">
                                    <input
                                        type="file"
                                        accept="image/*"
                                        onChange={(e) => handleFileChange(e, setProofOfAddress)}
                                        className="hidden"
                                        id="proof-of-address"
                                    />
                                    <label
                                        htmlFor="proof-of-address"
                                        className="flex items-center justify-center gap-3 w-full bg-[#0B0E11] border-2 border-dashed border-gray-800 rounded-lg p-8 cursor-pointer hover:border-binance-yellow transition-all"
                                    >
                                        {proofOfAddress ? (
                                            <>
                                                <Check className="w-6 h-6 text-green-500" />
                                                <span className="text-green-500">{proofOfAddress.name}</span>
                                            </>
                                        ) : (
                                            <>
                                                <Upload className="w-6 h-6 text-gray-400" />
                                                <span className="text-gray-400">Click to upload proof of address</span>
                                            </>
                                        )}
                                    </label>
                                </div>
                            </div>
                        )}

                        {/* Selfie (Premium) */}
                        {kycLevel === "PREMIUM" && (
                            <div className="mb-6">
                                <label className="block text-sm text-gray-400 mb-2">
                                    Selfie with ID Document
                                </label>
                                <div className="relative">
                                    <input
                                        type="file"
                                        accept="image/*"
                                        onChange={(e) => handleFileChange(e, setSelfie)}
                                        className="hidden"
                                        id="selfie"
                                    />
                                    <label
                                        htmlFor="selfie"
                                        className="flex items-center justify-center gap-3 w-full bg-[#0B0E11] border-2 border-dashed border-gray-800 rounded-lg p-8 cursor-pointer hover:border-binance-yellow transition-all"
                                    >
                                        {selfie ? (
                                            <>
                                                <Check className="w-6 h-6 text-green-500" />
                                                <span className="text-green-500">{selfie.name}</span>
                                            </>
                                        ) : (
                                            <>
                                                <Camera className="w-6 h-6 text-gray-400" />
                                                <span className="text-gray-400">Click to upload selfie</span>
                                            </>
                                        )}
                                    </label>
                                </div>
                            </div>
                        )}

                        {/* Submit Button */}
                        <button
                            type="submit"
                            disabled={loading || !idDocument}
                            className="w-full bg-binance-yellow text-black font-semibold py-4 rounded-xl hover:bg-yellow-400 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
                        >
                            {loading ? (
                                <>
                                    <Loader2 className="w-5 h-5 animate-spin" />
                                    Submitting...
                                </>
                            ) : (
                                <>
                                    <Upload className="w-5 h-5" />
                                    Submit KYC Documents
                                </>
                            )}
                        </button>

                        {/* Info */}
                        <div className="mt-6 p-4 bg-blue-500/10 border border-blue-500/30 rounded-xl">
                            <p className="text-sm text-gray-400">
                                <strong>Note:</strong> All documents must be clear, valid, and not expired.
                                Processing typically takes 1-3 business days.
                            </p>
                        </div>
                    </form>
                )}

                {/* Pending Status */}
                {status?.status === "PENDING" && (
                    <div className="bg-[#1a1d29] p-12 rounded-xl border border-gray-800 text-center">
                        <Loader2 className="w-16 h-16 text-binance-yellow mx-auto mb-4 animate-spin" />
                        <h3 className="text-2xl font-bold mb-2">KYC Under Review</h3>
                        <p className="text-gray-400">
                            Your documents are being reviewed. This typically takes 1-3 business days.
                        </p>
                    </div>
                )}

                {/* Approved Status */}
                {status?.status === "APPROVED" && (
                    <div className="bg-green-500/10 border border-green-500/30 p-12 rounded-xl text-center">
                        <Check className="w-16 h-16 text-green-500 mx-auto mb-4" />
                        <h3 className="text-2xl font-bold mb-2 text-green-500">KYC Approved!</h3>
                        <p className="text-gray-400">
                            Your identity has been verified. You now have full access to all features.
                        </p>
                    </div>
                )}
            </div>
        </div>
    );
}
