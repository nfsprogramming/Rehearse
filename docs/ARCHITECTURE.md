# AI Smart Interview Coach - Project Architecture

## 📁 Project Structure

```
AI Interview Coach/
│
├── backend/                          # Backend API Server
│   ├── api/                          # API Routes & Endpoints
│   │   ├── __init__.py
│   │   ├── interview.py              # Interview analysis endpoints
│   │   └── premium.py                # Premium features endpoints
│   │
│   ├── models/                       # Data Models (Future)
│   │   └── (Pydantic models for request/response)
│   │
│   ├── services/                     # Business Logic Services
│   │   ├── face_analysis/            # Facial Analysis Module
│   │   │   ├── __init__.py
│   │   │   └── face_service.py       # MediaPipe face detection, emotion, gaze
│   │   │
│   │   ├── audio_analysis/           # Audio & NLP Module
│   │   │   ├── __init__.py
│   │   │   ├── speech_service.py     # Speech-to-text, filler detection
│   │   │   └── nlp_service.py        # Grammar, STAR method, sentiment
│   │   │
│   │   └── avatar_engine/            # Avatar Generation (Future)
│   │       ├── __init__.py
│   │       └── avatar_service.py     # Wav2Lip/SadTalker integration
│   │
│   ├── database/                     # Data Persistence Layer
│   │   ├── __init__.py
│   │   ├── db_service.py             # MongoDB/SQLite hybrid
│   │   ├── analytics_service.py      # Performance analytics
│   │   └── video_storage.py          # Video file management
│   │
│   ├── app/                          # Legacy app structure (being phased out)
│   │   ├── main.py                   # FastAPI application entry point
│   │   └── services/                 # Remaining services (feedback, aptitude)
│   │
│   └── stored_videos/                # Video storage directory
│
├── frontend_web/                     # Web Application
│   ├── interviewer_avatar/           # Avatar assets
│   │   ├── avatar_male.jpg
│   │   └── avatar_female.jpg
│   │
│   ├── interview_ui/                 # UI Components (implicit in files)
│   │   ├── index.html                # Main application
│   │   ├── script.js                 # Application logic
│   │   └── styles.css                # Styling
│   │
│   └── assets/                       # Static assets
│
├── mobile_app/                       # Mobile Application (Flutter/React Native)
│   ├── screens/                      # App screens
│   ├── widgets/                      # Reusable UI components
│   └── services/                     # API integration services
│
├── ml_models/                        # Machine Learning Models
│   ├── face_emotion.onnx             # (Future) Emotion recognition model
│   ├── wav2lip/                      # (Future) Lip-sync model
│   └── whisper/                      # (Future) Local speech-to-text
│
├── docs/                             # Documentation
│   ├── architecture.pdf              # System architecture diagram
│   ├── technical_report.pdf          # Technical implementation details
│   ├── STORAGE_ANALYTICS.md          # Database & analytics guide
│   └── README.md                     # Project overview
│
├── interview_coach.db                # SQLite database (if MongoDB unavailable)
├── start_web.bat                     # Quick start script
└── requirements.txt                  # Python dependencies

```

## 🏗️ Architecture Overview

### Backend Architecture

**Technology Stack:**
- **Framework**: FastAPI (Python 3.8+)
- **Database**: MongoDB (primary) / SQLite (fallback)
- **ML Libraries**: MediaPipe, OpenCV, SpeechRecognition
- **NLP**: VaderSentiment, TextBlob, LanguageTool

**Service Layers:**

1. **API Layer** (`backend/api/`)
   - RESTful endpoints
   - Request validation
   - Response formatting

2. **Service Layer** (`backend/services/`)
   - **Face Analysis**: Emotion detection, head pose, eye gaze, stress index
   - **Audio Analysis**: STT, filler detection, fluency scoring
   - **NLP Analysis**: Grammar, STAR method, technical keyword matching
   - **Avatar Engine**: (Future) Video generation with lip-sync

3. **Data Layer** (`backend/database/`)
   - Session storage
   - Video file management
   - Analytics computation

### Frontend Architecture

**Technology Stack:**
- **Core**: Vanilla HTML5, CSS3, JavaScript (ES6+)
- **Libraries**: Chart.js (visualizations), html2pdf.js (reports)
- **APIs**: Web Speech API, MediaRecorder API, Canvas API

**Key Features:**
- Real-time avatar lip-sync simulation
- Live emotion/confidence tracking
- Multi-mode interview (text, audio, video)
- Analytics dashboard with charts

### Mobile App Architecture

**Planned Stack:**
- **Framework**: Flutter or React Native
- **Features**: Same as web + native camera/mic access
- **Offline Mode**: Local storage for practice sessions

## 🔄 Data Flow

### Interview Session Flow

```
User Input (Text/Audio/Video)
    ↓
Frontend Capture & Upload
    ↓
Backend API Endpoint
    ↓
Service Processing (Face/Audio/NLP)
    ↓
Database Storage (MongoDB/SQLite)
    ↓
Analytics Computation
    ↓
Response to Frontend
    ↓
Display Results + Next Question
```

### Video Storage Flow

```
User Records Video
    ↓
Upload to /interview/video
    ↓
Save to stored_videos/ directory
    ↓
Analyze with FaceService
    ↓
Store path in database
    ↓
Return analysis + video_path
```

## 🎯 Key Design Decisions

### 1. Dual Database System
- **Why**: Flexibility for development (SQLite) and production (MongoDB)
- **How**: Automatic fallback detection in `db_service.py`

### 2. Modular Service Architecture
- **Why**: Separation of concerns, easier testing, scalability
- **How**: Each analysis type (face, audio, NLP) is isolated

### 3. Frontend Canvas Avatar
- **Why**: No backend dependency for basic lip-sync
- **Future**: Replace with Wav2Lip for photorealistic avatars

### 4. Real-time Analytics
- **Why**: Immediate feedback improves learning
- **How**: On-demand computation from session history

## 🚀 Deployment Architecture

### Development
```
localhost:8000 (Backend FastAPI)
localhost:5500 (Frontend - Live Server)
```

### Production (Recommended)
```
Backend: AWS EC2 / Azure VM / Google Cloud Run
Database: MongoDB Atlas (cloud)
Frontend: Netlify / Vercel / AWS S3 + CloudFront
Video Storage: AWS S3 / Azure Blob Storage
```

## 📊 Performance Considerations

- **Video Processing**: Async processing for large files
- **Database Queries**: Indexed by timestamp for fast retrieval
- **Analytics**: Cached for frequently accessed summaries
- **Frontend**: Lazy loading for charts and heavy components

## 🔐 Security

- **CORS**: Configured for development (allow all), restrict in production
- **File Upload**: Size limits, type validation
- **Database**: No external access by default (localhost)
- **API**: Rate limiting recommended for production

## 🔮 Future Enhancements

1. **ML Models Integration**
   - Deploy Wav2Lip for realistic avatars
   - Add Whisper for better STT
   - Integrate emotion recognition models

2. **Real-time Processing**
   - WebSocket for live feedback during recording
   - Streaming video analysis

3. **Multi-user Support**
   - User authentication
   - Personal dashboards
   - Progress tracking

4. **Advanced Analytics**
   - Comparative analysis (vs peers)
   - Industry benchmarks
   - AI-powered improvement suggestions

## 📚 Documentation Files

- **README.md**: Quick start guide
- **STORAGE_ANALYTICS.md**: Database and analytics details
- **architecture.pdf**: Visual system diagrams (to be created)
- **technical_report.pdf**: Implementation details (to be created)

---

**Version**: 2.0  
**Last Updated**: 2026-01-06  
**Maintainer**: AI Interview Coach Team
