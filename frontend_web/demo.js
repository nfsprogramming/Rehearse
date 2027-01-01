// Clearly labelled sample discussion, sample report, and interview studio wrapper.
// Nothing here is saved or scored.
(() => {
  const $ = id => document.getElementById(id);
  const el = (tag, cls, text) => {
    const n = document.createElement(tag);
    n.className = cls || '';
    if (text) n.textContent = text;
    return n;
  };

  // Interviewer studio frame (only shown on interview views: text, audio, video)
  const avatar = $('avatar-container');
  if (avatar) {
    const studio = el('div', 'studio');
    avatar.before(studio);
    const bars = el('div', 'bars');
    for (let i = 0; i < 14; i++) bars.append(el('span'));
    const hear = el('button', 'action-btn secondary', 'Hear the question');
    hear.type = 'button';
    hear.onclick = () => speak($('current-question-text').textContent);
    studio.append(avatar, bars, el('div', 'plate', 'AI interviewer'), hear);
    setInterval(() => studio.classList.toggle('speaking', !!window.speechSynthesis?.speaking), 200);
  }

  // Sample group discussion
  const talk = [
    ['Moderator', 'Topic: should companies let people work from home?', 'ai'],
    ['Rohan', 'I support it. People save hours of travel and can put that time into focused work.', 'ai'],
    ['Meera', 'I disagree in part. New joiners learn faster by sitting close to experienced teammates.', 'ai'],
    ['You (sample)', 'Both points matter. A hybrid week keeps focus days at home and learning days together.', 'user'],
    ['Rohan', 'That works well if teams agree on shared office days in advance.', 'ai'],
    ['Coach note', 'Strong move: you connected both views and proposed a concrete compromise. Next time, add one example.', 'note']
  ];
  let timers = [];
  const stop = () => {
    timers.forEach(clearTimeout);
    timers = [];
    $('gd-chat-container')?.classList.remove('sample');
  };

  const playBtn = $('gd-sample-btn');
  if (playBtn) {
    playBtn.addEventListener('click', () => {
      stop();
      const box = $('gd-chat-container');
      box.classList.remove('hidden');
      box.classList.add('sample');
      $('gd-messages').replaceChildren(el('p', 'ribbon', 'Sample discussion — not scored'));
      talk.forEach((m, i) => timers.push(setTimeout(() => appendGDMessage(...m), i * 500)));
    });
  }
  $('gd-start-btn')?.addEventListener('click', stop);

  // Sample report
  const sampleBtn = $('sample-report-btn');
  if (sampleBtn) {
    sampleBtn.addEventListener('click', () => {
      const values = {
        'rep-comm': '82/100',
        'rep-tech': '74/100',
        'rep-conf': '78/100',
        'rep-face': '70/100',
        'rep-eye': '85/100',
        'rep-stress': 'Low',
        'overall-badge': 'SAMPLE',
        'rep-feedback': 'Clear opening and a concrete example. End with the measurable result so the impact is easy to remember.'
      };
      Object.entries(values).forEach(([id, v]) => { if ($(id)) $(id).textContent = v; });
      $('report-next-btn')?.classList.add('hidden');
      $('report-modal').classList.remove('hidden');
      $('report-modal').classList.add('visible');
      if (window.Chart) {
        window.reportChartInstance?.destroy();
        window.reportChartInstance = new Chart($('reportChart'), {
          type: 'radar',
          data: {
            labels: ['Communication', 'Technical', 'Confidence', 'Expressions', 'Eye contact'],
            datasets: [{
              label: 'Sample scores',
              data: [82, 74, 78, 70, 85],
              borderColor: '#F0A45A',
              backgroundColor: 'rgba(240, 164, 90, 0.2)',
              pointBackgroundColor: '#F0A45A'
            }]
          },
          options: {
            scales: {
              r: {
                min: 0,
                max: 100,
                grid: { color: '#263442' },
                angleLines: { color: '#263442' },
                pointLabels: { color: '#96A6B5' }
              }
            },
            plugins: { legend: { display: false } }
          }
        });
      }
    });
  }

  if (new URLSearchParams(location.search).get('demo') === 'gd') {
    setTimeout(() => playBtn?.click(), 250);
  }
})();
