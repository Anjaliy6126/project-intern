document.addEventListener('DOMContentLoaded', () => {
  const ctx = document.getElementById('emissionsChart');
  const dataEl = document.getElementById('chart-data');
  if (!ctx || !dataEl) return;

  let payload = { labels: [], values: [] };
  try {
    payload = JSON.parse(dataEl.textContent || '{}');
  } catch (e) {
    console.error('Failed to parse chart data', e);
  }

  new Chart(ctx, {
    type: 'line',
    data: {
      labels: payload.labels || [],
      datasets: [{
        label: 'kg CO₂ per day',
        data: payload.values || [],
        borderColor: 'rgba(25, 135, 84, 1)',
        backgroundColor: 'rgba(25, 135, 84, 0.2)',
        tension: 0.2,
        fill: true,
      }]
    },
    options: {
      scales: {
        y: { beginAtZero: true }
      }
    }
  });
});
