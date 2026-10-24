from fastapi import APIRouter, File, UploadFile, Form
import shutil
import os
# import cv2
# import numpy as np

router = APIRouter()

# --- 1. Resume Scanning ---
@router.post("/resume")
async def analyze_resume(file: UploadFile = File(...)):
    """
    Mock Resume Analysis: Extracts keywords, checks formatting, and gives a score.
    """
    try:
        content = await file.read()
        text = content.decode("utf-8", errors="ignore").lower()
        
        # Simple Keyword Matching
        keywords = ["python", "java", "leadership", "project", "managed", "scale", "team", "communication", "sql", "aws"]
        found = [k for k in keywords if k in text]
        
        score = min(100, len(found) * 10)
        
        return {
            "status": "success",
            "score": score,
            "found_keywords": found,
            "feedback": f"Found {len(found)} key skills. " + ("Add more technical terms." if score < 70 else "Strong resume.")
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

# --- 2. Dress Code Evaluation ---
@router.post("/dress_code")
async def analyze_dress_code(file: UploadFile = File(...)):
    """
    Mock Dress Code Analysis: Detects if attire looks 'Professional' (Dark colors, collared shirts approx).
    """
    try:
        # Save temp
        # with open("temp_dress.jpg", "wb") as f:
        #     f.write(await file.read())
            
        # img = cv2.imread("temp_dress.jpg")
        
        # # Heuristic: Analyze center-bottom area (shirt area)
        # h, w, _ = img.shape
        # shirt_area = img[int(h*0.6):h, int(w*0.2):int(w*0.8)]
        
        # # Calculate average color (brightness)
        # avg_color_per_row = np.average(shirt_area, axis=0)
        # avg_color = np.average(avg_color_per_row, axis=0)
        # brightness = np.mean(avg_color)
        
        # # Determine strictness
        # feedback = "Professional Attire"
        # score = 90
        
        # if brightness > 200: 
        #     feedback = "Looks like a white shirt. Very professional."
        #     score = 95
        # elif brightness < 50:
        #     feedback = "Dark suit/shirt detected. Good for formal roles."
        #     score = 95
        # else:
        #     feedback = "Casual/Colorful attire detected. Consider a plain shirt for banking/condulting roles."
        #     score = 75
            
        # os.remove("temp_dress.jpg")
        
        return {
            "status": "success",
            "dress_score": 85,
            "feedback": "Professional Attire (Mock)"
        }
    except Exception as e:
        return {"status": "error", "message": str(e)}

from database.gd_service import gd_service

# --- 3. Intellingent Group Discussion ---
@router.get("/gd/start")
async def start_gd(topic_id: str = "impact_of_social_media"):
    topic = gd_service.get_topic(topic_id)
    if not topic:
        return {"status": "error", "message": "Topic not found"}
    return {
        "status": "success",
        "topic": topic['title'],
        "ai_intro": "Hello everyone. My name is Rohan. I'll start the discussion. Our topic is " + topic['title'] + ". In my opinion, it has revolutionized connectivity..."
    }

@router.get("/gd/topics")
async def get_all_topics():
    topics = gd_service.get_all_topics()
    return {"status": "success", "topics": topics}

@router.post("/gd/respond")
async def respond_gd(
    message: str = Form(...), 
    history: str = Form("[]"),
    topic_id: str = Form("impact_of_social_media")
):
    try:
        import json
        hist = json.loads(history)
        
        # Save user message to history
        hist.append({"role": "user", "content": message})
        
        # Generate AI Response
        ai_resp = await gd_service.generate_ai_response(topic_id, hist, message)
        hist.append({"role": "ai", "content": ai_resp['message'], "name": ai_resp['candidate']})
        
        return {
            "status": "success",
            "response": ai_resp['message'],
            "candidate": ai_resp['candidate'],
            "history": hist
        }
    except Exception as e:
        import traceback
        with open("critical_error.log", "w", encoding="utf-8") as f:
            f.write(traceback.format_exc())
        return {"status": "error", "message": f"Internal Error: {str(e)}"}

@router.post("/gd/evaluate")
async def evaluate_gd(history: str = Form(...), topic_id: str = Form(None)):
    import json
    hist = json.loads(history)
    results = await gd_service.evaluate_performance(hist, topic_id)
    return {"status": "success", "results": results}

@router.post("/gd/train")
async def run_training(topic_id: str = "impact_of_social_media", turns: int = 5):
    """
    Trigger a self-training loop between AI Agents.
    """
    try:
        log = await gd_service.run_self_training_cycle(topic_id, turns)
        return {"status": "success", "log": log}
    except Exception as e:
        return {"status": "error", "message": str(e)}
