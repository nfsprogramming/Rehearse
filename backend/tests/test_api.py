import os
import tempfile

tmp = tempfile.mkdtemp()
os.environ.update(SQLITE_DB_PATH=f"{tmp}/t.db", VIDEO_STORAGE_DIR=f"{tmp}/v", MONGO_URI="mongodb://127.0.0.1:1/",
                  JWT_SECRET="test-only-secret", RATE_LIMIT_PER_MINUTE="10000", GOOGLE_API_KEY="",
                  INTERVIEWER_INVITE_CODE="test-invite-999")

from fastapi.testclient import TestClient
from app.main import app

c = TestClient(app)


def user(email, role="applicant", invite_code=""):
    body = {"email": email, "password": "Passw0rd!x", "role": role}
    if invite_code:
        body["invite_code"] = invite_code
    r = c.post("/auth/register", json=body)
    assert r.status_code == 201, r.text
    return {"Authorization": "Bearer " + r.json()["access_token"]}


A, B = user("a@test.com"), user("b@test.com")
ADMIN = user("boss@test.com", role="interviewer", invite_code="test-invite-999")


def test_login_required():
    for path in ("/interview/aptitude", "/interview/history", "/premium/gd/topics"):
        assert c.get(path).status_code == 401


def test_users_only_see_their_own_sessions():
    r = c.post("/interview/text", headers=A, data={"question": "q", "answer": "When the task was hard I created a plan."})
    assert r.status_code == 200
    assert len(c.get("/interview/history", headers=A).json()["sessions"]) == 1
    assert c.get("/interview/history", headers=B).json()["sessions"] == []


def test_aptitude_hides_answers():
    q = c.get("/interview/aptitude", headers=A).json()["questions"]
    assert q and all("answer" not in x and "explanation" not in x for x in q)
    assert c.post("/interview/aptitude/check", headers=A, data={"question_id": 999, "answer": "x"}).status_code == 404


def test_bad_media_is_rejected_and_not_saved():
    for path, name, kind in (("audio", "a.webm", "audio/webm"), ("video", "v.webm", "video/webm")):
        r = c.post(f"/interview/{path}", headers=B, files={"file": (name, b"junk", kind)})
        assert r.status_code == 422, r.text
    assert c.get("/interview/history", headers=B).json()["sessions"] == []


def test_ai_features_say_when_not_configured():
    r = c.post("/premium/gd/evaluate", headers=A, data={"history": "[]"})
    assert r.status_code == 503


def test_resume_matches_whole_words_and_dress_code_is_honest():
    r = c.post("/premium/resume", headers=A, files={"file": ("r.txt", b"javascript developer", "text/plain")})
    assert "java" not in r.json()["found_keywords"]
    r = c.post("/premium/dress_code", headers=A, files={"file": ("x.jpg", b"123", "image/jpeg")})
    assert r.status_code == 501


def test_old_data_is_outside_the_date_filter():
    from database.db_service import db, DB_PATH
    import sqlite3
    db.save_session("text", 50, {}, "", user_id="old@test.com")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("UPDATE sessions SET timestamp='2001-01-01 00:00:00' WHERE user_id='old@test.com'")
    H = user("old@test.com")
    assert c.get("/interview/analytics/summary?days=1", headers=H).json()["analytics"]["total_sessions"] == 0


def test_deleted_user_and_rate_limit():
    from database.db_service import DB_PATH
    import sqlite3
    H = user("gone@test.com")
    with sqlite3.connect(DB_PATH) as conn:
        conn.execute("DELETE FROM users WHERE email='gone@test.com'")
    assert c.get("/auth/me", headers=H).status_code == 401
    codes = [c.post("/auth/login", json={"email": "a@test.com", "password": "nope"}).status_code for _ in range(20)]
    assert 429 in codes and 500 not in codes


def test_keywords_are_found_as_whole_words():
    r = c.post("/premium/resume", headers=B, files={"file": ("r.txt", b"Python and SQL team lead", "text/plain")})
    assert {"python", "sql", "team"} <= set(r.json()["found_keywords"]), r.text
    from services.audio_analysis.nlp_service import NLPService
    out = NLPService().analyze_text("I led the team and achieved the goal")
    assert {"led", "achieved"} <= set(out["found_power_words"])


def test_resume_analyzer_breakdown_and_jd_match():
    sample = (
        "Jane Doe\njane@example.com | +1 555 234 5678 | https://linkedin.com/in/janedoe\n"
        "Summary\nBackend engineer building scalable APIs.\n"
        "Experience\n- Built Python and FastAPI microservices handling 50000 requests and reduced latency by 35%.\n"
        "- Led a team of 4 engineers to migrate PostgreSQL to AWS.\n"
        "Skills\nPython, SQL, Docker, FastAPI, AWS, Git\n"
        "Projects\n- Automated CI/CD deployment pipeline.\n"
        "Education\nB.Tech Computer Science\n"
    ).encode("utf-8")
    r = c.post(
        "/premium/resume",
        headers=A,
        files={"file": ("resume.txt", sample, "text/plain")},
        data={"target_role": "software_engineer", "job_description": "Looking for Python, FastAPI, Docker, Kubernetes, AWS"},
    )
    assert r.status_code == 200, r.text
    d = r.json()
    assert d["score"] >= 70, d
    assert d["sections"]["experience"] and d["sections"]["education"] and d["sections"]["skills"]
    assert d["contact"]["email"] and d["contact"]["phone"] and d["contact"]["linkedin"]
    assert d["metrics_found"] >= 2
    assert "kubernetes" in d["jd_match"]["missing_keywords"]
    assert "python" in d["jd_match"]["matched_keywords"]
    assert set(d["breakdown"].keys()) == {"contact", "sections", "skills", "impact", "writing"}


def test_admin_endpoints_require_interviewer_role():
    for path in ("/admin/overview", "/admin/candidates", "/admin/sessions", "/admin/topics"):
        assert c.get(path, headers=A).status_code == 403, path

    ov = c.get("/admin/overview", headers=ADMIN)
    assert ov.status_code == 200 and ov.json()["overview"]["total_interviewers"] >= 1
    cands = c.get("/admin/candidates", headers=ADMIN)
    assert cands.status_code == 200
    assert all("password_hash" not in u for u in cands.json()["candidates"])
    assert c.get("/admin/sessions", headers=ADMIN).status_code == 200
    assert len(c.get("/admin/topics", headers=ADMIN).json()["topics"]) > 0
