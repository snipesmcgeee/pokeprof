#!/usr/bin/env python3
"""Dungeon paths, traced: the way the games make you walk, floor by floor, next to the way our aides go.

    python3 tools/floor_paths.py crystal PATH [NAME]        pret/pokecrystal    Johto
    python3 tools/floor_paths.py firered PATH [NAME]        pret/pokefirered    Kanto, Sevii Islands
    python3 tools/floor_paths.py emerald PATH [NAME]        pret/pokeemerald    Hoenn
    python3 tools/floor_paths.py GAME PATH --doors MAP      every door of one map to its other doors; for timing one half
    python3 tools/floor_paths.py heartgold PATH --doors D41R0101    pret/pokeheartgold has map codes, not names, so doors only

PATH is a copy of that repo. NAME keeps only trips whose place names hold it ("Ice Path"). It never writes a file.
From every outside door to every floor, and out the other side: each floor crossed with its land and water (w) steps and the
encounters those make (5 steps a cave encounter, 6 a Surf one; for --doors outdoors, work out the grass share by hand).
"DIFFERENT" = our links inside the dungeon pass other floors: a missing hidden half, a shortcut link, or a one-way link.
"GOES AROUND" = the floors are right, but aides with every item walk another way: check that the games allow it. How to use it: DESIGN.md, New Region Playbook, "Dungeon paths".

What it can't know, so look by hand: switch doors (Pokemon Mansion), boulder puzzles that open a barrier (Kanto Victory Road is
in travel_times.py), cracked floors you ride through (Sky Pillar), teleport pads, story doors, and which HM a step needs.
--items also says which doors close without Surf, and without Rock Climb (HeartGold).
"""
import sys,os,re,json,struct,glob,collections,heapq
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ARG=[a for a in sys.argv[1:] if not a.startswith('--')]; ITEMS='--items' in sys.argv; DOORS='--doors' in sys.argv
if len(ARG)<2 or ARG[0] not in('crystal','heartgold','firered','emerald') or ARG[0]=='heartgold' and not DOORS: sys.exit(__doc__)
WHICH,REPO,ONLY=ARG[0],ARG[1],' '.join(ARG[2:]).lower()
rd=lambda p:open(os.path.join(REPO,p),encoding='utf-8',errors='replace').read()
rb=lambda p:open(os.path.join(REPO,p),'rb').read()
E,W,N,S=(1,0),(-1,0),(0,-1),(0,1); DIRS=(E,W,N,S); AVOID=set()      # AVOID: 'surf', 'climb'
# Every reader makes the same things: warps[map]=[(x,y,to map,to warp number)], outside={maps}, title{map:name},
# cell(map,x,y)=where a walk starts, near(cell)=cells one step away on the same map, wet(cell)=on water.
warps={}; outside=set(); title={}

def read_crystal():
    dims={m[1]:(int(m[2]),int(m[3])) for m in re.finditer(r'map_const (\w+),\s*(\d+),\s*(\d+)',rd('constants/map_constants.asm'))}
    const={m[1]:m[2] for m in re.finditer(r'map_attributes (\w+), (\w+)',rd('data/maps/attributes.asm'))}
    sets={m[1]:(m[2],m[3]) for m in re.finditer(r'^\s*map (\w+), (TILESET_\w+), (\w+)',rd('data/maps/maps.asm'),re.M)}
    blocks=rd('data/maps/blocks.asm'); A={}
    for n,c in const.items():
        try:
            at=re.search(r'^'+n+r'_Blocks:',blocks,re.M).end(); data=rb(re.search(r'INCBIN "([^"]+)"',blocks[at:])[1]); t=sets[n][0].replace('TILESET_','').lower()
            coll=[[x.strip() for x in m[1].split(',')] for m in re.finditer(r'^\s*tilecoll ([^;\n]+)',rd(f'data/tilesets/{t}_collision.asm'),re.M)]; text=rd(f'maps/{n}.asm')
        except (AttributeError,KeyError,FileNotFoundError): continue
        A[c]=(*dims[c],data,coll); title[c]=n
        warps[c]=[(int(m[1]),int(m[2]),m[3],int(m[4])-1) for m in re.finditer(r'warp_event\s+(\d+),\s*(\d+), (\w+), (-?\d+)',text)]
        if sets[n][1] in('TOWN','ROUTE'): outside.add(c)
    shut=('WALL','WINDOW','COUNTER','BOOKSHELF','PC','TV','RADIO','INCENSE','BUOY','VOID','MART','TOWN_MAP'); SIDE={E:('RIGHT','LEFT'),W:('LEFT','RIGHT'),S:('DOWN','UP'),N:('UP','DOWN')}
    def tile(m,x,y): w,h,b,c=A[m]; return c[b[(y//2)*w+x//2]][(y%2)*2+x%2] if 0<=x<2*w and 0<=y<2*h else 'WALL'
    wet=lambda u:tile(*u).startswith('WATER')
    def near(u):
        m,x,y=u; here=tile(*u)
        for d in DIRS:
            out,into=SIDE[d]; k=2 if here.startswith('HOP_') and out in here else 1; v=(m,x+k*d[0],y+k*d[1]); t=tile(*v)
            if t.startswith(shut) or here.endswith('_WALL') and out in here or t.endswith('_WALL') and into in t or 'surf' in AVOID and t.startswith('WATER'): continue
            yield v
    return (lambda m,x,y:(m,x,y)),near,wet

def read_heartgold():
    b=rb('files/a/0/6/5'); assert b[:4]==b'NARC'; n=struct.unpack_from('<I',b,0x18)[0]; fat=[struct.unpack_from('<II',b,0x1c+8*i) for i in range(n)]
    p=0x10+struct.unpack_from('<I',b,0x14)[0]; image=p+struct.unpack_from('<I',b,p+4)[0]+8
    def land(i):   # one 32 x 32 block. The tiles come after the block's sound data, so its size has to be added
        a=image+fat[i][0]; magic,size=struct.unpack_from('<HH',b,a+16); assert magic==0x1234,i; return struct.unpack_from('<1024H',b,a+0x14+size)
    matrix={re.sub(r'^map_matrix_\d+_?','',os.path.basename(f))[:-4]:f for f in glob.glob(os.path.join(REPO,'files/fielddata/mapmatrix/map_matrix/*.bin'))}
    G={}; code={}
    for f in glob.glob(os.path.join(REPO,'files/fielddata/eventdata/zone_event/*.json')):
        c=re.sub(r'^.*?\d{3}_','',os.path.basename(f))[:-5]; j=json.load(open(f,encoding='utf-8')); h=j['header']; code[h]=c; title[h]=c
        warps[h]=[(w['x'],w['z'],w['header'],int(w['anchor'])) for w in j.get('warps') or []]
        if c not in matrix: outside.add(h); continue                  # towns and routes share one big map
        d=open(matrix[c],'rb').read(); w,hh,heads,heights,ln=d[:5]; q=5+ln+(2*w*hh if heads else 0)+(w*hh if heights else 0); g=[[0xffff]*(32*w) for _ in range(32*hh)]
        for i,x in enumerate(struct.unpack_from(f'<{w*hh}H',d,q)):
            if x!=0xffff:
                for k,v in enumerate(land(x)): g[i//w*32+k//32][i%w*32+k%32]=v
        G[h]=g
    WATER={16,17,18,19,20,21,25,42,115,120,124}; JUMP={56:E,57:W,58:N,59:S}; CLIMB={75,76}; doors={m:{w[:2] for w in ws} for m,ws in warps.items()}
    def tile(m,x,y): g=G.get(m); return g[y][x] if g and 0<=y<len(g) and 0<=x<len(g[0]) else 0xffff
    def near(u):
        m,x,y=u
        for d in DIRS:
            a,c=x+d[0],y+d[1]; v=tile(m,a,c); t=v&255
            if v==0xffff or 'surf' in AVOID and t in WATER: continue
            if t in JUMP:
                if JUMP[t]==d and not tile(m,a+d[0],c+d[1])&0x8000: yield (m,a+d[0],c+d[1])
            elif not v&0x8000 or (a,c) in doors[m] or t in CLIMB and 'climb' not in AVOID: yield (m,a,c)
    return (lambda m,x,y:(m,x,y)),near,(lambda u:tile(*u)&255 in WATER)

def read_gba(emerald):
    lay={l['id']:l for l in json.loads(rd('data/layouts/layouts.json'))['layouts'] if l.get('id')}; heads=rd('src/data/tilesets/headers.h'); metas=rd('src/data/tilesets/metatiles.h')
    names=re.findall(r'^\s+(MB_\w+),',rd('include/constants/metatile_behaviors.h'),re.M) if emerald else []; MB={n:i for i,n in enumerate(names)}
    if emerald:
        SURF={MB['MB_'+n] for n in('POND_WATER','INTERIOR_DEEP_WATER','DEEP_WATER','WATERFALL','OCEAN_WATER','NO_SURFACING')}; JUMP={MB['MB_JUMP_'+n]:d for n,d in(('EAST',E),('WEST',W),('NORTH',N),('SOUTH',S))}
        BLOCK={MB['MB_IMPASSABLE_'+k]:v for k,v in dict(EAST=[E],WEST=[W],NORTH=[N],SOUTH=[S],NORTHEAST=[N,E],NORTHWEST=[N,W],SOUTHEAST=[S,E],SOUTHWEST=[S,W],SOUTH_AND_NORTH=[N,S],WEST_AND_EAST=[E,W]).items()}
    else:
        SURF={0x10,0x11,0x12,0x13,0x15,0x1A,0x1B,0x50,0x51,0x52,0x53}; JUMP={0x38:E,0x39:W,0x3A:N,0x3B:S}; BLOCK={0x30:[E],0x31:[W],0x32:[N],0x33:[S],0x34:[E,N],0x35:[W,N],0x36:[E,S],0x37:[W,S]}
    first,size,mask=(512,2,0xff) if emerald else (640,4,0x1ff); kept={}
    def attrs(t):
        if t not in kept:
            a=re.search(r'\b'+t+r'\s*=\s*\{(.*?)\};',heads,re.S)[1]; f=re.search(r'\.metatileAttributes\s*=\s*(\w+)',a)[1]; d=rb(re.search(r'\b'+f+r'\[\]\s*=\s*INCBIN_U\d+\("([^"]+)"',metas)[1]); kept[t]=struct.unpack(f'<{len(d)//size}{"H" if size==2 else "I"}',d)
        return kept[t]
    A={}
    for f in sorted(glob.glob(os.path.join(REPO,'data/maps/*/map.json'))):
        j=json.load(open(f,encoding='utf-8')); l=lay.get(j['layout'])
        if not l: continue
        w,h=l['width'],l['height']; d=struct.unpack(f'<{w*h}H',rb(l['blockdata_filepath'])[:2*w*h])
        try: p,q=attrs(l['primary_tileset']),attrs(l['secondary_tileset'])
        except (TypeError,FileNotFoundError): continue
        b=[((p[v&1023] if v&1023<first else q[(v&1023)-first] if (v&1023)-first<len(q) else 0))&mask for v in d]; m=j['id']; title[m]=j['name']
        ws=warps[m]=[(x['x'],x['y'],x['dest_map'],int(x['dest_warp_id']) if str(x['dest_warp_id']).isdigit() else -1) for x in j.get('warp_events') or []]; A[m]=(w,h,b,[(v>>10)&3 for v in d],[v>>12 for v in d],{x[:2] for x in ws})
        if j.get('map_type') in('MAP_TYPE_TOWN','MAP_TYPE_CITY','MAP_TYPE_ROUTE','MAP_TYPE_OCEAN_ROUTE','MAP_TYPE_UNDERWATER'): outside.add(m)
    def cell(m,x,y): w,h,b,c,e,_=A[m]; return (m,x,y,e[y*w+x],b[y*w+x] in SURF)
    def near(u):   # a cell also knows its height and whether you are surfing
        m,x,y,up,surf=u; w,h,b,c,e,doors=A[m]
        for d in DIRS:
            if d in BLOCK.get(b[y*w+x],()): continue
            p,q=x+d[0],y+d[1]
            if not(0<=p<w and 0<=q<h): continue
            k=q*w+p; t=b[k]; z=e[k]
            if t in JUMP:
                p+=d[0]; q+=d[1]
                if JUMP[t]==d and not surf and 0<=p<w and 0<=q<h and not c[q*w+p]: yield (m,p,q,e[q*w+p],False)
                continue
            if (-d[0],-d[1]) in BLOCK.get(t,()) or c[k] and (p,q) not in doors: continue
            if t in SURF:
                if 'surf' not in AVOID and (surf or up in(0,3) or z==up): yield (m,p,q,z,True)
            elif surf:
                if z in(0,3,15): yield (m,p,q,up if z==15 else z,z==15)
            elif z in(0,15) or up in(0,15) or z==up: yield (m,p,q,up if z==15 else z,False)
    return cell,near,(lambda u:u[4])

cell,near,wet=read_crystal() if WHICH=='crystal' else read_heartgold() if WHICH=='heartgold' else read_gba(WHICH=='emerald')
REGIONS={'crystal':{'Johto'},'heartgold':set(),'firered':{'Kanto','Sevii Islands'},'emerald':{'Hoenn'}}[WHICH]; KEY={'crystal':'gsc','heartgold':'hgss','firered':'frlg','emerald':'em'}[WHICH]

# ------------------------------------------------------------------ our own map
def arr(f,k): s=open(os.path.join(ROOT,f),encoding='utf-8').read(); i=s.index('[',s.index(k)); return json.JSONDecoder().raw_decode(s[i:])[0]
LOC={l['locationId']:l for l in arr('locations.js','LOCATIONS')}; LINK=collections.defaultdict(list)
for c in arr('connections.js','CONNECTIONS_DATA'): LINK[c['fromLocationId']].append((c['toLocationId'],c.get('travelTime') or 0))
floor=lambda i:LOC[i].get('partOf') or i
CFG=json.load(open(os.path.join(ROOT,'tools/encounter_config.json'),encoding='utf-8'))['locations']; norm=lambda s:re.sub(r'[^a-z0-9]','',s.lower().replace('(hoenn)',''))
OWN=collections.defaultdict(list)
for i,l in LOC.items():
    if l['region'] in REGIONS and not l.get('partOf'):
        for m in CFG.get(i,{}).get('sources',{}).get(KEY) or []: OWN[m].append(i)
for m in warps:
    if m not in OWN: OWN[m]=[i for i,l in LOC.items() if l['region'] in REGIONS and not l.get('partOf') and norm(l['name'])==norm(title[m])]
OPENAIR={i for m in outside for i in OWN[m]}
def ours(a,inside):
    """cheapest way from a to every place; inside = never through an outdoor place, so within one dungeon"""
    d={a:0}; back={}; H=[(0,a)]
    while H:
        c,u=heapq.heappop(H)
        if c>d[u] or inside and u!=a and floor(u) in OPENAIR: continue
        for v,t in LINK[u]:
            n=c+(0 if u==a else LOC[u]['travelTime'] or 1)+t
            if n<d.get(v,9e9): d[v]=n; back[v]=u; heapq.heappush(H,(n,v))
    return d,back
# ------------------------------------------------------------------ the games' way
def walk(a):
    """shortest way from a to every cell indoors, stopping at the first outside map"""
    P={a:None}; Q=collections.deque([a])
    while Q:
        u=Q.popleft()
        if u[0] in outside: continue
        go=list(near(u)); go+=[cell(w[2],*warps[w[2]][w[3]][:2]) for w in warps[u[0]] if w[:2]==u[1:3] and w[2] in warps and 0<=w[3]<len(warps[w[2]]) and fits(w[2],w[3])]
        for v in go:
            if v not in P: P[v]=u; Q.append(v)
    return P
def fits(m,i):
    try: cell(m,*warps[m][i][:2]); return True
    except (IndexError,KeyError): return False
def legs(P,u):
    c=[]
    while u: c.append(u); u=P[u]
    r=[]
    for v in reversed(c):
        if not r or r[-1][0]!=v[0]: r.append([v[0],0,0])
        elif wet(v): r[-1][2]+=1
        else: r[-1][1]+=1
    return r
once=lambda l:[x for i,x in enumerate(l) if not i or x!=l[i-1]]
def main():
    same=diff=0; told=set()
    for m in sorted(outside):
        for k,w in enumerate(warps[m]):
            if w[2] not in warps or w[2] in outside or not OWN[m] or not 0<=w[3]<len(warps[w[2]]) or not fits(w[2],w[3]): continue
            P=walk(cell(w[2],*warps[w[2]][w[3]][:2])); first={}
            for u in P: first.setdefault(u[0],u)
            for a in OWN[m][:3]:
                d,back=ours(a,True); free,_=ours(a,False)
                for q,u in first.items():
                    for b in OWN[q]:
                        g=legs(P,u); path=once([OWN[x[0]] for x in g if OWN[x[0]]]); ends=[i for i in d if floor(i)==b]
                        if q==m or len(path)<2 and not any(OWN[x[0]] and x[0] not in outside for x in g[:-1]) or b==a: continue
                        mine=[]; at=min(ends,key=d.get) if ends else None
                        while at is not None and at!=a: mine.insert(0,at); at=back.get(at)
                        text=' > '.join(f"{title[x[0]]} {x[1]}"+(f"+{x[2]}w" if x[2] else '')+f" ({max(1,int(x[1]/5+x[2]/6+.5))})" for x in g[:-1])
                        key=(a,b,text); names=LOC[a]['name']+' -> '+LOC[b]['name']
                        if key in told or ONLY and ONLY not in (names+' '+' '.join(LOC[i]['name'] for i in mine)).lower(): continue
                        told.add(key); f=once([floor(i) for i in mine]); ok=len(f)==len(path) and all(i in p for i,p in zip(f,path)); same+=ok; diff+=not ok
                        around=ok and mine and free[mine[-1]]<d[mine[-1]]
                        if ok and not around and not ONLY: continue
                        print(('same         ' if ok and not around else 'GOES AROUND  ' if ok else 'DIFFERENT    ')+names+'\n    game: '+text+f"\n    ours: {' > '.join(i+' ('+str(LOC[i]['travelTime'])+')' for i in mine[:-1]) or 'no way'}"+(f' = {d[mine[-1]]}, but {free[mine[-1]]} another way' if around else ''))
    print(f'{same} trips the same, {diff} different')
def doors(name):
    m=next((m for m in warps if name.lower() in (m.lower(),title[m].lower())),None) or sys.exit('no map called '+name); D=[w[:2] for w in warps[m]]
    def reach(i):
        P={cell(m,*D[i]):None}; Q=collections.deque(P); got={}
        while Q:
            u=Q.popleft(); k=D.index(u[1:3]) if u[1:3] in D else None
            if k is not None and k not in got and k!=i: got[k]=legs(P,u)[0]
            for v in near(u):
                if v not in P: P[v]=u; Q.append(v)
        return got
    for i,w in enumerate(warps[m]):
        g=reach(i); print(f"door {i} {w[:2]} to {title.get(w[2],w[2])}: "+(', '.join(f"{k} = {x[1]}"+(f'+{x[2]}w' if x[2] else '')+f' ({x[1]/5+x[2]/6:.1f})' for k,x in sorted(g.items())) or 'no other door'))
        if ITEMS:
            for no in ('surf','climb'):
                AVOID.add(no); lost=sorted(set(g)-set(reach(i))); AVOID.clear()
                if lost: print(f'    without {no}: not {lost}')
if __name__=='__main__': doors(' '.join(ARG[2:])) if DOORS else main()
