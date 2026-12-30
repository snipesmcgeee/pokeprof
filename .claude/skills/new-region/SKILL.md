---
name: new-region
description: Plan or build a PokeProf region (Sinnoh, Unova, ...), or add gyms, a League, places or map land to one. Use before the first step, even when Jack only asks to "start the preparations". Not for small fixes to a region that is already live.
---

# Build a PokeProf region

Everything is in DESIGN.md, section **"New Region Playbook"**: what is already settled, the few things Jack decides, the steps in order, the checks, and what went wrong with Hoenn. Read all of it first, then "Gym Building Guide" and the last region built.

1. Don't ask Jack anything the "Settled" table answers. Ask what's left once, as one quiz, with a recommendation for each question.
2. The project's rules still come first: numbered change list with the version number, his OK, then files.
3. Any script that makes a number or a file we use goes into `tools/` the same day.
4. See what "finished" looks like, then use the same command on the new region as you go:

```bash
mkdir -p /tmp/pokeprof-verify && npm i --prefix /tmp/pokeprof-verify jsdom fake-indexeddb --silent
NODE_PATH=/tmp/pokeprof-verify/node_modules node tools/region_check.cjs . Hoenn
```

Nothing to fix, and every LOOK line already explained to Jack, means the region is ready to show.

5. If a step was wrong or missing, correct the Playbook in the same pull request.
