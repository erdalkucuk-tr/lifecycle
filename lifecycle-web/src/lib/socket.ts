import { io } from "socket.io-client";

import { API_BASE_URL } from "@/utils/endpoints";

const URL = API_BASE_URL;

export const socket = io(URL, {
    autoConnect: false,
    transports: ["websocket"]
});

export const connectSocket = () => {
    if (!socket.connected) {
        socket.connect();
    }
};

export const disconnectSocket = () => {
    if (socket.connected) {
        socket.disconnect();
    }
};
