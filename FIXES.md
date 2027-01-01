# Fixes applied

## Before you run it
- Set `JWT_SECRET` in `.env` (the server now refuses to start without it).
- Set `GOOGLE_API_KEY` for group discussion replies and scoring (503 without it).
- Docker: set `MONGO_INITDB_ROOT_PASSWORD`. Install `backend/requirements.txt` again, and `ffmpeg` if running outside Docker.
- Local run: `python -m textblob.download_corpora` once.
- Sessions saved before this change have no owner and are no longer shown.

## Fixed
C1–C9; H1–H4, H6–H9, H10–H14; G1, G3–G7; M1, M2, M4–M7, M10, M11.
H5: forwarded IP is trusted only with `TRUST_PROXY=true`. M3: `start_web.bat` now serves the pages on port 5500.
C8: the server returns 503 without a key; the unused fake-model code is still in `ai_engine`.
Scoring now uses only measured values (text/voice: communication; video: camera scores).

## Partly fixed or open
- G2: audio and video analysis run off the event loop; no job queue.
- M8: session index and Mongo unique email added; no migration tool.
- M9: request timeout added; not every button is disabled while waiting.
- Round progress is still kept in the browser, not on the server.
- Lip sync, password reset, interviewer dashboard, real dress-code analysis, mobile app and CI tests are not built.

## Not tested
MongoDB, Docker/Compose, a real Gemini key, successful speech-to-text, a real face on video, PDF/DOCX resumes, `start_web.bat` on Windows.

## Tests
`cd backend && python -m pytest tests`
