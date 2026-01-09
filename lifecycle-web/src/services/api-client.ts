/**
 * ╔══════════════════════════════════════════════════════════════════════════════╗
 * ║                    🏛️ LIFECYCLE CENTRAL API CLIENT                           ║
 * ║                    Merkezi HTTP İstemcisi                                    ║
 * ╠══════════════════════════════════════════════════════════════════════════════╣
 * ║  Tüm API çağrıları bu merkezi client üzerinden yapılır.                      ║
 * ║  - Otomatik token yönetimi                                                   ║
 * ║  - Retry mekanizması                                                         ║
 * ║  - Error handling                                                            ║
 * ║  - Request/Response interceptors                                             ║
 * ╚══════════════════════════════════════════════════════════════════════════════╝
 */

import { API_BASE_URL } from "@/utils/endpoints";

// =============================================================================
// TYPES
// =============================================================================
interface ApiResponse<T> {
  data: T;
  success: boolean;
  error?: string;
}

interface RequestConfig {
  method: "GET" | "POST" | "PUT" | "DELETE" | "PATCH";
  endpoint: string;
  body?: unknown;
  headers?: Record<string, string>;
  timeout?: number;
  retry?: number;
}

type RequestInterceptor = (config: RequestConfig) => RequestConfig;
type ResponseInterceptor = <T>(response: ApiResponse<T>) => ApiResponse<T>;

// =============================================================================
// CONSTANTS
// =============================================================================
const TOKEN_KEY = "lifecycle_token";
const DEFAULT_TIMEOUT = 10000;
const DEFAULT_RETRY = 2;

// =============================================================================
// API CLIENT CLASS
// =============================================================================
class ApiClient {
  private baseUrl: string;
  private requestInterceptors: RequestInterceptor[] = [];
  private responseInterceptors: ResponseInterceptor[] = [];

  constructor(baseUrl: string) {
    this.baseUrl = baseUrl;
  }

  // ---------------------------------------------------------------------------
  // INTERCEPTORS
  // ---------------------------------------------------------------------------
  addRequestInterceptor(interceptor: RequestInterceptor): void {
    this.requestInterceptors.push(interceptor);
  }

  addResponseInterceptor(interceptor: ResponseInterceptor): void {
    this.responseInterceptors.push(interceptor);
  }

  // ---------------------------------------------------------------------------
  // TOKEN MANAGEMENT
  // ---------------------------------------------------------------------------
  private getToken(): string | null {
    if (typeof window === "undefined") return null;
    return localStorage.getItem(TOKEN_KEY);
  }

  setToken(token: string): void {
    if (typeof window !== "undefined") {
      localStorage.setItem(TOKEN_KEY, token);
    }
  }

  clearToken(): void {
    if (typeof window !== "undefined") {
      localStorage.removeItem(TOKEN_KEY);
    }
  }

  // ---------------------------------------------------------------------------
  // HEADERS
  // ---------------------------------------------------------------------------
  private getHeaders(customHeaders?: Record<string, string>): Record<string, string> {
    const headers: Record<string, string> = {
      "Content-Type": "application/json",
      ...customHeaders,
    };

    const token = this.getToken();
    if (token) {
      headers["Authorization"] = `Bearer ${token}`;
    }

    return headers;
  }

  // ---------------------------------------------------------------------------
  // REQUEST EXECUTION
  // ---------------------------------------------------------------------------
  private async executeRequest<T>(config: RequestConfig): Promise<ApiResponse<T>> {
    // Apply request interceptors
    let finalConfig = config;
    for (const interceptor of this.requestInterceptors) {
      finalConfig = interceptor(finalConfig);
    }

    const { method, endpoint, body, headers, timeout = DEFAULT_TIMEOUT, retry = DEFAULT_RETRY } = finalConfig;
    const url = `${this.baseUrl}${endpoint.startsWith("/") ? endpoint : `/${endpoint}`}`;

    let lastError: Error | null = null;
    
    for (let attempt = 0; attempt <= retry; attempt++) {
      try {
        const controller = new AbortController();
        const timeoutId = setTimeout(() => controller.abort(), timeout);

        const response = await fetch(url, {
          method,
          headers: this.getHeaders(headers),
          body: body ? JSON.stringify(body) : undefined,
          signal: controller.signal,
        });

        clearTimeout(timeoutId);

        // Handle non-OK responses
        if (!response.ok) {
          let errorMessage = `API Error: ${response.status}`;
          try {
            const errorData = await response.json();
            errorMessage = errorData.detail || errorData.message || errorMessage;
          } catch {
            // Ignore JSON parse errors
          }

          // Don't retry on 4xx errors (client errors)
          if (response.status >= 400 && response.status < 500) {
            return { data: {} as T, success: false, error: errorMessage };
          }

          throw new Error(errorMessage);
        }

        // Parse response
        let data: T;
        if (response.status === 204) {
          data = {} as T;
        } else {
          try {
            data = await response.json();
          } catch {
            data = {} as T;
          }
        }

        let result: ApiResponse<T> = { data, success: true };

        // Apply response interceptors
        for (const interceptor of this.responseInterceptors) {
          result = interceptor(result);
        }

        return result;

      } catch (error) {
        lastError = error as Error;
        
        // Don't retry on abort
        if ((error as Error).name === "AbortError") {
          return { data: {} as T, success: false, error: "Request timeout" };
        }

        // Wait before retry (exponential backoff)
        if (attempt < retry) {
          await new Promise(resolve => setTimeout(resolve, Math.pow(2, attempt) * 1000));
        }
      }
    }

    return { 
      data: {} as T, 
      success: false, 
      error: lastError?.message || "Request failed" 
    };
  }

  // ---------------------------------------------------------------------------
  // PUBLIC METHODS
  // ---------------------------------------------------------------------------
  async get<T>(endpoint: string, options?: Partial<RequestConfig>): Promise<ApiResponse<T>> {
    return this.executeRequest<T>({ method: "GET", endpoint, ...options });
  }

  async post<T>(endpoint: string, body?: unknown, options?: Partial<RequestConfig>): Promise<ApiResponse<T>> {
    return this.executeRequest<T>({ method: "POST", endpoint, body, ...options });
  }

  async put<T>(endpoint: string, body?: unknown, options?: Partial<RequestConfig>): Promise<ApiResponse<T>> {
    return this.executeRequest<T>({ method: "PUT", endpoint, body, ...options });
  }

  async patch<T>(endpoint: string, body?: unknown, options?: Partial<RequestConfig>): Promise<ApiResponse<T>> {
    return this.executeRequest<T>({ method: "PATCH", endpoint, body, ...options });
  }

  async delete<T>(endpoint: string, options?: Partial<RequestConfig>): Promise<ApiResponse<T>> {
    return this.executeRequest<T>({ method: "DELETE", endpoint, ...options });
  }
}

// =============================================================================
// SINGLETON INSTANCE
// =============================================================================
export const apiClient = new ApiClient(API_BASE_URL);

// =============================================================================
// CONVENIENCE EXPORTS
// =============================================================================
export const api = {
  get: <T>(endpoint: string) => apiClient.get<T>(endpoint),
  post: <T>(endpoint: string, body?: unknown) => apiClient.post<T>(endpoint, body),
  put: <T>(endpoint: string, body?: unknown) => apiClient.put<T>(endpoint, body),
  patch: <T>(endpoint: string, body?: unknown) => apiClient.patch<T>(endpoint, body),
  delete: <T>(endpoint: string) => apiClient.delete<T>(endpoint),
  setToken: (token: string) => apiClient.setToken(token),
  clearToken: () => apiClient.clearToken(),
};

export default apiClient;
