// =====================================================
// Microanimações: contagem progressiva de números,
// preenchimento de barras e ring de score.
// =====================================================

;(function () {
const App = window.App || (window.App = {});

App.animations = {
  countUp(el, to, options = {}) {
    if (!el) return;
    const duration = options.duration ?? 900;
    const format = options.format || ((v) => Math.round(v));
    const from = Number(el.dataset.last || 0);
    const target = Number(to) || 0;
    el.dataset.last = target;
    const start = performance.now();

    function frame(now) {
      const t = Math.min(1, (now - start) / duration);
      // ease-out cubic
      const eased = 1 - Math.pow(1 - t, 3);
      const current = from + (target - from) * eased;
      el.textContent = format(current);
      if (t < 1) requestAnimationFrame(frame);
      else el.textContent = format(target);
    }
    requestAnimationFrame(frame);
  },

  setKpi(el, value, format) {
    if (!el) return;
    const formatters = {
      money: (v) => App.fmt.money(v),
      int: (v) => App.fmt.int(v),
      percent: (v) => App.fmt.percent(v, 2),
    };
    App.animations.countUp(el, value, {
      duration: 900,
      format: formatters[format] || ((v) => Math.round(v)),
    });
  },

  setDelta(el, value, options = {}) {
    if (!el) return;
    el.classList.remove('up', 'down', 'flat');
    if (options.inverse) el.classList.add('inverse');
    const v = Number(value) || 0;
    if (Math.abs(v) < 0.05) {
      el.classList.add('flat');
      el.textContent = '—';
      return;
    }
    if (v > 0) el.classList.add('up');
    else el.classList.add('down');
    const arrow = v > 0 ? '↑' : '↓';
    el.textContent = `${arrow} ${Math.abs(v).toFixed(1).replace('.', ',')}%`;
  },

  setScoreRing(score) {
    const circle = document.getElementById('score-progress');
    const value = document.getElementById('score-value');
    const label = document.getElementById('score-label');
    if (!circle) return;
    const radius = 52;
    const circumference = 2 * Math.PI * radius;
    const offset = circumference * (1 - Math.max(0, Math.min(100, score)) / 100);
    circle.style.strokeDashoffset = offset;

    App.animations.countUp(value, score, {
      duration: 1100,
      format: (v) => String(Math.round(v)),
    });
    label.textContent = 'saúde';
  },

  setScoreBars(components) {
    const host = document.getElementById('score-breakdown');
    if (!host) return;
    host.innerHTML = '';
    const items = [
      { key: 'cpl', label: 'CPL', value: components.cpl },
      { key: 'ctr', label: 'CTR', value: components.ctr },
      { key: 'frequency', label: 'Freq.', value: components.frequency },
    ];
    items.forEach((it) => {
      const row = document.createElement('div');
      row.className = 'score-bar';
      row.innerHTML = `
        <span>${it.label}</span>
        <span class="track"><span style="width:${it.value}%"></span></span>
        <span class="val">${it.value}</span>
      `;
      host.appendChild(row);
    });
  },
};
})();
