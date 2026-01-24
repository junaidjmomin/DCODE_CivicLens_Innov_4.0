# 🏛️ CivicLens

**AI & Blockchain-Powered Civic Issue Monitoring SaaS Platform**

A Pan-City Smart Governance Platform that transforms civic governance from reactive and opaque to proactive, data-driven, and accountable.

![License](https://img.shields.io/badge/license-MIT-blue.svg)
![Python](https://img.shields.io/badge/python-3.11+-green.svg)
![Node](https://img.shields.io/badge/node-18+-green.svg)

## 🎯 Features

### 🔍 Smart Civic Issue Reporting
- AI-powered image classification using GenAI Vision models
- Automatic severity and risk assessment
- Geo-tagged issue reporting with GPS verification
- Multilingual support for Indian languages

### 📊 Predictive Risk Mapping
- Historical pattern analysis
- Seasonal risk forecasting (monsoon, heatwaves)
- Ward-level risk heatmaps
- AI-generated insights and recommendations

### ⛓️ Blockchain Accountability
- Immutable issue lifecycle tracking
- Smart contract-based fund release
- RTI-ready audit trails
- DPDP Act 2023 compliance

## 🏗️ Architecture

```
┌─────────────────┐     ┌─────────────────┐
│  Mobile App     │     │   Dashboard     │
│  (React Native) │     │   (React.js)    │
└────────┬────────┘     └────────┬────────┘
         │                       │
         └───────────┬───────────┘
                     │
              ┌──────┴──────┐
              │   FastAPI   │
              │   Backend   │
              └──────┬──────┘
                     │
    ┌────────────────┼────────────────┐
    │                │                │
┌───┴───┐      ┌─────┴─────┐    ┌─────┴─────┐
│ OpenAI│      │ PostgreSQL│    │  Polygon  │
│ Vision│      │ + PostGIS │    │ Blockchain│
└───────┘      └───────────┘    └───────────┘
```

## 📁 Project Structure

```
civiclens/
├── backend/          # FastAPI Backend
├── blockchain/       # Smart Contracts (Hardhat)
├── dashboard/        # Municipal Dashboard (React.js)
├── mobile/           # Citizen App (React Native)
└── docs/             # Documentation
```

## 🚀 Quick Start

### Prerequisites

- Python 3.11+
- Node.js 18+
- PostgreSQL with PostGIS extension
- Redis

### Installation

1. **Clone the repository**
   ```bash
   git clone https://github.com/your-org/civiclens.git
   cd civiclens
   ```

2. **Set up environment variables**
   ```bash
   cp .env.example .env
   # Edit .env with your configuration
   ```

3. **Install dependencies**
   ```bash
   # Backend
   cd backend
   pip install -r requirements.txt
   
   # Dashboard & Mobile
   npm install
   ```

4. **Start development servers**
   ```bash
   # Terminal 1: Backend
   npm run backend:dev
   
   # Terminal 2: Dashboard
   npm run dashboard:dev
   
   # Terminal 3: Mobile (optional)
   npm run mobile:start
   ```

## 🧪 Testing

```bash
# Backend tests
npm run backend:test

# Smart contract tests
npm run blockchain:test
```

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🤝 Contributing

Contributions are welcome! Please read our [Contributing Guide](CONTRIBUTING.md) for details.

---

Built with ❤️ for smarter, transparent cities
