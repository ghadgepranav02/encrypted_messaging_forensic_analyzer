document.addEventListener('DOMContentLoaded', () => {
  document.querySelectorAll('[data-chart]').forEach((canvas) => {
    const values = JSON.parse(canvas.dataset.values || '[]');
    const labels = JSON.parse(canvas.dataset.labels || '[]');
    const ctx = canvas.getContext('2d');
    const max = Math.max(...values, 1);
    const width = canvas.width;
    const height = canvas.height;
    ctx.fillStyle = '#0b7285';
    values.forEach((value, index) => {
      const barWidth = width / values.length * .6;
      const x = index * width / values.length + barWidth * .3;
      const barHeight = value / max * (height - 35);
      ctx.fillRect(x, height - barHeight - 20, barWidth, barHeight);
      ctx.fillStyle = '#102a43'; ctx.font = '12px Segoe UI'; ctx.fillText(labels[index], x, height - 5);
      ctx.fillStyle = '#0b7285';
    });
  });
});
