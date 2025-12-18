# 🚀 Lifecycle SaaS - Coolify Deployment Guide

This guide provides a comprehensive, step-by-step walkthrough for deploying the Lifecycle SaaS system on **Coolify**.

The architecture consists of four main components running as separate services/containers:
1.  **Database:** TimescaleDB (PostgreSQL)
2.  **Cache:** Redis
3.  **Backend:** FastAPI & Scheduler
4.  **Frontend:** Next.js

---

## 📋 1. Prerequisites (Coolify Panel)

1.  Create a new **Project** in Coolify (e.g., `Lifecycle SaaS`).
2.  Create an **Environment** (e.g., `Production`).
3.  Navigate into this environment. We will deploy services here.

---

## 🗄️ 2. Database & Cache

### A. TimescaleDB (PostgreSQL)
We recommend using the official Docker image for TimescaleDB.

1.  Click **New Resource**.
2.  Select **Service** -> **Custom Docker Image**.
    *   **Image:** `timescale/timescaledb:latest-pg16`
3.  Configure **Environment Variables**:
    *   `POSTGRES_USER`: `postgres`
    *   `POSTGRES_PASSWORD`: `YOUR_STRONG_PASSWORD`
    *   `POSTGRES_DB`: `lifecycle_prod`
4.  **Volume Mapping:** Ensure `/var/lib/postgresql/data` is mapped to a volume to prevent data loss.
5.  **Deploy**.
6.  **Note the Internal URL** (e.g., `postgresql://postgres:pass@uuid:5432/lifecycle_prod`).

### B. Redis
1.  Click **New Resource** -> **Databases** -> **Redis**.
2.  Set a password.
3.  **Deploy**.
4.  **Note the Internal URL** (e.g., `redis://:pass@uuid:6379`).

---

## 🐍 3. Backend API (FastAPI)

1.  Click **New Resource** -> **Public/Private Repository**.
2.  Connect your Git repository.
3.  **Base Directory:** `lifecycle-core`
4.  **Build Pack:** **Dockerfile** (Recommended) or **Nixpacks**.
    *   If using Dockerfile, specify the path: `lifecycle-core/Dockerfile`.
5.  **Environment Variables:**
    *   `DATABASE_URL`: (Paste TimescaleDB Internal URL)
    *   `REDIS_URL`: (Paste Redis Internal URL)
    *   `JWT_SECRET_KEY`: (Generate a strong random string)
    *   `JWT_ALGORITHM`: `HS256`
    *   `ACCESS_TOKEN_EXPIRE_MINUTES`: `1440`
    *   `CORS_ORIGINS`: `https://app.lifecycle.tr` (Your Frontend Domain)
    *   `ENVIRONMENT`: `production`
6.  **Port:** `8000`
7.  **Domain:** Set your API domain (e.g., `https://api.lifecycle.tr`).
8.  **Deploy**.

---

## 🤖 4. AI Worker & Scheduler

The worker keeps the bot running in the background. It uses the same codebase as the backend.

1.  Duplicate the Backend configuration or add the repo again.
2.  Name it `Lifecycle Worker`.
3.  **Base Directory:** `lifecycle-core`
4.  **Start Command:**
    ```bash
    python scheduler.py
    ```
5.  **Environment Variables:** EXACTLY the same as the Backend API.
6.  **Domain:** Leave empty (Not accessible publicly).
7.  **Deploy**.

---

## ⚛️ 5. Frontend (Next.js)

1.  Click **New Resource** -> **Git Repository**.
2.  **Base Directory:** `lifecycle-web`
3.  **Build Pack:** **Nixpacks**.
4.  **Environment Variables:**
    *   `NEXT_PUBLIC_API_URL`: `https://api.lifecycle.tr` (Your Backend Domain)
    *   `NEXT_PUBLIC_WS_URL`: `wss://api.lifecycle.tr`
5.  **Port:** `3000`
6.  **Domain:** Set your App domain (e.g., `https://app.lifecycle.tr`).
7.  **Deploy**.

---

## ⚙️ 6. Final Configuration & Debugging

1.  **CORS Update:** Once the Frontend is deployed and you strictly know its domain, go back to the Backend API variables, update `CORS_ORIGINS`, and redeploy the Backend.
2.  **WebSocket:** Ensure your reverse proxy (Traefik/Caddy) in Coolify has WebSockets enabled (usually on by default). Check the browser console on the frontend for connection success.
3.  **Health Check:** Ensure the Backend Health Check path is set to `/` or `/health`.

## 🔄 7. CI/CD Pipeline

In the service settings under **Webhooks**:
1.  Copy the **Github/GitLab Webhook URL**.
2.  Add this URL to your Git Provider's repository settings (Webhooks section) selecting "Push" events.
3.  Now, every `git push` will trigger a zero-downtime deployment on Coolify.

---

### Architecture Diagram

```mermaid
graph TD
    Client[User Browser] -->|HTTPS| Frontend[Next.js Container]
    Client -->|HTTPS/WSS| Backend[FastAPI Backend Container]
    
    Backend -->|Internal Network| DB[TimescaleDB Container]
    Backend -->|Internal Network| Redis[Redis Container]
    
    Worker[Python Scheduler Container] -->|Internal Network| DB
    Worker -->|Internal Network| Redis
    Worker -->|External API| Binance[Binance API]
```
