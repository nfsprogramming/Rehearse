import json
import os
import logging
from fastapi import APIRouter, Depends, File, Form, HTTPException, Query, UploadFile, status

from app.security import get_current_user, validate_upload

logger = logging.getLogger("api.premium")

router = APIRouter(dependencies=[Depends(get_current_user)])


def require_ai():
    if not os.getenv("GOOGLE_API_KEY"):
        raise HTTPException(status_code=503, detail="AI is not configured. Set GOOGLE_API_KEY on the server.")

MAX_RESUME_BYTES = 5 * 1024 * 1024
MAX_IMAGE_BYTES = 10 * 1024 * 1024


def _parse_and_validate_history(raw_history: str) -> list[dict]:
    try:
        hist = json.loads(raw_history)
    except json.JSONDecodeError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid history JSON") from exc
    if not isinstance(hist, list):
        raise HTTPException(status_code=400, detail="History must be a list")
    cleaned = []
    for item in hist[-50:]:
        if not isinstance(item, dict):
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid history item")
        role = "ai" if item.get("role") == "ai" else "user"
        content = str(item.get("content", ""))[:2000]
        entry = {"role": role, "content": content}
        if "name" in item:
            entry["name"] = str(item["name"])[:60]
        cleaned.append(entry)
    return cleaned

# --- 1. Resume Scanning ---
@router.post("/resume")
async def analyze_resume(
    file: UploadFile = File(...),
    target_role: str = Form("general"),
    job_description: str = Form(""),
):
    """
    Structured resume analysis: sections, contact info, categorized skills,
    quantified impact, writing checks, and optional role/JD matching.
    """
    from app.services.resume_service import analyze_resume_content, extract_resume_text

    content = await validate_upload(
        file,
        allowed_extensions={".txt", ".pdf", ".docx", ".md"},
        max_bytes=MAX_RESUME_BYTES,
    )
    try:
        text = extract_resume_text(content, file.filename or "")
        return analyze_resume_content(
            text,
            target_role=target_role,
            job_description=job_description[:8000],
        )
    except HTTPException:
        raise
    except Exception:
        logger.exception("Resume analysis failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to analyze resume")

# --- 2. Dress Code Evaluation ---
@router.post("/dress_code")
async def analyze_dress_code(file: UploadFile = File(...)):
    """
    Mock Dress Code Analysis: Detects if attire looks 'Professional' (Dark colors, collared shirts approx).
    """
    await validate_upload(
        file,
        allowed_extensions={".jpg", ".jpeg", ".png", ".webp"},
        max_bytes=MAX_IMAGE_BYTES,
        allowed_mime_prefixes=("image/",),
    )
    raise HTTPException(status_code=501, detail="Dress code analysis is not available yet")

from database.gd_service import gd_service

# --- 3. Intellingent Group Discussion ---
@router.get("/gd/start")
async def start_gd(topic_id: str = "impact_of_social_media"):
    topic = gd_service.get_topic(topic_id)
    if not topic:
        raise HTTPException(status_code=404, detail="Topic not found")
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
    message: str = Form(..., min_length=1, max_length=2000),
    history: str = Form("[]"),
    topic_id: str = Form("impact_of_social_media"),
):
    if not gd_service.get_topic(topic_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid topic_id")
    require_ai()
    hist = _parse_and_validate_history(history)
    try:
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
    except Exception:
        logger.exception("GD respond failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Internal server error")

@router.post("/gd/evaluate")
async def evaluate_gd(history: str = Form(...), topic_id: str = Form(None)):
    if topic_id and not gd_service.get_topic(topic_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid topic_id")
    require_ai()
    hist = _parse_and_validate_history(history)
    results = await gd_service.evaluate_performance(hist, topic_id)
    return {"status": "success", "results": results}

@router.post("/gd/train")
async def run_training(
    topic_id: str = Query("impact_of_social_media"),
    turns: int = Query(5, ge=1, le=10),
    _user: dict = Depends(get_current_user),
):
    """
    Trigger a self-training loop between AI Agents (authenticated, bounded).
    """
    if not gd_service.get_topic(topic_id):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="Invalid topic_id")
    require_ai()
    try:
        log = await gd_service.run_self_training_cycle(topic_id, turns)
        return {"status": "success", "log": log}
    except Exception:
        logger.exception("GD training failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Training cycle failed")
