/**
 * Dashboard Controller
 * Synchronizes KPIs, Mini Topology SVG, Packets Table, and Logs.
 */

const Dashboard = {
  svgElem: null,
  activeRoute: [],

  init() {
    this.svgElem = document.getElementById('dashboard-topology-svg');
    App.onStateUpdate(state => this.update(state));
    this.refreshLogs();
    setInterval(() => this.refreshLogs(), 2500);
  },

  update(state) {
    if (!state) return;
    const m = state.metrics;
    const b = state.leaky_bucket;

    // KPI Counters
    document.getElementById('kpi-generated').textContent = m.packets_generated;
    document.getElementById('kpi-delivered').textContent = m.packets_delivered;
    document.getElementById('kpi-dropped').textContent = m.packets_dropped;
    document.getElementById('kpi-loss-pct').textContent = m.packet_loss_percent.toFixed(1) + '%';
    document.getElementById('kpi-drop-breakdown').textContent = `Bucket: ${m.drops_leaky_bucket} | CRC: ${m.drops_crc_error} | Link: ${m.drops_link_failure}`;

    document.getElementById('kpi-throughput').textContent = m.throughput_kbps.toFixed(2) + ' Kbps';
    document.getElementById('kpi-throughput-bps').textContent = m.throughput_bps.toFixed(0) + ' bps';
    document.getElementById('kpi-crc-errors').textContent = m.crc_errors;

    // Leaky Bucket KPI
    document.getElementById('kpi-queue-status').textContent = `${b.current_queue_size} / ${b.capacity}`;
    const badgeColor = b.congestion_level === 'LOW' ? 'badge-green' :
                       b.congestion_level === 'MEDIUM' ? 'badge-yellow' : 'badge-red';
    document.getElementById('kpi-congestion-badge').innerHTML = `<span class="badge ${badgeColor}">${b.congestion_level}</span>`;

    // Latency & Hops
    document.getElementById('kpi-delay-hops').textContent = m.average_delay_ms.toFixed(1) + ' ms';
    document.getElementById('kpi-avg-hops').textContent = `Avg ${m.average_hop_count.toFixed(1)} hops`;

    // Sync sliders with backend state when not actively focused
    const sRate = document.getElementById('slider-rate');
    const sCap = document.getElementById('slider-capacity');
    const sLeak = document.getElementById('slider-leak');
    if (sRate && document.activeElement !== sRate && state.packet_rate !== undefined) {
      sRate.value = state.packet_rate;
      document.getElementById('val-rate').textContent = Number(state.packet_rate).toFixed(1);
    }
    if (sCap && document.activeElement !== sCap) {
      sCap.value = b.capacity;
      document.getElementById('val-capacity').textContent = b.capacity;
    }
    if (sLeak && document.activeElement !== sLeak) {
      sLeak.value = b.leak_rate_pkts_sec;
      document.getElementById('val-leak').textContent = Number(b.leak_rate_pkts_sec).toFixed(1);
    }

    // Recent Packets
    this.renderRecentPackets(state.recent_packets);

    // Topology
    if (state.recent_packets && state.recent_packets.length > 0) {
      this.activeRoute = state.recent_packets[0].route || [];
    } else {
      this.activeRoute = [];
    }
    this.renderTopology(state.topology);
  },

  renderRecentPackets(packets) {
    const tbody = document.getElementById('dashboard-packets-tbody');
    if (!packets || packets.length === 0) {
      tbody.innerHTML = '<tr><td colspan="6" style="text-align:center; color:#94a3b8; padding: 20px;">No packets generated yet. Click "+ 1 Packet" above.</td></tr>';
      return;
    }

    let html = '';
    packets.slice(0, 8).forEach(p => {
      let badgeClass = 'badge-blue';
      if (p.status === 'DELIVERED') badgeClass = 'badge-green';
      else if (p.status.includes('DROPPED') || p.status.includes('REJECTED')) badgeClass = 'badge-red';

      let crcBadge = p.crc_status === 'VALID' ? '<span class="badge badge-green">0x' + p.transmitted_crc + '</span>' :
                     p.crc_status === 'ERROR DETECTED' ? '<span class="badge badge-red">ERR</span>' : '<span class="badge badge-yellow">--</span>';

      html += `
        <tr>
          <td><span class="code-pill">${p.packet_id}</span></td>
          <td><strong>${p.source}</strong></td>
          <td><span class="badge ${badgeClass}">${p.status.split(' - ')[0]}</span></td>
          <td>${crcBadge}</td>
          <td>${p.hop_count} hops</td>
          <td><a href="/inspector/${p.packet_id}" class="btn btn-outline btn-sm">Inspect</a></td>
        </tr>
      `;
    });
    tbody.innerHTML = html;
  },

  async refreshLogs() {
    try {
      const res = await fetch('/api/logs?limit=15');
      if (!res.ok) return;
      const data = await res.json();
      const container = document.getElementById('dashboard-log-stream');
      if (!container || !data.events) return;

      let html = '';
      data.events.forEach(e => {
        html += `
          <div class="log-entry">
            <span class="log-time">${App.escapeHtml(e.timestamp_str)}</span>
            <span class="log-sev-${App.escapeHtml(e.severity)}">[${App.escapeHtml(e.event_type)}] ${App.escapeHtml(e.description)}</span>
          </div>
        `;
      });
      container.innerHTML = html;
    } catch (e) {}
  },

  renderTopology(topology) {
    if (!this.svgElem || !topology) return;
    let svg = '';

    // Draw Links
    topology.links.forEach(link => {
      const u = topology.nodes.find(n => n.node_id === link.source);
      const v = topology.nodes.find(n => n.node_id === link.target);
      if (!u || !v) return;

      const isPath = this.isLinkInPath(link.source, link.target);
      const linkClass = !link.active ? 'topology-link failed-link' :
                        isPath ? 'topology-link active-path' : 'topology-link';

      const midX = (u.x + v.x) / 2;
      const midY = (u.y + v.y) / 2;

      svg += `
        <line x1="${u.x}" y1="${u.y}" x2="${v.x}" y2="${v.y}" class="${linkClass}"></line>
        <rect x="${midX - 9}" y="${midY - 8}" width="18" height="16" fill="#ffffff" stroke="#cbd5e1" rx="3"></rect>
        <text x="${midX}" y="${midY + 4}" class="cost-badge" text-anchor="middle">${link.cost}</text>
      `;
    });

    // Draw Nodes
    topology.nodes.forEach(n => {
      let fillColor = '#3b82f6';
      let strokeColor = '#1d4ed8';

      if (n.node_type.includes('SOIL')) { fillColor = '#10b981'; strokeColor = '#059669'; }
      else if (n.node_type.includes('WEATHER')) { fillColor = '#06b6d4'; strokeColor = '#0891b2'; }
      else if (n.node_type.includes('IRRIG')) { fillColor = '#f59e0b'; strokeColor = '#d97706'; }
      else if (n.node_type === 'SERVER') { fillColor = '#8b5cf6'; strokeColor = '#6d28d9'; }
      else if (n.node_type === 'ROUTER' || n.node_type === 'GATEWAY') { fillColor = '#64748b'; strokeColor = '#334155'; }

      svg += `
        <g class="topology-node" onclick="window.location.href='/topology'">
          <circle cx="${n.x}" cy="${n.y}" r="22" fill="${fillColor}" stroke="${strokeColor}"></circle>
          <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="bold">${n.node_id.substring(0, 4)}</text>
          <text x="${n.x}" y="${n.y + 36}" class="node-label">${n.name}</text>
        </g>
      `;
    });

    this.svgElem.innerHTML = svg;
  },

  isLinkInPath(u, v) {
    if (!this.activeRoute || this.activeRoute.length < 2) return false;
    for (let i = 0; i < this.activeRoute.length - 1; i++) {
      if ((this.activeRoute[i] === u && this.activeRoute[i+1] === v) ||
          (this.activeRoute[i] === v && this.activeRoute[i+1] === u)) {
        return true;
      }
    }
    return false;
  },

  async updateConfig() {
    const rate = parseFloat(document.getElementById('slider-rate').value);
    const capacity = parseInt(document.getElementById('slider-capacity').value);
    const leak = parseFloat(document.getElementById('slider-leak').value);

    document.getElementById('val-rate').textContent = rate.toFixed(1);
    document.getElementById('val-capacity').textContent = capacity;
    document.getElementById('val-leak').textContent = leak.toFixed(1);

    await fetch('/api/simulation/configure', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ packet_rate: rate, bucket_capacity: capacity, leak_rate: leak })
    });
    App.refreshState();
  },

  async triggerCongestion() {
    // Inject 15 packets rapidly to cause real queue overflow
    await App.generateBatchPackets(15);
  }
};

document.addEventListener('DOMContentLoaded', () => {
  Dashboard.init();
});
