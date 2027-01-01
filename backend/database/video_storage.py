import uuid
import os
import shutil
from datetime import datetime

# Directory to store uploaded videos
VIDEO_STORAGE_DIR = os.getenv("VIDEO_STORAGE_DIR", "stored_videos")

class VideoStorageService:
    def __init__(self):
        if not os.path.exists(VIDEO_STORAGE_DIR):
            os.makedirs(VIDEO_STORAGE_DIR)
            print(f"✅ Created video storage directory: {VIDEO_STORAGE_DIR}")
    
    def save_video(self, video_file, session_id=None, extension=".mp4"):
        """
        Save uploaded video file to storage.
        Returns the path to the saved video.
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            session_prefix = f"session_{session_id}_" if session_id else ""
            filename = f"{session_prefix}{timestamp}_{uuid.uuid4().hex[:8]}{extension}"
            filepath = os.path.join(VIDEO_STORAGE_DIR, filename)
            
            # Save the file (supports both FastAPI UploadFile and raw file-like objects)
            src = getattr(video_file, "file", video_file)
            with open(filepath, "wb") as f:
                shutil.copyfileobj(src, f)
            
            print(f"✅ Video saved: {filepath}")
            return filepath
        except Exception as e:
            print(f"❌ Error saving video: {e}")
            return None
    
    def get_video_path(self, filename):
        """Get full path to a stored video (sanitized against path traversal)."""
        safe_name = os.path.basename(filename)
        return os.path.join(VIDEO_STORAGE_DIR, safe_name)
    
    def delete_video(self, filepath):
        """Delete a video file."""
        try:
            if os.path.exists(filepath):
                os.remove(filepath)
                print(f"✅ Deleted video: {filepath}")
                return True
        except Exception as e:
            print(f"❌ Error deleting video: {e}")
        return False
    
    def list_videos(self):
        """List all stored videos."""
        try:
            videos = [f for f in os.listdir(VIDEO_STORAGE_DIR) if os.path.splitext(f)[1].lower() in ('.mp4', '.webm', '.mov')]
            return videos
        except Exception as e:
            print(f"❌ Error listing videos: {e}")
            return []

# Singleton instance
video_storage = VideoStorageService()
