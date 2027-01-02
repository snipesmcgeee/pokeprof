#!/usr/bin/env python3
"""PokeProf encounter table builder (v0.52; Johto added v0.53; Hoenn added v0.58).

Builds encounters.js from the games' own encounter data plus the hand-placed
entries in tools/encounter_config.json. Rules: see "Wild Encounter Table Rules"
in DESIGN.md.

  python3 tools/encounter_builder.py            # writes encounters.js
  python3 tools/encounter_builder.py --check    # rebuild and compare, write nothing
  python3 tools/encounter_builder.py --planned FILE   # also build regions marked "planned"; writes FILE, never encounters.js

Game data comes from pret's disassembly/decompilation projects (exact copies of
the games' own tables), fetched at the pinned commits listed in the config and
cached outside the repo. Omega Ruby/Alpha Sapphire has no such project, so its
slot tables come from altissimo1.github.io (also pinned; see DESIGN.md, Hoenn Region).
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
GSC_VERSIONS = ('gold', 'silver', 'crystal')
HGSS_VERSIONS = ('heartgold', 'soulsilver')
RSE_VERSIONS = ('ruby', 'sapphire', 'emerald')
ORAS_VERSIONS = {'omegaruby': 'Omega Ruby', 'alphasapphire': 'Alpha Sapphire'}
ORAS_REPO = 'altissimo1/altissimo1.github.io'
ORAS_KINDS = {'land': ('walking', 'tall_grass'), 'surf': ('surfing',), 'rock': ('rock_smash',), 'dive': ('walking',)}
GSC_GRASS = [30, 30, 20, 10, 5, 4, 1]                       # per time of day (morning, day, night)
GSC_WATER = [60, 30, 10]
GEN4_RATES = {'land': GEN3_RATES['land'], 'surf': [60, 30, 5, 4, 1], 'rock': [80, 20],
              'old': [40, 30, 15, 10, 5], 'good': [40, 30, 15, 10, 5], 'super': [40, 30, 15, 10, 5]}
HGSS_NIGHT_FISH_SLOT = {'good': 3, 'super': 1}              # slot taken by the map's night fish at night
TIMES = ('morn', 'day', 'nite')
EXTRA_SHARE = 3 / 400                                       # radio / swarm / Headbutt species: weight 3 on a 400 table

def gsc_const(name):
    s = re.sub(r'(?<=[a-z])(?=[A-Z0-9])|(?<=[A-Z0-9])(?=[A-Z][a-z])', '_', name)
    return s.upper()

def asm_lines(text, version):
    """Yield code lines with IF DEF(_GOLD)/ELIF DEF(_SILVER)/ELSE/ENDC resolved for one version."""
    stack = []
    for raw in text.splitlines():
        s = raw.split(';')[0].strip()
        m = re.match(r'IF DEF\(_(\w+)\)', s)
        if m: stack.append(m.group(1).lower() == version); continue
        m = re.match(r'ELIF DEF\(_(\w+)\)', s)
        if m: stack[-1] = m.group(1).lower() == version; continue
        if s == 'ELSE': stack[-1] = not stack[-1]; continue
        if s == 'ENDC': stack.pop(); continue
        if all(stack) and s: yield s

def parse_gsc_wild(text, version):
    """{MAP: [(level, SPECIES), ...]} for a Gold/Silver/Crystal grass or water file (swarm files too)."""
    out = {}; cur = None
    for s in asm_lines(text, version):
        m = re.match(r'(?:def_grass_wildmons|def_water_wildmons|map_id)\s+(\w+)', s)
        if m: cur = m.group(1); out[cur] = []; continue
        if s.startswith('end_'): cur = None; continue
        m = re.match(r'db\s+(\d+),\s*([A-Z_0-9]+)$', s)
        if m and cur: out[cur].append((int(m.group(1)), m.group(2)))
    return out

def parse_gsc_fish(text, version):
    """{group_key: {'old'|'good'|'super': [(chance, level, day_species, nite_species)]}}"""
    lines = list(asm_lines(text, version))
    order = [re.match(r'fishgroup [^,]+,\s*\.(\w+)_Old', s).group(1) for s in lines if s.startswith('fishgroup')]
    blocks, cur = {}, None
    for s in lines:
        m = re.match(r'\.(\w+):', s)
        if m: cur = m.group(1); blocks[cur] = []; continue
        if re.match(r'\w+:', s): cur = None; continue
        if cur and s.startswith('db'): blocks[cur].append(s)
    timegroups = []
    for s in lines:
        m = re.match(r'db (\w+),\s*(\d+),\s*(\w+),\s*(\d+)$', s)
        if m and not m.group(1).isdigit(): timegroups.append((m.group(1), int(m.group(2)), m.group(3), int(m.group(4))))
    def entries(label):
        out, prev = [], -1
        for s in blocks[label]:
            m = re.match(r'db\s+(\d+) percent( \+ 1)?,\s*(.+)$', s)
            t = int(m.group(1)) * 255 // 100 + (1 if m.group(2) else 0)
            rest = [x.strip() for x in m.group(3).split(',')]
            if rest[0].startswith('time_group'):
                d, dl, n, nl = timegroups[int(rest[0].split()[1])]
                out.append((t - prev, dl, d, n))
            else:
                out.append((t - prev, int(rest[1]), rest[0], rest[0]))
            prev = t
        return out
    return {re.sub('_', '', g).lower(): {'old': entries(g + '_Old'), 'good': entries(g + '_Good'), 'super': entries(g + '_Super')} for g in order}

def parse_treemons(maps_text, sets_text, version):
    """({MAP: set name} for Headbutt trees, {MAP} for Rock Smash rocks, {set name: [(pct, SPECIES, level)]})."""
    trees, rocks, cur = {}, set(), None
    for s in asm_lines(maps_text, version):
        if s.startswith('TreeMonMaps'): cur = trees; continue
        if s.startswith('RockMonMaps'): cur = rocks; continue
        m = re.match(r'treemon_map\s+(\w+),\s*TREEMON_SET_(\w+)', s)
        if m:
            if cur is trees: trees[m.group(1)] = m.group(2)
            elif cur is rocks: rocks.add(m.group(1))
    sets, cur = {}, None
    for s in asm_lines(sets_text, version):
        m = re.match(r'TreeMonSet_(\w+):', s)
        if m: cur = gsc_const(m.group(1)); sets[cur] = []; continue
        m = re.match(r'db\s+(\d+),\s*(\w+),\s*(\d+)', s)
        if m and cur: sets[cur].append((int(m.group(1)), m.group(2), int(m.group(3))))
    return trees, rocks, sets

def lv_range(lv, version):
    if isinstance(lv, dict) and version.upper() in lv: lv = lv[version.upper()]
    if isinstance(lv, dict):
        lo, hi = lv['min'], lv['max']
        lo = lo[version.upper()] if isinstance(lo, dict) else lo
        hi = hi[version.upper()] if isinstance(hi, dict) else hi
        return lo, hi
    return lv, lv

def hgss_species(sp, version):
    if isinstance(sp, dict):
        sp = sp.get(version.upper()) or sp['gold' if version == 'heartgold' else 'silver']
    return sp[8:]                                            # strip SPECIES_

def extra_species(sources, weights, src):
    """Johto radio (Hoenn/Sinnoh Sound), swarm and Headbutt species at a location: {kind: {SPECIES: [minLv, maxLv]}}."""
    out = collections.defaultdict(dict)
    def add(kinds, sp, lo, hi):
        for k in kinds:
            r = out[k].setdefault(sp, [lo, hi]); r[0] = min(r[0], lo); r[1] = max(r[1], hi)
    for v in GSC_VERSIONS:
        if not weights.get(v): continue
        d = sources.gsc(v)
        for mp in src.get('gsc') or []:
            for lv, sp in d['swarm_land'].get(mp, []): add(['land'], sp, lv, lv)
            for lv, sp in d['swarm_surf'].get(mp, []): add(['surf'], sp, lv, lv)
            for p, sp, lv in d['treesets'].get(d['trees'].get(mp, 'NONE'), []): add(['land'], sp, lv, lv)
    for v in HGSS_VERSIONS:
        if not weights.get(v): continue
        for mp in src.get('hgss') or []:
            e = sources.hgss.get(mp)
            if e:
                land = e['land']['mons']
                lv = lambda idx: (min(lv_range(land[i]['level'], v)[0] for i in idx), max(lv_range(land[i]['level'], v)[1] for i in idx))
                if land:
                    for radio in ('hoenn', 'sinnoh'):
                        for j, sp in enumerate(e.get(radio) or []):
                            add(['land'], hgss_species(sp, v), *lv((2, 3) if j == 0 else (4, 5)))
                    if e.get('landSwarm'): add(['land'], hgss_species(e['landSwarm'], v), *lv((0, 1)))
                surf = e['surf']['mons']
                if surf and e.get('surfSwarm'):
                    add(['surf'], hgss_species(e['surfSwarm'], v), *lv_range(surf[0]['level'], v))
                for rod in ('good', 'super'):
                    mons = e['fishing'][rod + '_rod']['mons']
                    if mons and e.get('fishSwarm'):
                        add([rod], hgss_species(e['fishSwarm'], v), min(lv_range(m['level'], v)[0] for m in mons), max(lv_range(m['level'], v)[1] for m in mons))
            hb = sources.headbutt.get(mp)
            if hb:
                for m in hb['CommonMons'] + hb['RareMons']:
                    add(['land'], hgss_species(m['species'], v), m['minLevel'], m['maxLevel'])
    return out

def norm(name):
    name = name.replace('♀', 'F').replace('♂', 'M')
    return re.sub(r'[^A-Z0-9]', '', name.upper())

# ---------------------------------------------------------------- sources
def fetch(repo, sha, path):
    """repo is a pret project name, or "owner/name" for any other GitHub repo."""
    local = os.path.join(CACHE, repo, sha, path)
    if not os.path.exists(local):
        os.makedirs(os.path.dirname(local), exist_ok=True)
        url = f'https://raw.githubusercontent.com/{repo if "/" in repo else "pret/" + repo}/{sha}/{path}'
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
        for repo in ('pokeruby', 'pokeemerald'):
            if repo not in cfg['sources']: continue
            for e in json.loads(fetch(repo, cfg['sources'][repo], 'src/data/wild_encounters.json'))['wild_encounter_groups'][0]['encounters']:
                ver = 'emerald' if repo == 'pokeemerald' else 'ruby' if e['base_label'].endswith('Ruby') else 'sapphire'
                self.gen3[(e['map'], ver)].append(e)
        self._oras = {}
        self._gsc = {}
        if 'pokeheartgold' in cfg['sources']:
            sha = cfg['sources']['pokeheartgold']
            self.hgss = {e['map']: e for e in json.loads(fetch('pokeheartgold', sha, 'files/fielddata/encountdata/gs_enc_data.json'))['encounters']}
            self.safari = {e['area']: e for e in json.loads(fetch('pokeheartgold', sha, 'files/arc/safari_enc.json'))['encounters']}
            hb = json.loads(fetch('pokeheartgold', sha, 'files/arc/headbutt.json'))
            self.headbutt = {e['Map']: e for e in next(iter(hb.values()))}

    def gsc(self, version):
        """Parsed Gold/Silver/Crystal data for one version."""
        if version not in self._gsc:
            repo = 'pokecrystal' if version == 'crystal' else 'pokegold'
            sha = self.cfg['sources'][repo]
            f = lambda path: fetch(repo, sha, path)
            d = {'land': {}, 'surf': {}}
            for area in ('johto', 'kanto'):
                d['land'].update(parse_gsc_wild(f(f'data/wild/{area}_grass.asm'), version))
                d['surf'].update(parse_gsc_wild(f(f'data/wild/{area}_water.asm'), version))
            d['swarm_land'] = parse_gsc_wild(f('data/wild/swarm_grass.asm'), version)
            d['swarm_surf'] = parse_gsc_wild(f('data/wild/swarm_water.asm'), version)
            d['fish'] = parse_gsc_fish(f('data/wild/fish.asm'), version)
            d['fishgroup'] = {}
            for s in asm_lines(f('data/maps/maps.asm'), version):
                m = re.match(r'map (\w+),.*,\s*FISHGROUP_(\w+)$', s)
                if m: d['fishgroup'][gsc_const(m.group(1))] = re.sub('_', '', m.group(2)).lower()
            d['trees'], d['rocks'], d['treesets'] = parse_treemons(f('data/wild/treemon_maps.asm'), f('data/wild/treemons.asm'), version)
            self._gsc[version] = d
        return self._gsc[version]

    def gsc_table(self, version, mp, kind):
        d = self.gsc(version)
        if kind == 'land':
            slots = d['land'].get(mp)
            if not slots: return None
            n = len(GSC_GRASS)
            return [(GSC_GRASS[i % n] / 3, lv, lv, sp) for i, (lv, sp) in enumerate(slots)]
        if kind == 'surf':
            slots = d['surf'].get(mp)
            return [(GSC_WATER[i], lv, lv, sp) for i, (lv, sp) in enumerate(slots)] if slots else None
        if kind in ('old', 'good', 'super'):
            g = d['fishgroup'].get(mp)
            if not g or g == 'none': return None
            ents = d['fish'][g][kind]; tot = sum(e[0] for e in ents)
            rows = []
            for c, lv, day, nite in ents:
                w = 100 * c / tot
                if day == nite: rows.append((w, lv, lv, day))
                else: rows += [(w * 2 / 3, lv, lv, day), (w / 3, lv, lv, nite)]   # morning and day vs night
            return rows
        if kind == 'rock':
            if mp not in d['rocks']: return None
            return [(p, lv, lv, sp) for p, sp, lv in d['treesets']['ROCK']]
        return None

    def hgss_table(self, version, mp, kind):
        e = self.hgss.get(mp)
        if not e: return None
        if kind == 'land':
            mons = e['land']['mons']
            if not mons: return None
            rates = GEN4_RATES['land']
            return [(rates[i] / 3, *lv_range(m['level'], version), hgss_species(m['species'][t], version)) for i, m in enumerate(mons) for t in TIMES]
        key = {'surf': ('surf',), 'rock': ('rock_smash',), 'old': ('fishing', 'old_rod'), 'good': ('fishing', 'good_rod'), 'super': ('fishing', 'super_rod')}[kind]
        t = e
        for k in key: t = t[k]
        mons = t['mons']
        if not mons: return None
        rates = GEN4_RATES[kind]; rows = []
        for i, m in enumerate(mons):
            lo, hi = lv_range(m['level'], version)
            sp = hgss_species(m['species'], version)
            if HGSS_NIGHT_FISH_SLOT.get(kind) == i and e.get('nightFish'):
                rows += [(rates[i] * 2 / 3, lo, hi, sp), (rates[i] / 3, lo, hi, hgss_species(e['nightFish'], version))]
            else: rows.append((rates[i], lo, hi, sp))
        return rows

    def safari_table(self, version, area, kind):
        key = {'land': 'land', 'surf': 'surf', 'old': 'oldrod', 'good': 'goodrod', 'super': 'superrod'}.get(kind)
        e = self.safari[area].get(key) if key else None
        if not e: return None
        rows = []
        for t in TIMES:
            mons = e['mons'][t]
            rows += [(100 / len(mons) / 3, *lv_range(m['level'], version), hgss_species(m['species'], version)) for m in mons]
        return rows

    def oras_table(self, version, name, kind):
        """One Omega Ruby/Alpha Sapphire area. Where it has both short and long grass, the two tables are averaged."""
        if name not in self._oras:
            text = fetch(ORAS_REPO, self.cfg['sources'][ORAS_REPO], f'Main-Series/javascript/ORAS/{name}.js')
            self._oras[name] = json.loads(text[text.index('{'):text.rindex('}') + 1])['encounters']
        e = self._oras[name]
        if kind in ('old', 'good', 'super'): tables = [(e.get('fishing') or {}).get(kind)]
        else: tables = [e.get(k) for k in ORAS_KINDS[kind]]
        tables = [t for t in tables if t]
        rows = []
        for t in tables:
            for slot in t:
                for o in slot['options']:
                    if ORAS_VERSIONS[version] not in o['games'] or o['conditions']: continue
                    lv = [int(x) for x in re.findall(r'\d+', o['level'])]
                    rows.append((slot['rate'] / len(tables), min(lv), max(lv), o['name']))
        return rows or None

    def gen1_map(self, label, version):
        key = (label, version)
        if key not in self.gen1_maps:
            repo = 'pokeyellow' if version == 'yellow' else 'pokered'
            self.gen1_maps[key] = parse_gen1_map(fetch(repo, self.cfg['sources'][repo], f'data/wild/maps/{label}.asm'), version)
        return self.gen1_maps[key]

    def table(self, version, src, kind):
        """One version's table for one location as [(weight, minLv, maxLv, SPECIES)], weights summing to 100, or None."""
        if version in GSC_VERSIONS or version in HGSS_VERSIONS:
            if version in HGSS_VERSIONS and src.get('safari'):
                return self.safari_table(version, src['safari'], kind)
            maps = src.get('gsc' if version in GSC_VERSIONS else 'hgss') or []
            get = self.gsc_table if version in GSC_VERSIONS else self.hgss_table
            per_map = [r for r in (get(version, mp, kind) for mp in maps) if r]
            if not per_map: return None
            return [(w / len(per_map), a, b, sp) for rows in per_map for (w, a, b, sp) in rows]
        if version in ORAS_VERSIONS:
            per_map = [r for r in (self.oras_table(version, name, kind) for name in src.get('oras') or []) if r]
            return [(w / len(per_map), a, b, sp) for rows in per_map for (w, a, b, sp) in rows] if per_map else None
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
        maps = src.get({'emerald': 'em', 'ruby': 'rs', 'sapphire': 'rs'}.get(version, 'frlg')) or []
        per_map = []
        for mp in maps:
            for e in self.gen3.get((mp, version), [])[:1]:   # first entry = the map's default table
                key = {'land': 'land_mons', 'surf': 'water_mons', 'dive': 'water_mons', 'rock': 'rock_smash_mons'}.get(kind, 'fishing_mons')
                if key not in e: continue
                mons = e[key]['mons']
                idx = GEN3_FISH_SLOTS[kind] if key == 'fishing_mons' else range(len(mons))
                rates = GEN3_RATES['surf' if kind == 'dive' else kind]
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
    allp = json.loads(text[start:end + 2])
    for p in allp:
        if p.get('formName') in (None, ''):
            names.setdefault(norm(p['name']), p['dexId'])
    for p in allp:                       # species that exist only as forms (Unown)
        names.setdefault(norm(p['name']), p['dexId'])
    return names

UNOWN = 201
UNOWN_LETTERS = [chr(c) for c in range(ord('A'), ord('Z') + 1)]   # the 26 letters of Gold/Silver/Crystal; split evenly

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

def build(cfg, dex=None, sources=None, planned=False):
    dex = dex or load_dex()
    sources = sources or Sources(cfg)
    rows = []
    placed = set()
    skipped = {l for l, loc in cfg['locations'].items() if cfg['regions'][loc['region']].get('planned') and not planned}
    for loc_id, loc in cfg['locations'].items():
        if loc_id in skipped: continue               # a region still being planned stays out of encounters.js
        weights = cfg['regions'][loc['region']]['weights']
        extras = extra_species(sources, weights, loc['sources']) if loc.get('extras') else {}
        homes = {norm(sp) for sp, spots in cfg['extraHomes'].items() if loc_id in spots}   # v0.57 — only the listed species keep a home here
        extras = {kind: {sp: r for sp, r in found.items() if norm(sp) in homes} for kind, found in extras.items()}
        placed.update((sp2, loc_id) for sp2 in homes if any(norm(sp) == sp2 for found in extras.values() for sp in found))
        for t in loc['tables']:
            canon = canonical(sources, weights, t.get('sources') or loc['sources'], t['kind'], dex)
            total = sum(r[0] for r in canon.values())
            for sp, (lo, hi) in sorted(extras.get(t['kind'], {}).items() if not t.get('noExtras') else []):
                d = dex[norm(sp)]
                if d not in canon: canon[d] = [total * EXTRA_SHARE, lo, hi]
            for d, (w, lo, hi) in canon.items():
                forms = [(f, w / len(UNOWN_LETTERS)) for f in UNOWN_LETTERS] if d == UNOWN else [(None, w)]
                for form, fw in forms:
                    rows.append({'locationId': loc_id, 'dexId': d, 'minLevel': lo, 'maxLevel': hi, 'encounterRate': clean(fw),
                                 'encounterMethod': t['method'], 'requiresItem': t['requiresItem'], 'formName': form})
    # v0.57 — a home must be a place the games really have that species by radio, swarm or Headbutt (Jack's rule).
    unreal = {(norm(sp), l) for sp, spots in cfg['extraHomes'].items() for l in spots} - placed
    if unreal: raise SystemExit(f'extraHomes lists places the games never have these species: {sorted(unreal)}')
    for a in cfg['added']:
        if a['locationId'] not in skipped: rows.append(dict(a))
    for mt in cfg['manualTables']:
        for r in mt['rows']:
            rows.append({'locationId': mt['locationId'], 'dexId': r['dexId'], 'minLevel': r['minLevel'], 'maxLevel': r['maxLevel'],
                         'encounterRate': r['encounterRate'], 'encounterMethod': mt['method'], 'requiresItem': mt['requiresItem'],
                         'formName': r.get('formName')})
    rows.sort(key=lambda r: (r['dexId'], r['locationId']))
    return rows

KEYS = ['locationId', 'dexId', 'minLevel', 'maxLevel', 'encounterRate', 'encounterMethod', 'requiresItem', 'formName']

def pack(r):                                           # one short list per row, empty ends left off (v0.60)
    v = [r[k] for k in KEYS]
    while v[-1] is None: v.pop()
    return json.dumps(v, ensure_ascii=False, separators=(',', ':'))

def render(rows):
    return ('// PokeProf — Encounters Database\n'
            '// Generated by tools/encounter_builder.py — edit tools/encounter_config.json and re-run; do not edit by hand\n'
            f'// Generated: {datetime.date.today().isoformat()}\n'
            f'// Entries: {len(rows)}\n\n'
            '// [place, dex number, min level, max level, rate, method, item needed, form], empty ends left off.\n'
            'const ENCOUNTER_ROWS = [\n' + ',\n'.join(pack(r) for r in rows) + '\n];\n'
            'const ENCOUNTERS = ENCOUNTER_ROWS.map(r => ({ locationId: r[0], dexId: r[1], minLevel: r[2], maxLevel: r[3],\n'
            '  encounterRate: r[4], encounterMethod: r[5], requiresItem: r[6] || null, formName: r[7] || null }));\n\n'
            'function getEncountersForLocation(locationId) {\n'
            '  return ENCOUNTERS.filter(e => e.locationId === locationId);\n'
            '}\n')

if __name__ == '__main__':
    cfg = json.load(open(CONFIG, encoding='utf-8'))
    text = render(build(cfg))
    if '--planned' in sys.argv:
        out = sys.argv[sys.argv.index('--planned') + 1]
        open(out, 'w', encoding='utf-8').write(render(build(cfg, planned=True)))
        print('wrote', out)
    elif '--check' in sys.argv:
        cur = open(OUT, encoding='utf-8').read()
        strip = lambda s: re.sub(r'// Generated: .*\n', '', s)
        print('encounters.js is up to date' if strip(cur) == strip(text) else 'encounters.js differs from a fresh build')
    else:
        open(OUT, 'w', encoding='utf-8').write(text)
        print('wrote', OUT)
