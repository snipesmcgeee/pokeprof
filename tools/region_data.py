#!/usr/bin/env python3
"""PokeProf region data (v0.58) — puts a region's places, links, ships, sea lanes and items into the game's files.
See DESIGN.md "New Region Playbook".

  python3 tools/region_data.py export REGION FILE   # write an existing region as a region file (a worked example)
  python3 tools/region_data.py add FILE [--dry]     # add a new region from its region file; --dry only checks it

A region file is JSON:
  region   the name, e.g. "Sinnoh"
  places   [{id, name, heals, shop, time, dot, method?, note?, mapLabel?, labelSide?, partOf?, waypointOnly?}]  dot = [column, row], or null for a dungeon
           floor that shares its dungeon's dot. shop = null, "basic" or "full". time = the measured walk (travelTime).
           partOf = the floor this hidden half belongs to: same name, no dot, heal, shop or wild Pokemon (v0.59, "Dungeon
           paths"). waypointOnly = true: walked through, never offered as a destination.
           method is worked out from encounters.js when left out (land, else surf, else grass).
  links    [[from, to, gate going, gate coming back, ship cycles or null]]  a gate is null, an item id, or a list of ids;
           false = a one-way
           link, no way in that direction (a ledge). One line per pair; both directions are written. Links to places already in the game go here too.
  lanes    {nodes, pieces, stops}  what this region adds to MAP_SEA_LANES (may be left out)
  items    [{like, itemId, name, description, ...}]  a copy of the item `like` with these fields changed.
           Badges go after the last badge, trophies after the last trophy, anything else at the end.
`add` stops without writing anything if an id is taken, a link points nowhere, a gate isn't an item, two dots sit on
the same spot, or a place can't be reached. It never touches encounters.js, trainers.js or mapart.js (they have their
own builders), and never edits what is already there.
"""
import json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

def load(name, const):
    s = open(os.path.join(ROOT, name), encoding='utf-8').read()
    i = s.index('=', s.index('const ' + const + ' ')) + 1; i += len(s[i:]) - len(s[i:].lstrip())
    v, n = json.JSONDecoder().raw_decode(s[i:]); return s, v, i, i + n
fmt = lambda o: json.dumps(o, ensure_ascii=False, indent=2)
def count(s, n): return re.sub(r'// (Entries|Items|Connections|Locations): \d+', lambda m: f'// {m[1]}: {n}', s, count=1)
def save(name, s): open(os.path.join(ROOT, name), 'w', encoding='utf-8').write(s)
EXTRA = ('note', 'mapLabel', 'labelSide', 'partOf', 'waypointOnly')
glist = lambda g: [] if g in (None, False) else g if isinstance(g, list) else [g]

def export(region, path):
    L, C, M = load('locations.js', 'LOCATIONS')[1], load('connections.js', 'CONNECTIONS_DATA')[1], load('connections.js', 'MAP_SEA_LANES')[1]
    mine = [l for l in L if l['region'] == region]; ids = {l['locationId'] for l in mine}
    if not ids: sys.exit('no places in ' + region)
    order = {l['locationId']: i for i, l in enumerate(L)}
    places = []
    for l in mine:
        p = dict(id=l['locationId'], name=l['name'], heals=l['heals'], shop=l['shopTier'], time=l['travelTime'], dot=[l['mapCol'], l['mapRow']] if l['mapCol'] is not None else None, method=l['defaultEncounterMethod'])
        p.update({k: l[k] for k in EXTRA if l.get(k)}); places.append(p)
    back = {(c['fromLocationId'], c['toLocationId']): c for c in C}; links, done = [], set()
    for c in C:
        f, t = c['fromLocationId'], c['toLocationId']
        if not {f, t} & ids or (t, f) in done: continue
        done.add((f, t)); links.append([f, t, c['requiresItem'], back[(t, f)]['requiresItem'] if (t, f) in back else False, c['travelTime']])
    stops = {k: v for k, v in M['stops'].items() if k in ids}
    out = dict(region=region, places=places, links=links, lanes=dict(nodes={v: M['nodes'][v] for v in stops.values()}, pieces=[p for p in M['pieces'] if set(p) & set(stops.values())], stops=stops), items=[])
    body = '{\n' + ',\n'.join(f' {json.dumps(k)}: ' + ('[\n' + ',\n'.join('  ' + json.dumps(x, ensure_ascii=False) for x in v) + '\n ]' if isinstance(v, list) and v else json.dumps(v, ensure_ascii=False)) for k, v in out.items()) + '\n}\n'
    open(path, 'w', encoding='utf-8').write(body)
    print(f'{path}: {len(places)} places, {len(links)} links. Sea lanes: only the pieces that touch a dock; items: not included (look in items.js)')

def add(path, dry):
    R = json.load(open(path, encoding='utf-8')); bad = []
    ls, L, la, lb = load('locations.js', 'LOCATIONS'); it, I, ia, ib = load('items.js', 'ITEMS_DATA')
    E = load('encounters.js', 'ENCOUNTERS')[1]; meth = {}
    for e in E: meth.setdefault(e['locationId'], set()).add(e['encounterMethod'])
    had = {l['locationId'] for l in L}; new = [p['id'] for p in R['places']]; ids = had | set(new); items = {i['itemId']: i for i in I}
    names = {l['name'] for l in L}; dots = {(l['mapCol'], l['mapRow']): l['name'] for l in L if l['mapCol'] is not None}
    for p in R['places']:
        if p['id'] in had or new.count(p['id']) > 1: bad.append('id already used: ' + p['id'])
        if p.get('partOf'):
            whole = next((q for q in R['places'] if q['id'] == p['partOf']), None)
            if not whole or whole.get('partOf') or whole['name'] != p['name'] or p['dot'] or p['heals'] or p['shop'] or p['id'] in meth: bad.append(f"{p['id']}: a hidden half needs the same name as its floor ({p['partOf']}) and no dot, heal, shop or wild Pokemon")
        elif p['name'] in names: bad.append(f"name already used: {p['name']} (add the region in brackets, like \"Victory Road (Hoenn)\")")
        names.add(p['name'])
        if p['dot']:
            if tuple(p['dot']) in dots: bad.append(f"{p['name']} sits on {dots[tuple(p['dot'])]}")
            dots[tuple(p['dot'])] = p['name']
        if not isinstance(p['time'], int) or p['time'] < 1: bad.append(f"{p['name']}: time must be a whole number, 1 or more")
    for n in R.get('items', []):
        if n['itemId'] in items: bad.append('item already there: ' + n['itemId'])
        elif n['like'] not in items: bad.append('no item called ' + n['like'])
        else: items[n['itemId']] = {**items[n['like']], **{k: v for k, v in n.items() if k != 'like'}}
    cs, C, ca, cb = load('connections.js', 'CONNECTIONS_DATA'); pairs = {(c['fromLocationId'], c['toLocationId']) for c in C}
    for f, t, g1, g2, ship in R['links']:
        for x in (f, t):
            if x not in ids: bad.append(f'link {f} - {t}: no place called {x}')
        for g in glist(g1) + glist(g2):
            if g not in items: bad.append(f'link {f} - {t}: no item called {g}')
        for a, b, g in ((f, t, g1), (t, f, g2)):
            if g is False: continue
            if (a, b) in pairs: bad.append(f'link twice: {a} - {b}')
            pairs.add((a, b)); C.append(dict(fromLocationId=a, toLocationId=b, requiresItem=g, travelTime=ship))
    reach, todo = {'palletTown'}, ['palletTown']
    while todo:
        u = todo.pop()
        for a, b in pairs:
            if a == u and b not in reach: reach.add(b); todo.append(b)
    bad += ["can't be reached: " + p for p in new if p not in reach]
    if bad: sys.exit('Nothing written.\n - ' + '\n - '.join(bad))
    for p in R['places']:
        m = meth.get(p['id'], set())
        o = dict(locationId=p['id'], name=p['name'], region=R['region'], heals=bool(p['heals']), shopTier=p['shop'], travelTime=p['time'], mapCol=p['dot'][0] if p['dot'] else None, mapRow=p['dot'][1] if p['dot'] else None,
                 defaultEncounterMethod=p.get('method') or next((x for x in ('cave', 'grass', 'surf') if x in m), 'grass'))
        if p.get('mapLabel'): o = {'locationId': o.pop('locationId'), 'name': o.pop('name'), 'mapLabel': p['mapLabel'], **o}
        o.update({k: p[k] for k in EXTRA if k != 'mapLabel' and p.get(k)})
        L.append(o)
    for n in R.get('items', []):
        o = items[n['itemId']]; k = len(I)
        same = [i for i, x in enumerate(I) if x['itemCategory'] == o['itemCategory'] and (o['itemCategory'] != 'badge' or x.get('gymType'))]
        if o['itemCategory'] in ('badge', 'trophy') and same: k = same[-1] + 1
        I.insert(k, o)
    print(f"{R['region']}: {len(new)} places, {len(R['links'])} links, {len(R.get('items', []))} items" + (' - checks passed, nothing written' if dry else ''))
    if dry: return
    cs = count(cs[:ca] + fmt(C) + cs[cb:], len(C)); save('connections.js', cs)
    cs, adj, a, b = load('connections.js', 'CONNECTIONS')          # the plain neighbour list, same file
    for c in C:
        v = adj.setdefault(c['fromLocationId'], [])
        if c['toLocationId'] not in v: v.append(c['toLocationId'])
    old = [k for k in adj if k in had]; adj = {k: adj[k] for k in old + [l['locationId'] for l in L if l['locationId'] in adj and l['locationId'] not in had]}
    save('connections.js', cs[:a] + fmt(adj) + cs[b:])
    if R.get('lanes'):
        cs, M, a, b = load('connections.js', 'MAP_SEA_LANES'); M['nodes'].update(R['lanes']['nodes']); M['pieces'] += [p for p in R['lanes']['pieces'] if p not in M['pieces']]; M['stops'].update(R['lanes']['stops'])
        save('connections.js', cs[:a] + fmt(M) + cs[b:])
    save('locations.js', count(ls[:la] + fmt(L) + ls[lb:], len(L)))
    if R.get('items'): save('items.js', count(it[:ia] + fmt(I) + it[ib:], len(I)))
    print('Next: encounter_builder.py, map_build.py (then --ships), gym_builder.py, region_check.cjs')

if __name__ == '__main__':
    a = sys.argv[1:]
    if len(a) == 3 and a[0] == 'export': export(a[1], a[2])
    elif len(a) >= 2 and a[0] == 'add': add(a[1], '--dry' in a)
    else: sys.exit(__doc__)
