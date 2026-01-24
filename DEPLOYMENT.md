# CivicLens - Local Deployment Guide

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- Node.js 18+
- Windows PowerShell

### One-Time Setup

1. **Install Backend Dependencies**
   ```bash
   cd backend
   pip install -r requirements.txt
   cd ..
   ```

2. **Install Frontend Dependencies**
   ```bash
   cd mobile-web
   npm install
   cd ..
   ```

### Running the Application

#### Option 1: Using Batch Scripts (Easiest)

1. **Start Backend** (in Terminal 1):
   - Double-click `start-backend.bat`
   - OR run: `.\start-backend.bat`
   - Wait for: `✅ Database tables created`

2. **Start Frontend** (in Terminal 2):
   - Double-click `start-frontend.bat`
   - OR run: `.\start-frontend.bat`
   - Note the URLs displayed

#### Option 2: Manual Start

**Terminal 1 - Backend:**
```bash
cd backend
python -m uvicorn main:app --host 0.0.0.0 --port 8000 --reload
```

**Terminal 2 - Frontend:**
```bash
cd mobile-web
npm run dev
```

## 📱 Accessing the Application

### On Your Laptop (Dashboard):
- URL: **https://localhost:5173**
- **Action Required**: Click "Advanced" → "Proceed to localhost (unsafe)"
- This bypasses the self-signed SSL certificate warning

### On Your Mobile Phone:
- URL: **https://10.73.185.174:5173**
- **Action Required**: 
  1. Ensure your phone is on the **same WiFi** as your laptop
  2. Accept the "Not Secure" warning to proceed
  3. Allow location permissions when prompted

## 🔧 Configuration

### Environment Variables
Edit `backend/.env` to configure:
- `GROQ_API_KEY` - AI analysis (required)
- `PRIVATE_KEY` - Sepolia wallet (required for blockchain)
- `PINATA_API_KEY` / `PINATA_SECRET_KEY` - IPFS storage

### Network Settings
If your laptop IP changes, update `10.73.185.174` in:
- Mobile web access URL
- Or use your current IP: Run `ipconfig` and find "IPv4 Address"

## ✅ Verification Steps

1. **Backend Health Check**:
   - Open: http://localhost:8000/health
   - Should return: `{"status":"healthy",...}`

2. **Frontend Check**:
   - Open: https://localhost:5173
   - Should see: "Hello, Surveyor 👋"

3. **Mobile GPS Test**:
   - Open app on phone
   - Tap (+) button
   - Should see: "WAITING FOR GPS..." → "GPS LOCKED"

## 🐛 Troubleshooting

### Mobile can't connect:
- **Check WiFi**: Same network for both devices
- **Check Firewall**: Temporarily disable Windows Firewall to test
- **Check IP**: Run `ipconfig` to verify your laptop's IP address

### GPS not working on mobile:
- HTTPS is required for geolocation
- Allow location permissions in browser settings
- Ensure you accepted the SSL certificate warning

### Backend errors:
- Check `.env` file exists in `backend/` folder
- Verify Python dependencies: `pip list`
- Check port 8000 is not in use: `netstat -ano | findstr 8000`

### Frontend errors:
- Clear npm cache: `npm cache clean --force`
- Reinstall: `cd mobile-web && npm install`
- Check port 5173: `netstat -ano | findstr 5173`

## 🛑 Stopping the Application

- Press `Ctrl+C` in both terminal windows
- Or run: `taskkill /F /IM python.exe /IM node.exe`

## 📂 Project Structure

```
know/
├── backend/           # FastAPI backend
│   ├── main.py       # Entry point
│   ├── .env          # Configuration
│   └── app/          # Application code
├── mobile-web/       # React mobile web app
│   ├── src/          # Source code
│   └── vite.config.js # Build config
├── blockchain/       # Smart contracts
└── mobile/          # React Native app (separate)
```

## 🎯 Features Enabled

- ✅ GPS-based ward identification
- ✅ AI-powered issue analysis (Groq/OpenAI)
- ✅ Blockchain recording (Sepolia testnet)
- ✅ IPFS image storage (Pinata)
- ✅ Real-time confetti animations
- ✅ Automatic engineer assignment
- ✅ HTTPS with self-signed certificates

## 📞 Support

If issues persist:
1. Check the browser console (F12) for errors
2. Check backend terminal for error logs
3. Verify all environment variables are set
