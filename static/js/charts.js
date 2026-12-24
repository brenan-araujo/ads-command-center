// =====================================================
// Charts (Chart.js) — sparkline KPI e linha comparativa
// de canais. Estilo escuro com gradientes consistentes.
// =====================================================

;(function () {
const App = window.App || (window.App = {});

App.charts = (function () {
  function isDarkTheme() {
    return document.documentElement.getAttribute('data-theme') === 'dark';
  }

  function getTooltipConfig() {
    const isDark = isDarkTheme();
    return {
      enabled: true,
      backgroundColor: isDark ? 'rgba(15, 15, 20, 0.95)' : 'rgba(255, 255, 255, 0.98)',
      titleColor: isDark ? '#fafafa' : '#383838',
      bodyColor: isDark ? '#c0c0cc' : '#64748b',
      borderColor: isDark ? 'rgba(255, 255, 255, 0.08)' : 'rgba(0, 0, 0, 0.08)',
      borderWidth: 1,
      padding: 10,
      cornerRadius: 8,
      titleFont: { family: 'Inter', size: 12, weight: '600' },
      bodyFont: { family: 'JetBrains Mono', size: 11 },
      displayColors: false,
    };
  }

  const instances = new Map();

  function makeGradient(ctx, colorTop, colorBottom = 'rgba(0,0,0,0)') {
    const g = ctx.createLinearGradient(0, 0, 0, ctx.canvas.height || 240);
    g.addColorStop(0, colorTop);
    g.addColorStop(1, colorBottom);
    return g;
  }

  function spark(canvasId, values, accent = '#7c5cff') {
    let host = document.getElementById(canvasId);
    if (!host) return;
    if (!host._canvas) {
      const cnv = document.createElement('canvas');
      cnv.height = 28;
      host.appendChild(cnv);
      host._canvas = cnv;
    }
    const ctx = host._canvas.getContext('2d');
    if (instances.has(canvasId)) instances.get(canvasId).destroy();
    const data = (values && values.length ? values : [0, 0, 0, 0, 0]);
    const chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels: data.map((_, i) => i),
        datasets: [
          {
            data,
            borderColor: accent,
            backgroundColor: makeGradient(ctx, accent + '55'),
            tension: 0.45,
            fill: true,
            pointRadius: 0,
            borderWidth: 1.6,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 800 },
        plugins: { legend: { display: false }, tooltip: { enabled: false } },
        scales: { x: { display: false }, y: { display: false } },
        elements: { line: { borderJoinStyle: 'round' } },
      },
    });
    instances.set(canvasId, chart);
  }

  function channelsLine(canvas, googleSeries, metaSeries, metric = 'cost') {
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (instances.has(canvas.id)) instances.get(canvas.id).destroy();

    const dates = Array.from(
      new Set([...(googleSeries || []), ...(metaSeries || [])].map((d) => d.date))
    ).sort();

    const gMap = Object.fromEntries((googleSeries || []).map((d) => [d.date, d]));
    const mMap = Object.fromEntries((metaSeries || []).map((d) => [d.date, d]));

    const labels = dates.map((d) => {
      const [_, m, day] = d.split('-');
      return `${day}/${m}`;
    });

    const gValues = dates.map((d) => Number(gMap[d]?.[metric] ?? 0));
    const mValues = dates.map((d) => Number(mMap[d]?.[metric] ?? 0));

    const isDark = isDarkTheme();
    const tickColor = isDark ? '#6c6c7a' : '#64748b';
    const gridColor = isDark ? 'rgba(255, 255, 255, 0.04)' : 'rgba(0, 0, 0, 0.05)';
    const legendColor = isDark ? '#9b9ba8' : '#383838';

    const chart = new Chart(ctx, {
      type: 'line',
      data: {
        labels,
        datasets: [
          {
            label: 'Google Ads',
            data: gValues,
            borderColor: '#4f8cff',
            backgroundColor: makeGradient(ctx, 'rgba(79, 140, 255, 0.25)'),
            tension: 0.35,
            fill: true,
            pointRadius: 0,
            pointHoverRadius: 5,
            borderWidth: 2,
          },
          {
            label: 'Meta Ads',
            data: mValues,
            borderColor: '#d063ff',
            backgroundColor: makeGradient(ctx, 'rgba(208, 99, 255, 0.22)'),
            tension: 0.35,
            fill: true,
            pointRadius: 0,
            pointHoverRadius: 5,
            borderWidth: 2,
          },
        ],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        animation: { duration: 900 },
        interaction: { mode: 'index', intersect: false },
        plugins: {
          legend: {
            display: true,
            position: 'top',
            align: 'end',
            labels: {
              color: legendColor,
              font: { family: 'Inter', size: 11, weight: '500' },
              boxWidth: 10,
              boxHeight: 10,
              usePointStyle: true,
              pointStyle: 'circle',
            },
          },
          tooltip: {
            ...getTooltipConfig(),
            callbacks: {
              label(ctx) {
                const v = ctx.parsed.y;
                if (metric === 'cost') return `${ctx.dataset.label}: ${App.fmt.money(v)}`;
                if (metric === 'cpl') return `${ctx.dataset.label}: ${App.fmt.money(v)}`;
                return `${ctx.dataset.label}: ${App.fmt.int(v)}`;
              },
            },
          },
        },
        scales: {
          x: {
            grid: { display: false, drawBorder: false },
            ticks: { color: tickColor, font: { family: 'Inter', size: 10 } },
          },
          y: {
            grid: { color: gridColor, drawBorder: false },
            ticks: {
              color: tickColor,
              font: { family: 'JetBrains Mono', size: 10 },
              callback: (v) => (metric === 'cost' || metric === 'cpl') ? `R$${v}` : v,
            },
          },
        },
      },
    });
    instances.set(canvas.id, chart);
  }

  // paleta consistente para os donuts de público
  const DONUT_PALETTE_DARK = ['#22d3ee', '#7c5cff', '#34d399', '#fbbf24', '#f472b6', '#60a5fa'];
  const DONUT_PALETTE_LIGHT = ['#2F00FF', '#F97316', '#10B981', '#F59E0B', '#3b82f6', '#ec4899'];

  function getDonutPalette() {
    return isDarkTheme() ? DONUT_PALETTE_DARK : DONUT_PALETTE_LIGHT;
  }

  function donut(canvas, items, opts = {}) {
    if (!canvas) return;
    const ctx = canvas.getContext('2d');
    if (instances.has(canvas.id)) instances.get(canvas.id).destroy();
    const data = items && items.length ? items : [{ label: 'Sem dados', cost: 1, pct: 100 }];
    const palette = getDonutPalette();
    const colors = data.map((_, i) => palette[i % palette.length]);
    const isDark = isDarkTheme();
    const chart = new Chart(ctx, {
      type: 'doughnut',
      data: {
        labels: data.map((d) => d.label),
        datasets: [{
          data: data.map((d) => d.cost || 0),
          backgroundColor: colors,
          borderColor: isDark ? 'rgba(10,12,18,0.9)' : '#ffffff',
          borderWidth: 2,
          hoverOffset: 6,
        }],
      },
      options: {
        responsive: true,
        maintainAspectRatio: false,
        cutout: '64%',
        animation: { duration: 800 },
        plugins: {
          legend: { display: false },
          tooltip: {
            ...getTooltipConfig(),
            callbacks: {
              label(c) {
                const it = data[c.dataIndex] || {};
                return ` ${it.label}: ${App.fmt.money(it.cost)} (${(it.pct ?? 0).toFixed(1).replace('.', ',')}%)`;
              },
            },
          },
        },
      },
    });
    instances.set(canvas.id, chart);
    return colors;
  }

  return {
    spark,
    channelsLine,
    donut,
    get DONUT_PALETTE() { return getDonutPalette(); }
  };
})();
})();
