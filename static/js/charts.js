/**
 * Charts Engine
 * Renders local Chart.js charts for throughput, loss %, ratio, and queue size.
 */

const ChartsEngine = {
  chartThroughput: null,
  chartLoss: null,
  chartRatio: null,
  chartQueue: null,

  init() {
    this.setupCharts();
    App.onStateUpdate(state => this.update(state));
  },

  setupCharts() {
    // 1. Throughput Line Chart
    const ctxTp = document.getElementById('chart-throughput');
    if (ctxTp) {
      this.chartThroughput = new Chart(ctxTp, {
        type: 'line',
        data: {
          labels: [],
          datasets: [{
            label: 'Throughput (Kbps)',
            data: [],
            borderColor: '#2563eb',
            backgroundColor: 'rgba(37, 99, 235, 0.1)',
            fill: true,
            tension: 0.3
          }]
        },
        options: {
          responsive: true,
          scales: { y: { beginAtZero: true } },
          plugins: { legend: { display: false } }
        }
      });
    }

    // 2. Loss Line Chart
    const ctxLoss = document.getElementById('chart-loss');
    if (ctxLoss) {
      this.chartLoss = new Chart(ctxLoss, {
        type: 'line',
        data: {
          labels: [],
          datasets: [{
            label: 'Loss %',
            data: [],
            borderColor: '#ef4444',
            backgroundColor: 'rgba(239, 68, 68, 0.1)',
            fill: true,
            tension: 0.3
          }]
        },
        options: {
          responsive: true,
          scales: { y: { beginAtZero: true, max: 100 } },
          plugins: { legend: { display: false } }
        }
      });
    }

    // 3. Ratio Doughnut Chart
    const ctxRatio = document.getElementById('chart-ratio');
    if (ctxRatio) {
      this.chartRatio = new Chart(ctxRatio, {
        type: 'doughnut',
        data: {
          labels: ['Delivered', 'Dropped'],
          datasets: [{
            data: [0, 0],
            backgroundColor: ['#10b981', '#ef4444']
          }]
        },
        options: {
          responsive: true,
          plugins: { legend: { position: 'bottom' } }
        }
      });
    }

    // 4. Queue Bar Chart
    const ctxQueue = document.getElementById('chart-queue');
    if (ctxQueue) {
      this.chartQueue = new Chart(ctxQueue, {
        type: 'bar',
        data: {
          labels: [],
          datasets: [{
            label: 'Queue Size',
            data: [],
            backgroundColor: '#f59e0b'
          }]
        },
        options: {
          responsive: true,
          scales: { y: { beginAtZero: true, suggestedMax: 10 } },
          plugins: { legend: { display: false } }
        }
      });
    }
  },

  update(state) {
    if (!state) return;
    const m = state.metrics;
    const cd = state.charts_data;

    // Numerical KPI updates
    document.getElementById('m-tp-kbps').textContent = m.throughput_kbps.toFixed(2);
    document.getElementById('m-tp-bps').textContent = m.throughput_bps.toFixed(0) + ' bps';
    document.getElementById('m-loss-pct').textContent = m.packet_loss_percent.toFixed(1) + '%';
    document.getElementById('m-loss-ratio').textContent = `${m.packets_dropped} / ${m.packets_sent} dropped`;
    document.getElementById('m-bytes-deliv').textContent = (m.total_bytes_delivered / 1024).toFixed(2) + ' KB';
    document.getElementById('m-bytes-sent').textContent = 'Sent: ' + (m.total_bytes_sent / 1024).toFixed(2) + ' KB';
    document.getElementById('m-avg-delay').textContent = m.average_delay_ms.toFixed(1) + ' ms';
    document.getElementById('m-avg-hops').textContent = m.average_hop_count.toFixed(1);
    document.getElementById('m-crc-errs').textContent = m.crc_errors;

    // Chart updates (handles both live updates and reset clears)
    if (cd && cd.labels) {
      if (this.chartThroughput) {
        this.chartThroughput.data.labels = cd.labels;
        this.chartThroughput.data.datasets[0].data = cd.throughput_kbps || [];
        this.chartThroughput.update();
      }

      if (this.chartLoss) {
        this.chartLoss.data.labels = cd.labels;
        this.chartLoss.data.datasets[0].data = cd.loss_percent || [];
        this.chartLoss.update();
      }

      if (this.chartRatio) {
        this.chartRatio.data.datasets[0].data = [m.packets_delivered || 0, m.packets_dropped || 0];
        this.chartRatio.update();
      }

      if (this.chartQueue) {
        this.chartQueue.data.labels = (cd.labels || []).slice(-15);
        this.chartQueue.data.datasets[0].data = (cd.queue_occupancy || []).slice(-15);
        this.chartQueue.update();
      }
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  ChartsEngine.init();
});
