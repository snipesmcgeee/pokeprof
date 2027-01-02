# PokeProf

A free, browser-based idle game. You're a Pokémon professor: send your aides out to explore Kanto, Johto, Hoenn and the Sevii Islands, catch Pokémon, win badges and finish every research page.

**Play:** https://snipesmcgeee.github.io/pokeprof/pokeprof.html

## Your save

The game saves in your browser, on your device. To back it up, open **Info > Save & Cloud** and choose **Export save file**, or sign in with Google for cloud save. See [Privacy and Support](https://snipesmcgeee.github.io/pokeprof/privacy.html).

## Files

| File | What it is |
|---|---|
| `pokeprof.html` | The whole game |
| `DESIGN.md` | Every rule and decision. Read this first. |
| `pokedex.js`, `evotree.js`, `typechart.js` | Pokémon, evolutions, type chart |
| `locations.js`, `connections.js`, `mapart.js` | Places, paths and the map drawing (`mapart.js` is generated) |
| `encounters.js` | Wild Pokémon. Generated: edit `tools/encounter_config.json`, then run `python3 tools/encounter_builder.py` |
| `items.js`, `trainers.js`, `info.js` | Items, gyms, and the Info and What's New text |
| `sw.js` | Lets the game open without internet |
| `firestore.rules` | Cloud save permissions |

Pictures live in a separate repo, [`pokeprof-assets`](https://github.com/snipesmcgeee/pokeprof-assets).

## Tests

```bash
npm i --prefix /tmp/pokeprof-verify jsdom fake-indexeddb --silent
NODE_PATH=/tmp/pokeprof-verify/node_modules node tests/regression.cjs .
```

## Fan project

PokeProf is non-commercial and is not affiliated with, endorsed by or connected to Nintendo, Game Freak, Creatures or The Pokémon Company. Pokémon and its characters belong to their owners.
