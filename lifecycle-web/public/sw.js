/// <reference lib="webworker" />

// Service Worker for Push Notifications
const CACHE_NAME = "lifecycle-v1";

// Install event
self.addEventListener("install", (event) => {
    // console.log("[SW] Installing Service Worker...");
    self.skipWaiting();
});

// Activate event
self.addEventListener("activate", (event) => {
    // console.log("[SW] Activating Service Worker...");
    event.waitUntil(self.clients.claim());
});

// Push notification event
self.addEventListener("push", (event) => {
    // console.log("[SW] Push received:", event);

    let data = {
        title: "Lifecycle.AI",
        body: "Yeni bildirim!",
        icon: "/icons/icon-192x192.png",
        badge: "/icons/badge-72x72.png",
        tag: "lifecycle-notification",
        data: {}
    };

    if (event.data) {
        try {
            const payload = event.data.json();
            data = { ...data, ...payload };
        } catch (e) {
              // console.error("Error:", error); // Auto-added error handling
            data.body = event.data.text();
        }
    }

    const options = {
        body: data.body,
        icon: data.icon || "/icons/icon-192x192.png",
        badge: data.badge || "/icons/badge-72x72.png",
        tag: data.tag || "lifecycle-notification",
        data: data.data || {},
        vibrate: [100, 50, 100],
        actions: [
            { action: "open", title: "Görüntüle" },
            { action: "close", title: "Kapat" }
        ],
        requireInteraction: true
    };

    event.waitUntil(
        self.registration.showNotification(data.title, options)
    );
});

// Notification click event
self.addEventListener("notificationclick", (event) => {
    // console.log("[SW] Notification clicked:", event);
    event.notification.close();

    const action = event.action;
    const data = event.notification.data;

    if (action === "close") {
        return;
    }

    // Default action - open dashboard
    let urlToOpen = "/dashboard";

    if (data && data.url) {
        urlToOpen = data.url;
    }

    event.waitUntil(
        self.clients.matchAll({ type: "window", includeUncontrolled: true })
            .then((clientList) => {
                // Check if there's already a window/tab open
                for (const client of clientList) {
                    if (client.url.includes("lifecycle") && "focus" in client) {
                        client.navigate(urlToOpen);
                        return client.focus();
                    }
                }
                // Open new window
                if (self.clients.openWindow) {
                    return self.clients.openWindow(urlToOpen);
                }
            })
    );
});

// Notification close event
self.addEventListener("notificationclose", (event) => {
    // console.log("[SW] Notification closed:", event);
});

// Background sync for offline support
self.addEventListener("sync", (event) => {
    // console.log("[SW] Background sync:", event.tag);

    if (event.tag === "sync-trades") {
        // Sync trade data when back online
        event.waitUntil(syncTrades());
    }
});

async function syncTrades() {
    try {
        // Get pending trades from IndexedDB and sync
        // console.log("[SW] Syncing trades...");
    } catch (error) {
        // console.error("[SW] Sync failed:", error);

    }
}

// Message event for communication with main thread
self.addEventListener("message", (event) => {
    // console.log("[SW] Message received:", event.data);

    if (event.data && event.data.type === "SKIP_WAITING") {
        self.skipWaiting();
    }
});
