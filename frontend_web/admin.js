(() => {
  const token = sessionStorage.getItem('auth_token');
  const role = sessionStorage.getItem('user_role');
  if (!token || role !== 'interviewer') {
    location.replace('interviewer_login.html');
    return;
  }

  const API_BASE = window.BACKEND_URL || (location.protocol === 'file:' || location.port === '5500' ? 'http://127.0.0.1:8000' : '');
  const ADMIN_URL = API_BASE + '/admin';

  const esc = (s) => String(s ?? '')
    .replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;')
    .replace(/"/g, '&quot;').replace(/'/g, '&#39;');

  const notify = (msg, type = 'error') => {
    if (window.showAppToast) window.showAppToast(msg, type);
  };

  async function adminFetch(path) {
    const res = await fetch(ADMIN_URL + path, {
      headers: { Authorization: `Bearer ${token}` },
      signal: AbortSignal.timeout(20000),
    });
    if (res.status === 401 || res.status === 403) {
      sessionStorage.clear();
      location.replace('interviewer_login.html');
      throw new Error('Interviewer authentication required');
    }
    const data = await res.json().catch(() => ({}));
    if (!res.ok) throw new Error(data.detail || `Request failed (${res.status})`);
    return data;
  }

  // Decode email from JWT payload for header display
  try {
    const payload = JSON.parse(atob(token.split('.')[1].replace(/-/g, '+').replace(/_/g, '/')));
    document.getElementById('admin-email-meta').textContent = payload.sub || '';
  } catch { /* ignore */ }

  let allCandidates = [];
  let allTopics = [];
  let modeChart = null;
  let activeTab = 'overview';

  const TAB_META = {
    overview: ['Overview', 'Candidate performance, session history, system status, and GD knowledge base.'],
    candidates: ['Candidates', 'Registered applicants and interviewers with aggregated performance metrics.'],
    sessions: ['Sessions', 'Inspect candidate submissions, scores, metrics, and coaching feedback.'],
    topics: ['GD Topics', 'Browse the curated group discussion knowledge base used by the AI analyst.'],
  };

  function switchAdminTab(name) {
    if (!TAB_META[name]) name = 'overview';
    activeTab = name;
    document.querySelectorAll('[data-admin-tab]').forEach(el => {
      el.classList.toggle('active', el.dataset.adminTab === name);
    });
    document.querySelectorAll('.admin-tab').forEach(s => {
      s.classList.toggle('active', s.id === `tab-${name}`);
    });
    document.getElementById('admin-title').textContent = TAB_META[name][0];
    document.getElementById('admin-subtitle').textContent = TAB_META[name][1];
    if (name === 'overview') loadOverview();
    if (name === 'candidates') loadCandidates();
    if (name === 'sessions') loadSessions();
    if (name === 'topics') loadTopics();
  }

  document.querySelectorAll('[data-admin-tab]').forEach(el => {
    el.addEventListener('click', (e) => {
      e.preventDefault();
      switchAdminTab(el.dataset.adminTab);
    });
  });

  document.getElementById('admin-refresh-btn').onclick = () => switchAdminTab(activeTab);
  document.getElementById('admin-see-all-sessions').onclick = () => switchAdminTab('sessions');

  // Lightweight themed dropdown for session type filter
  function initMiniSelect(selectEl) {
    if (!selectEl) return;
    selectEl.classList.add('ts-native-hidden');
    const wrap = document.createElement('div');
    wrap.className = 'ts-select admin-select';
    const trigger = document.createElement('button');
    trigger.type = 'button';
    trigger.className = 'ts-trigger';
    const label = document.createElement('span');
    label.className = 'ts-label';
    const pop = document.createElement('div');
    pop.className = 'ts-popover';
    const ul = document.createElement('ul');
    ul.className = 'ts-list';
    const chevron = document.createElementNS('http://www.w3.org/2000/svg', 'svg');
    chevron.setAttribute('viewBox', '0 0 24 24');
    chevron.setAttribute('fill', 'none');
    chevron.setAttribute('stroke', 'currentColor');
    chevron.setAttribute('stroke-width', '2');
    chevron.classList.add('ts-chevron');
    chevron.innerHTML = '<path d="m6 9 6 6 6-6"/>';
    trigger.append(label, chevron);
    pop.append(ul);
    wrap.append(trigger, pop);
    selectEl.after(wrap);

    const sync = () => {
      label.textContent = selectEl.options[selectEl.selectedIndex]?.textContent || 'All modes';
      ul.innerHTML = '';
      [...selectEl.options].forEach(opt => {
        const li = document.createElement('li');
        li.className = 'ts-option' + (opt.value === selectEl.value ? ' selected' : '');
        li.textContent = opt.textContent;
        li.onclick = () => {
          selectEl.value = opt.value;
          sync();
          wrap.classList.remove('open');
        };
        ul.appendChild(li);
      });
    };
    trigger.onclick = () => wrap.classList.toggle('open');
    document.addEventListener('click', (e) => { if (!wrap.contains(e.target)) wrap.classList.remove('open'); });
    sync();
  }

  initMiniSelect(document.getElementById('session-type-filter'));

  function scoreBadge(score) {
    const s = Math.round(Number(score) || 0);
    const cls = s >= 75 ? 'pass' : s >= 50 ? 'improve' : 'fail';
    return `<span class="badge ${cls}">${s}/100</span>`;
  }

  function openSessionDetail(s) {
    const dlg = document.getElementById('session-detail-dialog');
    document.getElementById('sd-title').textContent = `${String(s.type || '').toUpperCase()} Session`;
    document.getElementById('sd-meta').textContent = `${s.user_id || 'Unknown'} · ${s.timestamp || ''} · Score ${Math.round(Number(s.score) || 0)}/100`;
    const metricsEl = document.getElementById('sd-metrics');
    const metrics = s.metrics || {};
    const rows = Object.entries(metrics).filter(([, v]) => typeof v === 'number' || typeof v === 'string');
    metricsEl.innerHTML = rows.length
      ? rows.map(([k, v]) => `<div class="score-item"><span>${esc(k.replace(/_/g, ' '))}</span><span>${esc(typeof v === 'number' ? Math.round(v * 10) / 10 : v)}</span></div>`).join('')
      : '<p style="color:var(--soft);margin:0;">No detailed metrics recorded.</p>';
    document.getElementById('sd-feedback').textContent = s.feedback || 'No feedback recorded.';
    dlg.showModal();
  }

  document.getElementById('sd-close').onclick = () => document.getElementById('session-detail-dialog').close();
  document.getElementById('session-detail-dialog').addEventListener('click', (e) => {
    if (e.target === e.currentTarget) e.currentTarget.close();
  });

  function renderSessionCards(targetId, sessions) {
    const el = document.getElementById(targetId);
    if (!sessions.length) {
      el.innerHTML = '<div class="admin-empty">No interview sessions recorded yet.</div>';
      return;
    }
    el.innerHTML = '';
    sessions.forEach(s => {
      const card = document.createElement('div');
      card.className = 'admin-session-card';
      card.innerHTML = `
        <div class="admin-session-main">
          <strong>${esc(s.user_id || 'Unknown candidate')}</strong>
          <small>${esc(String(s.type || '').toUpperCase())} · ${esc(s.timestamp || '')}</small>
        </div>
        <div class="admin-session-actions">
          ${scoreBadge(s.score)}
          <button type="button" class="action-btn secondary">Review</button>
        </div>`;
      card.querySelector('button').onclick = () => openSessionDetail(s);
      el.appendChild(card);
    });
  }

  async function loadOverview() {
    try {
      const data = await adminFetch('/overview');
      const o = data.overview;
      document.getElementById('admin-kpis').innerHTML = `
        <div class="stat-item"><span class="stat-label">Applicants</span><span class="stat-value">${o.total_applicants}</span></div>
        <div class="stat-item"><span class="stat-label">Interviewers</span><span class="stat-value">${o.total_interviewers}</span></div>
        <div class="stat-item"><span class="stat-label">Total Sessions</span><span class="stat-value">${o.total_sessions}</span></div>
        <div class="stat-item"><span class="stat-label">Average Score</span><span class="stat-value">${o.average_score}/100</span></div>
        <div class="stat-item"><span class="stat-label">GD Topics</span><span class="stat-value">${o.gd_topic_count}</span></div>`;

      document.getElementById('admin-system-status').innerHTML = `
        <div class="score-item"><span>Database Mode</span><span>${esc(o.db_mode.toUpperCase())}</span></div>
        <div class="score-item"><span>Gemini AI (Group Talk)</span><span class="badge ${o.ai_configured ? 'pass' : 'improve'}">${o.ai_configured ? 'Configured' : 'Missing Key'}</span></div>
        <div class="score-item"><span>Total Accounts</span><span>${o.total_users}</span></div>
        <div class="score-item"><span>Text Sessions</span><span>${o.mode_stats.text?.count || 0}</span></div>
        <div class="score-item"><span>Audio Sessions</span><span>${o.mode_stats.audio?.count || 0}</span></div>
        <div class="score-item"><span>Video Sessions</span><span>${o.mode_stats.video?.count || 0}</span></div>`;

      const labels = ['Text', 'Audio', 'Video'];
      const counts = [o.mode_stats.text?.count || 0, o.mode_stats.audio?.count || 0, o.mode_stats.video?.count || 0];
      const avgs = [o.mode_stats.text?.avg_score || 0, o.mode_stats.audio?.avg_score || 0, o.mode_stats.video?.avg_score || 0];
      const ctx = document.getElementById('adminModeChart');
      if (window.Chart && ctx) {
        modeChart?.destroy();
        modeChart = new Chart(ctx, {
          type: 'bar',
          data: {
            labels,
            datasets: [
              { label: 'Sessions', data: counts, backgroundColor: '#8FB4C8', borderRadius: 8 },
              { label: 'Avg Score', data: avgs, backgroundColor: '#FFB061', borderRadius: 8 },
            ],
          },
          options: {
            responsive: true,
            maintainAspectRatio: false,
            scales: {
              y: { beginAtZero: true, grid: { color: '#26333F' }, ticks: { color: '#9AA7B2' } },
              x: { grid: { display: false }, ticks: { color: '#9AA7B2' } },
            },
            plugins: { legend: { labels: { color: '#E9E4D8' } } },
          },
        });
      }

      renderSessionCards('admin-recent-sessions', data.recent_sessions || []);
    } catch (e) { notify(e.message); }
  }

  function renderCandidates(filter = '') {
    const q = filter.trim().toLowerCase();
    const tbody = document.getElementById('candidates-tbody');
    const rows = allCandidates.filter(c => !q || c.email.toLowerCase().includes(q) || c.role.toLowerCase().includes(q));
    if (!rows.length) {
      tbody.innerHTML = '<tr><td colspan="7" class="admin-empty">No matching accounts.</td></tr>';
      return;
    }
    tbody.innerHTML = '';
    rows.forEach(c => {
      const tr = document.createElement('tr');
      tr.innerHTML = `
        <td>${esc(c.email)}</td>
        <td><span class="badge ${c.role === 'interviewer' ? 'improve' : ''}">${esc(c.role)}</span></td>
        <td>${c.session_count}</td>
        <td>${c.average_score !== null ? `${c.average_score}/100` : '—'}</td>
        <td>${c.best_score !== null ? `${c.best_score}/100` : '—'}</td>
        <td>${esc(c.last_session_at || 'Never')}</td>
        <td><button type="button" class="action-btn secondary">View sessions</button></td>`;
      tr.querySelector('button').onclick = () => {
        document.getElementById('session-email-filter').value = c.email;
        switchAdminTab('sessions');
      };
      tbody.appendChild(tr);
    });
  }

  async function loadCandidates() {
    try {
      const data = await adminFetch('/candidates');
      allCandidates = data.candidates || [];
      renderCandidates(document.getElementById('candidate-search').value);
    } catch (e) { notify(e.message); }
  }

  document.getElementById('candidate-search').addEventListener('input', (e) => renderCandidates(e.target.value));

  async function loadSessions() {
    const email = document.getElementById('session-email-filter').value.trim();
    const type = document.getElementById('session-type-filter').value;
    const qs = new URLSearchParams();
    if (email) qs.set('user_email', email);
    if (type) qs.set('session_type', type);
    try {
      const data = await adminFetch('/sessions' + (qs.toString() ? `?${qs}` : ''));
      renderSessionCards('admin-sessions-list', data.sessions || []);
    } catch (e) { notify(e.message); }
  }

  document.getElementById('session-filter-apply').onclick = loadSessions;

  function renderTopics(filter = '') {
    const q = filter.trim().toLowerCase();
    const list = document.getElementById('admin-topics-list');
    const items = allTopics.filter(t => !q || t.title.toLowerCase().includes(q) || t.category.toLowerCase().includes(q));
    if (!items.length) {
      list.innerHTML = '<div class="admin-empty">No matching topics.</div>';
      return;
    }
    list.innerHTML = items.map(t => `
      <details class="admin-topic-card">
        <summary>
          <div>
            <strong>${esc(t.title)}</strong>
            <small>${esc(t.category)} · ${t.pros_count} pros · ${t.cons_count} cons</small>
          </div>
        </summary>
        <div class="admin-topic-body">
          ${t.background ? `<p><strong>Background:</strong> ${esc(t.background)}</p>` : ''}
          <div class="admin-grid-2">
            <div>
              <h4>Golden Pros</h4>
              <ul class="tips-list">${t.golden_pros.map(p => `<li>${esc(p)}</li>`).join('') || '<li>None</li>'}</ul>
            </div>
            <div>
              <h4>Golden Cons</h4>
              <ul class="tips-list">${t.golden_cons.map(p => `<li>${esc(p)}</li>`).join('') || '<li>None</li>'}</ul>
            </div>
          </div>
          ${t.conclusion_logic ? `<p style="margin-top:12px;"><strong>Conclusion Logic:</strong> ${esc(t.conclusion_logic)}</p>` : ''}
        </div>
      </details>`).join('');
  }

  async function loadTopics() {
    try {
      const data = await adminFetch('/topics');
      allTopics = data.topics || [];
      renderTopics(document.getElementById('topic-search').value);
    } catch (e) { notify(e.message); }
  }

  document.getElementById('topic-search').addEventListener('input', (e) => renderTopics(e.target.value));

  loadOverview();
})();
