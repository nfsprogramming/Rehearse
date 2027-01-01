// --- Configuration ---
// TO DEPLOY: Set window.BACKEND_URL in your index.html or here.
// Example: window.BACKEND_URL = "https://your-api.onrender.com";
const API_BASE = window.BACKEND_URL || (location.protocol === 'file:' || location.port === '5500' ? 'http://127.0.0.1:8000' : '');
const API_URL = API_BASE + '/interview';
const PREMIUM_URL = API_BASE + '/premium';
if (!sessionStorage.getItem('auth_token')) location.replace('login_selection.html');

async function apiFetch(url, options = {}) {
    const res = await fetch(url, { ...options, headers: authHeaders(options.headers || {}), signal: AbortSignal.timeout(120000) });
    if (res.status === 401) { sessionStorage.clear(); location.replace('login_selection.html'); }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(typeof data.detail === 'string' ? data.detail : `Request failed (${res.status})`);
    return data;
}

function fail(err) {
    const statusEl = document.getElementById('ai-status');
    if (statusEl) statusEl.innerText = 'Ready';
    const msg = err?.message || 'Could not reach the server';
    if (window.showAppToast) window.showAppToast(msg, 'error');
}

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
const themeSelects = {};

function initThemeSelect(selectEl) {
    if (!selectEl) return null;
    if (themeSelects[selectEl.id]) return themeSelects[selectEl.id];

    selectEl.classList.add('ts-native-hidden');
    const wrap = document.createElement('div');
    wrap.className = 'ts-select';

    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'ts-trigger';
    trigger.setAttribute('aria-haspopup', 'listbox');
    trigger.setAttribute('aria-expanded', 'false');

    const label = document.createElement('span');
    label.className = 'ts-label';
    const chevron = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    chevron.setAttribute('viewBox', '0 0 24 24');
    chevron.setAttribute('fill', 'none');
    chevron.setAttribute('stroke', 'currentColor');
    chevron.setAttribute('stroke-width', '2');
    chevron.setAttribute('stroke-linecap', 'round');
    chevron.setAttribute('stroke-linejoin', 'round');
    chevron.classList.add('ts-chevron');
    const path = document.createElementNS('http://www.w3.org/2000/svg', 'path');
    path.setAttribute('d', 'm6 9 6 6 6-6');
    chevron.appendChild(path);
    trigger.append(label, chevron);

    const popover = document.createElement('div');
    popover.className = 'ts-popover';

    const searchWrap = document.createElement('div');
    searchWrap.className = 'ts-search-wrap';
    const searchInput = document.createElement('input');
    searchInput.type = 'text';
    searchInput.className = 'ts-search';
    searchInput.placeholder = 'Search options...';
    searchWrap.appendChild(searchInput);

    const list = document.createElement('ul');
    list.className = 'ts-list';
    list.setAttribute('role', 'listbox');

    popover.append(searchWrap, list);
    wrap.append(trigger, popover);
    selectEl.after(wrap);

    let highlightedIndex = -1;

    const getVisibleOptions = () => [...list.querySelectorAll('.ts-option')];

    const syncLabel = () => {
        const opt = selectEl.options[selectEl.selectedIndex];
        label.textContent = opt ? opt.textContent : 'Select an option';
    };

    const renderList = (query = '') => {
        const q = query.trim().toLowerCase();
        list.innerHTML = '';
        const options = [...selectEl.options];
        searchWrap.style.display = options.length > 8 ? 'block' : 'none';

        const filtered = options.filter(o => !q || o.textContent.toLowerCase().includes(q));
        if (!filtered.length) {
            const empty = document.createElement('li');
            empty.className = 'ts-empty';
            empty.textContent = 'No matching options';
            list.appendChild(empty);
            highlightedIndex = -1;
            return;
        }

        filtered.forEach(opt => {
            const li = document.createElement('li');
            li.className = 'ts-option' + (opt.value === selectEl.value ? ' selected' : '');
            li.setAttribute('role', 'option');
            li.setAttribute('aria-selected', opt.value === selectEl.value ? 'true' : 'false');
            li.dataset.value = opt.value;
            li.textContent = opt.textContent;
            li.addEventListener('click', () => {
                selectEl.value = opt.value;
                selectEl.dispatchEvent(new Event('change', { bubbles: true }));
                syncLabel();
                close();
                trigger.focus();
            });
            list.appendChild(li);
        });
        highlightedIndex = filtered.findIndex(o => o.value === selectEl.value);
        updateHighlight();
    };

    const updateHighlight = () => {
        const items = getVisibleOptions();
        items.forEach((el, idx) => el.classList.toggle('highlighted', idx === highlightedIndex));
        if (highlightedIndex >= 0 && items[highlightedIndex]) {
            items[highlightedIndex].scrollIntoView({ block: 'nearest' });
        }
    };

    const open = () => {
        Object.values(themeSelects).forEach(api => { if (api.wrap !== wrap) api.close(); });
        searchInput.value = '';
        renderList('');
        wrap.classList.add('open');
        trigger.setAttribute('aria-expanded', 'true');
        if (selectEl.options.length > 8) {
            setTimeout(() => searchInput.focus(), 10);
        }
    };

    const close = () => {
        wrap.classList.remove('open');
        trigger.setAttribute('aria-expanded', 'false');
    };

    trigger.addEventListener('click', () => {
        if (wrap.classList.contains('open')) close();
        else open();
    });

    const handleKey = (e) => {
        const items = getVisibleOptions();
        if (e.key === 'Escape') {
            close();
            trigger.focus();
            return;
        }
        if (e.key === 'ArrowDown') {
            e.preventDefault();
            if (!wrap.classList.contains('open')) { open(); return; }
            highlightedIndex = items.length ? (highlightedIndex + 1) % items.length : -1;
            updateHighlight();
        } else if (e.key === 'ArrowUp') {
            e.preventDefault();
            if (!wrap.classList.contains('open')) { open(); return; }
            highlightedIndex = items.length ? (highlightedIndex - 1 + items.length) % items.length : -1;
            updateHighlight();
        } else if (e.key === 'Enter' && wrap.classList.contains('open')) {
            e.preventDefault();
            if (highlightedIndex >= 0 && items[highlightedIndex]) items[highlightedIndex].click();
        }
    };

    trigger.addEventListener('keydown', handleKey);
    searchInput.addEventListener('keydown', handleKey);
    searchInput.addEventListener('input', () => renderList(searchInput.value));
    selectEl.addEventListener('change', syncLabel);

    document.addEventListener('click', (e) => {
        if (!wrap.contains(e.target)) close();
    });

    syncLabel();
    const api = { wrap, open, close, refresh: () => { syncLabel(); if (wrap.classList.contains('open')) renderList(searchInput.value); } };
    themeSelects[selectEl.id] = api;
    return api;
}

window.onload = function () {
    loadVoices();
    initCanvas();
    initThemeSelect(document.getElementById('gd-topic-select'));
    initThemeSelect(document.getElementById('resume-role-select'));
    initThemeSelect(document.getElementById('apt-category-select'));
    initThemeSelect(document.getElementById('apt-count-select'));
    initResumeUpload();
    loadGDTopics();

    const urlParams = new URLSearchParams(window.location.search);
    const rawMode = urlParams.get('mode') || 'text';
    const mode = rawMode === 'premium' ? 'gd' : rawMode;
    const personality = urlParams.get('personality') || 'hr';
    const role = urlParams.get('role') || 'software_engineer';
    const gender = urlParams.get('gender') || 'male';

    if (urlParams.get('practice') === '1') {
        document.body.dataset.practice = '1';
    }

    currentRole = role;
    currentPersonality = personality;

    if (personality) updateStyle(personality);
    if (gender) updateVoice(gender);

    switchTab(mode);
}

async function loadGDTopics() {
    const select = document.getElementById('gd-topic-select');
    if (!select) return;
    try {
        const data = await apiFetch(PREMIUM_URL + '/gd/topics');
        select.innerHTML = '';
        for (const [key, topic] of Object.entries(data.topics)) {
            select.add(new Option(topic.title || key, key));
        }
        themeSelects['gd-topic-select']?.refresh();
    } catch (e) { console.error(e); }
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
        new RegExp('\\b' + gender + '\\b', 'i').test(v.name) ||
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
        document.getElementById('ai-status').innerText = "Speaking...";
        document.getElementById('ai-status').style.color = "#FFB061";
        isSpeaking = true;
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
    if (!window.Chart) return;
    liveChart = new Chart(ctx, {
        type: 'line',
        data: {
            labels: Array(20).fill(''),
            datasets: [{
                label: 'Mood',
                data: Array(20).fill(50),
                borderColor: '#FFB061',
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

function updateLiveMetres() {
    // Confidence and emotion are not measured live, so nothing is invented here.
    ['live-confidence', 'live-emotion'].forEach(id => { const el = document.getElementById(id); if (el) el.innerText = 'After analysis'; });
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
const VIEW_META = {
    aptitude: {
        pill: 'Round 1 of 4',
        title: 'Aptitude Round',
        subtitle: 'Answer logic, quantitative, verbal, and data interpretation questions. Score at least 67% to unlock Group Talk.',
        nav: 'nav-journey'
    },
    gd: {
        pill: 'Round 2 of 4',
        title: 'Group Talk',
        subtitle: 'Pick a topic to start a discussion room or watch a sample exchange first.',
        nav: 'nav-journey'
    },
    video: {
        pill: 'Round 3 of 4',
        title: 'Technical Round',
        subtitle: 'Record your answer on camera for eye contact, posture, and confidence analysis.',
        nav: 'nav-journey'
    },
    text: {
        pill: 'Round 4 of 4',
        title: 'HR & Culture',
        subtitle: 'Write a structured STAR answer and receive instant coaching feedback.',
        nav: 'nav-journey'
    },
    audio: {
        pill: 'Practice',
        title: 'Voice Interview',
        subtitle: 'Record a spoken response to check fluency and filler words.',
        nav: 'nav-journey'
    },
    resume: {
        pill: 'Tool',
        title: 'Resume Analyser',
        subtitle: 'Check structure, contact info, categorized skills, measurable metrics, and role or job-description match.',
        nav: 'nav-resume'
    },
    history: {
        pill: 'Reports',
        title: 'Performance & History',
        subtitle: 'Review past interview sessions, score trends, and a sample report.',
        nav: 'nav-history'
    }
};

// --- Strict Sequential Round Gating ---
const ROUND_BY_MODE = { aptitude: 1, gd: 2, video: 3, text: 4 };
const MODE_BY_ROUND = {
    1: { mode: 'aptitude', label: 'Aptitude', href: 'app.html?mode=aptitude' },
    2: { mode: 'gd', label: 'Group Talk', href: 'app.html?mode=gd' },
    3: { mode: 'video', label: 'Technical', href: 'app.html?mode=video' },
    4: { mode: 'text', label: 'HR & Culture', href: 'app.html?mode=text&personality=hr' }
};

function getCompletedRounds() {
    try {
        const raw = JSON.parse(localStorage.getItem('completed_rounds') || '[]');
        return Array.isArray(raw) ? raw.filter(n => [1, 2, 3, 4].includes(n)) : [];
    } catch { return []; }
}

function isRoundUnlocked(roundId) {
    if (!roundId || roundId === 1) return true;
    const done = getCompletedRounds();
    for (let i = 1; i < roundId; i++) {
        if (!done.includes(i)) return false;
    }
    return true;
}

function getNextOpenRound() {
    const done = getCompletedRounds();
    return [1, 2, 3, 4].find(i => !done.includes(i)) || null;
}

function showInlineNotice(id, msg, type = 'error') {
    const el = document.getElementById(id);
    if (!el) return;
    el.className = `inline-notice ${type}`;
    el.textContent = msg;
    el.classList.remove('hidden');
}

function hideInlineNotice(id) {
    document.getElementById(id)?.classList.add('hidden');
}

function refreshNextFooters() {
    const done = getCompletedRounds();
    const states = [
        [1, 'apt-next-btn', 'apt-next-note', 'Round 1 passed. Group Talk is open.', 'Score at least 67% on the Aptitude test to unlock Group Talk.'],
        [2, 'gd-next-btn', 'gd-next-note', 'Round 2 passed. Technical is open.', 'Pass End & Analyze (over 75) to unlock Technical.'],
        [3, 'video-next-btn', 'video-next-note', 'Round 3 passed. HR & Culture is open.', 'Pass camera analysis (over 75) to unlock HR & Culture.'],
        [4, 'text-next-btn', 'text-next-note', 'Round 4 passed. Journey complete!', 'Pass your STAR answer (over 75) to complete the journey.']
    ];
    states.forEach(([id, btnId, noteId, passMsg, lockMsg]) => {
        const passed = done.includes(id);
        const btn = document.getElementById(btnId);
        const note = document.getElementById(noteId);
        if (btn) btn.disabled = !passed;
        if (note) note.textContent = passed ? passMsg : lockMsg;
    });
}

function switchTab(mode) {
    if (mode === 'premium') mode = 'gd';
    if (!document.getElementById(mode + '-section')) mode = 'text';

    document.body.dataset.view = mode;
    window.speechSynthesis?.cancel();

    const meta = VIEW_META[mode] || VIEW_META.text;
    const pillEl = document.getElementById('round-pill');
    const titleEl = document.getElementById('round-title');
    const subEl = document.getElementById('round-subtitle');
    if (pillEl) pillEl.textContent = meta.pill;
    if (titleEl) titleEl.textContent = meta.title;
    if (subEl) subEl.textContent = meta.subtitle;

    document.querySelectorAll('.rail a').forEach(a => a.classList.remove('on'));
    document.getElementById(meta.nav)?.classList.add('on');

    const lockCard = document.getElementById('round-locked-card');
    const roundId = ROUND_BY_MODE[mode] || 0;
    const isDemoGD = mode === 'gd' && new URLSearchParams(window.location.search).get('demo') === 'gd';

    if (roundId > 1 && !isRoundUnlocked(roundId) && !isDemoGD) {
        const nextOpen = getNextOpenRound() || 1;
        const req = MODE_BY_ROUND[roundId - 1];
        const openInfo = MODE_BY_ROUND[nextOpen];
        document.body.dataset.locked = '1';
        if (lockCard) {
            lockCard.innerHTML =
                `<h2>Round ${roundId} is locked</h2>` +
                `<p>Pass <strong>Round ${roundId - 1} (${escapeHtml(req.label)})</strong> first to unlock ${escapeHtml(meta.title)}.</p>` +
                `<div class="round-locked-actions">` +
                `<button type="button" class="action-btn" onclick="location.href='${openInfo.href}'">Go to ${escapeHtml(openInfo.label)}</button>` +
                `<button type="button" class="action-btn secondary" onclick="location.href='index.html'">Back to Journey</button>` +
                `</div>`;
            lockCard.classList.remove('hidden');
        }
        return;
    }

    document.body.dataset.locked = '0';
    lockCard?.classList.add('hidden');

    document.querySelectorAll('.tab-content').forEach(el => el.classList.remove('active'));
    document.querySelectorAll('.mode-btn').forEach(el => el.classList.remove('active'));
    document.getElementById(mode + '-section').classList.add('active');
    document.querySelector(`button[onclick="switchTab('${mode}')"]`)?.classList.add('active');

    // If demo preview opened while Round 2 is still locked, disable live room controls
    const gdStartBtn = document.getElementById('gd-start-btn');
    if (gdStartBtn && mode === 'gd') {
        const unlocked = isRoundUnlocked(2);
        gdStartBtn.disabled = !unlocked;
        gdStartBtn.title = unlocked ? '' : 'Pass Round 1 (Aptitude) to start a live Group Talk room';
    }

    refreshNextFooters();

    document.getElementById('results-area').classList.add('hidden');
    if (mode === 'audio' || mode === 'video') {
        document.getElementById('live-dashboard').classList.add('hidden');
    } else {
        stopLiveStats();
    }

    if (mode === 'history') {
        loadHistory().then(() => loadAnalyticsDashboard());
        return;
    }

    if (mode === 'text' || mode === 'audio' || mode === 'video') {
        const roleData = questionBank[currentRole] || questionBank['software_engineer'];
        const qText = roleData[mode];
        document.getElementById('current-question-text').innerText = qText;
        const labels = {
            'text': 'HR & Behavioural Question',
            'audio': 'Behavioral Question',
            'video': 'Technical Question'
        };
        document.getElementById('current-question-header').innerText = labels[mode] || 'Current Question';
        // No auto-speak on load (prevents Chrome Live Caption popups); user can click "Hear the question"
    }
}
// --- 1. Text Analysis ---
async function analyzeText() {
    if (!isRoundUnlocked(4)) return switchTab('text');
    const answerEl = document.getElementById('text-answer');
    const text = answerEl.value.trim();
    const qText = document.getElementById('current-question-text').innerText;
    if (!text) {
        if (window.showAppToast) window.showAppToast('Please type your answer before sending.', 'error');
        answerEl.focus();
        return;
    }

    const formData = new FormData();
    formData.append("question", qText);
    formData.append("answer", text);
    formData.append('role', currentRole);
    callApi('/text', formData);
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
                audioBlob = new Blob(audioChunks, { type: mediaRecorder.mimeType || 'audio/webm' });
                const audioEl = document.getElementById('audio-playback');
                audioEl.src = URL.createObjectURL(audioBlob);
                document.getElementById('audio-analyze-btn').disabled = false;
                stopLiveStats(); // Stop live stats when recording stops
            };

            mediaRecorder.start();
            startLiveStats(); // Start live stats

            btn.classList.add('recording');
            btn.innerHTML = 'Stop Recording';
            status.style.animation = 'pulse-wave 1s infinite';
            hideInlineNotice('audio-status');
        } catch (e) {
            showInlineNotice('audio-status', mediaErrorMessage(e, 'Microphone'), 'error');
        }
    }
}

async function analyzeAudio() {
    const btn = document.getElementById('audio-analyze-btn');
    const fd = new FormData();
    fd.append('file', audioBlob, 'recording.' + (audioBlob.type.includes('ogg') ? 'ogg' : audioBlob.type.includes('mp4') ? 'm4a' : 'webm'));
    fd.append('role', currentRole);
    fd.append('current_q_index', window.qIndex || 0);
    btn.disabled = true;
    document.getElementById('ai-status').innerText = 'Analyzing...';
    try {
        const data = await apiFetch(API_URL + '/audio', { method: 'POST', body: fd });
        window.qIndex = data.next_q_index;
        document.getElementById('current-question-text').innerText = data.next_question;
        showResults(data);
    } catch (e) { fail(e); } finally { btn.disabled = false; }
}

// 3. Video Analysis
let videoRecorder;
let videoChunks = [];
let videoBlob;
let videoStream;

function mediaErrorMessage(err, deviceLabel) {
    const name = err?.name || '';
    if (!navigator.mediaDevices || !navigator.mediaDevices.getUserMedia) {
        return `${deviceLabel} API is unavailable in this browser context. Use Chrome/Edge on http://127.0.0.1 or https://.`;
    }
    if (name === 'NotAllowedError' || name === 'PermissionDeniedError') {
        return `${deviceLabel} permission is blocked. Click the site settings icon beside the address bar, set ${deviceLabel} to Allow, then reload and try again.`;
    }
    if (name === 'NotFoundError' || name === 'DevicesNotFoundError') {
        return `No ${deviceLabel.toLowerCase()} was detected on this device. Connect one and try again.`;
    }
    if (name === 'NotReadableError' || name === 'TrackStartError') {
        return `${deviceLabel} is already in use by another app or tab. Close it and try again.`;
    }
    return `Could not start ${deviceLabel.toLowerCase()}: ${err?.message || 'Unknown error'}.`;
}

async function toggleVideoRecording() {
    if (!isRoundUnlocked(3)) return switchTab('video');
    const btn = document.getElementById('video-record-btn');
    const preview = document.getElementById('video-preview');

    if (btn.classList.contains('recording')) {
        videoRecorder.stop();
        videoStream?.getTracks().forEach(t => t.stop());
        btn.classList.remove('recording');
        btn.innerHTML = 'Start Camera';
        stopLiveStats();
        showInlineNotice('video-status', 'Recording captured. Click "Analyze Recording" to score it.', 'info');
    } else {
        hideInlineNotice('video-status');
        try {
            if (!navigator.mediaDevices?.getUserMedia) throw new Error('Media devices unavailable');
            try {
                videoStream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
            } catch (err) {
                // Retry video-only if microphone is missing or blocked
                if (err?.name === 'NotFoundError' || err?.name === 'NotAllowedError') {
                    videoStream = await navigator.mediaDevices.getUserMedia({ video: true });
                    showInlineNotice('video-status', 'Recording video without microphone audio (video analysis only needs your camera).', 'info');
                } else {
                    throw err;
                }
            }
            preview.srcObject = videoStream;

            const mimeType = MediaRecorder.isTypeSupported('video/webm;codecs=vp8') ? 'video/webm;codecs=vp8' : 'video/webm';
            videoRecorder = new MediaRecorder(videoStream, { mimeType });
            videoChunks = [];
            videoRecorder.ondataavailable = e => { if (e.data && e.data.size > 0) videoChunks.push(e.data); };
            videoRecorder.onstop = () => {
                videoBlob = new Blob(videoChunks, { type: 'video/webm' });
                document.getElementById('video-analyze-btn').disabled = videoBlob.size === 0;
            };

            videoRecorder.start();
            startLiveStats();

            btn.classList.add('recording');
            btn.innerHTML = 'Stop & Capture';
        } catch (e) {
            showInlineNotice('video-status', mediaErrorMessage(e, 'Camera'), 'error');
        }
    }
}

async function analyzeVideo() {
    if (!isRoundUnlocked(3)) return switchTab('video');
    if (!videoBlob) return;
    const fd = new FormData();
    fd.append("file", videoBlob, "video.webm");
    callApi('/video', fd);
}

// --- Utils ---

async function callApi(endpoint, formData) {
    if (window.busy) return;
    window.busy = true;
    document.getElementById('ai-status').innerText = 'Analyzing...';
    try {
        const data = await apiFetch(API_URL + endpoint, { method: 'POST', body: formData });
        showResults(data);
    } catch (e) { fail(e); } finally { window.busy = false; }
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
    let faceScore = analysis.face_score || 0;
    let eyeScore = analysis.eye_contact_score || 0;
    let stress = analysis.stress_index || "N/A";
    let stressVal = (typeof stress === 'number') ? stress : 0;

    // Populate Modal
    document.getElementById('rep-comm').innerText = Math.round(commScore) + "/100";
    document.getElementById('rep-tech').innerText = Math.round(techScore) + "/100";
    document.getElementById('rep-conf').innerText = Math.round(confScore) + "/100";
    document.getElementById('rep-face').innerText = faceScore ? Math.round(faceScore) + "/100" : "Not measured";
    document.getElementById('rep-eye').innerText = Math.round(eyeScore) + "/100";
    document.getElementById('rep-stress').innerText = stressVal < 30 ? "Low" : (stressVal < 60 ? "Moderate" : "High");

    document.getElementById('rep-feedback').innerText = data.feedback || "No feedback generated.";

    // Overall Calculation
    // Weighting: Comm 30%, Tech 30%, Conf 20%, Eye 10%, Stress 10% (inverse)
    // Only measured scores count: communication for text and voice, camera scores for video.
    const measured = commScore ? [commScore] : [confScore, eyeScore].filter(v => v > 0);
    const overall = measured.length ? measured.reduce((x, y) => x + y, 0) / measured.length : 0;
    const badge = document.getElementById('overall-badge');

    badge.className = 'badge';
    const nextBtn = document.getElementById('report-next-btn');
    if (nextBtn) nextBtn.classList.add('hidden');

    if (overall > 75) {
        badge.classList.add('pass');
        badge.innerText = "PASS";

        const active = document.querySelector('.tab-content.active');
        const mode = active ? active.id.replace('-section', '') : 'text';
        let roundId = 0;
        let nextTarget = null;
        if (mode === 'aptitude') { roundId = 1; nextTarget = ['Continue to Group Talk →', 'app.html?mode=gd']; }
        else if (mode === 'gd' || mode === 'premium') { roundId = 2; nextTarget = ['Continue to Technical →', 'app.html?mode=video']; }
        else if (mode === 'video') { roundId = 3; nextTarget = ['Continue to HR & Culture →', 'app.html?mode=text&personality=hr']; }
        else if (mode === 'text') { roundId = 4; nextTarget = ['Back to Journey →', 'index.html']; }

        if (roundId > 0) {
            completeRound(roundId);
            if (nextBtn && nextTarget) {
                nextBtn.textContent = nextTarget[0];
                nextBtn.onclick = () => location.href = nextTarget[1];
                nextBtn.classList.remove('hidden');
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

    if (window.Chart) window.reportChartInstance = new Chart(ctx, {
        type: 'radar',
        data: {
            labels: ['Comm.', 'Tech', 'Confidence', 'Expressions', 'Eye Contact'],
            datasets: [{
                label: 'Performance',
                data: [commScore, techScore, confScore, faceScore, eyeScore],
                backgroundColor: 'rgba(255, 176, 97, 0.22)',
                borderColor: '#FFB061',
                borderWidth: 2,
                pointBackgroundColor: '#FFB061',
                pointRadius: 3
            }]
        },
        options: {
            scales: {
                r: {
                    grid: { color: '#26333F' },
                    angleLines: { color: '#26333F' },
                    pointLabels: { color: '#9AA7B2', font: { size: 12 } },
                    ticks: { color: '#9AA7B2', backdropColor: 'transparent', stepSize: 20 },
                    suggestedMin: 0, suggestedMax: 100
                }
            },
            plugins: { legend: { display: false } }
        }
    });

    // Show Modal
    document.getElementById('report-modal').classList.remove('hidden');
    document.getElementById('report-modal').classList.add('visible');
    document.getElementById('ai-status').innerText = 'Ready';
}

function closeReport() {
    document.getElementById('report-modal').classList.remove('visible');
    document.getElementById('report-modal').classList.add('hidden');
}

async function downloadPDF() {
    const parseNum = (txt) => {
        const m = String(txt || '').match(/(\d+)/);
        return m ? Math.min(100, Number(m[1])) : null;
    };
    const scores = [
        ['Communication', document.getElementById('rep-comm').innerText],
        ['Technical', document.getElementById('rep-tech').innerText],
        ['Confidence', document.getElementById('rep-conf').innerText],
        ['Expressions', document.getElementById('rep-face').innerText],
        ['Eye Contact', document.getElementById('rep-eye').innerText],
        ['Stress Index', document.getElementById('rep-stress').innerText]
    ];
    const badgeText = (document.getElementById('overall-badge').innerText || 'REPORT').trim();
    const feedback = document.getElementById('rep-feedback').innerText || 'No feedback recorded.';
    const roundLabel = document.getElementById('round-title')?.textContent || 'Interview Session';
    const badgeStyle = badgeText === 'PASS'
        ? 'background:#E6F7EF;color:#146C43;border:1px solid #8FD1B3;'
        : badgeText === 'FAIL'
            ? 'background:#FDECEC;color:#9B2226;border:1px solid #F1B2B5;'
            : 'background:#FFF4E0;color:#8A5200;border:1px solid #F3CA83;';

    // Render a crisp light-theme radar chart image specifically for the PDF
    let chartImgHtml = '';
    if (window.Chart) {
        const vals = scores.slice(0, 5).map(([, v]) => parseNum(v) ?? 0);
        const tmpCanvas = document.createElement('canvas');
        tmpCanvas.width = 520;
        tmpCanvas.height = 420;
        tmpCanvas.style.position = 'fixed';
        tmpCanvas.style.left = '-9999px';
        document.body.appendChild(tmpCanvas);
        const pdfChart = new Chart(tmpCanvas.getContext('2d'), {
            type: 'radar',
            data: {
                labels: ['Comm.', 'Technical', 'Confidence', 'Expressions', 'Eye Contact'],
                datasets: [{
                    data: vals,
                    backgroundColor: 'rgba(217, 126, 36, 0.18)',
                    borderColor: '#D97E24',
                    borderWidth: 2.5,
                    pointBackgroundColor: '#D97E24',
                    pointRadius: 4
                }]
            },
            options: {
                animation: false,
                responsive: false,
                plugins: { legend: { display: false } },
                scales: {
                    r: {
                        min: 0, max: 100,
                        grid: { color: '#CBD5E1' },
                        angleLines: { color: '#CBD5E1' },
                        pointLabels: { color: '#1E293B', font: { size: 15, weight: '600' } },
                        ticks: { color: '#64748B', stepSize: 20, backdropColor: '#FFFFFF' }
                    }
                }
            }
        });
        chartImgHtml = `<img src="${tmpCanvas.toDataURL('image/png')}" style="width:100%;max-width:300px;display:block;margin:0 auto;" alt="Performance Radar Chart">`;
        pdfChart.destroy();
        tmpCanvas.remove();
    }

    const scoreRowsHtml = scores.map(([label, val]) => {
        const num = parseNum(val);
        const barColor = num === null ? '#94A3B8' : num >= 75 ? '#2D8A65' : num >= 50 ? '#D48A2A' : '#C94B40';
        const barHtml = num !== null
            ? `<div style="height:6px;background:#E2E8F0;border-radius:999px;margin-top:5px;overflow:hidden;"><div style="height:100%;width:${num}%;background:${barColor};border-radius:999px;"></div></div>`
            : '';
        return `<div style="padding:9px 0;border-bottom:1px solid #E2E8F0;">
            <div style="display:flex;justify-content:space-between;font-size:13px;color:#0F172A;">
                <span style="font-weight:600;color:#334155;">${escapeHtml(label)}</span>
                <span style="font-weight:700;color:#0F172A;">${escapeHtml(val)}</span>
            </div>${barHtml}</div>`;
    }).join('');

    const container = document.createElement('div');
    container.style.cssText = 'position:fixed;left:-9999px;top:0;width:720px;background:#FFFFFF;color:#0F172A;font-family:Arial,Helvetica,sans-serif;';
    container.innerHTML = `
        <div style="background:#0E1720;color:#F3EEE2;padding:28px 32px;border-bottom:4px solid #FFB061;display:flex;justify-content:space-between;align-items:center;">
            <div>
                <div style="font-size:11px;letter-spacing:1.4px;text-transform:uppercase;color:#FFB061;font-weight:700;margin-bottom:6px;">AI Smart Interview Coach</div>
                <div style="font-size:24px;font-weight:700;color:#FFFFFF;">Interview Performance Report</div>
                <div style="font-size:13px;color:#9AA7B2;margin-top:4px;">${escapeHtml(roundLabel)} &middot; ${escapeHtml(new Date().toLocaleString())}</div>
            </div>
            <div style="padding:7px 16px;border-radius:999px;font-size:12px;font-weight:700;letter-spacing:0.6px;${badgeStyle}">${escapeHtml(badgeText)}</div>
        </div>
        <div style="padding:28px 32px;">
            <table style="width:100%;border-collapse:separate;border-spacing:16px 0;margin:0 -16px 22px;">
                <tr>
                    <td style="width:52%;vertical-align:top;background:#F8FAFC;border:1px solid #E2E8F0;border-radius:12px;padding:18px 20px;">
                        <div style="font-size:14px;font-weight:700;color:#0F172A;margin-bottom:10px;text-transform:uppercase;letter-spacing:0.5px;">Score Breakdown</div>
                        ${scoreRowsHtml}
                    </td>
                    <td style="width:48%;vertical-align:middle;background:#FFFFFF;border:1px solid #E2E8F0;border-radius:12px;padding:18px 14px;text-align:center;">
                        <div style="font-size:14px;font-weight:700;color:#0F172A;margin-bottom:10px;text-transform:uppercase;letter-spacing:0.5px;">Visual Profile</div>
                        ${chartImgHtml}
                    </td>
                </tr>
            </table>
            <div style="background:#F8FAFC;border:1px solid #E2E8F0;border-left:4px solid #D97E24;border-radius:10px;padding:18px 20px;">
                <div style="font-size:14px;font-weight:700;color:#0F172A;margin-bottom:8px;text-transform:uppercase;letter-spacing:0.5px;">Coaching Feedback</div>
                <div style="font-size:13.5px;line-height:1.6;color:#334155;">${escapeHtml(feedback)}</div>
            </div>
            <div style="margin-top:24px;padding-top:12px;border-top:1px solid #E2E8F0;font-size:11px;color:#64748B;display:flex;justify-content:space-between;">
                <span>Generated by AI Smart Interview Coach (Rehearse)</span>
                <span>Only measured signals are scored</span>
            </div>
        </div>
    `;
    document.body.appendChild(container);
    try {
        await html2pdf().set({
            margin: 6,
            filename: 'Interview_Report.pdf',
            image: { type: 'png', quality: 1 },
            html2canvas: { scale: 2, backgroundColor: '#FFFFFF', useCORS: true },
            jsPDF: { unit: 'mm', format: 'a4', orientation: 'portrait' }
        }).from(container).save();
    } finally {
        container.remove();
    }
}

// Aptitude & History (Simplified version for brevity)
async function loadHistory() {
    const list = document.getElementById('history-list');
    list.innerHTML = 'Loading...';
    try {
        const data = await apiFetch(`${API_URL}/history`, { headers: authHeaders() });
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
    const intro = document.getElementById('aptitude-intro');
    const progWrap = document.getElementById('apt-progress-wrap');
    const progText = document.getElementById('apt-progress-text');
    const progFill = document.getElementById('apt-progress-fill');
    const category = document.getElementById('apt-category-select')?.value || 'all';
    const count = document.getElementById('apt-count-select')?.value || '10';

    con.innerHTML = '<div class="aptitude-card"><p style="margin:0;color:var(--soft)">Loading questions...</p></div>';
    try {
        const data = await apiFetch(`${API_URL}/aptitude?count=${encodeURIComponent(count)}&category=${encodeURIComponent(category)}`);
        if (intro) intro.classList.add('hidden');
        con.innerHTML = '';
        window.apt = { total: data.questions.length, done: 0, right: 0 };
        if (progWrap) {
            progWrap.classList.remove('hidden');
            progText.textContent = `0 of ${apt.total} answered`;
            progFill.style.width = '0%';
        }
        const typeNames = {
            quantitative: 'Quantitative',
            logical: 'Logical',
            verbal: 'Verbal',
            data_interpretation: 'Data Interpretation'
        };
        data.questions.forEach((q, i) => {
            const card = document.createElement('div');
            card.className = 'aptitude-card';
            const typeBadge = document.createElement('span');
            typeBadge.className = 'apt-qtype';
            const catLabel = typeNames[q.type] || q.type || 'Aptitude';
            typeBadge.textContent = q.topic ? `${catLabel} · ${q.topic}` : catLabel;
            const qText = document.createElement('p');
            qText.innerHTML = `<strong>Q${i + 1}.</strong> ${escapeHtml(q.question)}`;
            const grid = document.createElement('div');
            grid.className = 'options-grid';
            q.options.forEach(opt => {
                const b = document.createElement('button');
                b.type = 'button';
                b.className = 'option-btn';
                b.textContent = opt;
                b.onclick = () => checkAppt(q.id, opt, b);
                grid.appendChild(b);
            });
            const fb = document.createElement('div');
            fb.id = `fb-apt-${q.id}`;
            fb.className = 'apt-fb hidden';
            card.append(typeBadge, qText, grid, fb);
            con.appendChild(card);
        });
    } catch (e) { con.innerHTML = `<div class="aptitude-card"><p>${escapeHtml(e.message)}</p></div>`; }
}

async function checkAppt(id, ans, btn) {
    const buttons = btn.parentElement.querySelectorAll('button');
    buttons.forEach(b => b.disabled = true);
    const fd = new FormData();
    fd.append('question_id', id);
    fd.append('answer', ans);
    try {
        const d = await apiFetch(API_URL + '/aptitude/check', { method: 'POST', body: fd });
        const box = document.getElementById(`fb-apt-${id}`);
        box.classList.remove('hidden', 'correct', 'wrong');
        if (d.result.correct) {
            btn.classList.add('opt-correct');
            box.classList.add('correct');
            box.textContent = 'Correct! ' + (d.result.explanation || '');
        } else {
            btn.classList.add('opt-wrong');
            buttons.forEach(b => {
                if (b.textContent === d.result.correct_answer) b.classList.add('opt-correct');
            });
            box.classList.add('wrong');
            box.textContent = `Correct answer: ${d.result.correct_answer}. ${d.result.explanation || ''}`;
        }
        apt.done++;
        if (d.result.correct) apt.right++;

        const progText = document.getElementById('apt-progress-text');
        const progFill = document.getElementById('apt-progress-fill');
        if (progText) progText.textContent = `${apt.done} of ${apt.total} answered`;
        if (progFill) progFill.style.width = `${Math.round((apt.done / apt.total) * 100)}%`;

        if (apt.done === apt.total) {
            const needed = Math.ceil((apt.total * 2) / 3);
            const passed = apt.right >= needed;
            if (passed) completeRound(1);
            const sum = document.createElement('div');
            sum.className = 'apt-summary';
            sum.id = 'apt-result';
            const copy = document.createElement('div');
            copy.innerHTML = `<strong>${apt.right} of ${apt.total} correct — ${passed ? 'Round 1 passed' : 'Keep practising'}</strong>` +
                `<p>${passed ? 'Group Talk is now unlocked on your journey.' : `Score at least ${needed} of ${apt.total} to unlock Group Talk.`}</p>`;
            const actions = document.createElement('div');
            actions.className = 'apt-summary-actions';
            const change = document.createElement('button');
            change.type = 'button';
            change.className = 'action-btn secondary';
            change.textContent = 'Change topic';
            change.onclick = () => {
                document.getElementById('aptitude-intro')?.classList.remove('hidden');
                document.getElementById('apt-progress-wrap')?.classList.add('hidden');
                document.getElementById('aptitude-container').innerHTML = '';
            };
            const retry = document.createElement('button');
            retry.type = 'button';
            retry.className = 'action-btn secondary';
            retry.textContent = 'New questions';
            retry.onclick = loadAptitudeQuestions;
            actions.append(change, retry);
            if (passed) {
                const cont = document.createElement('button');
                cont.type = 'button';
                cont.className = 'action-btn';
                cont.textContent = 'Continue to Group Talk →';
                cont.onclick = () => location.href = 'app.html?mode=gd';
                actions.appendChild(cont);
            }
            sum.append(copy, actions);
            document.getElementById('aptitude-container').appendChild(sum);
        }
    } catch (e) { buttons.forEach(b => b.disabled = false); fail(e); }
}

function completeRound(n) {
    if (!isRoundUnlocked(n)) return;
    const done = getCompletedRounds();
    if (!done.includes(n)) localStorage.setItem('completed_rounds', JSON.stringify([...done, n]));
    refreshNextFooters();
}

// --- 8. Resume Analyser ---
let selectedResumeFile = null;

function initResumeUpload() {
    const input = document.getElementById('resume-file');
    const dropzone = document.getElementById('resume-dropzone');
    const nameBadge = document.getElementById('resume-file-name');
    if (!input || !dropzone) return;

    const setFile = (file) => {
        if (!file) return;
        selectedResumeFile = file;
        nameBadge.textContent = `${file.name} (${Math.max(1, Math.round(file.size / 1024))} KB)`;
        nameBadge.classList.remove('hidden');
        document.getElementById('resume-error')?.classList.add('hidden');
    };

    input.addEventListener('change', () => setFile(input.files[0]));
    dropzone.addEventListener('keydown', (e) => {
        if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); input.click(); }
    });
    ['dragenter', 'dragover'].forEach(ev => dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.add('dragover');
    }));
    ['dragleave', 'drop'].forEach(ev => dropzone.addEventListener(ev, (e) => {
        e.preventDefault();
        dropzone.classList.remove('dragover');
    }));
    dropzone.addEventListener('drop', (e) => {
        if (e.dataTransfer?.files?.length) setFile(e.dataTransfer.files[0]);
    });
}

function renderBarRow(label, score, max) {
    const pct = max ? Math.round((score / max) * 100) : 0;
    const tone = pct >= 75 ? 'good' : pct >= 50 ? 'mid' : 'low';
    return `<div class="bar-row">
        <div class="bar-row-top"><span>${escapeHtml(label)}</span><span>${score}/${max}</span></div>
        <div class="bar-track"><div class="bar-fill ${tone}" style="width:${pct}%"></div></div>
    </div>`;
}

function renderChips(items, cls = '') {
    if (!items || !items.length) return '<span style="font-size:13px;color:var(--soft)">None detected</span>';
    return `<div class="chip-group">${items.map(x => `<span class="chip ${cls}">${escapeHtml(x)}</span>`).join('')}</div>`;
}

async function submitResumeAnalysis() {
    const errEl = document.getElementById('resume-error');
    const out = document.getElementById('resume-result');
    const btn = document.getElementById('resume-analyze-btn');
    const file = selectedResumeFile || document.getElementById('resume-file')?.files?.[0];
    if (!file) {
        errEl.textContent = 'Please upload a PDF, DOCX, TXT, or MD resume first.';
        errEl.classList.remove('hidden');
        return;
    }

    errEl.classList.add('hidden');
    btn.disabled = true;
    btn.textContent = 'Analyzing...';

    const fd = new FormData();
    fd.append('file', file);
    fd.append('target_role', document.getElementById('resume-role-select')?.value || 'general');
    fd.append('job_description', document.getElementById('resume-jd')?.value || '');

    try {
        const d = await apiFetch(PREMIUM_URL + '/resume', { method: 'POST', body: fd });
        const b = d.breakdown || {};
        const contactItems = Object.entries(d.contact || {}).map(([k, ok]) =>
            `<div class="check-item ${ok ? 'ok' : 'miss'}">${ok ? '✓' : '—'} ${escapeHtml(k.replace(/_/g, ' '))}</div>`
        ).join('');
        const sectionItems = Object.entries(d.sections || {}).map(([k, ok]) =>
            `<div class="check-item ${ok ? 'ok' : 'miss'}">${ok ? '✓' : '—'} ${escapeHtml(k)}</div>`
        ).join('');

        const allSkills = Object.entries(d.skills_by_category || {})
            .filter(([, arr]) => arr.length)
            .map(([cat, arr]) => `<div><small style="display:block;margin-bottom:6px;text-transform:capitalize;">${escapeHtml(cat.replace(/_/g, ' '))}</small>${renderChips(arr, 'ok')}</div>`)
            .join('') || '<span style="font-size:13px;color:var(--soft)">No recognized skills found yet.</span>';

        const jdBlock = d.jd_match ? `
            <div class="resume-subbox">
                <h4>Job Description Match (${d.jd_match.match_percent}%)</h4>
                ${renderBarRow('Keyword match', d.jd_match.match_percent, 100)}
                <div><small style="display:block;margin-bottom:6px;">Matched</small>${renderChips(d.jd_match.matched_keywords, 'ok')}</div>
                <div><small style="display:block;margin-bottom:6px;">Missing</small>${renderChips(d.jd_match.missing_keywords, 'miss')}</div>
            </div>` : '';

        const roleBlock = d.role_match && d.role_match.percent !== null ? `
            <div class="resume-subbox">
                <h4>${escapeHtml(String(d.target_role || '').replace(/_/g, ' '))} Role Fit (${d.role_match.percent}%)</h4>
                ${renderBarRow('Role skill coverage', d.role_match.percent, 100)}
                <div><small style="display:block;margin-bottom:6px;">Matched</small>${renderChips(d.role_match.matched, 'ok')}</div>
                <div><small style="display:block;margin-bottom:6px;">Suggested to add</small>${renderChips(d.role_match.missing, 'miss')}</div>
            </div>` : '';

        const strengthsHtml = (d.strengths || []).length
            ? `<ul class="tips-list">${d.strengths.map(s => `<li>${escapeHtml(s)}</li>`).join('')}</ul>`
            : '<p style="margin:0;font-size:14px;color:var(--soft)">No major strengths flagged yet.</p>';

        const improvementsHtml = (d.improvements || []).length
            ? `<ul class="tips-list">${d.improvements.map(s => `<li>${escapeHtml(s)}</li>`).join('')}</ul>`
            : '<p style="margin:0;font-size:14px;color:var(--soft)">Looking solid — no critical issues detected.</p>';

        out.innerHTML = `
            <div class="resume-score-head">
                <div class="resume-score-badge"><strong>${d.score}</strong><small>/ 100</small></div>
                <div class="resume-score-copy">
                    <h3>${d.score >= 80 ? 'Strong resume' : d.score >= 60 ? 'Good foundation' : 'Needs improvement'}</h3>
                    <p>${escapeHtml(d.feedback)}</p>
                    <div class="resume-meta-row">
                        <span class="mini-stat">${d.word_count} words</span>
                        <span class="mini-stat">${d.bullet_count} bullet lines</span>
                        <span class="mini-stat">${d.metrics_found} measurable metrics</span>
                        <span class="mini-stat">${(d.action_verbs || []).length} action verbs</span>
                    </div>
                </div>
            </div>

            <div class="resume-grid-2">
                <div class="resume-subbox">
                    <h4>Score Breakdown</h4>
                    ${renderBarRow('Contact details', b.contact?.score ?? 0, b.contact?.max ?? 15)}
                    ${renderBarRow('Core sections', b.sections?.score ?? 0, b.sections?.max ?? 20)}
                    ${renderBarRow('Skills & role fit', b.skills?.score ?? 0, b.skills?.max ?? 25)}
                    ${renderBarRow('Measurable impact & verbs', b.impact?.score ?? 0, b.impact?.max ?? 25)}
                    ${renderBarRow('Length & formatting', b.writing?.score ?? 0, b.writing?.max ?? 15)}
                </div>

                <div class="resume-subbox">
                    <h4>Sections & Contact</h4>
                    <div class="check-grid">${sectionItems}</div>
                    <div class="check-grid">${contactItems}</div>
                </div>
            </div>

            ${(jdBlock || roleBlock) ? `<div class="resume-grid-2">${roleBlock}${jdBlock}</div>` : ''}

            <div class="resume-subbox">
                <h4>Skills Found</h4>
                ${allSkills}
            </div>

            <div class="resume-grid-2">
                <div class="resume-subbox">
                    <h4>Strengths</h4>
                    ${strengthsHtml}
                </div>
                <div class="resume-subbox">
                    <h4>Actionable Improvements</h4>
                    ${improvementsHtml}
                </div>
            </div>
        `;
        out.classList.remove('hidden');
        out.scrollIntoView({ behavior: 'smooth', block: 'nearest' });
    } catch (e) {
        errEl.textContent = e.message || 'Could not analyze resume.';
        errEl.classList.remove('hidden');
    } finally {
        btn.disabled = false;
        btn.textContent = 'Analyze Resume';
    }
}

async function analyzeResume(input) {
    if (input?.files?.length) {
        selectedResumeFile = input.files[0];
        await submitResumeAnalysis();
    }
}

async function checkDressCode() {
    document.getElementById('dress-result').textContent = 'Dress code analysis is not available yet.';
}

async function startGD() {
    if (!isRoundUnlocked(2)) return switchTab('gd');
    const topicId = document.getElementById('gd-topic-select').value;
    try {
        const data = await apiFetch(PREMIUM_URL + '/gd/start?topic_id=' + encodeURIComponent(topicId));
        document.getElementById('gd-chat-container').classList.remove('hidden');
        document.getElementById('gd-messages').innerHTML = '';
        appendGDMessage('Candidate A (Rohan)', data.ai_intro, 'ai');
        gdHistory = [{ role: 'ai', content: data.ai_intro, name: 'Candidate A (Rohan)' }];
    } catch (e) { fail(e); }
}

// --- 9. Analytics Dashboard ---
async function loadAnalyticsDashboard() {
    try {
        const data = await apiFetch(API_URL + '/analytics/summary', { headers: authHeaders() });
        if (data.status === 'success') {
            const a = data.analytics;
            const historyDiv = document.getElementById('history-list');
            historyDiv.insertAdjacentHTML('afterbegin', '<div class="analytics-summary"><h3>Performance Analytics</h3><div class="stat-grid">' +
                '<div class="stat-item"><span class="stat-label">Total Sessions</span><span class="stat-value">' + escapeHtml(a.total_sessions) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Average Score</span><span class="stat-value">' + escapeHtml(a.average_score) + '/100</span></div>' +
                '<div class="stat-item"><span class="stat-label">Improvement</span><span class="stat-value">' + (a.improvement_trend > 0 ? '+' : '') + escapeHtml(a.improvement_trend) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Best Category</span><span class="stat-value">' + escapeHtml(a.best_category) + '</span></div>' +
                '<div class="stat-item"><span class="stat-label">Needs Work</span><span class="stat-value">' + escapeHtml(a.needs_improvement) + '</span></div>' +
                '</div></div>');
            loadTimelineChart();
        }
    } catch (e) { console.error('Analytics error:', e); }
}

async function loadTimelineChart() {
    try {
        const data = await apiFetch(API_URL + '/analytics/timeline');
        if (data.status === 'success') {
            const timeline = data.timeline;
            const labels = timeline.map(function (t) { return t.timestamp.split(' ')[0]; });
            const scores = timeline.map(function (t) { return t.score; });
            const canvas = document.createElement('canvas');
            canvas.id = 'timeline-chart';
            canvas.style.marginTop = '20px';
            document.getElementById('history-list').appendChild(canvas);
            window.Chart && new Chart(canvas, {
                type: 'line',
                data: { labels: labels, datasets: [{ label: 'Performance Over Time', data: scores, borderColor: '#FFB061', backgroundColor: 'rgba(255, 176, 97, 0.16)', tension: 0.35, fill: true, pointBackgroundColor: '#FFB061' }] },
                options: { responsive: true, plugins: { legend: { display: true } }, scales: { y: { beginAtZero: true, max: 100 } } }
            });
        }
    } catch (e) { console.error('Timeline error:', e); }
}
// --- 7. Group Discussion Implementation ---
let gdHistory = [];


async function sendGDMessage() {
    if (!isRoundUnlocked(2)) return switchTab('gd');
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
        const data = await apiFetch(PREMIUM_URL + '/gd/respond', {
            method: 'POST',
            body: fd
        });

        if (data.status === 'success') {
            gdHistory = data.history;
            appendGDMessage(data.candidate, data.response, 'ai');
        }
    } catch (e) { fail(e); }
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
    if (!isRoundUnlocked(2)) return switchTab('gd');
    const fd = new FormData();
    fd.append('history', JSON.stringify(gdHistory));
    fd.append('topic_id', document.getElementById('gd-topic-select').value);

    try {
        const data = await apiFetch(PREMIUM_URL + '/gd/evaluate', {
            method: 'POST',
            body: fd
        });

        if (data.status === 'success') {
            // Use the existing showResults logic to display the modal
            showResults({
                status: 'success',
                analysis: { grammar_score: Math.round((data.results.metrics.depth + data.results.metrics.relevance + data.results.metrics.communication) / 3) },
                feedback: data.results.feedback
            });
        }
    } catch (e) { fail(e); }
}

// Support for Enter key in GD input
document.addEventListener('keypress', function (e) {
    if (e.key === 'Enter' && document.activeElement.id === 'gd-user-input') {
        sendGDMessage();
    }
});

