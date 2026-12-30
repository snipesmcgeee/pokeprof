#!/usr/bin/env python3
"""PokeProf gym builder (v0.58) — makes a region's gym, League and challenge teams from tools/gym_config.json.
See DESIGN.md "New Region Playbook" and "Gym Building Guide".

  python3 tools/gym_builder.py REGION            # draft: print the teams and every rule problem; writes nothing
  python3 tools/gym_builder.py REGION --write    # put the region's teams in trainers.js (replaces that region's own rows)
  python3 tools/gym_builder.py REGION --check    # trainers.js holds exactly what the config makes

You choose the species; levels, team sizes, move count, move power and move choice follow the settled rules:
one level template for every gym, about half the moves of the Pokemon's own type, every move within the
species' own cap. Problems it reports: a Pokemon below its evolution level or past it, a species whose family
isn't wild in the region, a species that isn't the gym's type, an incomplete or illegal move.
The badges, trophies, pictures and portraits still have to be added by hand (tools/region_check.cjs lists them).
"""
import collections, json, os, re, sys
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# Level template: one list per tier, first slot to last. Every gym in the game uses it (Red/Blue's gym order).
LEVELS = {1: [12, 14], 2: [18, 21], 3: [21, 18, 24], 4: [29, 24, 29], 5: [37, 39, 37, 43], 6: [38, 37, 38, 43],
          7: [42, 40, 42, 47], 8: [45, 42, 43, 45, 50], 10: [75] * 6}
# Which config slots fill a team of that size, first slot to last
SLOTS = {2: ['first', 'ace'], 3: ['first', 'tier3', 'ace'], 4: ['first', 'tier3', 'tier5', 'ace'],
         5: ['first', 'tier3', 'tier5', 'tier8', 'ace'], 6: ['first', 'tier3', 'tier5', 'tier8', 'tier10', 'ace']}
TYPES = ['Normal', 'Fire', 'Water', 'Electric', 'Grass', 'Ice', 'Fighting', 'Poison', 'Ground', 'Flying', 'Psychic', 'Bug', 'Rock', 'Ghost', 'Dragon', 'Dark', 'Steel', 'Fairy']

def load(name, const):
    s = open(os.path.join(ROOT, name), encoding='utf-8').read()
    i = s.index('=', s.index('const ' + const)) + 1; i += len(s[i:]) - len(s[i:].lstrip())
    v, n = json.JSONDecoder().raw_decode(s[i:]); return s, v, i, i + n

def stages(text):
    out = [w.partition('@')[::2] for w in text.split()]
    def pick(tier, level):
        got = out[0][0]
        for name, at in out[1:]:
            if (tier >= int(at[1:])) if at[0] == 't' else (level >= int(at)): got = name
        return got.replace('_', ' ')
    return pick

def build(region, cfg, dex):
    """The region's trainers.js rows, in order, plus what each gym's team is per tier."""
    P = {}
    for d in dex:
        if not d.get('formName') or d['name'] not in P: P[d['name']] = d
    used, cats, rows, teams = collections.Counter(), collections.Counter(), [], []
    def moves(name, powers, own, lead):
        # `own` = how many of the moves are the Pokemon's own type; the first is the trainer's type if it can be
        p = P[name]; ty = [t for t in (p['type1'], p.get('type2')) if t]
        atk = {'Physical': p['baseAtk'], 'Special': p['baseSpatk']}; best = max(atk.values())
        pool = [(t, c, min(120, p.get(t.lower() + c) or 0)) for t in TYPES for c in ('Physical', 'Special')]
        pool = [m for m in pool if m[2] >= 40]; got = []
        for k, want in enumerate(powers):
            def score(m):
                return (min(m[2], want) * (0.45 + 0.55 * atk[m[1]] / best)
                        * (1 - 0.06 * min(used[(name, m[0])], 3) if m[0] not in ty else 1)
                        * (1.0 if cats[m[1]] <= sum(cats.values()) / 2 else 0.93))
            stab = [m for m in pool if m[0] in ty and m[:2] not in [g[:2] for g in got]]
            cover = [m for m in pool if m[0] not in ty and m[0] not in [g[0] for g in got]]
            fresh = [m for m in stab if m[0] not in [g[0] for g in got]] or stab
            if k == 0: c = [m for m in stab if m[0] == lead] or stab or cover
            elif k < own: c = [m for m in fresh if m[2] >= want * .6] or cover or stab
            else: c = cover or stab
            if not c: break
            b = max(c, key=score); got.append((b[0], b[1], min(b[2], want))); used[(name, b[0])] += 1; cats[b[1]] += 1
        return got
    def row(tid, name, place, badge, tier, slot, sp, level, mv, leg=None, champ=False):
        r = dict(trainerId=tid, trainerName=name, locationId=place, tier=tier, isGauntlet=leg is not None, gauntletOrder=leg,
                 badgeItemId=badge, slotIndex=slot, dexId=P[sp]['dexId'], level=level)
        for i, (t, c, pw) in enumerate(mv, 1): r[f'move{i}Power'] = pw; r[f'move{i}Type'] = t; r[f'move{i}Category'] = c
        if champ: r['requiresChampion'] = True
        rows.append(r)
    for g in cfg['gyms']:
        pick = {k: stages(g[k]) for k in ('first', 'tier3', 'tier5', 'tier8', 'ace', 'tier10')}
        for tier, levels in LEVELS.items():
            team = []
            for s, (slot, lv) in enumerate(zip(SLOTS[len(levels)], levels), 1):
                sp = pick[slot](tier, lv); team.append(sp); two = 2 if P[sp].get('type2') else 1
                pw, own = {1: ([60, 50], two), 2: ([60, 50], two), 3: ([60, 50], two), 4: ([75, 65], two), 5: ([75, 65], two),
                           6: ([90, 75] if s < 3 else [90, 90, 75], 1 if s < 3 else 2), 7: ([110, 110, 85], 2),
                           8: ([120, 120, 95] if s < 4 else [120, 120, 95, 95], 2), 10: ([120, 95, 95, 95], 1 + s % 2)}[tier]
                row(g['id'], g['name'], g['place'], g['badge'], tier, s, sp, lv, moves(sp, pw, own, g['type']))
            teams.append((g['name'], tier, team))
    real = lambda t: [(x.rsplit(' ', 1)[0], int(x.rsplit(' ', 1)[1])) for x in t.split(', ')]
    lg = cfg.get('league')
    if lg:
        for o, leg in enumerate(lg['legs'], 1):
            for s, (sp, lv) in enumerate(real(leg['tier9']), 1):
                row(lg['id'], leg['name'], lg['place'], lg['trophy'], 9, s, sp, lv, moves(sp, [100, 90, 80], 2 if P[sp].get('type2') else 1, leg['type']), o)
            for s, sp in enumerate(leg['tier10'].split(', '), 1):
                row(lg['id'], leg['name'], lg['place'], lg['trophy'], 10, s, sp, 85 if o == len(lg['legs']) else 80, moves(sp, [120, 95, 95, 95], 1 + s % 2, leg['type']), o)
    ch = cfg.get('challenge')
    if ch:
        for tier, add, pw in ((9, 0, [120, 110, 100, 100]), (10, 12, [120, 110, 95, 95])):
            for s, (sp, lv) in enumerate(real(ch['tier9']), 1):
                row(ch['id'], ch['name'], ch['place'], ch['trophy'], tier, s, sp, min(100, lv + add), moves(sp, pw, 2, ch['type']), None, True)
    return rows, teams, P

def problems(region, cfg, rows, P, dex):
    out = []; N = {}
    for d in dex:
        if not d.get('formName') or d['dexId'] not in N: N[d['dexId']] = d
    evo = load('evotree.js', 'EVO_TREE')[1]; pre, own = {}, {}
    for d in dex:
        if d.get('evolvesIntoId') and d.get('evolveMethod') == 'level' and d.get('evolveLevel') and not d.get('formName'):
            pre.setdefault(d['evolvesIntoId'], d['evolveLevel']); own[d['dexId']] = d['evolveLevel']
    for e in evo:
        if e['evolveMethod'] == 'level' and e.get('evolveLevel'): pre.setdefault(e['toDexId'], e['evolveLevel'])
    here = {l['locationId'] for l in load('locations.js', 'LOCATIONS')[1] if l['region'] == region}
    if here:
        wild = {e['dexId'] for e in load('encounters.js', 'ENCOUNTERS')[1] if e['locationId'] in here}
        native = {N[i]['familyId'] for i in wild if i in N}
    gyms = {g['id']: g for g in cfg['gyms']}; seen = set()
    for r in rows:
        d = N[r['dexId']]; who = f"{r['trainerName']} tier {r['tier']}: {d['name']} Lv {r['level']}"
        if r['level'] < pre.get(r['dexId'], 0): out.append(f"{who} evolves only at Lv {pre[r['dexId']]}")
        if own.get(r['dexId'], 101) <= r['level']: out.append(f"{who} would have evolved at Lv {own[r['dexId']]}" + ('' if r['trainerId'] in gyms else ' (fine if the games do it too)'))
        if here and d['familyId'] not in native and (r['trainerName'], d['name']) not in seen: seen.add((r['trainerName'], d['name'])); out.append(f"{r['trainerName']}: {d['name']}'s family isn't wild in {region}")
        g = gyms.get(r['trainerId'])
        if g and g['type'] not in (d['type1'], d.get('type2')) and (g['name'], d['name']) not in seen: seen.add((g['name'], d['name'])); out.append(f"{g['name']}: {d['name']} isn't {g['type']} (only fine if it is on the leader's real team)")
        m = [(r[f'move{i}Type'], r[f'move{i}Category'], r[f'move{i}Power']) for i in (1, 2, 3, 4) if r.get(f'move{i}Type')]
        if len(m) < 2 or len({x[:2] for x in m}) != len(m) or any(x[2] > min(120, d.get(x[0].lower() + x[1]) or 0) for x in m): out.append(f'{who}: bad moves {m}')
        if r['locationId'] not in here and here: out.append(f"{r['trainerName']}: {r['locationId']} isn't a place in {region}")
    return list(dict.fromkeys(out))

if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    CFG = json.load(open(os.path.join(ROOT, 'tools/gym_config.json'), encoding='utf-8'))
    if len(args) != 1 or args[0] not in CFG: sys.exit(__doc__ + '\nRegions in the config: ' + ', '.join(k for k in CFG if k[0] != '_'))
    region, cfg = args[0], CFG[args[0]]; dex = load('pokedex.js', 'POKEDEX_DATA')[1]
    rows, teams, P = build(region, cfg, dex); s, live, a, b = load('trainers.js', 'TRAINERS_DATA')
    mine = {g['id'] for g in cfg['gyms']} | {cfg[k]['id'] for k in ('league', 'challenge') if cfg.get(k)}
    slim = lambda r: {k: v for k, v in r.items() if v is not None}
    if '--check' in sys.argv:
        same = [slim(r) for r in rows] == [slim(r) for r in live if r['trainerId'] in mine]
        print(f"{region}: trainers.js {'matches the config' if same else 'DIFFERS from the config'} ({len(rows)} rows)"); sys.exit(not same)
    for name, tier, team in teams: print(f'{name:14} tier {tier:<2} {", ".join(team)}')
    print('\nThings to look at:' if (pr := problems(region, cfg, rows, P, dex)) else '\nNo rule problems.'); [print(' -', x) for x in pr]
    if '--write' in sys.argv:
        keys = list(live[0]) if s[a:].startswith('[\n  {\n') else None      # keep the file's own style: every field on its own line, or one row a line
        short = lambda r: {k: v for k, v in {**r, 'formName': r.get('formName')}.items() if v is not None or k in ('formName', 'gauntletOrder')}  # the game tests these two for null
        new = [r for r in live if r['trainerId'] not in mine] + [{**dict.fromkeys(keys), **r} if keys else short(r) for r in rows]
        if keys: body = json.dumps(new, indent=2, ensure_ascii=False)
        else: body = '[\n' + ',\n'.join('  ' + json.dumps(r, ensure_ascii=False) for r in new) + '\n]'
        s = re.sub(r'// Entries: \d+', f'// Entries: {len(new)}', s[:a] + body + s[b:], count=1)
        open(os.path.join(ROOT, 'trainers.js'), 'w', encoding='utf-8').write(s); print(f'trainers.js: {len(rows)} rows for {region}, {len(new)} in all')
