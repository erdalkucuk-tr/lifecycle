/**
 * ⚡ DUAL-CORE PROTOCOL: Frontend WebSocket Service
 * 
 * This is a Singleton Service that manages the entire lifecycle of the 
 * Real-Time connection. It is NOT a React Component.
 */

import { getServiceUrl } from '../lib/config';

type MessageHandler = (data: any) => void;

export class WebSocketService {
    private static instance: WebSocketService;
    private socket: WebSocket | null = null;
    private handlers: Map<string, MessageHandler[]> = new Map();
    private isConnected: boolean = false;
    private reconnectAttempts: number = 0;
    private maxReconnectAttempts: number = 10;

    // Config - Uses environment variable with fallback
    private readonly WS_URL = typeof window !== 'undefined' 
        ? `${window.location.protocol === 'https:' ? 'wss:' : 'ws:'}//${window.location.host}/ws`
        : (process.env.NEXT_PUBLIC_WS_URL || this.getDefaultWsUrl());
    private readonly USE_BINARY = false; // Set to true to enable MsgPack (requires @msgpack/msgpack)

    private getDefaultWsUrl(): string {
        try {
            // Merkezi config'den service URL'ini al
            const coreUrl = getServiceUrl('core', false);
            return coreUrl.replace('http', 'ws') + '/ws';
        } catch {
            // Fallback - environment'a göre
            if (typeof window !== 'undefined') {
                const hostname = window.location.hostname;
                if (hostname === 'localhost' || hostname === '127.0.0.1') {
                    return "ws://localhost:8000/ws";
                }
                return `wss://${hostname}/ws`;
            }
            return "ws://localhost:8000/ws";
        }
    }

    private constructor() {
        // Private to force Singleton
    }

    public static getInstance(): WebSocketService {
        if (!WebSocketService.instance) {
            WebSocketService.instance = new WebSocketService();
        }
        return WebSocketService.instance;
    }

    public connect(token?: string): void {
        if (this.socket && (this.socket.readyState === WebSocket.OPEN || this.socket.readyState === WebSocket.CONNECTING)) {
            return;
        }

        // console.log("⚡ [WS-Service] Connecting...");

        let url = this.WS_URL;
        const params = new URLSearchParams();
        if (token) params.append("token", token);
        if (this.USE_BINARY) params.append("format", "binary");

        if (params.toString()) {
            url += `?${params.toString()}`;
        }

        this.socket = new WebSocket(url);
        if (this.USE_BINARY) {
            this.socket.binaryType = "arraybuffer";
        }

        this.socket.onopen = () => {
            // console.log("⚡ [WS-Service] Connected.");

            this.isConnected = true;
            this.reconnectAttempts = 0;
            this.notifyHandlers('CONNECTION_STATUS', { status: 'CONNECTED' });
        };

        this.socket.onclose = () => {
            // console.warn("⚡ [WS-Service] Disconnected.");

            this.isConnected = false;
            this.notifyHandlers('CONNECTION_STATUS', { status: 'DISCONNECTED' });
            this.attemptReconnect(token);
        };

        this.socket.onerror = (err) => {
            // console.error("⚡ [WS-Service] Error:", err);

        };

        this.socket.onmessage = async (event) => {
            try {
                let payload;
                if (this.USE_BINARY && event.data instanceof ArrayBuffer) {
                    // Placeholder for Binary Decoding
                    // import { decode } from '@msgpack/msgpack';
                    // payload = decode(new Uint8Array(event.data));
                    // console.warn("Binary received but decoder not active");

                    return;
                } else {
                    payload = JSON.parse(event.data);
                }

                if (payload.type) {
                    this.notifyHandlers(payload.type, payload.data);
                }
            } catch (e) {
                // console.error("⚡ [WS-Service] Failed to parse message", e);

            }
        };
    }

    public subscribe(topic: string, handler: MessageHandler): void {
        if (!this.handlers.has(topic)) {
            this.handlers.set(topic, []);
        }
        this.handlers.get(topic)?.push(handler);
    }

    public unsubscribe(topic: string, handler: MessageHandler): void {
        const currentHandlers = this.handlers.get(topic);
        if (currentHandlers) {
            this.handlers.set(topic, currentHandlers.filter(h => h !== handler));
        }
    }

    public send(command: string, data: any = {}): void {
        if (this.socket && this.socket.readyState === WebSocket.OPEN) {
            this.socket.send(JSON.stringify({ command, ...data }));
        } else {
            // console.warn("⚡ [WS-Service] Cannot send, socket closed.");

        }
    }

    private notifyHandlers(topic: string, data: any): void {
        const topicHandlers = this.handlers.get(topic);
        if (topicHandlers) {
            topicHandlers.forEach(h => h(data));
        }
    }

    private attemptReconnect(token?: string): void {
        if (this.reconnectAttempts < this.maxReconnectAttempts) {
            // Exponential Backoff: 1s, 2s, 4s, 8s, 16s... Max 30s
            // Math.pow(2, 0) = 1 -> 1000ms
            const delay = Math.min(1000 * Math.pow(2, this.reconnectAttempts), 30000);
            this.reconnectAttempts++;
            // console.log(`⚡ [WS-Service] Reconnecting in ${delay / 1000}s... (Attempt ${this.reconnectAttempts})`);

            setTimeout(() => this.connect(token), delay);
        } else {
            // console.error("⚡ [WS-Service] Max reconnect attempts reached. Please refresh.");

        }
    }
}
