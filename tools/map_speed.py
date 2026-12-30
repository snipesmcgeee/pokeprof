#!/usr/bin/env python3
"""PokeProf map speed test (v0.58) — is the map as smooth as the live one? Run before shipping any map change.

  git worktree add /tmp/live origin/main                        # the version to compare with
  python3 tools/map_speed.py /tmp/live . [--slow 4] [--runs 3]  # one line per folder; about 1 minute a run

Chrome at iPhone screen size with the processor slowed (4x by default), every place discovered, All view. Times in ms.
drag and pinch: middle / slowest 5% / worst frame (17 = 60 a second). freeze: longest pause while the picture sharpens
after a stop. Rule (DESIGN.md "Drawn as a picture"): no slower than the live map in drag and pinch, first open under
about 2 s. A real iPhone still has to confirm it. Needs playwright.
"""
import functools, http.server, os, statistics as st, sys, threading, time
from playwright.sync_api import sync_playwright
a = sys.argv[1:]; opt = {'--slow': 4, '--runs': 3}
for k in opt:
    if k in a: i = a.index(k); opt[k] = int(a[i + 1]); del a[i:i + 2]
if not a: sys.exit(__doc__)
class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *x): pass
def serve(folder):
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=os.path.abspath(folder)))
    threading.Thread(target=s.serve_forever, daemon=True).start(); return s.server_address[1]
PORT = {f: serve(f) for f in a}
def run(b, folder):
    c = b.new_context(viewport=dict(width=393, height=852), device_scale_factor=3, has_touch=True, is_mobile=True); g = c.new_page(); R = {}
    g.route('**/*', lambda r: r.continue_() if '127.0.0.1' in r.request.url or r.request.url.startswith(('blob', 'data')) else r.abort())
    g.goto(f'http://127.0.0.1:{PORT[folder]}/pokeprof.html'); g.wait_for_function('window._booted', timeout=60000); time.sleep(1)
    g.evaluate("""()=>{clearInterval(window._gameTickInterval);clearInterval(window._autoSaveInterval);document.querySelectorAll('[id$="-modal"]').forEach(m=>m.remove());LOCATIONS.forEach(l=>state.discoveredLocations.add(l.locationId));}""")
    cd = c.new_cdp_session(g); cd.send('Emulation.setCPUThrottlingRate', {'rate': opt['--slow']})
    g.evaluate("""()=>{window.__f=[];let l=0;const t=n=>{if(l)__f.push(n-l);l=n;requestAnimationFrame(t)};requestAnimationFrame(t);window.__mv=0;const o=applyMapView;applyMapView=function(){__mv++;return o.apply(this,arguments)};}""")
    R['open'] = g.evaluate("""()=>new Promise(r=>{const t0=performance.now();activeMapRegion='All';switchTab('map');const k=()=>{const c=document.getElementById('map-art-base');if(c&&c.style.display==='block'&&_mapArt.baseReady)requestAnimationFrame(()=>r(performance.now()-t0));else setTimeout(k,5)};k();})"""); time.sleep(2)
    x, y = g.evaluate("(()=>{const r=document.getElementById('map-container').getBoundingClientRect();return [r.x+r.width/2,r.y+r.height/2]})()")
    T = lambda ty, pts: cd.send('Input.dispatchTouchEvent', {'type': ty, 'touchPoints': [{'x': p, 'y': q, 'id': i} for i, (p, q) in enumerate(pts)]})
    def frames(fn):
        g.evaluate("()=>{__f.length=0;__mv=0}"); fn(); f, n = g.evaluate("[__f.slice(1),__mv]")
        if n < 20: sys.exit('the map did not move: something covers it, or the touch code changed')
        return f
    def drag():
        T('touchStart', [(x, y)])
        for i in range(45): T('touchMove', [(x + 70 * ((i % 30) / 15 - 1 if i % 30 < 15 else 1 - (i % 30 - 15) / 15), y + 50 * ((i % 22) / 11 - 1 if i % 22 < 11 else 1 - (i % 22 - 11) / 11))]); time.sleep(.016)
        T('touchEnd', [])
    def pinch():
        T('touchStart', [(x - 30, y), (x + 30, y)])
        for i in range(45): d = 30 + (i if i < 23 else 45 - i) * 4.5; T('touchMove', [(x - d, y), (x + d, y)]); time.sleep(.016)
        T('touchEnd', [])
    R['drag far'] = frames(drag)
    g.evaluate("""()=>{const v=document.getElementById('map-svg').viewBox.baseVal,s=4;mapView.scale=s;mapView.tx=v.width/2-s*v.width*.6;mapView.ty=v.height/2-s*v.height*.4;}""")
    R['freeze'] = g.evaluate("""()=>new Promise(r=>{__f.length=0;const t0=performance.now();applyMapView();const d0=_mapArt.detail;const k=()=>{const D=_mapArt.detail;if((D&&D!==d0)||performance.now()-t0>9000)setTimeout(()=>r(Math.max(0,...__f)),300);else setTimeout(k,8)};setTimeout(k,8)})"""); time.sleep(.5)
    R['drag near'] = frames(drag); g.evaluate("()=>{mapView.scale=1.5;applyMapView();}"); time.sleep(1.5); R['pinch'] = frames(pinch); c.close(); return R
pct = lambda v, q: sorted(v)[min(len(v) - 1, int(len(v) * q))]
with sync_playwright() as p:
    b = p.chromium.launch(args=['--no-sandbox']); A = {f: [] for f in a}
    for k in range(opt['--runs']):
        for f in (a if k % 2 == 0 else a[::-1]): A[f].append(run(b, f))
    b.close()
H = ['open', 'drag far', 'drag near', 'pinch', 'freeze']; print(f"processor slowed {opt['--slow']}x, {opt['--runs']} runs\n{'':28}" + ''.join(f'{h:>14}' for h in H))
for f in a:
    cell = []
    for h in H:
        v = [r[h] for r in A[f]]
        if isinstance(v[0], list): w = [x for r in v for x in r]; cell.append(f'{st.median(w):.0f}/{pct(w, .95):.0f}/{max(w):.0f}')
        else: cell.append(f'{st.median(v):.0f}')
    print(f'{f[-28:]:28}' + ''.join(f'{x:>14}' for x in cell))
