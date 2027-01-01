# AI Smart Interview Coach - Storage & Analytics

## 🗄️ Database Configuration

### Dual-Mode Storage System
The application supports **MongoDB** (primary) with **SQLite** (fallback):

- **MongoDB**: For production use with scalable cloud storage
- **SQLite**: For local development and testing

### MongoDB Setup (Optional)

1. **Install MongoDB Community Edition**:
   ```bash
   # Windows: Download from https://www.mongodb.com/try/download/community
   # Or use MongoDB Atlas (cloud): https://www.mongodb.com/cloud/atlas
   ```

2. **Start MongoDB Service**:
   ```bash
   # Windows
   net start MongoDB
   
   # Or run manually
   mongod --dbpath="C:\data\db"
   ```

3. **Connection String**:
   - Default: `mongodb://localhost:27017/`
   - Database: `interview_coach_ai`
   - Collection: `sessions`

### SQLite (Default)
- No setup required
- Database file: `interview_coach.db`
- Automatically created on first run

## 📊 Data Storage Features

### 1. Session Data
Each interview session stores:
- **Timestamp**: Date and time of session
- **Type**: text, audio, video, aptitude
- **Score**: Overall performance score (0-100)
- **Metrics**: Detailed analysis metrics (JSON)
- **Feedback**: AI-generated feedback text
- **Video Path**: Location of stored video file (for video sessions)

### 2. Video Storage
- **Directory**: `stored_videos/`
- **Format**: MP4
- **Naming**: `session_<id>_<timestamp>.mp4`
- **Features**:
  - Automatic file management
  - Path tracking in database
  - Easy retrieval for review

### 3. Analytics Engine
The system provides comprehensive analytics:

#### Performance Summary
- Total sessions count
- Average score across all sessions
- Improvement trend (recent vs older performance)
- Best performing category
- Categories needing improvement
- Breakdown by session type

#### Detailed Metrics
- Aggregated metrics across sessions
- Category-specific analysis
- Latest session details

#### Timeline Data
- Performance over time
- Score progression charts
- Session type distribution

#### Strengths & Weaknesses
- Top 5 strengths (metrics scoring ≥75)
- Top 5 weaknesses (metrics scoring <60)
- All metrics averages

## 🔌 API Endpoints

### Analytics Endpoints

```
GET /interview/analytics/summary?days=30
- Returns performance summary for last N days

GET /interview/analytics/metrics?session_type=video
- Returns detailed metrics breakdown
- Optional: filter by session type

GET /interview/analytics/timeline
- Returns timeline data for charts (last 20 sessions)

GET /interview/analytics/insights
- Returns strengths and weaknesses analysis
```

### Session Management

```
GET /interview/history
- Returns recent interview sessions (default: 5)

POST /interview/video
- Uploads and analyzes video
- Stores video file
- Returns analysis + video path
```

## 📈 Frontend Integration

### History Tab
The History tab now displays:
- **Analytics Dashboard**: Performance summary cards
- **Timeline Chart**: Score progression over time
- **Session List**: Recent interviews with scores

### Usage
```javascript
// Load analytics when switching to history tab
loadAnalyticsDashboard();

// Components:
// - Performance summary cards
// - Timeline chart (Chart.js)
// - Category breakdown
```

## 🔧 Configuration

### Database Settings
Edit `backend/app/services/db_service.py`:

```python
MONGO_URI = "mongodb://localhost:27017/"  # Change for cloud
DB_NAME = "interview_coach_ai"            # Database name
```

### Video Storage
Edit `backend/app/services/video_storage.py`:

```python
VIDEO_STORAGE_DIR = "stored_videos"  # Change storage location
```

## 🚀 Production Deployment

### MongoDB Atlas (Recommended)
1. Create free cluster at https://www.mongodb.com/cloud/atlas
2. Get connection string
3. Update `MONGO_URI` in `db_service.py`
4. Restart backend

### Cloud Video Storage
For production, consider:
- **AWS S3**: For scalable video storage
- **Azure Blob Storage**: Microsoft cloud storage
- **Google Cloud Storage**: Google cloud platform

Update `video_storage.py` to integrate cloud storage SDK.

## 📊 Data Privacy

- All data stored locally by default
- MongoDB connection uses localhost (no external access)
- Video files stored in local directory
- No data sent to external services (except optional cloud storage)

## 🔍 Monitoring

Check database mode on startup:
```
✅ Connected to MongoDB.
```
or
```
⚠️ MongoDB not available. Falling back to SQLite.
```

## 📝 Notes

- SQLite is production-ready for small-scale deployments
- MongoDB recommended for >1000 sessions or multi-user scenarios
- Video files can grow large - monitor disk space
- Analytics calculations are performed on-demand (not cached)
