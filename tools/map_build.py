"""PokeProf world map build (v0.56; land from tools/world_map.py since v0.58) — writes ../mapart.js (MAP_ART: terrain, outline, edges, places,
tunnels, groups, bounds). See DESIGN.md "Map System → World Map Look".

Run from anywhere:   python3 tools/map_build.py            (needs: pip install shapely)
Ship sailing times:  python3 tools/map_build.py --ships    (also needs numpy; prints the table only)

Inputs are the repo's own data: dot positions (mapCol/mapRow) and names from locations.js, links from
connections.js, sea-lane stops from MAP_SEA_LANES. The land (coasts, mountains, forests,
rivers, colours) comes from tools/world_map.py, which this script runs; roads, bridges, towns, dungeon
groups and tunnels are made below. To move a dot: change its mapCol/mapRow in locations.js and rerun. To
change the land, edit the shapes in tools/world_map.py. The script prints a problem line for any dot that ends up in
the wrong place (a land dot near water, a sea dot on land) or any sea lane that crosses land.
"""
import json, math, os, sys
from shapely.geometry import Point, LineString, Polygon, MultiPolygon, box
from shapely.ops import unary_union

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def read_js(name, const):
    """The JSON value of `const NAME = ...;` in one of the repo's data files."""
    txt = open(os.path.join(ROOT, name), encoding='utf-8').read()
    i = txt.index('const ' + const)
    i = txt.index('=', i) + 1
    return json.JSONDecoder().raw_decode(txt[i:].lstrip())[0]
LOCS = read_js('locations.js', 'LOCATIONS')
# v0.59 — hidden halves (partOf) never show on the map: their links count as the floor's own.
PART = {l['locationId']: l['partOf'] for l in LOCS if l.get('partOf')}
LOCS = [l for l in LOCS if not l.get('partOf')]
CONNS = [dict(c, fromLocationId=PART.get(c['fromLocationId'], c['fromLocationId']), toLocationId=PART.get(c['toLocationId'], c['toLocationId'])) for c in read_js('connections.js', 'CONNECTIONS_DATA')]
CONNS = [c for c in CONNS if c['fromLocationId'] != c['toLocationId']]
LANES = read_js('connections.js', 'MAP_SEA_LANES')
D = {'locs': [{'id': l['locationId'], 'name': l['name'], 'region': l['region'], 'c': l['mapCol'], 'r': l['mapRow']} for l in LOCS],
     'conns': [[c['fromLocationId'], c['toLocationId']] for c in CONNS if not c.get('travelTime')]}
L = {l['id']: (l['c'], l['r']) for l in D['locs']}

COLLAPSE = {  # representative dot -> (map name, hidden floors)
    'silphCo': ('Silph Co', ['silphCo%dF' % i for i in range(2, 12)]),
    'seafoamIslandsW': ('Seafoam Islands', ['seafoamIslandsE', 'seafoamIslandsB1FW', 'seafoamIslandsB1FE', 'seafoamIslandsB2FW',
                                            'seafoamIslandsB2FE', 'seafoamIslandsB3FW', 'seafoamIslandsB3FE', 'seafoamIslandsB4F']),
    'pokemonTower': ('Pokemon Tower', ['pokemonTower%dF' % i for i in range(2, 8)]),
    'rockTunnel': ('Rock Tunnel', ['rockTunnelB1FE', 'rockTunnel1FW', 'rockTunnelB1FW', 'rockTunnel1FS']),
    'pokemonMansion': ('Pokemon Mansion', ['pokemonMansion2F', 'pokemonMansion3F', 'pokemonMansionB1F']),
    'mtMoon': ('Mt. Moon', ['mtMoonB1F', 'mtMoonB2F']),
    'ceruleanCave': ('Cerulean Cave', ['ceruleanCave2F', 'ceruleanCaveB1F']),
    'victoryRoad': ('Victory Road', ['victoryRoad2F', 'victoryRoad3F']),
    'diglettsCaveN': ("Diglett's Cave", ['diglettsCaveB1F', 'diglettsCaveS']),
}
HOENN = {l['locationId'] for l in LOCS if l['region'] == 'Hoenn'}
HIDDEN = {f for _, fl in COLLAPSE.values() for f in fl} | {'undergroundPath5', 'undergroundPath6', 'undergroundPath7', 'undergroundPath8'}
JCOLLAPSE = {
    'mtSilver': ('Mt. Silver', ['mtSilverSummit', 'mtSilver4F', 'mtSilverTop', 'mtSilver2F', 'mtSilver1FTop', 'mtSilver1F', 'mtSilver3F', 'mtSilverMountainside']),
    'mtMortar': ('Mt. Mortar', ['mtMortar1F2', 'mtMortar1F3', 'mtMortarB1F']),
    'icePath': ('Ice Path', ['icePathB1F', 'icePathB2F', 'icePathB3F']),
    'whirlIslands': ('Whirl Islands', ['whirlIslandsB1F', 'whirlIslandsB2F', 'whirlIslandsB3F', 'whirlIslandsBottom']),
    'unionCave': ('Union Cave', ['unionCaveB1F', 'unionCaveB2F']),
    'cliffCave': ('Cliff Cave', ['cliffCave2F', 'cliffCaveB1F']),
    'teamRocketHQ': ('Team Rocket HQ', ['teamRocketHQB2F', 'teamRocketHQB3F']),
    'slowpokeWell': ('Slowpoke Well', ['slowpokeWellB1F']),
    'darkCaveW': ('Dark Cave', ['darkCaveE']),
    'bellTower': ('Bell Tower', ['bellTower4F', 'bellTowerTop']),
}
COLLAPSE.update(JCOLLAPSE)
HIDDEN |= {f for _, fl in JCOLLAPSE.values() for f in fl}
SCOLLAPSE = {
    'mtEmber': ('Mt. Ember', ['summitPath1F', 'summitPath2F', 'summitPath3F', 'summit', 'rubyPath', 'rubyPathB1F', 'rubyPathB2F', 'rubyPathB3F', 'rubyPathB4F', 'rubyPathB5F']),
    'icefallCave': ('Icefall Cave', ['icefallCave1F2', 'icefallCave1F3', 'icefallCaveB1F']),
    'lostCave': ('Lost Cave', ['lostCaveDepths']),
}
COLLAPSE.update(SCOLLAPSE)
HIDDEN |= {f for _, fl in SCOLLAPSE.values() for f in fl}
HCOLLAPSE = {  # Hoenn (v0.58)
    'meteorFalls1F': ('Meteor Falls', ['meteorFalls1FBack', 'meteorFallsB1F', 'meteorFallsB1FBack', 'meteorFallsStevensCave']),
    'graniteCave1F': ('Granite Cave', ['graniteCaveB1F', 'graniteCaveB2F', 'graniteCaveStevensRoom']),
    'newMauvilleEntrance': ('New Mauville', ['newMauville']),
    'magmaHideout': ('Magma Hideout', ['magmaHideout2F', 'magmaHideout3F', 'magmaHideout4F']),
    'mtPyre1F': ('Mt. Pyre', ['mtPyre2F', 'mtPyre4F', 'mtPyreExterior', 'mtPyreSummit']),
    'shoalCave': ('Shoal Cave', ['shoalCaveLower', 'shoalCaveIce']),
    'seafloorCavernEntrance': ('Seafloor Cavern', ['seafloorCavern']),
    'caveOfOriginEntrance': ('Cave of Origin', ['caveOfOrigin', 'caveOfOriginB1F', 'caveOfOriginDepths']),
    'skyPillar1F': ('Sky Pillar', ['skyPillar3F', 'skyPillar5F', 'skyPillarTop']),
    'hoennVictoryRoad1F': ('Victory Road (Hoenn)', ['hoennVictoryRoadB1F', 'hoennVictoryRoadB2F']),
}
COLLAPSE.update(HCOLLAPSE)
HIDDEN |= {f for _, fl in HCOLLAPSE.values() for f in fl}
# Dot positions come from locations.js: every place with a mapCol/mapRow is a dot. A dungeon's other
# floors (HIDDEN) and Underground Path 5–8 have none — they share their dungeon's dot or a tunnel.
POS = {l['id']: (l['c'], l['r']) for l in D['locs'] if l['c'] is not None and l['r'] is not None}
_bad = [k for k in POS if k in HIDDEN] + [l['id'] for l in D['locs'] if l['id'] not in POS and l['id'] not in HIDDEN]
assert not _bad, 'positions: a hidden floor has a square, or a dot is missing one: %s' % _bad
P = lambda k: POS[k] if k in POS else L[k]
rep = {f: r for r, (_, fl) in COLLAPSE.items() for f in fl}

# ------------------------------------------------------------------ helpers (from the earlier vector sketches)
def noise1(t, freq, seed):
    x = t * freq + seed * 17.3; i = math.floor(x); f = x - i
    h = lambda n: (math.sin(n * 127.1 + seed * 311.7) * 43758.5453) % 1.0
    u = f * f * (3 - 2 * f)
    return (h(i) * (1 - u) + h(i + 1) * u) * 2 - 1
def chaikin(pts, n=3, closed=True):
    for _ in range(n):
        out = []
        prs = list(zip(pts, pts[1:] + pts[:1])) if closed else list(zip(pts, pts[1:]))
        for a, b in prs:
            out += [(0.75 * a[0] + 0.25 * b[0], 0.75 * a[1] + 0.25 * b[1]), (0.25 * a[0] + 0.75 * b[0], 0.25 * a[1] + 0.75 * b[1])]
        pts = out if closed else [pts[0]] + out + [pts[-1]]
    return pts
def rough(pts, amp, seed):
    dense = []
    for (x1, y1), (x2, y2) in zip(pts, pts[1:] + pts[:1]):
        d = math.hypot(x2 - x1, y2 - y1); n = max(1, int(d / 0.05))
        dense += [(x1 + (x2 - x1) * k / n, y1 + (y2 - y1) * k / n) for k in range(n)]
    out = []; t = 0
    for k, (x, y) in enumerate(dense):
        xp, yp = dense[k - 1]; xn, yn = dense[(k + 1) % len(dense)]
        tx, ty = xn - xp, yn - yp; m = math.hypot(tx, ty) or 1
        if k: t += math.hypot(x - xp, y - yp)
        o = amp * (0.6 * noise1(t, 1.6, seed) + 0.4 * noise1(t, 5.0, seed + 2))
        out.append((x + ty / m * o, y - tx / m * o))
    return out
def shape(pts, amp=0.06, seed=1, smooth=3):
    return Polygon(rough(chaikin(list(pts), smooth), amp, seed)).buffer(0)
def d_of(g):
    g = g.simplify(0.006, preserve_topology=True)
    out = []
    for p in (g.geoms if hasattr(g, 'geoms') else [g]):
        if p.is_empty or not hasattr(p, 'exterior'): continue
        for ring in [p.exterior] + list(p.interiors):
            c = list(ring.coords)
            out.append('M' + ' L'.join('%.2f,%.2f' % q for q in c) + 'Z')
    return ' '.join(out)

# ------------------------------------------------------------------ shapes (shared north + west; middle/south per variant)
NORTH = [(108.7, 78), (122.6, 84), (122.5, 85.5), (122.2, 86.6), (122.35, 87.5), (122.1, 88.3), (121.65, 88.75), (121.45, 89.2),
         (121.6, 89.75), (122.3, 89.5), (123.0, 89.35), (123.7, 89.45), (124.3, 89.4), (124.75, 89.6), (124.95, 90.1), (125.05, 90.45),
         (124.95, 91.0), (124.85, 91.5), (124.92, 92.2), (124.78, 92.9)]
REST = [(124.72, 93.5), (124.8, 94.2), (124.55, 94.85), (123.7, 94.95), (123.0, 95.1), (122.6, 95.3), (122.45, 96.0), (122.55, 96.6),
        (122.5, 97.4), (122.55, 98.2), (122.45, 99.0), (122.55, 99.8), (122.5, 100.6), (122.55, 101.0), (122.45, 101.6), (122.2, 102.05), (121.8, 102.45), (121.2, 102.7),   # angled SE corner
        (120.8, 102.68), (119.9, 102.75), (119.0, 102.65), (118.2, 102.6), (117.6, 102.5), (116.8, 102.55),
        (116.2, 102.45), (115.6, 102.38),
        (114.72, 102.05), (114.85, 101.76), (115.3, 101.72), (115.62, 101.62),                                                 # Route 18 peninsula
        (115.62, 101.2), (115.6, 100.75), (115.75, 100.3), (115.95, 99.85),
        (116.3, 99.55), (117.0, 99.45), (117.6, 99.5), (118.3, 99.4), (118.85, 99.55), (118.95, 99.9), (119.35, 100.2),  # Safari coast
        (120.1, 100.35), (120.9, 100.3), (121.4, 100.1), (121.7, 99.6), (121.85, 98.8), (121.75, 97.95),           # harbour bay (smaller)
        (121.5, 97.6), (120.9, 97.55), (120.4, 97.5), (119.95, 97.55), (119.6, 97.5),
        (119.55, 97.0), (119.6, 96.4), (119.5, 95.98), (119.3, 95.85),                                                          # east lobe, tapered
        (119.05, 95.95), (118.9, 96.5), (118.6, 97.1), (118.35, 97.6), (118.15, 97.1), (117.95, 96.45), (117.75, 95.85),          # headland
        (117.5, 96.2), (117.1, 96.05), (116.75, 95.6), (116.3, 95.7), (115.9, 96.15), (115.4, 95.75), (114.9, 95.5), (114.4, 95.7),
        (113.9, 96.25), (113.5, 95.85), (113.25, 95.6), (112.8, 95.8), (112.4, 96.3), (112.0, 96.2), (111.75, 96.35),
        (111.6, 96.6), (111.65, 97.3), (111.55, 98.0), (111.6, 98.7), (111.55, 99.3), (111.3, 99.7), (110.95, 99.8), (110.6, 99.55),  # Pallet peninsula
        (110.45, 98.9), (110.4, 98.1), (110.45, 97.3), (110.4, 96.6), (110.3, 96.15),
        (109.85, 95.9), (109.6, 95.85), (108.7, 95.8)]
MAIN = NORTH + REST
CINNABAR = [(109.45, 102.9), (109.8, 102.5), (110.5, 102.4), (111.2, 102.45), (111.6, 102.85), (111.55, 103.4), (111.1, 103.7),
            (110.3, 103.75), (109.7, 103.55)]
SEAFOAM = [(113.35, 102.73), (113.65, 102.56), (113.92, 102.7), (113.93, 103.03), (113.7, 103.2), (113.4, 103.1)]
SEAFOAM2 = [(114.08, 103.02), (114.35, 102.84), (114.66, 102.98), (114.68, 103.32), (114.42, 103.5), (114.1, 103.37)]
r21 = P('route21')
STONES = [(r21[0] + 0.25, r21[1] - 0.8, 0.1), (r21[0] - 0.22, r21[1] + 0.55, 0.09), (r21[0] + 0.2, r21[1] + 1.25, 0.08),
          (123.55, 98.3, 0.18), (124.3, 96.3, 0.15), (124.5, 100.4, 0.14), (124.7, 103.4, 0.12)]
VALLEY = [(108.5, 93.75), (109.75, 93.65), (109.85, 95.0), (108.4, 95.0)]
LAKE = [(118.45, 88.75), (118.75, 88.5), (119.25, 88.5), (119.55, 88.8), (119.55, 89.3), (119.2, 89.5), (118.7, 89.45), (118.45, 89.15)]
cyc = P('route16')
RIVERS = [[(109.55, 94.45), (109.62, 95.1), (109.75, 95.9)],  # Route 23 lake to the sea
          [(108.1, 95.7), (108.05, 96.5), (107.95, 97.4), (108.0, 98.6), (108.1, 99.4)],  # Tohjo Falls
          [(113.2, 91.2), (113.25, 91.8), (113.3, 92.8), (113.1, 94.2), (113.4, 95.55), (113.4, 95.6)]]
LEAGUE = [(106, 88.6), (107.5, 88.45), (108.8, 88.6), (110.0, 88.55), (110.45, 89.2), (110.35, 90.2), (110.4, 91.2), (110.3, 92.2),
          (110.3, 93.2), (110.2, 94.1), (109.9, 94.45), (109.4, 94.6), (108.6, 94.55), (107.9, 94.4), (107.2, 94.6), (106, 94.5)]
MOON = [(110.4, 88.5), (112, 88.3), (114, 88.25), (116, 88.3), (117.6, 88.35), (118.3, 88.6), (118.2, 89.25), (117.4, 89.45),
        (116.75, 89.5), (116.7, 90.72), (115.35, 90.72), (115.3, 89.5), (114.4, 89.45), (113.2, 89.5), (112.1, 89.45), (111.2, 89.5), (110.45, 89.4)]
EAST = [(122.45, 90.55), (123.6, 90.45), (124.4, 90.95), (124.75, 91.4), (124.75, 92.2), (124.5, 92.8), (123.9, 92.65), (123.4, 92.55),
        (122.6, 92.5), (122.2, 91.9), (122.3, 91.1)]
SEHILLS = [(130, 80), (130.1, 80), (130.1, 80.1)]
FORESTS = [[(110.45, 91.4), (111.7, 91.45), (111.75, 92.6), (111.6, 93.6), (110.5, 93.5)],
           [(112.4, 91.45), (114.45, 91.45), (114.4, 93.45), (112.5, 93.5)],
           [(115.2, 91.45), (119.2, 91.45), (119.15, 92.15), (115.25, 92.15)],
           [(115.2, 92.75), (116.3, 92.7), (116.3, 93.45), (115.25, 93.5)],
           [(120.5, 90.5), (122.1, 90.5), (122.05, 91.6), (120.55, 91.6)],
           [(112.1, 94.0), (114.5, 94.05), (114.45, 95.3), (112.15, 95.35)],
           [(120.9, 94.65), (122.5, 94.7), (122.5, 95.85), (121.0, 95.8)],
           [(115.6, 99.8), (118.5, 99.8), (118.6, 101.6), (115.5, 101.6)],
           [(119.2, 99.4), (120.6, 99.3), (120.9, 102.5), (119.1, 102.5)],
           [(121.75, 97.9), (122.6, 97.9), (122.6, 101.5), (121.75, 101.5)],
           [(119.9, 86.6), (121.8, 86.7), (121.6, 88.5), (120.0, 88.6)],
           [(109.6, 96.0), (110.5, 96.1), (110.5, 97.6), (109.6, 97.7)]]
BEACHES = [box(111.15, 109.0, 111.9, 111.0), box(109.4, 111.9, 110.6, 113.0), box(116.3, 111.25, 117.9, 111.9), box(120.7, 114.6, 122.0, 115.0), box(124.3, 113.0, 125.9, 113.7), box(110.4, 123.0, 115.6, 125.2), box(111.8, 118.6, 112.2, 119.8), box(98.5, 99.4, 107.0, 100.2), box(85.4, 98.2, 86.2, 100.1), box(90.3, 99.4, 91.3, 101.8), box(92.6, 102.9, 97.5, 103.6), box(109.0, 96.8, 112.0, 100.2), box(115.0, 102.2, 119.0, 103.0), box(110.0, 103.3, 111.7, 104.0)]
TOWNS = {'newBarkTown': 0.5, 'cherrygroveCity': 0.6, 'violetCity': 0.62, 'azaleaTown': 0.5, 'goldenrodCity': 0.78, 'ecruteakCity': 0.66,
         'olivineCity': 0.62, 'cianwoodCity': 0.55, 'mahoganyTown': 0.5, 'blackthornCity': 0.55, 'palletTown': 0.5, 'viridianCity': 0.6, 'pewterCity': 0.6, 'ceruleanCity': 0.62, 'saffronCity': 0.78, 'celadonCity': 0.74,
         'lavenderTown': 0.5, 'vermillionCity': 0.62, 'fuchsiaCity': 0.62, 'cinnabarIsland': 0.5, 'indigoPlateau': 0.5}

# ------------------------------------------------------------------ geometry
JMAIN = [(108.9, 78), (108.9, 95.5), (109.65, 95.6), (109.6, 96.5), (109.7, 97.4), (109.55, 98.3), (109.1, 98.95),
         (108.4, 99.3), (107.6, 99.5), (106.8, 99.7), (106.0, 99.8), (105.0, 99.7), (104.0, 99.8), (103.0, 99.75), (101.8, 99.8),
         (100.6, 99.85), (99.7, 99.9), (99.2, 99.7), (99.0, 99.25), (98.95, 98.7), (98.85, 98.1), (98.75, 97.5), (98.55, 97.05),
         (98.25, 96.78), (97.95, 96.76), (97.75, 96.98), (97.66, 97.3), (97.66, 97.7), (97.52, 98.35), (97.42, 99.0), (97.5, 99.7),
         (97.72, 100.4), (97.85, 101.2), (97.7, 101.95), (97.2, 102.6), (96.5, 103.15), (95.7, 103.65), (94.95, 104.1),
         (94.3, 104.0), (93.5, 103.7), (92.6, 103.45), (91.7, 103.15), (91.1, 102.65),
         (90.95, 102.3), (90.55, 101.5), (90.45, 100.6), (90.8, 99.6), (91.05, 98.5), (90.95, 97.4), (91.15, 96.4), (91.2, 95.55),
         (91.05, 95.05), (90.8, 94.75), (90.3, 94.65), (89.75, 94.7), (89.2, 94.6), (88.4, 94.9), (87.6, 95.05), (86.9, 94.75),
         (86.45, 94.0), (86.0, 93.1), (85.2, 92.4), (84.2, 91.95), (83.1, 91.75), (81.9, 91.62), (80.7, 91.7), (79.5, 91.55),
         (78.3, 91.6), (77.1, 91.55), (76.0, 91.3), (74.8, 90.6), (74.0, 78)]
JWEST = [(77.6, 92.7), (79.0, 92.42), (80.6, 92.48), (82.2, 92.5), (83.3, 92.85), (83.95, 93.7), (84.5, 94.8), (85.2, 95.9),
         (85.8, 96.9), (86.05, 97.9), (86.1, 98.9), (85.9, 99.7), (85.2, 100.2), (84.2, 100.45), (83.2, 100.7), (82.2, 100.85),
         (81.1, 100.55), (79.8, 100.0), (78.6, 99.1), (77.6, 98.0), (77.2, 96.4), (77.15, 94.6), (77.2, 93.4)]
JISLETS = [(87.0, 98.5, 0.24), (87.65, 98.0, 0.13), (87.7, 99.05, 0.15), (86.7, 99.35, 0.11),
           (92.7, 104.25, 0.12), (101.5, 100.7, 0.1), (89.35, 96.75, 0.13), (108.6, 100.2, 0.1)]
land = unary_union([shape(JMAIN, 0.07, 51), shape(JWEST, 0.07, 52)] + [Point(x, y).buffer(r, 12) for x, y, r in JISLETS] +
                   [shape(MAIN, 0.07, 1), shape(CINNABAR, 0.05, 2), shape(SEAFOAM, 0.025, 3, 2), shape(SEAFOAM2, 0.025, 4, 2)] +
                   [Point(x, y).buffer(r, 12) for x, y, r in STONES])
land = land.union(box(108.5, 82, 109.1, 95.3))  # seam where Kanto meets Johto
ISL1 = [(110.2, 107.0), (111.2, 106.8), (112.0, 107.3), (112.15, 108.2), (111.75, 108.9), (111.55, 109.7), (111.6, 110.4), (111.1, 111.05),
        (110.5, 111.3), (109.6, 111.2), (109.3, 110.6), (109.55, 110.0), (109.85, 109.1), (109.7, 108.0)]
ISL2 = [(116.4, 111.0), (116.55, 110.4), (116.72, 109.7), (117.0, 109.35), (117.3, 109.6), (117.45, 110.3), (117.75, 110.9), (117.65, 111.5), (117.1, 111.7), (116.55, 111.5)]
ISL3W = [(120.45, 111.65), (121.1, 111.35), (121.75, 111.5), (122.0, 112.0), (121.8, 112.55), (121.15, 112.75), (120.5, 112.45)]
ISL3 = [(124.25, 111.4), (125.0, 111.1), (125.8, 111.3), (126.15, 112.0), (125.95, 112.6), (125.75, 113.35), (125.0, 113.6), (124.4, 113.35), (124.25, 112.6), (124.15, 112.0)]
ISL4 = [(109.3, 114.6), (110.0, 114.0), (110.8, 113.55), (111.65, 113.75), (111.95, 114.5), (111.55, 115.2), (110.9, 115.6), (110.75, 116.4), (110.15, 116.7), (109.45, 116.45), (109.25, 115.5)]
ISL5 = [(120.7, 116.0), (121.4, 115.8), (122.1, 115.9), (122.9, 116.1), (123.3, 116.6), (123.0, 117.2), (122.4, 117.35), (121.6, 117.2), (120.9, 117.0), (120.6, 116.5)]
RESORT = [(120.85, 114.15), (121.6, 114.05), (121.95, 114.2), (121.95, 114.85), (121.4, 114.95), (120.8, 114.8)]
ISL6 = [(121.7, 119.55), (122.6, 119.45), (123.8, 119.55), (124.05, 120.2), (123.85, 121.0), (123.65, 121.8), (123.8, 122.6), (123.95, 123.4), (123.6, 124.0),
        (122.6, 124.15), (122.0, 123.65), (122.1, 122.85), (121.9, 122.1), (122.0, 121.4), (121.6, 120.8), (121.55, 120.1)]
ISL7 = [(111.35, 119.85), (111.75, 119.6), (112.3, 119.6), (112.75, 119.95), (112.95, 120.8), (113.5, 121.25), (114.05, 121.7), (114.05, 122.55),
        (113.7, 122.95), (113.0, 122.9), (112.55, 122.4), (111.95, 122.0), (111.4, 121.45), (111.2, 120.7)]
SISLETS = [(110.0, 112.05, 0.45), (124.05, 118.05, 0.42), (122.6, 114.5, 0.35), (120.45, 118.85, 0.42), (112.0, 118.85, 0.35)] + \
          [(POS[k][0], POS[k][1], 0.28) for k in POS if (k.endswith('Chamber') and k not in HOENN)] + \
          [(119.7, 115.2, 0.08), (120.0, 115.95, 0.07), (121.0, 115.2, 0.06), (119.6, 115.7, 0.06), (119.95, 114.85, 0.05), (124.9, 120.9, 0.07), (124.8, 122.7, 0.06)]
sevii_land = unary_union([shape(p, 0.05, 90 + i) for i, p in enumerate([ISL1, ISL2, ISL3W, ISL3, ISL4, ISL5, RESORT, ISL6, ISL7])] +
                         [Point(x, y).buffer(r, 16) for x, y, r in SISLETS] + [LineString([(112, 119.05), (112, 119.75)]).buffer(0.1, 8)])
land = land.union(sevii_land)
def taper(pts, r0, r1, step=0.03):
    ln = LineString(chaikin(pts, 2, closed=False)); n = max(2, int(ln.length / step))
    return unary_union([ln.interpolate(i / n, normalized=True).buffer(r0 + (r1 - r0) * (i / n) ** 1.6, 12) for i in range(n + 1)])
pp_inlet = taper([(123.55, 90.75), (123.5, 90.35), (123.55, 89.95), (123.5, 89.45), (123.5, 88.95)], 0.05, 0.26)
lake = taper([(119.25, 89.3), (119.8, 89.45), (120.4, 89.5), (120.9, 89.47), (121.35, 89.45), (121.75, 89.4), (122.2, 89.3)], 0.05, 0.34)
def run_on(pts, extra=0.6):
    (ax, ay), (bx, by) = pts[-2], pts[-1]; L = math.hypot(bx - ax, by - ay) or 1
    return pts + [(bx + (bx - ax) / L * extra, by + (by - ay) / L * extra)]
rivers = [LineString(chaikin(run_on(list(r)), 2, closed=False)) for r in RIVERS]
RAGE = [(100.2, 86.7), (101.0, 86.45), (101.8, 86.7), (102.0, 87.4), (101.6, 87.75), (100.9, 87.8), (100.3, 87.5)]
R45 = LineString(chaikin([(105.22, 89.7), (105.2, 90.6), (105.12, 91.5), (105.17, 92.5), (105.1, 93.5), (105.22, 94.5)], 2, closed=False))
water_in = unary_union([R45.buffer(0.05, 8), Point(105.25, 89.5).buffer(0.2, 16), Point(105.3, 94.72).buffer(0.2, 16), lake, pp_inlet, Point(109.5, 94.3).buffer(0.16, 16), shape(RAGE, 0.03, 61, 2), Point(95.0, 94.85).buffer(0.2, 16)] + [r.buffer(0.055, 8) for r in rivers])
dry = land.difference(water_in)
NRANGE = [(108.7, 78), (119.6, 84), (119.7, 85.5), (119.5, 86.8), (119.6, 87.8), (119.45, 88.6), (119.35, 89.1), (118.6, 89.35),
          (117.4, 89.45), (116.75, 89.5), (116.7, 90.72), (115.35, 90.72), (115.3, 89.5), (114.4, 89.45), (113.2, 89.5), (112.1, 89.45),
          (111.2, 89.5), (110.45, 89.45), (110.35, 90.2), (110.4, 91.2), (110.3, 92.2), (110.3, 93.2), (110.2, 94.1), (109.9, 94.45),
          (109.4, 94.6), (108.7, 94.55)]
SRIDGE = [(112.8, 90.6), (113.5, 90.47), (114.5, 90.5), (115.3, 90.47), (116.4, 90.5), (117.3, 90.45), (117.75, 90.6), (117.8, 91.1),
          (117.3, 91.5), (116.2, 91.55), (115.1, 91.5), (114.1, 91.55), (113.2, 91.5), (112.85, 91.15)]
JNORTH = [(73.5, 78), (99.2, 78), (99.1, 85.0), (98.1, 85.5), (96.9, 85.65), (95.7, 86.15), (94.4, 86.55), (93.2, 86.85), (92.0, 87.35),
          (90.8, 87.95), (89.7, 88.4), (88.8, 88.9), (88.0, 89.6), (87.0, 90.1), (85.8, 90.25), (84.4, 90.15), (83.0, 90.3), (81.6, 90.2),
          (80.2, 90.35), (78.8, 90.2), (77.4, 90.0), (75.8, 89.9), (73.5, 89.8)]
MORTAR = [(96.85, 87.95), (97.7, 87.5), (98.8, 87.55), (99.6, 87.9), (100.38, 88.35), (100.42, 89.3), (100.3, 90.05), (99.4, 90.05),
          (98.4, 90.08), (97.3, 89.98), (96.8, 89.55), (96.6, 88.75)]
NE = [(102.75, 78), (108.9, 78), (108.9, 94.4), (107.7, 94.45), (106.9, 94.4), (106.1, 94.6), (105.6, 95.3), (104.8, 95.5), (104.0, 95.4),
      (103.6, 94.6), (103.2, 93.4), (102.4, 92.6), (101.3, 92.3), (100.2, 91.9), (99.6, 91.0), (99.85, 90.2), (100.35, 89.95),
      (100.45, 88.5), (101.0, 88.75), (101.9, 88.4), (102.55, 87.9), (102.8, 86.9), (102.75, 85.5)]
DARKH = [(100.1, 91.8), (101.3, 92.3), (102.4, 92.6), (103.2, 93.4), (103.6, 94.6), (103.75, 95.6), (103.4, 96.1), (102.6, 96.3),
         (102.0, 96.9), (101.2, 96.8), (100.6, 96.0), (100.4, 94.9), (100.2, 93.8), (99.9, 92.8)]
SEM = [(103.65, 95.5), (104.6, 95.6), (105.6, 95.3), (106.1, 94.6), (106.9, 94.4), (107.7, 94.45), (108.9, 94.4), (108.95, 95.3),
       (108.6, 96.2), (108.45, 97.3), (108.2, 98.1), (107.6, 98.35), (106.8, 98.2), (106.0, 98.35), (105.2, 98.25), (104.4, 98.35),
       (103.85, 97.8), (103.7, 96.8)]
CLIFFS = [(77.9, 97.9), (78.7, 98.75), (79.7, 99.35), (80.8, 99.75), (81.9, 99.95), (83.0, 99.85), (84.2, 99.65), (85.35, 99.45),
          (85.7, 99.85), (85.0, 100.45), (84.0, 100.65), (83.0, 100.95), (82.0, 101.05), (81.0, 100.8), (79.7, 100.3), (78.5, 99.5), (77.5, 98.6)]
MAHV = [(100.3, 89.9), (103.3, 89.95), (103.4, 91.0), (102.4, 91.9), (101.2, 92.1), (100.3, 91.3)]
BLACKV = [(104.15, 89.0), (105.35, 89.0), (105.45, 91.1), (104.05, 91.1)]
def corridor(path, widths, seed):
    ln = LineString(chaikin(path, 2, closed=False)); n = max(2, int(ln.length / 0.04))
    wp = [i / (len(widths) - 1) for i in range(len(widths))]
    def wid(f):
        for k in range(len(wp) - 1):
            if f <= wp[k + 1]: u = (f - wp[k]) / (wp[k + 1] - wp[k]); return widths[k] * (1 - u) + widths[k + 1] * u
        return widths[-1]
    g = unary_union([ln.interpolate(i / n, normalized=True).buffer(wid(i / n), 16) for i in range(n + 1)]).buffer(0.05).buffer(-0.05)
    return Polygon(rough(list(g.exterior.coords)[:-1][::3], 0.03, seed)).buffer(0)
JVALLEYS = unary_union([
    corridor([(99.35, 90.55), (99.8, 90.45), (100.4, 90.55), (101.0, 90.6), (101.9, 90.5), (102.75, 90.4), (103.35, 89.9)], [0.13, 0.16, 0.24, 0.55, 0.3, 0.2, 0.13], 81),  # Route 42 pass, Mahogany, Route 44
    corridor([(100.85, 90.6), (101.4, 91.05), (102.0, 91.5)], [0.42, 0.36, 0.3], 82),  # Mahogany basin
    corridor([(101.0, 90.3), (100.92, 89.65), (101.05, 89.0), (101.0, 88.4)], [0.28, 0.17, 0.18, 0.36], 83),  # Route 43
    corridor([(104.85, 88.95), (104.98, 89.6), (104.88, 90.5), (104.93, 91.5), (104.97, 92.5), (104.92, 93.5), (104.98, 94.5)], [0.22, 0.45, 0.62, 0.33, 0.32, 0.32, 0.42], 84),  # Blackthorn, Route 45
    corridor([(104.75, 94.4), (104.45, 95.3), (103.8, 96.05), (103.2, 96.8), (103.0, 97.6), (103.0, 98.5)], [0.2, 0.16, 0.15, 0.18, 0.32, 0.6], 85),  # Route 46
    corridor([(108.95, 95.0), (108.0, 95.0), (108.0, 93.6), (108.0, 92.1), (108.0, 90.4)], [0.2, 0.2, 0.13, 0.13, 0.18], 86),  # Route 28 trail
])
MTEMBER = [(110.1, 107.2), (111.1, 107.0), (111.85, 107.4), (112.0, 108.2), (111.55, 108.75), (110.9, 108.85), (110.2, 108.6), (109.95, 107.9)]
ICE = [(110.6, 113.75), (111.6, 113.8), (111.85, 114.45), (111.5, 114.9), (110.9, 114.85), (110.5, 114.4)]
CANYON = [(112.45, 121.0), (113.3, 120.95), (114.0, 121.55), (114.0, 122.6), (113.6, 122.9), (112.8, 122.8), (112.4, 122.0)]
RUINR = [(122.6, 122.5), (123.85, 122.45), (123.95, 123.6), (122.8, 123.85)]
THREEM = [(125.45, 111.4), (125.95, 111.5), (126.05, 112.1), (125.75, 112.5), (125.45, 112.1)]
SVALLEYS = unary_union([corridor([(111.95, 121.0), (112.5, 121.5), (113.0, 122.0), (113.0, 122.6), (113.0, 123.0)], [0.2, 0.2, 0.26, 0.2, 0.22], 91),
                        Point(123.5, 123.0).buffer(0.38, 16), corridor([(110.2, 114.95), (110.6, 114.45), (111.0, 114.05)], [0.2, 0.16, 0.14], 92)])
sevii_mtn = unary_union([shape(MTEMBER, 0.05, 93), shape(ICE, 0.04, 94, 2), shape(CANYON, 0.05, 95), shape(RUINR, 0.05, 96), shape(THREEM, 0.04, 97, 2),
                         Point(122.6, 114.5).buffer(0.28, 16), Point(120.45, 118.8).buffer(0.32, 16)]).difference(SVALLEYS)
mtn = unary_union([shape(NRANGE, 0.06, 11), shape(EAST, 0.06, 13), shape(SRIDGE, 0.04, 16, 2),
                   shape(JNORTH, 0.06, 62), shape(MORTAR, 0.05, 63), shape(DARKH, 0.05, 65), shape(SEM, 0.05, 66), shape(CLIFFS, 0.04, 67, 2),
                   box(108.5, 82, 109.1, 94.2),
                   shape(NE, 0.06, 64)]).buffer(0.14, 16).buffer(-0.14, 16).difference(JVALLEYS).difference(shape(VALLEY, 0.04, 15, 2)).union(sevii_mtn).intersection(dry)
hills = shape(SEHILLS, 0.05, 14).intersection(dry)
JFORESTS = [[(91.3, 101.75), (93.3, 101.75), (93.4, 102.85), (91.5, 102.9)],
            [(93.2, 94.2), (94.9, 94.1), (94.8, 96.4), (93.6, 96.6), (93.3, 95.6)],
            [(94.0, 97.6), (96.4, 97.4), (96.5, 100.6), (94.2, 100.4)],
            [(100.3, 97.2), (102.5, 97.1), (102.4, 98.5), (100.4, 98.55)],
            [(95.4, 91.6), (96.4, 91.4), (96.5, 92.5), (95.4, 92.6)],
            [(92.3, 87.7), (93.8, 87.2), (95.4, 87.0), (96.7, 87.3), (96.9, 88.3), (96.3, 89.0), (95.6, 88.95), (94.9, 88.7), (94.0, 88.85), (93.1, 89.1), (92.4, 88.7)],
            [(99.3, 84.0), (100.6, 83.9), (102.1, 84.0), (102.6, 85.0), (102.55, 86.6), (102.25, 87.9), (101.6, 88.55), (100.5, 88.5), (99.8, 88.0), (99.35, 86.8), (99.2, 85.4)],
            [(95.4, 87.3), (96.3, 86.45), (97.5, 86.05), (98.7, 85.85), (99.5, 85.95), (99.7, 86.8), (99.5, 87.7), (98.9, 87.5), (98.0, 87.45), (97.3, 87.7), (96.95, 88.3), (96.3, 88.65), (95.6, 88.3)],
            [(78.0, 96.6), (80.4, 96.5), (80.6, 97.9), (79.6, 98.6), (78.4, 98.0)],
            [(75.5, 90.6), (78.2, 90.7), (78.5, 91.35), (75.8, 91.25)], [(80.0, 90.65), (83.5, 90.7), (83.7, 91.35), (80.1, 91.4)]]
SFORESTS = [[(109.75, 109.2), (110.7, 109.1), (110.9, 110.1), (110.4, 110.5), (109.75, 110.3)],
            [(120.5, 111.6), (121.7, 111.5), (121.9, 112.4), (121.0, 112.7), (120.5, 112.35)],
            [(121.7, 119.6), (123.75, 119.65), (123.9, 120.45), (122.4, 120.6), (121.7, 120.4)],
            [(110.95, 115.5), (110.6, 116.3), (110.4, 115.6)]]
forest = unary_union([shape(f, 0.07, 30 + i) for i, f in enumerate(FORESTS + JFORESTS + SFORESTS)]).intersection(dry).difference(mtn)
fall = forest.intersection(box(91.5, 83, 102.8, 89.5))  # Bell Tower to Lake of Rage: autumn blending into green
FX0, FX1 = 96.3, 99.5
beach = unary_union(BEACHES).difference(Point(94.95, 96.0).buffer(0.0)).intersection(land.difference(land.buffer(-0.09))).difference(water_in.buffer(0.03))
plateau = Point(109, 91).buffer(0.5, 16)

# ------------------------------------------------------------------ connections: roads / bridges / sea
edges = set()
for a, b in D['conns']:
    a, b = rep.get(a, a), rep.get(b, b)
    if a == b or a in HIDDEN or b in HIDDEN: continue
    if a in HOENN or b in HOENN: continue  # Hoenn's roads are worked out on the new land, below
    if not ((a in POS) or (b in POS)): continue
    edges.add(tuple(sorted((a, b))))
SEA = {'route19', 'route20W', 'route20E', 'route21', 'sSAnne', 'route40', 'route41', 'sSAqua', 'waterLabyrinth', 'outcastIsland', 'waterPath', 'tanobyRuins', 'bondBridge'}
SURF = [{'oneIsland', 'treasureBeach'}, {'resortGorgeous', 'lostCave'}, {'fiveIslandMeadow', 'memorialPillar'}]
bridges_extra = [LineString([(121.85, 112.0), (123.0, 112.0)])]
roads, bridges, problems, bridged = [], [], [], []
EDGE = {}
def keep(kind, a, b, geoms):
    e = EDGE.setdefault('|'.join(sorted((a, b))), {'r': [], 'b': []}); e[kind] += geoms
    (roads if kind == 'r' else bridges).extend(geoms)
for a, b in sorted(edges):
    if {a, b} == {'diglettsCaveN', 'route11'} or {a, b} == {'ruinsOfAlph', 'unionCave'}: continue
    if a.startswith('safariZone') and b.startswith('safariZone') and 'safariZoneGate' not in (a, b): continue
    if a not in POS and b not in POS: continue
    if (a not in POS or b not in POS) and 'route28' not in (a, b): continue
    seg = LineString([P(a), P(b)])
    if {a, b} in SURF: continue
    if a in SEA or b in SEA or {a, b} <= {'cinnabarIsland', 'pokemonMansion'} or {a, b} == {'ceruleanCave', 'route24'} or {a, b} == {'powerPlant', 'route10N'}:
        if 'sSAnne' in (a, b) or 'sSAqua' in (a, b) or {a, b} == {'bondBridge', 'threeIsland'}: keep('b', a, b, [seg])
        continue
    wet = seg.difference(dry.buffer(0.02))
    if wet.length > 0.05:
        flat = lambda g: [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if x.geom_type == 'LineString' and x.length > 0.01]
        keep('r', a, b, flat(seg.intersection(dry.buffer(0.02)))); keep('b', a, b, flat(seg.difference(dry.buffer(-0.02))))
    else:
        keep('r', a, b, [seg])
    if wet.length > 0.05: bridged.append('%s-%s (%.2f)' % (a, b, wet.length))  # a road that crosses water gets a bridge — expected
for k, (x, y) in POS.items():
    if k in HOENN: continue
    pt = Point(x, y)
    if k in SEA:
        if land.buffer(0.15).contains(pt): problems.append('SEA DOT ON LAND ' + k)
    elif not dry.buffer(-0.2).contains(pt) and k not in ('ceruleanCave', 'route17', 'route12', 'route13', 'route18', 'seafoamIslandsW', 'lakeOfRage', 'route27', 'whirlIslands', 'kindleRoad', 'capeBrink', 'resortGorgeous', 'memorialPillar', 'treasureBeach', 'alteringCave', 'lostCave', 'trainerTower') and not (k.endswith('Chamber') and k not in HOENN):
        problems.append('LAND DOT NEAR WATER ' + k)

# ------------------------------------------------------------------ svg
def poly(g, fill, extra=''): return '<path d="%s" fill="%s" %s/>' % (d_of(g), fill, extra)
def line(g, w, col, extra=''): return '<path d="%s" fill="none" stroke="%s" stroke-width="%.3f" stroke-linecap="round" stroke-linejoin="round" %s/>' % (
    ' '.join('M' + ' L'.join('%.2f,%.2f' % q for q in s.coords) for s in g), col, w, extra)
# ------------------------------------------------------------------ polished flat art (same shapes as B5)
import random
VIEW = box(74.5, 84.5, 127.5, 127)
def jitter_pts(area, step, seed, jit=0.35):
    rr = random.Random(seed); pts = []
    if area.is_empty: return pts
    x0, y0, x1, y1 = area.bounds
    y = y0
    row = 0
    while y < y1:
        x = x0 + (step / 2 if row % 2 else 0)
        while x < x1:
            px, py = x + rr.uniform(-jit, jit) * step, y + rr.uniform(-jit, jit) * step
            if area.contains(Point(px, py)): pts.append((px, py))
            x += step
        y += step * 0.86; row += 1
    return sorted(pts, key=lambda p: (p[1], p[0]))
out = []
out.append(poly(land.buffer(0.3, 12), '#4ab6d6'))
out.append(poly(land.buffer(0.12, 12), '#69c7de'))
out.append(poly(dry, '#6cc04a', 'stroke="#5aae40" stroke-width="0.03"'))
out.append(poly(beach, '#ecd79b'))
out.append(poly(forest.difference(fall), '#46a03e', 'stroke="#2f7d2e" stroke-width="0.025"'))
out.append('<defs><linearGradient id="fallfill" gradientUnits="userSpaceOnUse" x1="%.2f" y1="0" x2="%.2f" y2="0"><stop offset="0" stop-color="#b98a3e"/><stop offset="1" stop-color="#46a03e"/></linearGradient>'
           '<linearGradient id="fallline" gradientUnits="userSpaceOnUse" x1="%.2f" y1="0" x2="%.2f" y2="0"><stop offset="0" stop-color="#7d5a26"/><stop offset="1" stop-color="#2f7d2e"/></linearGradient></defs>' % (FX0, FX1, FX0, FX1))
out.append(poly(fall, 'url(#fallfill)', 'stroke="url(#fallline)" stroke-width="0.025"'))
out.append(poly(hills, '#a9c25c', 'stroke="#8ea84a" stroke-width="0.02"'))
out.append(poly(mtn, '#d6b462', 'stroke="#a8823f" stroke-width="0.03"'))
out.append(poly(mtn.buffer(-0.3), '#cba25a'))
SUMMIT = (108.35, 88.55)
out.append(poly(mtn.buffer(-0.75), '#c39850'))
out.append('<defs><radialGradient id="silverglow" gradientUnits="userSpaceOnUse" cx="%.2f" cy="%.2f" r="2.3">'
           '<stop offset="0" stop-color="#eef2f4"/><stop offset="0.35" stop-color="#d5d8d6" stop-opacity="0.9"/>'
           '<stop offset="1" stop-color="#cfc6b4" stop-opacity="0"/></radialGradient></defs>' % SUMMIT)
out.append(poly(mtn.intersection(Point(*SUMMIT).buffer(2.3, 32)), 'url(#silverglow)'))
def lerp(c1, c2, t):
    a, b = [int(c1[i:i + 2], 16) for i in (1, 3, 5)], [int(c2[i:i + 2], 16) for i in (1, 3, 5)]
    return '#%02x%02x%02x' % tuple(round(a[i] + (b[i] - a[i]) * t) for i in range(3))
edge = mtn.boundary
ICEP = shape(ICE, 0.04, 94, 2).buffer(0.1)
out.append(poly(mtn.intersection(ICEP), '#dfe8ee'))
gl = []
pts = [p for p in jitter_pts(mtn.buffer(-0.1).intersection(VIEW), 0.28, 41) if math.hypot(p[0] - SUMMIT[0], p[1] - SUMMIT[1]) > 0.45] + [SUMMIT]
for (x, y) in pts:
    d = edge.distance(Point(x, y))
    hgt_f = min(d / 1.3, 1.0)
    ds = math.hypot(x - SUMMIT[0], y - SUMMIT[1]); t = max(0.0, 1 - ds / 2.5) ** 1.4
    if ds < 0.01: t = 1.25
    sc = (0.7 + 0.7 * hgt_f) * (1 + 2.6 * t)
    w, h = 0.15 * sc, 0.2 * sc * (1 + 0.45 * t)
    gl.append((y + h / 2, x, y, w, h, 0.95 if ICEP.contains(Point(x, y)) else min(t, 1.0)))
gl.sort()
mk = []
SYMS = {}
def msym(q):
    t = q / 10.0; sid = 'm%d' % q
    if sid in SYMS: return sid
    light, dark, ink = lerp('#ead19a', '#c9c4bb', t), lerp('#a97f47', '#7f7a73', t), lerp('#7d5a32', '#4f5b66', t)
    g = '<polygon points="-1,.5 0,-.5 0,.5" fill="%s"/><polygon points="0,-.5 1,.5 0,.5" fill="%s"/>' % (light, dark)
    cap = max(0.0, (t - 0.25) / 0.75) * 0.55
    if cap > 0.04:
        cy = -0.5 + cap
        g += '<polygon points="%.3f,%.3f 0,-.5 %.3f,%.3f 0,%.3f" fill="#fff"/><polygon points="0,-.5 %.3f,%.3f %.3f,%.3f 0,%.3f" fill="#c6d2db"/>' % (
            -cap, cy, -cap * 0.3, cy + 0.04, cy, cap, cy, cap * 0.3, cy + 0.03, cy + 0.05)
    g += '<polyline points="-1,.5 0,-.5 1,.5" fill="none" stroke="%s" stroke-width="%.3f" stroke-linejoin="round"/>' % (ink, 0.095 + 0.03 * t)
    SYMS[sid] = '<symbol id="%s" overflow="visible">%s</symbol>' % (sid, g)
    return sid
for (_, x, y, w, h, t) in gl:
    mk.append('<use href="#%s" transform="matrix(%.3f 0 0 %.3f %.2f %.2f)"/>' % (msym(int(round(t * 10))), w, h, x, y))
out.append('<g>' + ''.join(mk) + '</g>')
# tree marks
FALLC = [('#9a561f', '#d98a38', '#f0b766'), ('#93681d', '#cfa23c', '#ebcf78'), ('#8e4423', '#c7683a', '#e3966a'), ('#9a561f', '#d98a38', '#f0b766'), ('#7f6a22', '#b9a043', '#ddc77c')]
tk = []
TSYM = {}
for (x, y) in jitter_pts(forest.buffer(-0.05).intersection(VIEW), 0.17, 43, 0.4):
    c = ('#2f7d2e', '#4fae46', '#7cc95f')
    if fall.contains(Point(x, y)):
        h = (math.sin(x * 91.7 + y * 47.3) * 43758.55) % 1.0
        t = min(1.0, max(0.0, (x - FX0) / (FX1 - FX0) + (h - 0.5) * 0.45))
        a = FALLC[int(h * 997) % len(FALLC)]
        c = tuple(lerp(a[i], c[i], round(t * 4) / 4) for i in range(3))
    sid = TSYM.setdefault(c, 't%d' % len(TSYM))
    tk.append('<use href="#%s" x="%.2f" y="%.2f"/>' % (sid, x, y))
out.append('<g>' + ''.join(tk) + '</g>')
for c, sid in TSYM.items():
    SYMS[sid] = '<symbol id="%s" overflow="visible"><circle cx=".012" cy=".016" r=".072" fill="%s"/><circle r=".062" fill="%s"/><circle cx="-.02" cy="-.022" r=".028" fill="%s"/></symbol>' % (sid, c[0], c[1], c[2])
out.insert(0, '<defs>' + ''.join(SYMS.values()) + '</defs>')
BIOME = {'Marshland': '#7d9a52', 'Mountain': '#d6b462', 'Peak': '#a9a49c', 'Wasteland': '#b99167', 'Wetland': '#8fd3e6', 'RockyBeach': '#ecd79b',
         'Plains': '#a6d86c', 'Desert': '#f2d68c', 'Swamp': '#5d7b52', 'Forest': '#46a03e', 'Meadow': '#7fcf5a', 'Savannah': '#d2c35e'}
sr = random.Random(11); NETLOC = {}
for name, col in BIOME.items():
    sz = []
    cx, cy = POS['safariZone' + name]; x0, y0 = cx - 0.5, cy - 0.5
    sz.append('<rect x="%.3f" y="%.3f" width="1" height="1" fill="%s"/>' % (x0, y0, col))
    def pts(n, m=0.12): return [(x0 + sr.uniform(m, 1 - m), y0 + sr.uniform(m, 1 - m)) for _ in range(n)]
    if name in ('Marshland', 'Swamp'):
        for (x, y) in pts(5): sz.append('<ellipse cx="%.3f" cy="%.3f" rx="0.11" ry="0.05" fill="%s"/>' % (x, y, '#5fb6c9' if name == 'Marshland' else '#3f6b66'))
        for (x, y) in pts(6): sz.append('<path d="M%.3f,%.3f l0,-0.08 M%.3f,%.3f l0.03,-0.07" stroke="#3d5a2a" stroke-width="0.018"/>' % (x, y, x + 0.03, y))
    elif name == 'Wetland':
        for (x, y) in pts(9): sz.append('<path d="M%.3f,%.3f l0,-0.09 M%.3f,%.3f l0.03,-0.08 M%.3f,%.3f l-0.03,-0.08" stroke="#3f8a3a" stroke-width="0.018"/>' % (x, y, x, y, x, y))
    elif name in ('Mountain', 'Peak'):
        for (x, y) in ([(x0 + 0.33, y0 + 0.62), (x0 + 0.68, y0 + 0.45)] if name == 'Mountain' else [(x0 + 0.5, y0 + 0.6)]):
            w, h = (0.2, 0.3) if name == 'Mountain' else (0.3, 0.5)
            sz.append('<polygon points="%.3f,%.3f %.3f,%.3f %.3f,%.3f" fill="%s"/><polygon points="%.3f,%.3f %.3f,%.3f %.3f,%.3f" fill="%s"/>' %
                      (x - w, y + h / 2, x, y - h / 2, x, y + h / 2, '#ead19a' if name == 'Mountain' else '#d8d4ce', x, y - h / 2, x + w, y + h / 2, x, y + h / 2, '#a97f47' if name == 'Mountain' else '#7f7a73'))
            if name == 'Peak': sz.append('<polygon points="%.3f,%.3f %.3f,%.3f %.3f,%.3f" fill="#ffffff"/>' % (x - w * 0.35, y - h / 2 + h * 0.35, x, y - h / 2, x + w * 0.35, y - h / 2 + h * 0.35))
    elif name == 'Wasteland':
        for (x, y) in pts(5): sz.append('<path d="M%.3f,%.3f l0.08,0.04 l0.05,-0.05 l0.07,0.03" fill="none" stroke="#8a6643" stroke-width="0.018"/>' % (x - 0.1, y))
    elif name == 'RockyBeach':
        sz.append('<rect x="%.3f" y="%.3f" width="1" height="0.3" fill="#69c7de"/>' % (x0, y0 + 0.7))
        for (x, y) in pts(6, 0.15): sz.append('<circle cx="%.3f" cy="%.3f" r="0.055" fill="#8f8a83"/>' % (x, min(y, y0 + 0.66)))
    elif name == 'Plains':
        for (x, y) in pts(10): sz.append('<path d="M%.3f,%.3f l0.02,-0.05 l0.02,0.05" fill="none" stroke="#5f9a3b" stroke-width="0.016"/>' % (x, y))
    elif name == 'Desert':
        for (x, y) in pts(4): sz.append('<path d="M%.3f,%.3f q0.1,-0.07 0.2,0" fill="none" stroke="#c9a85a" stroke-width="0.02"/>' % (x - 0.1, y))
    elif name == 'Forest':
        for (x, y) in pts(14, 0.1): sz.append('<circle cx="%.3f" cy="%.3f" r="0.075" fill="#2f7d2e"/><circle cx="%.3f" cy="%.3f" r="0.06" fill="#4fae46"/>' % (x + 0.01, y + 0.015, x, y))
    elif name == 'Meadow':
        for (x, y) in pts(14): sz.append('<circle cx="%.3f" cy="%.3f" r="0.028" fill="%s"/>' % (x, y, sr.choice(['#f6a6c8', '#fff27a', '#ffffff'])))
    elif name == 'Savannah':
        for (x, y) in pts(3, 0.2): sz.append('<path d="M%.3f,%.3f l0,0.1" stroke="#6b4a2a" stroke-width="0.02"/><ellipse cx="%.3f" cy="%.3f" rx="0.11" ry="0.04" fill="#5b8a32"/>' % (x, y, x, y))
    sz.append('<rect x="%.3f" y="%.3f" width="1" height="1" fill="none" stroke="#6b4e28" stroke-width="0.04"/>' % (x0, y0))
    NETLOC['safariZone' + name] = ''.join(sz)
EDGE.setdefault('berryForest|bondBridge', {'r': [], 'b': []})['b'] += bridges_extra
TOWNS.update({'littlerootTown': 0.46, 'oldaleTown': 0.46, 'petalburgCity': 0.58, 'rustboroCity': 0.68, 'dewfordTown': 0.46, 'slateportCity': 0.7, 'mauvilleCity': 0.68, 'verdanturfTown': 0.46,
              'lavaridgeTown': 0.46, 'fallarborTown': 0.46, 'fortreeCity': 0.5, 'lilycoveCity': 0.72, 'mossdeepCity': 0.56, 'sootopolisCity': 0.46, 'everGrandeCity': 0.5, 'hoennPokemonLeague': 0.5})  # Hoenn (v0.58)
rnd = random.Random(7)
for t, sz_ in TOWNS.items():
    x, y = P(t); tw = []
    tw.append('<rect x="%.3f" y="%.3f" width="%.3f" height="%.3f" rx="0.08" fill="#efe5c9" stroke="#bfa979" stroke-width="0.025"/>' % (x - sz_ / 2, y - sz_ / 2, sz_, sz_))
    for _ in range(int(sz_ * 14)):
        bx, by = x + rnd.uniform(-sz_ / 2 + 0.06, sz_ / 2 - 0.15), y + rnd.uniform(-sz_ / 2 + 0.06, sz_ / 2 - 0.15)
        if math.hypot(bx + 0.045 - x, by + 0.045 - y) < 0.24: continue
        tw.append('<rect x="%.3f" y="%.3f" width="0.09" height="0.08" rx="0.015" fill="%s"/>' % (bx, by, rnd.choice(['#d9534f', '#5b8fd6', '#e8a33d', '#c76b9a'])))
    NETLOC[t] = ''.join(tw)
def segd(g): return ' '.join('M' + ' L'.join('%.2f,%.2f' % q for q in x.coords) for x in g)
NET = {'edges': {k: {'r': segd(v['r']), 'b': segd(v['b'])} for k, v in EDGE.items() if v['r'] or v['b']}, 'locs': NETLOC}
# faint outlines for the fog edge
REAL = box(74.5, 84.6, 130, 130)
def lines_d(g):
    out = []
    g = g.simplify(0.01)
    for ln in (g.geoms if hasattr(g, 'geoms') else [g]):
        if ln.geom_type == 'LineString' and ln.length > 0.05:
            out.append('M' + ' L'.join('%.2f,%.2f' % q for q in ln.coords))
    return ' '.join(out)
outline = ('<path d="%s" fill="none" stroke="#cfe3ee" stroke-width="0.035"/>' % lines_d(land.boundary.intersection(REAL)) +
           '<path d="%s" fill="none" stroke="#e6d3a6" stroke-width="0.03"/>' % lines_d(mtn.boundary.intersection(REAL).difference(land.boundary.buffer(0.02))))
TUNNELS = [['Underground Path', [list(P('route5')), [P('route5')[0] + 0.4, P('route5')[1] + 0.4], [P('route6')[0] + 0.4, P('route6')[1] - 0.4], list(P('route6'))]],
           ['Underground Path', [list(P('route7')), [P('route7')[0] + 0.4, P('route7')[1] + 0.4], [P('route8')[0] - 0.4, P('route8')[1] + 0.4], list(P('route8'))]],
           ['Union Cave', [[95.5, 94], [95.5, 101.25], [97, 101.25]]],
           ["Diglett's Cave", [[112, 91], [114.9, 91], [114.9, 92.4], [119.5, 92.4], [119.5, 96.25], [122, 96.25], [122, 97]]]]
print('art', len(''.join(out)) // 1024, 'KB', 'mountain marks', len(mk), 'trees', len(tk))
print('roads drawn as bridges where they cross water:', ', '.join(bridged))
for a_, b_ in LANES['pieces']:  # a sea lane must never cross land
    if LineString([LANES['nodes'][a_], LANES['nodes'][b_]]).intersects(land): problems.append('SEA LANE OVER LAND %s-%s' % (a_, b_))
print('PROBLEMS:\n' + '\n'.join(problems) if problems else 'no problems')


# ------------------------------------------------------------------ mapart.js for the game (v0.56)
def floor_label(rep, fid):
    base = COLLAPSE[rep][0]
    if fid == rep and rep in ('mtSilver', 'mtEmber'): return 'Outside'
    FIX = {'diglettsCave': 'B1F', 'teamRocketHQ': 'B1F'}
    if fid in FIX: return FIX[fid]
    nm = L[fid]['name'] if isinstance(L.get(fid), dict) else LNAME.get(fid, fid)
    for b in (base, base.replace('.', ''), base.replace('é', 'e')):
        if nm.startswith(b): nm = nm[len(b):]; break
    nm = nm.strip(' -–:.')
    return nm or '1F'
LNAME = {l['id']: l['name'] for l in D['locs']}
ORDER = {'mtSilver': ['mtSilver', 'mtSilverMountainside', 'mtSilver1F', 'mtSilver1FTop', 'mtSilver2F', 'mtSilver3F', 'mtSilver4F', 'mtSilverTop', 'mtSilverSummit']}
groups = {}
for rep_, (label, fl) in COLLAPSE.items():
    ids = [rep_] + list(fl)
    if rep_ in ORDER: ids.sort(key=lambda i: ORDER[rep_].index(i))
    groups[rep_] = {'label': label.replace(' (Hoenn)', ''), 'floors': [[i, floor_label(rep_, i) if i in LNAME else i] for i in ids]}
TREPL = {'Union Cave': ['ruinsOfAlph|unionCave'], "Diglett's Cave": ['diglettsCaveN|route11']}
tun = []
for name, ptsl in TUNNELS:
    a_, b_ = tuple(ptsl[0]), tuple(ptsl[-1])
    ends = [next(k for k, v in POS.items() if tuple(v) == p and k not in HIDDEN) for p in (a_, b_)]
    tun.append({'name': name, 'ends': ends, 'points': [[round(x, 2), round(y, 2)] for x, y in ptsl], 'replaces': TREPL.get(name, [])})
# The map is a fixed rectangle (v0.56.1): 5 squares past the furthest places (Jack), and since v0.58 as far
# south as Faraway Island, so it isn't cut in half. The sea fills it and nothing is drawn outside it.
BOUNDS = [57.5, 83, 72.5, 50.5]
ART = {}
if __name__ == '__main__':
    # v0.58 — the land itself comes from tools/world_map.py (the World Plan's land style, whole map at
    # once). The coast shapes above now only decide where Kanto, Johto and Sevii roads are bridges.
    import subprocess, tempfile
    tmp = os.path.join(tempfile.mkdtemp(), 'land.json')
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'world_map.py'), tmp, '--game=%s' % ','.join(str(v) for v in BOUNDS)], check=True)
    LAND = json.load(open(tmp, encoding='utf-8'))
    ring = lambda q: Polygon(q).buffer(0)
    SHORE = unary_union([ring(q) for q, h in LAND['shore'] if h < 0]).difference(unary_union([ring(q) for q, h in LAND['shore'] if h >= 0]))
    # Hoenn's roads: straight between two land dots; water on the way is a gap if the link needs Surf, a bridge if not
    gates = {}
    for c in CONNS: gates.setdefault(tuple(sorted((rep.get(c['fromLocationId'], c['fromLocationId']), rep.get(c['toLocationId'], c['toLocationId'])))), []).append(c['requiresItem'])
    onland = lambda k: SHORE.contains(Point(POS[k]))
    flat = lambda g: [x for x in (g.geoms if hasattr(g, 'geoms') else [g]) if x.geom_type == 'LineString' and x.length > 0.12]
    hb = []
    for a, b in D['conns']:
        a, b = sorted((rep.get(a, a), rep.get(b, b)))
        if a == b or not (a in HOENN and b in HOENN) or a in HIDDEN or b in HIDDEN or '%s|%s' % (a, b) in NET['edges'] or not (onland(a) and onland(b)): continue
        seg = LineString([POS[a], POS[b]]); surf = 'hm-surf' in str(gates[(a, b)])
        r, wet = flat(seg.intersection(SHORE.buffer(0.02))), flat(seg.difference(SHORE.buffer(-0.02)))
        if wet and not surf: hb.append('%s-%s' % (a, b))
        NET['edges']['%s|%s' % (a, b)] = {'r': segd(r), 'b': '' if surf else segd(wet)}
    print('Hoenn roads', sum(1 for k in NET['edges'] if k.split('|')[0] in HOENN), 'bridges', hb)
    ART = {'terrain': LAND['terrain'], 'outline': LAND['outline'], 'edges': dict(sorted(NET['edges'].items())), 'places': dict(sorted(NET['locs'].items())), 'tunnels': tun, 'groups': groups, 'bounds': BOUNDS}
js = ('// PokeProf — World map art (v0.56; new land and Hoenn v0.58). GENERATED by tools/map_build.py; do not hand-edit.\n'
      '// Grid units (1 = one map square, same as mapCol/mapRow). See DESIGN.md "World Map Look".\n'
      'const MAP_ART = ' + json.dumps(ART, ensure_ascii=False, separators=(',', ':')) + ';\n')
open(os.path.join(ROOT, 'mapart.js'), 'w', encoding='utf-8').write(js)
if ART: print('mapart.js KB', len(js.encode()) // 1024, 'bounds', BOUNDS, 'groups', len(groups), 'tunnels', [(t['name'], t['ends']) for t in tun])

# ------------------------------------------------------------------ ship sailing times (--ships)
# DESIGN.md "Ships": a ship connection's travelTime is the sailing distance between its two stops,
# measured around the land (any-angle shortest path on a 0.25-square grid, keeping 0.15 squares off
# the coast), scaled so S.S. Anne -> Two Island = 9 cycles (the v0.56 recompute, option b). Prints the
# table and every connections.js value that differs; it doesn't edit connections.js.
if '--ships' in sys.argv:
    import heapq
    import numpy as np
    from shapely.prepared import prep
    R = 0.25; X0, Y0, X1, Y1 = 52, 76, 140, 138
    W, H = int((X1 - X0) / R), int((Y1 - Y0) / R)
    blk = prep(SHORE.buffer(0.15))
    free = np.zeros((H, W), bool)
    for j in range(H):
        for i in range(W):
            free[j, i] = not blk.contains(Point(X0 + (i + .5) * R, Y0 + (j + .5) * R))
    STOPS = {loc: LANES['nodes'][n] for loc, n in LANES['stops'].items()}
    def cell(p): return (int((p[1] - Y0) / R), int((p[0] - X0) / R))
    def snap(c):  # the nearest open-sea square: a dock sits right at the coast
        return min(((j, i) for j in range(c[0] - 4, c[0] + 5) for i in range(c[1] - 4, c[1] + 5) if free[j, i]), key=lambda q: (q[0] - c[0]) ** 2 + (q[1] - c[1]) ** 2)
    def los(a, b):
        (j0, i0), (j1, i1) = a, b; n = int(max(abs(j1 - j0), abs(i1 - i0)) * 2) + 1
        for k in range(n + 1):
            t = k / n; j = round(j0 + (j1 - j0) * t); i = round(i0 + (i1 - i0) * t)
            if not free[j, i]: return False
        return True
    def theta(src):
        s0 = cell(src)
        s0 = snap(s0)
        g = {s0: 0.0}; par = {s0: s0}; pq = [(0, s0)]; done = set()
        while pq:
            _, u = heapq.heappop(pq)
            if u in done: continue
            done.add(u)
            for dj in (-1, 0, 1):
                for di in (-1, 0, 1):
                    if not dj and not di: continue
                    v = (u[0] + dj, u[1] + di)
                    if not (0 <= v[0] < H and 0 <= v[1] < W) or not free[v] or v in done: continue
                    pp = par[u]
                    if los(pp, v): cand, best = g[pp] + math.hypot(v[0] - pp[0], v[1] - pp[1]) * R, pp
                    else: cand, best = g[u] + math.hypot(dj, di) * R, u
                    if cand < g.get(v, 1e9): g[v] = cand; par[v] = best; heapq.heappush(pq, (cand, v))
        return g
    DIST = {}
    for a in STOPS:
        g = theta(STOPS[a])
        for b in STOPS:
            DIST[(a, b)] = g.get(snap(cell(STOPS[b])), 1e9)
    k = 9 / DIST[('sSAnne', 'twoIsland')]
    T = {ab: max(1, round(d * k)) for ab, d in DIST.items()}
    print('scale: 9 cycles =', round(DIST[('sSAnne', 'twoIsland')], 2), 'squares (S.S. Anne -> Two Island)')
    names = list(STOPS)
    for a in names: print('%-15s' % a, ' '.join('%3s' % (T[(a, b)] if a != b else '-') for b in names))
    diff = ['%s -> %s: connections.js %s, computed %s' % (c['fromLocationId'], c['toLocationId'], c['travelTime'], T[(c['fromLocationId'], c['toLocationId'])])
            for c in CONNS if c.get('travelTime') and (c['fromLocationId'], c['toLocationId']) in T and c['travelTime'] != T[(c['fromLocationId'], c['toLocationId'])]]
    print('connections.js matches' if not diff else 'DIFFERENT IN connections.js:\n' + '\n'.join(diff))
