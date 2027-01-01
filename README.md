# AI Smart Interview Coach

An interview and group-discussion preparation platform built with FastAPI, SQLite/MongoDB, MediaPipe, and a vanilla HTML/CSS/JS web frontend.

---

## Implemented Features

### Authentication & Role-Based Access
- **PBKDF2-HMAC-SHA256** password hashing (200,000 iterations, random 16-byte salt) and HMAC-SHA256 **JWT** authentication (`HS256` enforced, live role refresh from the database).
- Separate **Applicant** and **Interviewer / Admin** sign-in flows (`applicant_login.html`, `interviewer_login.html`, `login_selection.html`). Interviewer registration requires `INTERVIEWER_INVITE_CODE`.
- Sliding-window rate limiting with bounded memory, security response headers (`X-Content-Type-Options`, `X-Frame-Options`, `Referrer-Policy`, `Permissions-Policy`, `CSP`), and themed sign-out confirmation modal.

### Four-Round Candidate Journey (`index.html` → `app.html`)
Sequential round gating enforced on both navigation and module actions:
1. **Aptitude Round (`?mode=aptitude`)** — Powered by [backend/data/aptitude_bank.json](backend/data/aptitude_bank.json) with **201 verified unique questions** across Quantitative Aptitude (87), Logical Reasoning (64), Verbal Ability (40), and Data Interpretation (10). Includes section and length selectors (5 / 10 / 20), instant feedback, progress bar, and a 67% pass threshold.
2. **Group Talk (`?mode=gd`)** — Topic selector with search, LangGraph multi-agent engine (`analyst -> interviewer`) backed by `golden_knowledge.json` and Gemini (`gemini-2.0-flash` when `GOOGLE_API_KEY` is configured; returns HTTP `503` otherwise), plus a clearly labeled sample discussion.
3. **Technical Round (`?mode=video`)** — Camera recording with microphone fallback, inline device/permission error messages, and MediaPipe Face Mesh analysis (head pose, gaze stability, blink rate, iris movement variance, multi-face detection, smile heuristic).
4. **HR & Culture (`?mode=text&personality=hr`)** — Written STAR-guided answer evaluation using VADER sentiment, TextBlob sentence length, power/weak words, STAR pillars, and role keywords.

### Resume Analyser (`?mode=resume`)
- Parses **PDF** (`pypdf`), **DOCX** (bounded XML extraction against zip bombs), **TXT**, and **MD** uploads (up to 5 MB).
- Returns a weighted 0–100 score across **Contact details (15)**, **Core sections (20)**, **Skills & role fit (25)**, **Measurable impact & action verbs (25)**, and **Length & formatting (15)**.
- Includes optional **Target role** skill coverage and **Job description** keyword match percentage.

### Reports & PDF Export (`?mode=history`)
- Per-user session history, analytics summary, and Chart.js performance trend chart.
- High-contrast light-paper **PDF report export** via `html2pdf.js` with embedded white-background radar chart snapshot and score breakdown bars.

### Interviewer / Admin Dashboard (`admin.html`)
- Strictly gated to `role == "interviewer"` (`403` for applicants, `401` unauthenticated):
  - **Overview** — real account/session totals, mode bar chart, database/AI status, and recent sessions.
  - **Candidates** — searchable account list with session counts and scores (never exposes `password_hash`).
  - **Sessions** — filterable across candidates with review modal (`video_path` sanitized to `has_video`).
  - **GD Topics** — searchable view of the discussion knowledge base.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11/3.12, FastAPI, Uvicorn / Gunicorn, Pydantic, LangGraph, `langchain-google-genai` |
| **Analysis** | MediaPipe `0.10.21`, OpenCV, NumPy, TextBlob, `vaderSentiment`, `SpeechRecognition`, `pypdf` |
| **Storage** | SQLite (default fallback), MongoDB 7.0 (via `pymongo` / Docker Compose) |
| **Frontend** | HTML5, CSS3, Vanilla JS (ES6+), Chart.js, `html2pdf.js`, Web Speech & MediaRecorder APIs |
| **Containers** | Docker (multi-stage non-root), Docker Compose, Nginx `1.27-alpine` |

---

## Prerequisites

- **Python 3.11 or 3.12** and `ffmpeg` (for audio transcription)
- **Chromium-based browser** (Chrome or Edge) for camera/microphone APIs
- **Docker & Docker Compose** (optional, for containerized run)
- **`GOOGLE_API_KEY`** (optional, required for live Group Talk AI replies and evaluation)

---

## Local Setup & Run

### 1. Configure Environment
```powershell
Copy-Item backend/.env.example backend/.env
```
Generate a strong `JWT_SECRET` (required — the server refuses to start without it) and optionally set `INTERVIEWER_INVITE_CODE` and `GOOGLE_API_KEY`:
```powershell
python -c "import secrets; print(secrets.token_hex(32))"
```

### 2. Install & Run Backend
```powershell
cd backend
python -m venv .venv
.venv\Scripts\activate      # Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt
python -m textblob.download_corpora lite
uvicorn app.main:app --host 127.0.0.1 --port 8000
```
- API root: `http://127.0.0.1:8000`
- Health check: `http://127.0.0.1:8000/health`
- Interactive docs (when `ENV != production`): `http://127.0.0.1:8000/docs`

### 3. Run Frontend
From the repository root:
```powershell
.\start_web.bat
# Or manually:
python -m http.server 5500 --bind 127.0.0.1 --directory frontend_web
```
Open **http://127.0.0.1:5500/login_selection.html**.

---

## Docker

Run the full stack (**Nginx `1.27-alpine` frontend** + **Gunicorn/FastAPI backend** + **authenticated MongoDB 7.0**) with Docker alone:

1. Copy `.env.example` to `.env` and set strong values for `JWT_SECRET`, `MONGO_INITDB_ROOT_PASSWORD`, `INTERVIEWER_INVITE_CODE`, and optionally `GOOGLE_API_KEY`:
   ```bash
   cp .env.example .env
   ```
2. Build and start:
   ```bash
   docker compose up --build -d
   ```
3. Open **http://localhost:8080** in your browser.
4. Common commands:
   - View logs: `docker compose logs -f`
   - Stop containers: `docker compose down`
   - Reset persisted data (DB & uploads): `docker compose down -v`
5. Vulnerability scan:
   ```bash
   docker scout cves local://ai-smart-interview-coach-backend:latest
   # or: trivy image ai-smart-interview-coach-backend:latest
   ```

---

## Testing

```powershell
cd backend
.venv\Scripts\python.exe -m pytest tests -v
```
Tests cover auth enforcement, per-user session isolation, hidden aptitude answers, invalid media rejection, `503` when `GOOGLE_API_KEY` is missing, whole-word resume/NLP matching, `501` dress code honesty, date filtering, deleted-user rejection, rate limiting, resume breakdown/JD matching, and `/admin/*` RBAC.

---

## Project Structure

```text
AI-Smart-Interview-Coach/
├── backend/
│   ├── ai_engine/            # LangGraph state machine & Gemini brains
│   ├── api/                  # auth, interview, premium, and admin routers
│   ├── app/                  # main.py, security.py, aptitude/resume/feedback services
│   ├── data/                 # aptitude_bank.json (201 verified Qs), golden_knowledge.json
│   ├── database/             # SQLite/MongoDB service, analytics, GD service, video storage
│   ├── services/             # audio_analysis, face_analysis, avatar_engine stub
│   ├── tests/test_api.py     # API & security regression tests
│   ├── Dockerfile            # Multi-stage non-root backend image
│   └── requirements.txt      # Actually imported backend dependencies
├── frontend_web/             # Login, Journey, Aptitude, GD, Video, Text, Resume, Reports, Admin
│   ├── Dockerfile            # Non-root nginx:1.27-alpine image
│   └── nginx.conf            # Reverse proxy (/auth, /premium, /interview, /admin, /health) & headers
├── docs/                     # Architecture and historical notes
├── ml_models/                # Notes for planned local models (Wav2Lip, Whisper)
├── mobile_app/               # Flutter pubspec stub (no Dart source implemented)
├── .github/workflows/ci.yml  # Python compile check
├── docker-compose.yml        # Frontend, backend, and MongoDB 7.0 orchestration
├── .env.example              # Root Docker environment template
└── start_web.bat             # Windows frontend quickstart launcher
```

---

## Known Limitations
- **Group Talk live AI** requires `GOOGLE_API_KEY`; endpoints return `503` without it.
- **Dress code analysis** returns `501 Not Implemented` (not built).
- **Lip-sync avatar engine** (`backend/services/avatar_engine/avatar_service.py`) and **mobile app** (`mobile_app/`) are stubs only.
- **Round progression** (`completed_rounds`) is stored in browser `localStorage`, not on the server.
- **In-memory rate limiting** is per Gunicorn worker (use Redis for multi-node deployments).
- **Speech-to-text** relies on Google Speech Recognition and requires internet access.
- **TLS/HTTPS**: serve behind a TLS-terminating reverse proxy in production (and enable HSTS there).

---

## Releases
Pre-packaged web/source release archives are published on [GitHub Releases](https://github.com/nfsprogramming/AI-Smart-Interview-Coach/releases).

## License
Released under the [MIT License](LICENSE).
