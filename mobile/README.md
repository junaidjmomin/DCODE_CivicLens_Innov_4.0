# CivicLens Mobile App

Citizen reporting application for CivicLens, built with React Native and Expo.

## Features
- **Report Issues**: Capture photos, auto-detect location, and submit reports.
- **AI Integration**: Instant analysis of issue type and severity.
- **Blockchain Verification**: View immutable proofs of reported issues.
- **My Reports**: Track status of your submitted issues.

## Setup & Run

1. **Install Dependencies**
   ```bash
   npm install
   ```

2. **Configure API**
   - Ensure backend is running.
   - Update `src/services/api.ts` with your machine's IP address if testing on physical device.
   - Current default: `http://10.0.2.2:8000` (Android Emulator) or `http://localhost:8000` (iOS Simulator).

3. **Run Locally**
   ```bash
   npx expo start
   ```
   - Press `a` for Android Emulator
   - Press `i` for iOS Simulator
   - Scan QR code with Expo Go app on physical device

## Build for Production (APK/IPA)

To build a standalone app using EAS (Expo Application Services):

1. **Install EAS CLI**
   ```bash
   npm install -g eas-cli
   ```

2. **Login to Expo**
   ```bash
   eas login
   ```

3. **Build Android APK**
   ```bash
   eas build -p android --profile preview
   ```

4. **Build iOS IPA** (Requires Apple Developer Account)
   ```bash
   eas build -p ios --profile preview
   ```

## Key Files
- `src/screens/ReportIssue.tsx`: Main reporting interface with Camera/GPS.
- `src/services/api.ts`: API connector (handles auth & data).
- `app.json`: Expo configuration.
