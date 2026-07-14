#!/usr/bin/env python3
"""
Pre-processing script for the ATM Tram Network Dashboard.
Reads GTFS data, builds the tram network graph, computes all metrics,
and exports JSON files for the interactive dashboard.

Usage:
    python preprocess_data.py
"""

import os
import sys
import json
import random
import numpy as np
import pandas as pd
from collections import defaultdict
from math import radians, sin, cos, sqrt, atan2

try:
    import igraph as ig
except ImportError:
    print("ERROR: python-igraph is required. Install with: pip install python-igraph")
    sys.exit(1)

# ============================================================
# Configuration
# ============================================================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_DIR = os.path.dirname(SCRIPT_DIR)
DATA_DIR = os.path.join(PROJECT_DIR, 'ATM')
OUTPUT_DIR = os.path.join(SCRIPT_DIR, 'data')

WALK_RADIUS_M = 350       # maximum walkable distance (metres)
WALK_SPEED_MS = 1.2       # pedestrian speed (m/s)
N_RANDOM_SW = 100         # random graphs for small-world test
RESILIENCE_STEPS = 30     # number of steps in resilience simulation
RESILIENCE_MAX_FRAC = 0.5 # max fraction of nodes to remove

# Line colors (same as notebook)
LINE_COLORS = {
    'T1':  '#E6194B', 'T2':  '#3CB44B', 'T3':  '#FFE119',
    'T4':  '#4363D8', 'T5':  '#F58231', 'T7':  '#911EB4',
    'T9':  '#42D4F4', 'T10': '#F032E6', 'T12': '#BFEF45',
    'T14': '#FABED4', 'T15': '#469990', 'T16': '#DCBEFF',
    'T19': '#9A6324', 'T24': '#800000', 'T27': '#AAFFC3',
    'T31': '#808000', 'T33': '#000075',
}

os.makedirs(OUTPUT_DIR, exist_ok=True)


# ============================================================
# Utility functions
# ============================================================
def time_to_seconds(t):
    """Convert HH:MM:SS time string to seconds from midnight."""
    parts = str(t).split(':')
    return int(parts[0]) * 3600 + int(parts[1]) * 60 + int(parts[2])


def haversine_m(lat1, lon1, lat2, lon2):
    """Haversine distance in metres between two GPS coordinates."""
    R = 6_371_000
    dlat = radians(lat2 - lat1)
    dlon = radians(lon2 - lon1)
    a = sin(dlat / 2) ** 2 + cos(radians(lat1)) * cos(radians(lat2)) * sin(dlon / 2) ** 2
    return R * 2 * atan2(sqrt(a), sqrt(1 - a))


def compute_global_efficiency(graph):
    """Compute global efficiency of a graph (weighted by travel time)."""
    n = graph.vcount()
    if n < 2:
        return 0.0
    sp = graph.shortest_paths(weights='weight')
    total = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            d = sp[i][j]
            if d > 0 and d != float('inf'):
                total += 1.0 / d
    return 2.0 * total / (n * (n - 1))


def compute_global_efficiency_unweighted(graph):
    """Compute global efficiency of a graph (unweighted)."""
    n = graph.vcount()
    if n < 2:
        return 0.0
    sp = graph.shortest_paths()
    total = 0.0
    for i in range(n):
        for j in range(i + 1, n):
            d = sp[i][j]
            if d > 0 and d != float('inf'):
                total += 1.0 / d
    return 2.0 * total / (n * (n - 1))


# ============================================================
# Step 1: Load GTFS Data
# ============================================================
print("=" * 60)
print("STEP 1: Loading GTFS data...")
print("=" * 60)

routes = pd.read_csv(os.path.join(DATA_DIR, 'routes.txt'))
trips = pd.read_csv(os.path.join(DATA_DIR, 'trips.txt'), dtype={'shape_id': str})
stops = pd.read_csv(os.path.join(DATA_DIR, 'stops.txt'), dtype={'stop_id': str})

# Filter tram routes (route_type == 0)
tram_routes = routes[routes['route_type'] == 0]
tram_route_ids = set(tram_routes['route_id'].tolist())
tram_trips = trips[trips['route_id'].isin(tram_route_ids)]

print(f"  Tram lines: {len(tram_routes)}")
print(f"  Tram trips: {len(tram_trips)}")


# ============================================================
# Step 2: Select Representative Trips
# ============================================================
print("\nSTEP 2: Selecting representative trips...")

# Get stop counts per trip
trip_ids_set = set(tram_trips['trip_id'].tolist())
trip_stop_counts = {}

for chunk in pd.read_csv(os.path.join(DATA_DIR, 'stop_times.txt'),
                          chunksize=200000, dtype={'stop_id': str}, low_memory=False):
    for tid, group in chunk[chunk['trip_id'].isin(trip_ids_set)].groupby('trip_id'):
        trip_stop_counts[tid] = len(group)

print(f"  Found stop counts for {len(trip_stop_counts)} trips.")

# Select representative trips per route/direction/shape
representative_trips = defaultdict(list)
all_trip_ids = []

for route_id in sorted(tram_route_ids, key=lambda x: (len(x), x)):
    route_trips = tram_trips[tram_trips['route_id'] == route_id]
    for (dir_id, shape_id), group in route_trips.groupby(['direction_id', 'shape_id']):
        group_trip_ids = group['trip_id'].tolist()
        valid = [(tid, trip_stop_counts.get(tid, 0)) for tid in group_trip_ids]
        valid = [(tid, cnt) for tid, cnt in valid if cnt > 0]
        if valid:
            best_trip = max(valid, key=lambda x: x[1])[0]
            representative_trips[route_id].append(best_trip)
            all_trip_ids.append(best_trip)

total_trips = sum(len(v) for v in representative_trips.values())
print(f"  Selected {total_trips} representative trips across {len(representative_trips)} lines.")


# ============================================================
# Step 3: Load Stop Times for Representative Trips
# ============================================================
print("\nSTEP 3: Loading stop times...")

all_trip_ids_set = set(all_trip_ids)
st_list = []
for chunk in pd.read_csv(os.path.join(DATA_DIR, 'stop_times.txt'),
                          chunksize=200000, dtype={'stop_id': str}, low_memory=False):
    filtered = chunk[chunk['trip_id'].isin(all_trip_ids_set)]
    if len(filtered) > 0:
        st_list.append(filtered)

stop_times = pd.concat(st_list, ignore_index=True)
stop_times = stop_times.merge(
    stops[['stop_id', 'stop_name', 'stop_lat', 'stop_lon']],
    on='stop_id'
)
stop_times = stop_times.sort_values(['trip_id', 'stop_sequence'])

trip_route_map = dict(zip(trips['trip_id'], trips['route_id']))
stop_times['route_id'] = stop_times['trip_id'].map(trip_route_map)

print(f"  Loaded {len(stop_times)} stop_time records.")


# ============================================================
# Step 4: Build the Tram Graph
# ============================================================
print("\nSTEP 4: Building tram network graph...")

edges_data = []
station_lines = defaultdict(set)
station_coords = {}

for route_id, trip_ids_list in representative_trips.items():
    for trip_id in trip_ids_list:
        trip_stops = stop_times[stop_times['trip_id'] == trip_id].sort_values('stop_sequence')
        if len(trip_stops) < 2:
            continue
        names_list = trip_stops['stop_name'].tolist()
        times_list = trip_stops['arrival_time'].tolist()
        lats = trip_stops['stop_lat'].tolist()
        lons = trip_stops['stop_lon'].tolist()

        for i in range(len(names_list)):
            stn = names_list[i]
            station_lines[stn].add(route_id)
            if stn not in station_coords:
                station_coords[stn] = (lats[i], lons[i])

            if i > 0:
                stn_prev = names_list[i - 1]
                if stn_prev == stn:
                    continue
                try:
                    t_prev = time_to_seconds(times_list[i - 1])
                    t_curr = time_to_seconds(times_list[i])
                    travel_time = abs(t_curr - t_prev)
                    if travel_time == 0:
                        travel_time = 60
                except Exception:
                    travel_time = 60

                edge_key = tuple(sorted([stn_prev, stn]))
                edges_data.append((edge_key[0], edge_key[1], travel_time, route_id))

# Deduplicate edges
edge_dict = {}
edge_lines = defaultdict(set)
for a, b, tt, line in edges_data:
    key = (a, b)
    if key not in edge_dict:
        edge_dict[key] = []
    edge_dict[key].append(tt)
    edge_lines[key].add(line)

final_edges = []
for (a, b), times in edge_dict.items():
    avg_time = np.mean(times)
    lines = edge_lines[(a, b)]
    final_edges.append((a, b, avg_time, lines))

# Build igraph
all_stations = sorted(station_coords.keys())
station_to_idx = {s: i for i, s in enumerate(all_stations)}

G = ig.Graph(directed=False)
G.add_vertices(len(all_stations))

G.vs['name'] = all_stations
G.vs['label'] = all_stations
G.vs['lat'] = [station_coords[s][0] for s in all_stations]
G.vs['lon'] = [station_coords[s][1] for s in all_stations]
G.vs['lines'] = [sorted(station_lines[s], key=lambda x: (len(x), x)) for s in all_stations]
G.vs['n_lines'] = [len(station_lines[s]) for s in all_stations]
G.vs['is_interchange'] = [len(station_lines[s]) > 1 for s in all_stations]

edge_list = []
edge_weights = []
edge_line_attr = []

for a, b, tt, lines in final_edges:
    if a in station_to_idx and b in station_to_idx:
        edge_list.append((station_to_idx[a], station_to_idx[b]))
        edge_weights.append(tt)
        edge_line_attr.append(sorted(lines, key=lambda x: (len(x), x)))

G.add_edges(edge_list)
G.es['weight'] = edge_weights
G.es['travel_time_sec'] = edge_weights
G.es['travel_time_min'] = [w / 60 for w in edge_weights]
G.es['lines'] = edge_line_attr
G.es['n_lines'] = [len(lines) for lines in edge_line_attr]

print(f"  Nodes: {G.vcount()}")
print(f"  Edges: {G.ecount()}")
print(f"  Connected: {G.is_connected()}")


# ============================================================
# Step 5: Compute Centrality Metrics
# ============================================================
print("\nSTEP 5: Computing centrality metrics...")

n = G.vcount()
degree_cent = [d / (n - 1) for d in G.degree()]

betweenness = G.betweenness()
max_bet = max(betweenness) if max(betweenness) > 0 else 1
betweenness_norm = [b / max_bet for b in betweenness]

closeness = G.closeness()
eigenvector = G.eigenvector_centrality()
pagerank = G.pagerank()

G.vs['degree_centrality'] = degree_cent
G.vs['betweenness'] = betweenness
G.vs['betweenness_norm'] = betweenness_norm
G.vs['closeness'] = closeness
G.vs['eigenvector'] = eigenvector
G.vs['pagerank'] = pagerank

print("  Done: betweenness, closeness, eigenvector, pagerank")


# ============================================================
# Step 6: Edge Betweenness
# ============================================================
print("\nSTEP 6: Computing edge betweenness...")

edge_bet = G.edge_betweenness()
max_eb = max(edge_bet) if max(edge_bet) > 0 else 1
edge_bet_norm = [b / max_eb for b in edge_bet]
G.es['edge_betweenness'] = edge_bet
G.es['edge_betweenness_norm'] = edge_bet_norm

print(f"  Done: {len(edge_bet)} edges processed")


# ============================================================
# Step 7: Community Detection (Louvain)
# ============================================================
print("\nSTEP 7: Community detection (Louvain)...")

communities = G.community_multilevel()
G.vs['community'] = communities.membership
modularity = communities.modularity

print(f"  Communities: {len(communities)}")
print(f"  Modularity: {modularity:.4f}")


# ============================================================
# Step 8: Articulation Points & Bridges
# ============================================================
print("\nSTEP 8: Finding articulation points & bridges...")

art_points = set(G.articulation_points())
bridges = set(G.bridges())

G.vs['is_articulation'] = [i in art_points for i in range(G.vcount())]
G.es['is_bridge'] = [i in bridges for i in range(G.ecount())]

print(f"  Articulation points: {len(art_points)}")
print(f"  Bridges: {len(bridges)}")


# ============================================================
# Step 9: Walkability Buffer
# ============================================================
print("\nSTEP 9: Building walkability-augmented graph...")

G_walk = G.copy()
walk_edge_details = []
n_stops = G.vcount()

for i in range(n_stops):
    for j in range(i + 1, n_stops):
        lines_i = set(G.vs[i]['lines'])
        lines_j = set(G.vs[j]['lines'])
        if lines_i & lines_j:
            continue
        if G.are_adjacent(i, j):
            continue

        dist = haversine_m(G.vs[i]['lat'], G.vs[i]['lon'],
                           G.vs[j]['lat'], G.vs[j]['lon'])

        if dist <= WALK_RADIUS_M:
            walk_time_sec = dist / WALK_SPEED_MS
            G_walk.add_edge(i, j,
                            weight=walk_time_sec,
                            travel_time_sec=walk_time_sec,
                            travel_time_min=walk_time_sec / 60,
                            lines=['WALK'],
                            n_lines=0,
                            edge_betweenness=0,
                            edge_betweenness_norm=0,
                            is_bridge=False)

            walk_edge_details.append({
                'from': G.vs[i]['name'],
                'to': G.vs[j]['name'],
                'from_lat': G.vs[i]['lat'],
                'from_lon': G.vs[i]['lon'],
                'to_lat': G.vs[j]['lat'],
                'to_lon': G.vs[j]['lon'],
                'distance_m': round(dist, 1),
                'walk_time_min': round(walk_time_sec / 60, 1)
            })

# Walkability score per stop
walk_connections = defaultdict(list)
for wd in walk_edge_details:
    walk_connections[wd['from']].append(wd['to'])
    walk_connections[wd['to']].append(wd['from'])

G.vs['walkability_score'] = [len(walk_connections.get(v['name'], [])) for v in G.vs]

print(f"  Walking edges added: {len(walk_edge_details)}")
print(f"  Augmented graph edges: {G_walk.ecount()}")


# ============================================================
# Step 10: Network Statistics
# ============================================================
print("\nSTEP 10: Computing network statistics...")

n_nodes = G.vcount()
m_edges = G.ecount()
density = G.density()
avg_degree = np.mean(G.degree())
max_degree = max(G.degree())
max_degree_node = G.vs[np.argmax(G.degree())]['name']

print("  Computing diameter and avg path length...")
diameter_unw = G.diameter()
avg_path_length = G.average_path_length()
transitivity = G.transitivity_undirected()

print("  Computing global efficiency (unweighted)...")
global_eff_unw = compute_global_efficiency_unweighted(G)

print("  Computing global efficiency (weighted)...")
global_eff = compute_global_efficiency(G)

# Local efficiency
print("  Computing local efficiency...")
local_effs = []
for v in range(n_nodes):
    neighbors = G.neighbors(v)
    if len(neighbors) < 2:
        local_effs.append(0.0)
    else:
        subg = G.subgraph(neighbors)
        local_effs.append(compute_global_efficiency_unweighted(subg))
avg_local_eff = np.mean(local_effs)

# Small-world test
print("  Running small-world test...")
components = G.connected_components()
lcc_idx = max(range(len(components)), key=lambda i: len(components[i]))
G_lcc = G.subgraph(components[lcc_idx])
C_real = G_lcc.transitivity_undirected()
L_real = G_lcc.average_path_length()

C_rand_list = []
L_rand_list = []
for _ in range(N_RANDOM_SW):
    g_rand = ig.Graph.Erdos_Renyi(n=G_lcc.vcount(), m=G_lcc.ecount(), directed=False)
    comps = g_rand.connected_components()
    lcc_r = g_rand.subgraph(comps[max(range(len(comps)), key=lambda i: len(comps[i]))])
    if lcc_r.vcount() > 2:
        C_rand_list.append(lcc_r.transitivity_undirected())
        L_rand_list.append(lcc_r.average_path_length())

C_rand = np.mean(C_rand_list)
L_rand = np.mean(L_rand_list)
gamma = C_real / C_rand if C_rand > 0 else float('inf')
lam = L_real / L_rand if L_rand > 0 else float('inf')
sigma = gamma / lam if lam > 0 else float('inf')

print(f"  Small-world σ = {sigma:.2f}")


# ============================================================
# Step 11: Resilience Simulation
# ============================================================
print("\nSTEP 11: Running resilience simulations...")


def simulate_attack(graph, attack_order, max_fraction=0.5, steps=None):
    """Simulate progressive node removal (1 node per step) and track efficiency, LCC, and n_components."""
    n = graph.vcount()
    initial_eff = compute_global_efficiency_unweighted(graph)
    if initial_eff == 0:
        initial_eff = 1e-10

    max_remove = int(n * max_fraction)

    results = {
        'fraction_removed': [0.0],
        'efficiency': [1.0],
        'lcc_fraction': [1.0],
        'n_components': [1],
    }
    removed_names = set()

    for k in range(1, max_remove + 1):
        if k - 1 >= len(attack_order):
            break

        removed_names.add(attack_order[k - 1])

        remaining = [v.index for v in graph.vs if v['name'] not in removed_names]
        if len(remaining) < 2:
            results['fraction_removed'].append(k / n)
            results['efficiency'].append(0.0)
            results['lcc_fraction'].append(0.0)
            results['n_components'].append(n - k)
            continue

        g_sub = graph.subgraph(remaining)
        eff = compute_global_efficiency_unweighted(g_sub)
        results['efficiency'].append(eff / initial_eff)

        comps = g_sub.connected_components()
        lcc_size = max(len(c) for c in comps)
        results['lcc_fraction'].append(lcc_size / n)
        results['n_components'].append(len(comps))
        results['fraction_removed'].append(k / n)

    return results


def efficiency_after_removals(graph, nodes_to_remove):
    """Compute global efficiency after removing a list of nodes by name."""
    remove_set = set(nodes_to_remove)
    remaining = [v.index for v in graph.vs if v['name'] not in remove_set]
    if len(remaining) < 2:
        return 0.0
    g_sub = graph.subgraph(remaining)
    return compute_global_efficiency_unweighted(g_sub)


# Attack orders
random.seed(42)
random_order = list(G.vs['name'])
random.shuffle(random_order)

betweenness_order = [name for _, name in
                     sorted(zip(G.vs['betweenness'], G.vs['name']), reverse=True)]
degree_order = [name for _, name in
                sorted(zip(G.degree(), G.vs['name']), reverse=True)]

print("  Simulating random failures (tram)...")
results_random = simulate_attack(G, random_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)

print("  Simulating targeted attack — betweenness (tram)...")
results_betweenness = simulate_attack(G, betweenness_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)

print("  Simulating targeted attack — degree (tram)...")
results_degree = simulate_attack(G, degree_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)

# === Walk-augmented simulations ===
print("  Simulating random failures (walk-augmented)...")
results_random_walk = simulate_attack(G_walk, random_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)

print("  Simulating targeted attack — betweenness (walk-augmented)...")
results_betweenness_walk = simulate_attack(G_walk, betweenness_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)

print("  Simulating targeted attack — degree (walk-augmented)...")
results_degree_walk = simulate_attack(G_walk, degree_order, RESILIENCE_MAX_FRAC, RESILIENCE_STEPS)


# ============================================================
# Step 12: Hub Destruction — Tram vs Walkability
# ============================================================
print("\nSTEP 12: Hub destruction comparison (tram vs walk)...")

hub_ranking = sorted(range(G.vcount()), key=lambda i: G.vs[i]['betweenness'], reverse=True)
hub_names = [G.vs[i]['name'] for i in hub_ranking]

eff_baseline_tram = compute_global_efficiency_unweighted(G)
eff_baseline_walk = compute_global_efficiency_unweighted(G_walk)

max_hubs = min(30, len(hub_names) // 5)
hub_destruction = {
    'n_removed': [0],
    'removed_name': ['(nessuno)'],
    'eff_tram_rel': [1.0],
    'eff_walk_rel': [1.0],
    'rebound_pct': [0.0],
    'n_components_tram': [1],
    'lcc_tram': [1.0],
    'n_components_walk': [1],
    'lcc_walk': [1.0],
}

for k in range(1, max_hubs + 1):
    removed = hub_names[:k]

    # Tram-only
    remaining_t = [v.index for v in G.vs if v['name'] not in set(removed)]
    if len(remaining_t) < 2:
        eff_t, n_comp_t, lcc_t = 0.0, G.vcount(), 0.0
    else:
        g_sub_t = G.subgraph(remaining_t)
        eff_t = compute_global_efficiency_unweighted(g_sub_t)
        comps_t = g_sub_t.connected_components()
        n_comp_t = len(comps_t)
        lcc_t = max(len(c) for c in comps_t) / G.vcount()

    # Walk-augmented
    remaining_w = [v.index for v in G_walk.vs if v['name'] not in set(removed)]
    if len(remaining_w) < 2:
        eff_w, n_comp_w, lcc_w = 0.0, G_walk.vcount(), 0.0
    else:
        g_sub_w = G_walk.subgraph(remaining_w)
        eff_w = compute_global_efficiency_unweighted(g_sub_w)
        comps_w = g_sub_w.connected_components()
        n_comp_w = len(comps_w)
        lcc_w = max(len(c) for c in comps_w) / G.vcount()

    eff_t_rel = eff_t / eff_baseline_tram if eff_baseline_tram > 0 else 0
    eff_w_rel = eff_w / eff_baseline_walk if eff_baseline_walk > 0 else 0

    if eff_baseline_tram > 0 and eff_baseline_tram != eff_t:
        rebound = (eff_w - eff_t) / (eff_baseline_tram - eff_t) * 100
    else:
        rebound = 0.0

    hub_destruction['n_removed'].append(k)
    hub_destruction['removed_name'].append(removed[-1])
    hub_destruction['eff_tram_rel'].append(round(eff_t_rel, 4))
    hub_destruction['eff_walk_rel'].append(round(eff_w_rel, 4))
    hub_destruction['rebound_pct'].append(round(rebound, 1))
    hub_destruction['n_components_tram'].append(n_comp_t)
    hub_destruction['lcc_tram'].append(round(lcc_t, 4))
    hub_destruction['n_components_walk'].append(n_comp_w)
    hub_destruction['lcc_walk'].append(round(lcc_w, 4))

    if k <= 10:
        print(f"  Removed {k}: {removed[-1][:35]:35s} | Tram: {eff_t_rel:.3f} | Walk: {eff_w_rel:.3f} | Rebound: {rebound:+.1f}%")

print(f"  ... completed {max_hubs} hub removals")


# ============================================================
# Step 13: Export JSON files
# ============================================================
print("\n" + "=" * 60)
print("STEP 13: Exporting JSON files...")
print("=" * 60)


# --- nodes.json ---
nodes_data = []
for v in G.vs:
    nodes_data.append({
        'name': v['name'],
        'lat': round(v['lat'], 6),
        'lon': round(v['lon'], 6),
        'lines': v['lines'],
        'n_lines': v['n_lines'],
        'is_interchange': v['is_interchange'],
        'degree': G.degree(v.index),
        'betweenness': round(v['betweenness_norm'], 4),
        'closeness': round(v['closeness'], 4),
        'eigenvector': round(v['eigenvector'], 4),
        'pagerank': round(v['pagerank'], 6),
        'community': v['community'],
        'walkability_score': v['walkability_score'],
        'is_articulation_point': v['is_articulation'],
    })

with open(os.path.join(OUTPUT_DIR, 'nodes.json'), 'w', encoding='utf-8') as f:
    json.dump(nodes_data, f, ensure_ascii=False, indent=1)
print(f"  ✓ nodes.json ({len(nodes_data)} nodes)")


# --- edges.json ---
edges_data_out = []
for e in G.es:
    src = G.vs[e.source]
    tgt = G.vs[e.target]
    edges_data_out.append({
        'from': src['name'],
        'to': tgt['name'],
        'from_lat': round(src['lat'], 6),
        'from_lon': round(src['lon'], 6),
        'to_lat': round(tgt['lat'], 6),
        'to_lon': round(tgt['lon'], 6),
        'lines': e['lines'],
        'n_lines': e['n_lines'],
        'travel_time_sec': round(e['travel_time_sec'], 1),
        'edge_betweenness': round(e['edge_betweenness_norm'], 4),
        'is_bridge': e['is_bridge'],
    })

with open(os.path.join(OUTPUT_DIR, 'edges.json'), 'w', encoding='utf-8') as f:
    json.dump(edges_data_out, f, ensure_ascii=False, indent=1)
print(f"  ✓ edges.json ({len(edges_data_out)} edges)")


# --- walking_edges.json ---
with open(os.path.join(OUTPUT_DIR, 'walking_edges.json'), 'w', encoding='utf-8') as f:
    json.dump(walk_edge_details, f, ensure_ascii=False, indent=1)
print(f"  ✓ walking_edges.json ({len(walk_edge_details)} walking edges)")


# --- lines.json ---
lines_data = []
for route_id in sorted(tram_route_ids, key=lambda x: (len(x), x)):
    route_info = tram_routes[tram_routes['route_id'] == route_id].iloc[0]

    # Get ordered stops for this line (from first representative trip)
    line_stops_ordered = []
    if route_id in representative_trips and representative_trips[route_id]:
        first_trip = representative_trips[route_id][0]
        trip_st = stop_times[stop_times['trip_id'] == first_trip].sort_values('stop_sequence')
        seen = set()
        for _, row in trip_st.iterrows():
            sn = row['stop_name']
            if sn not in seen:
                line_stops_ordered.append(sn)
                seen.add(sn)

    lines_data.append({
        'route_id': route_id,
        'short_name': str(route_info['route_short_name']),
        'long_name': str(route_info['route_long_name']),
        'color': LINE_COLORS.get(route_id, '#888888'),
        'stops': line_stops_ordered,
        'n_stops': len(line_stops_ordered),
    })

with open(os.path.join(OUTPUT_DIR, 'lines.json'), 'w', encoding='utf-8') as f:
    json.dump(lines_data, f, ensure_ascii=False, indent=1)
print(f"  ✓ lines.json ({len(lines_data)} lines)")


# --- resilience.json ---
def _fmt_sim(results):
    return {
        'fraction_removed': [round(x, 4) for x in results['fraction_removed']],
        'efficiency': [round(x, 4) for x in results['efficiency']],
        'lcc_fraction': [round(x, 4) for x in results['lcc_fraction']],
        'n_components': results['n_components'],
    }

resilience_data = {
    'random': _fmt_sim(results_random),
    'betweenness': _fmt_sim(results_betweenness),
    'degree': _fmt_sim(results_degree),
    'random_walk': _fmt_sim(results_random_walk),
    'betweenness_walk': _fmt_sim(results_betweenness_walk),
    'degree_walk': _fmt_sim(results_degree_walk),
    'hub_destruction': hub_destruction,
    'attack_orders': {
        'betweenness': betweenness_order,
        'degree': degree_order,
        'random': random_order,
    }
}

with open(os.path.join(OUTPUT_DIR, 'resilience.json'), 'w', encoding='utf-8') as f:
    json.dump(resilience_data, f, ensure_ascii=False, indent=1)
print(f"  ✓ resilience.json")


# --- network_stats.json ---
degree_dist = {}
for d in G.degree():
    degree_dist[str(d)] = degree_dist.get(str(d), 0) + 1

network_stats = {
    'n_nodes': n_nodes,
    'n_edges': m_edges,
    'density': round(density, 4),
    'avg_degree': round(avg_degree, 2),
    'max_degree': max_degree,
    'max_degree_node': max_degree_node,
    'diameter': diameter_unw,
    'avg_path_length': round(avg_path_length, 2),
    'clustering_coefficient': round(transitivity, 4),
    'global_efficiency_unweighted': round(global_eff_unw, 4),
    'global_efficiency_weighted': round(global_eff, 6),
    'avg_local_efficiency': round(avg_local_eff, 4),
    'is_connected': G.is_connected(),
    'n_components': len(G.connected_components()),
    'n_interchanges': sum(1 for v in G.vs if v['is_interchange']),
    'n_articulation_points': len(art_points),
    'n_bridges': len(bridges),
    'modularity': round(modularity, 4),
    'n_communities': len(communities),
    'small_world': {
        'C_real': round(C_real, 4),
        'C_rand': round(C_rand, 4),
        'L_real': round(L_real, 2),
        'L_rand': round(L_rand, 2),
        'gamma': round(gamma, 2),
        'lambda': round(lam, 2),
        'sigma': round(sigma, 2),
    },
    'degree_distribution': degree_dist,
    'walkability': {
        'walk_radius_m': WALK_RADIUS_M,
        'n_walking_edges': len(walk_edge_details),
        'n_walkable_stops': sum(1 for v in G.vs if v['walkability_score'] > 0),
        'n_dead_zones': sum(1 for v in G.vs if v['walkability_score'] == 0),
    }
}

with open(os.path.join(OUTPUT_DIR, 'network_stats.json'), 'w', encoding='utf-8') as f:
    json.dump(network_stats, f, ensure_ascii=False, indent=2)
print(f"  ✓ network_stats.json")


# --- communities.json ---
communities_data = []
for i, comm in enumerate(communities):
    comm_stops = [G.vs[idx]['name'] for idx in comm]
    comm_lines = set()
    for idx in comm:
        comm_lines.update(G.vs[idx]['lines'])
    communities_data.append({
        'id': i,
        'size': len(comm),
        'stops': comm_stops,
        'lines': sorted(comm_lines, key=lambda x: (len(x), x)),
    })

with open(os.path.join(OUTPUT_DIR, 'communities.json'), 'w', encoding='utf-8') as f:
    json.dump(communities_data, f, ensure_ascii=False, indent=1)
print(f"  ✓ communities.json ({len(communities_data)} communities)")


print("\n" + "=" * 60)
print("ALL DONE! JSON files exported to:", OUTPUT_DIR)
print("=" * 60)
