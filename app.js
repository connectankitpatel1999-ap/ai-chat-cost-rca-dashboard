// AI chat -> cost RCA dashboard. Reads window.DEMO_DATA from data/data.js.
// Synthetic Demo Data — recreated for portfolio demonstration.
{
  const D = window.DEMO_DATA;
  const $ = (id) => document.getElementById(id);
  const esc = (v) => String(v ?? '').replace(/[&<>"']/g, (c) => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
  const usd = (n, d = 0) => '$' + Number(n).toLocaleString('en-US', { minimumFractionDigits: d, maximumFractionDigits: d });
  const pct = (n) => (Math.round(n * 10) / 10).toFixed(1) + '%';
  const key = (b) => 'cost_' + b.toLowerCase().replace('/', '_').replace('-', '_');
  const BENCH = D.meta.benchmark_per_min;
  const LABELS = { ai_defect: 'AI defect', creative_change: 'Creative change', needed: 'Needed', unknown: 'Unknown' };
  const LABEL_ORDER = ['ai_defect', 'creative_change', 'needed', 'unknown'];

  const titleOf = Object.fromEntries(D.shows.map((s) => [s.id, s.title]));
  const eps = D.episodes.map((e) => ({
    ...e,
    title: titleOf[e.show_id],
    cpm: e.latest_duration_min ? e.total_cost_usd / e.latest_duration_min : null,
  }));

  const state = { show: '', ep: '', sort: 'total_cost_usd', dir: -1, page: 0 };
  const PAGE = 12;

  // ---------- theme ----------
  $('theme').addEventListener('click', () => {
    const r = document.documentElement;
    const dark = r.dataset.theme ? r.dataset.theme === 'dark' : matchMedia('(prefers-color-scheme: dark)').matches;
    r.dataset.theme = dark ? 'light' : 'dark';
    try { localStorage.setItem('theme', r.dataset.theme); } catch (e) {}
  });

  // ---------- filters ----------
  $('fShow').innerHTML = '<option value="">All shows</option>' +
    D.shows.map((s) => `<option value="${esc(s.id)}">${esc(s.title)} (${esc(s.id)})</option>`).join('');

  function fillEpisodes() {
    const list = eps.filter((e) => !state.show || e.show_id === state.show);
    $('fEp').innerHTML = '<option value="">All episodes</option>' +
      list.map((e) => `<option value="${esc(e.episode_id)}">${esc(e.episode_id)}</option>`).join('');
    $('fEp').value = state.ep;
  }

  const scope = () => eps.filter((e) => (!state.show || e.show_id === state.show) && (!state.ep || e.episode_id === state.ep));

  // ---------- headline (always whole dataset) ----------
  {
    const total = eps.reduce((a, e) => a + e.total_cost_usd, 0);
    const video = eps.reduce((a, e) => a + e[key('Video')], 0);
    const timed = eps.filter((e) => e.cpm !== null);
    const over = timed.filter((e) => e.cpm > BENCH).length;
    $('headline').textContent = `Video drives ${Math.round((100 * video) / total)}% of spend, and ${over} of ${timed.length} episodes run over the ${usd(BENCH)}/min benchmark`;
    $('subline').textContent = `${D.shows.length} shows, ${eps.length} episodes, ${D.regens.length} regeneration requests. Data as of ${D.meta.as_of}.`;
  }

  // ---------- KPIs ----------
  function renderKpis(list) {
    const spend = list.reduce((a, e) => a + e.total_cost_usd, 0);
    const timed = list.filter((e) => e.cpm !== null);
    const mins = timed.reduce((a, e) => a + e.latest_duration_min, 0);
    const cpm = mins ? timed.reduce((a, e) => a + e.total_cost_usd, 0) / mins : 0;
    const over = timed.filter((e) => e.cpm > BENCH).length;
    const regens = list.reduce((a, e) => a + e.regenerations, 0);
    const passed = D.checks.filter((c) => c.status === 'pass').length;
    const k = [
      ['Total spend', usd(spend), `${list.length} episode${list.length === 1 ? '' : 's'}`, ''],
      ['Cost per output minute', mins ? usd(cpm, 2) : '—', `benchmark ${usd(BENCH)}`, mins ? (cpm > BENCH ? 'bad' : 'good') : ''],
      ['Over benchmark', `${over} / ${timed.length}`, list.length - timed.length ? `${list.length - timed.length} missing runtime` : 'episodes with runtime', over ? 'bad' : 'good'],
      ['Regenerations', String(regens), `${(regens / Math.max(1, list.length)).toFixed(1)} per episode`, ''],
      ['Data checks passed', `${passed} / ${D.checks.length}`, `${D.checks.length - passed} warnings`, passed === D.checks.length ? 'good' : ''],
    ];
    $('kpis').innerHTML = k.map(([l, v, s, c]) => `<div class="kpi"><span>${l}</span><b class="${c}">${v}</b><small>${esc(s)}</small></div>`).join('');
  }

  // ---------- cost split ----------
  const topModel = {};
  for (const b of D.buckets) {
    const rows = D.models.filter((m) => m.bucket === b);
    const tot = rows.reduce((a, m) => a + m.cost, 0);
    const top = rows.sort((a, c) => c.cost - a.cost)[0];
    topModel[b] = top ? `${top.model}: ${Math.round((100 * top.cost) / tot)}% of ${b}` : '';
  }
  function renderSplit(list) {
    const vals = D.buckets.map((b) => [b, list.reduce((a, e) => a + e[key(b)], 0)]);
    const tot = vals.reduce((a, [, v]) => a + v, 0) || 1;
    const max = Math.max(...vals.map(([, v]) => v)) || 1;
    $('split').innerHTML = vals.map(([b, v]) => `
      <div class="bar"><span>${esc(b)}</span><div class="track"><div class="fill" style="width:${(100 * v) / max}%"></div></div>
      <span class="val">${pct((100 * v) / tot)}</span><span class="sub">${usd(v)} · ${esc(topModel[b])}</span></div>`).join('');
  }

  // ---------- RCA ----------
  function renderRca(list) {
    const ids = new Set(list.map((e) => e.episode_id));
    const rs = D.regens.filter((r) => ids.has(r.episode_id));
    const n = rs.length || 1;
    const max = Math.max(1, ...LABEL_ORDER.map((l) => rs.filter((r) => r.human_label === l).length));
    $('rca').innerHTML = LABEL_ORDER.map((l) => {
      const c = rs.filter((r) => r.human_label === l).length;
      return `<div class="bar"><span>${LABELS[l]}</span><div class="track"><div class="fill l-${l}" style="width:${(100 * c) / max}%;background:currentColor"></div></div><span class="val">${c} · ${Math.round((100 * c) / n)}%</span></div>`;
    }).join('');
    const agree = rs.filter((r) => r.human_label === r.keyword_label).length;
    $('heuristic').innerHTML = `<b>Why human labels?</b> A keyword rule on the request text agreed with reviewers on only <b>${rs.length ? Math.round((100 * agree) / rs.length) : 0}%</b> of these ${rs.length} requests (${D.meta.heuristic_accuracy_pct}% overall). Artists word requests loosely: "make it angrier" can hide a model defect, and "one more please" says nothing. So the keyword rule was dropped and each regeneration gets a reviewer label.`;
  }

  // ---------- table ----------
  function renderTable(list) {
    const k = state.sort, d = state.dir;
    const rows = [...list].sort((a, b) => {
      const x = a[k], y = b[k];
      if (x === null) return 1; if (y === null) return -1;
      return (typeof x === 'string' ? x.localeCompare(y) : x - y) * d;
    });
    const pages = Math.max(1, Math.ceil(rows.length / PAGE));
    state.page = Math.min(state.page, pages - 1);
    const slice = rows.slice(state.page * PAGE, state.page * PAGE + PAGE);
    $('tbl').tBodies[0].innerHTML = slice.map((e) => `
      <tr data-id="${esc(e.episode_id)}" class="${e.episode_id === state.ep ? 'sel' : ''}" tabindex="0">
        <td>${esc(e.episode_id)}</td><td>${esc(e.title)}</td><td>${esc(e.artist)}</td>
        <td class="num">${e.v1_duration_min.toFixed(2)}</td>
        <td class="num">${e.latest_duration_min === null ? '<span class="muted">missing</span>' : e.latest_duration_min.toFixed(2)}</td>
        <td class="num">${usd(e.total_cost_usd)}</td>
        <td class="num ${e.cpm > BENCH ? 'over' : ''}">${e.cpm === null ? '—' : usd(e.cpm)}</td>
        <td class="num">${e.regenerations}</td></tr>`).join('');
    $('pinfo').textContent = `${rows.length} episodes · page ${state.page + 1} of ${pages}`;
    $('prev').disabled = state.page === 0;
    $('next').disabled = state.page >= pages - 1;
    document.querySelectorAll('#tbl th button').forEach((b) => {
      b.textContent = b.textContent.replace(/ [▲▼]$/, '') + (b.dataset.k === k ? (d > 0 ? ' ▲' : ' ▼') : '');
    });
  }

  // ---------- drill-down ----------
  function renderDrill() {
    const e = eps.find((x) => x.episode_id === state.ep);
    if (!e) {
      $('ddTitle').textContent = 'Chat thread';
      $('dd').innerHTML = '<p class="empty">Pick an episode in the table or the filter to read its chat thread.</p>';
      return;
    }
    const thread = D.chats[e.episode_id] || [];
    const regens = D.regens.filter((r) => r.episode_id === e.episode_id);
    let ri = 0;
    $('ddTitle').textContent = `Chat thread · ${e.episode_id}`;
    const durDelta = e.latest_duration_min === null ? 'latest runtime missing' : `${e.v1_duration_min.toFixed(2)} → ${e.latest_duration_min.toFixed(2)} min`;
    $('dd').innerHTML = `
      <div class="dd-head"><span>Show <b>${esc(e.title)}</b></span><span>Artist <b>${esc(e.artist)}</b></span>
      <span>Runtime <b>${esc(durDelta)}</b></span><span>Spend <b>${usd(e.total_cost_usd)}</b></span>
      <span>$/min <b class="${e.cpm > BENCH ? 'over' : ''}">${e.cpm === null ? '—' : usd(e.cpm)}</b></span></div>
      ${thread.length ? `<div class="thread">${thread.map((m) => {
        let tag = '';
        if (m.role === 'artist') {
          const r = regens[ri++];
          if (r) tag = `<span class="chip l-${esc(r.human_label)}">${LABELS[r.human_label]}</span>` +
            (r.keyword_label !== r.human_label ? `<span>keyword rule said ${LABELS[r.keyword_label]}</span>` : '');
        }
        return `<div class="msg ${m.role}"><div class="meta"><span>${esc(m.who)} · ${esc(m.ts)}</span>${tag}</div>${esc(m.text)}</div>`;
      }).join('')}</div>` : '<p class="empty">No regeneration requests for this episode: it was approved on the first pass.</p>'}`;
  }

  // ---------- health ----------
  {
    const pass = D.checks.filter((c) => c.status === 'pass').length;
    $('asof').textContent = `Automated checks run at ${D.meta.as_of} across generations, chats, runtime and the credit ledger.`;
    $('score').innerHTML = `<span><b style="color:var(--green)">${pass}</b>passed</span><span><b style="color:var(--amber)">${D.checks.length - pass}</b>warnings</span>`;
    $('checks').innerHTML = D.checks.map((c) => `<li><span class="dot ${c.status}" aria-label="${c.status}">${c.status === 'pass' ? '✓' : '!'}</span>
      <div><b>${esc(c.check)}</b><span>${esc(c.detail)}</span></div></li>`).join('');
  }

  // ---------- wiring ----------
  function render() {
    const list = scope();
    renderKpis(list); renderSplit(list); renderRca(list); renderTable(state.ep ? eps.filter((e) => !state.show || e.show_id === state.show) : list); renderDrill();
  }
  function selectEp(id) {
    state.ep = id;
    if (id && !state.show) state.show = eps.find((e) => e.episode_id === id).show_id;
    $('fShow').value = state.show; fillEpisodes(); render();
  }
  $('fShow').addEventListener('change', (ev) => { state.show = ev.target.value; state.ep = ''; state.page = 0; fillEpisodes(); render(); });
  $('fEp').addEventListener('change', (ev) => selectEp(ev.target.value));
  $('reset').addEventListener('click', () => { Object.assign(state, { show: '', ep: '', page: 0 }); $('fShow').value = ''; fillEpisodes(); render(); });
  $('prev').addEventListener('click', () => { state.page--; render(); });
  $('next').addEventListener('click', () => { state.page++; render(); });
  document.querySelectorAll('#tbl th button').forEach((b) => b.addEventListener('click', () => {
    state.dir = state.sort === b.dataset.k ? -state.dir : (b.dataset.k.match(/id|title|artist/) ? 1 : -1);
    state.sort = b.dataset.k; render();
  }));
  const tb = $('tbl').tBodies[0];
  tb.addEventListener('click', (ev) => { const tr = ev.target.closest('tr'); if (tr) selectEp(tr.dataset.id); });
  tb.addEventListener('keydown', (ev) => { if (ev.key === 'Enter') { const tr = ev.target.closest('tr'); if (tr) selectEp(tr.dataset.id); } });

  addEventListener('claude:export', (ev) => ev.detail.setRows('#tbl', scope().map((e) => ({
    Episode: e.episode_id, Show: e.title, Artist: e.artist, 'V1 min': e.v1_duration_min,
    'Latest min': e.latest_duration_min ?? 'missing', Spend: e.total_cost_usd, '$ / min': e.cpm === null ? '' : e.cpm.toFixed(2), Regens: e.regenerations,
  }))));

  fillEpisodes();
  render();
}
