/**
 * Global App Controller
 * Manages simulation polling, button actions, and shared state updates.
 */

const App = {
  isRunning: false,
  pollInterval: null,
  listeners: [],

  init() {
    this.refreshState();
    this.startPolling();
  },

  onStateUpdate(callback) {
    this.listeners.push(callback);
  },

  async refreshState() {
    try {
      const res = await fetch('/api/state');
      if (!res.ok) return;
      const state = await res.json();
      this.updateGlobalUI(state);
      this.listeners.forEach(cb => {
        try { cb(state); } catch (e) { console.error("Listener error:", e); }
      });
    } catch (err) {
      console.warn("State refresh error:", err);
    }
  },

  updateGlobalUI(state) {
    this.isRunning = state.is_running;
    const btnSim = document.getElementById('btn-toggle-sim');
    const badgeStatus = document.getElementById('sidebar-sim-status');

    if (btnSim) {
      if (state.is_running) {
        btnSim.textContent = '⏸ Pause Sim';
        btnSim.className = 'btn btn-danger btn-sm';
      } else {
        btnSim.textContent = '▶ Start Sim';
        btnSim.className = 'btn btn-primary btn-sm';
      }
    }

    if (badgeStatus) {
      if (state.is_running) {
        badgeStatus.textContent = 'RUNNING';
        badgeStatus.className = 'badge badge-green';
      } else {
        badgeStatus.textContent = 'IDLE';
        badgeStatus.className = 'badge badge-yellow';
      }
    }
  },

  startPolling(intervalMs = 1500) {
    if (this.pollInterval) clearInterval(this.pollInterval);
    this.pollInterval = setInterval(() => this.refreshState(), intervalMs);
  },

  isBusy: false,

  setButtonsBusy(busy) {
    this.isBusy = busy;
    const btnIds = ['btn-quick-packet', 'btn-quick-burst', 'btn-quick-crc-err', 'btn-toggle-sim', 'btn-reset-sim'];
    btnIds.forEach(id => {
      const btn = document.getElementById(id);
      if (btn) {
        btn.disabled = busy;
        btn.style.opacity = busy ? '0.6' : '1.0';
      }
    });
  },

  async toggleSimulation() {
    if (this.isBusy) return;
    this.setButtonsBusy(true);
    const endpoint = this.isRunning ? '/api/simulation/stop' : '/api/simulation/start';
    try {
      const res = await fetch(endpoint, { method: 'POST' });
      await res.json();
      await this.refreshState();
    } catch (e) {
      alert("Failed to toggle simulation: " + e.message);
    } finally {
      this.setButtonsBusy(false);
    }
  },

  escapeHtml(str) {
    if (str === null || str === undefined) return '';
    return String(str)
      .replace(/&/g, '&amp;')
      .replace(/</g, '&lt;')
      .replace(/>/g, '&gt;')
      .replace(/"/g, '&quot;')
      .replace(/'/g, '&#39;');
  },

  async generateSinglePacket(sensorId = 'SOIL_1', forceCrcError = false, framing = null, priority = 'NORMAL') {
    if (this.isBusy) return;
    this.setButtonsBusy(true);
    try {
      const res = await fetch('/api/packet/generate', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          sensor_id: sensorId,
          force_crc_error: forceCrcError,
          framing_method: framing,
          priority: priority
        })
      });
      const data = await res.json();
      if (!res.ok) {
        console.error("Generate API error:", data.error || res.statusText);
      }
      await this.refreshState();
      return data;
    } catch (e) {
      console.error("Generate error:", e);
    } finally {
      this.setButtonsBusy(false);
    }
  },

  async generateBatchPackets(count = 5, sensorId = null, framing = null, priority = 'NORMAL') {
    if (this.isBusy) return;
    this.setButtonsBusy(true);
    try {
      const payload = { count, sensor_id: sensorId, priority };
      if (framing) payload.framing_method = framing;
      const res = await fetch('/api/packet/batch', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(payload)
      });
      const data = await res.json();
      if (!res.ok) {
        console.error("Batch API error:", data.error || res.statusText);
      }
      await this.refreshState();
      return data;
    } catch (e) {
      console.error("Batch error:", e);
    } finally {
      this.setButtonsBusy(false);
    }
  },

  async injectCrcError() {
    await this.generateSinglePacket('SOIL_1', true);
  },

  async resetSimulation() {
    if (!confirm("Reset all simulation counters, queues, and packets?")) return;
    this.setButtonsBusy(true);
    try {
      await fetch('/api/simulation/reset', { method: 'POST' });
      await this.refreshState();
    } catch (e) {
      console.error("Reset error:", e);
    } finally {
      this.setButtonsBusy(false);
    }
  }
};

document.addEventListener('DOMContentLoaded', () => {
  App.init();
});
