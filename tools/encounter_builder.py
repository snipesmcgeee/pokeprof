#!/usr/bin/env python3
"""PokeProf encounter table builder (v0.52).

Builds encounters.js from the games' own encounter data plus the hand-placed
entries in tools/encounter_config.json. Rules: see "Wild Encounter Table Rules"
in DESIGN.md.

  python3 tools/encounter_builder.py            # writes encounters.js
  python3 tools/encounter_builder.py --check    # rebuild and compare, write nothing

Game data comes from pret's disassembly/decompilation projects (exact copies of
the games' own tables), fetched at the pinned commits listed in the config and
cached outside the repo.
"""
import json, os, re, sys, urllib.request, datetime, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG = os.path.join(ROOT, 'tools', 'encounter_config.json')
OUT = os.path.join(ROOT, 'encounters.js')
CACHE = os.path.expanduser('~/.cache/pokeprof-encounter-sources')

# Encounter slot odds, in percent, straight from each game's code.
GEN1_SLOTS = [20, 20, 15, 10, 10, 10, 5, 5, 4, 1]          # grass and surf (51/51/39/25/25/25/13/13/11/3 of 256)
GEN1_YELLOW_SUPER = [40, 30, 20, 10]                        # Yellow Super Rod
GEN3_RATES = {'land': [20, 20, 10, 10, 10, 10, 5, 5, 4, 4, 1, 1],
              'surf': [60, 30, 5, 4, 1], 'rock': [60, 30, 5, 4, 1],
              'old': [70, 30], 'good': [60, 20, 20], 'super': [40, 40, 15, 4, 1]}
GEN3_FISH_SLOTS = {'old': [0, 1], 'good': [2, 3, 4], 'super': [5, 6, 7, 8, 9]}
GEN1_VERSIONS = ('red', 'blue', 'yellow')
GEN3_VERSIONS = ('firered', 'leafgreen')

def norm(name):
    name = name.replace('♀', 'F').replace('♂', 'M')
    return re.sub(r'[^A-Z0-9]', '', name.upper())

# ---------------------------------------------------------------- sources
def fetch(repo, sha, path):
    local = os.path.join(CACHE, repo, sha, path)
    if not os.path.exists(local):
        os.makedirs(os.path.dirname(local), exist_ok=True)
        url = f'https://raw.githubusercontent.com/pret/{repo}/{sha}/{path}'
        with urllib.request.urlopen(url) as r, open(local, 'wb') as f:
            f.write(r.read())
    return open(local, encoding='utf-8').read()

def parse_gen1_map(text, version):
    """Return {'land': [(level, SPECIES)...], 'surf': [...]} for one Gen 1 map file."""
    out = {'land': [], 'surf': []}; cur = None; stack = []
    for raw in text.splitlines():
        s = raw.split(';')[0].strip()
        m = re.match(r'IF DEF\(_(\w+)\)', s)
        if m: stack.append(m.group(1).lower() == version); continue
        m = re.match(r'ELIF DEF\(_(\w+)\)', s)
        if m: stack[-1] = m.group(1).lower() == version; continue
        if s == 'ELSE': stack[-1] = not stack[-1]; continue
        if s == 'ENDC': stack.pop(); continue
        if not all(stack): continue
        if s.startswith('def_grass_wildmons'): cur = 'land'; continue
        if s.startswith('def_water_wildmons'): cur = 'surf'; continue
        if s.startswith('end_'): cur = None; continue
        m = re.match(r'db\s+(\d+),\s*(\w+)', s)
        if m and cur: out[cur].append((int(m.group(1)), m.group(2)))
    return out

def gen1_fishing(cfg, version):
    """{MAP_CONST: {'super': [(weight, level, SPECIES)]}} plus the fixed Old/Good Rod lists."""
    repo = 'pokeyellow' if version == 'yellow' else 'pokered'
    text = fetch(repo, cfg['sources'][repo], 'data/wild/super_rod.asm')
    supers = {}
    if version == 'yellow':
        for line in text.splitlines():
            m = re.match(r'\s*db (\w+), (.+)', line)
            if not m or m.group(1) == '-1': continue
            parts = [p.strip() for p in m.group(2).split(',')]
            supers[m.group(1)] = [(GEN1_YELLOW_SUPER[i], int(parts[2*i+1]), parts[2*i]) for i in range(4)]
    else:
        maps, groups, cur = {}, {}, None
        for line in text.splitlines():
            m = re.match(r'\s*dbw (\w+),\s*\.(\w+)', line)
            if m: maps[m.group(1)] = m.group(2); continue
            m = re.match(r'\.(\w+):', line.strip())
            if m: cur = m.group(1); groups[cur] = []; continue
            m = re.match(r'\s*db (\d+), (\w+)', line)
            if m and cur: groups[cur].append((int(m.group(1)), m.group(2)))
        for mp, g in maps.items():
            mons = groups[g]
            supers[mp] = [(100 / len(mons), lv, sp) for lv, sp in mons]
    return supers

class Sources:
    def __init__(self, cfg):
        self.cfg = cfg
        self.gen1_maps = {}
        self.gen1_super = {v: gen1_fishing(cfg, v) for v in GEN1_VERSIONS}
        frlg = json.loads(fetch('pokefirered', cfg['sources']['pokefirered'], 'src/data/wild_encounters.json'))
        self.gen3 = collections.defaultdict(list)
        for e in frlg['wild_encounter_groups'][0]['encounters']:
            ver = 'firered' if e['base_label'].endswith('FireRed') else 'leafgreen'
            self.gen3[(e['map'], ver)].append(e)

    def gen1_map(self, label, version):
        key = (label, version)
        if key not in self.gen1_maps:
            repo = 'pokeyellow' if version == 'yellow' else 'pokered'
            self.gen1_maps[key] = parse_gen1_map(fetch(repo, self.cfg['sources'][repo], f'data/wild/maps/{label}.asm'), version)
        return self.gen1_maps[key]

    def table(self, version, src, kind):
        """One version's table for one location as [(weight, minLv, maxLv, SPECIES)], weights summing to 100, or None."""
        if version in GEN1_VERSIONS:
            g1 = src.get('gen1y' if version == 'yellow' and 'gen1y' in src else 'gen1')
            if not g1: return None
            label, mapc = g1
            if kind in ('land', 'surf'):
                if not label: return None
                slots = self.gen1_map(label, version)[kind]
                return [(GEN1_SLOTS[i], lv, lv, sp) for i, (lv, sp) in enumerate(slots)] or None
            sup = self.gen1_super[version].get(mapc)
            if not sup: return None          # no fishable water in this map for this version
            if kind == 'old': return [(100, 5, 5, 'MAGIKARP')]
            if kind == 'good': return [(50, 10, 10, 'GOLDEEN'), (50, 10, 10, 'POLIWAG')]
            if kind == 'super': return [(w, lv, lv, sp) for w, lv, sp in sup]
            return None
        maps = src.get('frlg') or []
        per_map = []
        for mp in maps:
            for e in self.gen3.get((mp, version), [])[:1]:   # first entry = the map's default table
                key = {'land': 'land_mons', 'surf': 'water_mons', 'rock': 'rock_smash_mons'}.get(kind, 'fishing_mons')
                if key not in e: continue
                mons = e[key]['mons']
                idx = GEN3_FISH_SLOTS[kind] if key == 'fishing_mons' else range(len(mons))
                rates = GEN3_RATES[kind]
                rows = [(rates[j], mons[i]['min_level'], mons[i]['max_level'], mons[i]['species'][8:]) for j, i in enumerate(idx)]
                per_map.append(rows)
        if not per_map: return None
        return [(w / len(per_map), a, b, s) for rows in per_map for (w, a, b, s) in rows]

# ---------------------------------------------------------------- build
def load_dex():
    text = open(os.path.join(ROOT, 'pokedex.js'), encoding='utf-8').read()
    start = text.index('[', text.index('POKEDEX_DATA'))
    end = text.index('\n];', start)
    names = {}
    for p in json.loads(text[start:end + 2]):
        if p.get('formName') in (None, ''):
            names.setdefault(norm(p['name']), p['dexId'])
    return names

def canonical(sources, region_weights, src, kind, dex):
    """Weighted sum over the region's source games -> {dexId: [weight, minLv, maxLv]}."""
    acc = {}
    for version, w in region_weights.items():
        rows = sources.table(version, src, kind)
        if not rows: continue
        for rate, lo, hi, sp in rows:
            d = dex[norm(sp)]
            r = acc.setdefault(d, [0.0, lo, hi])
            r[0] += rate * w; r[1] = min(r[1], lo); r[2] = max(r[2], hi)
    return acc

def clean(x):
    x = round(x, 8)
    return int(x) if x == int(x) else x

def build(cfg, dex=None, sources=None):
    dex = dex or load_dex()
    sources = sources or Sources(cfg)
    rows = []
    for loc_id, loc in cfg['locations'].items():
        weights = cfg['regions'][loc['region']]['weights']
        for t in loc['tables']:
            canon = canonical(sources, weights, loc['sources'], t['kind'], dex)
            for d, (w, lo, hi) in canon.items():
                rows.append({'locationId': loc_id, 'dexId': d, 'minLevel': lo, 'maxLevel': hi, 'encounterRate': clean(w),
                             'encounterMethod': t['method'], 'requiresItem': t['requiresItem'], 'formName': None})
    for a in cfg['added']:
        rows.append(dict(a))
    for mt in cfg['manualTables']:
        for r in mt['rows']:
            rows.append({'locationId': mt['locationId'], 'dexId': r['dexId'], 'minLevel': r['minLevel'], 'maxLevel': r['maxLevel'],
                         'encounterRate': r['encounterRate'], 'encounterMethod': mt['method'], 'requiresItem': mt['requiresItem'],
                         'formName': r.get('formName')})
    rows.sort(key=lambda r: (r['dexId'], r['locationId']))
    return rows

def render(rows):
    keys = ['locationId', 'dexId', 'minLevel', 'maxLevel', 'encounterRate', 'encounterMethod', 'requiresItem', 'formName']
    body = ',\n'.join('  ' + json.dumps({k: r[k] for k in keys}, ensure_ascii=False, indent=2).replace('\n', '\n  ') for r in rows)
    return ('// PokeProf — Encounters Database\n'
            '// Generated by tools/encounter_builder.py — edit tools/encounter_config.json and re-run; do not edit by hand\n'
            f'// Generated: {datetime.date.today().isoformat()}\n'
            f'// Entries: {len(rows)}\n\n'
            'const ENCOUNTERS = [\n' + body + '\n];\n\n'
            'function getEncountersForLocation(locationId) {\n'
            '  return ENCOUNTERS.filter(e => e.locationId === locationId);\n'
            '}\n')

if __name__ == '__main__':
    cfg = json.load(open(CONFIG, encoding='utf-8'))
    text = render(build(cfg))
    if '--check' in sys.argv:
        cur = open(OUT, encoding='utf-8').read()
        strip = lambda s: re.sub(r'// Generated: .*\n', '', s)
        print('encounters.js is up to date' if strip(cur) == strip(text) else 'encounters.js differs from a fresh build')
    else:
        open(OUT, 'w', encoding='utf-8').write(text)
        print('wrote', OUT)
