/**
 * Topology Controller
 * Renders full interactive SVG topology, handles link cost changes,
 * link failures, node inspections, and packet traversal animations.
 */

const TopologyView = {
  svgElem: null,
  topologyData: null,
  selectedNode: null,
  activeRoute: [],
  animating: false,
  animToken: 0,

  init() {
    this.svgElem = document.getElementById('full-topology-svg');
    App.onStateUpdate(state => {
      this.topologyData = state.topology;
      this.render();
      this.populateLinkDropdown();
      if (this.selectedNode) {
        const n = this.topologyData.nodes.find(x => x.node_id === this.selectedNode.node_id);
        if (n) this.selectNode(n);
      }
    });
  },

  render() {
    if (!this.svgElem || !this.topologyData) return;
    let svg = '';

    // 1. Draw Links
    this.topologyData.links.forEach(link => {
      const u = this.topologyData.nodes.find(n => n.node_id === link.source);
      const v = this.topologyData.nodes.find(n => n.node_id === link.target);
      if (!u || !v) return;

      const isPath = this.isLinkInPath(link.source, link.target);
      const linkClass = !link.active ? 'topology-link failed-link' :
                        isPath ? 'topology-link active-path' : 'topology-link';

      const midX = (u.x + v.x) / 2;
      const midY = (u.y + v.y) / 2;

      svg += `
        <line id="link-${link.source}-${link.target}" x1="${u.x}" y1="${u.y}" x2="${v.x}" y2="${v.y}" class="${linkClass}"></line>
        <g style="cursor:pointer;" onclick="TopologyView.selectLink('${link.source}', '${link.target}')">
          <rect x="${midX - 11}" y="${midY - 9}" width="22" height="18" fill="#ffffff" stroke="${link.active ? '#cbd5e1' : '#f87171'}" rx="4"></rect>
          <text x="${midX}" y="${midY + 4}" class="cost-badge" text-anchor="middle" fill="${link.active ? '#1e293b' : '#dc2626'}">${link.cost}</text>
        </g>
      `;
    });

    // 2. Draw Nodes
    this.topologyData.nodes.forEach(n => {
      let fillColor = '#3b82f6';
      let strokeColor = '#1d4ed8';

      if (n.node_type.includes('SOIL')) { fillColor = '#10b981'; strokeColor = '#059669'; }
      else if (n.node_type.includes('WEATHER')) { fillColor = '#06b6d4'; strokeColor = '#0891b2'; }
      else if (n.node_type.includes('IRRIG')) { fillColor = '#f59e0b'; strokeColor = '#d97706'; }
      else if (n.node_type === 'SERVER') { fillColor = '#8b5cf6'; strokeColor = '#6d28d9'; }
      else if (n.node_type === 'ROUTER' || n.node_type === 'GATEWAY') { fillColor = '#64748b'; strokeColor = '#334155'; }

      const isSelected = this.selectedNode && this.selectedNode.node_id === n.node_id;

      svg += `
        <g class="topology-node" onclick="TopologyView.selectNodeById('${n.node_id}')">
          <circle cx="${n.x}" cy="${n.y}" r="${isSelected ? 26 : 22}" fill="${fillColor}" stroke="${isSelected ? '#f59e0b' : strokeColor}" stroke-width="${isSelected ? 4 : 2}"></circle>
          <text x="${n.x}" y="${n.y + 4}" text-anchor="middle" fill="#ffffff" font-size="10" font-weight="bold">${n.node_id.substring(0, 5)}</text>
          <text x="${n.x}" y="${n.y + 36}" class="node-label">${n.name}</text>
          <text x="${n.x}" y="${n.y + 48}" font-size="9" fill="#94a3b8" text-anchor="middle">${n.ip_address}</text>
        </g>
      `;
    });

    // 3. Packet animation marker (if animating)
    svg += `<circle id="packet-marker" cx="-100" cy="-100" r="7" fill="#f59e0b" stroke="#ffffff" stroke-width="2" style="display:none;"></circle>`;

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

  selectNodeById(nodeId) {
    if (!this.topologyData) return;
    const n = this.topologyData.nodes.find(x => x.node_id === nodeId);
    if (n) this.selectNode(n);
  },

  selectNode(n) {
    this.selectedNode = n;
    document.getElementById('selected-node-badge').textContent = n.node_id;
    document.getElementById('selected-node-badge').className = 'badge badge-blue';

    const container = document.getElementById('node-details');
    container.innerHTML = `
      <table class="data-table" style="font-size: 12px;">
        <tr><td><strong>Node Name:</strong></td><td>${n.name}</td></tr>
        <tr><td><strong>Type:</strong></td><td>${n.node_type}</td></tr>
        <tr><td><strong>IP Address:</strong></td><td><code>${n.ip_address}</code></td></tr>
        <tr><td><strong>Packets Sent:</strong></td><td>${n.packets_sent}</td></tr>
        <tr><td><strong>Packets Received:</strong></td><td>${n.packets_received}</td></tr>
        <tr><td><strong>Packets Dropped:</strong></td><td style="color:${n.packets_dropped > 0 ? '#ef4444' : '#10b981'};">${n.packets_dropped}</td></tr>
        <tr><td><strong>Queue Size:</strong></td><td>${n.queue_size ?? 0}</td></tr>
        <tr><td><strong>Neighbors:</strong></td><td>${n.neighbors.join(', ')}</td></tr>
      </table>
    `;
    this.render();
  },

  populateLinkDropdown() {
    const sel = document.getElementById('select-link');
    if (!sel || !this.topologyData) return;

    const prevVal = sel.value;
    if (sel.options.length === 0) {
      this.topologyData.links.forEach(l => {
        const opt = document.createElement('option');
        opt.value = `${l.source}:${l.target}`;
        opt.textContent = `${l.source} ↔ ${l.target} (Cost: ${l.cost})${l.active ? '' : ' [DOWN]'}`;
        sel.appendChild(opt);
      });
      this.onSelectLinkChange();
      return;
    }

    // Update option labels in place so cost changes and resets reflect immediately
    for (let opt of sel.options) {
      const [u, v] = opt.value.split(':');
      const link = this.topologyData.links.find(l => (l.source === u && l.target === v) || (l.source === v && l.target === u));
      if (link) {
        opt.textContent = `${link.source} ↔ ${link.target} (Cost: ${link.cost})${link.active ? '' : ' [DOWN]'}`;
      }
    }
    if (prevVal) sel.value = prevVal;
    const costInput = document.getElementById('input-link-cost');
    if (costInput && document.activeElement !== costInput) {
      this.onSelectLinkChange();
    }
  },

  selectLink(u, v) {
    const sel = document.getElementById('select-link');
    const val1 = `${u}:${v}`;
    const val2 = `${v}:${u}`;
    for (let opt of sel.options) {
      if (opt.value === val1 || opt.value === val2) {
        sel.value = opt.value;
        this.onSelectLinkChange();
        break;
      }
    }
  },

  onSelectLinkChange() {
    const sel = document.getElementById('select-link');
    if (!sel || !sel.value) return;
    const [u, v] = sel.value.split(':');
    const link = this.topologyData.links.find(l => (l.source === u && l.target === v) || (l.source === v && l.target === u));
    if (link) {
      document.getElementById('input-link-cost').value = link.cost;
      const btn = document.getElementById('btn-toggle-link-status');
      if (link.active) {
        btn.textContent = 'Simulate Link Down';
        btn.className = 'btn btn-danger btn-sm';
      } else {
        btn.textContent = 'Recover Link (UP)';
        btn.className = 'btn btn-success btn-sm';
      }
    }
  },

  async saveLinkCost() {
    const sel = document.getElementById('select-link');
    if (!sel || !sel.value) return;
    let cost = parseInt(document.getElementById('input-link-cost').value, 10);
    if (isNaN(cost) || cost < 1 || cost > 100) {
      alert('Link cost must be an integer between 1 and 100.');
      return;
    }
    const [u, v] = sel.value.split(':');

    try {
      const res = await fetch('/api/topology/link/cost', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ u, v, cost })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.error || 'Failed to update link cost.');
      }
      await App.refreshState();
    } catch (e) {
      console.error('saveLinkCost error:', e);
    }
  },

  async toggleLinkStatus() {
    const sel = document.getElementById('select-link');
    if (!sel || !sel.value || !this.topologyData) return;
    const [u, v] = sel.value.split(':');
    const link = this.topologyData.links.find(l => (l.source === u && l.target === v) || (l.source === v && l.target === u));
    if (!link) return;

    const newActive = !link.active;
    try {
      const res = await fetch('/api/topology/link/status', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ u, v, active: newActive })
      });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        alert(err.error || 'Failed to update link status.');
      }
      await App.refreshState();
      if (document.getElementById('route-output-box').innerHTML) {
        await this.computeRoute();
      }
    } catch (e) {
      console.error('toggleLinkStatus error:', e);
    }
  },

  async computeRoute() {
    const src = document.getElementById('select-route-src').value;
    const box = document.getElementById('route-output-box');
    try {
      const res = await fetch(`/api/routing/paths?source=${encodeURIComponent(src)}&destination=SERVER`);
      const data = await res.json();
      if (data.success) {
        this.activeRoute = data.shortest_path.path;
        this.render();

        box.innerHTML = `
          <div style="background:#f1f5f9; padding:8px; border-radius:4px; border:1px solid #cbd5e1;">
            <div><strong>Selected Path:</strong></div>
            <div style="color:var(--color-blue); font-weight:bold; margin-top:4px;">${this.activeRoute.join(' → ')}</div>
            <div style="margin-top:4px;">Total Cost: <strong>${data.shortest_path.total_cost}</strong> | Hops: <strong>${data.shortest_path.hop_count}</strong></div>
          </div>
        `;
        this.animateRoute(this.activeRoute);
      } else {
        this.activeRoute = [];
        this.render();
        box.innerHTML = `
          <div style="background:#fef2f2; color:#dc2626; padding:8px; border-radius:4px; border:1px solid #fecaca;">
            <strong>No Active Path:</strong> ${App.escapeHtml(data.error || 'Destination unreachable')}
          </div>
        `;
      }
    } catch (e) {
      console.error(e);
    }
  },

  animateLatestPacket() {
    if (this.activeRoute && this.activeRoute.length >= 2) {
      this.animateRoute(this.activeRoute);
    } else {
      this.computeRoute();
    }
  },

  animateRoute(route) {
    if (!route || route.length < 2 || !this.topologyData) return;
    const marker = document.getElementById('packet-marker');
    if (!marker) return;

    const coords = route.map(nodeId => {
      const n = this.topologyData.nodes.find(x => x.node_id === nodeId);
      return n ? { x: n.x, y: n.y } : null;
    }).filter(c => c !== null);

    if (coords.length < 2) return;

    const myToken = ++this.animToken;
    marker.style.display = 'block';
    let hopIdx = 0;
    let progress = 0.0;

    const step = () => {
      if (myToken !== this.animToken) return;
      const liveMarker = document.getElementById('packet-marker');
      if (!liveMarker || hopIdx >= coords.length - 1) {
        if (liveMarker) liveMarker.style.display = 'none';
        return;
      }
      const start = coords[hopIdx];
      const end = coords[hopIdx + 1];

      progress += 0.04;
      const currX = start.x + (end.x - start.x) * progress;
      const currY = start.y + (end.y - start.y) * progress;

      liveMarker.setAttribute('cx', currX);
      liveMarker.setAttribute('cy', currY);

      if (progress >= 1.0) {
        progress = 0.0;
        hopIdx++;
      }
      requestAnimationFrame(step);
    };

    requestAnimationFrame(step);
  }
};

document.addEventListener('DOMContentLoaded', () => {
  TopologyView.init();
});
