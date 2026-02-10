<div align="center">

# 🏙️ CivicLens 🔍

### AI & Blockchain-Powered Civic Issue Monitoring Platform

[![MIT License](https://img.shields.io/badge/License-MIT-green.svg)](https://choosealicense.com/licenses/mit/)
[![Python](https://img.shields.io/badge/Python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Node.js](https://img.shields.io/badge/Node.js-18+-green.svg)](https://nodejs.org/)
[![React](https://img.shields.io/badge/React-18+-61dafb.svg)](https://reactjs.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.100+-009688.svg)](https://fastapi.tiangolo.com/)

*Empowering citizens and governments to monitor, report, and resolve civic issues efficiently through cutting-edge technology.*

[Features](#-features) • [Tech Stack](#️-tech-stack) • [Getting Started](#-getting-started) • [Documentation](#-project-structure) • [Contributing](#-contributing)

</div>

---

## 🌟 Features

<table>
<tr>
<td width="50%">

### 📸 AI-Powered Reporting
Automatically analyze reported images to detect issue types (potholes, garbage, vandalism, etc.) and assess severity levels using advanced machine learning models.

</td>
<td width="50%">

### 🔗 Blockchain Verification
Immutable logs of reported issues and their resolution status on the blockchain, ensuring complete transparency and accountability.

</td>
</tr>
<tr>
<td width="50%">

### 📱 Multi-Platform Mobile Apps
- **React Native (Expo)**: Cross-platform mobile experience
- **Flutter**: Native-performance mobile application
- Seamless issue reporting on the go

</td>
<td width="50%">

### 📊 Admin Dashboard
Real-time visualization of civic issues with interactive heatmaps, analytics, and resolution tracking for municipal authorities.

</td>
</tr>
<tr>
<td width="50%">

### 🌐 Civic Landing Page
Public-facing portal providing information, statistics, and quick reporting access for community members.

</td>
<td width="50%">

### 🔔 Real-time Notifications
Instant updates on issue status, resolution progress, and community engagement through push notifications.

</td>
</tr>
</table>

---

## 🛠️ Tech Stack

### 🔙 Backend
![Python](https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLite](https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-316192?style=for-the-badge&logo=postgresql&logoColor=white)

- **Language**: Python 3.8+
- **Framework**: FastAPI (Uvicorn)
- **Database**: SQLite (Dev), PostgreSQL (Supabase/Neon - Prod)
- **Key Libraries**: `fastapi`, `uvicorn`, `sqlalchemy`, `pydantic`

### 🖥️ Dashboard (Web)
![React](https://img.shields.io/badge/React-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Vite](https://img.shields.io/badge/Vite-646CFF?style=for-the-badge&logo=vite&logoColor=white)
![TailwindCSS](https://img.shields.io/badge/Tailwind_CSS-38B2AC?style=for-the-badge&logo=tailwind-css&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-007ACC?style=for-the-badge&logo=typescript&logoColor=white)

- **Framework**: React (Vite)
- **Styling**: Tailwind CSS, Radix UI
- **Maps**: Leaflet, React-Leaflet
- **Visualization**: Recharts

### 📱 Mobile Apps
![React Native](https://img.shields.io/badge/React_Native-20232A?style=for-the-badge&logo=react&logoColor=61DAFB)
![Expo](https://img.shields.io/badge/Expo-000020?style=for-the-badge&logo=expo&logoColor=white)
![Flutter](https://img.shields.io/badge/Flutter-02569B?style=for-the-badge&logo=flutter&logoColor=white)
![Dart](https://img.shields.io/badge/Dart-0175C2?style=for-the-badge&logo=dart&logoColor=white)

- **React Native**: Expo framework with TypeScript
- **Flutter**: Dart-based cross-platform app using `google_maps_flutter`, `dio`, and `provider`

### ⛓️ Blockchain
![Ethereum](https://img.shields.io/badge/Ethereum-3C3C3D?style=for-the-badge&logo=ethereum&logoColor=white)
![Solidity](https://img.shields.io/badge/Solidity-363636?style=for-the-badge&logo=solidity&logoColor=white)

- **Framework**: Hardhat
- **Language**: Solidity
- **Network**: Localhost / Testnet (Configurable)

---

## 📂 Project Structure

```
📦 knowcode/
├── 🐍 backend/              # Python FastAPI backend
│   ├── main.py             # Application entry point
│   ├── models/             # Database models
│   ├── routes/             # API endpoints
│   └── requirements.txt    # Python dependencies
│
├── ⛓️ blockchain/           # Hardhat smart contracts
│   ├── contracts/          # Solidity contracts
│   ├── scripts/            # Deployment scripts
│   └── hardhat.config.js   # Hardhat configuration
│
├── 💻 dashboard/            # React Admin Dashboard
│   ├── src/                # Source files
│   ├── public/             # Static assets
│   └── package.json        # Node dependencies
│
├── 📱 mobile/               # React Native (Expo) App
│   ├── app/                # Application screens
│   ├── components/         # Reusable components
│   └── package.json        # Node dependencies
│
├── 📱 flutter_mobile/       # Flutter Mobile App
│   ├── lib/                # Dart source files
│   ├── android/            # Android configuration
│   └── ios/                # iOS configuration
│
├── 🌐 civic-landing/        # Public Landing Page
│   ├── src/                # Source files
│   └── package.json        # Node dependencies
│
└── 🗄️ civiclens.db          # SQLite Database (Development)
```

---

## ⚡ Getting Started

### 📋 Prerequisites

Before you begin, ensure you have the following installed:

- ![Node.js](https://img.shields.io/badge/Node.js-18+-339933?logo=node.js&logoColor=white) **Node.js** (v18+) & **npm**
- ![Python](https://img.shields.io/badge/Python-3.8+-3776AB?logo=python&logoColor=white) **Python** (v3.8+) & **pip**
- ![Flutter](https://img.shields.io/badge/Flutter-Latest-02569B?logo=flutter&logoColor=white) **Flutter SDK** (for Flutter mobile app)
- ![Git](https://img.shields.io/badge/Git-Latest-F05032?logo=git&logoColor=white) **Git**

### 🔧 Installation

Clone the repository and install dependencies for each module.

```bash
# Clone the repository
git clone https://github.com/yourusername/civiclens.git
cd civiclens
```

#### 🐍 Backend
```bash
cd backend
pip install -r requirements.txt
```

#### 💻 Dashboard
```bash
cd dashboard
npm install
```

#### 📱 Mobile (React Native)
```bash
cd mobile
npm install
```

#### 📱 Mobile (Flutter)
```bash
cd flutter_mobile
flutter pub get
```

#### ⛓️ Blockchain
```bash
cd blockchain
npm install
```

### 🚀 Running the Application

Use the convenience scripts in the root `package.json` or run individual commands.

#### 🐍 Start Backend Server
```bash
npm run backend:dev
# OR
cd backend && python -m uvicorn main:app --reload
```
Backend will be available at `http://localhost:8000`

#### 💻 Start Dashboard
```bash
npm run dashboard:dev
# OR
cd dashboard && npm run dev
```
Dashboard will be available at `http://localhost:5173`

#### ⛓️ Start Blockchain (Local Node & Deploy)
```bash
# Terminal 1: Start local node
cd blockchain && npx hardhat node

# Terminal 2: Deploy contracts
npm run blockchain:deploy
```

#### 📱 Start Mobile App (React Native)
```bash
npm run mobile:start
# OR
cd mobile && npx expo start
```

#### 📱 Start Mobile App (Flutter)
```bash
cd flutter_mobile
flutter run
```

---

## 📜 Available Scripts

| Command | Description |
|:--------|:------------|
| `npm run backend:dev` | 🐍 Starts the Python backend server |
| `npm run dashboard:dev` | 💻 Launches the React Dashboard |
| `npm run mobile:start` | 📱 Starts the React Native Expo app |
| `npm run blockchain:compile` | ⛓️ Compiles Solidity contracts |
| `npm run blockchain:deploy` | ⛓️ Deploys contracts to the network |

---

## 🗺️ Roadmap

- [x] AI-powered image analysis
- [x] Blockchain integration
- [x] Multi-platform mobile apps
- [ ] Real-time notifications
- [ ] Community voting on issues
- [ ] Integration with government APIs
- [ ] Machine learning for predictive maintenance
- [ ] Gamification and rewards system

---

## 🤝 Contributing

We love your input! We want to make contributing to CivicLens as easy and transparent as possible, whether it's:

- 🐛 Reporting a bug
- 💡 Discussing the current state of the code
- 📝 Submitting a fix
- 🚀 Proposing new features
- 🌟 Becoming a maintainer

### Steps to Contribute

1. **Fork** the repository
2. **Create** your feature branch (`git checkout -b feature/AmazingFeature`)
3. **Commit** your changes (`git commit -m 'Add some AmazingFeature'`)
4. **Push** to the branch (`git push origin feature/AmazingFeature`)
5. **Open** a Pull Request

---


---

## 📄 License

This project is licensed under the **MIT License** - see the [LICENSE](LICENSE) file for details.

---


---

## 🙏 Acknowledgments

- Hat tip to anyone whose code was used
- Inspiration from civic tech initiatives worldwide
- Community contributors and testers

---

<div align="center">

### ⭐ Star us on GitHub — it motivates us a lot!

</div>
