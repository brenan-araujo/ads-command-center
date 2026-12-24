// =====================================================
// Utilitários globais — formatação BR, fetch, toasts
// =====================================================

const App = window.App || {};
window.App = App;

App.fmt = {
  money(v) {
    const n = Number(v) || 0;
    return new Intl.NumberFormat('pt-BR', {
      style: 'currency',
      currency: 'BRL',
      minimumFractionDigits: 2,
    }).format(n);
  },
  int(v) {
    const n = Math.round(Number(v) || 0);
    return new Intl.NumberFormat('pt-BR').format(n);
  },
  percent(v, digits = 2) {
    const n = Number(v) || 0;
    return `${n.toFixed(digits).replace('.', ',')}%`;
  },
  delta(v) {
    const n = Number(v) || 0;
    const sign = n > 0 ? '+' : '';
    return `${sign}${n.toFixed(1).replace('.', ',')}%`;
  },
  date(v) {
    if (!v) return '—';
    try {
      const [y, m, d] = v.split('-');
      return `${d}/${m}/${y}`;
    } catch { return v; }
  },
};

App.api = async function api(path, options = {}) {
  const res = await fetch(path, {
    headers: { 'Content-Type': 'application/json' },
    ...options,
    body: options.body ? JSON.stringify(options.body) : undefined,
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    throw new Error(err.error || `Erro ${res.status}`);
  }
  return res.json();
};

App.toast = function toast(message, kind = 'info', timeout = 3500) {
  const host = document.getElementById('toasts');
  if (!host) return;
  const el = document.createElement('div');
  el.className = `toast ${kind}`;
  el.textContent = message;
  host.appendChild(el);
  setTimeout(() => {
    el.style.transition = 'opacity 0.3s, transform 0.3s';
    el.style.opacity = '0';
    el.style.transform = 'translateX(20px)';
    setTimeout(() => el.remove(), 300);
  }, timeout);
};

App.statusBadge = function statusBadge(rawStatus) {
  const s = String(rawStatus || '').toUpperCase();
  if (['ENABLED', 'ACTIVE'].includes(s) || s === 'ACTIVE') {
    return { cls: 'active', label: 'Ativa' };
  }
  if (s === 'PAUSED') return { cls: 'paused', label: 'Pausada' };
  if (s.startsWith('CAMPAIGN_PAUSED')) return { cls: 'paused', label: 'Pausada' };
  if (['REMOVED', 'DELETED', 'ARCHIVED'].includes(s)) {
    return { cls: 'removed', label: 'Removida' };
  }
  if (s === 'DISAPPROVED' || s === 'WITH_ISSUES') {
    return { cls: 'paused', label: 'Com problema' };
  }
  return { cls: 'unknown', label: s ? s.toLowerCase() : '—' };
};

App.platformPill = function platformPill(platform) {
  const isGoogle = platform === 'google';
  const cls = isGoogle ? 'google' : 'meta';
  const label = isGoogle ? 'Google' : 'Meta';
  return `<span class="platform-pill ${cls}"><span class="dot"></span>${label}</span>`;
};

App.todayISO = () => new Date().toISOString().slice(0, 10);
