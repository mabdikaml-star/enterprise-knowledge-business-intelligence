/* ==========================================================================
   EKBI — Chart.js helpers (Phase 5)
   Consistent enterprise styling for every chart in the application.
   ========================================================================== */

(function () {
  "use strict";

  const COLOR = {
    navy: "#0f172a",
    blue: "#2563eb",
    sky: "#0ea5e9",
    green: "#059669",
    amber: "#d97706",
    red: "#dc2626",
    purple: "#7c3aed",
    cyan: "#0891b2",
    slate: "#94a3b8",
    grid: "#eef2f7",
  };

  const PALETTE = [COLOR.blue, COLOR.sky, COLOR.green, COLOR.amber, COLOR.red, COLOR.purple, COLOR.cyan, COLOR.slate];

  const instances = {};

  function applyDefaults() {
    if (!window.Chart) return;
    Chart.defaults.font.family = "'Segoe UI', system-ui, -apple-system, 'Helvetica Neue', Arial, sans-serif";
    Chart.defaults.font.size = 11;
    Chart.defaults.color = "#64748b";
    Chart.defaults.borderColor = COLOR.grid;
    Chart.defaults.plugins.legend.labels.usePointStyle = true;
    Chart.defaults.plugins.legend.labels.boxWidth = 7;
    Chart.defaults.plugins.legend.labels.boxHeight = 7;
    Chart.defaults.plugins.legend.labels.padding = 14;
    Chart.defaults.plugins.legend.position = "bottom";
    Chart.defaults.animation.duration = 420;
    Chart.defaults.animation.easing = "easeOutQuart";
    Chart.defaults.responsive = true;
    Chart.defaults.maintainAspectRatio = false;
  }

  function registry(canvas) {
    if (!canvas) return null;
    if (instances[canvas.id]) instances[canvas.id].destroy();
    const ctx = canvas.getContext("2d");
    return ctx;
  }

  function remember(canvas, chart) {
    if (canvas && chart) instances[canvas.id] = chart;
    return chart;
  }

  function moneyLabel(context) {
    const value = context.parsed?.y ?? context.parsed?.x ?? context.parsed;
    return `${context.dataset.label || ""} ${window.EKBI ? window.EKBI.zar(value) : value}`.trim();
  }

  function countLabel(context) {
    const value = context.parsed?.y ?? context.parsed?.x ?? context.parsed;
    return `${context.dataset.label || ""} ${window.EKBI ? window.EKBI.number(value) : value}`.trim();
  }

  /** Shared axis + tooltip configuration. */
  function scaleOptions(opts) {
    const money = opts.money !== false;
    return {
      x: {
        grid: { display: false },
        ticks: { maxTicksLimit: opts.xTicks || 12, maxRotation: 0 },
      },
      y: {
        beginAtZero: true,
        grid: { color: COLOR.grid },
        border: { display: false },
        ticks: {
          maxTicksLimit: 5,
          callback: (v) => (money ? window.EKBI.zarCompact(v) : window.EKBI.number(v)),
        },
      },
    };
  }

  function tooltipOptions(money) {
    return {
      backgroundColor: "#0f172a",
      titleColor: "#e2e8f0",
      bodyColor: "#e2e8f0",
      padding: 10,
      cornerRadius: 8,
      displayColors: true,
      boxPadding: 4,
      callbacks: { label: money ? moneyLabel : countLabel },
    };
  }

  /* ------------------------------------------------------------------------
     Line chart
     ------------------------------------------------------------------------ */
  function line(canvasId, labels, datasets, opts = {}) {
    const canvas = document.getElementById(canvasId);
    const ctx = registry(canvas);
    if (!ctx) return null;

    return remember(
      canvas,
      new Chart(ctx, {
        type: "line",
        data: {
          labels,
          datasets: datasets.map((d, i) => ({
            label: d.label,
            data: d.data,
            borderColor: d.color || PALETTE[i % PALETTE.length],
            backgroundColor: d.color || PALETTE[i % PALETTE.length],
            borderWidth: d.borderWidth || 2,
            tension: d.tension ?? 0.35,
            pointRadius: d.pointRadius ?? 0,
            pointHoverRadius: 4,
            pointBackgroundColor: d.color || PALETTE[i % PALETTE.length],
            fill: d.fill || false,
            backgroundColor: d.fill
              ? `${d.color || PALETTE[i % PALETTE.length]}22`
              : d.color || PALETTE[i % PALETTE.length],
            spanGaps: true,
          })),
        },
        options: {
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { display: datasets.length > 1 },
            tooltip: tooltipOptions(opts.money !== false),
          },
          scales: scaleOptions(opts),
        },
      })
    );
  }

  /* ------------------------------------------------------------------------
     Bar chart (vertical or horizontal)
     ------------------------------------------------------------------------ */
  function bar(canvasId, labels, datasets, opts = {}) {
    const canvas = document.getElementById(canvasId);
    const ctx = registry(canvas);
    if (!ctx) return null;

    const horizontal = Boolean(opts.horizontal);
    return remember(
      canvas,
      new Chart(ctx, {
        type: "bar",
        data: {
          labels,
          datasets: datasets.map((d, i) => ({
            label: d.label,
            data: d.data,
            backgroundColor: d.color || PALETTE[i % PALETTE.length],
            borderRadius: 5,
            borderSkipped: false,
            maxBarThickness: opts.maxBarThickness || 34,
          })),
        },
        options: {
          indexAxis: horizontal ? "y" : "x",
          plugins: {
            legend: { display: datasets.length > 1 },
            tooltip: tooltipOptions(opts.money !== false),
          },
          scales: horizontal
            ? {
                x: {
                  beginAtZero: true,
                  grid: { color: COLOR.grid },
                  border: { display: false },
                  ticks: {
                    maxTicksLimit: 5,
                    callback: (v) =>
                      opts.money !== false ? window.EKBI.zarCompact(v) : window.EKBI.number(v),
                  },
                },
                y: { grid: { display: false }, ticks: { autoSkip: false } },
              }
            : scaleOptions(opts),
        },
      })
    );
  }

  /* ------------------------------------------------------------------------
     Doughnut chart
     ------------------------------------------------------------------------ */
  function doughnut(canvasId, labels, values, opts = {}) {
    const canvas = document.getElementById(canvasId);
    const ctx = registry(canvas);
    if (!ctx) return null;

    const colors = opts.colors || PALETTE;
    return remember(
      canvas,
      new Chart(ctx, {
        type: "doughnut",
        data: {
          labels,
          datasets: [
            {
              data: values,
              backgroundColor: colors.slice(0, values.length).map((c) => `${c}`),
              borderColor: "#ffffff",
              borderWidth: 2,
              hoverOffset: 6,
            },
          ],
        },
        options: {
          cutout: opts.cutout || "62%",
          plugins: {
            legend: { display: opts.legend !== false, position: opts.legendPosition || "right" },
            tooltip: {
              backgroundColor: "#0f172a",
              titleColor: "#e2e8f0",
              bodyColor: "#e2e8f0",
              padding: 10,
              cornerRadius: 8,
              callbacks: {
                label: (context) => {
                  const total = context.dataset.data.reduce((a, b) => a + Number(b), 0);
                  const value = Number(context.parsed);
                  const share = total ? ((value / total) * 100).toFixed(1) : "0.0";
                  return `${context.label}: ${window.EKBI.zar(value)} (${share}%)`;
                },
              },
            },
          },
        },
      })
    );
  }

  /* ------------------------------------------------------------------------
     Combined bar + line (revenue vs expenditure vs profit)
     ------------------------------------------------------------------------ */
  function combo(canvasId, labels, barDatasets, lineDatasets, opts = {}) {
    const canvas = document.getElementById(canvasId);
    const ctx = registry(canvas);
    if (!ctx) return null;

    return remember(
      canvas,
      new Chart(ctx, {
        type: "bar",
        data: {
          labels,
          datasets: [
            ...barDatasets.map((d, i) => ({
              type: "bar",
              label: d.label,
              data: d.data,
              backgroundColor: d.color || PALETTE[i % PALETTE.length],
              borderRadius: 4,
              borderSkipped: false,
              maxBarThickness: 26,
              order: 2,
            })),
            ...lineDatasets.map((d, i) => ({
              type: "line",
              label: d.label,
              data: d.data,
              borderColor: d.color || PALETTE[(i + 3) % PALETTE.length],
              backgroundColor: d.color || PALETTE[(i + 3) % PALETTE.length],
              borderWidth: 2,
              tension: 0.35,
              pointRadius: 0,
              pointHoverRadius: 4,
              fill: false,
              order: 1,
            })),
          ],
        },
        options: {
          interaction: { mode: "index", intersect: false },
          plugins: {
            legend: { display: true },
            tooltip: tooltipOptions(true),
          },
          scales: {
            x: { grid: { display: false }, stacked: false, ticks: { maxTicksLimit: 12, maxRotation: 0 } },
            y: {
              beginAtZero: true,
              grid: { color: COLOR.grid },
              border: { display: false },
              ticks: { maxTicksLimit: 5, callback: (v) => window.EKBI.zarCompact(v) },
            },
          },
        },
      })
    );
  }

  /** Destroy every chart instance — used before re-rendering. */
  function destroyAll() {
    Object.values(instances).forEach((chart) => {
      try {
        chart.destroy();
      } catch (_) {
        /* already gone */
      }
    });
    Object.keys(instances).forEach((k) => delete instances[k]);
  }

  applyDefaults();

  window.EKBI = window.EKBI || {};
  window.EKBI.charts = {
    COLOR,
    PALETTE,
    line,
    bar,
    doughnut,
    combo,
    destroyAll,
  };
})();
