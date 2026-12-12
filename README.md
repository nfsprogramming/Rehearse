# AI Smart Interview Coach

An AI-powered interview and group discussion preparation platform featuring real-time facial and speech analysis, multi-agent conversational coaching, and comprehensive performance metrics.

---

## Overview

**AI Smart Interview Coach** provides candidates with realistic, interactive mock interviews and group discussion simulations. Combining computer vision, natural language processing, and multi-agent orchestration, the platform evaluates verbal fluency, facial expressions, gaze stability, structured behavioral responses (STAR methodology), and role-specific technical competencies.

---

## Implemented Features

### 🎭 Interactive Avatars & Personalities
- **Interviewer Avatars**: Choose between professional male and female interviewer personas.
- **Interviewer Personalities**: Configurable behavioral styles (Friendly HR, Technical Specialist, Stress Interviewer).
- **Synchronized Lip Animation**: Real-time canvas-based facial animation synchronized with speech synthesis.

### 👁️ Facial & Behavioral Analysis
- **Landmark Tracking**: MediaPipe Face Mesh integration for tracking facial landmarks and head pose (yaw, pitch, roll).
- **Gaze & Eye Contact**: Gaze stability tracking and attention-level scoring.
- **Stress & Expression Metrics**: Blink frequency and expression stability monitoring.
- **Integrity Alerts**: Real-time detection of multiple faces or extended periods looking away from the camera.

### 📝 Speech & NLP Evaluation
- **Fluency & Clarity**: Speech evaluation measuring pacing, filler word frequency, and grammatical precision.
- **STAR Scoring**: Behavioral answer evaluation tracking Situation, Task, Action, and Result structure.
- **Technical Knowledge Matching**: Keyword analysis across multiple roles (Software Engineer, Data Scientist, AI/ML Engineer, Product Manager, Finance, and HR).
- **Company Question Sets**: Role- and company-specific question sets (including Amazon Leadership Principles and Google GCA style questions).

### 🤖 Multi-Agent Group Discussion Engine
- **LangGraph Orchestration**: State graph managing multi-turn group discussions.
- **Tri-Brain Architecture**:
  - **Brain A (Interviewer)**: Generates conversational turns, asks follow-up questions, and challenges viewpoints.
  - **Brain B (Analyst)**: Evaluates user responses against curated golden knowledge arguments.
  - **Brain C (Candidate)**: Generates realistic peer responses to simulate active group dynamics.
- **Curated Knowledge Base**: Pre-loaded debate and discussion topics covering technology, economic, and social domains.

### 💎 Premium Assessment Tools
- **Resume Scoring**: Text analysis and keyword extraction evaluating skill coverage and relevance.
- **Attire & Presentation Evaluation**: Camera-based professional attire brightness and composition check.
- **Aptitude Testing**: Integrated reasoning, logic, and aptitude question modules.

### 📊 Performance Analytics & Reporting
- **Real-Time Workspace**: Live confidence metrics, emotion indicators, and real-time transcription.
- **Visual Analytics**: Interactive trend charts powered by Chart.js.
- **Exportable PDF Reports**: Performance summaries with detailed score breakdowns exportable via `html2pdf.js`.

---

## Tech Stack

| Layer | Technologies |
| :--- | :--- |
| **Backend** | Python 3.11+, FastAPI, Uvicorn, LangGraph, LangChain (`langchain-google-genai`), Pydantic |
| **Analysis & AI** | MediaPipe, OpenCV, Scikit-learn, TextBlob, SpeechRecognition |
| **Storage** | SQLite (local default), MongoDB (production-ready session storage) |
| **Frontend** | HTML5, Vanilla JavaScript (ES6+), TailwindCSS (CDN), Chart.js, Lucide Icons, html2pdf.js |
| **Browser APIs** | Web Speech API (SpeechRecognition & SpeechSynthesis), MediaRecorder API, Canvas API |
| **DevOps & Containers**| Docker, Docker Compose |

---

## Prerequisites

- **Python**: 3.10 or 3.11 recommended
- **Web Browser**: Modern browser with Web Speech and MediaDevices support (Google Chrome or Chromium-based browsers recommended)
- **Git**: For cloning the repository
- **Docker & Docker Compose** (Optional, for containerized execution)
- **Google Gemini API Key** (Optional, required for LLM-powered multi-agent group discussion features)

---

## Installation & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/nfsprogramming/AI-Smart-Interview-Coach.git
cd AI-Smart-Interview-Coach
```

### 2. Configure Environment Variables
Copy the example environment configuration in the `backend/` directory:
```bash
# Windows (PowerShell)
Copy-Item backend/.env.example backend/.env

# Linux / macOS
cp backend/.env.example backend/.env
```

Edit `backend/.env` to configure your preferences:
- `SQLITE_DB_PATH`: SQLite database file path (defaults to `interview_coach.db`).
- `MONGO_URI`: MongoDB connection URI (optional; SQLite fallback is used if omitted).
- `GOOGLE_API_KEY`: Required if using live Gemini models for the LangGraph multi-agent discussion engine (mock fallbacks are used when omitted).

### 3. Backend Setup

Create and activate a virtual environment:
```bash
# Create virtual environment
python -m venv venv

# Activate on Windows:
venv\Scripts\activate

# Activate on Linux / macOS:
source venv/bin/activate

# Install backend dependencies
cd backend
pip install -r requirements.txt
cd ..
```

---

## Running the Application

### Option A: Quickstart Script (Windows)
Double-click `start_web.bat` or run from PowerShell:
```powershell
.\start_web.bat
```
This launches the FastAPI backend in a new command window and opens `frontend_web/index.html` in your default browser.

### Option B: Manual Startup

1. **Start the Backend API**:
   ```bash
   cd backend
   uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
   ```
   - API Root: `http://localhost:8000`
   - Interactive OpenAPI Docs: `http://localhost:8000/docs`

2. **Open the Frontend**:
   Serve `frontend_web/` using any static file server or open directly:
   ```bash
   # Using Python's built-in HTTP server
   cd frontend_web
   python -m http.server 5500
   ```
   Navigate to `http://localhost:5500` (or open `frontend_web/index.html` in your browser).

### Option C: Docker Compose
```bash
cp .env.example .env
docker compose up --build -d
```
This builds and runs the Nginx web frontend (`http://localhost:8080`), Gunicorn/FastAPI backend, and authenticated MongoDB 7.0 instance.

---

## Project Structure

```
AI-Smart-Interview-Coach/
├── backend/
│   ├── ai_engine/               # Multi-agent LangGraph brains & RAG service
│   │   ├── analyst.py           # Brain B: Participation & content evaluator
│   │   ├── candidate.py         # Brain C: Simulated candidate for practice loops
│   │   ├── gd_graph.py          # LangGraph state machine workflow
│   │   ├── interviewer.py       # Brain A: Dynamic moderator/interviewer policy
│   │   └── rag_service.py       # Topic retrieval engine
│   ├── api/                     # FastAPI route handlers
│   │   ├── auth.py              # Registration, login & JWT user endpoints
│   │   ├── interview.py         # Text, voice, video interview & aptitude endpoints
│   │   └── premium.py           # Resume, dress code, GD topics & graph endpoints
│   ├── app/
│   │   ├── services/            # Aptitude & feedback generation services
│   │   ├── main.py              # FastAPI application entry point & CORS/middleware
│   │   └── security.py          # PBKDF2 hashing, HMAC JWT, headers & rate limiting
│   ├── data/
│   │   └── golden_knowledge.json# Curated discussion topic knowledge base
│   ├── database/                # SQLite/MongoDB services, analytics & video storage
│   ├── services/
│   │   ├── audio_analysis/      # Speech recognition & NLP evaluation engines
│   │   ├── avatar_engine/       # Interactive avatar rendering & speech mapping
│   │   └── face_analysis/        # MediaPipe facial landmark & gaze detection
│   ├── .env.example             # Environment configuration template
│   ├── Dockerfile               # Backend container image definition
│   └── requirements.txt         # Python dependencies
├── docs/                        # Architectural documentation & technical specifications
│   ├── ARCHITECTURE.md
│   ├── BUGFIX_SCRIPT_ERRORS.md
│   ├── FEATURE_CHECKLIST.md
│   ├── FINAL_STATUS_REPORT.md
│   └── STORAGE_ANALYTICS.md
├── frontend_web/                # Web application interface
│   ├── assets/                  # Male and female interviewer avatars
│   ├── app.html                 # Main interview workspace & interactive dashboard
│   ├── applicant_login.html     # Candidate portal interface
│   ├── interviewer_login.html   # Interviewer administration interface
│   ├── login_selection.html     # Role selection entry point
│   ├── index.html               # Platform landing page
│   ├── login.css                # Authentication page styles
│   ├── script.js                # Frontend interview engine, canvas lipsync & Web APIs
│   ├── styles.css               # Application layout styling
│   ├── Dockerfile               # Nginx frontend container definition
│   └── nginx.conf               # Reverse proxy & security headers config
├── ml_models/                   # Planned local ML model configurations (Wav2Lip, Whisper)
├── mobile_app/                  # Mobile client specification (Flutter pubspec)
├── .env.example                 # Root Docker environment template
├── docker-compose.yml           # Frontend, backend, and MongoDB orchestration
├── start_web.bat                # Windows quickstart launcher
├── LICENSE                      # MIT License
└── README.md                    # Project documentation
```

---

## Usage Workflow

1. **Select Interview Mode**: Choose your preferred practice format on the landing page (Text, Voice, Video, Aptitude, or Group Discussion).
2. **Configure Session**: Select your target job role, target company, and desired interviewer personality.
3. **Conduct Interview**:
   - In **Voice/Video Mode**, grant browser permissions for microphone and camera access.
   - The AI interviewer poses role-tailored questions. Speak or type your answers.
   - Real-time monitors reflect gaze contact and expression stability.
4. **Group Discussion Practice**: Select a debate topic to engage with the AI moderator and simulated peers in structured turn-taking.
5. **Review Analytics & Export**:
   - Inspect performance metrics across communication, technical precision, confidence, and STAR scoring.
   - Generate and download a comprehensive performance PDF report.

---

## Releases & Downloads

Pre-packaged releases and source archives are available on GitHub:
- [GitHub Releases](https://github.com/nfsprogramming/AI-Smart-Interview-Coach/releases)

---

## Limitations

- **Browser Audio/Video Permissions**: Video and speech recognition features require a Chromium-based browser supporting the Web Speech API and MediaRecorder API.
- **External Dependencies**: Local face analysis requires system OpenGL libraries (`libgl1`, `libglib2.0-0` on Linux/Docker).
- **LLM Connectivity**: Live multi-agent GD generation requires an active internet connection and a valid `GOOGLE_API_KEY`; fallback logic operates automatically when unavailable.

---

## Contributing

Contributions, issues, and feature requests are welcome. Please refer to [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) for architectural details before submitting pull requests.

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/improvement`)
3. Commit your changes (`git commit -m 'feat: Add feature'`)
4. Push to the branch (`git push origin feature/improvement`)
5. Open a Pull Request

---

## Docker (Production Setup)

Run the full web stack (Nginx frontend + Gunicorn/FastAPI backend + authenticated MongoDB 7.0) with Docker alone:

1. Copy the environment template and set strong secrets (`JWT_SECRET`, `MONGO_INITDB_ROOT_PASSWORD`, `GOOGLE_API_KEY`):
   ```bash
   cp .env.example .env
   ```
2. Build and start all services:
   ```bash
   docker compose up --build -d
   ```
3. Open **http://localhost:8080** in your browser.
4. Useful commands:
   - View logs: `docker compose logs -f`
   - Stop containers: `docker compose down`
   - Reset all persisted data (DB & uploads): `docker compose down -v`

---

## License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.
