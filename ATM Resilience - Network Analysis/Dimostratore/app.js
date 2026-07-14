/**
 * ATM Tram Network Dashboard — Main Application
 * ================================================
 * Handles: data loading, map rendering, filtering, layer switching,
 * resilience simulation, and statistics display.
 */

// ============================================================
// GLOBAL STATE
// ============================================================
const APP = {
  data: { nodes: null, edges: null, walkingEdges: null, lines: null, resilience: null, stats: null, communities: null },
  maps: { explore: null, resilience: null },
  layers: { nodeLayer: null, edgeLayer: null, walkLayer: null },
  resilienceLayers: { nodeLayer: null, edgeLayer: null, walkLayer: null },
  charts: { efficiency: null, lcc: null, degree: null },
  state: {
    activeTab: 'explore',
    activeLayer: 'standard',
    activeLines: new Set(),
    resilienceStrategy: 'betweenness',
    resilienceStep: 0,
    walkToggle: false,
    playing: false,
    playInterval: null,
  },
  nodesByName: {},
};

// ============================================================
// DATA LOADING
// ============================================================
async function loadData() {
  const files = ['nodes', 'edges', 'walking_edges', 'lines', 'resilience', 'network_stats', 'communities'];
  const keys = ['nodes', 'edges', 'walkingEdges', 'lines', 'resilience', 'stats', 'communities'];

  const promises = files.map(f => fetch(`data/${f}.json`).then(r => r.json()));
  const results = await Promise.all(promises);

  keys.forEach((k, i) => { APP.data[k] = results[i]; });

  // Index nodes by name
  APP.data.nodes.forEach(n => { APP.nodesByName[n.name] = n; });

  // Init active lines
  APP.data.lines.forEach(l => APP.state.activeLines.add(l.route_id));
}

// ============================================================
// TAB NAVIGATION
// ============================================================
function initTabs() {
  document.querySelectorAll('.nav-tab').forEach(btn => {
    btn.addEventListener('click', () => {
      const tab = btn.dataset.tab;
      if (tab === APP.state.activeTab) return;

      document.querySelectorAll('.nav-tab').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');

      document.querySelectorAll('.tab-content').forEach(tc => tc.classList.remove('active'));
      document.getElementById(`tab-${tab}`).classList.add('active');

      APP.state.activeTab = tab;

      // Invalidate map sizes after tab switch
      setTimeout(() => {
        if (tab === 'explore' && APP.maps.explore) APP.maps.explore.invalidateSize();
        if (tab === 'resilience' && APP.maps.resilience) APP.maps.resilience.invalidateSize();
      }, 100);
    });
  });
}

// ============================================================
// SIDEBAR
// ============================================================
function initSidebar() {
  const sidebar = document.getElementById('sidebar');
  const openBtn = document.getElementById('sidebar-open-btn');
  const closeBtn = document.getElementById('sidebar-close-btn');

  closeBtn.addEventListener('click', () => {
    sidebar.classList.add('collapsed');
    openBtn.classList.add('visible');
  });

  openBtn.addEventListener('click', () => {
    sidebar.classList.remove('collapsed');
    openBtn.classList.remove('visible');
  });
}

// ============================================================
// LINE FILTERS
// ============================================================
function initLineFilters() {
  const container = document.getElementById('line-filter-list');
  container.innerHTML = '';

  APP.data.lines.forEach(line => {
    const color = line.color || LINE_COLORS[line.route_id] || '#888';
    const textColor = getContrastColor(color);

    const item = document.createElement('label');
    item.className = 'line-filter-item';
    item.innerHTML = `
      <input type="checkbox" value="${line.route_id}" checked>
      <span class="line-filter-item__check" style="background:${color}; color:${textColor}"></span>
      <span class="line-filter-item__badge" style="background:${color}; color:${textColor}">${line.short_name}</span>
      <span class="line-filter-item__name">${line.long_name}</span>
    `;
    container.appendChild(item);

    item.querySelector('input').addEventListener('change', (e) => {
      if (e.target.checked) {
        APP.state.activeLines.add(line.route_id);
      } else {
        APP.state.activeLines.delete(line.route_id);
      }
      updateExploreMap();
    });
  });

  // Select all / none
  document.getElementById('filter-all').addEventListener('click', () => {
    APP.data.lines.forEach(l => APP.state.activeLines.add(l.route_id));
    container.querySelectorAll('input').forEach(cb => { cb.checked = true; });
    updateExploreMap();
  });

  document.getElementById('filter-none').addEventListener('click', () => {
    APP.state.activeLines.clear();
    container.querySelectorAll('input').forEach(cb => { cb.checked = false; });
    updateExploreMap();
  });
}

// ============================================================
// LAYER SWITCHING
// ============================================================
function initLayerSwitch() {
  document.querySelectorAll('input[name="layer"]').forEach(radio => {
    radio.addEventListener('change', (e) => {
      APP.state.activeLayer = e.target.value;
      updateExploreMap();
      updateLegend();
    });
  });
}

// ============================================================
// EXPLORE MAP
// ============================================================
function initExploreMap() {
  APP.maps.explore = L.map('map', {
    center: [45.465, 9.185],
    zoom: 13,
    zoomControl: true,
    attributionControl: true,
  });

  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; <a href="https://carto.com/">CARTO</a> &copy; <a href="https://www.openstreetmap.org/copyright">OSM</a>',
    maxZoom: 19,
  }).addTo(APP.maps.explore);

  APP.layers.edgeLayer = L.layerGroup().addTo(APP.maps.explore);
  APP.layers.walkLayer = L.layerGroup().addTo(APP.maps.explore);
  APP.layers.nodeLayer = L.layerGroup().addTo(APP.maps.explore);

  updateExploreMap();
}

function updateExploreMap() {
  const layer = APP.state.activeLayer;
  const activeLines = APP.state.activeLines;

  APP.layers.edgeLayer.clearLayers();
  APP.layers.walkLayer.clearLayers();
  APP.layers.nodeLayer.clearLayers();

  // Determine which nodes are visible
  const visibleNodes = new Set();
  APP.data.nodes.forEach(n => {
    const hasActiveLine = n.lines.some(l => activeLines.has(l));
    if (hasActiveLine) visibleNodes.add(n.name);
  });

  // --- Draw edges ---
  APP.data.edges.forEach(edge => {
    const hasActiveLine = edge.lines.some(l => activeLines.has(l));
    if (!hasActiveLine) return;

    let color, weight, opacity, dashArray = null;

    if (layer === 'standard') {
      color = LINE_COLORS[edge.lines[0]] || '#888';
      weight = 2 + edge.n_lines * 0.8;
      opacity = 0.7;
    } else if (layer === 'betweenness') {
      const eb = edge.edge_betweenness;
      color = eb > 0.7 ? '#ff0000' : eb > 0.4 ? '#ff6600' : eb > 0.2 ? '#ffaa00' : '#444';
      weight = 1.5 + eb * 5;
      opacity = 0.4 + eb * 0.6;
    } else if (layer === 'communities') {
      color = '#555';
      weight = 1.5;
      opacity = 0.3;
    } else if (layer === 'corridors') {
      const nl = edge.n_lines;
      color = nl >= 4 ? '#ff0000' : nl >= 3 ? '#ff6600' : nl >= 2 ? '#ffaa00' : '#555';
      weight = 1 + nl * 2.5;
      opacity = nl >= 2 ? 0.85 : 0.3;
    } else if (layer === 'vulnerability') {
      if (edge.is_bridge) {
        color = '#ff3d4a';
        weight = 3.5;
        opacity = 0.9;
      } else {
        color = '#444';
        weight = 1.5;
        opacity = 0.3;
      }
    } else if (layer === 'walkability') {
      color = '#555';
      weight = 1.5;
      opacity = 0.3;
    }

    const polyline = L.polyline(
      [[edge.from_lat, edge.from_lon], [edge.to_lat, edge.to_lon]],
      { color, weight, opacity, dashArray }
    );

    polyline.bindPopup(() => createEdgePopup(edge));
    APP.layers.edgeLayer.addLayer(polyline);
  });

  // --- Draw walking edges (only in walkability layer) ---
  if (layer === 'walkability') {
    APP.data.walkingEdges.forEach(we => {
      const polyline = L.polyline(
        [[we.from_lat, we.from_lon], [we.to_lat, we.to_lon]],
        { color: '#34d399', weight: 2.5, opacity: 0.7, dashArray: '6, 8' }
      );
      polyline.bindPopup(`<div class="popup-body"><b>🚶 Collegamento pedonale</b><br>${we.from} → ${we.to}<br>Distanza: ${we.distance_m}m · ${we.walk_time_min} min</div>`);
      APP.layers.walkLayer.addLayer(polyline);
    });
  }

  // --- Draw nodes ---
  APP.data.nodes.forEach(node => {
    if (!visibleNodes.has(node.name)) return;

    let radius, fillColor, fillOpacity, borderColor, borderWidth;

    if (layer === 'standard') {
      radius = node.is_interchange ? 5 + node.n_lines * 1.5 : 4;
      fillColor = node.is_interchange ? '#E3000F' : '#aaa';
      fillOpacity = node.is_interchange ? 0.9 : 0.6;
      borderColor = node.is_interchange ? '#fff' : 'transparent';
      borderWidth = node.is_interchange ? 1.5 : 0;
    } else if (layer === 'betweenness') {
      const b = node.betweenness;
      radius = 3 + b * 12;
      fillColor = b > 0.7 ? '#ff0000' : b > 0.4 ? '#ff6600' : b > 0.2 ? '#ffaa00' : b > 0.1 ? '#88aa00' : '#3388ff';
      fillOpacity = 0.5 + b * 0.5;
      borderColor = '#fff';
      borderWidth = b > 0.5 ? 1.5 : 0.5;
    } else if (layer === 'communities') {
      const commColor = COMMUNITY_COLORS[node.community % COMMUNITY_COLORS.length];
      radius = 5 + node.n_lines;
      fillColor = commColor;
      fillOpacity = 0.85;
      borderColor = '#fff';
      borderWidth = 1;
    } else if (layer === 'corridors') {
      radius = 3 + node.n_lines * 1.5;
      fillColor = node.n_lines >= 4 ? '#ff0000' : node.n_lines >= 3 ? '#ff6600' : node.n_lines >= 2 ? '#ffaa00' : '#666';
      fillOpacity = 0.7;
      borderColor = '#fff';
      borderWidth = node.n_lines >= 3 ? 1.5 : 0.5;
    } else if (layer === 'vulnerability') {
      if (node.is_articulation_point) {
        radius = 6 + node.betweenness * 6;
        fillColor = '#ff3d4a';
        fillOpacity = 0.9;
        borderColor = '#fff';
        borderWidth = 2;
      } else {
        radius = 3;
        fillColor = '#555';
        fillOpacity = 0.4;
        borderColor = 'transparent';
        borderWidth = 0;
      }
    } else if (layer === 'walkability') {
      const ws = node.walkability_score;
      if (ws > 0) {
        radius = 4 + ws * 2.5;
        fillColor = '#34d399';
        fillOpacity = 0.85;
        borderColor = '#fff';
        borderWidth = 1;
      } else {
        radius = 4;
        fillColor = '#ff3d4a';
        fillOpacity = 0.6;
        borderColor = 'transparent';
        borderWidth = 0;
      }
    }

    const marker = L.circleMarker([node.lat, node.lon], {
      radius, fillColor, fillOpacity, color: borderColor, weight: borderWidth,
    });

    marker.bindPopup(() => createNodePopup(node));

    // Tooltip with name on hover
    marker.bindTooltip(node.name, {
      permanent: false, direction: 'top', offset: [0, -8],
      className: 'leaflet-tooltip-custom',
    });

    APP.layers.nodeLayer.addLayer(marker);
  });
}

// ============================================================
// POPUP BUILDERS
// ============================================================
function createNodePopup(node) {
  const lineBadges = node.lines.map(l => {
    const color = LINE_COLORS[l] || '#888';
    const tc = getContrastColor(color);
    return `<span class="line-badge" style="background:${color};color:${tc}">${l.replace('T','')}</span>`;
  }).join('');

  let tags = '';
  if (node.is_articulation_point) tags += '<span class="popup-tag popup-tag--danger">⚠️ Punto di Articolazione</span> ';
  if (node.walkability_score === 0) tags += '<span class="popup-tag popup-tag--warning">🚫 Dead Zone</span> ';
  if (node.walkability_score >= 3) tags += `<span class="popup-tag popup-tag--success">🚶 Walk Score: ${node.walkability_score}</span> `;

  return `
    <div class="popup-header">
      <div class="popup-header__name">🚊 ${node.name}</div>
      <div class="popup-header__lines">${lineBadges}</div>
    </div>
    <div class="popup-body">
      <div class="popup-metric"><span class="popup-metric__label">Grado</span><span class="popup-metric__value">${node.degree}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">Betweenness</span><span class="popup-metric__value">${node.betweenness.toFixed(4)}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">Closeness</span><span class="popup-metric__value">${node.closeness.toFixed(4)}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">PageRank</span><span class="popup-metric__value">${node.pagerank.toFixed(6)}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">Comunità</span><span class="popup-metric__value">${node.community}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">Walkability</span><span class="popup-metric__value">${node.walkability_score} connessioni</span></div>
      ${tags ? '<div style="margin-top:6px">' + tags + '</div>' : ''}
    </div>
  `;
}

function createEdgePopup(edge) {
  const lineBadges = edge.lines.map(l => {
    const color = LINE_COLORS[l] || '#888';
    const tc = getContrastColor(color);
    return `<span class="line-badge" style="background:${color};color:${tc}">${l.replace('T','')}</span>`;
  }).join('');

  let tags = '';
  if (edge.is_bridge) tags += '<span class="popup-tag popup-tag--danger">🌉 Bridge</span>';

  return `
    <div class="popup-header">
      <div class="popup-header__name">${edge.from} → ${edge.to}</div>
      <div class="popup-header__lines">${lineBadges}</div>
    </div>
    <div class="popup-body">
      <div class="popup-metric"><span class="popup-metric__label">Tempo percorrenza</span><span class="popup-metric__value">${(edge.travel_time_sec / 60).toFixed(1)} min</span></div>
      <div class="popup-metric"><span class="popup-metric__label">Edge Betweenness</span><span class="popup-metric__value">${edge.edge_betweenness.toFixed(4)}</span></div>
      <div class="popup-metric"><span class="popup-metric__label">N. Linee</span><span class="popup-metric__value">${edge.n_lines}</span></div>
      ${tags ? '<div style="margin-top:6px">' + tags + '</div>' : ''}
    </div>
  `;
}

// ============================================================
// LEGEND
// ============================================================
function updateLegend() {
  const section = document.getElementById('legend-section');
  const content = document.getElementById('legend-content');
  const layer = APP.state.activeLayer;

  if (layer === 'standard') {
    section.style.display = 'none';
    return;
  }

  section.style.display = 'block';
  let html = '';

  if (layer === 'betweenness') {
    html = `
      <div style="display:flex;flex-direction:column;gap:4px;font-size:11px;color:var(--text-secondary)">
        <div style="display:flex;align-items:center;gap:6px"><span style="width:12px;height:12px;border-radius:50%;background:#ff0000;display:inline-block"></span> Betweenness &gt; 0.7</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:10px;height:10px;border-radius:50%;background:#ff6600;display:inline-block"></span> 0.4 – 0.7</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:8px;height:8px;border-radius:50%;background:#ffaa00;display:inline-block"></span> 0.2 – 0.4</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:6px;height:6px;border-radius:50%;background:#3388ff;display:inline-block"></span> &lt; 0.2</div>
      </div>`;
  } else if (layer === 'communities') {
    const nComm = APP.data.communities.length;
    html = `<div style="font-size:11px;color:var(--text-secondary);margin-bottom:6px">${nComm} comunità (Louvain, Q=${APP.data.stats.modularity})</div>`;
    html += '<div style="display:flex;flex-wrap:wrap;gap:4px">';
    APP.data.communities.forEach((c, i) => {
      const color = COMMUNITY_COLORS[i % COMMUNITY_COLORS.length];
      html += `<span style="width:14px;height:14px;border-radius:3px;background:${color};display:inline-block" title="Comunità ${i}: ${c.size} fermate"></span>`;
    });
    html += '</div>';
  } else if (layer === 'corridors') {
    html = `
      <div style="display:flex;flex-direction:column;gap:4px;font-size:11px;color:var(--text-secondary)">
        <div style="display:flex;align-items:center;gap:6px"><span style="width:20px;height:4px;background:#ff0000;display:inline-block;border-radius:2px"></span> 4 linee condivise</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:16px;height:3px;background:#ff6600;display:inline-block;border-radius:2px"></span> 3 linee</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:12px;height:2px;background:#ffaa00;display:inline-block;border-radius:2px"></span> 2 linee</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:8px;height:1px;background:#555;display:inline-block;border-radius:2px"></span> 1 linea</div>
      </div>`;
  } else if (layer === 'vulnerability') {
    html = `
      <div style="display:flex;flex-direction:column;gap:4px;font-size:11px;color:var(--text-secondary)">
        <div style="display:flex;align-items:center;gap:6px"><span style="width:12px;height:12px;border-radius:50%;background:#ff3d4a;border:2px solid #fff;display:inline-block"></span> Punto di articolazione (${APP.data.stats.n_articulation_points})</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:20px;height:3px;background:#ff3d4a;display:inline-block;border-radius:2px"></span> Bridge (${APP.data.stats.n_bridges})</div>
      </div>`;
  } else if (layer === 'walkability') {
    html = `
      <div style="display:flex;flex-direction:column;gap:4px;font-size:11px;color:var(--text-secondary)">
        <div style="display:flex;align-items:center;gap:6px"><span style="width:12px;height:12px;border-radius:50%;background:#34d399;display:inline-block"></span> Fermata con alternative pedonali (${APP.data.stats.walkability.n_walkable_stops})</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:12px;height:12px;border-radius:50%;background:#ff3d4a;display:inline-block"></span> Dead zone (${APP.data.stats.walkability.n_dead_zones})</div>
        <div style="display:flex;align-items:center;gap:6px"><span style="width:20px;height:2px;background:#34d399;display:inline-block;border-radius:2px;border-top:2px dashed #34d399"></span> Arco pedonale (&lt; 350m)</div>
      </div>`;
  }

  content.innerHTML = html;
}

// ============================================================
// RESILIENCE TAB
// ============================================================
function initResilienceMap() {
  APP.maps.resilience = L.map('resilience-map', {
    center: [45.465, 9.185],
    zoom: 12,
    zoomControl: true,
  });

  L.tileLayer('https://{s}.basemaps.cartocdn.com/dark_all/{z}/{x}/{y}{r}.png', {
    attribution: '&copy; CARTO &copy; OSM',
    maxZoom: 19,
  }).addTo(APP.maps.resilience);

  APP.resilienceLayers.edgeLayer = L.layerGroup().addTo(APP.maps.resilience);
  APP.resilienceLayers.walkLayer = L.layerGroup().addTo(APP.maps.resilience);
  APP.resilienceLayers.nodeLayer = L.layerGroup().addTo(APP.maps.resilience);
}

function initResilienceControls() {
  // Strategy buttons
  document.querySelectorAll('.strategy-btn').forEach(btn => {
    btn.addEventListener('click', () => {
      document.querySelectorAll('.strategy-btn').forEach(b => b.classList.remove('active'));
      btn.classList.add('active');
      APP.state.resilienceStrategy = btn.dataset.strategy;
      updateResilienceSliderMax();
      updateResilience();
    });
  });

  // Slider
  const slider = document.getElementById('resilience-slider');
  slider.addEventListener('input', () => {
    APP.state.resilienceStep = parseInt(slider.value);
    document.getElementById('slider-value').textContent = slider.value + ' / ' + slider.max;
    updateResilience();
  });

  // Play button
  const playBtn = document.getElementById('play-btn');
  playBtn.addEventListener('click', () => {
    if (APP.state.playing) {
      stopPlayback();
    } else {
      startPlayback();
    }
  });

  // Walk toggle
  const walkToggle = document.getElementById('walk-toggle');
  walkToggle.addEventListener('click', () => {
    APP.state.walkToggle = !APP.state.walkToggle;
    walkToggle.classList.toggle('active', APP.state.walkToggle);
    updateResilience();
  });

  updateResilienceSliderMax();
}

function updateResilienceSliderMax() {
  const strategy = APP.state.resilienceStrategy;
  const resData = APP.data.resilience[strategy];
  const slider = document.getElementById('resilience-slider');
  const maxStep = resData.fraction_removed.length - 1;
  slider.max = maxStep;
  slider.value = 0;
  APP.state.resilienceStep = 0;
  document.getElementById('slider-value').textContent = '0 / ' + maxStep;
}

function startPlayback() {
  APP.state.playing = true;
  const playBtn = document.getElementById('play-btn');
  playBtn.textContent = '⏸';
  playBtn.classList.add('playing');

  const slider = document.getElementById('resilience-slider');
  const max = parseInt(slider.max);

  APP.state.playInterval = setInterval(() => {
    let next = APP.state.resilienceStep + 1;
    if (next > max) {
      stopPlayback();
      return;
    }
    APP.state.resilienceStep = next;
    slider.value = next;
    document.getElementById('slider-value').textContent = next + ' / ' + max;
    updateResilience();
  }, 150);
}

function stopPlayback() {
  APP.state.playing = false;
  const playBtn = document.getElementById('play-btn');
  playBtn.textContent = '▶';
  playBtn.classList.remove('playing');
  if (APP.state.playInterval) {
    clearInterval(APP.state.playInterval);
    APP.state.playInterval = null;
  }
}

function updateResilience() {
  const strategy = APP.state.resilienceStrategy;
  const step = APP.state.resilienceStep;
  const resData = APP.data.resilience[strategy];
  const walkKey = strategy + '_walk';
  const walkData = APP.data.resilience[walkKey];
  const attackOrder = APP.data.resilience.attack_orders[strategy];
  const showWalk = APP.state.walkToggle && walkData;

  // Get removed nodes for current step — step index = number of nodes removed (1 per step)
  const numRemoved = step;
  const removedSet = new Set(attackOrder.slice(0, numRemoved));

  // Pick the correct data source depending on walk toggle
  const activeData = showWalk ? walkData : resData;
  const eff = activeData.efficiency[step] || 0;
  const lcc = activeData.lcc_fraction[step] || 0;
  const nComps = activeData.n_components ? activeData.n_components[step] : 1;

  document.getElementById('stat-efficiency').textContent = (eff * 100).toFixed(1) + '%';
  document.getElementById('stat-lcc').textContent = (lcc * 100).toFixed(1) + '%';
  document.getElementById('stat-components').textContent = nComps;

  // Rebound = relative gain from walkability
  if (showWalk && step > 0) {
    const effTram = resData.efficiency[step] || 0;
    const effWalk = walkData.efficiency[step] || 0;
    const baseTram = resData.efficiency[0] || 1;
    const loss = baseTram - effTram;
    if (loss > 0.001) {
      const rebound = ((effWalk - effTram) / loss) * 100;
      document.getElementById('stat-rebound').textContent = rebound > 0 ? '+' + rebound.toFixed(0) + '%' : rebound.toFixed(0) + '%';
    } else {
      document.getElementById('stat-rebound').textContent = '—';
    }
  } else {
    document.getElementById('stat-rebound').textContent = '—';
  }

  // Update charts
  updateResilienceCharts(strategy, step);

  // Update map
  updateResilienceMap(removedSet);
}

function updateResilienceMap(removedSet) {
  APP.resilienceLayers.edgeLayer.clearLayers();
  APP.resilienceLayers.walkLayer.clearLayers();
  APP.resilienceLayers.nodeLayer.clearLayers();

  // Draw edges (skip if both endpoints removed)
  APP.data.edges.forEach(edge => {
    const fromRemoved = removedSet.has(edge.from);
    const toRemoved = removedSet.has(edge.to);
    if (fromRemoved || toRemoved) return;

    const polyline = L.polyline(
      [[edge.from_lat, edge.from_lon], [edge.to_lat, edge.to_lon]],
      { color: LINE_COLORS[edge.lines[0]] || '#888', weight: 2, opacity: 0.6 }
    );
    APP.resilienceLayers.edgeLayer.addLayer(polyline);
  });

  // Draw walking edges if toggle active
  if (APP.state.walkToggle) {
    APP.data.walkingEdges.forEach(we => {
      const fromRemoved = removedSet.has(we.from);
      const toRemoved = removedSet.has(we.to);
      if (fromRemoved || toRemoved) return;

      const polyline = L.polyline(
        [[we.from_lat, we.from_lon], [we.to_lat, we.to_lon]],
        { color: '#34d399', weight: 2, opacity: 0.6, dashArray: '5, 8' }
      );
      APP.resilienceLayers.walkLayer.addLayer(polyline);
    });
  }

  // Draw nodes
  APP.data.nodes.forEach(node => {
    const removed = removedSet.has(node.name);
    const marker = L.circleMarker([node.lat, node.lon], {
      radius: removed ? 5 : 4,
      fillColor: removed ? '#555' : (node.is_interchange ? '#8ab4f8' : '#aaa'),
      fillOpacity: removed ? 0.3 : 0.7,
      color: removed ? '#ff3d4a' : 'transparent',
      weight: removed ? 2 : 0,
    });

    if (removed) {
      marker.bindTooltip(`❌ ${node.name} (rimossa)`, { direction: 'top', offset: [0, -8] });
    } else {
      marker.bindTooltip(node.name, { direction: 'top', offset: [0, -8] });
    }

    APP.resilienceLayers.nodeLayer.addLayer(marker);
  });
}

// ============================================================
// RESILIENCE CHARTS
// ============================================================
function initResilienceCharts() {
  const chartOpts = {
    responsive: true,
    maintainAspectRatio: false,
    animation: { duration: 300 },
    plugins: {
      legend: { display: true, labels: { color: '#9aa0a6', font: { size: 11 }, boxWidth: 12, padding: 8 } },
    },
    scales: {
      x: {
        title: { display: true, text: '% Nodi Rimossi', color: '#9aa0a6', font: { size: 10 } },
        ticks: { color: '#5f6368', font: { size: 9 } },
        grid: { color: 'rgba(255,255,255,0.04)' },
      },
      y: {
        min: 0, max: 1.05,
        ticks: { color: '#5f6368', font: { size: 9 } },
        grid: { color: 'rgba(255,255,255,0.04)' },
      },
    },
  };

  APP.charts.efficiency = new Chart(document.getElementById('chart-efficiency'), {
    type: 'line',
    data: { labels: [], datasets: [] },
    options: { ...chartOpts },
  });

  APP.charts.lcc = new Chart(document.getElementById('chart-lcc'), {
    type: 'line',
    data: { labels: [], datasets: [] },
    options: { ...chartOpts },
  });
}

function updateResilienceCharts(strategy, currentStep) {
  const res = APP.data.resilience;
  const strategies = ['random', 'betweenness', 'degree'];
  const colors = { random: '#8ab4f8', betweenness: '#ff3d4a', degree: '#f59e0b' };
  const labels = { random: 'Random', betweenness: 'Betweenness', degree: 'Degree' };

  // --- Efficiency chart ---
  const effDatasets = strategies.map(s => ({
    label: labels[s],
    data: res[s].fraction_removed.map((fr, i) => ({ x: (fr * 100).toFixed(1), y: res[s].efficiency[i] })),
    borderColor: colors[s],
    backgroundColor: 'transparent',
    borderWidth: s === strategy ? 2.5 : 1,
    pointRadius: 0,
    tension: 0.3,
    borderDash: s === strategy ? [] : [4, 4],
  }));

  // Add walk curves if toggle active — for ALL strategies
  if (APP.state.walkToggle) {
    strategies.forEach(s => {
      const walkKey = s + '_walk';
      if (res[walkKey]) {
        effDatasets.push({
          label: labels[s] + ' + Walk',
          data: res[walkKey].fraction_removed.map((fr, i) => ({ x: (fr * 100).toFixed(1), y: res[walkKey].efficiency[i] })),
          borderColor: '#34d399',
          backgroundColor: s === strategy ? 'rgba(52, 211, 153, 0.08)' : 'transparent',
          borderWidth: s === strategy ? 2.5 : 1,
          pointRadius: 0,
          tension: 0.3,
          borderDash: s === strategy ? [] : [4, 4],
          fill: s === strategy ? { target: strategies.indexOf(s), above: 'rgba(52,211,153,0.08)' } : false,
        });
      }
    });
  }

  APP.charts.efficiency.data = {
    labels: res[strategy].fraction_removed.map(fr => (fr * 100).toFixed(0) + '%'),
    datasets: effDatasets,
  };
  APP.charts.efficiency.update('none');

  // --- LCC chart ---
  const lccDatasets = strategies.map(s => ({
    label: labels[s],
    data: res[s].lcc_fraction,
    borderColor: colors[s],
    backgroundColor: 'transparent',
    borderWidth: s === strategy ? 2.5 : 1,
    pointRadius: 0,
    tension: 0.3,
    borderDash: s === strategy ? [] : [4, 4],
  }));

  if (APP.state.walkToggle) {
    strategies.forEach(s => {
      const walkKey = s + '_walk';
      if (res[walkKey]) {
        lccDatasets.push({
          label: labels[s] + ' + Walk',
          data: res[walkKey].lcc_fraction,
          borderColor: '#34d399',
          backgroundColor: 'transparent',
          borderWidth: s === strategy ? 2.5 : 1,
          pointRadius: 0,
          tension: 0.3,
          borderDash: s === strategy ? [] : [4, 4],
        });
      }
    });
  }

  APP.charts.lcc.data = {
    labels: res[strategy].fraction_removed.map(fr => (fr * 100).toFixed(0) + '%'),
    datasets: lccDatasets,
  };
  APP.charts.lcc.update('none');
}

// ============================================================
// STATISTICS TAB
// ============================================================
function initStats() {
  const s = APP.data.stats;

  // Property cards
  const props = [
    { icon: '🔵', value: s.n_nodes, label: 'Fermate (Nodi)' },
    { icon: '🔗', value: s.n_edges, label: 'Connessioni (Archi)' },
    { icon: '📐', value: s.density.toFixed(4), label: 'Densità' },
    { icon: '📊', value: s.avg_degree.toFixed(2), label: 'Grado Medio' },
    { icon: '⭐', value: s.max_degree, label: `Grado Max (${s.max_degree_node})` },
    { icon: '📏', value: s.diameter, label: 'Diametro (hops)' },
    { icon: '🛤️', value: s.avg_path_length.toFixed(2), label: 'Cammino Medio' },
    { icon: '🔺', value: s.clustering_coefficient.toFixed(4), label: 'Clustering Coefficient' },
    { icon: '⚡', value: s.global_efficiency_unweighted.toFixed(4), label: 'Efficienza Globale' },
    { icon: '🏘️', value: s.n_communities, label: 'Comunità (Louvain)' },
    { icon: '🔄', value: s.n_interchanges, label: 'Interscambi' },
    { icon: '⚠️', value: s.n_articulation_points, label: 'Punti di Articolazione' },
    { icon: '🌉', value: s.n_bridges, label: 'Bridges' },
    { icon: '🚶', value: s.walkability.n_walking_edges, label: 'Archi Pedonali' },
  ];

  const grid = document.getElementById('property-grid');
  grid.innerHTML = props.map(p => `
    <div class="property-card">
      <div class="property-card__icon">${p.icon}</div>
      <div class="property-card__value">${p.value}</div>
      <div class="property-card__label">${p.label}</div>
    </div>
  `).join('');

  // Small-world
  const sw = s.small_world;
  const swProps = [
    { icon: '🔺', value: sw.C_real.toFixed(4), label: 'C (reale)' },
    { icon: '🎲', value: sw.C_rand.toFixed(4), label: 'C (random)' },
    { icon: '🛤️', value: sw.L_real.toFixed(2), label: 'L (reale)' },
    { icon: '🎲', value: sw.L_rand.toFixed(2), label: 'L (random)' },
    { icon: 'γ', value: sw.gamma.toFixed(2), label: 'γ = C/C_rand' },
    { icon: 'λ', value: sw.lambda.toFixed(2), label: 'λ = L/L_rand' },
    { icon: 'σ', value: sw.sigma.toFixed(2), label: 'σ (Small-World)' },
    { icon: sw.sigma > 1 ? '✅' : '❌', value: sw.sigma > 1 ? 'Sì' : 'No', label: 'È Small-World?' },
  ];

  const swGrid = document.getElementById('smallworld-grid');
  swGrid.innerHTML = swProps.map(p => `
    <div class="property-card">
      <div class="property-card__icon">${p.icon}</div>
      <div class="property-card__value">${p.value}</div>
      <div class="property-card__label">${p.label}</div>
    </div>
  `).join('');

  // Degree distribution chart
  initDegreeChart();

  // Centrality table
  initCentralityTable();

  // Corridors table
  initCorridorsTable();
}

function initDegreeChart() {
  const dist = APP.data.stats.degree_distribution;
  const degs = Object.keys(dist).map(Number).sort((a, b) => a - b);
  const counts = degs.map(d => dist[String(d)]);

  APP.charts.degree = new Chart(document.getElementById('chart-degree'), {
    type: 'bar',
    data: {
      labels: degs.map(d => 'Grado ' + d),
      datasets: [{
        label: 'Numero di fermate',
        data: counts,
        backgroundColor: 'rgba(138, 180, 248, 0.6)',
        borderColor: 'rgba(138, 180, 248, 1)',
        borderWidth: 1,
        borderRadius: 4,
      }],
    },
    options: {
      responsive: true,
      maintainAspectRatio: false,
      plugins: {
        legend: { display: false },
      },
      scales: {
        x: { ticks: { color: '#9aa0a6', font: { size: 11 } }, grid: { display: false } },
        y: {
          title: { display: true, text: 'Conteggio', color: '#9aa0a6' },
          ticks: { color: '#5f6368' },
          grid: { color: 'rgba(255,255,255,0.04)' },
        },
      },
    },
  });
}

function initCentralityTable() {
  const sorted = [...APP.data.nodes].sort((a, b) => b.betweenness - a.betweenness).slice(0, 15);
  const tbody = document.getElementById('centrality-tbody');

  tbody.innerHTML = sorted.map(n => {
    const lineBadges = n.lines.map(l => {
      const color = LINE_COLORS[l] || '#888';
      const tc = getContrastColor(color);
      return `<span class="line-badge" style="background:${color};color:${tc}">${l.replace('T','')}</span>`;
    }).join('');

    return `<tr>
      <td class="stop-name" data-stop="${n.name}">${n.name}</td>
      <td class="metric-value">${n.degree}</td>
      <td>${lineBadges}</td>
      <td class="metric-value">${n.betweenness.toFixed(4)}</td>
      <td class="metric-value">${n.closeness.toFixed(4)}</td>
      <td class="metric-value">${n.eigenvector.toFixed(4)}</td>
      <td class="metric-value">${n.pagerank.toFixed(6)}</td>
    </tr>`;
  }).join('');

  // Click to highlight on map
  tbody.querySelectorAll('.stop-name').forEach(el => {
    el.addEventListener('click', () => {
      const name = el.dataset.stop;
      const node = APP.nodesByName[name];
      if (node && APP.maps.explore) {
        // Switch to explore tab
        document.querySelector('.nav-tab[data-tab="explore"]').click();
        setTimeout(() => {
          APP.maps.explore.setView([node.lat, node.lon], 16);
        }, 200);
      }
    });
  });

  // Sortable headers
  document.querySelectorAll('#centrality-table th[data-sort]').forEach(th => {
    th.addEventListener('click', () => {
      const key = th.dataset.sort;
      const allNodes = [...APP.data.nodes];
      const isDesc = th.classList.contains('sorted-desc');

      document.querySelectorAll('#centrality-table th').forEach(h => {
        h.classList.remove('sorted-asc', 'sorted-desc');
      });

      if (key === 'name') {
        allNodes.sort((a, b) => isDesc ? a.name.localeCompare(b.name) : b.name.localeCompare(a.name));
      } else {
        allNodes.sort((a, b) => isDesc ? a[key] - b[key] : b[key] - a[key]);
      }

      th.classList.add(isDesc ? 'sorted-asc' : 'sorted-desc');

      // Re-render top 15
      const top15 = allNodes.slice(0, 15);
      const tbodyEl = document.getElementById('centrality-tbody');
      tbodyEl.innerHTML = top15.map(n => {
        const lineBadges = n.lines.map(l => {
          const color = LINE_COLORS[l] || '#888';
          const tc = getContrastColor(color);
          return `<span class="line-badge" style="background:${color};color:${tc}">${l.replace('T','')}</span>`;
        }).join('');

        return `<tr>
          <td class="stop-name" data-stop="${n.name}">${n.name}</td>
          <td class="metric-value">${n.degree}</td>
          <td>${lineBadges}</td>
          <td class="metric-value">${n.betweenness.toFixed(4)}</td>
          <td class="metric-value">${n.closeness.toFixed(4)}</td>
          <td class="metric-value">${n.eigenvector.toFixed(4)}</td>
          <td class="metric-value">${n.pagerank.toFixed(6)}</td>
        </tr>`;
      }).join('');
    });
  });
}

function initCorridorsTable() {
  const sorted = [...APP.data.edges].sort((a, b) => b.edge_betweenness - a.edge_betweenness).slice(0, 20);
  const tbody = document.getElementById('corridors-tbody');

  tbody.innerHTML = sorted.map(e => {
    const lineBadges = e.lines.map(l => {
      const color = LINE_COLORS[l] || '#888';
      const tc = getContrastColor(color);
      return `<span class="line-badge" style="background:${color};color:${tc}">${l.replace('T','')}</span>`;
    }).join('');

    return `<tr>
      <td>${e.from}</td>
      <td>${e.to}</td>
      <td class="metric-value">${e.edge_betweenness.toFixed(4)}</td>
      <td>${lineBadges}</td>
      <td>${e.is_bridge ? '<span class="popup-tag popup-tag--danger" style="margin:0">🌉 Sì</span>' : '—'}</td>
    </tr>`;
  }).join('');
}

// ============================================================
// INIT
// ============================================================
async function init() {
  try {
    await loadData();

    // Update header counts
    document.getElementById('node-count').textContent = APP.data.stats.n_nodes + ' fermate';
    document.getElementById('edge-count').textContent = APP.data.stats.n_edges + ' connessioni';

    initTabs();
    initSidebar();
    initLineFilters();
    initLayerSwitch();
    initExploreMap();
    initResilienceMap();
    initResilienceControls();
    initResilienceCharts();
    updateResilience();
    initStats();

    // Hide loading
    document.getElementById('loading-overlay').classList.add('hidden');
  } catch (err) {
    console.error('Initialization error:', err);
    document.querySelector('.loading-text').textContent = 'Errore nel caricamento dei dati. Assicurati di servire la dashboard con un server HTTP.';
  }
}

// Start
document.addEventListener('DOMContentLoaded', init);
