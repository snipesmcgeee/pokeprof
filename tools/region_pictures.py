#!/usr/bin/env python3
"""PokeProf region pictures (v0.58) — badges, ribbons and trainer portraits for the pokeprof-assets repo.

  python3 tools/region_pictures.py ASSETS --badges 25-32 --ribbons generation-viii/sinnoh-champion-ribbon
  python3 tools/region_pictures.py ASSETS --portraits FOLDER cynthia=champion_cynthia.png roark=leader_roark.png

ASSETS is a local clone of pokeprof-assets. Badges and ribbons come from PokeAPI/sprites at the commit named in that
repo's README (badge numbers run through every region: Kanto 1-8, Johto 9-16, Hoenn 17-24, Sinnoh 25-32, ...).
Portraits are 64x64 pictures from a game's own source (pret); the background (palette colour 0) becomes transparent.
Makes ASSETS/check.png to look at; delete it before committing. Then: note the source in that repo's README, open its
pull request first, and add the lines to BADGE_SPRITE_MAP and TRAINER_SPRITE_MAP. Needs pillow.
"""
import os, re, sys, urllib.request
from PIL import Image, ImageDraw
a = sys.argv[1:]
if len(a) < 3: sys.exit(__doc__)
OUT = a[0]; pin = re.search(r'PokeAPI/sprites\)? at `([0-9a-f]{40})`', open(os.path.join(OUT, 'README.md'), encoding='utf-8').read())[1]
got = []
def fetch(p):
    f = os.path.join(OUT, p); os.makedirs(os.path.dirname(f), exist_ok=True)
    open(f, 'wb').write(urllib.request.urlopen(f'https://raw.githubusercontent.com/PokeAPI/sprites/{pin}/sprites/{p}').read()); got.append(p)
i = 1
while i < len(a):
    if a[i] == '--badges': lo, hi = map(int, a[i + 1].split('-')); [fetch(f'badges/{n}.png') for n in range(lo, hi + 1)]; i += 2
    elif a[i] == '--ribbons': [fetch(f'ribbons/{r}.png') for r in a[i + 1].split(',')]; i += 2
    elif a[i] == '--portraits':
        src = a[i + 1]; i += 2
        while i < len(a) and '=' in a[i]:
            name, f = a[i].split('=', 1); im = Image.open(os.path.join(src, f)); i += 1
            if im.mode != 'P': sys.exit(f'{f}: expected a palette picture, got {im.mode}')
            rgb = im.convert('RGB'); o = Image.new('RGBA', im.size)
            o.putdata([(*c, 0 if k == 0 else 255) for c, k in zip(rgb.getdata(), im.getdata())]); o.save(os.path.join(OUT, f'trainers/{name}.png')); got.append(f'trainers/{name}.png')
    else: sys.exit(__doc__)
W = 8; sh = Image.new('RGB', (W * 110, ((len(got) + W - 1) // W) * 120), (40, 50, 80)); d = ImageDraw.Draw(sh)
for k, p in enumerate(got):
    im = Image.open(os.path.join(OUT, p)).convert('RGBA'); im.thumbnail((90, 90)); sh.paste(im, (k % W * 110 + 10, k // W * 120 + 5), im); d.text((k % W * 110 + 4, k // W * 120 + 100), os.path.basename(p)[:17])
sh.save(os.path.join(OUT, 'check.png')); print(len(got), 'pictures; look at', os.path.join(OUT, 'check.png'))
