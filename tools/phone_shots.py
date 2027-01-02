#!/usr/bin/env python3
"""PokeProf phone screenshots (v0.58) — the main screens at iPhone size on one sheet, to look at before Jack does.

  python3 tools/phone_shots.py OUT.png [REGION] [--assets ../pokeprof-assets] [--only map,badges]

Screens: start (region choice), new (What's New), objectives, missions, regions (its region list), map, close (the
map zoomed in on the region's middle), badges, battle (the region's last gym leader), gym (a gym's list of trainers),
pick (picking the moves in it). Every place is discovered and
every item held. Pictures come from a local copy of the pokeprof-assets repo (--assets), so pictures that aren't live
yet show too; without it they stay blank. Prints page errors and missing pictures. Needs playwright and pillow.
"""
import io, os, sys, time
from PIL import Image
from playwright.sync_api import sync_playwright
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__))); BASE = 'https://snipesmcgeee.github.io/pokeprof-assets/'
a = sys.argv[1:]; opt = {}
for k in ('--assets', '--only'):
    if k in a: i = a.index(k); opt[k] = a[i + 1]; del a[i:i + 2]
if not a: sys.exit(__doc__)
OUT, REGION, ASSETS = a[0], a[1] if len(a) > 1 else 'Kanto', os.path.abspath(opt.get('--assets', os.path.join(ROOT, '../pokeprof-assets')))
CLEAR = "document.querySelectorAll('[id$=\"-modal\"]').forEach(m=>m.remove());"
SCREENS = {
    'start': (CLEAR + "showPreambleModal(); (typeof showStartRegionModal==='function')&&showStartRegionModal()", 1),
    'new': (CLEAR + "showWhatsNew()", 1), 'objectives': (CLEAR + "showInfoMenu(); renderInfoTopicPage('Objectives')", 1),
    'missions': (CLEAR + "missionModalAideIndex=0; showMissionModal()", 1),
    'regions': (CLEAR + "missionModalAideIndex=0; showMissionModal(); selectMissionRegion('')", 1),
    'map': (CLEAR + "switchTab('map'); selectMapRegion('%s')" % REGION, 5),
    'close': (CLEAR + "switchTab('map'); selectMapRegion('%s'); (()=>{const v=document.getElementById('map-svg').viewBox.baseVal,s=mapView.scale*2.6,k=s/mapView.scale;mapView.tx=v.width/2-(v.width/2-mapView.tx)*k;mapView.ty=v.height/2-(v.height/2-mapView.ty)*k;mapView.scale=s;applyMapView();})()" % REGION, 3),
    'badges': (CLEAR + "showBadgesModal(0)", 1),
    'battle': (CLEAR + "(()=>{const t=TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion&&getLocation(t.locationId).region==='%s').pop(); if(!t) return; const a=state.aides[0]; a.currentLocation=t.locationId; startWatchedGymBattle(t.trainerId,0); const b=[...document.querySelectorAll('#teamorder-modal button')].find(x=>/begin/i.test(x.textContent)); b&&b.click();})()" % REGION, .5),
}
GYM = CLEAR + "(()=>{ closeWatchedBattle(); const t=TRAINERS_DATA.find(t=>gymTrainersOf(t.trainerId).length&&getLocation(t.locationId).region==='%s'); if(!t) return; const a=state.aides[0]; delete a.trainerBag[t.badgeItemId]; a.currentLocation=t.locationId; localStorage.setItem('pokeprof_pick_moves','1'); startWatchedGymBattle(t.trainerId,0); PLAY })()" % REGION
SCREENS['gym'] = (GYM.replace('PLAY', ''), 1); SCREENS['pick'] = (GYM.replace('PLAY', 'runWatchedBattleLeg()'), 3)
want = opt.get('--only', ','.join(SCREENS)).split(','); miss, err, pics = set(), [], []
def route(r):
    u = r.request.url
    if u.startswith(('file', 'data', 'blob')): return r.continue_()
    if u.startswith(BASE):
        f = os.path.join(ASSETS, u[len(BASE):].split('?')[0])
        if os.path.exists(f): return r.fulfill(path=f)
        miss.add(u[len(BASE):])
    return r.abort()
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox', '--allow-file-access-from-files'])
    g = b.new_context(viewport=dict(width=390, height=844), device_scale_factor=2, is_mobile=True, has_touch=True).new_page()
    g.on('pageerror', lambda e: err.append(str(e)[:160])); g.route('**/*', route)
    g.goto('file://' + ROOT + '/pokeprof.html'); g.wait_for_function('window._booted===true', timeout=60000); time.sleep(1)
    g.evaluate("(R)=>{ if(START_REGIONS[R]) startNewGameIn(R); clearInterval(window._gameTickInterval); LOCATIONS.forEach(l=>state.discoveredLocations.add(l.locationId)); const a=state.aides[0]; ITEMS_DATA.filter(i=>i.bagType==='Trainer').forEach(i=>a.trainerBag[i.itemId]=1); }", REGION)
    for n in want:
        g.evaluate('()=>{' + SCREENS[n][0] + '}'); time.sleep(SCREENS[n][1]); pics.append(Image.open(io.BytesIO(g.screenshot())).convert('RGB'))
    b.close()
cols = min(4, len(pics)); sheet = Image.new('RGB', (cols * 400, ((len(pics) + cols - 1) // cols) * 854), '#888')
for i, im in enumerate(pics): sheet.paste(im.resize((390, 844)), (i % cols * 400, i // cols * 854))
sheet.save(OUT); print(OUT, 'left to right:', ', '.join(want)); print('page errors:', err or 'none'); print('pictures not found:', sorted(miss)[:20] or 'none')
