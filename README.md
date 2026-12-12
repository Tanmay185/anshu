# SENTINEL – Predictive Defence Logistics Management System

> **"Predict Today. Supply Tomorrow. Stay Mission Ready."**

SENTINEL is an AI-powered predictive logistics and forward supply chain demonstration platform combining **Time-Series ML Demand Forecasting**, **Inventory Management**, **GIS Hub Monitoring (Leaflet + OpenStreetMap)**, **Simulated IoT Warehouse Telemetry**, **Predictive Alerts**, **Logistics Analytics**, and **CSV / Print-Friendly Report Generation**.

> **Demonstration Disclaimer:** All locations, hub coordinates, weather profiles, supply figures, and sensor streams are strictly synthetic and fictional. No real military deployments, sensitive locations, operational routes, or classified data are used.

---

## Demo Credentials (Prototype Role Preview)

| Role | Email | Password |
| :--- | :--- | :--- |
| **Administrator** | `admin@sentinel.demo` | `sentinel-admin` |
| **Logistics Manager** | `manager@sentinel.demo` | `sentinel-manager` |
| **Inventory Officer** | `officer@sentinel.demo` | `sentinel-officer` |

---

## Project Architecture

- `backend/` — Modular FastAPI server (`routes/`, `controllers/`, `models/`, `services/`, `ml_models/`, `data/`)
- `frontend/` — React + TypeScript + Vite + Tailwind CSS + Framer Motion + Recharts + Leaflet (`components/`, `pages/`, `layouts/`, `hooks/`, `services/`, `charts/`, `types/`, `utils/`)

## Running Locally

1. **Backend (Port 8000):**
   ```powershell
   cd backend
   .\.venv\Scripts\python.exe -m uvicorn main:app --host 127.0.0.1 --port 8000
   ```
2. **Frontend (Port 5173):**
   ```powershell
   cd frontend
   npm run dev
   ```
   Open **http://localhost:5173** in your browser.
