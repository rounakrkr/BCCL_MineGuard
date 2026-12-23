# MineGuard — Multi-Mine IoT & AI Safety Monitoring Prototype (BCCL)

An end-to-end IoT and software safety monitoring **prototype** built during vocational training at **Bharat Coking Coal Limited (BCCL), Bastacolla Area** (May–June 2026), with post-traineeship LLM grounding and regression-test hardening added in December 2026.

- **Live Dashboard:** https://bccl-mine-guard.vercel.app/
- **Backend API:** Hosted on Render (`GET /api/status` health check)

> **Scope note:** This is a working vocational-training prototype covering **8 BCCL colliery models** on the dashboard. The ESP8266 sensor node and web stack are real, but it is **not permanently deployed underground**; dashboard readings are seeded with simulated snapshots for demonstration.

---

## Architecture

```text
ESP8266 Node (hardware/esp8266_sensor_node/main/main.ino)
  ├─ CD4051 Analog Multiplexer (A0) -> MQ-4 (CH4), MQ-7 (CO), MQ-2 (Smoke)
  ├─ DHT11 (Temperature & Humidity)
  ├─ Flame Sensor + RGB Status LED + Buzzer (real-time local alerts)
  └─ HTTPS POST every 10s -> /api/sensor/data
                                    │
Flask + MySQL Backend (backend/, deployed on Render)
  ├─ routes/sensor_routes.py  (ingestion, optional per-mine mine_id targeting)
  ├─ routes/mine_routes.py    (8 mines & latest/historical readings)
  ├─ routes/alert_routes.py   (logged WARNING/DANGER alerts)
  ├─ utils/thresholds.py      (single shared THRESHOLDS config + get_overall_status)
  └─ routes/groq_routes.py    (Groq-hosted LLM plain-language advisory)
                                    │
React + Vite + Tailwind + Recharts Frontend (frontend/, deployed on Vercel)
  ├─ Home overview (8 mine cards, live polling, SAFE / WARNING / DANGER counts)
  └─ /mine/:id detail page (gauges, trend charts, incident log, AI advisory box)
```

---

## Configured Safety Thresholds (`backend/utils/thresholds.py`)

These are **configured prototype thresholds** shared between status evaluation, alert logging, and the LLM advisory prompt (they are not claimed as certified statutory DGMS limits):

| Sensor | Safe (`< warning`) | Warning (`>=`) | Danger (`>=`) |
| :--- | :---: | :---: | :---: |
| Methane (`CH4`, PPM) | `< 3800` | `3800` | `4500` |
| Carbon Monoxide (`CO`, PPM) | `< 400` | `400` | `500` |
| Temperature (`°C`) | `< 38` | `38` | `45` |
| Humidity (`%`) | `< 90` | `90` | `95` |
| Smoke (`PPM`) | `< 3500` | `3500` | `4200` |
| Flame Sensor (`fire_detected`) | `false` | — | `true` (forces `DANGER`) |

---

## Post-Traineeship Hardening (Dec 2026)

1. **Per-mine ingestion support:** Added optional `mine_id` handling in `backend/routes/sensor_routes.py` (backward-compatible with legacy ESP8266 payloads that broadcast to all mines) so demo collieries can hold distinct `SAFE` / `WARNING` snapshots.
2. **Model migration & grounded LLM advisories (`backend/routes/groq_routes.py`):**
   - Migrated off a retired Groq model to **`qwen/qwen3.8-27b`** (`temperature=0.1`, `timeout=8.0`).
   - After a model switch produced a false `"safe"` verdict on a `WARNING` methane reading (`3894.5 PPM`), moved **all** threshold comparisons out of the LLM: Python now computes per-sensor labels (`SAFE`, `WARNING (above safe limit)`, `DANGER`) and overall status from the single shared `THRESHOLDS` dictionary before calling the model.
   - Re-verified live against both `WARNING` (`Katras Colliery`) and `SAFE` (`Bastacolla Colliery`) snapshots.
3. **Frontend & routing fixes:** Added Vercel SPA rewrite (`frontend/vercel.json`) so direct links like `/mine/3` return `HTTP 200`, centered sensor gauge readouts, fixed trend-chart axis/legend padding, and resolved narrow-mobile overflow.
4. **Automated boundary test suite:** Added `backend/tests/test_thresholds.py` (`12` `pytest` tests covering all-safe, fire override, exact `SAFE`/`WARNING`/`DANGER` boundaries for all 5 sensors, danger-overrides-warning, `None` sensor values, `Katras` `WARNING` prompt grounding, explicit `DANGER` preservation, and fallback status computation).

---

## Local Setup & Tests

### Backend + Tests
```bash
cd backend
python -m venv venv
# Windows: .\venv\Scripts\activate  |  Linux/macOS: source venv/bin/activate
pip install -r requirements.txt

# Run the 12-test boundary & prompt-grounding suite
pytest -q tests/test_thresholds.py

# Run Flask API (set DB & GROQ_API_KEY in backend/.env)
python app.py
```

### Frontend
```bash
cd frontend
npm install
npm run dev
```

*(Database schema lives in `database/schema.sql`. Environment secrets belong in local `.env` files only and are git-ignored.)*

---

## Repository Contents

- `hardware/` — ESP8266 sensor node sketch (`main.ino`) and RGB diagnostic sketch
- `backend/` — Flask API routes, MySQL helper, shared `thresholds.py`, Groq advisory route, `tests/test_thresholds.py`
- `database/` — MySQL schema (`schema.sql`)
- `frontend/` — React 19 + Vite + Tailwind + Recharts dashboard and `vercel.json` SPA routing
- `BCCL_Training_Report.pdf` / `BCCL_Internship_Report_Full.md` — Vocational training documentation
