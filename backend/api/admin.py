import json
import os
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.security import get_current_user
from database.db_service import db


def require_interviewer(user: dict = Depends(get_current_user)) -> dict:
    if user.get("role") != "interviewer":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Interviewer access required",
        )
    return user


router = APIRouter(dependencies=[Depends(require_interviewer)])

_KNOWLEDGE_PATH = os.path.join(os.path.dirname(__file__), "..", "data", "golden_knowledge.json")


def _load_topics() -> list[dict]:
    try:
        with open(_KNOWLEDGE_PATH, "r", encoding="utf-8") as f:
            raw = json.load(f).get("topics", {})
    except Exception:
        return []
    out = []
    for category, items in raw.items():
        if not isinstance(items, dict):
            continue
        for topic_id, info in items.items():
            if not isinstance(info, dict):
                continue
            pros = info.get("golden_pros", []) or []
            cons = info.get("golden_cons", []) or []
            out.append({
                "id": topic_id,
                "category": category,
                "title": info.get("title", topic_id),
                "background": info.get("background", ""),
                "golden_pros": pros,
                "golden_cons": cons,
                "conclusion_logic": info.get("conclusion_logic", ""),
                "pros_count": len(pros),
                "cons_count": len(cons),
            })
    return out


def _sanitize_session(s: dict) -> dict:
    return {
        "id": s.get("id") or s.get("_id"),
        "timestamp": s.get("timestamp"),
        "type": s.get("type"),
        "score": s.get("score"),
        "metrics": s.get("metrics") or {},
        "feedback": s.get("feedback") or "",
        "has_video": bool(s.get("video_path")),
        "user_id": s.get("user_id"),
    }


@router.get("/overview")
async def get_overview():
    users = db.list_users()
    sessions = db.get_all_sessions(limit=500)
    topics = _load_topics()

    applicants = [u for u in users if u.get("role") == "applicant"]
    interviewers = [u for u in users if u.get("role") == "interviewer"]
    scores = [float(s.get("score") or 0) for s in sessions]
    avg_score = round(sum(scores) / len(scores), 1) if scores else 0

    by_type: dict[str, list[float]] = {}
    for s in sessions:
        t = s.get("type") or "unknown"
        by_type.setdefault(t, []).append(float(s.get("score") or 0))

    mode_stats = {
        k: {"count": len(v), "avg_score": round(sum(v) / len(v), 1)}
        for k, v in by_type.items()
    }

    return {
        "status": "success",
        "overview": {
            "total_users": len(users),
            "total_applicants": len(applicants),
            "total_interviewers": len(interviewers),
            "total_sessions": len(sessions),
            "average_score": avg_score,
            "mode_stats": mode_stats,
            "gd_topic_count": len(topics),
            "db_mode": db.mode,
            "ai_configured": bool(os.getenv("GOOGLE_API_KEY", "").strip()),
        },
        "recent_sessions": [_sanitize_session(s) for s in sessions[:8]],
    }


@router.get("/candidates")
async def get_candidates():
    users = db.list_users()
    sessions = db.get_all_sessions(limit=1000)

    by_user: dict[str, list[dict]] = {}
    for s in sessions:
        uid = (s.get("user_id") or "").lower()
        if uid:
            by_user.setdefault(uid, []).append(s)

    candidates = []
    for u in users:
        email = u["email"].lower()
        us = by_user.get(email, [])
        scores = [float(s.get("score") or 0) for s in us]
        candidates.append({
            "email": u["email"],
            "role": u["role"],
            "created_at": u.get("created_at", ""),
            "session_count": len(us),
            "average_score": round(sum(scores) / len(scores), 1) if scores else None,
            "best_score": round(max(scores), 1) if scores else None,
            "last_session_at": us[0].get("timestamp") if us else None,
        })

    return {"status": "success", "candidates": candidates}


@router.get("/sessions")
async def get_sessions(
    user_email: Optional[str] = Query(None),
    session_type: Optional[str] = Query(None),
    limit: int = Query(50, ge=1, le=200),
):
    uid = user_email.strip().lower() if user_email else None
    stype = session_type.strip().lower() if session_type else None
    sessions = db.get_all_sessions(user_id=uid, session_type=stype, limit=limit)
    return {"status": "success", "sessions": [_sanitize_session(s) for s in sessions]}


@router.get("/topics")
async def get_topics():
    return {"status": "success", "topics": _load_topics()}
