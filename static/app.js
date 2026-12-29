/* SankalpOS — Unified 3-Engine Fusion UI Controller */
(() => {
  'use strict';

  const S = { ov: null, cards: [], cardIdx: 0, energy: 'medium', timerSec: 1500, elapsed: 0, tid: null, mr: null };
  const $ = (id) => document.getElementById(id);
  const esc = (s) => String(s ?? '').replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;');
  const toast = (m) => { const el = document.createElement('div'); el.className = 'toast'; el.textContent = m; $('toasts').appendChild(el); setTimeout(() => el.remove(), 3200); };
  async function api(u, opts = {}) {
    const r = await fetch(u, opts);
    const d = await r.json();
    if (!r.ok) throw new Error(d.error || d.detail || `HTTP ${r.status}`);
    return d;
  }

  function switchView(v) {
    document.querySelectorAll('.nav-item').forEach((b) => b.classList.toggle('active', b.dataset.v === v));
    document.querySelectorAll('.view').forEach((el) => el.classList.toggle('active', el.id === `v-${v}`));
  }

  function drawDecay(curve) {
    const W = 500, H = 200, pad = 28;
    const xy = (i, v) => `${(pad + (i / Math.max(1, curve.length - 1)) * (W - pad * 2)).toFixed(1)},${(H - pad - (v / 100) * (H - pad * 2)).toFixed(1)}`;
    const a = curve.map((p, i) => xy(i, p.skip_pct)).join(' ');
    const b = curve.map((p, i) => xy(i, p.review_pct)).join(' ');
    $('decaySvg').innerHTML = `
      <line x1="${pad}" y1="${H-pad}" x2="${W-pad}" y2="${H-pad}" stroke="var(--border-s)"/>
      <polyline fill="none" stroke="var(--saf)" stroke-width="3" points="${a}"/>
      <polyline fill="none" stroke="var(--ok)" stroke-width="2.5" stroke-dasharray="5 3" points="${b}"/>
      <text x="${pad}" y="16" font-size="11" fill="var(--saf)" font-family="JetBrains Mono">Skip Decay %</text>
      <text x="${W-pad}" y="16" text-anchor="end" font-size="11" fill="var(--ok)" font-family="JetBrains Mono">SM-2 Reinforced %</text>`;
  }

  function drawRadar(axes) {
    const cx = 170, cy = 105, r = 68;
    const pts = axes.map((a, i) => {
      const ang = (i / axes.length) * Math.PI * 2 - Math.PI / 2;
      const rr = (a.score / 100) * r;
      return `${(cx + Math.cos(ang) * rr).toFixed(1)},${(cy + Math.sin(ang) * rr).toFixed(1)}`;
    }).join(' ');
    const spokes = axes.map((a, i) => {
      const ang = (i / axes.length) * Math.PI * 2 - Math.PI / 2;
      return `<line x1="${cx}" y1="${cy}" x2="${(cx + Math.cos(ang) * r).toFixed(1)}" y2="${(cy + Math.sin(ang) * r).toFixed(1)}" stroke="var(--border-s)"/>
              <text x="${(cx + Math.cos(ang) * (r + 24)).toFixed(1)}" y="${(cy + Math.sin(ang) * (r + 16)).toFixed(1)}" text-anchor="middle" font-size="10" fill="var(--ink)" font-family="JetBrains Mono">${esc(a.label)} ${a.score}%</text>`;
    }).join('');
    $('radarSvg').innerHTML = `<circle cx="${cx}" cy="${cy}" r="${r}" fill="none" stroke="var(--border)"/><circle cx="${cx}" cy="${cy}" r="${r*0.5}" fill="none" stroke="var(--border)" stroke-dasharray="3 3"/>${spokes}<polygon points="${pts}" fill="var(--pri)" fill-opacity="0.24" stroke="var(--pri)" stroke-width="2.5"/>`;
  }

  function renderAll() {
    const ov = S.ov;
    const plan = ov.plan;
    const sr = plan.sprint_recommendation || {};
    $('sideXp').textContent = ov.kpis.xp;
    $('sideStreak').textContent = `${ov.kpis.streak_days}d`;
    $('dueBadge').textContent = (plan.decay.cliff_cards || []).length;
    $('taskBadge').textContent = (plan.momentum.sequence || []).length;
    $('gapBadge').textContent = `Gap ${plan.radar.gap} pts`;

    $('planKpis').innerHTML = `
      <div class="kpi saf"><small>Urgent Memory Cliff</small><strong>${esc(sr.cliff_card ? sr.cliff_card.recall_7d_pct + '% in 7d' : 'Strong')}</strong><span class="muted small">${esc(sr.cliff_card ? sr.cliff_card.front.slice(0, 42) + '…' : 'All cards healthy')}</span></div>
      <div class="kpi"><small>Weakest BKT Blindspot</small><strong>${esc(sr.target_blindspot?.label || '—')} (${sr.target_blindspot?.score ?? 0}%)</strong><span class="muted small">Recommended Boss Drill target</span></div>
      <div class="kpi ok"><small>Next Quick-Win Task</small><strong>${esc(sr.first_task ? sr.first_task.estimate_min + ' min sprint' : 'Clear')}</strong><span class="muted small">${esc(sr.first_task ? sr.first_task.title.slice(0, 44) : 'Queue clear')}</span></div>`;

    drawDecay(plan.decay.curve || []);
    drawRadar(plan.radar.axes || []);

    $('distillSubj').innerHTML = (ov.subjects || []).map((s) => `<option value="${esc(s.id)}">${esc(s.name)}</option>`).join('');
    $('notesList').innerHTML = (ov.notes || []).map((n) => `
      <div class="note-item">
        <div class="row-between"><strong>${esc(n.title)}</strong><span class="pill">${esc(n.subject_name)}</span></div>
        <p class="small" style="margin:6px 0;">${esc(n.summary)}</p>
        <div class="row">
          <button class="btn sec" style="padding:4px 10px;font-size:12px;" data-tr="${esc(n.id)}">Translate</button>
          <button class="btn sec" style="padding:4px 10px;font-size:12px;" data-sp="${esc(n.id)}">♪ Listen</button>
        </div>
        <div class="small muted" id="nt-${esc(n.id)}" style="margin-top:6px;"></div>
      </div>`).join('');

    $('notesList').querySelectorAll('[data-tr]').forEach((b) => b.onclick = async () => {
      const n = ov.notes.find((x) => x.id === b.dataset.tr);
      try {
        const r = await api('/api/ai/translate', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: n.summary, target_language_code: $('langSel').value }) });
        $(`nt-${n.id}`).textContent = `${r.language}: ${r.translated_text}`;
      } catch (e) { toast(e.message); }
    });
    $('notesList').querySelectorAll('[data-sp]').forEach((b) => b.onclick = async () => {
      const n = ov.notes.find((x) => x.id === b.dataset.sp);
      try {
        const r = await api('/api/ai/speak', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ text: n.summary, language_code: 'en-IN', speaker: 'shubh' }) });
        const a = $('ttsAudio'); a.classList.remove('hidden'); a.src = `data:audio/wav;base64,${r.audio_base64}`; a.play().catch(() => {});
        toast(r.cache_hit ? 'Instant audio cache hit!' : 'Synthesized & cached via Bulbul v3');
      } catch (e) { toast(e.message); }
    });

    S.cards = plan.decay.all_cards || [];
    renderCard();

    $('queueList').innerHTML = (plan.momentum.sequence || []).map((t, i) => `
      <div class="task-item">
        <div class="row-between">
          <div><span class="pill">#${i + 1} · ${t.momentum_score}</span> <strong style="margin-left:6px;">${esc(t.title)}</strong></div>
          <div class="row"><span class="mono small muted">${t.estimate_min}m</span><button class="btn sec" style="padding:4px 10px;font-size:12px;" data-done="${esc(t.id)}">Done</button><button class="btn sec" style="padding:4px 9px;font-size:12px;" data-del="${esc(t.id)}">×</button></div>
        </div>
        ${t.starter_step ? `<div class="small muted" style="margin-top:4px;">90s start: ${esc(t.starter_step)}</div>` : ''}
      </div>`).join('') || `<div class="muted small">All tasks complete!</div>`;

    $('queueList').querySelectorAll('[data-done]').forEach((b) => b.onclick = async () => {
      await api(`/api/tasks/${b.dataset.done}`, { method: 'PATCH', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ status: 'done' }) });
      toast('Task done (+25 XP)!'); refresh();
    });
    $('queueList').querySelectorAll('[data-del]').forEach((b) => b.onclick = async () => {
      await api(`/api/tasks/${b.dataset.del}`, { method: 'DELETE' }); refresh();
    });
  }

  function renderCard() {
    if (!S.cards.length) return;
    if (S.cardIdx >= S.cards.length) S.cardIdx = 0;
    const c = S.cards[S.cardIdx];
    $('cardSubj').textContent = c.subject_name || 'Card';
    $('cardRecall').textContent = `7d recall: ${c.recall_7d_pct}%`;
    $('cardFront').textContent = c.front;
    $('cardBack').textContent = c.back;
    $('cardMeta').textContent = `Stability ${c.stability_days}d · Ease ${Number(c.ease).toFixed(2)}`;
    $('flashCard').classList.remove('flipped');
  }

  async function refresh() {
    S.ov = await api('/api/overview');
    if (S.energy !== 'medium') S.ov.plan = await api(`/api/fusion/battle-plan?energy=${S.energy}`);
    renderAll();
  }

  function renderTimer() {
    $('timerDisplay').textContent = `${String(Math.floor(S.timerSec / 60)).padStart(2, '0')}:${String(S.timerSec % 60).padStart(2, '0')}`;
  }

  document.addEventListener('DOMContentLoaded', async () => {
    document.querySelectorAll('.nav-item').forEach((b) => b.onclick = () => switchView(b.dataset.v));
    $('themeBtn').onclick = () => {
      const next = document.documentElement.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
      document.documentElement.setAttribute('data-theme', next);
      $('themeBtn').textContent = next === 'dark' ? '☀' : '☾';
    };
    $('energySel').onchange = (e) => { S.energy = e.target.value; refresh(); };

    $('genDrillBtn').onclick = async () => {
      $('drillOut').textContent = 'Generating targeted drill via Sarvam 105B…';
      try {
        const sr = S.ov.plan.sprint_recommendation;
        const r = await api('/api/ai/drill', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ weak_axis: sr.target_blindspot?.label || 'Speaking', cliff_concept: sr.cliff_card?.front || '' }) });
        $('drillOut').innerHTML = `<div style="white-space:pre-wrap;color:var(--ink);">${esc(r.drill)}</div>`;
      } catch (e) { $('drillOut').textContent = e.message; }
    };

    $('distillBtn').onclick = async () => {
      try {
        const r = await api('/api/ai/distill', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ subject_id: $('distillSubj').value, title: $('distillTitle').value || 'Study Note', raw_text: $('distillRaw').value }) });
        $('distillOut').innerHTML = `<div class="card card-body"><strong>${esc(r.title)}</strong> <span class="pill ok">+${r.cards_created} cards</span><p>${esc(r.summary)}</p><div class="small muted"><b>Feynman:</b> ${esc(r.feynman)}</div></div>`;
        $('distillTitle').value = ''; $('distillRaw').value = '';
        toast('Distilled + cards & task saved!'); refresh();
      } catch (e) { toast(e.message); }
    };

    $('micBtn').onclick = async () => {
      if (S.mr && S.mr.state === 'recording') { S.mr.stop(); return; }
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      const mr = new MediaRecorder(stream); S.mr = mr; const chunks = [];
      $('micBtn').textContent = '⏹ Stop';
      mr.ondataavailable = (e) => e.data.size && chunks.push(e.data);
      mr.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop()); $('micBtn').textContent = '🎙 Dictate';
        const fd = new FormData(); fd.append('file', new Blob(chunks, { type: mr.mimeType || 'audio/webm' }), 'note.webm');
        const r = await api('/api/ai/dictate', { method: 'POST', body: fd });
        $('distillRaw').value = ($('distillRaw').value + ' ' + r.transcript).trim();
        toast('Transcribed via Saaras!');
      };
      mr.start();
    };

    $('flashCard').onclick = () => $('flashCard').classList.toggle('flipped');
    document.querySelectorAll('.rate').forEach((b) => b.onclick = async () => {
      const c = S.cards[S.cardIdx]; if (!c) return;
      await api(`/api/flashcards/${c.id}/review`, { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ quality: Number(b.dataset.q) }) });
      S.cardIdx++; toast('Scheduled via SM-2!'); refresh();
    });

    $('taskForm').onsubmit = async (e) => {
      e.preventDefault();
      await api('/api/tasks', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ title: $('tTitle').value, estimate_min: Number($('tMin').value), energy: $('tEnergy').value }) });
      $('tTitle').value = ''; toast('Added to Momentum Queue!'); refresh();
    };

    $('ragForm').onsubmit = async (e) => {
      e.preventDefault();
      const q = $('ragInput').value.trim(); if (!q) return;
      $('ragInput').value = '';
      $('ragLog').innerHTML += `<div class="msg u">${esc(q)}</div>`;
      try {
        const r = await api('/api/ai/ask', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ question: q }) });
        $('ragLog').innerHTML += `<div class="msg a">${esc(r.answer).replace(/\n/g, '<br/>')}</div>`;
      } catch (err) { toast(err.message); }
      $('ragLog').scrollTop = $('ragLog').scrollHeight;
    };

    document.querySelectorAll('[data-sec]').forEach((b) => b.onclick = () => { clearInterval(S.tid); S.tid = null; S.timerSec = Number(b.dataset.sec); S.elapsed = 0; $('timerToggle').textContent = 'Start'; renderTimer(); });
    $('timerToggle').onclick = () => {
      if (S.tid) { clearInterval(S.tid); S.tid = null; $('timerToggle').textContent = 'Resume'; }
      else { $('timerToggle').textContent = 'Pause'; S.tid = setInterval(() => { if (S.timerSec > 0) { S.timerSec--; S.elapsed++; renderTimer(); } else { clearInterval(S.tid); S.tid = null; toast('Sprint complete!'); } }, 1000); }
    };
    $('timerReset').onclick = () => { clearInterval(S.tid); S.tid = null; S.timerSec = 1500; S.elapsed = 0; $('timerToggle').textContent = 'Start'; renderTimer(); };
    $('timerLog').onclick = async () => { const m = Math.max(1, Math.round(S.elapsed / 60) || 25); await api('/api/sessions', { method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ minutes: m }) }); S.elapsed = 0; toast(`Logged ${m}m (+${m * 2} XP)!`); refresh(); };

    const openCmd = () => { $('cmdModal').classList.remove('hidden'); $('cmdInput').focus(); };
    $('cmdOpenBtn').onclick = openCmd;
    document.addEventListener('keydown', (e) => {
      if ((e.metaKey || e.ctrlKey) && e.key.toLowerCase() === 'k') { e.preventDefault(); openCmd(); }
      if (e.key === 'Escape') $('cmdModal').classList.add('hidden');
    });
    $('cmdInput').oninput = async (e) => {
      const q = e.target.value.trim(); if (!q) { $('cmdRes').innerHTML = ''; return; }
      const r = await api(`/api/search?q=${encodeURIComponent(q)}`);
      $('cmdRes').innerHTML = (r.results || []).map((h) => `<button class="cmd-hit"><span><strong>${esc(h.title)}</strong></span><span class="pill">${esc(h.kind)}</span></button>`).join('') || '<div class="muted small" style="padding:10px;">No matches.</div>';
    };

    try {
      const h = await api('/api/health');
      $('keyDot').className = `dot ${h.key_configured ? 'ok' : ''}`;
      $('keyText').textContent = h.key_configured ? 'Sarvam Ready' : 'Key Missing';
    } catch {}
    renderTimer();
    await refresh();
  });
})();
