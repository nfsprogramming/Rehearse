from fastapi import APIRouter, Depends, UploadFile, File, Form, HTTPException, Query, status
from typing import Optional
import logging
import os
import sys
import tempfile

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from starlette.concurrency import run_in_threadpool
from app.security import get_current_user, validate_upload

logger = logging.getLogger("api.interview")

MAX_AUDIO_BYTES = 25 * 1024 * 1024
MAX_VIDEO_BYTES = 50 * 1024 * 1024

from services.audio_analysis.nlp_service import NLPService
from services.audio_analysis.speech_service import SpeechService
from services.face_analysis.face_service import FaceService
from app.services.feedback_service import FeedbackService
from app.services.aptitude_service import AptitudeService
from database import db_service

router = APIRouter(dependencies=[Depends(get_current_user)])

nlp_service = NLPService()
speech_service = SpeechService()
face_service = FaceService()
feedback_service = FeedbackService()
aptitude_service = AptitudeService()


@router.post("/text")
async def analyze_text(question: str = Form(..., max_length=1000), answer: str = Form(..., min_length=1, max_length=10000),
                       role: str = Form("hr"), user: dict = Depends(get_current_user)):
    """
    Endpoint for text-based interview analysis.
    """
    results = nlp_service.analyze_text(answer, role)
    
    # Use specific feedback from NLP service if available, otherwise simplified generation
    feedback_text = results.get("feedback")
    if not feedback_text:
        # Fallback to generic feedback based on scores
        feedback_text = feedback_service.generate_feedback({"confidence": results.get("grammar_score", 0)}) 
    
    # Save Session
    db_service.save_session("text", results.get("grammar_score", 0), results, feedback_text, user_id=user["sub"])

    return {
        "status": "success", 
        "analysis": results, 
        "feedback": feedback_text
    }

# --- Question Bank (Backend Source of Truth) ---
QUESTION_BANK = {
    # --- Tech Roles ---
    'software_engineer': [
        "Explain the difference between a process and a thread.",
        "Describe a challenging bug you fixed.",
        "Walk us through your system design process.",
        "How do you handle technical disagreements with teammates?",
        "What is the most interesting project you've worked on?"
    ],
    'data_scientist': [
        "What is the difference between supervised and unsupervised learning?",
        "How do you handle missing data in a dataset?",
        "Explain p-value to a non-technical stakeholder.",
        "Describe a time you derived a key insight from data.",
        "What is your favorite machine learning algorithm and why?"
    ],
    'ai_ml': [
        "Explain the bias-variance tradeoff.",
        "How do you prevent overfitting in deep learning models?",
        "What is the difference between Batch Gradient Descent and Stochastic Gradient Descent?",
        "Explain the architecture of a Transformer model.",
        "How do you evaluate an NLP model's performance?"
    ],

    # --- Business Roles ---
    'product_manager': [
        "How do you prioritize features for a new product?",
        "Tell me about a time you said 'no' to a stakeholder.",
        "What is your favorite product and why?",
        "How do you define product success?",
        "Describe a product launch you managed."
    ],
    'accounting': [
        "What are the three main financial statements?",
        "Explain the difference between accrual and cash accounting.",
        "How do you handle a discrepancy in the books?",
        "What is EBITDA and why is it important?",
        "Describe a time you improved a financial process."
    ],
    'sales': [
        "Sell me this pen.",
        "How do you handle a client objection?",
        "Describe your sales cycle process.",
        "Tell me about a deal you closed against the odds.",
        "How do you prospect for new leads?"
    ],
    'banking': [
        "Walk me through a DCF valuation.",
        "What factors affect the bond market?",
        "Explain how the central bank influences the economy.",
        "What is a derivative?",
        "How do you assess the creditworthiness of a company?"
    ],

    # --- Companies ---
    'amazon': [
        "Tell me about a time you demonstrated Customer Obsession.",
        "Describe a situation where you had to Dive Deep.",
        "Tell me about a time you Disagreed and Committed.",
        "How do you Deliver Results under tight deadlines?",
        "Give an example of when you showed Ownership."
    ],
    'google': [
        "What is your favorite Google product and how would you improve it?",
        "Describe a time you navigated ambiguity.",
        "How many golf balls fit in a school bus? (Estimation)",
        "Tell me about a time you helped a colleague growing.",
        "How do you handle constructive feedback?"
    ],
    'tcs': [
        "Why do you want to join TCS?",
        "Explain your final year project in detail.",
        "Are you willing to relocate?",
        "What do you know about TCS services?",
        "Describe your technical strengths."
    ],
    'accenture': [
        "Why Accenture?",
        "Describe a time you solved a complex problem structurally.",
        "How do you stay updated with technology trends?",
        "Tell me about a time you worked in a diverse team.",
        "Explain a complex idea to a 5-year-old."
    ],
    
    # --- General ---
    'hr': [
        "Tell me about a time you handled a difficult situation at work.",
        "Describe your greatest professional achievement.",
        "Why should we hire you? Convince me in 30 seconds.",
        "Where do you see yourself in 5 years?",
        "What is your biggest weakness?"
    ]
}

@router.post("/audio")
async def analyze_audio(
    file: UploadFile = File(...), 
    role: str = Form("hr"),
    current_q_index: int = Form(0, ge=0),
    user: dict = Depends(get_current_user)
):
    """
    Endpoint for audio interview analysis with conversation loop.
    """
    content = await validate_upload(
        file,
        allowed_extensions={".wav", ".mp3", ".ogg", ".webm", ".m4a"},
        max_bytes=MAX_AUDIO_BYTES,
        allowed_mime_prefixes=("audio/", "video/webm"),
    )
    tmp_path = None
    try:
        suffix = os.path.splitext(os.path.basename(file.filename or "audio.wav"))[1].lower() or ".wav"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        # Analyze Audio (STT + Fillers)
        speech_results = await run_in_threadpool(speech_service.analyze_audio_file, tmp_path)

        # Analyze Content (NLP)
        transcript = speech_results.get("transcript", "")
        nlp_results = {}
        if transcript and transcript not in ["(Unintelligible)", "(API Error)", "Error reading audio file"]:
            nlp_results = nlp_service.analyze_text(transcript, role)

        # Determine Next Question
        questions = QUESTION_BANK.get(role, QUESTION_BANK['hr'])
        next_index = (current_q_index + 1) % len(questions)
        next_question = questions[next_index]

        # Merge Results
        results = {**speech_results, **nlp_results}
        
        # Merge Feedback
        feedback_parts = []
        if speech_results.get("feedback"):
             feedback_parts.append(speech_results["feedback"])
        if nlp_results.get("feedback"):
             feedback_parts.append(nlp_results["feedback"]) # NLP service returns string, not list, based on previous code view

        combined_feedback = " ".join(feedback_parts)
        if not combined_feedback: 
             combined_feedback = feedback_service.generate_feedback({"confidence": speech_results.get("fluency_score", 0)})

        # Save Session
        db_service.save_session("audio", speech_results.get("fluency_score", 0), results, combined_feedback, user_id=user["sub"])

        return {
            "status": "success", 
            "transcript": transcript,
            "analysis": results,
            "feedback": combined_feedback,
            "next_question": next_question,
            "next_q_index": next_index
        }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        logger.exception("Audio analysis failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Audio analysis failed")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

@router.post("/video")
async def analyze_video(file: UploadFile = File(...), user: dict = Depends(get_current_user)):
    """
    Endpoint for video interview analysis.
    Saves video to storage and logs path to database.
    """
    content = await validate_upload(
        file,
        allowed_extensions={".mp4", ".webm", ".mov"},
        max_bytes=MAX_VIDEO_BYTES,
        allowed_mime_prefixes=("video/",),
    )
    tmp_path = None
    try:
        # Import video storage service
        from database.video_storage import video_storage
        
        suffix = os.path.splitext(os.path.basename(file.filename or "video.mp4"))[1].lower() or ".mp4"
        with tempfile.NamedTemporaryFile(delete=False, suffix=suffix) as tmp:
            tmp.write(content)
            tmp_path = tmp.name
        
        # Save video to permanent storage (properly closed)
        results = await run_in_threadpool(face_service.analyze_video_file, tmp_path)
        with open(tmp_path, 'rb') as vf:
            video_path = video_storage.save_video(vf, extension=suffix)
        if not video_path:
            raise RuntimeError('Could not store the video')
        
        feedback = results.get("feedback", "Good visual presence.")
        if not feedback:
            feedback = feedback_service.generate_feedback({"confidence": results.get("average_confidence", 0)})

        # Save Session with video path
        db_service.save_session("video", results.get("average_confidence", 0), results, feedback, video_path=video_path, user_id=user["sub"])

        return {
            "status": "success", 
            "analysis": results,
            "feedback": feedback,
            }
    except HTTPException:
        raise
    except ValueError as e:
        raise HTTPException(status_code=422, detail=str(e))
    except RuntimeError as e:
        raise HTTPException(status_code=503, detail=str(e))
    except Exception:
        logger.exception("Video analysis failed")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Video analysis failed")
    finally:
        if tmp_path and os.path.exists(tmp_path):
            os.remove(tmp_path)

@router.get("/aptitude")
async def get_aptitude_questions(
    count: int = Query(10, ge=1, le=50),
    category: str = Query("all"),
):
    """
    Get randomized aptitude questions filtered by optional category and count.
    """
    allowed = {"all", "quantitative", "logical", "verbal", "data_interpretation"}
    cat = category.strip().lower()
    if cat not in allowed:
        raise HTTPException(status_code=400, detail="Invalid aptitude category")
    questions = aptitude_service.get_questions(count=count, category=cat)
    return {"status": "success", "questions": questions, "meta": aptitude_service.get_meta()}


@router.get("/aptitude/meta")
async def get_aptitude_meta():
    """Return total aptitude question count and counts by category."""
    return {"status": "success", "meta": aptitude_service.get_meta()}

@router.post("/aptitude/check")
async def check_aptitude_answer(question_id: int = Form(...), answer: str = Form(...)):
    """
    Check the answer for a specific aptitude question.
    """
    result = aptitude_service.check_answer(question_id, answer)
    if result:
        return {"status": "success", "result": result}
    raise HTTPException(status_code=404, detail="Question not found")

@router.get("/history")
async def get_history(user: dict = Depends(get_current_user)):
    """
    Get recent interview sessions.
    """
    try:
        sessions = db_service.get_recent_sessions(user["sub"])
        return {"status": "success", "sessions": sessions}
    except Exception:
        logger.exception("Failed to fetch history")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch history")

@router.get("/analytics/summary")
async def get_analytics_summary(
    days: int = Query(30, ge=1, le=365),
    user: dict = Depends(get_current_user),
):
    """
    Get performance analytics summary.
    """
    try:
        from database.analytics_service import analytics_service
        summary = analytics_service.get_performance_summary(user["sub"], days)
        return {"status": "success", "analytics": summary}
    except Exception:
        logger.exception("Failed to fetch analytics summary")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch analytics summary")

@router.get("/analytics/metrics")
async def get_detailed_metrics(
    session_type: str = None,
    user: dict = Depends(get_current_user),
):
    """
    Get detailed metrics breakdown.
    """
    try:
        from database.analytics_service import analytics_service
        metrics = analytics_service.get_detailed_metrics(user["sub"], session_type)
        return {"status": "success", "metrics": metrics}
    except Exception:
        logger.exception("Failed to fetch detailed metrics")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch metrics")

@router.get("/analytics/timeline")
async def get_timeline(user: dict = Depends(get_current_user)):
    """
    Get timeline data for performance charts.
    """
    try:
        from database.analytics_service import analytics_service
        timeline = analytics_service.get_timeline_data(user["sub"])
        return {"status": "success", "timeline": timeline}
    except Exception:
        logger.exception("Failed to fetch timeline")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch timeline")

@router.get("/analytics/insights")
async def get_insights(user: dict = Depends(get_current_user)):
    """
    Get strengths and weaknesses analysis.
    """
    try:
        from database.analytics_service import analytics_service
        insights = analytics_service.get_strengths_and_weaknesses(user["sub"])
        return {"status": "success", "insights": insights}
    except Exception:
        logger.exception("Failed to fetch insights")
        raise HTTPException(status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, detail="Failed to fetch insights")
