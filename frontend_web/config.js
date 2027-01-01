// Single source of truth for the backend API URL.
// - file:// or port 5500 (local static dev): http://127.0.0.1:8000
// - localhost / 127.0.0.1 on other ports (e.g. Docker Nginx :8080): same-origin ''
// - Deployed static frontend (e.g. Vercel): Render backend API
window.BACKEND_URL = window.BACKEND_URL || (
  location.protocol === 'file:' || location.port === '5500'
    ? 'http://127.0.0.1:8000'
    : (location.hostname === 'localhost' || location.hostname === '127.0.0.1'
        ? ''
        : 'https://nfs-ai-smart-interview-coach.onrender.com')
);
