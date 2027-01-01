// Original night street doors with reflections (rain, ripples, glow halos, and flicker removed).
(() => {
  if (window.Chart) { Chart.defaults.color = '#9AA7B2'; Chart.defaults.borderColor = '#26333F'; }
  const still = matchMedia('(prefers-reduced-motion: reduce)').matches;
  let seed = 207;
  const rnd = () => (seed = (seed * 16807) % 2147483647) / 2147483647;

  const W = 220, DOOR = 360, H = 450, S = 2;
  const layer = (h = H) => { const c = document.createElement('canvas'); c.width = W * S; c.height = h * S; const g = c.getContext('2d'); g.scale(S, S); return [c, g]; };
  const pill = (g, x, y, w, h) => { g.beginPath(); g.roundRect(x, y, w, h, w / 2); };
  const grad = (g, x0, y0, x1, y1, stops) => { const f = g.createLinearGradient(x0, y0, x1, y1); stops.forEach((c, i) => f.addColorStop(i / (stops.length - 1), c)); return f; };
  const speckle = (g, n, x, y, w, h, colour, size) => { g.fillStyle = colour; for (let i = 0; i < n; i++) g.fillRect(x + rnd() * w, y + rnd() * h, rnd() * size, rnd() * size); };

  function paintDoor(state, number, swing = 0, forceOpen = false, plateLabel = null) {
    seed = 207 + number * 991;
    const [c, g] = layer();
    // stone surround with cut joints
    pill(g, 10, 44, 200, 312); g.fillStyle = grad(g, 10, 44, 210, 356, ['#46525C', '#222C35', '#161E25']); g.fill();
    g.save(); g.clip(); speckle(g, 900, 10, 44, 200, 312, '#ffffff12', 2); speckle(g, 900, 10, 44, 200, 312, '#00000045', 3);
    g.strokeStyle = '#0A1014'; g.lineWidth = 1.5;
    for (let y = 150; y < 356; y += 34) { g.beginPath(); g.moveTo(10, y); g.lineTo(36, y); g.moveTo(184, y); g.lineTo(210, y); g.stroke(); }
    for (let a = 0; a <= 8; a++) { const t = Math.PI + a * Math.PI / 8; g.beginPath(); g.moveTo(110 + 70 * Math.cos(t), 144 + 70 * Math.sin(t)); g.lineTo(110 + 102 * Math.cos(t), 144 + 102 * Math.sin(t)); g.stroke(); }
    g.restore();
    pill(g, 31, 65, 158, 288); g.fillStyle = '#04070A'; g.fill();

    const open = state === 'on' || forceOpen;
    const x = 36, y = 70, w = 148, h = 282;
    if (open) { // calm interior behind the door (warm amber for applicant, steel-blue tint for interviewer)
      pill(g, x, y, w, h);
      g.fillStyle = state === 'done'
        ? grad(g, 0, y, 0, y + h, ['#20404E', '#8FB4C8', '#DFEEF5'])
        : grad(g, 0, y, 0, y + h, ['#7A3E12', '#FFB061', '#FFF0D8']);
      g.fill();
    }
    g.save();
    pill(g, x, y, w, h); g.clip();
    if (open) { const k = .6 - swing * .45; g.transform(k, (1 - k) * .11, 0, 1, x * (1 - k), -x * (1 - k) * .11); }
    const paint = state === 'done' ? ['#2E4B57', '#1B303A', '#0E1B22'] : ['#7E1A12', '#5A0C08', '#2B0503'];
    pill(g, x, y, w, h); g.fillStyle = grad(g, x, y, x + w, y + h, paint); g.fill(); g.clip();
    for (let i = 0; i < 520; i++) {
      const gx = x + rnd() * w, gy = y + rnd() * h, len = 14 + rnd() * 70;
      g.strokeStyle = rnd() > .5 ? '#ffffff0d' : '#00000033'; g.lineWidth = .4 + rnd();
      g.beginPath(); g.moveTo(gx, gy); g.bezierCurveTo(gx + rnd() * 4 - 2, gy + len * .3, gx + rnd() * 4 - 2, gy + len * .7, gx, gy + len); g.stroke();
    }
    g.strokeStyle = '#0007'; g.lineWidth = 1.5;
    for (let px = x + 37; px < x + w; px += 37) { g.beginPath(); g.moveTo(px, y); g.lineTo(px, y + h); g.stroke(); }
    const panel = (px, py, pw, ph, r) => {
      g.beginPath(); g.roundRect(px, py, pw, ph, r); g.lineWidth = 6; g.strokeStyle = grad(g, 0, py, 0, py + ph, ['#00000099', '#00000040', '#ffffff2e']); g.stroke();
      g.beginPath(); g.roundRect(px + 6, py + 6, pw - 12, ph - 12, Math.max(2, r - 6)); g.lineWidth = 2; g.strokeStyle = grad(g, 0, py, 0, py + ph, ['#ffffff45', '#00000055', '#000000aa']); g.stroke();
    };
    panel(x + 24, y + 28, w - 48, 108, 50); panel(x + 20, y + 170, 48, 84, 22); panel(x + 80, y + 170, 48, 84, 22);
    speckle(g, 70, x, y, 10, h, '#B98A6A66', 3); speckle(g, 70, x + w - 10, y, 10, h, '#B98A6A66', 3);
    g.fillStyle = grad(g, 0, y + h - 60, 0, y + h, ['#0000', '#1d140ccc']); g.fillRect(x, y + h - 60, w, 60);
    speckle(g, 260, x, y + h - 46, w, 46, '#6b4a2a55', 2.5);
    // brass plate, handle, padlock
    const brass = grad(g, 0, y + 138, 0, y + 166, ['#FFE7B0', '#B8822F', '#5E3D0C']);
    g.fillStyle = brass; g.beginPath(); g.roundRect(x + 44, y + 140, 60, 22, 11); g.fill();
    g.fillStyle = '#241503'; g.font = '600 12px system-ui'; g.textAlign = 'center';
    g.fillText(plateLabel || ('R' + number), x + 74, y + 155);
    g.fillStyle = '#0008'; g.beginPath(); g.arc(x + w - 17, y + 155, 10, 0, 7); g.fill();
    const knob = g.createRadialGradient(x + w - 23, y + 147, 1, x + w - 20, y + 151, 11); knob.addColorStop(0, '#FFF6D8'); knob.addColorStop(.45, '#C8953D'); knob.addColorStop(1, '#3F2807');
    g.fillStyle = knob; g.beginPath(); g.arc(x + w - 20, y + 151, 9.5, 0, 7); g.fill();
    if (state === 'locked') { g.fillStyle = '#C8953D'; g.fillRect(x + w - 27, y + 172, 14, 11); g.strokeStyle = '#C8953D'; g.lineWidth = 2.2; g.beginPath(); g.arc(x + w - 20, y + 172, 4.5, Math.PI, 0); g.stroke(); g.fillStyle = '#0005'; pill(g, x, y, w, h); g.fill(); }
    g.restore();
    // stone step
    g.fillStyle = grad(g, 0, 352, 0, 364, ['#4A5661', '#11181E']); g.beginPath(); g.roundRect(6, 352, 208, 10, 5); g.fill();
    // lantern fixture (solid indicator, no glow bloom or flicker)
    g.fillStyle = '#0C1116'; g.fillRect(108, 12, 4, 14); g.beginPath(); g.moveTo(92, 36); g.lineTo(100, 24); g.lineTo(120, 24); g.lineTo(128, 36); g.fill();
    return c;
  }

  const doors = [...document.querySelectorAll('.door')].map((button, i) => {
    const state = button.classList.contains('done') ? 'done' : button.classList.contains('on') ? 'on' : 'locked';
    const canvas = document.createElement('canvas');
    canvas.width = W * S; canvas.height = H * S; canvas.setAttribute('aria-hidden', 'true');
    button.querySelector('i').replaceChildren(canvas);
    const d = { g: canvas.getContext('2d'), state, number: i + 1, swing: 0, target: 0, base: paintDoor(state, i + 1), raf: null };

    const draw = () => {
      const [scene, g] = layer(DOOR + 4);
      g.drawImage(d.base, 0, 0, W, H);
      g.fillStyle = d.state === 'on' ? '#FFE6C4' : d.state === 'done' ? '#8FB4C8' : '#1B242C';
      g.beginPath(); g.roundRect(101, 35, 18, 7, 3.5); g.fill();
      d.g.clearRect(0, 0, W * S, H * S);
      d.g.drawImage(scene, 0, 0);
      for (let row = 0; row < 86; row += 2) { // calm mirrored reflection (no rain ripples)
        d.g.globalAlpha = .42 * (1 - row / 86);
        d.g.drawImage(scene, 0, (DOOR - row * 1.6) * S, W * S, 3 * S, 0, (DOOR + 3 + row) * S, W * S, 2 * S);
      }
      d.g.globalAlpha = 1;
    };

    const tick = () => {
      const diff = d.target - d.swing;
      if (Math.abs(diff) <= .008) {
        d.swing = d.target;
        d.base = paintDoor(d.state, d.number, d.swing);
        draw();
        d.raf = null;
        return;
      }
      d.swing += diff * .14;
      d.base = paintDoor(d.state, d.number, d.swing);
      draw();
      d.raf = requestAnimationFrame(tick);
    };

    const setTarget = (val) => {
      if (still) { d.swing = val; d.target = val; d.base = paintDoor(d.state, d.number, d.swing); draw(); return; }
      d.target = val;
      if (!d.raf) d.raf = requestAnimationFrame(tick);
    };

    draw();

    if (state === 'on') {
      button.onmouseenter = button.onfocus = () => setTarget(.55);
      button.onmouseleave = button.onblur = () => setTarget(0);
    }
    const enter = button.onclick;
    button.onclick = () => {
      if (!enter) return;
      if (still || button.disabled) return enter();
      if (d.state !== 'on') d.state = 'on';
      setTarget(1);
      setTimeout(enter, 420);
    };
    return d;
  });

  void doors;

  // Reuse painted doors on role-selection cards (login_selection.html)
  [...document.querySelectorAll('body.choose .role-card')].forEach((card, i) => {
    const iconBox = card.querySelector('.role-icon');
    if (!iconBox) return;
    const isInterviewer = card.classList.contains('interviewer');
    const state = isInterviewer ? 'done' : 'on';
    const canvas = document.createElement('canvas');
    canvas.width = W * S;
    canvas.height = H * S;
    canvas.setAttribute('aria-hidden', 'true');
    iconBox.replaceChildren(canvas);

    const d = { g: canvas.getContext('2d'), state, number: i + 1, swing: 0, target: 0, raf: null };
    const render = () => {
      const base = paintDoor(d.state, d.number, d.swing, true, isInterviewer ? 'HR' : 'APP');
      const [scene, g] = layer(DOOR + 4);
      g.drawImage(base, 0, 0, W, H);
      g.fillStyle = isInterviewer ? '#8FB4C8' : '#FFE6C4';
      g.beginPath(); g.roundRect(101, 35, 18, 7, 3.5); g.fill();
      d.g.clearRect(0, 0, W * S, H * S);
      d.g.drawImage(scene, 0, 0);
      for (let row = 0; row < 86; row += 2) {
        d.g.globalAlpha = .42 * (1 - row / 86);
        d.g.drawImage(scene, 0, (DOOR - row * 1.6) * S, W * S, 3 * S, 0, (DOOR + 3 + row) * S, W * S, 2 * S);
      }
      d.g.globalAlpha = 1;
    };
    const tick = () => {
      const diff = d.target - d.swing;
      if (Math.abs(diff) <= .008) { d.swing = d.target; render(); d.raf = null; return; }
      d.swing += diff * .14;
      render();
      d.raf = requestAnimationFrame(tick);
    };
    const setTarget = (val) => {
      if (still) { d.swing = val; d.target = val; render(); return; }
      d.target = val;
      if (!d.raf) d.raf = requestAnimationFrame(tick);
    };
    render();
    card.addEventListener('mouseenter', () => setTarget(.55));
    card.addEventListener('mouseleave', () => setTarget(0));
    const origClick = card.getAttribute('onclick');
    if (origClick) {
      card.removeAttribute('onclick');
      card.setAttribute('tabindex', '0');
      card.setAttribute('role', 'button');
      const go = () => {
        if (still) { location.href = isInterviewer ? 'interviewer_login.html' : 'applicant_login.html'; return; }
        setTarget(1);
        setTimeout(() => { location.href = isInterviewer ? 'interviewer_login.html' : 'applicant_login.html'; }, 380);
      };
      card.addEventListener('click', go);
      card.addEventListener('keydown', (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(); } });
    }
  });

  // ---------- Unified Stable Sidebar (identical items across all pages) ----------
  const rail = document.querySelector('nav.rail');
  if (rail) {
    const role = sessionStorage.getItem('user_role') || 'applicant';
    const path = location.pathname.toLowerCase();
    const mode = new URLSearchParams(location.search).get('mode') || '';
    const activeKey = path.endsWith('/admin.html')
      ? 'admin'
      : path.endsWith('/app.html') && mode === 'resume'
        ? 'resume'
        : path.endsWith('/app.html') && mode === 'history'
          ? 'history'
          : 'journey';

    const items = [
      { key: 'journey', label: 'Journey', href: 'index.html', id: 'nav-journey' },
      { key: 'resume', label: 'Resume', href: 'app.html?mode=resume', id: 'nav-resume' },
      { key: 'history', label: 'Reports', href: 'app.html?mode=history', id: 'nav-history' },
    ];
    if (role === 'interviewer') {
      items.push({ key: 'admin', label: 'Admin Panel', href: 'admin.html', id: 'nav-admin' });
    }

    rail.innerHTML = '<b>Rehearse</b>';
    items.forEach(({ key, label, href, id }) => {
      const a = document.createElement('a');
      a.id = id;
      a.href = href;
      a.textContent = label;
      if (key === activeKey) a.className = 'on';
      rail.appendChild(a);
    });
    const spacer = document.createElement('span');
    spacer.className = 'rail-spacer';
    const signout = document.createElement('a');
    signout.href = 'login_selection.html';
    signout.className = 'rail-signout';
    signout.textContent = 'Sign out';
    rail.append(spacer, signout);
  }

  // ---------- Themed Confirmation Dialog & Toast (replaces browser alert/confirm) ----------
  const ensureToastStack = () => {
    let stack = document.getElementById('app-toast-stack');
    if (!stack) {
      stack = document.createElement('div');
      stack.id = 'app-toast-stack';
      stack.className = 'app-toast-stack';
      stack.setAttribute('aria-live', 'polite');
      document.body.appendChild(stack);
    }
    return stack;
  };

  window.showAppToast = (message, type = 'info', duration = 5000) => {
    const stack = ensureToastStack();
    const toast = document.createElement('div');
    toast.className = `app-toast ${type}`;
    toast.setAttribute('role', type === 'error' ? 'alert' : 'status');

    const text = document.createElement('div');
    text.className = 'app-toast-msg';
    text.textContent = String(message || '');

    const closeBtn = document.createElement('button');
    closeBtn.type = 'button';
    closeBtn.className = 'app-toast-close';
    closeBtn.setAttribute('aria-label', 'Dismiss notification');
    closeBtn.textContent = '×';
    closeBtn.onclick = () => toast.remove();

    toast.append(text, closeBtn);
    stack.appendChild(toast);

    if (duration > 0) {
      setTimeout(() => { if (toast.isConnected) toast.remove(); }, duration);
    }
  };

  window.showAppConfirm = ({ title = 'Confirm', message = '', confirmText = 'Confirm', cancelText = 'Cancel', danger = false, onConfirm } = {}) => {
    document.getElementById('app-confirm-dialog')?.remove();
    const dlg = document.createElement('dialog');
    dlg.id = 'app-confirm-dialog';
    dlg.className = 'app-dialog';

    const h2 = document.createElement('h2');
    h2.textContent = title;
    const p = document.createElement('p');
    p.textContent = message;

    const actions = document.createElement('div');
    actions.className = 'app-dialog-actions';

    const cancelBtn = document.createElement('button');
    cancelBtn.type = 'button';
    cancelBtn.className = 'action-btn secondary';
    cancelBtn.textContent = cancelText;
    cancelBtn.onclick = () => { dlg.close(); dlg.remove(); };

    const okBtn = document.createElement('button');
    okBtn.type = 'button';
    okBtn.className = danger ? 'action-btn danger-btn' : 'action-btn';
    okBtn.textContent = confirmText;
    okBtn.onclick = () => {
      dlg.close();
      dlg.remove();
      if (typeof onConfirm === 'function') onConfirm();
    };

    actions.append(cancelBtn, okBtn);
    dlg.append(h2, p, actions);
    dlg.addEventListener('click', (e) => {
      if (e.target === dlg) { dlg.close(); dlg.remove(); }
    });
    dlg.addEventListener('cancel', () => dlg.remove());

    document.body.appendChild(dlg);
    dlg.showModal();
    cancelBtn.focus();
  };

  // Sign-out confirmation across every page with .rail-signout
  document.querySelectorAll('.rail-signout').forEach((link) => {
    link.addEventListener('click', (e) => {
      e.preventDefault();
      const targetHref = link.getAttribute('href') || 'login_selection.html';
      window.showAppConfirm({
        title: 'Sign out?',
        message: 'You will need to sign in again to continue. Your current round progress in this browser will be cleared.',
        confirmText: 'Yes, sign out',
        cancelText: 'Stay signed in',
        danger: true,
        onConfirm: () => {
          sessionStorage.clear();
          localStorage.removeItem('completed_rounds');
          location.href = targetHref;
        }
      });
    });
  });
})();
