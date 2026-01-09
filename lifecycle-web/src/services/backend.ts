import { API_BASE_URL } from "@/utils/endpoints";

const TOKEN_KEY = "lifecycle_token";

class BackendService {
    private getHeaders() {
        const headers: Record<string, string> = {
            "Content-Type": "application/json",
        };
        if (typeof window !== "undefined") {
            const token = localStorage.getItem(TOKEN_KEY);
            if (token) {
                headers["Authorization"] = `Bearer ${token}`;
            }
        }
        return headers;
    }

    private async request<T>(method: string, endpoint: string, body?: any): Promise<T> {
        // Ensure endpoint starts with slash if not present
        const path = endpoint.startsWith('/') ? endpoint : `/${endpoint}`;
        const url = `${API_BASE_URL}${path}`;

        const options: RequestInit = {
            method,
            headers: this.getHeaders(),
        };

        if (body) {
            options.body = JSON.stringify(body);
        }

        const res = await fetch(url, options);

        if (!res.ok) {
            // Try to parse error message
            let errorMessage = `API Error: ${res.status} ${res.statusText}`;
            try {
                const errorData = await res.json();
                if (errorData.detail) errorMessage = errorData.detail;
                else if (errorData.message) errorMessage = errorData.message;
            } catch (e) { }
            throw new Error(errorMessage);
        }

        // Some endpoints might return empty body (e.g. 204)
        if (res.status === 204) return {} as T;

        try {
            return await res.json();
        } catch (e) {
            return {} as T; // Fallback for non-JSON responses
        }
    }

    get<T>(endpoint: string) { return this.request<T>("GET", endpoint); }
    post<T>(endpoint: string, body?: any) { return this.request<T>("POST", endpoint, body); }
    put<T>(endpoint: string, body?: any) { return this.request<T>("PUT", endpoint, body); }
    delete<T>(endpoint: string) { return this.request<T>("DELETE", endpoint); }
}

export const backend = new BackendService();
