---
name: verify
description: Check a PokeProf change before showing it to Jack or opening a pull request. Use after any edit to pokeprof.html or a data .js file. Not for planning, adding ideas to a version list, or DESIGN.md-only edits.
---

# Verify a PokeProf change

**This is on top of the project's existing tests and workflow rules. It never replaces them.** "ALL PASSED" means the basics still work, not that the change is correct or that other testing can be skipped.

This takes seconds. Do not turn it into a long playthrough; ask Jack before anything over about 2 minutes.

## 1. Quick check (every change)

From the repo root, with the test libraries kept outside the repo:

```bash
mkdir -p /tmp/pokeprof-verify && npm i --prefix /tmp/pokeprof-verify jsdom fake-indexeddb --silent
git fetch -q origin main
NODE_PATH=/tmp/pokeprof-verify/node_modules node .claude/skills/verify/check.cjs .
```

It starts the real game, plays 300 ticks and 1 hour away, catches Pokemon, opens every tab, saves and reloads. It also checks the data files, the version number, the save version and that DESIGN.md was updated.

Every line must say PASS. Never edit the check to make a failure go away. If the check itself is wrong, tell Jack.

## 2. Test the thing you changed (game logic only)

The quick check cannot tell whether a formula or rule is right. EXP lookups, for example, quietly fall back to a default of 51, so a broken one still looks normal.

Call the changed function with realistic values and compare the result with DESIGN.md. For a bug fix, show that the test fails on `main` and passes on the branch.

- Use the real entry points, such as `confirmMission()` and `runGymEncounter(trainerId, tier, idx)`, not their inner pieces.
- Live play and time away use separate code. Test both if the change touches encounters, catching, EXP, healing or evolution.
- Battles and catches are random. Repeat those tests at least 20 times.

## 3. Look at it (screen changes only)

Take one phone-width screenshot (390 px) of the changed screen. The quick check does not see layout.

## 4. Report to Jack

Three lines at most, in plain words: what was tested, what it showed, and what was not tested. If anything failed or was skipped, say that first.
