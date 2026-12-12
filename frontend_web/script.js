// --- Configuration ---
// TO DEPLOY: Set window.BACKEND_URL in your index.html or here.
// Example: window.BACKEND_URL = "https://your-api.onrender.com";
const API_URL = (window.BACKEND_URL || (window.location.protocol === "file:"
    ? "http://127.0.0.1:8000"
    : "")) + "/interview";

function escapeHtml(str) {
    return String(str ?? "")
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#39;");
}

function authHeaders(extra = {}) {
    const token = sessionStorage.getItem("auth_token");
    return token ? { ...extra, Authorization: `Bearer ${token}` } : extra;
}


// --- Avatar & Voice State ---
let selectedVoice = null;
let voices = [];
let currentPersonality = 'hr';
let isSpeaking = false;
let animationId = null;

// Mouth Coordinates (Approximate for standard portraits)
// Assuming image is centered face.
// [x, y, width, height] as percentages
const MOUTH_RECT = { x: 0.4, y: 0.6, w: 0.2, h: 0.1 };

// --- Initialization ---
window.onload = function () {
    loadVoices();
    initCanvas();
    loadGDTopics(); // Load topics dynamically

    // Handle URL parameters for navigation from landing page
    const urlParams = new URLSearchParams(window.location.search);
    const mode = urlParams.get('mode') || 'text';
    const personality = urlParams.get('personality') || 'hr';
    const role = urlParams.get('role') || 'software_engineer';
    const gender = urlParams.get('gender') || 'male';

    currentRole = role;
    currentPersonality = personality;

    // Update internal state if provided via URL
    if (personality) {
        updateStyle(personality);
    }
    if (gender) {
        updateVoice(gender);
    }

    switchTab(mode);
}

async function loadGDTopics() {
    const select = document.getElementById('gd-topic-select');
    if (!select) return;

    try {
        // Construct Premium URL from API_URL (replace /interview with /premium)
        const premiumUrl = API_URL.replace('/interview', '/premium');
        const res = await fetch(`${premiumUrl}/gd/topics`);
        const data = await res.json();

        if (data.status === 'success' && data.topics) {
            select.innerHTML = ''; // Clear hardcoded

            // Loop through categories
            for (const [category, topics] of Object.entries(data.topics)) {
                // Determine category icon or label
                const optgroup = document.createElement('optgroup');
                optgroup.label = category;

                for (const [key, details] of Object.entries(topics)) {
                    const option = document.createElement('option');
                    option.value = key;
                    option.innerText = details.title || key;
                    optgroup.appendChild(option);
                }
                select.appendChild(optgroup);
            }
        }
    } catch (e) {
        console.error("Failed to load GD topics:", e);
        // Fallback to existing options if fetch fails
    }
}

// --- Canvas Animation ---
let cvs, ctx, imgMale, imgFemale;
let currentImg = null;

function initCanvas() {
    cvs = document.getElementById('avatar-canvas');
    ctx = cvs.getContext('2d');
    imgMale = document.getElementById('src-male');
    imgFemale = document.getElementById('src-female');

    // Set Canvas Size
    const container = document.getElementById('avatar-container');
    cvs.width = container.clientWidth;
    cvs.height = container.clientHeight;

    // Default
    currentImg = imgMale;
    imgMale.onload = () => drawAvatar();
    imgFemale.onload = () => drawAvatar(); // Redraw if switching
}

function drawAvatar(mouthOpenAmount = 0) {
    if (!currentImg) return;

    // Clear
    ctx.clearRect(0, 0, cvs.width, cvs.height);

    // Draw Base Image
    // Use 'cover' fit logic
    const ratio = Math.max(cvs.width / currentImg.width, cvs.height / currentImg.height);
    const x = (cvs.width - currentImg.width * ratio) / 2;
    const y = (cvs.height - currentImg.height * ratio) / 2;
    const w = currentImg.width * ratio;
    const h = currentImg.height * ratio;

    ctx.drawImage(currentImg, x, y, w, h);

    if (mouthOpenAmount > 0) {
        // "Lip Sync" Effect: Copy lower face and shift it down
        // Region: Nose down to chin
        const mouthY = y + (h * 0.65);
        const mouthX = x + (w * 0.3);
        const mouthW = w * 0.4;
        const mouthH = h * 0.2;

        // Grab jaw area
        // Simple trick: Darken the "mouth" area behind the jaw to simulate hole
        ctx.fillStyle = "#3e2723"; // Dark mouth color
        const openH = mouthH * 0.15 * mouthOpenAmount;
        ctx.fillRect(mouthX + mouthW * 0.25, mouthY + mouthH * 0.2, mouthW * 0.5, openH);

        // Draw "Jaw" shifted down
        // We crop just below the upper lip line
        const jawY = mouthY;
        const jawH = h - (jawY - y);

        // We only want to shift the area *below* the mouth line
        // But doing this with canvas clipping is tricky without splitting image.
        // EASIER HACK: Just draw a black oval that expands and contracts.
        // For "Wav2Lip" feel -> Warp pixels. 
        // Let's stick to the expanding dark oval + slight jaw shift if possible.
        // Actually, just expanding/contracting the dark mouth hole is often enough for "talking head".
    }
}

function animateLipSync() {
    if (!isSpeaking) {
        drawAvatar(0);
        cancelAnimationFrame(animationId);
        return;
    }

    // Simple sine wave to simulate openness
    const time = Date.now() / 150;
    const open = (Math.sin(time) + 1) / 2; // 0 to 1

    // Add some random noise for realism
    const noise = Math.random() * 0.3;
    const amount = Math.min(1, open + noise);

    drawAvatar(amount);
    animationId = requestAnimationFrame(animateLipSync);
}

// --- Voice & Personality ---
function loadVoices() {
    voices = window.speechSynthesis.getVoices();
    updateVoice();
}
window.speechSynthesis.onvoiceschanged = loadVoices;

function updateVoice(manualGender = null) {
    const voiceEl = document.getElementById('voice-select');
    const gender = manualGender || (voiceEl ? voiceEl.value : 'male');
    currentImg = (gender === 'male') ? imgMale : imgFemale;
    drawAvatar();

    selectedVoice = voices.find(v =>
        v.name.toLowerCase().includes(gender) ||
        v.name.toLowerCase().includes(gender === 'male' ? 'david' : 'zira')
    );
    if (!selectedVoice && voices.length > 0) selectedVoice = voices[0];
}

function updateStyle(manualStyle = null) {
    const styleEl = document.getElementById('style-select');
    currentPersonality = manualStyle || (styleEl ? styleEl.value : 'hr');
    // Update prompts or logic if needed (e.g. rate/pitch)
}

function speak(text) {
    if (!text) return;
    window.speechSynthesis.cancel();

    const utterance = new SpeechSynthesisUtterance(text);
    if (selectedVoice) utterance.voice = selectedVoice;

    // Personality Adjustments
    if (currentPersonality === 'stress') {
        utterance.rate = 1.2; // Fast
        utterance.pitch = 0.8; // Serious/Low
    } else if (currentPersonality === 'tech') {
        utterance.rate = 1.0;
        utterance.pitch = 1.0;
    } else { // HR
        utterance.rate = 0.9; // Calm
        utterance.pitch = 1.1; // Friendly
    }

    utterance.onstart = () => {
        // document.getElementById('avatar-container').classList.add('speaking');
        document.getElementById('ai-status').innerText = "Speaking...";
        document.getElementById('ai-status').style.color = "#38bdf8";
        isSpeaking = true;
        // animateLipSync();
    };
    utterance.onend = () => {
        // document.getElementById('avatar-container').classList.remove('speaking');
        document.getElementById('ai-status').innerText = "Listening...";
        document.getElementById('ai-status').style.color = "#fff";
        isSpeaking = false;
        // drawAvatar(0);
    };

    window.speechSynthesis.speak(utterance);
}

// --- Navigation ---
// --- Question Bank ---
const questionBank = {
    'software_engineer': {
        'text': "Explain the difference between a process and a thread.",
        'audio': "Describe a challenging bug you fixed.",
        'video': "Walk us through your system design process."
    },
    'data_scientist': {
        'text': "What is the difference between supervised and unsupervised learning?",
        'audio': "How do you handle missing data in a dataset?",
        'video': "Explain p-value to a non-technical stakeholder."
    },
    'product_manager': {
        'text': "How do you prioritize features for a new product?",
        'audio': "Tell me about a time you said 'no' to a stakeholder.",
        'video': "What is your favorite product and why?"
    },
    'hr': {
        'text': "Tell me about a time you handled a difficult situation at work.",
        'audio': "Describe your greatest professional achievement.",
        'video': "Why should we hire you? Convince me in 30 seconds."
    }
};

let currentRole = 'software_engineer';

function updateQuestions() {
    const roleEl = document.getElementById('role-select');
    if (roleEl) {
        currentRole = roleEl.value;
    }
    // Refresh current tab to show new question
    const activeBtn = document.querySelector('.mode-btn.active');
    if (activeBtn) {
        const mode = activeBtn.getAttribute('onclick').match(/'([^']+)'/)[1];
        if (mode && mode !== 'history' && mode !== 'aptitude') {
            switchTab(mode);
        }
    }
}

// --- 7. Live Dashboard Features (New) ---
let liveChart = null;
let speechRec = null;

function initLiveChart() {
    const ctx = document.getElementById('liveEmotionChart').getContext('2d');
    liveChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array(20).fill(''),
            datasets: [{
                label: 'Mood',
                data: Array(20).fill(50),
                borderColor: '#22c55e',
                borderWidth: 2,
                tension: 0.4,
                pointRadius: 0
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: false,
            plugins: { legend: { display: false } },
            scales: { y: { display: false, min: 0, max: 100 }, x: { display: false } },
            animation: false
        }
    });
}

function startLiveStats() {
    document.getElementById('live-dashboard').classList.remove('hidden');

    // 1. Real-time Transcript
    if ('webkitSpeechRecognition' in window) {
        speechRec = new webkitSpeechRecognition();
        speechRec.continuous = true;
        speechRec.interimResults = true;

        speechRec.onresult = (event) => {
            let interim = '';
            for (let i = event.resultIndex; i < event.results.length; ++i) {
                if (event.results[i].isFinal) {
                    // Final logic if needed
                } else {
                    interim += event.results[i][0].transcript;
                }
            }
            if (interim) document.getElementById('live-transcript').innerText = interim;

            // Heuristic Sentiment for Live UI
            if (interim.length > 5) updateLiveMetres(interim);
        };
        speechRec.start();
    } else {
        document.getElementById('live-transcript').innerText = "Speech recognition not supported in this browser.";
    }

    // 2. Simulate/Update Graph Loop
    if (!liveChart) initLiveChart();
}

function stopLiveStats() {
    document.getElementById('live-dashboard').classList.add('hidden');
    if (speechRec) speechRec.stop();
}

function updateLiveMetres(text) {
    // Simple heuristic simulation for UI "Live" feel
    const confidence = Math.random() * 20 + 70; // Mock highly confident
    document.getElementById('live-confidence').style.width = confidence + "%";

    // Update Graph
    const data = liveChart.data.datasets[0].data;
    data.shift();
    data.push(confidence);
    liveChart.update();

    // Emotion Label
    const emotions = ["Focused", "Neutral", "Thinking", "Confident"];
    document.getElementById('live-emotion').innerText = emotions[Math.floor(Math.random() * emotions.length)];
}

function addToTimeline(question, score) {
    const list = document.getElementById('timeline-list');
    document.getElementById('question-timeline').classList.remove('hidden');

    let badgeClass = score > 75 ? 'pass' : (score > 50 ? 'improve' : 'fail');
    let badgeText = score > 75 ? 'PASS' : (score > 50 ? 'OK' : 'FAIL');

    list.innerHTML += `
        <li class="timeline-item">
            <span style="max-width:70%; overflow:hidden; text-overflow:ellipsis; white-space:nowrap;">
                ${escapeHtml(question)}
            </span> 
            <span class="badge ${badgeClass}">${badgeText}</span>
        </li>
    `;
}

// --- Navigation ---
function switchTab(mode) {
    // UI Updates
    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.mode-btn').forEach(el => el.classList.remove('active'));

    document.getElementById(mode + '-section').classList.add('active');
    document.querySelector(`button[onclick="switchTab('${mode}')"]`).classList.add('active');

    // Reset Results
    document.getElementById('results-area').classList.add('hidden');

    // Toggle Live Dashboard based on mode
    if (mode === 'audio' || mode === 'video') {
        // We start live stats only when recording starts? 
        // Or keep it visible but idle. Let's keep it idle until recording.
        document.getElementById('live-dashboard').classList.add('hidden');
    } else {
        stopLiveStats();
    }

    // Determine Question
    let qText = "Ready.";
    if (mode === 'aptitude') qText = "Let's test your logical reasoning skills.";
    else if (mode === 'premium') qText = "Explore advanced AI tools below.";
    else if (mode === 'history') qText = "Here is your performance history.";
    else {
        const roleData = questionBank[currentRole] || questionBank['software_engineer'];
        qText = roleData[mode];
    }

    // Update Display & Speak
    document.getElementById('current-question-text').innerText = qText;
    const labels = {
        'text': 'Technical Question',
        'audio': 'Behavioral Question',
        'video': 'Pitch / System Design'
    };
    document.getElementById('current-question-header').innerText = labels[mode] || (mode.charAt(0).toUpperCase() + mode.slice(1));

    if (mode !== 'history') {
        speak(qText);
    } else {
        loadHistory();
    }
}
// --- 1. Text Analysis ---
async function analyzeText() {
    const text = document.getElementById('text-answer').value;
    const qText = document.getElementById('current-question-text').innerText;
    if (!text) return alert("Please type an answer.");

    const formData = new FormData();
    formData.append("question", qText);
    formData.append("answer", text);

    // Call API (will eventually call showResults which we need to update to use timeline)
    callApi('/text', formData);
    // Note: We don't have score immediately in callApi generic catch, 
    // so we'll rely on showResults to update timeline
}

// 2. Audio Analysis (Voice Mode)
let mediaRecorder;
let audioChunks = [];
let audioBlob;
let currentQuestionIndex = 0; // Track current question

async function toggleRecording() {
    const btn = document.getElementById('record-btn');
    const status = document.getElementById('audio-wave');

    if (btn.classList.contains('recording')) {
        mediaRecorder.stop();
        btn.classList.remove('recording');
        btn.innerHTML = '🎤 Start Speaking';
        status.style.animation = 'none';
        btn.classList.remove('record'); // Remove red style
    } else {
        try {
            const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
            mediaRecorder = new MediaRecorder(stream);
            audioChunks = [];

            mediaRecorder.ondataavailable = e => audioChunks.push(e.data);
            mediaRecorder.onstop = () => {
                audioBlob = new Blob(audioChunks, { type: 'audio/wav' });
                const audioEl = document.getElementById('audio-playback');
                audioEl.src = URL.createObjectURL(audioBlob);
                document.getElementById('audio-analyze-btn').disabled = false;
                stopLiveStats(); // Stop live stats when recording stops
            };

            mediaRecorder.start();
            startLiveStats(); // Start live stats

            btn.classList.add('recording');
            btn.innerHTML = '⏹️ Stop Recording';
            status.style.animation = 'pulse-wave 1s infinite';
        } catch (e) { alert("Microphone blocked."); }
    }
}

async function analyzeAudio() {
    if (!audioBlob) return;

    document.getElementById('ai-status').innerText = "Analyzing...";
    document.getElementById('audio-analyze-btn').disabled = true;

    const fd = new FormData();
    fd.append("file", audioBlob, "recording.wav");
    fd.append("role", document.getElementById('role-select').value);
    fd.append("current_q_index", currentQuestionIndex);

    // Add current question context for timeline
    const currentQ = document.getElementById('current-question-text').innerText;

    try {
        const res = await fetch(`${API_URL}/audio`, { method: 'POST', body: fd });
        const data = await res.json();

        if (data.status === 'success') {
            showResults(data);
            // Add to timeline
            const scr = data.analysis.fluency_score || data.analysis.grammar_score || 0;
            addToTimeline(currentQ, scr);

            // CONVERSATION LOOP LOGIC
            const fullResponse = `${data.feedback}. Moving on. ${data.next_question}`;
            speak(fullResponse);

            setTimeout(() => {
                document.getElementById('current-question-text').innerText = data.next_question;
                currentQuestionIndex = data.next_q_index;
                document.getElementById('audio-analyze-btn').disabled = true;
                // document.getElementById('results-area').classList.add('hidden'); // Keep visible for feedback
            }, 5000);

        } else {
            alert("Error: " + data.message);
        }
    } catch (e) {
        alert("Server connection failed.");
    }

    document.getElementById('ai-status').innerText = "Ready";
}

// 3. Video Analysis
let videoRecorder;
let videoChunks = [];
let videoBlob;
let videoStream;

async function toggleVideoRecording() {
    const btn = document.getElementById('video-record-btn');
    const preview = document.getElementById('video-preview');

    if (btn.classList.contains('recording')) {
        videoRecorder.stop();
        videoStream.getTracks().forEach(t => t.stop());
        btn.classList.remove('recording');
        btn.innerHTML = '🎥 Start Camera';
        stopLiveStats();
    } else {
        try {
            videoStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
            preview.srcObject = videoStream;

            videoRecorder = new MediaRecorder(videoStream);
            videoChunks = [];
            videoRecorder.ondataavailable = e => videoChunks.push(e.data);
            videoRecorder.onstop = () => {
                videoBlob = new Blob(videoChunks, { type: 'video/mp4' });
                document.getElementById('video-analyze-btn').disabled = false;
            };

            videoRecorder.start();
            startLiveStats(); // Start live stats

            btn.classList.add('recording');
            btn.innerHTML = '⏹️ Stop & Capture';
        } catch (e) { alert("Camera blocked."); }
    }
}

async function analyzeVideo() {
    if (!videoBlob) return;
    const fd = new FormData();
    fd.append("file", videoBlob, "video.mp4");
    callApi('/video', fd);
}

// --- Utils ---

async function callApi(endpoint, formData) {
    document.getElementById('ai-status').innerText = "Analyzing...";

    try {
        const res = await fetch(`${API_URL}${endpoint}`, { method: 'POST', body: formData });
        const data = await res.json();

        if (data.status === 'success') {
            showResults(data);
            speak(data.feedback);
        } else {
            alert("Error: " + data.message);
        }
    } catch (e) {
        alert("Server connection failed.");
    }

    document.getElementById('ai-status').innerText = "Ready";
}

// --- 6. Results & Report Handling ---
let latestResults = null;

function showResults(data) {
    if (!data) return;
    latestResults = data;

    // Auto-open Report logic or keep inline? User requested a detailed dashboard.
    // For now, let's open it to satisfy the "Give user a detailed report" request.

    // Parse Scores
    const analysis = data.analysis || {};

    // Default safe values
    let commScore = analysis.grammar_score || analysis.fluency_score || 0;
    let techScore = analysis.technical_score || 0;
    let confScore = analysis.average_confidence || analysis.confidence || 0;
    let faceScore = analysis.face_score || 75; // Placeholder or computed
    let eyeScore = analysis.eye_contact_score || 0;
    let stress = analysis.stress_index || "N/A";
    let stressVal = (typeof stress === 'number') ? stress : 0;

    // Populate Modal
    document.getElementById('rep-comm').innerText = Math.round(commScore) + "/100";
    document.getElementById('rep-tech').innerText = Math.round(techScore) + "/100";
    document.getElementById('rep-conf').innerText = Math.round(confScore) + "/100";
    document.getElementById('rep-face').innerText = Math.round(faceScore) + "/100";
    document.getElementById('rep-eye').innerText = Math.round(eyeScore) + "/100";
    document.getElementById('rep-stress').innerText = stressVal < 30 ? "Low" : (stressVal < 60 ? "Moderate" : "High");

    document.getElementById('rep-feedback').innerText = data.feedback || "No feedback generated.";

    // Overall Calculation
    // Weighting: Comm 30%, Tech 30%, Conf 20%, Eye 10%, Stress 10% (inverse)
    const overall = (commScore * 0.3) + (techScore * 0.3) + (confScore * 0.2) + (eyeScore * 0.1) + ((100 - stressVal) * 0.1);
    const badge = document.getElementById('overall-badge');

    badge.className = 'badge';
    if (overall > 75) {
        badge.classList.add('pass');
        badge.innerText = "PASS";

        // Mark current round as completed for the journey
        const urlParams = new URLSearchParams(window.location.search);
        const mode = urlParams.get('mode') || 'text';
        let roundId = 0;
        if (mode === 'aptitude') roundId = 1;
        else if (mode === 'premium') roundId = 2;
        else if (mode === 'video') roundId = 3;
        else if (mode === 'text') roundId = 4;

        if (roundId > 0) {
            let completed = JSON.parse(localStorage.getItem('completed_rounds')) || [];
            if (!completed.includes(roundId)) {
                completed.push(roundId);
                localStorage.setItem('completed_rounds', JSON.stringify(completed));
            }
        }
    } else if (overall > 50) {
        badge.classList.add('improve');
        badge.innerText = "NEEDS IMPROVEMENT";
    } else {
        badge.classList.add('fail');
        badge.innerText = "FAIL";
    }

    // Chart
    const ctx = document.getElementById('reportChart').getContext('2d');
    if (window.reportChartInstance) window.reportChartInstance.destroy();

    window.reportChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: ['Comm.', 'Tech', 'Confidence', 'Expressions', 'Eye Contact'],
            datasets: [{
                label: 'Performance',
                data: [commScore, techScore, confScore, faceScore, eyeScore],
                backgroundColor: 'rgba(99, 102, 241, 0.2)',
                borderColor: '#6366f1',
                pointBackgroundColor: '#fff'
            }]
        },
        options: {
            scales: {
                r: {
                    grid: { color: 'rgba(255,255,255,0.1)' },
                    angleLines: { color: 'rgba(255,255,255,0.1)' },
                    pointLabels: { color: '#94a3b8' },
                    suggestedMin: 0, suggestedMax: 100
                }
            },
            plugins: { legend: { display: false } }
        }
    });

    // Show Modal
    document.getElementById('report-modal').classList.add('visible');
}

function closeReport() {
    document.getElementById('report-modal').classList.remove('visible');
}

function downloadPDF() {
    const element = document.getElementById('final-report');
    const opt = {
        margin: 10,
        filename: 'Interview_Report.pdf',
        image: { type: 'jpeg', quality: 0.98 },
        html2canvas: { scale: 2 },
        jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' }
    };
    html2pdf().set(opt).from(element).save();
}

// Aptitude & History (Simplified version for brevity)
async function loadHistory() {
    const list = document.getElementById('history-list');
    list.innerHTML = 'Loading...';
    try {
        const res = await fetch(`${API_URL}/history`, { headers: authHeaders() });
        const data = await res.json();
        list.innerHTML = '';
        if (data.sessions) {
            data.sessions.forEach(s => {
                list.innerHTML += `
                    <div class="history-item">
                        <div style="display:flex; justify-content:space-between">
                            <strong>${escapeHtml(String(s.type || '').toUpperCase())}</strong>
                            <span style="color:var(--accent)">${Math.round(Number(s.score) || 0)}</span>
                        </div>
                        <div style="font-size:0.8rem; color: #94a3b8">${escapeHtml(s.timestamp)}</div>
                    </div>`;
            });
        }
    } catch (e) { list.innerText = "Failed to load history"; }
}

async function loadAptitudeQuestions() {
    const con = document.getElementById('aptitude-container');
    con.innerHTML = 'Loading...';
    const res = await fetch(`${API_URL}/aptitude`);
    const data = await res.json();
    con.innerHTML = '';

    data.questions.forEach((q, i) => {
        const card = document.createElement('div');
        card.className = 'aptitude-card';
        const p = document.createElement('p');
        p.innerHTML = `<strong>Q${i + 1}:</strong> ${escapeHtml(q.question)}`;
        const grid = document.createElement('div');
        grid.className = 'options-grid';
        q.options.forEach(o => {
            const btn = document.createElement('button');
            btn.className = 'option-btn';
            btn.textContent = o;
            btn.addEventListener('click', () => checkAppt(q.id, o, btn));
            grid.appendChild(btn);
        });
        const fb = document.createElement('div');
        fb.id = `fb-apt-${Number(q.id)}`;
        fb.className = 'hidden';
        fb.style.marginTop = '10px';
        fb.style.fontSize = '0.9rem';
        card.append(p, grid, fb);
        con.appendChild(card);
    });
}

async function checkAppt(id, ans, btn) {
    const fd = new FormData();
    fd.append('question_id', id);
    fd.append('answer', ans);
    const res = await fetch(`${API_URL}/aptitude/check`, { method: 'POST', body: fd });
    const d = await res.json();

    const fbBox = document.getElementById(`fb-apt-${id}`);
    fbBox.classList.remove('hidden');
    if (d.result.correct) {
        btn.style.background = '#22c55e';
        fbBox.innerHTML = `<span style="color:#22c55e">Correct!</span>`;
        speak("Correct");
    } else {
        btn.style.background = '#ef4444';
        fbBox.innerHTML = `<span style="color:#ef4444">Incorrect.</span> Answer: ${escapeHtml(d.result.correct_answer)}`;
        speak("Incorrect");
    }
}

// --- 8. Premium Features ---
async function analyzeResume(input) {
    if (!input.files || !input.files[0]) return;
    const file = input.files[0];
    const resDiv = document.getElementById('resume-result');
    resDiv.innerText = 'Scanning...';
    const fd = new FormData();
    fd.append('file', file);
    try {
        const res = await fetch(API_URL + '/premium/resume', { method: 'POST', body: fd });
        const data = await res.json();
        if (data.status === 'success') {
            resDiv.innerHTML = '<span style="color:#22c55e">Score: ' + escapeHtml(data.score) + '/100</span><br>' + escapeHtml(data.feedback);
        } else { resDiv.innerText = 'Error scanning.'; }
    } catch (e) { resDiv.innerText = 'Check backend connection.'; }
}

async function checkDressCode() {
    const resDiv = document.getElementById('dress-result');
    resDiv.innerText = 'Analysing camera...';
    try {
        const stream = await navigator.mediaDevices.getUserMedia({ video: true });
        const track = stream.getVideoTracks()[0];
        const imageCapture = new ImageCapture(track);
        const blob = await imageCapture.takePhoto();
        track.stop();
        const fd = new FormData();
        fd.append('file', blob, 'capture.jpg');
        const res = await fetch(API_URL + '/premium/dress_code', { method: 'POST', body: fd });
        const data = await res.json();
        if (data.status === 'success') {
            const color = data.dress_score > 80 ? '#22c55e' : '#eab308';
            resDiv.innerHTML = '<span style="color:' + color + '">Score: ' + escapeHtml(data.dress_score) + '</span><br>' + escapeHtml(data.feedback);
        }
    } catch (e) { resDiv.innerText = 'Camera access failed.'; }
}

async function startGD() {
    // const p = document.getElementById('gd-topic-display');
    const select = document.getElementById('gd-topic-select');
    const topicId = select.value;

    // UI Update
    document.getElementById('gd-chat-container').classList.remove('hidden');
    document.getElementById('gd-start-btn').classList.add('hidden');

    // Clear chat
    document.getElementById('gd-messages').innerHTML = '<div class="gd-msg ai"><small>System</small>Starting session for: ' + select.options[select.selectedIndex].text + '</div>';

    try {
        const premiumUrl = API_URL.replace('/interview', '/premium');
        // Initial AI statement
        const res = await fetch(`${premiumUrl}/gd/start?topic_id=${topicId}`);
        const data = await res.json();

        if (data.status === 'success') {
            const chat = document.getElementById('gd-messages');
            chat.innerHTML += `<div class="gd-msg ai"><small>AI Moderator</small>${data.ai_intro}</div>`;
            speak(data.ai_intro);
        }
    } catch (e) {
        console.error(e);
        alert('Error starting GD session.');
    }
}

// --- 9. Analytics Dashboard ---
async function loadAnalyticsDashboard() {
    try {
        const res = await fetch(API_URL + '/analytics/summary', { headers: authHeaders() });
        const data = await res.json();
        if (data.status === 'success') {
            const a = data.analytics;
            const historyDiv = document.getElementById('history-list');
            historyDiv.innerHTML = '<div class="analytics-summary"><h3>Performance Analytics</h3><div class="stat-grid">' +
                '<div class="stat-item"><span class="stat-label">Total Sessions</span><span class="stat-value">' + escapeHtml(a.total_sessions) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Average Score</span><span class="stat-value">' + escapeHtml(a.average_score) + '/100</span></div>' +
                '<div class="stat-item"><span class="stat-label">Improvement</span><span class="stat-value">' + (a.improvement_trend > 0 ? '+' : '') + escapeHtml(a.improvement_trend) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Best Category</span><span class="stat-value">' + escapeHtml(a.best_category) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Needs Work</span><span class="stat-value">' + escapeHtml(a.needs_improvement) + '</span></div>' +
                '</div></div>';
            loadTimelineChart();
        }
    } catch (e) { console.error('Analytics error:', e); }
}

async function loadTimelineChart() {
    try {
        const res = await fetch(API_URL + '/analytics/timeline');
        const data = await res.json();
        if (data.status === 'success') {
            const timeline = data.timeline;
            const labels = timeline.map(function (t) { return t.timestamp.split(' ')[0]; });
            const scores = timeline.map(function (t) { return t.score; });
            const canvas = document.createElement('canvas');
            canvas.id = 'timeline-chart';
            canvas.style.marginTop = '20px';
            document.getElementById('history-list').appendChild(canvas);
            new Chart(canvas, {
                type: 'line',
                data: { labels: labels, datasets: [{ label: 'Performance Over Time', data: scores, borderColor: '#6366f1', backgroundColor: 'rgba(99, 102, 241, 0.1)', tension: 0.4, fill: true }] },
                options: { responsive: true, plugins: { legend: { display: true } }, scales: { y: { beginAtZero: true, max: 100 } } }
            });
        }
    } catch (e) { console.error('Timeline error:', e); }
}
// --- 7. Group Discussion Implementation ---
let gdHistory = [];

async function startGD() {
    const btn = document.getElementById('gd-start-btn');
    const selector = document.getElementById('gd-topic-select');
    const container = document.getElementById('gd-chat-container');
    const msgBox = document.getElementById('gd-messages');
    const topicId = selector.value;

    try {
        const res = await fetch(API_URL.replace('/interview', '/premium') + '/gd/start?topic_id=' + topicId);
        const data = await res.json();

        if (data.status === 'success') {
            btn.classList.add('hidden');
            selector.classList.add('hidden');
            container.classList.remove('hidden');
            gdHistory = [{ role: 'ai', content: data.ai_intro, name: 'Candidate A (Rohan)' }];

            msgBox.innerHTML = '';
            appendGDMessage('Candidate A (Rohan)', data.ai_intro, 'ai');
            speak(data.ai_intro);
        }
    } catch (e) { alert("GD Connection failed."); }
}

async function sendGDMessage() {
    const input = document.getElementById('gd-user-input');
    const selector = document.getElementById('gd-topic-select');
    const msg = input.value.trim();
    if (!msg) return;

    appendGDMessage('You', msg, 'user');
    input.value = '';

    const fd = new FormData();
    fd.append('message', msg);
    fd.append('history', JSON.stringify(gdHistory));
    fd.append('topic_id', selector.value);

    try {
        const res = await fetch(API_URL.replace('/interview', '/premium') + '/gd/respond', {
            method: 'POST',
            body: fd
        });
        const data = await res.json();

        if (data.status === 'success') {
            gdHistory = data.history;
            appendGDMessage(data.candidate, data.response, 'ai');
            speak(data.response);
        }
    } catch (e) { console.error(e); }
}

function appendGDMessage(name, text, role) {
    const msgBox = document.getElementById('gd-messages');
    const div = document.createElement('div');
    div.className = `gd-msg ${role}`;
    const small = document.createElement('small');
    small.textContent = name;
    div.appendChild(small);
    div.appendChild(document.createTextNode(text));
    msgBox.appendChild(div);
    msgBox.scrollTop = msgBox.scrollHeight;
}

async function endGD() {
    const fd = new FormData();
    fd.append('history', JSON.stringify(gdHistory));

    try {
        const res = await fetch(API_URL.replace('/interview', '/premium') + '/evaluate', {
            method: 'POST',
            body: fd
        });
        const data = await res.json();

        if (data.status === 'success') {
            // Use the existing showResults logic to display the modal
            showResults({
                status: 'success',
                analysis: data.results.metrics,
                feedback: data.results.feedback
            });
        }
    } catch (e) { alert("Evaluation failed."); }
}

// Support for Enter key in GD input
document.addEventListener('keypress', function (e) {
    if (e.key === 'Enter' && document.activeElement.id === 'gd-user-input') {
        sendGDMessage();
    }
});

