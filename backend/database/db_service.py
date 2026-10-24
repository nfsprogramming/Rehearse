import sqlite3
import json
from datetime import datetime
import os

# Try importing MongoDB client
try:
    from pymongo import MongoClient
    MONGO_AVAILABLE = True
except ImportError:
    MONGO_AVAILABLE = False

from dotenv import load_dotenv

load_dotenv()

DB_PATH = os.getenv("SQLITE_DB_PATH", "interview_coach.db")
MONGO_URI = os.getenv("MONGO_URI", "mongodb://localhost:27017/")
DB_NAME = os.getenv("MONGO_DB_NAME", "interview_coach_ai")

class DBService:
    def __init__(self):
        self.mode = 'sqlite'
        if MONGO_AVAILABLE:
            try:
                self.client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=2000)
                self.client.server_info() # Trigger connection check
                self.db = self.client[DB_NAME]
                self.mode = 'mongo'
                print("✅ Connected to MongoDB.")
            except Exception as e:
                print(f"⚠️ MongoDB not available ({e}). Falling back to SQLite.")
                self.mode = 'sqlite'
        
        if self.mode == 'sqlite':
            self.init_sqlite()

    def init_sqlite(self):
        conn = sqlite3.connect(DB_PATH)
        c = conn.cursor()
        c.execute('''
            CREATE TABLE IF NOT EXISTS sessions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT,
                type TEXT,
                score REAL,
                metrics TEXT,
                feedback TEXT,
                video_path TEXT
            )
        ''')
        conn.commit()
        conn.close()

    def save_session(self, session_type, score, metrics, feedback, video_path=None):
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        if self.mode == 'mongo':
            doc = {
                "timestamp": timestamp,
                "type": session_type,
                "score": score,
                "metrics": metrics,
                "feedback": feedback,
                "video_path": video_path
            }
            self.db.sessions.insert_one(doc)
        else:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('''
                INSERT INTO sessions (timestamp, type, score, metrics, feedback, video_path) 
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (timestamp, session_type, score, json.dumps(metrics), feedback, video_path))
            conn.commit()
            conn.close()

    def get_recent_sessions(self, limit=5):
        if self.mode == 'mongo':
            cursor = self.db.sessions.find().sort("timestamp", -1).limit(limit)
            results = []
            for doc in cursor:
                doc['_id'] = str(doc['_id']) # Convert ObjectId to string
                results.append(doc)
            return results
        else:
            conn = sqlite3.connect(DB_PATH)
            c = conn.cursor()
            c.execute('SELECT * FROM sessions ORDER BY id DESC LIMIT ?', (limit,))
            rows = c.fetchall()
            conn.close()
            
            sessions = []
            for row in rows:
                sessions.append({
                    "id": row[0],
                    "timestamp": row[1],
                    "type": row[2],
                    "score": row[3],
                    "metrics": json.loads(row[4]) if row[4] else {},
                    "feedback": row[5],
                    "video_path": row[6]
                })
            return sessions

# Singleton instance
db = DBService()

def save_session(session_type, score, metrics, feedback, video_path=None):
    db.save_session(session_type, score, metrics, feedback, video_path)

def get_recent_sessions(limit=5):
    return db.get_recent_sessions(limit)

