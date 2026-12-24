// =====================================================
// ADS COMMAND CENTER — Aplicação principal
// Orquestra fetch de overview/channels/campaigns/insights/funnel
// e renderiza tudo. Sem framework, ES2020 puro.
// =====================================================

;(function () {
const App = window.App || (window.App = {});

const state = {
  preset: '7d',
  start: null,
  end: null,
  campaigns: [],
  campaignSort: { key: 'cost', dir: 'desc' },
  channelMetric: 'cost',
};

// ---------- Utilidades de período ----------

function setPreset(preset) {
  state.preset = preset;
  document.querySelectorAll('#period-tabs button').forEach((btn) => {
    btn.classList.toggle('active', btn.dataset.preset === preset);
  });
}

function periodQS() {
  const qs = new URLSearchParams();
  if (state.preset === 'custom' && state.start && state.end) {
    qs.set('start', state.start);
    qs.set('end', state.end);
    qs.set('preset', 'custom');
  } else {
    qs.set('preset', state.preset);
  }
  return qs.toString();
}

// ---------- Renderers ----------

function renderHero(payload) {
  const { health, summary_sentence, alerts } = payload;
  App.animations.setScoreRing(health.score);
  App.animations.setScoreBars(health.components);

  const status = document.getElementById('score-status');
  status.classList.remove('saudavel', 'atencao', 'critico');
  status.classList.add(health.status);
  const labelMap = { saudavel: 'Saudável', atencao: 'Em atenção', critico: 'Crítico' };
  status.textContent = labelMap[health.status];

  document.getElementById('summary-sentence').textContent = summary_sentence;

  const alertsHost = document.getElementById('alerts');
  alertsHost.innerHTML = '';
  if (!alerts || !alerts.length) {
    alertsHost.innerHTML = '<div class="alert info"><span class="alert-dot"></span><div class="alert-body"><strong>Tudo nos eixos</strong>Nenhum desvio significativo detectado vs período anterior.</div></div>';
    return;
  }
  alerts.forEach((a) => {
    const el = document.createElement('div');
    el.className = `alert ${a.level}`;
    el.innerHTML = `
      <span class="alert-dot"></span>
      <div class="alert-body"><strong>${a.title}</strong>${a.message}</div>
    `;
    alertsHost.appendChild(el);
  });
}

function renderKPIs(payload) {
  const c = payload.combined;
  const cmp = payload.comparison;
  App.animations.setKpi(document.getElementById('kpi-cost'), c.cost, 'money');
  App.animations.setKpi(document.getElementById('kpi-leads'), c.conversions, 'int');
  App.animations.setKpi(document.getElementById('kpi-cpl'), c.cpl, 'money');
  App.animations.setKpi(document.getElementById('kpi-ctr'), c.ctr, 'percent');
  App.animations.setKpi(document.getElementById('kpi-clicks'), c.clicks, 'int');
  App.animations.setKpi(document.getElementById('kpi-impressions'), c.impressions, 'int');

  App.animations.setDelta(document.getElementById('delta-cost'), cmp.cost);
  App.animations.setDelta(document.getElementById('delta-leads'), cmp.conversions);
  App.animations.setDelta(document.getElementById('delta-cpl'), cmp.cpl, { inverse: true });
  App.animations.setDelta(document.getElementById('delta-ctr'), cmp.ctr);
  App.animations.setDelta(document.getElementById('delta-clicks'), cmp.clicks);
  App.animations.setDelta(document.getElementById('delta-impressions'), cmp.impressions);
}

function renderFunnel(payload) {
  const host = document.getElementById('funnel');
  host.innerHTML = '';
  const stages = payload.funnel.stages;
  const max = Math.max(...stages.map((s) => s.value), 1);
  stages.forEach((s) => {
    const isBottleneck = payload.funnel.bottleneck === s.key;
    const widthPct = (s.value / max) * 100;
    const row = document.createElement('div');
    row.className = `funnel-stage ${isBottleneck ? 'bottleneck' : ''}`;
    row.dataset.key = s.key;
    const rate = s.rate_from_prev !== null
      ? `<span class="funnel-rate">${s.rate_from_prev.toFixed(1).replace('.', ',')}%</span>`
      : '';
    const bottleneckTag = isBottleneck
      ? '<span class="funnel-bottleneck-tag">gargalo</span>'
      : '';
    row.innerHTML = `
      <span class="label">${s.label}</span>
      <div class="funnel-bar"><span style="width:0%"></span></div>
      <div class="funnel-meta">
        <span class="funnel-value">${App.fmt.int(s.value)}</span>
        ${rate}
      </div>
      ${bottleneckTag}
    `;
    host.appendChild(row);
    requestAnimationFrame(() => {
      row.querySelector('.funnel-bar > span').style.width = `${widthPct}%`;
    });
  });
}

function renderChannelsCompare(payload) {
  const host = document.getElementById('channels-compare');
  const g = payload.google;
  const m = payload.meta;
  const winner =
    (g.cpl && m.cpl) ? (g.cpl < m.cpl ? 'google' : 'meta') :
    (g.conversions > m.conversions ? 'google' :
     m.conversions > g.conversions ? 'meta' : null);

  const block = (data, label, kind) => `
    <div class="channel-block ${kind} ${winner === kind ? 'winner' : ''}">
      <div class="channel-head">
        <span class="channel-dot"></span>
        ${label}
        ${winner === kind ? '<span class="channel-tag">★ MELHOR</span>' : ''}
      </div>
      <div class="channel-stats">
        <div class="channel-stat"><div class="ck">Investido</div><div class="cv">${App.fmt.money(data.cost)}</div></div>
        <div class="channel-stat"><div class="ck">Leads</div><div class="cv">${App.fmt.int(data.conversions)}</div></div>
        <div class="channel-stat"><div class="ck">CPL</div><div class="cv">${App.fmt.money(data.cpl)}</div></div>
        <div class="channel-stat"><div class="ck">CTR</div><div class="cv">${App.fmt.percent(data.ctr)}</div></div>
        <div class="channel-stat"><div class="ck">Cliques</div><div class="cv">${App.fmt.int(data.clicks)}</div></div>
        <div class="channel-stat"><div class="ck">Impressões</div><div class="cv">${App.fmt.int(data.impressions)}</div></div>
        ${kind === 'meta' ? `<div class="channel-stat"><div class="ck">Frequência</div><div class="cv">${(data.frequency || 0).toFixed(2).replace('.', ',')}×</div></div>` : ''}
      </div>
    </div>
  `;
  host.innerHTML = block(g, 'Google Ads', 'google') + block(m, 'Meta Ads', 'meta');
}

async function loadChannels() {
  try {
    const data = await App.api(`/api/channels?${periodQS()}`);
    const canvas = document.getElementById('channels-canvas');
    App.charts.channelsLine(canvas, data.google, data.meta, state.channelMetric);
  } catch (e) {
    console.warn('channels load error', e);
  }
}

function renderInsights(items) {
  const host = document.getElementById('insights-grid');
  host.innerHTML = '';
  if (!items || !items.length) {
    host.innerHTML = '<div class="empty">Insights serão gerados assim que houver dados suficientes.</div>';
    return;
  }
  const iconSvg = {
    trophy: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M8 21h8M12 17v4M7 4h10v5a5 5 0 01-10 0V4zM5 6H3a2 2 0 002 4h0M19 6h2a2 2 0 01-2 4h0"/></svg>',
    alert: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M12 9v4M12 17h.01M10.29 3.86L1.82 18a2 2 0 001.71 3h16.94a2 2 0 001.71-3L13.71 3.86a2 2 0 00-3.42 0z"/></svg>',
    clock: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><circle cx="12" cy="12" r="10"/><path d="M12 6v6l4 2"/></svg>',
    trending: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 17l6-6 4 4 8-8M14 7h7v7"/></svg>',
    chart: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M3 3v18h18M7 14l4-4 4 4 5-5"/></svg>',
    lightbulb: '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="2"><path d="M9 18h6M10 22h4M12 2a7 7 0 00-4 12.74V17a1 1 0 001 1h6a1 1 0 001-1v-2.26A7 7 0 0012 2z"/></svg>',
  };
  items.forEach((it, idx) => {
    const el = document.createElement('div');
    el.className = 'insight fade-in';
    el.style.animationDelay = `${idx * 60}ms`;
    el.innerHTML = `
      <div class="insight-icon">${iconSvg[it.icon] || iconSvg.lightbulb}</div>
      <div>
        <div class="insight-title">${it.title}</div>
        <div class="insight-body">${it.body}</div>
      </div>
    `;
    host.appendChild(el);
  });
}

async function loadInsights() {
  try {
    const data = await App.api(`/api/insights?${periodQS()}`);
    renderInsights(data.insights);
  } catch (e) {
    console.warn('insights load error', e);
  }
}

// ---------- Público / Audiência ----------

function renderAudienceBars(hostId, items) {
  const host = document.getElementById(hostId);
  if (!host) return;
  host.innerHTML = '';
  if (!items || !items.length) {
    host.innerHTML = '<div class="empty small">Sem dados de público no período.</div>';
    return;
  }
  const max = Math.max(...items.map((i) => i.cost), 1);
  items.forEach((it) => {
    const w = (it.cost / max) * 100;
    const row = document.createElement('div');
    row.className = 'aud-bar-row';
    row.innerHTML = `
      <span class="aud-bar-label">${it.label}</span>
      <div class="aud-bar-track"><span style="width:0%"></span></div>
      <span class="aud-bar-val">${App.fmt.money(it.cost)} <em>${(it.pct ?? 0).toFixed(1).replace('.', ',')}%</em></span>
    `;
    host.appendChild(row);
    requestAnimationFrame(() => {
      row.querySelector('.aud-bar-track > span').style.width = `${w}%`;
    });
  });
}

function renderAudienceDonut(canvasId, legendId, items) {
  const canvas = document.getElementById(canvasId);
  const legend = document.getElementById(legendId);
  if (!canvas || !legend) return;
  const colors = App.charts.donut(canvas, items) || App.charts.DONUT_PALETTE;
  legend.innerHTML = '';
  if (!items || !items.length) {
    legend.innerHTML = '<div class="empty small">Sem dados.</div>';
    return;
  }
  items.forEach((it, i) => {
    const row = document.createElement('div');
    row.className = 'legend-row';
    row.innerHTML = `
      <span class="legend-dot" style="background:${colors[i % colors.length]}"></span>
      <span class="legend-name">${it.label}</span>
      <span class="legend-pct">${(it.pct ?? 0).toFixed(1).replace('.', ',')}%</span>
    `;
    legend.appendChild(row);
  });
}

async function loadAudience() {
  try {
    const data = await App.api(`/api/audience?${periodQS()}`);
    renderAudienceBars('audience-age', data.age);
    renderAudienceBars('audience-region', data.region);
    renderAudienceDonut('donut-gender', 'legend-gender', data.gender);
    renderAudienceDonut('donut-platform', 'legend-platform', data.platform);
    renderAudienceDonut('donut-device', 'legend-device', data.device);
  } catch (e) {
    console.warn('audience load error', e);
  }
}

// ---------- Campanhas ----------

function applyCampaignFilters(rows) {
  const search = document.getElementById('filter-search').value.trim().toLowerCase();
  const platform = document.getElementById('filter-platform').value;
  const status = document.getElementById('filter-status').value;
  return rows.filter((c) => {
    if (search && !(c.name || '').toLowerCase().includes(search)) return false;
    if (platform !== 'all' && c.platform !== platform) return false;
    if (status !== 'all') {
      const s = String(c.status || '').toUpperCase();
      if (status === 'ENABLED' && !['ENABLED', 'ACTIVE'].includes(s)) return false;
      if (status === 'PAUSED' && s !== 'PAUSED' && !s.startsWith('CAMPAIGN_PAUSED')) return false;
      if (status === 'REMOVED' && !['REMOVED', 'DELETED', 'ARCHIVED'].includes(s)) return false;
    }
    return true;
  });
}

function sortCampaigns(rows) {
  const { key, dir } = state.campaignSort;
  const m = dir === 'asc' ? 1 : -1;
  return [...rows].sort((a, b) => {
    const av = a[key];
    const bv = b[key];
    if (typeof av === 'number') return (av - bv) * m;
    return String(av || '').localeCompare(String(bv || '')) * m;
  });
}

function renderCampaigns() {
  const tbody = document.getElementById('campaigns-tbody');
  tbody.innerHTML = '';
  const filtered = sortCampaigns(applyCampaignFilters(state.campaigns));
  if (!filtered.length) {
    tbody.innerHTML = '<tr><td colspan="9" class="empty">Nenhuma campanha encontrada para os filtros atuais.</td></tr>';
    return;
  }
  filtered.forEach((c) => {
    const sb = App.statusBadge(c.status);
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${c.name}</td>
      <td>${App.platformPill(c.platform)}</td>
      <td><span class="status-badge ${sb.cls}">${sb.label}</span></td>
      <td class="num">${App.fmt.money(c.cost)}</td>
      <td class="num">${App.fmt.int(c.conversions)}</td>
      <td class="num">${c.cpl ? App.fmt.money(c.cpl) : '—'}</td>
      <td class="num">${App.fmt.percent(c.ctr)}</td>
      <td class="num">${c.frequency ? c.frequency.toFixed(2).replace('.', ',') + '×' : '—'}</td>
      <td class="num">${App.fmt.int(c.impressions)}</td>
    `;
    tbody.appendChild(tr);
  });

  // marca seta no header
  document.querySelectorAll('#campaigns-table th').forEach((th) => {
    th.classList.remove('sort-asc', 'sort-desc');
    if (th.dataset.sort === state.campaignSort.key) {
      th.classList.add(state.campaignSort.dir === 'asc' ? 'sort-asc' : 'sort-desc');
    }
  });
}

async function loadCampaigns() {
  try {
    const data = await App.api(`/api/campaigns?${periodQS()}`);
    state.campaigns = data.campaigns || [];
    renderCampaigns();
  } catch (e) {
    console.warn('campaigns load error', e);
  }
}

// ---------- CTWA: origem de campanha ----------

function renderCtwa(data) {
  const anuncios = data.anuncios || [];
  const t = data.totais || {};
  const resumo = document.getElementById('ctwa-summary');
  const tbody = document.getElementById('ctwa-tbody');
  const nota = document.getElementById('ctwa-note');

  const tiles = [
    ['Investido', App.fmt.money(t.investido || 0)],
    ['Cliques', App.fmt.int(t.cliques || 0)],
    ['Pessoas únicas', App.fmt.int(t.pessoas || 0)],
    ['Viraram cliente', App.fmt.int(t.clientes || 0)],
    ['Faturamento', App.fmt.money(t.receita || 0)],
    ['ROI', t.roi === null || t.roi === undefined ? '—' : `${t.roi.toFixed(1).replace('.', ',')}%`],
  ];
  resumo.innerHTML = tiles
    .map(([r, v]) => `<div class="ctwa-tile"><span>${r}</span><strong>${v}</strong></div>`)
    .join('');

  tbody.innerHTML = '';
  if (!anuncios.length) {
    tbody.innerHTML =
      '<tr><td colspan="8" class="empty">Nenhum clique em anúncio no período selecionado.</td></tr>';
    nota.textContent = '';
    return;
  }

  anuncios.forEach((a) => {
    const roi = a.roi === null || a.roi === undefined ? null : a.roi;
    const cls = roi === null ? '' : roi >= 0 ? 'pos' : 'neg';
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>
        <strong>${a.nome_anuncio || a.headline || '(sem nome)'}</strong>
        <span class="muted-sm">${a.ad_id || '—'}</span>
      </td>
      <td class="num">${App.fmt.money(a.investido)}</td>
      <td class="num">${App.fmt.int(a.cliques)}</td>
      <td class="num">${App.fmt.money(a.custo_por_clique)}</td>
      <td class="num">${App.fmt.int(a.clientes)}</td>
      <td class="num">${App.fmt.int(a.compradores)}</td>
      <td class="num">${App.fmt.money(a.receita)}</td>
      <td class="num ${cls}">${roi === null ? '—' : roi.toFixed(1).replace('.', ',') + '%'}</td>
    `;
    tbody.appendChild(tr);
  });

  // Sem classificação de atendimento o funil da plataforma não fecha:
  // avisa em vez de deixar o zero parecer um dado bom.
  if (t.cliques && !t.classificados) {
    nota.textContent =
      `Nenhum dos ${t.cliques} atendimentos foi classificado no CRM Demo — ` +
      'sem isso o desfecho de cada conversa fica desconhecido.';
  } else {
    nota.textContent = '';
  }
}

async function loadCtwa() {
  try {
    const data = await App.api(`/api/ctwa?${periodQS()}`);
    renderCtwa(data);
  } catch (e) {
    console.warn('ctwa load error', e);
  }
}

// ---------- Sparklines ----------

async function loadSparklines() {
  try {
    const data = await App.api(`/api/channels?${periodQS()}`);
    const dates = Array.from(
      new Set([...(data.google || []), ...(data.meta || [])].map((d) => d.date))
    ).sort();
    const merge = (key) =>
      dates.map((d) => {
        const g = (data.google || []).find((x) => x.date === d) || {};
        const m = (data.meta || []).find((x) => x.date === d) || {};
        return Number(g[key] || 0) + Number(m[key] || 0);
      });

    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    const accentColor = isDark ? '#7c5cff' : '#2F00FF'; // Investment
    const leadsColor = isDark ? '#34d399' : '#10B981'; // Leads
    const cplColor = isDark ? '#fbbf24' : '#F59E0B'; // CPL
    const ctrColor = isDark ? '#22d3ee' : '#3b82f6'; // CTR
    const clicksColor = isDark ? '#22d3ee' : '#3b82f6'; // Clicks

    App.charts.spark('spark-cost', merge('cost'), accentColor);
    App.charts.spark('spark-leads', merge('conversions'), leadsColor);
    App.charts.spark('spark-clicks', merge('clicks'), clicksColor);
    // CPL diário
    const cplSeries = dates.map((d) => {
      const g = (data.google || []).find((x) => x.date === d) || {};
      const m = (data.meta || []).find((x) => x.date === d) || {};
      const cost = Number(g.cost || 0) + Number(m.cost || 0);
      const leads = Number(g.conversions || 0) + Number(m.conversions || 0);
      return leads ? cost / leads : 0;
    });
    App.charts.spark('spark-cpl', cplSeries, cplColor);
    // CTR diário
    const ctrSeries = dates.map((d) => {
      const g = (data.google || []).find((x) => x.date === d) || {};
      const m = (data.meta || []).find((x) => x.date === d) || {};
      const clicks = Number(g.clicks || 0) + Number(m.clicks || 0);
      const imp = Number(g.impressions || 0) + Number(m.impressions || 0);
      return imp ? (clicks / imp) * 100 : 0;
    });
    App.charts.spark('spark-ctr', ctrSeries, ctrColor);
  } catch (e) {
    console.warn('spark load error', e);
  }
}

// ---------- Funnel records (manual) ----------

async function loadRecords() {
  const search = document.getElementById('records-search').value.trim();
  const source = document.getElementById('records-source').value;
  const qs = new URLSearchParams();
  if (search) qs.set('q', search);
  if (source) qs.set('source', source);
  try {
    const data = await App.api(`/api/funnel/records?${qs.toString()}`);
    renderRecords(data.records);
  } catch (e) {
    console.warn('records load error', e);
  }
}

const sourceLabel = {
  google: 'Google Ads',
  meta: 'Meta Ads',
  organico: 'Orgânico',
  indicacao: 'Indicação',
  outro: 'Outro',
};

function checkIcon(yes) {
  if (yes) {
    return '<span class="check-icon yes" title="Sim"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"><polyline points="20 6 9 17 4 12"/></svg></span>';
  }
  return '<span class="check-icon no" title="Não"><svg viewBox="0 0 24 24" width="14" height="14" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round"><line x1="18" y1="6" x2="6" y2="18"/><line x1="6" y1="6" x2="18" y2="18"/></svg></span>';
}

function renderRecords(rows) {
  const tbody = document.getElementById('records-tbody');
  tbody.innerHTML = '';
  if (!rows || !rows.length) {
    tbody.innerHTML = '<tr><td colspan="8" class="empty">Nenhum registro ainda — clique em <strong>+ Novo registro</strong> para começar.</td></tr>';
    return;
  }
  rows.forEach((r) => {
    const tr = document.createElement('tr');
    tr.innerHTML = `
      <td>${App.fmt.date(r.record_date)}</td>
      <td>${r.lead_name || '—'}</td>
      <td>${sourceLabel[r.lead_source] || r.lead_source}</td>
      <td>${checkIcon(r.contact_made)}</td>
      <td>${checkIcon(r.meeting_scheduled)}</td>
      <td>${checkIcon(r.sale_closed)}</td>
      <td class="num">${r.sale_value ? App.fmt.money(r.sale_value) : '—'}</td>
      <td>
        <div class="row-actions">
          <button data-edit="${r.id}">Editar</button>
          <button class="danger" data-del="${r.id}">Excluir</button>
        </div>
      </td>
    `;
    tbody.appendChild(tr);
  });
}

// ---------- Modal ----------

const modal = document.getElementById('record-modal');
const recordsCache = new Map();

function openModal(record = null) {
  document.getElementById('modal-title').textContent = record ? 'Editar registro' : 'Novo registro';
  document.getElementById('rec-id').value = record?.id || '';
  document.getElementById('rec-date').value = record?.record_date || App.todayISO();
  document.getElementById('rec-source').value = record?.lead_source || 'google';
  document.getElementById('rec-name').value = record?.lead_name || '';
  document.getElementById('rec-contact').checked = !!record?.contact_made;
  document.getElementById('rec-meeting').checked = !!record?.meeting_scheduled;
  document.getElementById('rec-sale').checked = !!record?.sale_closed;
  document.getElementById('rec-value').value = record?.sale_value || '';
  document.getElementById('rec-notes').value = record?.notes || '';
  modal.hidden = false;
}

function closeModal() { modal.hidden = true; }

document.querySelectorAll('[data-close]').forEach((b) => b.addEventListener('click', closeModal));
document.addEventListener('keydown', (e) => { if (e.key === 'Escape') closeModal(); });

document.getElementById('open-record-modal').addEventListener('click', () => openModal());

document.getElementById('record-form').addEventListener('submit', async (e) => {
  e.preventDefault();
  const id = document.getElementById('rec-id').value;
  const payload = {
    record_date: document.getElementById('rec-date').value,
    lead_source: document.getElementById('rec-source').value,
    lead_name: document.getElementById('rec-name').value,
    contact_made: document.getElementById('rec-contact').checked,
    meeting_scheduled: document.getElementById('rec-meeting').checked,
    sale_closed: document.getElementById('rec-sale').checked,
    sale_value: parseFloat(document.getElementById('rec-value').value) || 0,
    notes: document.getElementById('rec-notes').value,
  };
  try {
    if (id) {
      await App.api(`/api/funnel/records/${id}`, { method: 'PUT', body: payload });
      App.toast('Registro atualizado', 'success');
    } else {
      await App.api('/api/funnel/records', { method: 'POST', body: payload });
      App.toast('Registro criado', 'success');
    }
    closeModal();
    await loadRecords();
    await loadAll(); // recalcula funil + insights
  } catch (err) {
    App.toast(err.message, 'error');
  }
});

document.getElementById('records-tbody').addEventListener('click', async (e) => {
  const editId = e.target.closest('[data-edit]')?.dataset.edit;
  const delId = e.target.closest('[data-del]')?.dataset.del;
  if (editId) {
    try {
      const data = await App.api(`/api/funnel/records?`);
      const rec = (data.records || []).find((r) => String(r.id) === editId);
      if (rec) openModal(rec);
    } catch (err) { App.toast(err.message, 'error'); }
  }
  if (delId) {
    if (!confirm('Excluir este registro?')) return;
    try {
      await App.api(`/api/funnel/records/${delId}`, { method: 'DELETE' });
      App.toast('Registro excluído', 'success');
      await loadRecords();
      await loadAll();
    } catch (err) { App.toast(err.message, 'error'); }
  }
});

// ---------- Listeners gerais ----------

document.querySelectorAll('#period-tabs button').forEach((btn) => {
  btn.addEventListener('click', () => {
    const preset = btn.dataset.preset;
    if (preset === 'custom') {
      document.getElementById('custom-range').hidden = false;
      setPreset('custom');
      return;
    }
    document.getElementById('custom-range').hidden = true;
    setPreset(preset);
    loadAll();
  });
});

document.getElementById('apply-range').addEventListener('click', () => {
  const s = document.getElementById('range-start').value;
  const e = document.getElementById('range-end').value;
  if (!s || !e) { App.toast('Selecione data inicial e final', 'error'); return; }
  if (s > e) { App.toast('Data inicial maior que a final', 'error'); return; }
  state.start = s;
  state.end = e;
  loadAll();
});

document.getElementById('refresh-btn').addEventListener('click', async () => {
  try {
    App.toast('Atualizando dados…', 'info');
    await App.api('/api/refresh', { method: 'POST' });
    await loadAll(true);
    App.toast('Dados atualizados', 'success');
  } catch (e) { App.toast(e.message, 'error'); }
});


    await loadCtwa();
    App.toast(`${r.gravados || 0} cliques sincronizados`, 'success');
  } catch (err) {
    App.toast(err.message, 'error');
  } finally {
    btn.disabled = false;
  }
});

document.querySelectorAll('#campaigns-table th[data-sort]').forEach((th) => {
  th.addEventListener('click', () => {
    const key = th.dataset.sort;
    if (state.campaignSort.key === key) {
      state.campaignSort.dir = state.campaignSort.dir === 'asc' ? 'desc' : 'asc';
    } else {
      state.campaignSort = { key, dir: 'desc' };
    }
    renderCampaigns();
  });
});

['filter-search', 'filter-platform', 'filter-status'].forEach((id) => {
  document.getElementById(id).addEventListener('input', renderCampaigns);
});

['records-search', 'records-source'].forEach((id) => {
  document.getElementById(id).addEventListener('input', loadRecords);
});

// ---------- Boot ----------

async function checkApiHealth() {
  const indicators = {
    google: document.getElementById('status-google'),
    meta: document.getElementById('status-meta'),
    
    
  };

  Object.values(indicators).forEach((el) => {
    if (el) el.className = 'status-indicator checking';
  });

  try {
    const data = await App.api('/api/health');
    const statusMap = {
      google: data.google_ads,
      meta: data.meta_ads,
      
      
    };

    Object.entries(statusMap).forEach(([key, res]) => {
      const el = indicators[key];
      if (el && res) {
        if (res.ok) {
          el.className = 'status-indicator online';
          el.title = `${key.charAt(0).toUpperCase() + key.slice(1)}: Conectado`;
        } else {
          el.className = 'status-indicator offline';
          el.title = `${key.charAt(0).toUpperCase() + key.slice(1)}: Erro (${res.detail || 'desconectado'})`;
        }
      }
    });
  } catch (e) {
    console.warn('health check error', e);
    Object.values(indicators).forEach((el) => {
      if (el) {
        el.className = 'status-indicator offline';
        el.title = 'Falha ao verificar status';
      }
    });
  }
}

async function loadAll(forced = false) {
  const sync = document.getElementById('last-sync');
  sync.textContent = 'Sincronizando…';
  const qs = periodQS() + (forced ? '&refresh=1' : '');
  try {
    checkApiHealth();
    const overview = await App.api(`/api/overview?${qs}`);
    try { renderHero(overview); } catch (e) { console.error('renderHero error:', e); }
    try { renderKPIs(overview); } catch (e) { console.error('renderKPIs error:', e); }
    try { renderFunnel(overview); } catch (e) { console.error('renderFunnel error:', e); }
    try { renderChannelsCompare(overview); } catch (e) { console.error('renderChannelsCompare error:', e); }

    // Load secondary data in parallel, each wrapped individually
    const secondaryLoads = [
      loadChannels().catch(e => console.warn('loadChannels error:', e)),
      loadInsights().catch(e => console.warn('loadInsights error:', e)),
      loadCampaigns().catch(e => console.warn('loadCampaigns error:', e)),
      loadSparklines().catch(e => console.warn('loadSparklines error:', e)),
      loadAudience().catch(e => console.warn('loadAudience error:', e)),
      
    ];
    await Promise.all(secondaryLoads);

    const now = new Date();
    sync.textContent = `Última sync: ${now.toLocaleTimeString('pt-BR', { hour: '2-digit', minute: '2-digit' })}`;
    const errs = overview.errors || {};
    if (errs.google) App.toast(`Google Ads: ${errs.google.slice(0, 80)}`, 'error');
    if (errs.meta) App.toast(`Meta Ads: ${errs.meta.slice(0, 80)}`, 'error');
  } catch (e) {
    console.error('loadAll fatal error:', e);
    sync.textContent = 'Erro ao sincronizar';
    App.toast(e.message, 'error');
  }
}

// ---------- Theme Toggle ----------

function updateThemeUI(theme) {
  const themeIconLight = document.getElementById('theme-icon-light');
  const themeIconDark = document.getElementById('theme-icon-dark');
  if (!themeIconLight || !themeIconDark) return;
  if (theme === 'dark') {
    themeIconLight.style.display = 'inline-block';
    themeIconDark.style.display = 'none';
  } else {
    themeIconLight.style.display = 'none';
    themeIconDark.style.display = 'inline-block';
  }
}

const themeToggleBtn = document.getElementById('theme-toggle-btn');
if (themeToggleBtn) {
  themeToggleBtn.addEventListener('click', () => {
    const currentTheme = document.documentElement.getAttribute('data-theme') || 'light';
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('mkt-theme', newTheme);
    updateThemeUI(newTheme);
    
    // Reload charts so they adapt colors and grids!
    loadAll();
  });
  
  // Set initial UI icons
  const initialTheme = document.documentElement.getAttribute('data-theme') || 'light';
  updateThemeUI(initialTheme);
}

// Expose loadAll so theme changer can trigger reload
window.loadAll = loadAll;

document.getElementById('range-end').value = App.todayISO();
const seven = new Date(Date.now() - 6 * 86400000).toISOString().slice(0, 10);
document.getElementById('range-start').value = seven;

loadAll();
loadRecords();
})();
