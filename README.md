# ResolvPulse AI — Operational Command Center

![Next.js](https://img.shields.io/badge/Next.js-16-black?logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?logo=fastapi)
![Gemini](https://img.shields.io/badge/Gemini-2.5_Flash-4285F4?logo=google)
![TypeScript](https://img.shields.io/badge/TypeScript-5-3178C6?logo=typescript)

> AI-powered Operational Command Center that transforms messy retail store documents into actionable executive dashboards.

---

## 🚀 Quick Start

### 1. Frontend (Next.js 15)

```bash
cd frontend
cp .env.example .env.local   # fill in Firebase + API URL
npm install
npm run dev
# → http://localhost:3000
```

### 2. Backend (FastAPI)

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows
# source venv/bin/activate    # Mac/Linux
pip install -r requirements.txt
# Create backend/.env with GEMINI_API_KEY=your_key
uvicorn main:app --reload --port 8000
# → http://localhost:8000
# → http://localhost:8000/docs  (Swagger UI)
```

---

## 🏗️ Architecture

```
ResolvPulse AI
├── frontend/               # Next.js 16 + TypeScript + Tailwind
│   ├── app/
│   │   ├── login/          # Firebase auth
│   │   ├── signup/
│   │   ├── dashboard/
│   │   │   ├── page.tsx          # Main dashboard
│   │   │   ├── upload/           # File upload center
│   │   │   ├── alerts/           # Critical alerts table
│   │   │   ├── insights/         # Analytics & charts
│   │   │   ├── compliance/       # Compliance radar
│   │   │   ├── inventory/        # Stock levels
│   │   │   ├── staffing/         # HR & shift coverage
│   │   │   ├── finance/          # Financial risks
│   │   │   ├── reports/          # Report history
│   │   │   ├── actions/          # AI recommendations
│   │   │   └── settings/         # App configuration
│   │   └── globals.css
│   ├── components/
│   │   ├── layout/         # Sidebar, Topbar
│   │   └── providers.tsx   # React Query + Firebase
│   ├── lib/
│   │   ├── api.ts           # Axios client + endpoints
│   │   ├── firebase.ts      # Firebase auth helpers
│   │   └── utils.ts         # Formatting utilities
│   ├── store/               # Zustand global state
│   └── types/               # TypeScript interfaces
│
└── backend/                # FastAPI + Python
    ├── main.py              # All routes + Gemini integration
    └── requirements.txt
```

---

## ✨ Features

| Feature | Status |
|---|---|
| Firebase Authentication (Email/Password) | ✅ |
| File Upload — PDF, DOCX, TXT, CSV | ✅ |
| Drag & Drop with progress tracking | ✅ |
| PDF Text Extraction (PyMuPDF) | ✅ |
| OCR for scanned PDFs (Tesseract) | ✅ |
| Gemini 2.5 Flash AI Analysis | ✅ |
| Structured JSON extraction | ✅ |
| Executive Dashboard (8 KPIs) | ✅ |
| Critical Alerts (filterable table) | ✅ |
| Compliance Radar Chart | ✅ |
| Inventory Stock Bar Chart | ✅ |
| Staffing Shift Coverage Chart | ✅ |
| Financial Risk + Cash Variance | ✅ |
| AI Action Center (4 priority tiers) | ✅ |
| Reports History | ✅ |
| CSV Export | ✅ |
| Global Search | ✅ |
| Dark/Light Theme Toggle | ✅ |
| Collapsible Sidebar | ✅ |
| Notification System | ✅ |
| Settings (Profile, Store, Notif, API) | ✅ |
| Responsive Design | ✅ |
| Framer Motion Animations | ✅ |

---

## 🧠 AI Analysis Flow

```
Document → Text Extraction → Cleaning → Gemini 2.5 Flash → JSON → Dashboard
            (PyMuPDF/OCR)    (regex)     (structured prompt)   (validation)
```

**Gemini extracts:**
- Executive Summary
- Critical Alerts (severity + category)
- Financial Risks (amounts, types)
- Compliance Status
- Inventory Issues
- Staffing Problems
- Event Timeline
- AI Recommendations (4 priority tiers)
- KPI Scores (Risk, Compliance, Staffing, Inventory)

---

## 🔑 Environment Variables

| Variable | Description |
|---|---|
| `NEXT_PUBLIC_API_URL` | FastAPI backend URL |
| `NEXT_PUBLIC_FIREBASE_*` | Firebase project config |
| `GEMINI_API_KEY` | Google Gemini API key |
| `SUPABASE_URL` | Supabase project URL |
| `SUPABASE_ANON_KEY` | Supabase anon key |
| `ALLOWED_ORIGINS` | CORS allowed origins |

Get your Gemini API key at: https://aistudio.google.com/app/apikey

---

## 🐳 Docker (Optional)

```bash
# Build and run both services
docker compose up --build
```

Create `docker-compose.yml` with `frontend` (port 3000) and `backend` (port 8000) services.

---

## 🚢 Deployment

### Vercel (Frontend)
```bash
cd frontend && npx vercel --prod
```

### Railway / Render (Backend)
```bash
# Set GEMINI_API_KEY and ALLOWED_ORIGINS env vars in dashboard
uvicorn main:app --host 0.0.0.0 --port $PORT
```

---

## 📊 Tech Stack

| Layer | Technology |
|---|---|
| Frontend | Next.js 16, TypeScript, Tailwind CSS |
| Charts | Recharts (Area, Bar, Line, Pie, Radar) |
| Animations | Framer Motion |
| State | Zustand + React Query |
| Auth | Firebase Authentication |
| Backend | FastAPI + Uvicorn |
| AI | Gemini 2.5 Flash |
| PDF | PyMuPDF + Tesseract OCR |
| Icons | Lucide React |

---

## 📝 License

MIT — Built for enterprise retail intelligence.
