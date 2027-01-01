#!/usr/bin/env python3
"""Travel times, measured: walks the games' own maps and turns steps into encounter cycles.

    python3 tools/travel_times.py --firered PATH [--all]

PATH is a copy of github.com/pret/pokefirered. Prints every Kanto and Sevii place whose locations.js
travelTime differs from the measured value (--all: every place). It never writes a game file.
Rules, exceptions and results: DESIGN.md, "Measured Travel Times". The Hoenn and Johto numbers are in
their own DESIGN.md tables (Johto: v0.53 formula; Bell Tower and Team Rocket HQ measured Dec 29, 2026
from pret/pokecrystal). Victory Road's boulder puzzles are solved here too (victory_road()).
"""
import argparse,json,struct,collections,re,os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
_a=argparse.ArgumentParser(); _a.add_argument('--firered',required=True); _a.add_argument('--all',action='store_true'); ARGS=_a.parse_args()
R=os.path.join(ARGS.firered,'')
# ------------------------------------------------------------------ the maps and how you move on them
LY={l['id']:l for l in json.load(open(R+'data/layouts/layouts.json'))['layouts'] if 'id' in l}
_h=open(R+'src/data/tilesets/headers.h').read(); _m=open(R+'src/data/tilesets/metatiles.h').read()
AT=dict(re.findall(r'const struct Tileset (\w+) =\s*\{.*?\.metatileAttributes = (\w+)',_h,re.S)); PA=dict(re.findall(r'const u32 (\w+)\[\] = INCBIN_U32\("([^"]+)"\)',_m))
_c={}
def attrs(t):
    if t not in _c:
        b=open(R+PA[AT[t]],'rb').read(); _c[t]=struct.unpack('<%dI'%(len(b)//4),b)
    return _c[t]
SURF={0x10,0x11,0x12,0x13,0x15,0x1A,0x1B,0x50,0x51,0x52,0x53}
JUMP={0x38:(1,0),0x39:(-1,0),0x3A:(0,-1),0x3B:(0,1)}
BLK={0x30:[(1,0)],0x31:[(-1,0)],0x32:[(0,-1)],0x33:[(0,1)],0x34:[(1,0),(0,-1)],0x35:[(-1,0),(0,-1)],0x36:[(1,0),(0,1)],0x37:[(-1,0),(0,1)]}
class Map:
    def __init__(s,f):
        m=json.load(open(f)); l=LY[m['layout']]; s.id=m['id']; s.name=m['name']; s.w,s.h=l['width'],l['height']; s.type=m['map_type']
        d=struct.unpack('<%dH'%(s.w*s.h),open(R+l['blockdata_filepath'],'rb').read()[:2*s.w*s.h])
        p,q=attrs(l['primary_tileset']),attrs(l['secondary_tileset'])
        a=[(p[x&1023] if (x&1023)<640 else (q[(x&1023)-640] if (x&1023)-640<len(q) else 0)) for x in d]
        s.b=[x&0x1FF for x in a]; s.enc=[(x>>24)&7 for x in a]; s.c=[(x>>10)&3 for x in d]; s.e=[x>>12 for x in d]
        s.warps=m['warp_events']; s.wa=collections.defaultdict(list)
        for i,w in enumerate(s.warps): s.wa[w['x'],w['y']].append((w['dest_map'],w['dest_warp_id']))
        s.con=m['connections'] or []
MAPS={}
for n in os.listdir(R+'data/maps'):
    f=f'{R}data/maps/{n}/map.json'
    if os.path.exists(f):
        try: q=Map(f); MAPS[q.id]=q
        except KeyError as e: pass
EXTRA=collections.defaultdict(list)
NOSURF=set(); NOWARP=set()
OPEN=set()      # (map,x,y) forced open (story doors)
def tile(m,x,y): return MAPS[m],y*MAPS[m].w+x
def cross(m,x,y,dx,dy):
    """cell one step off, following map edges"""
    M=MAPS[m]
    if 0<=x<M.w and 0<=y<M.h: return (m,x,y)
    for c in M.con:
        d=c['direction']; o=c['offset']; N=MAPS.get(c['map'])
        if not N: continue
        if d=='up' and y<0: a,b=x-o,N.h+y
        elif d=='down' and y>=M.h: a,b=x-o,y-M.h
        elif d=='left' and x<0: a,b=N.w+x,y-o
        elif d=='right' and x>=M.w: a,b=x-M.w,y-o
        else: continue
        if 0<=a<N.w and 0<=b<N.h: return (c['map'],a,b)
    return None
def start(m,x,y):
    M,k=tile(m,x,y); return (m,x,y,M.e[k],M.b[k] in SURF)
def steps(u):
    m,x,y,e,s=u; M=MAPS[m]; k=y*M.w+x; r=[]
    for dm,di in (M.wa.get((x,y),()) if M.b[k]!=0x66 and (m,x,y) not in NOWARP else ()):
        if dm in MAPS and di.isdigit() and int(di)<len(MAPS[dm].warps):
            w=MAPS[dm].warps[int(di)]; r.append(start(dm,w['x'],w['y']))
    for v in EXTRA.get((m,x,y),()): r.append(start(*v))
    for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
        if (dx,dy) in BLK.get(M.b[k],()): continue
        t=cross(m,x+dx,y+dy,dx,dy)
        if not t: continue
        N,j=tile(*t); b=N.b[j]
        if b in JUMP:
            if JUMP[b]==(dx,dy) and not s:
                t2=cross(t[0],t[1]+dx,t[2]+dy,dx,dy)
                if t2:
                    N2,j2=tile(*t2)
                    if N2.c[j2]==0: r.append((*t2,N2.e[j2],False))
            continue
        if (-dx,-dy) in BLK.get(b,()): continue
        if N.c[j] and (t[1],t[2]) not in N.wa and t not in OPEN: continue
        z=N.e[j]
        if b in SURF:
            if s: r.append((*t,z,True))
            elif t[0] not in NOSURF and (e in(0,3) or z==e): r.append((*t,z,True))
            continue
        if s:
            if z==15: r.append((*t,e,True)); continue
            if z in(0,3): r.append((*t,z,False))
            continue
        if z not in(0,15) and e not in(0,15) and z!=e: continue
        r.append((*t,e if z==15 else z,False))
    return r
def arr(f,k):
    s=open(os.path.join(ROOT,f),encoding='utf-8').read(); i=s.index(k); i=s.index('[',i); return json.JSONDecoder().raw_decode(s[i:])[0]
LOCS={l['locationId']:l for l in arr('locations.js','LOCATIONS')}; NB=collections.defaultdict(set)
for c in arr('connections.js','CONNECTIONS_DATA'):
    if not c.get('travelTime'): NB[c['fromLocationId']].add(c['toLocationId']); NB[c['toLocationId']].add(c['fromLocationId'])
WILD={r['locationId'] for r in arr('encounters.js','ENCOUNTERS')}
CFG=json.load(open(os.path.join(ROOT,'tools/encounter_config.json'),encoding='utf-8'))['locations']
MM={i:[m for m in CFG.get(i,{}).get('sources',{}).get('frlg',[])] for i,l in LOCS.items() if l['region']!='Johto'}
P=lambda *a:['MAP_'+x for x in a]
MM.update(pewterCity=P('PEWTER_CITY'),vermillionCity=P('VERMILION_CITY'),route4W=P('ROUTE4'),lavenderTown=P('LAVENDER_TOWN'),saffronCity=P('SAFFRON_CITY','SAFFRON_CITY_CONNECTION') ,route10S=P('ROUTE10'),
 pokemonTower=P('POKEMON_TOWER_1F'),pokemonTower2F=P('POKEMON_TOWER_2F'),rocketHideout=P('ROCKET_HIDEOUT_B1F','ROCKET_HIDEOUT_B2F','ROCKET_HIDEOUT_B3F','ROCKET_HIDEOUT_B4F'),
 indigoPlateau=P('INDIGO_PLATEAU_EXTERIOR'),diglettsCaveN=P('DIGLETTS_CAVE_NORTH_ENTRANCE'),diglettsCaveS=P('DIGLETTS_CAVE_SOUTH_ENTRANCE'),summit=P('MT_EMBER_SUMMIT'),twoIsland=P('TWO_ISLAND'),threeIsland=P('THREE_ISLAND'),
 sixIsland=P('SIX_ISLAND'),sevenIsland=P('SEVEN_ISLAND'),alteringCave=P('SIX_ISLAND_ALTERING_CAVE'),pokemonDaycare=P('ROUTE5_POKEMON_DAY_CARE'),pokemonDaycareSevii=P('FOUR_ISLAND_POKEMON_DAY_CARE'),
 undergroundPath5=P('UNDERGROUND_PATH_NORTH_ENTRANCE','UNDERGROUND_PATH_NORTH_SOUTH_TUNNEL'),undergroundPath6=P('UNDERGROUND_PATH_SOUTH_ENTRANCE','UNDERGROUND_PATH_NORTH_SOUTH_TUNNEL'),
 undergroundPath7=P('UNDERGROUND_PATH_WEST_ENTRANCE','UNDERGROUND_PATH_EAST_WEST_TUNNEL'),undergroundPath8=P('UNDERGROUND_PATH_EAST_ENTRANCE','UNDERGROUND_PATH_EAST_WEST_TUNNEL'))
for n in range(1,12): MM['silphCo'+('' if n==1 else f'{n}F')]=P(f'SILPH_CO_{n}F')
for a,b in(('monean','MONEAN'),('liptoo','LIPTOO'),('weepeth','WEEPTH'),('dilford','DILFORD'),('scufib','SCUFIB'),('rixy','RIXY'),('viapois','VIAPOIS')): MM[a+'Chamber']=P(f'SEVEN_ISLAND_TANOBY_RUINS_{b}_CHAMBER')
NOSURF.update(P('ROUTE16','ROUTE17','ROUTE18'))
MM['rubyPathB4F']=P('MT_EMBER_RUBY_PATH_B4F'); MM['rubyPathB5F']=P('MT_EMBER_RUBY_PATH_B5F')
ALIAS={('ceruleanCave','route24'):'ceruleanCity',('summitPath3F','summit'):'mtEmber',('summit','summitPath3F'):'mtEmber'}
MM['lostCave']=P('FIVE_ISLAND_LOST_CAVE_ENTRANCE')+MM['lostCave']
OWN=collections.defaultdict(list)
miss=[]
for i,ms in MM.items():
    MM[i]=ms=[m for m in ms if m in MAPS or miss.append((i,m))]
    for m in ms: OWN[m].append(i)
def flood(m,w):
    M=MAPS[m]; a=M.warps[w]; u=start(m,a['x'],a['y']); g={u}; q=[u]
    while q:
        for v in steps(q.pop()):
            if v[0]==m and v not in g: g.add(v); q.append(v)
    return {v[1:3] for v in g}
SP={}
def split(m,*r):
    done=set()
    for i,ws in r:
        for w in ws:
            for c in flood(m,w):
                if (m,)+c not in SP: SP[(m,)+c]=i
split('MAP_ROCK_TUNNEL_1F',('rockTunnel',[0]),('rockTunnel1FW',[2]),('rockTunnel1FS',[4])); split('MAP_ROCK_TUNNEL_B1F',('rockTunnelB1FE',[0]),('rockTunnelB1FW',[2]))
split('MAP_ROUTE2',('route2N',[3]),('route2S',[2])); split('MAP_ROUTE4',('route4W',[0]),('route4',[1])); split('MAP_ROUTE10',('route10S',[1]),('route10N',[0]))
split('MAP_ROUTE20',('route20E',[0]),('route20W',[1])); split('MAP_SEAFOAM_ISLANDS_1F',('seafoamIslandsE',[2]),('seafoamIslandsW',[0])); split('MAP_SEAFOAM_ISLANDS_B1F',('seafoamIslandsB1FE',[2]),('seafoamIslandsB1FW',[0,1,5]))
split('MAP_SEAFOAM_ISLANDS_B2F',('seafoamIslandsB2FE',[2]),('seafoamIslandsB2FW',[0,1,3]))
def loc(m,x,y):
    o=OWN.get(m)
    if not o: return None
    if len(o)==1: return o[0]
    if (m,x,y) in SP: return SP[m,x,y]
    M=MAPS[m]
    if 'NORTH_SOUTH' in m: return 'undergroundPath5' if y<M.h/2 else 'undergroundPath6'
    if 'EAST_WEST' in m: return 'undergroundPath7' if x<M.w/2 else 'undergroundPath8'
    if m.endswith('ISLANDS_B3F'): return 'seafoamIslandsB3FW' if x<M.w/2 else 'seafoamIslandsB3FE'
    return o[0]
SEA={'route19','route20E','route20W','route21','waterLabyrinth','greenPath','outcastIsland','resortGorgeous','trainerTower','tanobyRuins'}
memo={}
def through(v):
    if v in memo: return memo[v]
    seen={v}; q=collections.deque([v]); r={}
    while q:
        for w in steps(q.popleft()):
            l=loc(*w[:3])
            if l: r.setdefault(l,set()).add(w)
            elif w not in seen and len(seen)<6000: seen.add(w); q.append(w)
    memo[v]=r; return r
def measure():
    cells={}
    for i,ms in MM.items():
        cells[i]=[start(m,x,y) for m in ms for y in range(MAPS[m].h) for x in range(MAPS[m].w) if (MAPS[m].c[y*MAPS[m].w+x]==0 or (x,y) in MAPS[m].wa) and loc(m,x,y)==i]
    ex=collections.defaultdict(lambda:collections.defaultdict(set)); en=collections.defaultdict(lambda:collections.defaultdict(set))
    for i in cells:
        for u in cells[i]:
            for v in steps(u):
                l=loc(*v[:3])
                if l==i: continue
                if l: ex[i][l].add(u); en[l][i].add(v)
                else:
                    for l2,vs in through(v).items():
                        if l2!=i: ex[i][l2].add(u); en[l2][i]|=vs
    out={}
    for i in cells:
        if not cells[i]: continue
        nb=sorted(n for n in NB[i] if n in MM and MM[n]); land=enc=0
        for u in cells[i]:
            M,k=tile(*u[:3])
            if u[4] or M.c[k]: continue
            land+=1; enc+=M.enc[k]==1
        sh=enc/land if land and i in WILD else 0      # no wild Pokemon there: plain ground, whatever the tiles say
        def bfs(st):
            d={u:(0,None) for u in st}; q=collections.deque(st)
            while q:
                u=q.popleft()
                for v in steps(u):
                    if v not in d and loc(*v[:3]) in (i,None) and len(d)<60000: d[v]=(d[u][0]+1,u); q.append(v)
            return d
        def comp(d,u):
            s=l=0
            while u is not None:
                s+=u[4]; l+=not u[4]; u=d[u][1]
            return l,s
        legs={}; Z=lambda D_,a: D_[i][ALIAS.get((i,a),a)]; E=lambda a: Z(en,a) or Z(ex,a)
        for a in nb:
            S=sorted(E(a),key=lambda u:u[:3])
            if not S: continue
            G=[[u] for u in S[::max(1,len(S)//9)]] if i in SEA else [S]
            D=[bfs(g) for g in G]
            for b in nb:
                if a==b: continue
                xy={u[:3] for u in (Z(ex,b) or Z(en,b))}; c=[]
                for d in D:
                    t=[(d[u][0],u) for u in d if u[:3] in xy]
                    if t: c.append(comp(d,min(t)[1]))
                if c: legs[a,b]=tuple(sum(z[j] for z in c)/len(c) for j in(0,1))
        dead=not legs
        if dead:
            for a in nb:
                if E(a):
                    d=bfs(list(E(a))); legs[a,'far']=comp(d,max((u for u in d if loc(*u[:3])==i),key=lambda u:d[u][0]))
        if not legs: out[i]=dict(raw=None,nb=nb,noex=[n for n in nb if not E(n)]); continue
        l=sum(z[0] for z in legs.values())/len(legs); s=sum(z[1] for z in legs.values())/len(legs); g=l*sh; p=l-g
        want=len(nb)*(len(nb)-1) if not dead else 1
        out[i]=dict(raw=(g/5+s/6+p/20)*(.8 if dead else 1),steps=round(l+s),g=round(g),s=round(s),p=round(p),dead=dead,share=round(sh,2),nb=nb,missing=want-len(legs),noex=[n for n in nb if not E(n)])
    return out
# ------------------------------------------------------------------ Victory Road with its boulders
def fl(f):
    m=json.load(open(f'{R}data/maps/VictoryRoad_{f}/map.json')); M=MAPS['MAP_VICTORY_ROAD_'+f]
    B=[(o['x'],o['y']) for o in m['object_events'] if 'BOULDER' in o['graphics_id']]
    T={(o['x'],o['y']) for o in m['object_events'] if 'BOULDER' not in o['graphics_id'] and 'ITEM' not in o['graphics_id'] and 'WALK' not in o['movement_type']}
    return M,B,T
def solve(f,start_xy,goal,sw=None,bar=(),boulder=None,gone=(),others=None):
    """fewest steps from start to goal; with sw, a boulder must first reach it, which opens the barrier"""
    M,B,T=fl(f); best=None
    B=[b for b in B if b not in gone]
    if others is not None: B=others
    pos=lambda x,y:M.b[y*M.w+x]
    def ok(x,y,e,open_,static):
        if not(0<=x<M.w and 0<=y<M.h) or (x,y) in static: return None
        if M.c[y*M.w+x] and (x,y) not in M.wa: return None
        if (x,y) in bar and not open_: return None
        z=M.e[y*M.w+x]
        if z not in(0,15) and e not in(0,15) and z!=e: return None
        return z if z!=15 else e
    for b in ([boulder] if boulder else B if sw else [None]):
        static=T|{x for x in B if x!=b}; s=(*start_xy,M.e[start_xy[1]*M.w+start_xy[0]],b,sw is None); d={s:0}; q=collections.deque([s])
        while q:
            u=q.popleft(); x,y,e,bb,op=u
            if op and (x,y)==goal:
                if best is None or d[u]<best[0]: best=(d[u],b)
                break
            if (x,y) in M.wa and (x,y)!=start_xy and pos(x,y) in(0x61,0x66): continue
            for dx,dy in((1,0),(-1,0),(0,1),(0,-1)):
                a,c=x+dx,y+dy; z=ok(a,c,e,op,static)
                if z is None: continue
                nb,no=bb,op
                if bb and (a,c)==bb:
                    if op: continue
                    bx,by=a+dx,c+dy; bz=ok(bx,by,M.e[c*M.w+a],op,static)
                    if bz is None or (bx,by) in M.wa: continue
                    nb=(bx,by); no=nb==sw
                v=(a,c,z,nb,no)
                if v not in d: d[v]=d[u]+1; q.append(v)
    return best
def victory_road():
    """(first trip, later trips) in steps per floor. The puzzles stay solved in the games, so the game uses the average."""
    b1={(13,10),(13,11)}; b2={(33,16),(33,17)}; fallen=(33,19); M=MAPS['MAP_VICTORY_ROAD_2F']
    one=solve('1F',(11,20),(3,2),(20,16),{(12,14),(12,15)})[0]
    M.c=list(M.c); keep={(x,y):M.c[y*M.w+x] for x,y in b2}
    for x,y in b2: M.c[y*M.w+x]=1                                     # second barrier shut on the first visit
    two=solve('2F',(1,9),(34,9),(2,19),b1,gone=[fallen])[0]
    for (x,y),k in keep.items(): M.c[y*M.w+x]=k
    three=solve('3F',(34,9),(32,18),(7,7),{(12,12),(12,13)},gone=[(33,18)])[0]+2     # then push the second boulder down the hole
    two+=solve('2F',(34,19),(36,17),(14,19),b2,boulder=fallen)[0]; hop=solve('3F',(39,17),(37,10),others=[])[0]   # then 2F's far side to the exit, 13 steps: its own hidden half (v0.59)
    first=(one,two,three+hop)
    later=(31,49,10)                                                  # shortest walk with every barrier open
    return first,later
# ------------------------------------------------------------------ results
# Set by hand, with the reason. Steps are for the walk you need to get through, floor by floor.
FIXED=dict(
 ceruleanCave=21,ceruleanCave2F=14,ceruleanCaveB1F=20,              # 1F 67 land + 47 Surf to the right ladder, 2F 69, B1F to its far end
 mtMoon=19,mtMoonB1F=7,mtMoonB2F=25,route4=6,                       # 1F 95, B1F 34, B2F 124 right through (v0.59); Route 4 from B1F's far side, a hidden half
 victoryRoad2FE=3,mtMoonB1FE=1,                                     # hidden halves (v0.59): 13 and 6 steps. tools/floor_paths.py --doors shows them
 seafoamIslandsW=4,seafoamIslandsB1FW=6,seafoamIslandsB2FW=4,seafoamIslandsB3FW=3,seafoamIslandsB4F=4,   # 20, 31, 19, 16, 22: ladders, not holes
 seafoamIslandsB3FE=10,seafoamIslandsB2FE=1,seafoamIslandsB1FE=2,seafoamIslandsE=1,                      # 41 + 9 Surf, 5, 10, 7
 route17=8,                                                         # Cycling Road: 160 plain steps, no Surf beside it
 lostCave=11,                                                       # the whole maze, 58 steps
)
KEEP={'pokemonMansion','pokemonMansionB1F','pokemonMansion2F','pokemonMansion3F',   # switch doors: a measured walk is only a rough guess (Jack kept his)
      'icefallCave','icefallCave1F2','icefallCave1F3','icefallCaveB1F'}             # Jack's numbers here set the ice rate
TOWNS={'palletTown','viridianCity','pewterCity','ceruleanCity','vermillionCity','lavenderTown','celadonCity','saffronCity','fuchsiaCity','cinnabarIsland','indigoPlateau',
 'oneIsland','twoIsland','threeIsland','fourIsland','fiveIsland','sixIsland','sevenIsland','pokemonDaycare','pokemonDaycareSevii','sSAnne','gameCorner','fightingDojo'}
PART={'route10S','route4W'}                                         # part of a route: may be 1
def times():
    m=measure(); first,later=victory_road(); vr=dict(zip(('victoryRoad','victoryRoad2F','victoryRoad3F'),(int((a+b)/2/5+.5) for a,b in zip(first,later)))); out={}
    for i in MM:
        t=LOCS[i]['travelTime']; r=m.get(i,{}).get('raw')
        if i in KEEP or i in TOWNS: out[i]=t
        elif i in vr: out[i]=vr[i]
        elif i in FIXED: out[i]=FIXED[i]
        elif r is None: out[i]=t
        else: out[i]=max(2 if i.startswith('route') and i not in PART else 1,int(r+.5))
    return out,m,first,later
if __name__=='__main__':
    out,m,first,later=times()
    print('Victory Road steps: first trip',first,'later trips',later)
    for i,n in out.items():
        t=LOCS[i]['travelTime']
        if n!=t or ARGS.all: print('%-20s %-28s now %3s  measured %3s   steps %s'%(i,LOCS[i]['name'],t,n,m.get(i,{}).get('steps')))
    print(sum(out[i]!=LOCS[i]['travelTime'] for i in out),'of',len(out),'differ')
