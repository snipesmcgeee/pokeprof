#!/usr/bin/env python3
"""
The trainers who stand in each gym before its leader (v0.60): reads them from the games and writes the GYM_TRAINERS
list in trainers.js. Only who they are; their teams are worked out in the game (DESIGN.md "Gym Trainers").

  python3 tools/gym_trainers.py PRET_DIR            # prints every gym's trainers, * = picked
  python3 tools/gym_trainers.py PRET_DIR --write    # also writes trainers.js

PRET_DIR holds clones of pret/pokefirered (ce6406d8), pret/pokeemerald (d2e25d26) and pret/pokeheartgold (8b64f1e2).
Picking, when a gym has more than 4: highest level first, on a tie a class that isn't in yet, then the game's order.
They stay in the game's order. Each needs a picture in pokeprof-assets: trainers/gym/{kanto|hoenn|johto}-{class}.png
"""
import glob, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
MAX = 4
GBA = {'kanto': ('pokefirered', {'PewterCity': 'brock', 'CeruleanCity': 'misty', 'VermilionCity': 'ltSurge', 'CeladonCity': 'erika', 'FuchsiaCity': 'koga', 'SaffronCity': 'sabrina', 'CinnabarIsland': 'blaine', 'ViridianCity': 'giovanni'}),
       'hoenn': ('pokeemerald', {'RustboroCity': 'roxanne', 'DewfordTown': 'brawly', 'MauvilleCity': 'wattson', 'LavaridgeTown': 'flannery', 'PetalburgCity': 'norman', 'FortreeCity': 'winona', 'MossdeepCity': 'tateAndLiza', 'SootopolisCity': 'juan'})}
HG = {'T22': 'falkner', 'T23': 'bugsy', 'T25': 'whitney', 'T27': 'morty', 'T24': 'chuck', 'T26': 'jasmine', 'T28': 'pryce', 'T30': 'clair'}
SHOWN = {'pokefan': 'Pokéfan'}

def title(c): return SHOWN.get(c.lower(), c.replace('_', ' ').title())

def gba(pret, region):
    game, gyms = GBA[region]; root = os.path.join(pret, game); read = lambda f: open(f, encoding='utf-8').read()
    T, P = read(f'{root}/src/data/trainers.h'), read(f'{root}/src/data/trainer_parties.h'); out = {g: [] for g in gyms.values()}
    for d in sorted(glob.glob(f'{root}/data/maps/*_Gym*')):
        gym = gyms.get(os.path.basename(d).split('_')[0])
        if not gym or not os.path.exists(d + '/scripts.inc'): continue
        for i in dict.fromkeys(re.findall(r'trainerbattle\w*\s+(?:TRAINER_BATTLE_\w+,\s*)?(TRAINER_\w+)', read(d + '/scripts.inc'))):
            m = re.search(r'\[' + i + r'\]\s*=\s*\{(.*?)\n    \}', T, re.S)
            if not m: continue
            b = m.group(1); cls = re.search(r'trainerClass = TRAINER_CLASS_(\w+)', b).group(1)
            if cls == 'LEADER': continue
            pic = re.search(r'trainerPic = TRAINER_PIC_(\w+)', b).group(1); party = re.search(r'(sParty_\w+)', b).group(1)
            team = re.search(party + r'\[\]\s*=\s*\{(.*?)\n\};', P, re.S).group(1)
            out[gym].append((title(re.sub(r'_[MF]$', '', cls)), re.search(r'trainerName = _\("(.*?)"\)', b).group(1).title(), f"{region}-{pic.lower().replace('_', '-')}", [int(x) for x in re.findall(r'\.lvl = (\d+)', team)]))
    return out

def johto(pret):
    root = os.path.join(pret, 'pokeheartgold/files'); L = json.load(open(root + '/poketool/trainer/trainers.json', encoding='utf-8')); L = L if isinstance(L, list) else next(v for v in L.values() if isinstance(v, list))
    party = {}
    for t in L: party.setdefault((t['class'].replace('TRAINERCLASS_', ''), re.sub(r'\{.*?\}', '', t['name'])), [p['level'] for p in t['party']])
    out = {g: [] for g in HG.values()}
    for f in sorted(glob.glob(root + '/fielddata/eventdata/zone_event/*GYM*')):
        gym = HG.get(os.path.basename(f).split('_')[-1][:3])
        if not gym: continue
        for i in dict.fromkeys(re.findall(r'std_trainer\w*\(?\s*TRAINER_(\w+)', open(f, encoding='utf-8').read())):
            hits = [(c, n, lv) for (c, n), lv in party.items() if i == c + '_' + re.sub(r'\W+', '_', n.replace('&', 'and')).upper()]
            assert hits, i
            c, n, lv = hits[0]; c = c.replace('_GS', ''); pic = c.lower().replace('_', '-')
            out[gym].append((title(re.sub(r'_[MF]$', '', c)), n, 'johto-' + pic, lv))
    return out

def pick(rows):
    left, got = list(rows), []
    while left and len(got) < MAX:
        top = max(max(r[3]) for r in left); tied = [r for r in left if max(r[3]) == top]; seen = {r[2] for r in got}
        r = next((x for x in tied if x[2] not in seen), tied[0]); got.append(r); left.remove(r)
    return [r for r in rows if r in got]

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    if len(args) != 1: sys.exit(__doc__)
    every = {**gba(args[0], 'kanto'), **johto(args[0]), **gba(args[0], 'hoenn')}; chosen = {g: pick(r) for g, r in every.items()}
    for g, rows in every.items(): print(f'{g:12}', ' · '.join(('*' if r in chosen[g] else '') + f'{r[0]} {r[1]} {r[3]}' for r in rows) or 'none')
    if '--write' in sys.argv:
        body = ',\n'.join('  ' + json.dumps(g) + ': ' + json.dumps([list(r[:3]) for r in rows], ensure_ascii=False) for g, rows in chosen.items())
        block = '// The trainers before each gym leader, in order: [class, name, picture]. Made by tools/gym_trainers.py.\nconst GYM_TRAINERS = {\n' + body + '\n};\n'
        p = os.path.join(ROOT, 'trainers.js'); s = open(p, encoding='utf-8').read(); s = re.sub(r'// The trainers before each gym leader.*?\n\};\n\n', '', s, flags=re.S)
        at = s.index('// Returns the roster (array'); open(p, 'w', encoding='utf-8').write(s[:at] + block + '\n' + s[at:]); print('trainers.js written')
