# CivicLens Landing Page

This is the official landing page for the CivicLens platform, built with **Next.js**, **Tailwind CSS**, and **ShadCN UI**.

## 🎨 Design System

**Primary Colors:**
- **Civic Blue:** `#2563EB` (Primary Action)
- **Success Green:** `#10B981` (Verification/Resolution)
- **Alert Amber:** `#F59E0B` (Warnings)
- **Urgent Red:** `#EF4444` (Critical Issues)

**Typography:**
- **Font Family:** Inter / Sans-serif
- **Headings:** Bold, Tighter tracking
- **Body:** Regular, Relaxed line-height

## 🔗 Integration with Dashboard

The landing page is designed to seamlessly link to the main dashboard application.

- **Dashboard URL:** `http://localhost:3000`
- **Actions:**
  - "Access Dashboard" buttons redirect to the dashboard.
  - "Go to Dashboard" in the navbar redirects to the dashboard.

## 🛠️ Development

### Prerequisites
- Node.js 18+
- npm or yarn

### Installation
```bash
npm install
```

### Running Locally
```bash
npm run dev -- --port 3001
```
The application will be available at `http://localhost:3001`.

## 📂 Project Structure

- `src/app/page.tsx`: Main landing page component.
- `src/components/ui`: ShadCN UI components (Button, Card, Badge, etc.).
- `src/app/globals.css`: Global styles and theme variables.
- `tailwind.config.ts`: Tailwind configuration with custom colors.

## 🖼️ Images
High-quality images from Unsplash are used as placeholders. To replace them, update the `src` attributes in `src/app/page.tsx`.
Ensure `next.config.ts` allows the domain of any new image provider.

## 🚀 Deployment
This project is configured for deployment on Vercel or any Next.js-compatible hosting.
Ensure the `NEXT_PUBLIC_DASHBOARD_URL` environment variable is set if you want to make the dashboard link dynamic (currently hardcoded to localhost:3000 for development).
