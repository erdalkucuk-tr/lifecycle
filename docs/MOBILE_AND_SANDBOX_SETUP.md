# Lifecycle Mobile App & Sandbox Setup Guide

## 1. Secure Sandbox Setup (Strategy Verification)

The Lifecycle Marketplace uses a secure Docker container to verify user-submitted strategies. You must build this image once for the verification system to work.

### Steps
1. Navigate to the core directory:
   ```bash
   cd lifecycle-core
   ```

2. Build the Sandbox Image:
   ```bash
   docker build -t lifecycle-backtester ./backtester
   ```

### Verification
If the image is not built, the system will fallback to "Simulated Verification" mode and log a warning.
The sandbox ensures:
- No internet access (`--network none`) for user code.
- Resource limits (CPU/RAM).
- Isolated filesystem.

---

## 2. Mobile App Setup (React Native / Expo)

The `lifecycle-mobile` project is a React Native application built with Expo for iOS and Android.

### Prerequisites
- Node.js installed.
- **Expo Go** app installed on your physical iOS or Android device.

### Running the App
1. Navigate to the mobile directory:
   ```bash
   cd lifecycle-mobile
   ```

2. Install dependencies (if not already done):
   ```bash
   npm install
   ```

3. Start the Development Server:
   ```bash
   npx expo start
   ```

4. Scan the QR code displayed in the terminal with the Expo Go app on your phone.

### Features
- **Dashboard:** Real-time PnL and Balance.
- **Notifications:** Push notifications for trade alerts.
- **Social Trading:** Browse leaderboard and copy traders.
