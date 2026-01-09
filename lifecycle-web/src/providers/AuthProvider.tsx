"use client";

import { createContext, useContext, useEffect, useState, ReactNode, useCallback } from "react";
import { SOVEREIGN_EMAIL } from "@/lib/config";

interface User {
    id: number;
    email: string;
    name?: string;
    role: "admin" | "user";
    is_active: boolean;
    is_approved: boolean;
    created_at?: string;
    phone?: string;
    binance_id?: string;
}

interface AuthContextType {
    user: User | null;
    token: string | null;
    isLoading: boolean;
    isAuthenticated: boolean;
    isApproved: boolean;  // NEW: Quick check for approval status
    isAdmin: boolean;     // NEW: Quick check for admin status
    login: (email: string, password: string) => Promise<User | null>;
    logout: () => void;
    register: (email: string, password: string, name?: string) => Promise<void>;
    refreshUser: () => Promise<void>;  // NEW: Refresh user data from server
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

import { API_BASE_URL, ENDPOINTS } from "@/utils/endpoints";

export function AuthProvider({ children }: { children: ReactNode }) {
    const [user, setUser] = useState<User | null>(null);
    const [token, setToken] = useState<string | null>(null);
    const [isLoading, setIsLoading] = useState(true);

    const normalizeUser = (userData: any): User => {
        let role: "admin" | "user" = "user";

        // Admin check using central config
        if (userData.email === SOVEREIGN_EMAIL) {
            role = "admin";
        } else {
            // Map existing roles
            if (["SUPER_ADMIN", "super_admin", "ADMIN", "admin", "Yonetici", "YÖNETİCİ"].includes(userData.role)) {
                role = "admin";
            } else {
                role = "user";
            }
        }

        return {
            ...userData,
            role
        };
    };

    const fetchCurrentUser = useCallback(async (accessToken: string) => {
        try {
            const res = await fetch(ENDPOINTS.AUTH.ME, {
                headers: {
                    Authorization: `Bearer ${accessToken}`,
                },
            });
            if (res.ok) {
                const response = await res.json();
                // Handle nested response: response.data contains user info
                const userDataRaw = response.data || response;
                const userData = normalizeUser(userDataRaw);
                setUser(userData);
                return userData;
            } else {
                // Token invalid or expired - silently clear it (no console error for 401)
                localStorage.removeItem("lifecycle_token");
                setToken(null);
                setUser(null);
                return null;
            }
        } catch (e) {
            // Only log actual network errors, not auth failures
            if (e instanceof TypeError && e.message.includes('fetch')) {
                //                console.warn("Auth service unavailable");
            }
            return null;
        } finally {
            setIsLoading(false);
        }
    }, []);

    // Refresh user data from server (for checking approval status)
    const refreshUser = useCallback(async () => {
        if (token) {
            await fetchCurrentUser(token);
        }
    }, [token, fetchCurrentUser]);

    // Check for existing token on mount
    useEffect(() => {
        const storedToken = localStorage.getItem("lifecycle_token");
        if (storedToken) {
            setToken(storedToken);
            fetchCurrentUser(storedToken);
        } else {
            setIsLoading(false);
        }
    }, [fetchCurrentUser]);

    const login = async (email: string, password: string): Promise<User | null> => {
        setIsLoading(true);
        try {
            const res = await fetch(ENDPOINTS.AUTH.LOGIN, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ email, password }),
            });

            if (!res.ok) {
                const error = await res.json();
                throw new Error(error.detail || error.error || "Login failed");
            }

            const data = await res.json();
            
            // Handle nested response structure: data.data.token.access_token
            let accessToken: string;
            if (data.data?.token?.access_token) {
                accessToken = data.data.token.access_token;
            } else if (data.access_token) {
                accessToken = data.access_token;
            } else if (data.token?.access_token) {
                accessToken = data.token.access_token;
            } else {
                throw new Error("Invalid login response structure");
            }

            localStorage.setItem("lifecycle_token", accessToken);
            setToken(accessToken);

            // Fetch user data and wait for it to complete
            const userData = await fetchCurrentUser(accessToken);
            setIsLoading(false);
            return userData;
        } catch (e) {
            setIsLoading(false);
            throw e;
        }
    };

    const register = async (email: string, password: string, name?: string) => {
        setIsLoading(true);
        try {
            const res = await fetch(ENDPOINTS.AUTH.REGISTER, {
                method: "POST",
                headers: {
                    "Content-Type": "application/json",
                },
                body: JSON.stringify({ email, password, name }),
            });

            if (!res.ok) {
                const error = await res.json();
                throw new Error(error.detail || "Registration failed");
            }

            // After registration, log the user in
            // Note: User will be logged in but NOT approved
            await login(email, password);
        } catch (e) {
            setIsLoading(false);
            throw e;
        }
    };

    const logout = () => {
        localStorage.removeItem("lifecycle_token");
        setToken(null);
        setUser(null);
    };

    return (
        <AuthContext.Provider
            value={{
                user,
                token,
                isLoading,
                isAuthenticated: !!user,
                isApproved: !!user?.is_approved,
                isAdmin: user?.role === "admin" || user?.email === SOVEREIGN_EMAIL,
                login,
                logout,
                register,
                refreshUser,
            }}
        >
            {children}
        </AuthContext.Provider>
    );
}

export function useAuth() {
    const context = useContext(AuthContext);
    if (context === undefined) {
        throw new Error("useAuth must be used within an AuthProvider");
    }
    return context;
}
