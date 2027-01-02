# PokeProf — Design Bible & Settled Mechanics

This document is the authoritative source of truth for all settled design decisions.
Every new chat session should read this before making any changes to the game.
Do not change any mechanic marked **SETTLED** without explicit approval from the project owner.
**Building a region? Start at "New Region Playbook".**

---

## Document Maintenance Rules (SETTLED)

This document holds three kinds of content:
- **Settled Rule** — terse statement of current behavior/design. No narrative.
- **Implementation Note** — attached directly beneath the rule it explains,
  only when a non-obvious invariant exists that a naive rewrite would
  silently break. Written as a generalized rule ("X must Y because Z"),
  never as a bug story.
- **Resolved Bug Index entry** — one line: title + version fixed, no
  root-cause narrative. Lives in a single index section, not scattered inline.

Filing rules:
1. Bug fix, no ongoing gotcha → Resolved Bug Index only. Full narrative
   stays in git commit messages (see Code Style).
2. Bug fix revealing a non-obvious invariant → Implementation Note,
   generalized, under the relevant Settled Rule.
3. Exception: SAVE_VERSION/schema migration history stays as current-state
   fact (table form) even though chronological — that migration code still
   runs for old saves. Ordering dependencies between migrations must be
   stated explicitly in the table, not implied by row order.
4. Default on close calls: file to the Resolved Bug Index, not as a note.
   A relearned gotcha costs one git-log lookup; an undisciplined default
   is how this document got to 2,191 lines.
5. **Scripts (v0.58, Jack):** a script that makes a number or a file we use is saved in `tools/` the same day, with how to run it at the top. Never only in a scratch folder.
6. **Jack's corrections:** when he corrects something an earlier decision already covered, add or sharpen the rule here in the same pull request.
7. **Running lists (v0.60, Jack):** while a version is being planned, never ask whether the list is final or whether there's anything else. He says when it's ready.
8. **Build size (v0.60, Jack):** a version can be any size. Never suggest smaller batches or moving something to a later version because there is a lot in it.

---

## Resolved Bug Index

One line each: title + version fixed. Full root-cause narrative lives in
git commit messages, not here. This section grows as the design-doc audit
proceeds; new entries are appended in the version order they were fixed.

- Doc-only: `trainers.js` script tag was already live in `<head>` but missing from this doc's listing — corrected v0.43
- Mobile keyboard dismissed mid-edit by tick-render rebuilding the focused input — fixed v0.41 (Render Focus-Guard)
- Mission Modal alphabetical sort used lexicographic (not natural) string comparison — fixed v0.33
- Whole-party-faint outcome mislogged as "[species] fled." — fixed v0.36
- Offline encounters could never roll shiny (`isShiny` hardcoded `false` in `processOfflineTime()`) — fixed v0.22
- Offline wild encounters had no potion-heal loop or revive logic at all (live-only) — extended to offline for parity, v0.30
- Auto-revive gate (`lead.currentHP<=0`) was structurally impossible since `getLeadPokemon()` only ever returns a conscious member — Revives/Max Revives were never consumable by this path; fixed pre-v0.22
- `getFamilyDexIds()` walked `EVO_TREE` edges only (27 rows, branching cases only) — Family IV Inheritance donation pool was silently empty for ~90% of the dex (every single-path evolution line) — fixed v0.38
- `applySpeciesSwap()` (evolution path) never checked the species cap, only `catchPokemon()` did — an evolution could push a species over cap unchecked — fixed v0.35
- Three Species Detail entry handlers hardcoded `dexSelectedFormName=null`, hiding boxed "form-only" species (e.g. Nidoran) from Species Detail/Release despite cap enforcement working correctly underneath — fixed v0.41
- `isUndiscoveredOnly()` checked for literal `'Undiscovered'` but the real data value is `'No eggs'` — the undiscovered-egg-group breeding block never fired — fixed v0.37
- Non-Ditto breeding within a dual-root family (Nidoran♀/♂) could only ever produce the first-listed root regardless of lineage — fixed v0.38 (dedicated random-selection rule)
- Day Care slots produced exactly one baby per drop-off with no repeat/offline-accumulation loop, unlike missions — fixed v0.28 (Continuous Batch Hatching)
- `collectDaycareSlot()` never called `logCaptureRarity()` or `recordNewSpecies()` — shiny/Perfect-IV/Unicorn hatches and new-species-via-breeding produced no log entry — fixed v0.37
- Day Care eggs never rolled for shiny at all (`collectDaycareSlot()` had no check) — fixed v0.30
- Dex Held/Boxed status checked only `p.holder`, so a Pokémon breeding at the Day Care displayed identically to one idle in the box — fixed v0.30
- Wander could get permanently stuck (e.g. Pallet Town on a new game) because the tie-break treated an all-item-gated location as a genuine tied-lowest instead of ineligible — fixed immediately post-v0.33 release
- Wander redirect bypassed travel time entirely, including a self-target loophole that cashed in the aide's own current (climbing-in-rank) location as a free instant "arrival" — fixed v0.34
- `getReachableDiscoveredLocations()` gated only display, not BFS traversal through undiscovered intermediates, unlike `buildTravelPath()` — destination picker could offer a path confirming into a dead end (surfaced via Diglett's Cave North) — fixed v0.28
- `processOfflineTime()`'s wipe handling unconditionally aborted the rest of the away period on a full party wipe — fixed pre-v0.20
- Newly-unlocked encounter methods (Surf, rod tiers, etc.) defaulted unchecked forever once a location's prefs were first saved — fixed v0.34 (`knownMethods`, render-time only), then fixed completely v0.44.1 (roll-time self-heal, since Wander routes past locations without ever re-rendering their panels)
- Pokédex grid "Seen" state only populated on successful catch, not on sighting/flee/loss — showed `?` instead of a silhouette — fixed v0.24
- `isDexPageComplete()` hardcoded the evolution-methods-tested threshold as a stale magic number (34, already wrong pre-v0.24) instead of reading `EVOLUTION_METHODS.length` live — fixed v0.24
- Evolution-item auto-test was event-triggered only from `buyItem()`/first-catch and missed four other Pokémon-creation paths (shiny auto-catch live/offline, offline regular catch, Day Care hatch) — fixed v0.33 (moved to unconditional per-tick check)
- Item-evolution matching keyed on `item.effect` (`evolve-stone`/`evolve-trade`) instead of `evolveMethod`+`evolveItem` — trade-style items (Link Cable) could never match once the data standardized on a single `evolveMethod` value, silently marking them ruled out (surfaced via Haunter/Kadabra) — fixed v0.26
- v0.33's confirmed-research migration wipe ran unconditionally on every load instead of being gated to pre-v0.33 saves only — confirmed research kept getting silently wiped and re-earned every session (surfaced via repeated silent Magneton evolution) — fixed v0.35
- Species Detail's evolution-methods dropdown appeared to self-close every ~10s — actually the whole panel being torn down and redrawn collapsed on every tick-driven re-render, since its expand/collapse state lived only in the DOM — fixed v0.33
- `EVOLUTION_METHODS` was a hand-maintained array that drifted out of sync with `items.js` (8 items missing), inflating `testedMethods.length` past the real total and risking false "fully researched" status — fixed v0.33 (now derived live)
- `checkEvolution()` never had a branch that read `p.friendship` at all — no Pokémon could evolve via friendship regardless of data — fixed v0.20
- `evolveItem` was mistakenly `numVal()`-cast to a number in `convertEvoTree()` on the false premise that `professorBag` keys were numeric — silently broke every EVO_TREE `use-item` branch (Eevee's stone evolutions included), each ruled out forever with no retry — fixed v0.24
- Evolution chain root selection required the root itself to be in `seenDexIds` — an unseen structural root (e.g. Pichu) zeroed the entire family's root list and hid the whole chain, not just that node — fixed v0.26
- Item-based branch confirmation compared `confirmedBranches[].method` against the edge's generic `"use-item"` string instead of the actual item name `recordEvolution()` stores — every item-based evolution failed this comparison unconditionally (surfaced via Eevee) — fixed v0.26
- Evolution chain drew the same evolution twice for 9 species (Pikachu/Raichu, Eevee, Gloom, Poliwhirl, Slowpoke, Scyther, Exeggcute, Cubone, Koffing) that have both a legacy flat `evolvesIntoId` and matching `EVO_TREE` rows — fixed v0.35
- Unconfirmed-predecessor placeholder's auto-skip check used a different (buggy) egg-group test than the actual breeding block, so structurally unbreedable species (Mewtwo) incorrectly showed the placeholder — fixed v0.37
- Ditto showed a permanently unresolvable "confirm via breeding" placeholder, since it can structurally never produce itself as a breeding result — fixed v0.38 (explicit exclusion)
- Self-KO moves (Self-Destruct/Explosion/Final Gambit) inflated TM-upgrade caps to 200+ since the battle system has no way to represent their drawback — fixed v0.26 (flat 120 clamp)
- Gym battle EXP was pooled and awarded in full to every survivor regardless of who landed the KO, letting the strongest survivor absorb credit it didn't earn — fixed v0.32 (per-KO attribution via battle log)
- Elite Four/Champion gauntlet's five members were five independent `trainerId`s with `gauntletOrder` never populated — every leg resolved an empty roster, instant loss at leg 1 every attempt — fixed v0.28 (consolidated to one shared `trainerId`)
- Passive per-tick location heal fully healed the party for free throughout Elite Four/Champion gauntlets, since Indigo Plateau is itself a heal location — bypassed the items-only gauntlet healing rule — fixed v0.32
- Gauntlet inter-leg healing applied at most one potion per Pokémon (no loop) — a party missing significant HP got little or no visible healing — fixed v0.36
- Map colors were swept into theme tokens by the v0.35 theming pass without being added to the Fixed Constants list — route-type nodes matched the page background, making most of the map invisible under the default theme — fixed v0.36
- Nature Mint button/modal hardcoded `#9b59b6` instead of `var(--accent)` in three spots, and used the native `disabled` attribute so clicking at 0 Nature Mints gave no feedback — fixed v0.37
- Nickname evolution lock only won among branches that had already passed their own natural condition check, so mutually-exclusive conditions (day/night) meant only one branch was ever a candidate — a lock could never actually override anything (surfaced via Eevee) — fixed v0.36
- Kantonian/Alolan Raichu's `confirmedBranches` duplicate-guard compared only `{method, intoId}` — sharing both, the Alolan branch was silently dropped as a false duplicate, and its manual evolve button never appeared — fixed v0.33 (form-aware guard, part of Same-DexId Branching Form Evolutions)
- Several `getPokemonEntry(dexId)` call sites (move picker, move-slot power caps, battle damage/speed, watched-battle display, evolution display text) still silently fell back to base-form data after v0.33's form fix shipped — fixed v0.36 (threaded `.formName`/`toFormName` through each)
- Live-combat EXP calc's `baseExp` fallback had an operator-precedence bug (`s_?s_.baseExpYield||s_.baseExp:51`) that produced `NaN` EXP for any species with a falsy `baseExpYield` (e.g. Mega Venusaur) instead of the intended default — live and offline EXP math had quietly diverged — fixed v0.31
- AdminMode additionally gated on `pokedexId===19` (Rattata) — using species identity where permanent catch-order identity (`p.id`) was the actual intent, it silently stopped working the moment Catch #1 evolved into Raticate — fixed v0.33
- `playerSnapshot` (watched-battle screen) never carried `p.isShiny` from the real party object, and `renderBattleFrame()` hardcoded `getSpriteUrl(..., false)` regardless — shiny sprites rendered as non-shiny in battle — fixed v0.32
- Log Tab's Condensed sub-tab displayed backwards (stray `.reverse()` on an already newest-first array) — fixed v0.34
- Poke-modal title duplicated the form label (e.g. "Raichu (Alolan) (Alolan)") — fixed v0.34
- `showPokemonDetail()`'s type/height/weight read the base form's data for form-variant individuals — another instance of the missing-`.formName` pattern — fixed v0.34
- `pokedex.js` dexId 659–784 (126 species) had every row's content shifted +1 relative to its label from a manual Excel paste misalignment — fixed v0.39 (full re-fetch, verified via dex-wide diff)
- `saveGame()` briefly still wrote the pre-v26 flat single-aide shape after `aides[]` existed, which would have silently discarded any hired aide's save on autosave — fixed during v0.39.1 implementation
- `loadGame()` referenced removed DOM elements post-migration, throwing and getting silently swallowed by its own try/catch — a valid, correctly-migrated save still reported "load failed" — fixed during v0.39.1 implementation
- The v27-vs-v26 save-migration format check inferred format from `s.aides` presence (true on every save from v26 onward) instead of checking `s.dex` directly — every reload of an already-migrated save silently wiped the box — fixed v0.39.4
- The party↔dex reference re-link after a JSON round-trip only ever covered the first aide's party — a second aide's party held disconnected copies, not shared references — fixed v0.39.4
- Comprehensive Carl-Oak-hardcoding audit (v0.39.5) found ~10 subsystems still assuming a single aide after the aides[] refactor: species-cap checking (crashed on virtually any catch), level-cap lookup, the bag/inventory modal, wild-encounter log attribution, mission-modal summary text, the Findings Report title, the watched gym battle system, route-table/pathfinding item gating, the `in-party` evolution condition, and shop purchases — all fixed v0.39.5, see the Implementation Note there
- `assignDaycarePair()`'s party-unassignment logic still assumed Carl Oak — an 11th instance of the same hardcoding pattern, missed by the v0.39.5 audit — fixed v0.40
- Gym Battle's badge-aware default checkbox computed and rendered correctly on a badge-earned transition but was never persisted to `prefs.methods` — `pickMethodForLocation()` reads the saved array, not the DOM — fixed v0.41 (`updateMethodPrefs()` fires automatically on the transition)
- `fromFormName` branch-matching was implemented with a wildcard bypass for blank values not once but twice in successive attempts, before landing on the correct exact-match-with-null comparison — fixed v0.42
- Wander deadlock: gym battles kept firing at newly-reached cities right after a wipe recall, with two successive fix attempts (`missionOrigin`, then `lastHealLocation`) each reusing an existing multi-purpose field with the wrong update semantics — fixed v0.44 (dedicated `aide.wipeRecallLocation` flag)
- Wander could make zero progress across an entire offline gap: a wipe landing during the departure-dwell window read a deliberately-stale `missionDestination` and discarded real progress, and the recovery rebuild was missing `ignoreDiscovery=true` so any wipe in undiscovered territory reset to the heal point every time — fixed v0.44
- A single gym win could produce up to 30 near-identical "+X EXP" log lines (one per KO per party member) — fixed v0.44.1 (batched to one summary line per Pokémon)
- "Battle Gym" button permanently disappeared after a fully-wiped watched battle — the flag controlling its visibility was a plain unsaved `let` variable only cleared by a Close-button path that an empty-team early-exit skipped entirely, requiring a full page reload to recover — fixed v0.44.2
- 18 evolution items were missing from the Items sheet — resolved, verified v0.28 (all confirmed present with correct slugs and wiring)
- King's Rock and Black Augurite were listed as orphaned/unreferenced items, but were actually already wired into `evotree.js` — the note was simply never updated after they were wired up — corrected v0.33
- Duplicate `poke-ball` entry in `items.js` (dormant `shopTier:"lab"` row) — removed v0.31
- `natureMint`'s Items-sheet row (originally flagged as an outstanding v0.36 data task) — confirmed added; the v0.44 "Nature Mint Category Fix" already edits its `itemCategory` directly in `items.js`, which wouldn't be possible otherwise
- Rockruff casing mismatch (`pokedex.js` `"Own tempo"` vs `evotree.js` `"Own Tempo"`, found v0.42) — resolved; confirmed via cross-file audit that both files now agree exactly on `"Own Tempo"`
- `aide-hire-2` was added directly to `items.js` outside the normal Excel/`converter.html` pipeline — resolved, confirmed via cross-file audit and Jack's confirmation that JS files exactly mirror their Excel-tab source, so the row's presence in `items.js` means Excel has it too
- Avoid Capped Species Toggle's HP floor didn't account for the toggle itself — a capped species could never actually be defeated in combat, so every such encounter could only end in a full party wipe instead of the intended "fight for EXP, don't catch" — fixed v0.44.4, see "Avoid Capped Species Toggle" under Combat System
- Two independent hardcoded version-display strings (`<title>` and the in-game header) could silently drift apart, as happened between v0.44.2 and v0.44.3 — both now render from a single `GAME_VERSION` constant at boot — fixed v0.44.4
- Evolution Chain Visual resolved evolution edges per species, not per form — any EVO_TREE row for a dexId suppressed that species' flat evolution edge entirely, regardless of which form the row actually belonged to; regional-form branches (Alolan, Galarian) leaked onto base-form nodes across ~27 species (e.g. displayed "Rattata → Alolan Raticate") — fixed v0.45, see "Per-Form Edge Resolution & Discovery Gating" under Evolution Chain Visual
- `familyId` split Nidoran into two families (12 and 13) because `FullFetcher.html`'s merge only remapped Nidoran♀'s own row, missing Nidorino/Nidoking on Nidoran♂'s separate PokéAPI chain — fixed v0.45 in both the spreadsheet (one-time renumber) and the fetcher tool (chain-ID-based merge, applies going forward); true family count confirmed as 540, not 549 (549 was the highest chain ID in use, not a count) or 541 (pre-fix, with Nidoran split)
- `state.trainerUnlocks` had existed as a dead, never-wired-up stub since v0.19 (flagged as such in this doc at the time) and was still being read, always-false, by four live call sites with no live writer anywhere in the code — the map's connection-coloring check, `buildTravelPath()`, the reachability BFS behind the mission-destination picker, and `getMissingItemGatesForLocation()`. Found scoping v0.45's map work (initially only the first was noticed), then swept for and removed from all four once confirmed dead — v0.45, confirmed dead throughout
- `state.formsDiscovered` (v0.45's per-form discovery record) was only ever populated via its one-time pre-v0.45-save backfill, which is correctly skipped for a save that already has the field — meaning a normal reload of an already-v0.45 save never restored it at all, silently reverting to empty for the rest of that session and, once autosave fired, in the save file itself — fixed v0.45.1, `loadGame()` now unconditionally restores the field first; see SAVE_VERSION 31's row for the accompanying self-heal
- `evoMethodLabel()`'s `use-item` branch only ever tried `getItem()` for a numeric `e.item`, so a valid string `itemId` slug (most of `evotree.js`'s pre-existing branched rows, e.g. `"leaf-stone"`) fell through to raw, unformatted display instead of resolving to its real item name — fixed v0.45.2, see "Evolution Item Display" under Evolution Chain Visual
- `applyEvolutionSilent()` (offline/batch processing's counterpart to `checkEvolution()`) carried its own copy of the Path 2 branch filter that was missing the v0.42 `fromFormName`/`requiredGender` restriction entirely — every species with a form-branch in EVO_TREE could randomly evolve into the wrong form's target when the level-up happened offline instead of live; reported live as a base-form Meowth evolving into Perrserker — fixed v0.45.2, see "`fromFormName` and `requiredGender` Branch Restrictions" under Branching Evolutions
- Evolution Chain Visual's per-line list (v0.45) derived which forms to render from which forms had an outgoing edge, silently dropping any non-evolving form entirely rather than gating it by discovery — reported live as Farfetch'd's base form never appearing at all (only its evolving Galarian form's line rendered) — fixed v0.45.3, see "Per-Form Edge Resolution & Discovery Gating" under Evolution Chain Visual
- The Unconfirmed-Predecessor-via-Breeding placeholder (v0.36) never checked whether its own root was actually discovered, so a species whose evolution was confirmed without ever personally owning the pre-evolution itself (branch confirmed via testing, base species never caught) rendered a redundant, nonsensical second leading "?" — reported live on Cubone — fixed v0.45.3, see "Unconfirmed Predecessor via Breeding"
- Day Care Research Mode's auto-switch (v0.44) let an entire elapsed real-time backlog accumulate on whichever pair was active before ever checking for a switch, and even once a switch fired, allowed at most one per actual function call regardless of how much real time that call covered — a browser-throttled backgrounded tab could report a large total egg count concentrated on very few distinct species instead of the many a live, unthrottled session would have produced. Reported live: 32 eggs collected, only ~8 families newly researched from one idle-offscreen session — fixed v0.45.3, see "Day Care Research Mode"
- `state.researchLog[dexId]` was one shared record across every form of a dexId, but `professorAutoTestEvolutions()` only marked an item "fully tested" once every branch sharing it — across all forms — resolved. A species with the same item split across a base branch and a form-gated branch (e.g. Growlithe: base + Hisuian, both Fire Stone) could confirm the base branch while the Hisuian one stayed permanently unresolvable (no owned Hisuian Growlithe), so the item never reached `testedMethods` even after `confirmedBranches` already had it — `buildEvoMethodsHtml()` builds its ✓ and ? buckets independently, so the item rendered in both at once. Reported live: Growlithe's Fire Stone showing simultaneously Confirmed and Unknown — fixed v0.45.4, see "Research Log — Per-Form Identity"
- Same root cause, different symptom: a branch restricted to a form the player doesn't own (Vulpix's Ice Stone, `fromFormName:'Alolan'`) could never produce a matching candidate, so it could never resolve to either Confirmed or Ruled Out — indistinguishable from "not tested yet," with every other item on the same species correctly reaching one of those two states. Reported live: Vulpix's Ice Stone stuck at `?` with 49/50 other methods Ruled Out — fixed v0.45.4 (per-form research means Ice Stone isn't even in base Vulpix's own branch list, so it's ruled out immediately and cleanly instead)
- `evotree.js` had 3 `use-item` rows using the item's display name instead of its `itemId` slug (Vulpix and Growlithe base rows: `"Fire Stone"` instead of `"fire-stone"`; Graveler base row: `"Link Cable"` instead of `"link-cable"`) — `professorAutoTestEvolutions()` matches by slug only, so these branches were invisible to the auto-test system regardless of any other fix; a new save's base Growlithe could never confirm Fire Stone at all. Data-only, corrected directly in the spreadsheet and `evotree.js` — v0.45.4
- Large saves slowed the whole game: `renderDex()` rebuilt the last-open Dex view every 1-second tick even with the Dex tab hidden, and the Families/All Catches views re-scanned the whole box and `POKEDEX_DATA` per family (~7.5 s per tick on Families at 1,755 boxed Pokémon) — fixed v0.47, see "Render Performance" under Game Loop
- Evolution research tracked methods, not branches: confirming one branch closed its method for sibling branches sharing it, so Tyrogue (3 level branches) could reach "fully researched" with only Hitmonlee found, and the chain's `?` hint vanished on any node once one branch was known (reported on Eevee and Tyrogue) — fixed v0.47
- Confirmed EVO_TREE stone branches showed `?` on their chain arrow instead of the stone's name (slug vs. name mismatch in `isEdgeConfirmed()`) — fixed v0.47, see Evolution Chain Visual
- Species cap released regional forms / Unown letters when a base-form copy triggered the check (pool decided from one side only) — fixed v0.49.1
- Dex Pages Completed only counted each species' base-form page — fixed v0.49.1 (every seen form page, shown completed / seen)
- Live shiny auto-catch never counted at its location (Wander "lowest catches" kept the same target) and skipped the species/shiny cap check; offline did both — fixed v0.50
- Offline wipe recovery never set `aide.wipeRecallLocation`, so the v0.44 no-immediate-gym-rematch block and gym-push avoidance didn't apply during catch-up — fixed v0.50
- Live wipe recovery only healed if the return spot was a heal location (offline always healed), so a wipe back to a non-heal spot wiped again next tick — fixed v0.50
- Offline gym loss with a Wander re-route advanced travel one extra step (live doesn't) — fixed v0.50
- Espurr / Bergmite: the flat `pokedex.js` edge fired ahead of their EVO_TREE branches, so every Espurr became male Meowstic and Hisuian Avalugg could never happen (reachable via cheats) — fixed v0.50
- iPad split-screen slowdown: the Party panel rebuilt every aide section, sprite and party card every tick on every tab — fixed v0.50, see "Render Performance"
- iPad Safari site data grew to ~15 GB over 1–4 days (whole 1.4 MB save rewritten to localStorage every 30 s and on every catch/level-up/evolution) — fixed v0.51, see "Local Save — Per-Record Storage"
- Hide Fully Researched hid families/grid cells whose regional form still had research left (only the base form was checked; seen on Galarian Weezing) — fixed v0.49
- On iPhone, pop-ups capped with `vh` ran under the browser's bottom bar; the mission screen's Cancel/Dispatch couldn't be tapped (page sprang back on release) — fixed v0.48.1, see "Pop-up Sizing on Phones"
- Wander could target and route through undiscovered locations, so a new game's first pick could be far off-map, and a wipe sent the aide back toward the same unreachable target forever (Diglett's Cave / Route 18 reports) — fixed v0.48, see "Wander v0.48"
- Google sign-in failed in iPhone Chrome ("missing initial state") because the sign-in handler lived on a different site than the game — fixed v0.47.1, see Save System & Cloud Save
- Total Sightings ("Seen") counted every live catch twice and skipped offline encounters that didn't end in a catch — found by the v0.52 regression run; fixed v0.52 (one count per encounter, both paths; see Stats)
- Shedinja creation recorded no research, no `dexHistory`, and never happened offline, so Nincada's page could never complete — fixed v0.47, see "Same-Method Multi-Branch Completeness" under Evolution Method Rule-Out
- Mission modal disabled a whole method when any one of its rows needed an item the aide lacked (Grass on Routes 12/16 without the Poké Flute, Route 36 without the SquirtBottle) — fixed v0.53.1
- Two gym moves had a power but no type or category, so the battle code dropped them: Misty's tier-8 ace Tentacruel never attacked, Koga's tier-7 Venomoth lost a move — fixed v0.53.2 (Tentacruel: Water Special 100, Poison Physical 75, Ice Special 90, its tier-10 types; Venomoth: Poison Special 60)
- 38 gym and Elite Four moves broke the species' move caps: 19 used a type and category the species can't learn at all (e.g. Blaine's Ponyta/Rapidash with special Psychic moves), 14 were over the species' cap (Brock's tier-5 Omanyte at 200 against 120), 5 were over the 120 ceiling — fixed v0.54 (swapped to a type the species has in the same category, or lowered to the cap; see Gym Building Guide → Move caps)

- Map land picture stayed put while the dots moved whenever the place panel under the map opened, closed or changed height (tapping a place, Day Care, floor list) — fixed v0.56.2 (re-measured on every map-area size change)
- Professor's Findings pop-up had no height cap or scrolling, so a long report pushed "Got it" off the screen; 9 other pop-ups were also missing the v0.48.1 cap — fixed v0.56.2
- Evolution Methods at N/N tested said "Does not evolve" and hid the confirmed methods, even for species that evolve; the Species Card line did the same — fixed v0.56.3, see "Three-Bucket UI on Species Cards" and "Evolution Display Text"
- Evolution method keys showed raw in the Evolution Methods list and on Species Cards (`level`, `friendship-day`, `use-move`) — fixed v0.56.3 (method names)
- Clobbopus could never evolve: its `use-move` row asked for a Dark Special move, and it has no Dark Special slot — fixed v0.56.3 (Dark Physical), see Move-Based Evolution
- Info → Evolution Thresholds said Friendship 225; the game has always used 220 (`FRIENDSHIP_THRESHOLD`) — fixed v0.56.4, see Info Menu
- Encountered At showed raw method keys (`cave`, `rock-smash`, `fish-old`) — fixed v0.56.4, see Species Detail Page
- A brand-new game (before its first reload) had no Custom log filter object — `buildNewGameState()` lacked `logCustomFilters` — so opening the Custom Filter pop-up failed — fixed v0.56.4
- Custom log could not show rare events on their own: new-species lines shared the Catches checkbox with every catch, and Custom only searched the last 200 log lines (rare lines scroll out within minutes; Shiny/Perfect IV/Unicorn catches made while away never reach that log at all) — fixed v0.56.4, see Log Tab "Custom filters reworked"
- Five friendship evolutions could never fire: Budew→Roselia, Riolu→Lucario (Friendship (Day)), Chingling→Chimecho, Snom→Frosmoth (Friendship (Night)) are single-target rows, whose check only knew plain Friendship; Alolan Meowth→Alolan Persian (plain Friendship) is an EVO_TREE row, whose check only knew Day/Night — fixed v0.56.5, see Move/Friendship evolution notes (`isFriendshipMethodMet()`)
- Data files could be older than the page for about 10 minutes after an update — fixed v0.59, see Page and Files Match After an Update
- New places next to visited ones stayed hidden on a save that ran v0.58's one-time step with old files — fixed v0.59, see Discovery
- Regional and other forms showed the regular sprite, and fought with the regular types, in gym and League battles — fixed v0.59, see Move-Picker, Battle-Math, and Display Fixes
- A slow start used up the offline catch-up limit, and a reload right after opening threw the result away — fixed v0.59, see Offline Catch-Up
- Several dungeons could be crossed without their lower floors or the walk back up (Mt. Moon, Ice Path, Granite Cave, Pokémon Mansion, Meteor Falls, Shoal Cave, Hoenn's Victory Road, Mt. Silver) — fixed v0.59, see Split Floors
- Two aides gave every Pokémon double friendship for time away — fixed v0.60, see Offline Friendship Tick Parity
- Your Pokédex showed buttons, and for Alolan Raichu-style catches the card itself, of forms never seen (103 species in today's regions) — fixed v0.60, see Only Forms You've Seen
- While one aide's battle was being watched, the other aide didn't get its town heals — fixed v0.60, see Picking Your Own Moves
- Mega Zygarde showed the base picture, and a Mega with no pre-evolution (Zygarde, Darkrai) drew itself in the Evolution Chain — fixed v0.60

---

## Concept

You are a Pokémon Professor whose lab data was stolen by Team Rocket. You must rebuild your Pokédex from scratch. Carl Oak is your first Lab Aide — he goes into the field, catches Pokémon, and returns findings to you. As your research grows, you attract more aides and funding.

This is a **browser-based idle game**. Everything aides do happens off-screen/simulated. You are in full control of their missions but can set-and-forget for long periods. The ultimate goal is an infinite sandbox — completing the Pokédex, Shinydex, beating gyms with each aide, filling every species page, etc.

There is no survival element. Aides do not need food, sleep, or anything like that. Money is the only resource.

### Role Distinction (SETTLED — do not blur)
- **The Professor** = the player. Performs lab and research actions. Owns the primary (Professor) inventory. Auto-tests evolution items. Triggers manual evolutions.
- **Aides/Trainers** (e.g. Carl Oak) = field agents. Perform catching, traveling, and battling. Own their own per-aide inventory (badges, HMs, Bicycle, Rods, Safari Pass, etc.).
- These roles must never be conflated in code comments, log messages, or UI copy.

---

## Code Style & Commenting (SETTLED)

- **No version-stamp comments in code** — do not write comments like `// v0.16 fix #6:` or `// Change #3:` inside `pokeprof.html`. Version history belongs in git commit messages, not inline.
- **Useful comments only** — v0.60 trimmed the old ones (799 KB → 554 KB, same code token for token). Comments should explain *why* something non-obvious works the way it does, or warn against removing something that looks unnecessary. Example of a good comment: `// Re-link party entries to canonical dex objects — do not remove, JSON parse breaks references`
- **Where version history lives:**
  - What changed and when → git commit messages
  - Why something works the way it does → inline comments (sparingly)
  - Settled design decisions and rules → this document (DESIGN.md)

---

## Tech Stack

- Single-file browser game: `pokeprof.html` contains all game logic, UI, and state
- External JS databases — **as of v0.52 the copies on GitHub `main` are the data source of truth** (Excel and `converter.html` retired; see "Data Pipeline"). `encounters.js` is generated by `tools/encounter_builder.py`; the rest are edited directly:
  - `pokedex.js` — species data
  - `encounters.js` — wild Pokémon tables per location
  - `locations.js` — location definitions
  - `connections.js` — travel graph
  - `mapart.js` — world map drawing (v0.56, generated by the map build — see Map System → World Map Look; not hand-edited)
  - `items.js` — item definitions
  - `evotree.js` — evolution branches
  - `typechart.js` — type effectiveness
  - `info.js` — Info-menu topic/section content (v0.43)
- Dev tools: `tools/encounter_builder.py` + `tools/encounter_config.json` (v0.52 — builds `encounters.js`, see "Wild Encounter Table Rules"), `converter.html` (Excel → JS — retired v0.52, **removed v0.57**), `fetcher.html` (PokéAPI sprite/data fetcher), `tools/map_build.py` (v0.56 — builds `mapart.js`, see Map System → World Map Look), `tools/travel_times.py` (measures travel times from the games' maps, see Measured Travel Times; never writes a game file), `tools/world_map.py` (draws the whole-world picture, and with `--game` makes the new land in `mapart.js`'s format, see World Map Look → World Plan; never writes a game file itself), `MoveFetcher.html` (cross-game learnset fetcher — see "MoveFetcher.html — Cross-Game Learnset Tool" under Trainer Battle System), **for building regions (v0.58, see New Region Playbook):** `tools/region_data.py` (places, links, ships, items), `tools/gym_builder.py` + `tools/gym_config.json` (teams), `tools/region_check.cjs` (is a region finished?), `tools/region_pictures.py` (badges, ribbons, portraits), `tools/phone_shots.py` (screens at phone size), `tools/map_speed.py` (map against the live one), `tools/balance_run.cjs`, `tools/gym_trainers.py` (the trainers before each leader, v0.60); `tools/trim_comments.cjs` (v0.60 — takes comments that only tell history out of `pokeprof.html`, keeps the warnings, and proves the code is the same); `FullFetcher.html` (exists, out of scope for now — see below)
- **Regression Suite (`tests/regression.cjs`, Dec 2026, Jack):** starts the real `pokeprof.html` and checks past fixes and settled rules. Run it once before every pull request that touches the game or its data, on top of the quick check (`.claude/skills/verify/`), never instead of it: `NODE_PATH=/tmp/pokeprof-verify/node_modules node tests/regression.cjs .` (same two libraries as the quick check; takes seconds). Every line must say PASS.
- **Balance run (`tools/balance_run.cjs`, v0.58, Jack):** simulated players start in Kanto, Johto or Hoenn and go for the badges, League and Red; prints how many got there and the median hours. Run it on the live version and the new one when travel times, wild tables, links, money or gyms change: `NODE_PATH=/tmp/pokeprof-verify/node_modules node tools/balance_run.cjs . Hoenn 16 500`. It takes minutes, so ask Jack first.
  - **Every version adds its own tests** — one per change or bug fix, named with the version. A bug-fix test must fail on the version before the fix. Never loosen a test to make it pass; if a settled rule changes, change this document first, then the test.
  - **Not covered:** how screens look (needs a phone-width screenshot), real iPhone behaviour, cloud save, Day Care breeding results, and long-run balance.
- Hosted on GitHub Pages; data changes ship by pull request to `main`, same as code (v0.52)
- Desktop and mobile friendly
- **Firebase (v0.47, optional cloud save only):** Firebase Authentication (Google sign-in) + Cloud Firestore, project `pokeprof-87205`. Loaded lazily from Google's CDN (`https://www.gstatic.com/firebasejs/<pinned version>/…`) via dynamic `import()` only when the cloud-save feature is used — never a `<script>` tag in `<head>`. Version is pinned (never "latest") in `FIREBASE_SDK_VERSION` — 13.2.0 as of v0.47 (confirmed published; the CDN path itself is confirmed on first live sign-in). Changing versions is a one-constant edit. **The game must boot and play fully if Firebase fails to load** (offline, blocked, CDN down) — every Firebase call sits behind the Cloud Save module's own error handling. Analytics is deliberately not loaded. See "Save System & Cloud Save."
- `firestore.rules` (v0.47) — Firestore security rules, kept in the repo as the reference copy and pasted into Firebase console → Firestore → Rules by Jack. The repo copy is the source of truth; the console must match it.

**Canonical current version (SETTLED — v0.45.4, NEW).** GitHub `main` (`snipesmcgeee/pokeprof`) is the source of truth for which version of `pokeprof.html`/`DESIGN.md` is actually current — not whatever copy happens to be sitting in a given chat's uploads. A file delivered in one session/chat is not automatically available to a different session working on this project; if there's any doubt about whether an uploaded or locally-held file is current, check `GAME_VERSION`/`SAVE_VERSION` against `main` before building on it. Surfaced when a Claude Code session investigating a bug report was given a stale local v0.44.4 copy despite v0.45.3 having already shipped and (presumably) been pushed.

**`FullFetcher.html` — family-ID (`familyId`) derivation (SETTLED — v0.45).** `familyId` on every `pokedex.js` row is derived from PokéAPI's own evolution-chain ID, normalized to a contiguous 1–540 range:
- **Nidoran merge:** PokéAPI assigns Nidoran♀'s line chain 12 and Nidoran♂'s line (Nidorino, Nidoking) chain 13 — two chains for one family. The merge (chain 13 → 12) is applied via a single function wherever the tool reads a chain ID, for base and variant rows alike, with no dependency on fetch order or session cache (the pre-v0.45 tool's dexId-keyed merge only fixed Nidoran♂ itself and silently missed Nidorino/Nidoking, and did nothing at all unless Nidoran♀ happened to be fetched earlier in the same session).
- **Contiguous renumbering:** PokéAPI's chain-ID space has 9 permanently empty numbers — 13 (vacated by the Nidoran merge above), 210, 222, 225, 226, 227, 231, 238, 251. A pulled species' `familyId` is `chainId` minus the count of these 9 numbers below it (Nidoran-merge case handled first). This keeps existing families' relative order intact and makes `familyId` land in a contiguous 1–540 range instead of 1–549 with gaps — 540 is the true family count as of v0.45 (verified by an independent structural walk of every evolution edge across all 1,025 species, cross-checked against Jack's pre-existing count).
- **Guards:**
  - **Empty-slot check:** if a pulled species' raw chain ID falls in one of the 9 empty slots above, the row is flagged for manual review instead of silently numbered.
  - **Skipped-ID warning:** after any pull, if the newly-assigned family numbers (541+) aren't contiguous, the tool warns that PokéAPI has retired or skipped a new chain ID.
  - **Load-time self-check:** on page load, the derivation function is checked against fixed anchor pairs (1→1, 13→12, 14→13, 209→208, 211→209, 549→540, 550→541) — a red banner appears if any fail.
- **Maintenance rule:** the list of 9 empty numbers is a constant in the tool; if PokéAPI ever retires or introduces a new chain ID, that number is added to the list by hand — this derivation cannot detect a newly-empty or newly-occupied slot on its own, only the skipped-ID warning's downstream symptom.
- **Limit:** the tool cannot detect PokéAPI renumbering an *existing* chain ID out from under a species already in the sheet — that would surface as a mismatch against Jack's existing data on a re-pull, not as a warning from this logic.

### CRITICAL: External Script Tags (SETTLED — do not omit in rewrites)
- All 10 data files are loaded via **relative path `<script src="filename.js?v=VERSION">` tags in `<head>`** — no CDN, no absolute URLs. **v0.59:** the `?v=` part must equal `GAME_VERSION` on all 10 (see Page and Files Match below).
- They must appear in this order, before the closing `</head>` tag:
  ```html
  <script src="pokedex.js?v=0.60"></script>
  <script src="encounters.js?v=0.60"></script>
  <script src="locations.js?v=0.60"></script>
  <script src="connections.js?v=0.60"></script>
  <script src="mapart.js?v=0.60"></script>
  <script src="typechart.js?v=0.60"></script>
  <script src="evotree.js?v=0.60"></script>
  <script src="items.js?v=0.60"></script>
  <script src="trainers.js?v=0.60"></script>
  <script src="info.js?v=0.60"></script>
  ```
  *(`trainers.js` corrected into this list v0.43 — it was already present in the live `pokeprof.html` `<head>` but had been missing from this doc's listing.)*
- **v0.56:** `mapart.js` joins the list, right after `connections.js`. It is the one file the game survives without — the map falls back to the plain dots-and-lines look — but it must still be included.
- Omitting any of the other 9 causes total game failure: no sprites, no destinations, no encounters. This has happened in rewrites — verify these are present before deploying any rewrite.
- **`formtriggers.js`** (a scrapped feature's empty file) and its tag were removed in v0.57. Not one of the required files.

### Page and Files Match After an Update (v0.59, Jack)
- **Why:** GitHub Pages lets a browser keep each file for about 10 minutes. Right after v0.58 went live, a new page ran with old map and place files, so Hoenn was missing until they expired.
- **Rule:** the version in each data file's address changes with every release, so a new page never uses old files. It is written by hand in the 10 tags; a regression test fails if any differs from `GAME_VERSION`.
- **Any change to a data file needs a new version number,** even a cleanup that changes nothing in play. The quick check (`.claude/skills/verify/check.cjs` → "Version bumped") already fails without one; PR #36 (Dec 29, 2026) changed two data files on v0.58 and would have failed it. Its file-list pattern must accept the `?v=` part.
- **Not covered:** a browser still holding the *old page* can get new files for up to 10 minutes, because the server ignores `?v=`. Tested with v0.57.2's page and v0.58's files: it starts, saves, and updates normally afterwards.
- **Images don't need it:** a changed picture gets a new file name, never the old one. The map's land is in `mapart.js`, which is covered.
- Map "Observed Encounters" showed 0% for anything seen under 0.5% of the time — fixed v0.56.8
- A save that failed to load was replaced by a new game — fixed v0.57, see Save Protection
- Signing in on a new game could overwrite the account's cloud save without asking — fixed v0.57, see Save Protection
- A live catch could be logged at the wrong place (e.g. Bell Tower "Magikarp: 0 seen, 1 caught") when a time-away catch-up moved the aide between the encounter appearing and resolving — fixed v0.56.8

---

## Versioning (SETTLED)

- The `<h1>` tag always shows the current version (e.g. `PokeProf v0.18`)
- Increment the version on every deployed change, data files included (see Page and Files Match After an Update)
- **Release order (v0.59, Jack):** build → tests and checks → **Jack OKs the full What's New wording** → push and pull request. He approves the wording once, at the end, not line by line while the list is being built.
- `SAVE_VERSION` in `pokeprof.html` must be incremented whenever `state` structure changes
- **Current save version: 45** (v0.60; was 44 from v0.59, 43 from v0.58, 42 from v0.56.7, 41 from v0.56.4, 40 from v0.56, 39 from v0.54). *(This line had drifted three times — it read 39 while the code was on 41 since v0.56.4; corrected v0.56.7. Before that — it read 36 while the code was on 38 since v0.52; corrected v0.53. Earlier it read "31 … v0.45.4 requires 32" while the code was already on 33; corrected v0.47.)*

### SAVE_VERSION History

Kept as current-state fact, not changelog — the migration code below still
runs for old saves on load. The **Ordering** column preserves sequencing
dependencies between migrations within one version; where blank, migrations
in that row's Change column are independent of each other.

| Version | SAVE_VERSION | Change | Migration | Ordering |
|---|---|---|---|---|
| v0.19 | →12 | Two-inventory split: `state.professorBag` + per-aide `trainerBag` replace single `state.bag` | Pre-v12 `state.bag` contents migrated per item's `bagType`: `Professor`→`state.professorBag`, `Trainer`→Carl Oak's `trainerBag` | — |
| v0.20 | 12→13 | `nickname`, `evolveBlocked` on Pokémon objects; `researchLog[dexId].abilitiesObserved`; `confirmedBranches` replaces `confirmedMethod`/`confirmedIntoId` | All four run in a single combined pass on load from v12 | — |
| v0.21 | 13→14 | Fishing splits into per-rod-tier sub-methods (`fish-old`/`fish-good`/`fish-super`) | Any `locationMethodPrefs[locId]` entry with bare `'fish'` (in `methods[]` or as a `weights` key) is dropped for that location; fresh defaults recalculate on next visit | — |
| v0.22 | 14 (no change) | — | — | — |
| v0.23 | 14→15 | `equippedMoves[]` (4 `{type,category,power}` slots) on Pokémon objects | Each existing Pokémon gets one default move on load: type1 slot (random Phys/Spec if both exist) → else type2 → else Normal-Physical fallback; slots 2–4 start empty | — |
| v0.24 | 15→16 | `state.freeSkipsRemaining`; `researchLog[dexId].firstSeen`/`firstCaught` | New saves init `freeSkipsRemaining=50`, existing saves at `0` (onboarding-only). **Load-bearing:** any existing `researchLog` entry → `firstSeen:true`; `firstCaught:true` only if also in `dexHistory` — without this, pre-v0.24 saves false-fire "🎯 Captured" on the next catch of any already-known species | — |
| v0.25 | 16→17 | Badge entries in `aide.trainerBag` (`itemCategory: badge`); per-gym highest-tier tracker (`aide.gymProgress[gymId]`) | Existing saves init both to empty | — |
| v0.26 | 17→18 | `state.daycareSlots`; `state.speciesCap`; one-time `testedMethods` cleanup; `state.autoRepeat` retired | First three migrate in a single combined pass from v17; retiring a field needs no backfill | — |
| v0.27 | 18 (no change) | — | — | — |
| v0.28 | 18→19 | Day Care slot reshaped for continuous batch hatching: `eggsQueued` count + `nextReadyAt` anchor replaces single-use `readyAt` | Any slot with legacy `readyAt` converts to `nextReadyAt: readyAt, eggsQueued: 0` | — |
| v0.30 | 19 (no change) | — | — | — |
| v0.31 | 19→20 | `ivs`, `nature` fields on Pokémon objects | Every existing party/dex Pokémon gets `ivs`/`nature` rolled retroactively (single roll, not the 10× dex-complete advantage — that only applies going forward at creation time), then `recalcStats()` runs; `currentHP` set to the new `maxHP` (full heal) since `maxHP` shifts | — |
| v0.32 | 20 (no change) | — | — | — |
| v0.33 | 20→21 | `p.formName` on every Pokémon object; `state.wanderMode`; `state.significantLog`; `confirmedBranches`/`testedMethods` reset for any item with a real matching branch | All migrate in a single combined pass from v20 | **`p.formName` backfill and the research-log reset must both complete before any subsequent `recalcStats()` call** |
| v0.34 | 21 (no change) | `locationMethodPrefs[locId]` gains additive `knownMethods` field | Degrades gracefully on old saves | — |
| v0.35 | 21→22 | `state.wanderMetric` | Existing saves default to `'encounters'` | — |
| v0.36 | 22→23 | `researchLog[dexId].gendersObserved`; `researchLog[dexId].breedingTested` | Single combined pass from v22 | — |
| v0.37 | 23→24 | `researchLog[dexId].gendersObserved` changes from boolean flags (`{M:true,F:true}`) to running counts (`{M:0,F:0}`) | Best-effort backfill from currently-held `state.dex` individuals only — historical released/evolved-away individuals aren't recoverable | — |
| v0.38 | 24→25 | `state.speciesCapOverrides`; `p.abilitySlot` on every Pokémon object | `speciesCapOverrides` defaults to `{}`; `abilitySlot` backfilled per-individual by matching current ability against current species, re-rolling where no match is found | — |
| v0.39 (base) | 25 (no change) | — | Silph Tower feature fully reverted in v0.39.1 anyway; was itself runtime-only/non-persisted | — |
| v0.39.1 | 25→26 | `state.aides[]` restructure — Carl Oak's singular `party`/`trainerBag`/`currentLocation`/mission-and-travel fields wrapped into `aides[0]` | — | — |
| v0.39.2 | 26 (no change) | Battle-engine/logic fixes only | — | — |
| v0.39.3 | 26→27 | `dex` moved back OUT of `aides[]` into shared `state.dex` | See "Aide Roster & Hiring" | — |
| v0.39.4–v0.39.6 | 27 (no change) | Logic-only fixes | — | — |
| v0.40 | 27→28 | `state.avoidCappedSpecies`; per-aide `expShareActive` | — | — |
| v0.41 | 28 (no change) | New per-location `gymBadgeState` field is additive/degrades-gracefully (same pattern as v0.34's `knownMethods`); `dexSelectedFormName` confirmed transient/unsaved | — | — |
| v0.42 | 28 (no change) | `fromFormName`/`requiredGender` live on static `EVO_TREE` data, not `state`; Shedinja reuses existing individual-Pokémon shape | — | — |
| v0.44 | 28→29 | Two new persisted per-aide fields: `researchMode` (boolean, default `false`), `researchPair` (object or `null`, default `null`) | See "Day Care Research Mode" | — |
| v0.44 | 29→30 | `state.gymBattleDefaultPreference` (boolean, default `false`) | See "Gym Battle Default Question" under Onboarding | — |
| v0.45 | 30→31 | Per-species-and-form ownership record (`state.formsDiscovered` or equivalent, keyed by dexId+formName, base form included) — powers the Evolution Chain Visual's per-form discovery gating (see below) | A single helper called from every `dexHistory`-increment site backfills it: existing saves seed the base form as discovered for any species with `dexHistory>0`, plus each currently-held individual's own form. Regional/alt forms owned and released or evolved away before v0.45 aren't recoverable — this is a floor derived from present state, not a full history reconstruction. **v0.45.1 fix:** the field was only ever being restored via this backfill path, which is (correctly) skipped once a save already has the field — meaning a normal reload of an already-v0.45 save never restored it at all, silently reverting to empty for the rest of that session (and into the save file itself, on the next autosave). `loadGame()` now unconditionally restores `state.formsDiscovered = s.formsDiscovered \|\| {}` first; the backfill trigger is also broadened from "field missing" to "field missing or empty," so a save already damaged by this bug self-heals from `dexHistory` on its next load, the same floor as a genuine pre-v0.45 save | Must run after any `dexHistory`/`dex` migration from earlier rows completes, since it reads both |
| v0.45.4 | 31→32 | `state.researchLog` re-keyed from bare `dexId` to `dexId+'\|'+(formName\|\|'')` — every research field (`confirmedBranches`, `testedMethods`, `evolutionConfirmed`, `abilitiesObserved`, `gendersObserved`, `breedingTested`, `highestLevelObserved`, `firstSeen`, `firstCaught`, `knownSince`) now belongs to one specific form, not the species as a whole. See "Research Log — Per-Form Identity" under Research & Pokédex | Re-keying happens immediately when `researchLog` is read from the save, before any other migration touches it: every existing entry moves to that dexId's base-form key (`formName:null`). There is no way to recover which specific form an old aggregate record actually came from, so this is a deliberate, one-time "start the base form where it left off, any other form you already own starts fresh" choice, not a best-effort reconstruction. Any other form you already own gets a normal empty record, populated on its own next natural trigger (ability/gender backfill sweep, method rule-out sweep, or the Professor auto-test loop) — no separate backfill code needed for that. | Must complete before any of the 4 existing migration blocks that read `researchLog` by key run: v0.20 schema migration, v0.26 item-rule-out cleanup, v0.44 `shed` backfill, and the `data.version<21` confirmation-wipe — all 4 updated to parse the compound key (`split('\|')`) instead of assuming a bare dexId string. The two of these that run unconditionally on every load (v0.26, v0.44) would otherwise silently corrupt every load after the first, since `Number("58\|")` is `NaN` |
| v0.45.5 | 32→33 | `state.locationEncounterLog` re-keyed from bare `dexId` to `dexId+'\|'+(formName\|\|'')`, same convention as the v0.45.4 `researchLog` re-key, needed for Tanoby Ruins' per-letter Unown sightings. See "Wild Encounter Form Resolution" under Research & Pokédex | New `migrateLocationEncounterLogKeys()`, same pattern as `migrateResearchLogKeys()`: every existing `{[dexId]: {seen,caught}}` entry renames to the base-form key `dexId+'\|'` — no data loss, existing seen/caught counts carry over unchanged as that dexId's base-form record. | Must run before the existing v11→v12 flat-count-to-`{seen,caught}` shape migration reads the same object, same ordering constraint `migrateResearchLogKeys()` has relative to its downstream consumers |
| v0.51 | 36→37 | No new fields. Marks the move of the local save from one `localStorage` string to per-record IndexedDB (see "Local Save — Per-Record Storage") | None to the data. Storage migration runs at boot after `loadGame()`: records written, read back and compared before switching | Storage migration runs after all data migrations and offline catch-up |
| v0.52 | 37→38 | One-time cleanup: HM Fly removed from `items.js` (it never did anything). New additive field `dexListPrefs` (All Catches/Species sort, direction, filters) | Gated on `data.version<38`: every aide's `trainerBag` loses `hm-fly` and `state.funds` gets 100 back per copy (Fly's old price, hardcoded since the item row no longer exists). `dexListPrefs` absent → today's defaults via `applyDexListPrefs()` | After the v0.39.1 aide wrap near the end of `loadGame()`, so every aide's bag is covered, not just Carl Oak's |
| v0.54 | 38→39 | New per-aide field `badgeOrder` (badge `itemId`s in the order that aide earned them) — powers the aide card's first-8 badge row. The Sevii Transit Hub (`seviiTransitHub`) is removed from the data | Gated on `data.version<39`: each aide's `badgeOrder` is filled from the badges it already holds, in gym data order. Any aide standing at, heading to or routing through the hub is moved to Five Island (`fiveIsland`, the nearest stop) with its travel cleared, researching there; the hub is dropped from `discoveredLocations`, `visitedLocations`, `locationEncounterLog` and any saved per-location method choices | Badge order fill and hub cleanup are independent |
| v0.56 | 39→40 | No new fields. Route 10 North ↔ Power Plant now needs Surf | Gated on `data.version<40`: any aide at the Power Plant, or heading to or routing through it, without `hm-surf` in its own bag is moved to Route 10 North (`route10N`) with its travel cleared, researching there; a mission origin or last heal spot at the Power Plant becomes Route 10 North too (a party wipe returns there) | — |
| v0.56.4 | 40→41 | `state.logMilestones` (kept-forever log list); `logCustomFilters.toggles`; log entries gain `kind` and `t` | Gated on `data.version<41`: `toggles` built from the old `categories` (a group that was on starts with all its toggles on); `logMilestones` starts empty — no backfill (Jack). **Load gate:** 40 added to `loadGame()`'s explicit list of accepted versions — every bump must add the previous version there, or every save from the version before is refused | — |
| v0.56.7 | 41→42 | Research pages gain `completeLogged` (the "📗 fully researched" line has been written for this page); new kept-forever milestone code `r` | Gated on `data.version<42`: every page already complete (`isDexPageComplete()`) gets `completeLogged:true` and one `['r', name, 0]` milestone row, added in Pokédex order (dex #, then `compareFormNames()`). Time 0 shows "(before v0.56.7)" and sorts below everything with a time. Not added to Condensed or Full. Every later load runs a sweep: any complete page still without `completeLogged` (e.g. completed by a load-time research migration) is logged normally. **Load gate:** 41 added to `loadGame()`'s explicit list of accepted versions | After every research migration (they can complete or reopen pages) and before offline catch-up |
| v0.59 | 43→44 | No new fields. `unionCave1FS` becomes a hidden half; 18 hidden halves and the Safari Zone Gate are new places; ten direct links are replaced by longer paths | Gated on `data.version<44`: `unionCave1FS` records fold into `unionCave`; for each replaced link with both ends visited, the places on its new path are discovered (Hidden Halves → Saves) | Before the every-load reveal |
| v0.60 | 44→45 | `p.holder` holds the aide's `id` instead of its name; new per-aide `gymTrainers` (`{trainerId: how many of that gym's trainers are beaten}`) | Gated on `data.version<45`: every Pokémon's `holder` is set again from the parties themselves (in a party → that aide's `id`, else `null`), so a wrong name can't survive. `gymTrainers` missing → `{}` | After the aide wrap, before the time-away catch-up |
| v0.58 | 42→43 | No new fields. Hoenn, its ships and Bell Tower's two upper places are new links on places a save has already visited | Gated on `data.version<43`: every place next to a visited one is discovered once (discovery only runs on arrival, so an aide parked at Olivine or Ecruteak would never see the new places). **Load gate is now a range:** `loadGame()` accepts any version from 11 to `SAVE_VERSION`. The old hand-kept list had to gain the previous version on every bump, and v0.58 nearly shipped without 42 on it, which would have refused every current save (caught by the regression suite, same trap as v0.45.5) | After `visitedLocations` is restored. **v0.59:** the discovery step no longer checks the version and runs on every load (Discovery) |
| v0.49 | 35→36 | `shinyCap` (default 6), `shinyCapOverrides` (`{}`) | Defaulted on load; no sweep of existing shinies | — |
| v0.48 | 34→35 | `state.visitedLocations` (array of locationIds, like `discoveredLocations`) — powers Wander's unexplored priority | Gated on `data.version<35`: backfill from every aide's `currentLocation`/`lastHealLocation`/`missionOrigin`, every `locationEncounterLog` key, and every discovered location whose neighbours are all discovered. New games start with the starting location. | Independent of the 34 cleanup; runs after the state object is assembled |
| v0.47 | 33→34 | No new fields. One-time `testedMethods` cleanup for Same-Method Multi-Branch Completeness (see that section under Evolution Method Rule-Out) | Gated on `data.version<34`. For every `researchLog` entry: for each non-item method in `testedMethods` (`level`, `friendship`, `friendship-day`, `friendship-night`, `use-move`, `in-party`, `shed`), if that form has at least one real evolution edge using that method (`getFormEvolutionEdges(dexId, formName)`) that is missing from `confirmedBranches`, remove the method from `testedMethods`. Then the Shedinja backfill: if `state.dex` holds any Shedinja, confirm Nincada's `shed` branch and raise `dexHistory[292]` to at least the number held (see "Same-Method Multi-Branch Completeness" → Nincada/Shedinja). Otherwise `confirmedBranches` is never touched. Affected pages (e.g. Tyrogue with only Hitmonlee confirmed) correctly drop back to not-complete. | Must run after `migrateResearchLogKeys()` (needs compound keys) and before the v0.22 load-time rule-out sweep, which must apply the new rule itself so it can't immediately re-add what this removed |

*Previous gap resolved:* the 19→20 bump was v0.31 (IVs/Nature), documented
far downstream under its own feature section rather than here — now folded
into this table as the row above. That scattered-SAVE_VERSION pattern
recurs at least twice more further into the document (Gym System, Same-DexId
Branching Forms); each will get folded into this table as the audit reaches
that section, rather than left as a second source of truth.

---

## Game Loop (SETTLED)

### Tick Intervals
- `gameTick()` fires every 1000ms via `window._gameTickInterval = setInterval(gameTick, 1000)`
- `autoSaveTick()` fires every 1000ms via `window._autoSaveInterval = setInterval(autoSaveTick, 1000)`
- **Both must be set at boot**, after `loadGame()` or `init()` completes — never inside `startMission()` or `confirmMission()`
- `resetGame()` must explicitly clear **both** intervals before reloading:
  ```js
  clearInterval(window._gameTickInterval);
  clearInterval(window._autoSaveInterval);
  ```

### Number Format (SETTLED — v0.56.5, NEW)
- **Commas in every number over 999 (Jack):** `fmtNum()` (e.g. 283,569 catches, catch #117,541, Friendship 2,305, BST 1,372, ×1,951 balls, $1,000,000 prices, +12,345 EXP, damage) and `fmtMoney()` for money with cents (`$59,284.27`, `$1.21/min`). Used for the header money/rate, catch and sighting counters, Dex stats, Species Cards and Species Detail totals, All Catches rows, the Pokémon pop-up, bag and shop counts and prices, map encounter counts, the welcome-back summary, and log lines (catch numbers, EXP, damage, purchases).
- **Pokédex numbers stay plain** (`#1007 Koraidon`), like the games (Jack). Levels, IVs, percentages and HP never reach 1,000.

### Version Display (v0.44.4)
- `const GAME_VERSION` is the single source of truth for the version shown to
  the player — declared once near the top of the script, alongside the other
  top-level constants (`ENC_INTERVAL_OPEN`, `FRIENDSHIP_THRESHOLD`, etc.).
- Set at the same unconditional post-boot point as the tick intervals above
  (after `loadGame()`/`init()` completes either way): `document.title` and the
  header's `#game-version-display` span both render from `GAME_VERSION` there.
- **Bug, fixed v0.44.4:** before this, the `<title>` tag and the header span
  each hardcoded their own copy of the version string independently — nothing
  forced them to agree, and v0.44.3's delivery updated one and missed the
  other. Bumping the version is now a one-line edit to `GAME_VERSION`; the two
  displays cannot drift apart again.
- `incomeTick()` runs unconditionally inside `gameTick()` — income accrues whether or not a mission is active

### Encounter Timing (SETTLED — v0.26 revision)
- **Split into two separate constants (v0.26):** `ENC_INTERVAL_OPEN = 10` (live/foreground — while the app is open) and `ENC_INTERVAL_CLOSED = 30` (offline catch-up, inside `processOfflineTime()`). Previously a single shared `ENC_INTERVAL = 30` drove both.
- **Hybrid transition on close:** the first offline cycle after backgrounding still honors whatever was left on the live 10s countdown (`nextIn = state.nextEncounterIn`); every cycle after that uses the 30s closed interval. This is the existing leftover-value behavior, unchanged by the split — only the two endpoint values changed.
- All live-tick reset points (dispatch, recall, `gameTick()`'s encounter roll, default state init) use `ENC_INTERVAL_OPEN`. Only `processOfflineTime()`'s cycle-counting loop uses `ENC_INTERVAL_CLOSED`.

### Free Onboarding Encounter Skips (SETTLED — v0.24)
- **Goal:** reduce early-game friction from the `ENC_INTERVAL_OPEN` wait to improve new-player retention/hook.
- **New field:** `state.freeSkipsRemaining`. New saves start at `50`. Existing saves migrate in at `0` — **onboarding-only, not retroactive.**
- **Never refills** once exhausted — one-time pool for the life of a save.
- **UI:** while `missionActive && freeSkipsRemaining > 0`, a button reading **"⏭ Skip to Encounter x[N]"** renders below the location/status line on the Party tab.
- **Behavior:** each click sets `state.nextEncounterIn = 0`, forcing the next `gameTick()` to resolve an encounter immediately — identical path to normal timer expiry, full normal ball cost and catch odds apply. Consumes exactly 1 skip per click (single encounter, not a batch resolution). Button disappears once `freeSkipsRemaining` hits 0.

### Income (SETTLED)
- Base rate: $1.00/min, accumulates fractionally each tick
- Scales: +$0.01/min per 100 total catches
- Runs every tick regardless of mission state

### Live/Offline Parity (Implementation Note)
- Per-encounter logic (shiny rolls, potion healing, revives, and anything
  else resolved inside a single encounter) is implemented separately for
  the live path (`resolveEncounterStep()`) and the offline catch-up path
  (`processOfflineTime()`) — they are two independent code paths that do
  **not** share fixes automatically. Any new per-encounter mechanic must
  be explicitly added to both, or it will silently only work live (or
  only offline). See Resolved Bug Index for three past incidents of this
  exact gap (shiny, potion-heal, revive).
- **v0.50 — the four outcome steps that must match on both paths** (checked
  in the v0.50 audit): (1) every catch, shiny auto-catch included,
  increments `locationEncounterLog[loc][key].caught` and calls
  `checkSpeciesCap()`; (2) a party wipe always fully heals at the return
  spot **and** sets `aide.wipeRecallLocation` (live `endMission('faint')`,
  offline wipe block in `processAideOfflineTime()`); a deliberate recall
  still only heals at a heal location; (3) a gym loss that Wander
  re-routes does **not** also advance travel — `runGymEncounterSilent()`
  returns `true` when it re-routed, and the offline loop skips
  `advanceTravelPath()` then, same as live `runGymEncounter()`;
  (4) evolution edge order (see "Per-Form Edge Resolution").
- Accepted difference: offline income uses the catch total from the start
  of the catch-up (income rises 1¢ per 100 catches) — fractions of a cent.

### Render Focus-Guard (SETTLED — v0.41)
- `render()` is a single choke point every tick-driven redraw already
  passes through (as of v0.47 the Dex portion only rebuilds while the Dex
  tab is visible — see "Render Performance" below): if `document.activeElement` is an `INPUT` or
  `TEXTAREA` anywhere in the document, `render()` skips the panel
  rebuild for that tick and returns early. Scoped to `INPUT`/`TEXTAREA`
  only — checkboxes/selects are unaffected and already render once on
  open, never mid-tick.
- Everything upstream of `render()` inside `gameTick()` (encounter rolls,
  travel, income, friendship, evolution testing) still runs normally on
  a skipped tick — only the DOM redraw pauses, and it catches up on the
  next tick once the input loses focus.
- **Implementation Note:** this guard is structural, not tied to any one
  field — it protects any current or future `<input>`/`<textarea>` living
  inside a tick-rebuilt panel without needing a matching guard added per
  render function. Do not add per-panel guards; extend this one instead.
- No `SAVE_VERSION` impact.

### Render Performance (SETTLED — v0.47, NEW)
- **The Dex only rebuilds while its tab is visible.** `renderDex()` always writes the cheap header counter (`#dex-count`, the "N caught" line shown on every tab), then returns immediately unless `#panel-dex` has the `active` class. This gate lives **inside `renderDex()` itself**, not only in `render()`, so all ~28 direct `renderDex()` call sites (level-up, release, evolve, Back, sort/filter changes, etc.) are covered by the one rule. `switchTab('dex')` activates the panel *before* calling `renderDex()`, so opening the tab always shows current data.
- `render()` still calls `renderParty()`, `renderDex()`, and `updateAllAideLocations()` every tick, behind the Focus-Guard above — the Dex half is now a near-free no-op whenever another tab is showing.
- **`POKEDEX_DATA` lookup indexes**, built once at boot (after `pokedex.js` loads, before anything reads them): `(dexId, formName) → first matching row`, `dexId → first null-form row`, `dexId → first row of any form`. `getPokemonEntry(dexId, formName)` reads these instead of scanning the 1,375-row array, and must return **exactly** what the old `.find()` chain returned: (1) if `formName` given, the exact `(dexId, formName)` row; (2) else/otherwise the null-form row; (3) else the first row with that dexId; (4) else `null`. Wherever duplicate rows exist, the **first row in array order wins**, same as `.find()`.
- **Implementation Note:** `POKEDEX_DATA` is static reference data and is never mutated at runtime — that is what makes a build-once index safe. If anything ever starts writing to `POKEDEX_DATA` after boot, the indexes must be rebuilt at that point or lookups will silently return stale rows.
- **Dex views group once per render, not per family.** `renderDexFamilies()`, `renderDexViewAll()`, `renderDexPokedexGrid()`, and the Official-mode Families/Species views build their per-family groupings of `state.dex` / `dexHistory` in a single pass at the top of each render and look rows up through the index, instead of re-filtering the whole box and re-scanning `POKEDEX_DATA` inside a per-family loop. Output (order, counts, filtering, Hide Fully Researched) is unchanged.
- **Baseline that motivated this (v0.46, 1,755-Pokémon box, desktop jsdom; ms per `renderDex()` call, which ran every 1-second tick on every tab):** chooser ~2.5 · Your→Grid ~466 · Your→Families ~7,479 · Your→All Catches ~10,486 · Official→Families ~2,607 · Official→Species ~2,955. Whole `gameTick()` with the Dex on the chooser: ~27–32 ms. The v0.47 test suite re-measures at 200 / 1,755 / 3,500 boxed Pokémon, before/after, Dex visible and hidden.
- `professorAutoTestEvolutions()` is unchanged; it benefits from the faster `getPokemonEntry()` only.
- **v0.48 — All Catches updates in place.** While the All Catches view is open, `renderDexViewAll()` still runs every tick, but only touches the DOM for what changed: it computes the filtered/sorted list first (cheap JS), then (1) if the row order and membership match what's on screen, rewrites only the rows whose displayed values changed (each row carries a small signature of what it shows: name/nickname, rarity badge, types, level, gender, HP, BST, friendship, holder/Day Care status); (2) otherwise rebuilds the list as before. Filters, search, sort and Hide Fully Researched all feed the order check, so any change to them still rebuilds. The row markup itself is unchanged. Each row is stamped with its catch id (`data-view-all-id`); the in-place path only runs if every row on screen carries the expected stamp, so a list another Dex view drew into `#dex-list` in between always triggers a full rebuild.
- **v0.50 — the Party panel draws only while visible, and only what changed.** `renderParty()` returns immediately unless `#panel-party` is `active` and `document.hidden` is false (same gate-inside-the-function rule as `renderDex()`, so every direct call site is covered); `switchTab('party')` activates the panel then calls `renderParty()`, so opening the tab is never stale. When it does draw, the aide-section shell, each sprite row and each party list are written through `setHtmlIfChanged(el, html)`, which caches the exact string last written on the element (`el.__ppHtml`) and skips the write when it matches — an idle tick costs a string compare, not a DOM rebuild and sprite reload. Party cards are built as one string (same markup; the card's click is an inline `onclick="showPokemonDetail(id)"`).
- **Implementation Note:** with write-if-changed, anything that edits these elements directly (outside the builder functions) will **not** be undone on the next tick. All Party-panel changes must go through the builders. A rebuilt parent creates fresh children with no cache, so children always redraw after their parent changes. Live elements the shell holds (`#aide-location-N`, Skip, Battle Gym, mission buttons) are still updated every tick by `updateAideLocationDisplay()`.
- Motivation (1,755 box, TurboMode, desktop): `render()` ~1.3 ms per tick, nearly all `renderParty()` — small on desktop, but on iPad in split screen alongside another game the per-second DOM/sprite churn on a hidden tab was the likely cause of the slowdown. The ~1.4 MB save every 30 s is unchanged this version.
- No `SAVE_VERSION` impact.

---

## Save System & Cloud Save (SETTLED — v0.47, NEW)

### Local Save — Per-Record Storage (SETTLED — v0.51, supersedes the v0.47 localStorage local save)
- **Why:** the v0.47 local save rewrote the whole game (~1.1–1.4 MB of JSON at a 1,755 box) to `localStorage` every 30 s **and** on every catch, level-up, evolution and mission end. On iPad Safari the site's stored data grew to 15.6 GB over 1–4 days and only cleared when Safari restarted (overwritten copies aren't reclaimed until then). Fix: write only what changed, and write it less often.
- **Where:** IndexedDB database `pokeprof`, two object stores:
  - `records` — the live save, one record per piece, each value a **JSON string** (the exact string last written, so change-detection is a string compare): `meta` (`{version, savedAt}`), `core` (every saved field except `dex` and `researchLog`, plus `dexOrder` = record keys of the box in box order and `researchOrder` = research keys in insertion order, so a reassembled save is identical to the old single-file save), `mon:<id>` (one per box Pokémon; a duplicate id gets `mon:<id>#<n>`), `res:<key>` (one per `researchLog` entry).
  - `files` — whole-save strings: `backup` (the one previous save, for Restore previous save) and `pending` (an incoming save waiting to be loaded on the next boot).
- **The saved content is unchanged.** `buildSaveObject()` builds exactly what v0.47–v0.50 wrote (`{version, savedAt, state:{…}}`); the records are just that object split up. Export, Cloud, Restore and every migration in `loadGame()` work on the reassembled object. `loadGame(data)` now takes the parsed object instead of reading storage itself.
- **Writing (`flushSave()`):** build the save object, split it, compare each record's string with the last-written cache, and in **one** IndexedDB transaction put only changed records (plus `meta`, always) and delete records that no longer exist (released Pokémon). A catch writes about 1 KB plus the ~20 KB `core`, not 1.4 MB. One transaction means a save is never half-written. Only one flush runs at a time; a request made during a flush runs right after it.
- **When:**
  - `requestSave()` — automatic events (the old 30 s timer, catches, level-ups, evolutions, mission ends, gym/watched battles) only mark the save dirty. `autoSaveTick()` flushes when dirty **and** 2 minutes have passed since the last flush (`SAVE_FLUSH_MS`).
  - `saveGame()` — the player's own actions (settings, releases, purchases, nicknames, Day Care, moves, export, cloud upload) flush right away.
  - Page hidden (`visibilitychange`) and `pagehide` flush right away. **v0.59:** the save calls the transaction's `commit()` as soon as its writes are queued. Without it a reload killed the page before the save finished, and the save was lost.
  - **v0.59:** offline catch-up saves right away when it finishes (Offline Catch-Up).
  - Worst case after a crash or force-close with no hide event: up to 2 minutes of progress.
- **Boot (now async, `bootGame()`):** the game loop and autosave timers start only after the save has loaded. Order: (1) a `pending` file → load it, rewrite all records from the loaded state, delete `pending`; (2) else `records` → reassemble and load; (3) else the legacy `localStorage['pokeprof_save']` → load it, then migrate (below); (4) else new game. `_bootLocalSavedAt` (cloud newer-save check) is the loaded save's `savedAt`.
- **One-time migration from v0.50 and earlier:** after loading the legacy save, write every record, read them back, reassemble, and compare with `buildSaveObject()` (ignoring `savedAt`). Only if they match exactly does the game switch to IndexedDB; otherwise it stays on localStorage for that session and tries again next boot. A legacy `pokeprof_save_backup` is copied into `files.backup`. **The legacy `localStorage` keys are left untouched (never rewritten) as a frozen fallback and deleted on the first boot of v0.54 or later (including 1.0)** — `versionAtLeast(GAME_VERSION,'0.54')`.
- **Fallback:** if IndexedDB can't be opened (blocked, private mode, very old browser), the game uses the old single `localStorage` save, with the same `requestSave()`/2-minute batching.
- **Replace this device's save (import, cloud load, restore):** validate → store the current save as `files.backup` → store the incoming string as `files.pending` → `window._resetting=true` → reload. Boot step (1) loads it through the normal `loadGame()` migrations and offline catch-up, then writes records. (Replaces writing straight to `SAVE_KEY`.)
- **Reset:** clears `localStorage` and deletes the `pokeprof` database (closing this page's connection first), then reloads.
- **Storage readout** (Save & Cloud screen): "This site's storage on this device", from `navigator.storage.estimate()` where the browser supports it, plus the save's own size. If the iPad growth comes back, this number shows it.
- **Measured at release (1,755 box, jsdom):** 3,000 played ticks with Route 1 catching (≈1 catch per 11 ticks) averaged ~57 KB written per 2-minute flush vs the 1.13 MB full save, so ~1.7 MB/hour vs roughly 500 MB/hour before (30 s timer + a full save per catch). Migration + boot ~140 ms at 1,755 and ~250 ms at 3,500; reboot from records ~100 ms; a one-change flush 1–8 ms.
- **Implementation Note:** never write a whole-save string on a timer or per-event again. Any new saved field goes into `buildSaveObject()` like before; it lands in `core` automatically. If a field ever grows large (thousands of entries), give it its own per-entry records like `dex`/`researchLog`, or every flush rewrites it.

### Local Save — v0.47–v0.50 (historical)
- `saveGame()` wrote plain JSON to `localStorage['pokeprof_save']` every 30 s and on many game events; local saves stayed uncompressed because the hide-tab save had to be synchronous. Replaced in v0.51 (above); the key is now read only once, for migration.

### One Shared "Replace This Device's Save" Path
- v0.51: see "Replace this device's save" above — the incoming save is staged as `files.pending` and loaded on reboot. The rules below (`_resetting`, validation, one backup slot) still apply.
- **Implementation Note:** `window._resetting=true` must be set before the reload. `saveGame()` already returns early on it; without it, the `visibilitychange` hide-save fired during the reload would overwrite the just-written incoming save with the old in-memory state.
- **Validation before anything is overwritten:** parses as JSON; has `state`; `version` is a number within the range `loadGame()` accepts (oldest supported … current `SAVE_VERSION`). A save from a *newer* game version is refused with a message, never written — `loadGame()` would reject it and the player would be left with nothing.
- The backup slot holds exactly one previous save (overwritten each time). A "Restore previous save" button in the Save & Cloud screen swaps it back through the same path.

### Export / Import (no account needed, works offline)
- **Export:** downloads the current save (`JSON.stringify(buildSaveObject())` since v0.51), as `pokeprof-save-YYYY-MM-DD.json` (calls `saveGame()` first so it's current).
- **Import:** file picker → validation above → confirm dialog showing the file's save date → shared replace path.

### Cloud Save — Optional Google Sign-In
- **Entirely opt-in.** Guests never see a sign-in prompt outside the Save & Cloud screen, and play identically to v0.46.
- **Sign-in:** Google provider. Auth persistence is the SDK default (stays signed in on that browser).
- **v0.47.1 — `authDomain` is `snipesmcgeee.github.io`, not `pokeprof-87205.firebaseapp.com`.** With the default authDomain, Google's sign-in handler page lives on a different site from the game; browsers that wall off cross-site storage (confirmed live: iPhone Chrome — "Unable to process request due to missing initial state") break the hand-back. Firebase's documented fix ("self-host the sign-in helper code") puts the handler on the game's own domain.
  - **Where the helper lives:** the separate repo `snipesmcgeee/snipesmcgeee.github.io` (the user-root GitHub Pages site — the handler must be at the domain root, `/__/auth/handler`, which a project site like `/pokeprof/` can't serve). A GitHub Action in that repo (`fetch-auth-helper.yml`) downloads Firebase's helper files from `pokeprof-87205.firebaseapp.com/__/auth/*` and commits them — on demand, monthly, and whenever the workflow changes. Extensionless pages are stored as `.html` (`handler.html`, `iframe.html`, `links.html`) so GitHub Pages serves them as pages; `.nojekyll` is required so GitHub Pages serves the `__` folder at all. `__/firebase/init.json` is only served by Firebase Hosting (not set up for this project), so the workflow writes it from the public web config instead.
  - **Google Cloud:** the OAuth web client's Authorized redirect URIs must include `https://snipesmcgeee.github.io/__/auth/handler`. Firebase Auth's Authorized domains already includes `snipesmcgeee.github.io`.
  - **Flow choice:** `signInWithRedirect` on iOS browsers other than Safari (user agent contains `CriOS`, `FxiOS`, `EdgiOS`, or `OPiOS`) and on an iOS home-screen web app (`navigator.standalone`); `signInWithPopup` everywhere else, falling back to redirect if the popup is blocked or fails with a storage error. Before redirecting, the game saves and sets `localStorage['pokeprof_auth_redirect']`; on the next boot that flag makes the game load Firebase and call `getRedirectResult()` (guests still never load Firebase). The redirect returns to the same page; offline catch-up covers the seconds away.
  - **Clearer failure message:** if sign-in still fails because the browser blocks it, the panel says so in plain words and points to Safari or Export/Import, instead of showing Google's raw error.
  - Other projects on the same Firebase setup pattern (Living Dex) are unaffected — each has its own Firebase project and authDomain.
- **Firestore layout, per user:** `saves/{uid}` — metadata doc: `savedAt` (ms, the save's own timestamp), `uploadedAt` (server timestamp), `saveVersion`, `gameVersion`, `rawBytes`, `storedBytes`, `encoding` (`'gzip'` or `'none'`), `chunkCount`. `saves/{uid}/chunks/{0..n-1}` — each `{ data: Bytes }`. One batched write per upload (metadata + every chunk), so a save is never half-written.
- **Compression:** the save string is gzipped with the browser's built-in `CompressionStream('gzip')` and stored as Firestore `Bytes` (no base64 inflation). Chunks are cut at **900 KB** each, so the 1 MiB-per-document limit is never hit; at today's save sizes this is almost always a single chunk. If `CompressionStream` isn't available (older browsers), upload uncompressed (`encoding:'none'`) — still chunked, so it still fits.
- **Writes per upload** = 1 + chunk count (normally 2). **Reads per load** = 1 + chunk count; the boot-time newer-save check reads the metadata doc only (1 read).
- **Daily automatic backup:** while signed in, and only after this session's newer-save check has finished (so a device with older progress can't overwrite the cloud before the player has been asked), a check runs once per minute (piggybacking on the existing tick, not a new interval): if 24+ hours have passed since this device's last successful cloud upload, upload now. A browser game cannot run while closed, so in practice this fires within a minute of opening the game on a day it hasn't uploaded yet. Last-upload time and last-known cloud size are kept **device-local** in `localStorage['pokeprof_cloud_meta']`, outside the save file — same pattern as Theming and Dex navigation, no `SAVE_VERSION` impact.
- **Manual buttons:** "Save to Cloud" and "Load from Cloud." Save to Cloud warns first if the cloud copy is newer than this device's local save (another device may have made progress). Load from Cloud shows the cloud save's date and size, then goes through the shared replace path.
- **Newer-save check:** on boot (if already signed in) and right after sign-in, read the metadata doc. If the cloud `savedAt` is newer than this device's save **as it was when the page loaded** (`_bootLocalSavedAt`, captured before any autosave — the live `savedAt` is rewritten to "now" every 30 s and would always look newer) by more than 2 minutes, ask: "A cloud save from [date] is newer than this device's save. Load it?" — **never loads silently.** Declining leaves the local save untouched; the next daily backup will then overwrite the cloud copy, so the prompt says so.
- **Failure handling — local play is never affected:** any Firebase error (quota exhausted `resource-exhausted`, offline, CDN blocked, permission denied) shows a small notice ("Cloud save unavailable — your progress is saved locally") and is otherwise swallowed. After any failed upload (quota or otherwise), automatic uploads wait an hour before retrying; manual buttons stay available. Spark-plan quotas reset at midnight Pacific.
- **Save-size readout** in the Save & Cloud screen: local save size, last cloud upload size (compressed) and date, signed-in account. Lets save growth be seen before it becomes a problem.
- **UI home:** a new "☁️ Save & Cloud" tile in the Info menu, beside "🎨 Display." Holds sign-in/out, the status line, Save/Load cloud, Export/Import, Restore previous save, the size readout, and a one-line privacy note: signing in stores your save under your Google account in Firebase; nothing else is collected.

### Security Rules (`firestore.rules`)
- Each signed-in user can read and write only `saves/{their own uid}` and its `chunks` subcollection; everything else is denied by default.
- Writes are size-bounded in the rules: chunk `data` must be `Bytes` under 1,000,000 bytes, chunk IDs limited to `0`–`9` (caps one user's stored save at ~9 MB and bounds abuse), metadata fields type-checked.
- The Firebase web config in `pokeprof.html` is public by design — the rules are the protection, not the config.

### Quota Math (Spark plan, shared across all players)
- 20,000 writes / 50,000 reads per day. Daily auto-backup ≈ 2 writes per active player per day → ~10,000 daily players before writes are the limit. Only matters if the game grows a lot; the failure mode is "cloud paused until reset," never lost local progress.

### Save Protection (SETTLED — v0.57, NEW)
- **Crash notice.** Global `error` and `unhandledrejection` handlers. Shows one notice: something went wrong, your last save is still on this device, with **Export save** and **Dismiss**. At most one notice every 10 minutes. Firebase/network failures and images that fail to load never trigger it (cloud save has its own messages).
- **Error log.** The last 20 different errors (message, stack, game version, time, repeat count), device-local in `localStorage['pokeprof_error_log']`, never in the save. A **Copy error report** button in Save & Cloud. A repeating error raises its count instead of adding rows — `gameTick()` runs every second, so one bad line would otherwise flood it. Nothing is sent anywhere automatically.
- **Crash during boot.** If `bootGame()` itself fails, the page shows the same notice instead of a dead screen, and Export reads the stored records directly (`exportStoredSave()`), because `state` can't be trusted at that point. Nothing may be written to storage in this state.
- **A save that is there but won't load is never treated as "no save".** Up to v0.56.8, `bootGame()` started a new game whenever `loadGame()` returned false (damaged save, a save from a newer version, or any bug in the load code) and `finishStorageBoot('none')` then cleared the real records. Proven by tests on v0.56.8. Now boot stops with the notice above and `_booted` stays false, which blocks every write. A brought-in save that won't load is dropped, so the next start uses the one that was there.
- **Persistent storage.** Ask once per page load with `navigator.storage.persist()` where it exists, after the save has loaded. Save & Cloud shows whether it was granted. It lowers the risk; it is not a promise from the browser.
- **Backup reminder.** For players not signed in: a small dismissible line when the last Export is more than 14 days old, or there has never been one, and the save has 100+ catches. Dismissing hides it for 14 days. Dates are device-local.
- **Home Screen install.** `manifest.webmanifest` (standalone, `start_url` = `pokeprof.html`, `scope` = `/` so Google's hand-back page at `/__/auth/` stays inside the app), an Apple touch icon, and 192/512 px icons (Jack's pick, Dec 2026: a gold magnifying glass with a walnut handle and a Poké Ball as its lens, on dark navy). The browser tab uses `icon-tab.png`, the same design cropped tighter so it reads at 16 px. v0.60: it also opens without internet (Playing Without Internet).
- **Home Screen App Edges (v0.57.1).** Only in the iPhone/iPad Home Screen app: `navigator.standalone` sets the class `ios-app` on `<html>` before the first paint, and `ios-round` on tall screens (rounded corners). Browsers are unchanged.
  - **Top:** iOS 26 and later blur the top of an installed web app, down to about 40 px below the status bar, unless a solid bar more than 10 px tall is fixed there. `#ios-top-bar` is that bar (12 px, header color; don't go to 10 px or less). It overlaps the header's own top padding; the page started 4 px lower in v0.57.1, and since v0.57.2 the player sets it. **Confirmed on Jack's iPhone (Dec 29, 2026): blur gone**, even though only our inner panels scroll; that was with a 14 px bar and a 14 px gap, which he found a little too much. Don't add an `apple-mobile-web-app-status-bar-style` tag: `black-translucent` keeps the blur whatever the page does, and changing it needs a reinstall.
  - **Bottom:** everything stops short of the screen's bottom edge, in the header color, clear of the corners and swipe bar. The Info button and the crash notice move with it. Was 34 px, then 22 px; since v0.57.2 the player sets it.
  - **Spacing setting (v0.57.2, Jack).** Info → Display → Home Screen App Spacing: − / + for Top and Bottom separately (2 px a tap, the screen moves live), a Blur Bar on/off switch, and Reset Spacing. Shown only in the iPhone/iPad Home Screen app. Stored **per device** in `localStorage['pokeprof_edges']` (`{top,bottom,bar}`), never in the save, because phones differ. `PokeProfEdges` in `<head>` applies it before the first paint through `--edge-top` / `--edge-bottom`.
    - Tall phones: top starts at 0, bottom at 14; bottom can't go under 10 (the curve cuts into "Catches" and the swipe bar gets in the way). Other iPhones and iPads: both start at 0. Both stop at 60.
    - At top 0 the header text overlaps the 12 px bar, so the header's contents are drawn in front of it (`z-index`). The bar itself must stay fixed, solid, full width and on top at 4 px down.
    - **Why the bar stays on by default:** without it the header has to move down about 40 px to clear the blur. The switch is there because Jack wanted players to be able to choose.
- **Bring your save over.** On iPhone a Home Screen app has its own storage, separate from Safari, so the first launch has no save.
  - Launched standalone with no save, the game asks before the New Player Preamble: **Sign in and load my cloud save** · **Import a save file** · **Start a new game**. It says that the Safari game is still safe in Safari.
  - The choice stays pending in `localStorage['pokeprof_transfer_pending']` until one is made or completed. Home Screen sign-in uses a redirect that reloads the page, and by then the placeholder new game counts as a save, so "no save" alone can't be the test.
  - Cloud and file both go through the existing shared replace path.
  - The install tip in Save & Cloud says to back up first, and to stop playing in Safari after moving: the two copies don't sync with each other.
- **Signing in must never overwrite a cloud save without asking.** Before v0.57 the newer-save check only asked when the cloud copy was *newer*. A new game that had been reloaded once (always the case after a redirect sign-in) counted as newer, so nothing was asked and the first automatic backup replaced the real cloud save.
  - Rule: the first time an account is used on a device and that account already has a cloud save, always ask which one to keep, whatever the dates. Show each save's date and size. No upload, automatic or manual, until answered. Which account a device has settled with is stored in `pokeprof_cloud_meta`.
  - An existing player whose device already uploaded to that account counts as settled and isn't asked.
  - One account holds one cloud save. Two games (a real one and a test one) on the same account still overwrite each other; the panel says so.
- No SAVE_VERSION change: every record here is device-local.

### Playing Without Internet (v0.60, Jack)
- **`sw.js`** (a service worker in the repo root) lets the game open without a connection: the page, the 10 data files, the icons and the pictures are kept on the device. Everything already worked from local data once it was open.
- **The internet always comes first.** With a connection, the page and the data files are fetched from the site every time, skipping the browser's own 10-minute copy. The kept copy is used only when the site can't be reached, or hasn't answered in 6 seconds. This must never bring back the old-files problem (Page and Files Match After an Update).
- **A kept version is always whole.** After the game has started, the page asks `sw.js` to keep this version. The files go into a cache named for the version, the page itself last; only then are older versions deleted. So a new page is never kept with old files, and a download that breaks off leaves the old version working.
- **Pictures** never change under the same name (Images), so they're kept the first time they're seen and then read from the device. The rest (about 3 MB) are fetched a few at a time, starting 20 seconds after the game opens, and not when the browser asks to save data.
- **Cloud save waits.** Without a connection nothing is tried or reported; when it comes back, sign-in and the daily backup pick up by themselves. `sw.js` never touches Google or Firebase addresses, or anything outside this site.
- **Turning it off** in an emergency: publish an `sw.js` that deletes its caches and unregisters itself. Deleting the file isn't enough.
- **Not testable here:** the iPhone Home Screen app. Jack checks it after the merge: open it once online, wait a minute, airplane mode, open again.

---

## Travel & Location System (SETTLED)

### Location IDs
- All `locationId` values are **camelCase**: `palletTown`, `route1`, `viridianCity`, `route2S`, `route2N`, `route22`, `route21`, `celadonCity`
- `connections.js` must use exact matching IDs — a case mismatch silently breaks discovery and pathfinding
- Cross-check IDs across `locations.js`, `connections.js`, and `encounters.js` when adding new locations

### Map-Look Data Changes (SETTLED — v0.56)
- **Power Plant needs Surf:** the Power Plant sits across the water from Route 10 North (as in the games), so both directions of Route 10 North ↔ Power Plant get `requiresItem: "hm-surf"`. **Save migration (SAVE_VERSION 40):** an aide standing at the Power Plant (or travelling to or through it) without Surf is moved to Route 10 North and its trip cleared, so no aide is stranded.
- **Place names corrected:** "Seavault Canyon" → "Sevault Canyon" (FireRed's spelling), "TrainerTower" → "Trainer Tower". Display names only; the ids (`seavaultCanyon`, `trainerTower`) stay so saves are unaffected.
- **Map positions:** `mapCol`/`mapRow` change for most Kanto, Johto and Sevii places (World Map Look); dungeon floors get `null` (they share their dungeon's dot). Nothing else reads positions — only `renderMap()`. Ship sailing times are recomputed (Ships).

### travelTime (SETTLED — do not change behavior)
- `travelTime` on a location = how many encounter-cycles it takes to **pass through** that location as a waypoint en route to somewhere else
- It does **NOT** impose a wait when that location IS the destination
- **Example:**
  - Send Carl to Route 1 → arrives instantly, gets encounters every 30s indefinitely
  - Send Carl to Viridian City → passes through Route 1, gets 5 Route 1 encounters along the way, then arrives at Viridian
- Rationale: enforcing travel time for a location you're already going to makes no sense
- Implementation: `arriveAtLocation()` sets `state.travelCyclesRemaining = Math.max(1, travelTime)`. `advanceTravelPath()` decrements it each encounter cycle; when it reaches 0, the next waypoint is entered.
- **v0.58 changes the values:** see Measured Travel Times below.
- **Choosing the values (v0.53):** Kanto/Sevii values were set by eye. New regions use walking distance through the game maps plus named adjustments, checked against Jack's Kanto values — see Johto Region → Travel Times.
- **Ship legs (v0.54):** walking time stays on places. A ship connection also carries its own `travelTime` — the sailing cycles for that leg — and only ship connections do. See "Ships — Sailing Time by Sea Distance" below.

### Measured Travel Times (SETTLED — v0.58, approved by Jack Dec 29, 2026)
- **The rule (Jack): travel time is the time to walk through a place, like a route, and that's true everywhere.** It replaces "1 per floor" for towers and hideouts, the flat 5 (Johto) and 9 (Kanto) for Safari areas, and the Kanto/Sevii numbers set by eye.
- **How it's measured:** the shortest walk through the game's own map between a place's exits, averaged over every pair of exits, every HM and door assumed open. Then 5 steps of grass or cave floor = 1 cycle, 6 of water = 1, 20 of plain ground = 1. A dead end is the walk to its far end × 0.8 (it only counts when a Wandering aide leaves). Rounded, never below 1; a full route at least 2. Same formula as Johto Region → Travel Times. Example: Pokémon Tower 3F, 23 steps between its stairs, 23 ÷ 5 = 4.6 → 5.
- **No wild Pokémon in the game means plain ground,** whatever the tiles look like (Pokémon Tower 1F and 2F stay at 1; Silph Co, Rocket Hideout, Team Rocket HQ).
- **Dungeons whose path loops back** (Mt. Moon, Ice Path, Cerulean Cave, Seafoam Islands, Lost Cave) use the walk needed to get through, floor by floor. Holes aren't used as shortcuts.
- **v0.59:** dungeons were traced again by their real path and every HeartGold/SoulSilver estimate was replaced by a real walk. Numbers in Split Floors, below; they win over older tables.
- **Victory Road counts its boulder puzzles.** They're solved once and stay solved, so each floor is the average of the first trip and later ones: 1F 100 and 31 steps → 13, 2F 148 and 62 → 21, 3F 164 and 10 → 17.
- **Not changed:** towns (1), Pokémon Mansion (its switch doors make the measurement a rough guess), Icefall Cave (Jack's numbers there set the ice rate), and every Johto place already measured in v0.53. Puzzles anywhere but Victory Road aren't counted. *(v0.59: Pokémon Mansion is measured now.)*
- **Bell Tower becomes three places on one dot,** because it measured 44 as one: **Bell Tower 1F-3F** (`bellTower`, keeps its id for saves) 12, **Bell Tower - 4F-6F** (`bellTower4F`) 18, **Bell Tower - 7F-Top** (`bellTowerTop`) 12. They link in a row; the Rainbow Wing gate stays at Ecruteak. Rattata and Gastly are on all three with the same table. **Ho-Oh is only at the top**, 30 cycles up from Ecruteak. Spinda and Chatot stay on 1F-3F. This replaces the v0.53 decision to keep it as one place.
- **Steps, Bell Tower (Crystal):** 1F 23 (plain), 2F 15, 3F 37, 4F 22, 5F 26, 6F 41, 7F 32, 8F 18, 9F 21, roof 10 (plain).
- **Tool:** `python3 tools/travel_times.py --firered PATH` measures Kanto and Sevii (needs a copy of `pret/pokefirered`), including Victory Road's puzzles, and lists every place that differs from `locations.js`. It never writes a game file. Bell Tower and Team Rocket HQ were measured from `pret/pokecrystal`; the Johto Safari areas are estimates from map size. The script behind Hoenn's step counts wasn't kept; the counts are in Hoenn Region → Places.
- **Built v0.58.** Balance rerun: early Kanto got longer on paper, but reaching all 8 badges didn't get slower (Road to v1.0 → Balance run, v0.58).

| Trip (encounters, all items held) | Before | v0.58 |
|---|---|---|
| Pewter → Cerulean | 24 | 41 (v0.59: 66, or 46 with Cut, through Diglett's Cave) |
| Lavender → Pokémon Tower 7F | 6 | 22 |
| Viridian → Indigo Plateau | 69 | 69 |
| Fuchsia → Cinnabar | 70 | 64 |
| Celadon → Fuchsia | 14 | 15 |
| One Island → Summit | 32 | 38 |

### Split Floors — Every Floor by Its Real Path (v0.59, Jack)
- **Rule (Jack): as close to the games as possible.** An aide gets to any floor by the path the games make you take, and each floor's number is only the walk through that floor.
- **A floor whose halves don't connect is two places for travel,** each with its own time. That's how one floor can be passed twice with two different times. **The player only ever sees one floor:** see Hidden Halves, below. Rock Tunnel and Seafoam are older and different: Jack drew their halves as separate spots, their wild tables aren't identical, and they stay separate.
- W, E, N and S in this section are only for telling the halves apart here. The game shows "Mt. Moon - B1F" for both.
- **Never** pile a later floor's walk onto an earlier floor, and never average two halves into one number (both tried and dropped, Dec 31, 2026).
- **The number counts only while an aide passes through.** An aide researching on a floor isn't affected by it.
- **Same way of measuring as v0.58** (Measured Travel Times): shortest walk, grass share, 5 grass or cave = 1, 6 water = 1, 20 plain = 1. Jack looked at a walker that goes out of its way for grass and kept this one (Dec 31, 2026).
- **How they were found:** the real walk to every dungeon floor, traced tile by tile in FireRed, Emerald, Crystal and HeartGold, compared with the route the game's links give.

**Paths and times** (**bold** = hidden half; the half you enter first keeps the old id, so saves, records and aides there are unaffected):

| Dungeon | Path, in order | Total | v0.58 |
|---|---|---|---|
| Mt. Moon | 1F 19, B1FW 7, B2F 25, **B1FE 1** | 52 | 27 |
| Ice Path | 1FW 28, B1FW 12, B2FW 2, B3F 6, **B2FE 3**, **B1FE 7**, **1FE 4** | 62 | 16 |
| Victory Road (Kanto) | 1F 13, 2FW 18, 3F 17, **2FE 3** | 51 | 51 |
| Victory Road (Hoenn) | 1FW 9, B1FE 14, B2F 13, **B1FW 5**, **1FE 12** | 53 | 21 |
| Granite Cave → Steven's Room | 1FE 6, B1FE 1, B2F 12, **B1FW 8**, **1FW 7** | 34 | 6 |
| Pokémon Mansion → B1F | 1FW 4, 2F 8, 3F 2, **1FE 4** | 18 | 11 |
| Meteor Falls → Steven's Cave | 1F 7, 1F Back 3, B1F 6, **1F North 1** | 17 | 7 |
| Meteor Falls → B1F Back | 1F 7, 1F Back 3, B1F 6, **1F Back West 8**, **B1F East 5** | 29 | 16 |
| Shoal Cave → Ice Room | Entrance 16, **Stairs 5**, **Inner 17**, Lower 6 | 44 | 15 |
| Cerulean Cave → B1F | 1F 21, 2F 14, **1FW 1** | 36 | 35 |
| Mt. Silver → Summit (Red) | 1F 5, Mountainside 9, **1F North 12**, 1F Top 36, Top 13, 4F 8 | 83 | 34 |
| Union Cave, Route 32 → 33 | 1F 6, 1FS 6 | 12 | 32 |

**Hidden halves (19).** 18 are new; `unionCave1FS` is an old place folded into `unionCave`.

| Id | Half of | Time | Steps |
|---|---|---|---|
| `mtMoonB1FE` | `mtMoonB1F` | 1 | 6 |
| `icePathB2FE` | `icePathB2F` | 3 | 18, 11 ice |
| `icePathB1FE` | `icePathB1F` | 7 | 28, 8 ice |
| `icePath1FE` | `icePath` | 4 | 18, 6 ice |
| `victoryRoad2FE` | `victoryRoad2F` | 3 | 13 |
| `hoennVictoryRoadB1FW` | `hoennVictoryRoadB1F` | 5 | 24 |
| `hoennVictoryRoad1FE` | `hoennVictoryRoad1F` | 12 | 59 |
| `graniteCaveB1FW` | `graniteCaveB1F` | 8 | 42 |
| `graniteCave1FW` | `graniteCave1F` | 7 | 37 |
| `pokemonMansion1FE` | `pokemonMansion` | 4 | 18 in from the hole, 23 out |
| `meteorFalls1FN` | `meteorFalls1F` | 1 | 3 |
| `meteorFalls1FBackW` | `meteorFalls1FBack` | 8 | 39 |
| `meteorFallsB1FE` | `meteorFallsB1F` | 5 | 28, 17 water |
| `shoalCaveStairs` | `shoalCaveLower` | 5 | 26 |
| `shoalCaveInner` | `shoalCave` | 17 | 83 |
| `ceruleanCave1FW` | `ceruleanCave` | 1 | 4 |
| `mtSilver1FN` | `mtSilver1F` | 12 | 61 |
| `unionCaveB1FN` | `unionCaveB1F` | 8 | 44, 11 water |
| `unionCave1FS` | `unionCave` | 6 | 30 (same wild table, and the two connect directly) |

**Re-timed (ids and names stay):**

| Id | Half measured | Time | Steps |
|---|---|---|---|
| `mtMoon` | all | 19 | 94 |
| `mtMoonB1F` | B1FW | 8 → 7 | 34 |
| `mtMoonB2F` | all | 20 → 25 | 123 to cross; it was a dead end |
| `icePath` | 1FW | 16 → 28 | 97, 18 ice |
| `icePathB1F` | B1FW | 8 → 12 | 34 to the ladder |
| `icePathB2F` | B2FW | 1 → 2 | 18, 14 ice |
| `icePathB3F` | all | 4 → 6 | 18 to cross; it was a dead end |
| `victoryRoad2F` | 2FW | 21 → 18 | first trip 135, later 49 (puzzle average, as before) |
| `hoennVictoryRoad1F` | 1FW | 10 → 9 | 44 |
| `hoennVictoryRoadB1F` | B1FE | 4 → 14 | 68 |
| `hoennVictoryRoadB2F` | all | 7 → 13 | 70, 45 water |
| `graniteCave1F` | 1FE | 6 | 29 |
| `graniteCaveB1F` | B1FE | 1 | 4 |
| `graniteCaveB2F` | all | 5 → 12 | 61 to cross; it was a dead end |
| `pokemonMansion` | 1FW | 11 → 4 | 22 |
| `pokemonMansion2F` | all | 11 → 8 | 41, to the stairs for the hole |
| `pokemonMansion3F` | all | 7 → 2 | 11 |
| `shoalCave` | entrance and first half of the inner room | 10 → 16 | 78 |
| `shoalCaveLower` | lower room | 5 → 6 | 30 |
| `skyPillar3F` | all | 4 → 10 | 3F 36 + 4, 4F 30 + 6 as plain ground (no wild Pokémon). The Mach Bike rides over the cracks |
| `unionCave` | north half; renamed "Union Cave 1F" | 11 → 6 | 60 from Route 32 to Route 33, half each |
| `mtSilver1F` | south half | 13 → 5 | 26 |
| `mtSilverMountainside` | all | 4 → 9 | 87, 39% grass |
| `mtSilver1FTop` | all | 10 → 36 | 181: the floor is a maze |
| `mtSilverTop` | all | 5 → 13 | 99 in five pieces, two of them small caves |
| `mtSilver4F` | all | 7 → 8 | 38 |
| `mtSilver2F`, `mtSilver3F`, `mtSilverSummit` | all | 9, 5, 4 → 5, 1, 1 | dead ends: 30, 9 and 27 to the far end |
| `cliffCave`, `cliffCave2F`, `cliffCaveB1F` | all | 3 each → 1, 2, 2 | 4, 10, 9 |
| `whirlIslandsB3F` | all | 5 → 1 | 4. Whirl Islands keeps Jack's layout (Lugia at the bottom) |
| `route47`, `route48`, `cliffEdgeGate` | all | 5, 3, 4 → 6, 4, 2 | average 73; 35, 15 water; 46 plain |
| `safariZoneRockyBeach` | all | 2 → 3 | 32, a third of it water. The other 11 Johto areas measured 2, as they are |

Pokémon Mansion's floors were Jack's own numbers because of the switch doors; the doors are solved now. Its B1F stays at 11.

**Links**
- **Mt. Moon:** 1F – B1FW – B2F – B1FE – Route 4. B1FW no longer touches Route 4.
- **Ice Path:** Route 44 – 1FW – B1FW – B2FW – (Strength) – B3F – B2FE – B1FE – 1FE – Blackthorn. 1FW no longer touches Blackthorn, and that link's Strength gate goes with it.
- **Victory Road (Kanto):** 2FW – 3F – 2FE – Indigo Plateau. Strength from 3F to 2FE (it was 3F to Indigo Plateau), none back.
- **Victory Road (Hoenn):** 1FW – B1FE – B2F – B1FW – 1FE – Pokémon League. First links as before. B2F – B1FW: Flash both ways. B1FW – 1FE: Strength out, Strength + Flash back.
- **Granite Cave:** 1FE – B1FE – B2F – B1FW – 1FW – Steven's Room, then **1FW → 1FE one way** (a ledge). Flash into B1FW and B2F. Steven's Room no longer touches 1FE. It's the only home of Beldum (about 1 in 134).
- **Pokémon Mansion:** 1FW – 2F – 3F, **3F → 1FE one way** (the hole), 1FE – B1F, **1FE → Cinnabar one way** (the back door). 1FW no longer touches B1F.
- **Meteor Falls:** B1F – 1F North – Steven's Cave (1F no longer touches it). **B1F → 1F Back West one way**, 1F Back West – B1F East, B1F East – B1F Back (Surf), **1F Back West → 1F Back one way** (a ledge). B1F no longer touches B1F Back.
- **Shoal Cave:** Entrance – Stairs – Inner – Lower – (Strength) – Ice Room, and **Lower → Entrance one way** (a ledge).
- **Cerulean Cave:** 1F – 2F – 1FW – B1F.
- **Mt. Silver follows HeartGold/SoulSilver all the way (Jack, Dec 31, 2026);** before, it mixed in Crystal's three rooms. Outside – 1F – (Rock Climb) – Mountainside – 1F North – 1F Top – Top – (Rock Climb) – 4F – (Rock Climb) – Summit. 1F – 2F needs Surf, Waterfall and Rock Climb; 1F – 3F Surf and Waterfall, as before. Removed: 1F – 1F Top and 2F – Top. Top stays one place because every way through crosses all five pieces.
- **Union Cave follows Crystal (Jack, Dec 31, 2026):** 1F – 1FS directly, no gate. 1FS – B1F – (Surf) – B2F is the side trip. B1F is two halves too: 1F – B1FN – (Surf) – Ruins of Alph. Removed: 1F – B1F, B2F – 1FS, and 1F – Ruins of Alph (it moves to B1FN; the map's dotted tunnel looks the same).
- **Route 45 → Route 46 becomes one way (Jack, Dec 31, 2026).** The ledges only go down in Crystal and in HeartGold/SoulSilver (both traced), so nobody walks up from Route 29 to Blackthorn. Left open, aides would skip the real Ice Path (62) through that link (28).
- **Going back, Blackthorn → Route 44 is 28:** down the real ledges of Route 45 and 46, then around by Ecruteak. Ice Path itself is 62 both ways.
- **Mt. Moon has a real way around too:** Pewter → Cerulean is 66 through Mt. Moon, but with Cut aides take Diglett's Cave (46), as the games allow.
- **Aides with Surf and Flash still go around Ice Path,** through Dark Cave (Route 44 → Blackthorn 29), because that way is real in the games and shorter. Without them they cross Ice Path.
- These are the first one-way links.

**Tests:** for every trip in the first table, the game's route is that list and that total, both ways; no route misses a floor; Wander and mission routes work with one-way links; every place can still reach every other with all items; an aide saved partway through one of these dungeons keeps going and arrives.
- **`SAVE_VERSION` 44** (Hidden Halves → Saves).
- **Tools:** `tools/floor_paths.py` traces FireRed, Emerald and Crystal dungeons and compares them with our links; `--doors MAP` times one map door to door (HeartGold too, by map code). Its steps are plain walks: ice floors, switch doors, boulders and cracked floors still need the hand work noted above. `tools/travel_times.py` matches `locations.js` with 0 differences. `tools/region_data.py` writes hidden halves, waypoint-only places and one-way links (`false` as the gate back).

### Hidden Halves and Waypoint-Only Places (v0.59, Jack)
- **Why (Jack):** the mission list stays clean. Places that exist only so an aide walks the right way aren't new areas to explore.
- **Hidden half:** `"partOf": "<floor id>"` in `locations.js`. It has an id, a travel time, links and the floor's name, and nothing else of its own. `floorOf(id)` in `pokeprof.html` gives the floor for any id (the id itself when there's no `partOf`).
- **Rule of thumb:** *moving* uses the half (route, time, gates, where the aide stands). Everything a player *sees or collects* uses the floor.

| Part of the game | What it does |
|---|---|
| Mission list, its counts and sorting | One row per floor. Distance is to the nearest half the aide can reach |
| Picking a floor | The aide goes to the **nearest half** (a tie goes to the main one). Already on either half: it stays |
| Leaving, recall, wipe and repeat | The real path from the half the aide is on. A repeated mission picks the nearest half again |
| Wander | A floor is one target. Standing on either half makes the floor explored. The after-wipe rule compares floors |
| Wild Pokémon, method checkboxes, encounter and catch counts, Encountered At, catch location | The floor's. `encounters.js` has no rows for hidden halves |
| Map | No dot; one row per floor in the floor list, and "here" for an aide on either half. Floor counts leave halves out |
| Names | The floor's name everywhere, trip screens included. Passing a floor twice shows it twice, as in Jack's sketch |
| Log | "Arrived at" as usual, but not when stepping from one half straight into the other. "New area discovered" once per floor |

- **Waypoint-only places:** `"waypointOnly": true`, for a place of its own with no wild Pokémon, shop, heal or gym that only connects two others. Underground Path 5, 6, 7 and 8 (Jack, Dec 31, 2026). Not in the mission list or Wander; still named while an aide walks through. Silph Co and the other story buildings aren't included.
- **Discovery looks through both kinds.** When an aide arrives somewhere, every hidden half or waypoint-only place next to it is discovered, **and so is whatever is next to those**, and so on until a normal place. Without this, Mt. Moon B2F would never reveal Route 4, and Underground Path would never reveal what's at its other end. The every-load reveal (Discovery) uses the same rule.
- **Saves → `SAVE_VERSION` 44.** Runs once, for saves below 44:
  - `unionCave1FS` records are added to `unionCave`: sightings, catches, visited, and its method checkboxes if `unionCave` has none. An aide standing there stays there.
  - For each direct link v0.59 removed (the Links list in Split Floors), if both ends were visited, every place on the new path between them is discovered. Otherwise a player who already crossed Ice Path would see Blackthorn drop off the mission list.
- **Tests:** no hidden half or Underground Path in the mission list, Wander picks, map rows or counts; the list grows only by the Safari Zone Gate; from Blackthorn, "Ice Path 1F" is the near half and from Route 44 the far one; arriving at Mt. Moon B2F reveals Route 4, and at Route 5 reveals Route 6; both halves count to one record; a v0.58 save that crossed every changed dungeon can still reach everything it could before; an aide on a half survives save, reload, cloud and import.

### Measured Travel Times — v0.58 Changes
**Every change (old → new), 111 of 252 places:**
- **Kanto (57 of 103):** `route1` 6→5, `route21` 15→16, `route22` 3→5, `viridianForest` 21→17, `diglettsCaveB1F` 15→30, `route3` 4→7, `route4` 3→6, `mtMoon` 14→19, `mtMoonB1F` 2→8, `mtMoonB2F` 10→20, `route25` 3→4, `ceruleanCave` 11→21, `ceruleanCave2F` 10→14, `ceruleanCaveB1F` 10→20, `route5` 3→2, `undergroundPath5` 1→2, `undergroundPath6` 1→2, `route6` 5→3, `route11` 9→5, `route12` 17→11, `route9` 5→6, `route10N` 2→7, `rockTunnel` 6→10, `rockTunnelB1FE` 7→18, `rockTunnel1FW` 5→7, `rockTunnelB1FW` 6→9, `rockTunnel1FS` 4→9, `route10S` 1→2, `pokemonTower3F` 1→5, `pokemonTower4F` 1→4, `pokemonTower5F` 1→4, `pokemonTower6F` 1→7, `pokemonTower7F` 1→2, `route8` 4→3, `undergroundPath8` 1→2, `undergroundPath7` 1→2, `silphCo` 1→2, `rocketHideout` 17→3, `route14` 6→3, `safariZone1` 9→4, `safariZone2` 9→11, `safariZone3` 9→3, `safariZone4` 9→2, `route16` 2→3, `route20E` 5→9, `route20W` 7→12, `seafoamIslandsW` 1→4, `seafoamIslandsB1FW` 5→6, `seafoamIslandsB2FW` 3→4, `seafoamIslandsB4F` 10→4, `seafoamIslandsB3FE` 7→10, `seafoamIslandsB2FE` 7→1, `seafoamIslandsB1FE` 5→2, `seafoamIslandsE` 9→1, `route23` 19→13, `victoryRoad2F` 18→21, `victoryRoad3F` 16→17.
- **Sevii Islands (36 of 52):** `treasureBeach` 3→5, `kindleRoad` 8→14, `mtEmber` 14→3, `summitPath1F` 3→5, `summitPath2F` 5→13, `summitPath3F` 2→3, `rubyPath` 5→7, `rubyPathB1F` 4→6, `rubyPathB2F` 3→5, `rubyPathB3F` 6→10, `rubyPathB4F` 3→5, `rubyPathB5F` 1→2, `capeBrink` 4→3, `threeIslePort` 2→1, `bondBridge` 12→8, `berryForest` 17→11, `fiveIslandMeadow` 4→8, `memorialPillar` 7→9, `waterLabyrinth` 12→4, `resortGorgeous` 7→8, `lostCave` 22→11, `lostCaveDepths` 5→2, `waterPath` 14→9, `ruinValley` 22→16, `greenPath` 6→4, `patternBush` 18→6, `alteringCave` 6→5, `seavaultCanyon` 14→13, `tanobyRuins` 5→8, `moneanChamber` 1→4, `liptooChamber` 1→4, `weepethChamber` 1→6, `dilfordChamber` 1→4, `scufibChamber` 1→4, `rixyChamber` 1→4, `viapoisChamber` 1→6.
- **Johto (18 of 97):** `bellTower` 9→12, `burnedTower` 2→5, `sproutTower` 3→14, `teamRocketHQ` 1→2, `teamRocketHQB2F` 1→3, `teamRocketHQB3F` 1→2, all 12 Safari Zone areas 5→2.

### Ships — Sailing Time by Sea Distance (SETTLED — v0.54, NEW)
- **Walking stays per place; ships are timed by distance.** A ship connection's `travelTime` in `connections.js` is the sailing time for that leg, in encounter cycles. Ordinary connections keep `travelTime: null`.
- **Ship connections (all need the S.S. Ticket):** S.S. Anne ↔ each Sevii island (One, Two, Three Isle Port, Four, Five, Six, Seven); every island ↔ every other island (direct ferries, 42 rows); S.S. Anne ↔ S.S. Aqua. Boarding links (Vermilion ↔ S.S. Anne, Olivine ↔ S.S. Aqua) stay ordinary links.
- **The Sevii Transit Hub is removed** (v0.54). It had no wild Pokémon; the direct ferries replace it. Saves are moved off it (SAVE_VERSION 39).
- **Boarding:** S.S. Anne and S.S. Aqua `travelTime` 1 (down from 10 and 20) — the sailing is now on the ship leg itself.
- **How distance is measured (computed offline, written into `connections.js`):**
  - The map grid is the world. A square is **land** if a place sits in it or a land road line crosses it; every other square is open sea, including past the map's edges.
  - **Waterways are sea too:** Kanto Routes 19, 20 (East and West) and 21; Johto Routes 40 and 41; Sevii's Water Labyrinth, Resort Gorgeous, Green Path, Outcast Island, Trainer Tower area and Tanoby Ruins (routes whose wild tables are water only — Route 21 counts because its "grass" is seaweed out in the water). Road lines that touch a waterway are sea as well. Not waterways: inland water (Lake of Rage, Dragon's Den) and Cliff Edge Gate (a building).
  - **The S.S. Anne's harbor:** the three squares of the Route 14–15 line just south of Vermilion are open sea — otherwise the S.S. Anne is boxed in by that drawn line.
  - **Ports:** a ship may leave or arrive through its home port's square (S.S. Aqua ↔ Olivine, S.S. Anne ↔ Vermilion).
  - **Shortest path:** straight lines through open squares (any-angle search), never cutting a corner between two land squares.
- **Scale:** Vermilion → Two Island = 10 cycles total (1 to board the S.S. Anne + 9 sailing), so sailing cycles = round(distance × 9 ÷ 10.63), never below 1.
- **Resulting times** (from Vermilion = 1 boarding + sailing): Two 10, Three Isle Port 11, One 14, Five 14, Four 17, Six 17, Seven 18. Vermilion → Olivine 31 (S.S. Anne 1 + sailing 29 + S.S. Aqua 1). Walking that trip takes 92. The S.S. Aqua's computed route runs east: down the Route 40/41 waters past the Whirl Islands, along Johto's south coast and below Kanto's southwest islands to the harbor.

  | Ferry | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
  |---|---|---|---|---|---|---|---|
  | 1 One | – | 6 | 13 | 5 | 10 | 12 | 9 |
  | 2 Two | 6 | – | 7 | 7 | 5 | 8 | 9 |
  | 3 Three Isle Port | 13 | 7 | – | 13 | 6 | 9 | 13 |
  | 4 Four | 5 | 7 | 13 | – | 9 | 10 | 4 |
  | 5 Five | 10 | 5 | 6 | 9 | – | 3 | 8 |
  | 6 Six | 12 | 8 | 9 | 10 | 3 | – | 8 |
  | 7 Seven | 9 | 9 | 13 | 4 | 8 | 8 | – |

- **During a voyage the aide stays at the stop it sailed from**, researching there — the same way the S.S. Anne's old 10 cycles were spent aboard. In code: the sailing cycles are added to the departure stop's wait (`arriveAtLocation()` adds the next leg's sailing time); a voyage straight from the aide's starting spot is a departure wait (`travelPathIndex=-1`), like Wander's redirect.
- **The map drawing is separate** — hand-placed sea lanes for the player (see Map System → Full World Map). The drawing is not the route the math uses, by design (Jack, Dec 2026).
- **Recompute** if a ship stop, a waterway or a coastline place moves.
- **v0.56 recompute (around the drawn coasts):** with a real coastline drawn, open sea is now the drawn sea (land plus a 0.15-square margin), not grid squares. Each ship leaves from its dock — the end of its sea lane — and the shortest path is an any-angle search on a 0.25-square grid. Scale kept: S.S. Anne → Two Island = 9 sailing cycles (Vermilion → Two still 10 in total). New sailing times: S.S. Anne → One 9, Two 9, Three Isle Port 12, Four 12, Five 13, Six 16, Seven 14, S.S. Aqua 22. Island ferries (One/Two/Three/Four/Five/Six/Seven): One–Two 2, One–Three 7, One–Four 2, One–Five 6, One–Six 8, One–Seven 5, Two–Three 5, Two–Four 3, Two–Five 4, Two–Six 7, Two–Seven 5, Three–Four 7, Three–Five 3, Three–Six 5, Three–Seven 7, Four–Five 4, Four–Six 6, Four–Seven 3, Five–Six 3, Five–Seven 4, Six–Seven 4. These replace the v0.54 table above.

### Discovery (SETTLED)
- On arrival at any location, ALL adjacent locations in `CONNECTIONS_DATA` are added to `state.discoveredLocations` — **regardless of `requiresItem`**
- A location with `requiresItem` is still discovered; it just cannot be selected as a mission destination unless the aide has that item in their per-aide inventory
- Map visibility and travel eligibility are separate concerns
- Initial discovery at boot: the start town + everything one step away (free and gated) — Pallet Town, New Bark Town or Littleroot Town
- **Hidden halves and waypoint-only places are looked through (v0.59):** what's beyond them is discovered too. See Hidden Halves and Waypoint-Only Places.
- **New places next to visited ones appear on every load (v0.59, Jack).** `loadGame()` adds every place that a visited place (or an aide's current place) links to, before offline catch-up runs. v0.58 did this once, behind save version 43; a save that ran it with old files (see Page and Files Match) kept the new places hidden until an aide went back next door.
  - Safe to repeat: arriving somewhere already reveals its neighbours, so it adds nothing in an ordinary save (tested with 400 random moves from each start region).
  - Runs for every way in: a normal load, an imported file, Restore, and a cloud save, because they all go through `loadGame()`.
  - A new region or link needs no discovery step of its own.

### Healing Spots (v0.59, Jack)
- **Rule (Jack): a place heals if the games have a Pokémon Center, a PC or a bed to rest in there.** That's why the Day Cares heal: they have a PC, not a Pokémon Center. Towns always heal.
- **Checked against the games' own files (Dec 31, 2026)** for every region: FireRed, Emerald, Crystal and HeartGold/SoulSilver. Hoenn follows the rule everywhere once the Safari Zone Gate is in. The Omega Ruby/Alpha Sapphire-only places (Battle Resort) couldn't be checked.
- **Also counts: anything that heals the team every time you visit.** Pokémon Tower 5F already heals for the purified zone, which is neither a PC nor a bed. One-time story heals don't count (Lance in Team Rocket HQ, Mr. Pokémon's house on Route 30, Professor Birch on Route 101).
- **Four places start healing (approved by Jack, Dec 31, 2026):** `kindleRoad` (Ember Spa), `seavaultCanyon` (the house with the dancing Chansey), `trainerTower` (nurse and PC in the lobby), `silphCo9F` (a woman lets you take a nap). Ember Spa is a building on Kindle Road with no wild Pokémon and no spot on the games' Town Map, so its heal goes on Kindle Road, like a route's Pokémon Center.
- **National Park doesn't heal (Jack, Dec 31, 2026):** in Crystal both of its gate houses have a usable PC, but they're between the Park and Routes 35 and 36, not in it.
- **No place heals that shouldn't.**

### Mission Modal Destinations (SETTLED)
- Shows **all discovered locations that are reachable** from the aide's current position, except hidden halves and waypoint-only places (v0.59)
- Uses `getReachableDiscoveredLocations()` — BFS through `CONNECTIONS_DATA` restricted to `state.discoveredLocations`, respecting `requiresItem` against the aide's per-aide inventory
- If an aide has no valid travel options, the modal shows no destinations
- No location is treated as "always available" — reachability is purely graph-based

### Mission Modal — Region Picker (SETTLED — v0.58, NEW, Jack)
- **The list opens on the region the aide is in** and shows only that region's places. "◀ Regions" goes back to a list of regions, each with how many places the aide can reach there, plus **All regions** (the old full list).
- With only one region reachable, there's no region bar and the list works as before.
- Sorting, level ranges, markers and the pinned buttons apply to whatever region is shown. **Wander isn't limited by it:** Wander still uses every visible place.
- The chosen region isn't saved; the modal goes back to the aide's region each time it opens. Code: `missionRegion`, `missionRegionOf()`, `selectMissionRegion()`, `#dest-region-bar`.
- "From:" now shows the place's name instead of its id.

### Mission Modal — Destination Sorting (SETTLED — v0.21, revised v0.35)
- Four sort buttons appear above the destination list: **Distance**, **Alphabetical**, **Encounters**, **Catches** (v0.35, new).
- **Distance** = sum of `travelTime` for every waypoint in `buildTravelPath(currentLoc, destId)` **strictly before** the destination itself — i.e. it excludes the destination's own `travelTime`, consistent with the settled `travelTime` rule above (a destination's own travel time never delays arrival there). A one-hop destination sorts as distance `0`.
- **Alphabetical** = location display name, A–Z, via `localeCompare(..., {numeric:true})` — a natural sort that treats embedded digit runs as numbers: Route 2 → Route 9 → Route 11 → Route 23.
- **Encounters** = sightings (`seen`) count summed across all species logged at that location, from `state.locationEncounterLog[locId]` — locations never visited sort as `0`.
- **Catches** (v0.35, new) = caught (`caught`) count summed across all species logged at that location, from the same `state.locationEncounterLog[locId]` — new helper `computeLocationCatches(locId)`, sibling to the existing `computeLocationSightings(locId)`. Locations never visited (or never yielding a catch) sort as `0`.
- First click on any of the four buttons sorts **ascending** (Distance: nearest first; Alphabetical: A–Z; Encounters/Catches: fewest first). A second click on the **same** button reverses to descending. Clicking a **different** button resets to ascending for the new criterion.
- Sort state is transient UI-only — not persisted to `state`, not saved. The list has no default sort order when the modal opens; it resets each time.
- No SAVE_VERSION bump (no schema change).
- **v0.28:** while sorted by **Encounters** specifically, locations with zero wild encounter table rows (`buildRouteTable(locId).length===0`) are filtered from the list entirely — these can never contribute a nonzero encounter count and were only cluttering that sort (Day Care, pure shop towns, Indigo Plateau pre-8-badges, etc.). Gym-trainer presence is not considered by this filter — only wild-table rows. **v0.35:** the same filter applies to **Catches** for the same reason. Distance and Alphabetical sorts show the full reachable list, unchanged.

### Mission Modal — Level Range Display (SETTLED — v0.43)
Each destination button's label appends a combined level range, e.g. `Route 1 (Lv 2-7)`, computed via `buildRouteTable(loc, aide.trainerBag)` (already respects rod/item gating) — `Math.min`/`Math.max` across all currently-valid rows' `minLv`/`maxLv`. One combined range across all encounter methods, not broken out per method. Single-level locations show `Lv 5`, not `Lv 5-5`. Locations with zero valid rows show no range. Applies uniformly across all four sort modes; no change to Wander buttons or the map detail panel.

### Mission Modal — Location Markers to Match Map (SETTLED — v0.44)
Each destination button's idle border color is derived the same way `getMapNodeStyle()` derives map node colors: shop-tier `#2ecc71` (green), heal-only `#e63946` (red), shop wins on combined heal+shop locations, routes/other unchanged. Gym locations (any location with a `TRAINERS_DATA` row, `!isGauntlet`, and a `badgeItemId`) show that badge's sprite next to the location name via the existing `BADGE_SPRITE_MAP` (+ emoji fallback) pattern, shown regardless of whether the badge has been earned yet. The existing 2px accent "selected" border still overrides the idle color for the current pick.
- **v0.59:** the borders also match the map rings' shapes: full shop double, basic shop solid, heal-only dotted (Map Rings and Legend).
- **Leader's type next to the badge (v0.56.6, Jack):** a gym destination shows its badge sprite (v0.44, `getGymBadgeItemIdForLocation()`) followed by the leader's type as the same colored type chip the Dex uses (`typeBadgeHtml()`). The type comes from the badge's row in `items.js`, new field `gymType` — the games' types: Boulder Rock, Cascade Water, Thunder Electric, Rainbow Grass, Soul Poison, Marsh Psychic, Volcano Fire, Earth Ground; Zephyr Flying, Hive Bug, Plain Normal, Fog Ghost, Storm Fighting, Mineral Steel, Glacier Ice, Rising Dragon. Indigo Plateau (gauntlet — no badge shown) and Red (no `gymType`) show none (Jack). Display-only, no save change.

### Pop-up Sizing on Phones + Pinned Mission Buttons (SETTLED — v0.48.1, NEW)
- **Bug:** on iPhone browsers, `vh` is measured as if the browser toolbars were hidden, so a pop-up capped at `max-height:90vh` (or 85/80) extended under Safari's/Chrome's bottom bar. On the mission screen that hid **Cancel / Dispatch** — scrolling down revealed them, but the page sprang back on release, so they couldn't be tapped (reported by Jack).
- **Every pop-up panel** (all ~18 `modal.innerHTML` panels: mission, Bag, Info, Save & Cloud, battle/team-order, findings, etc.) now declares its cap twice — `max-height:NNvh;max-height:NNdvh` — so browsers that support the dynamic viewport unit (`dvh`, the part of the screen actually visible) use it, and older browsers ignore it and keep today's `vh` behavior. Each also gets `overscroll-behavior:contain`, so scrolling inside a pop-up never drags the page behind it. Same for the mission screen's inner destination list.
- **Mission screen — Cancel / Dispatch pinned.** The button row is `position:sticky` at the bottom of the mission panel (full-width strip with the panel's own background and a top border), so it's always visible and tappable while the content above it scrolls. Button markup, ids and behavior unchanged.
- **v0.56.2 correction:** 10 pop-ups had in fact been missed — Professor's Findings, the watched-battle screen, the intro, start-region and gym-default questions, the nature-mint notice, the shiny cheat picker, the aide emoji picker, the Dex type picker and the newer-cloud-save prompt. All now carry the same cap, scroll inside and use `overscroll-behavior:contain`; the View All Badges pop-up, which had only the older `vh` cap, got the `dvh` cap too. **Rule for new pop-ups:** every pop-up panel gets the cap; any pop-up with a confirm/close button that can scroll pins that button row at the bottom (`position:sticky`), like Cancel/Dispatch.
- Display-only — no state, no `SAVE_VERSION` impact.

### Mission Modal — "Wander" Mode (SETTLED — v0.33, NEW; bug fixed post-release; revised v0.34, v0.35)
- New mode alongside manual destination selection: the aide continuously travels toward whichever **reachable, discovered, encounter-capable** location currently has the fewest lifetime encounters *or* catches (metric-dependent, see below), re-evaluating on an ongoing basis rather than being dispatched once to a fixed target.
- **New persisted field:** `state.wanderMode` (boolean, default `false`) — folded into the SAVE_VERSION 21 migration already required for other v0.33 schema changes; no additional bump needed for this field alone.
- **v0.35 — two metrics, not one.** The mission modal now shows **two** Wander buttons: "🧭 Wander (lowest encounters)" (the original v0.33 behavior, relabeled for clarity — uses `computeLocationSightings()`) and "🧭 Wander (lowest catches)" (new — uses `computeLocationCatches()`, the same helper backing the new Catches sort above). **New persisted field:** `state.wanderMetric: 'encounters'|'catches'` — set at dispatch to whichever button was pressed, read by `evaluateWanderTarget()` on every re-evaluation so a session keeps re-routing by the same metric it was dispatched with. **Requires SAVE_VERSION 22** (21 → 22); migration: existing saves (all pre-v0.35 Wander sessions were encounter-based) default `wanderMetric` to `'encounters'`.
- **v0.45 — third metric, "🧭 Wander (random)".** `state.wanderMetric` gains a third value, `'random'`. Selection draws uniformly at random from the identical eligible pool the other two metrics use (`getWanderReachableLocations()` filtered to `buildRouteTable(locId,...).length>0`) — no new eligibility rule, no new helper function beyond the random pick itself. Reroll happens on the exact same trigger as the other two metrics (`evaluateWanderTarget()`'s stable-at-destination check) — a mid-journey call is a no-op for Random exactly as it is for Encounters/Catches. **No SAVE_VERSION impact** — `'random'` is just a third valid string for a field that already exists (22, unchanged). **Implementation Note:** the existing redirect-to-self guard (`if(best===aide.missionDestination) return`) is intentionally left in place for Random too, even though a genuinely independent roll could legitimately reroll to the same spot the aide just left — this means Random will sometimes silently keep the current destination on a self-matching roll rather than "restarting" the dwell timer. This is accepted behavior, not a bug: reusing the existing guard was judged not worth a metric-specific carve-out.
- **Shared re-evaluation helper** (`evaluateWanderTarget()`), single implementation called from two places:
  - the top of `gameTick()` (live play, every 1s base tick)
  - inside `processOfflineTime()`'s catch-up loop (every simulated encounter-interval) — offline time actively re-routes too, not just live play, by explicit design decision.
- **Candidate pool** (used both by `evaluateWanderTarget()` and the initial pick in `selectWanderMode()`) is filtered to `buildRouteTable(locId).length>0` — the same live, item-aware filter used for the Encounters sort mode. **Implementation Note:** a location can have real rows in `encounters.js` yet still return 0 from `buildRouteTable()` if every row is currently item-gated (rod/Surf not yet owned) — ranking/tie-break logic must treat that as ineligible, not as a genuine 0-sightings location, or Wander can get permanently stuck (Pallet Town on a new game is the canonical case: fish/surf-only, all item-gated). The current target does not automatically win ties if it has dropped out of this eligible pool.
- **Redirect logic:** only evaluated while the aide is stably at its current destination (`state.travelPath.length===0`) — a redirect never interrupts a journey already in progress. Among eligible locations, if any reachable location other than the current target is *strictly* lower, retargeting begins; a tie keeps the current target (no redirect purely from equal rankings).
- **Departure mechanic (Implementation Note):** a redirect must depart the current location through the normal `travelTime` dwell mechanic (`state.travelCyclesRemaining` set to that location's own `travelTime`, `state.travelPathIndex` set to a `-1` "departure in progress" sentinel until it counts down) — never jump straight to rebuilding `state.travelPath` and calling `arriveAtLocation()` on the new path. Since sightings accumulate wherever the aide currently stands, a location being passed through climbs in ranking the longer the aide dwells there; without the dwell-first departure, Wander can redirect *to the aide's own current spot* and cash it in as a free instant "arrival," skipping travel time indefinitely. `-1` is just a new valid value for the existing `travelPathIndex` number — no `SAVE_VERSION` impact.
- **Mutually exclusive with manual destination selection** for a given mission — choosing Wander replaces the destination picker in the modal. Recalling the mission clears `state.wanderMode` (and `state.wanderMetric`), the same way it already clears `state.missionDestination`; starting a new mission requires re-selecting Wander.
- **Log visibility (metric-aware):** a redirect logs `"🧭 <Aide name> changes course — new lowest-encounter destination: <name>."` when `state.wanderMetric==='encounters'`, or `"...new lowest-catch destination: <name>."` when `'catches'` — live inline, and batched into the offline-return summary when triggered during offline processing.
- **Ignores discovery (SETTLED — v0.43; REVERSED v0.48 — see "Wander v0.48" below):** `getWanderReachableLocations(fromId, trainerBag)` — same BFS as `getReachableDiscoveredLocations`, minus every `state.discoveredLocations` check — is what both `evaluateWanderTarget()` and `selectWanderMode()` use for their candidate pool, via a 4th `buildTravelPath()` param `ignoreDiscovery=false` (default preserves every existing caller; Wander passes `true`). Connection-level `requiresItem` gates (Surf, Cut, Flash, Strength, Bicycle, Silph Scope, Safari Pass, Coin Case, SS Ticket; v0.53 adds Whirlpool, Waterfall, Rock Climb, Rainbow Wing, Johto Safari Pass and two-item gates) still fully apply — only discovery is dropped. Manual "dispatch to a specific location" stays discovery-gated. `arriveAtLocation()`/`advanceTravelPath()` need no changes — arrival-time discovery already fires per-waypoint regardless of how the aide got there.
- **Deterministic tie-break (SETTLED — v0.44):** best-target selection is a 3-key comparison for both metrics: (1) metric count ascending, (2) max level in the area ascending (`Math.max(...buildRouteTable(locId, aide.trainerBag).map(r=>r.maxLv))`), (3) location name alphabetical as final tie-break. Replaces the earlier implicit "ties always keep the current destination" — a tie can now redirect the aide away from their current spot, since leaving adds an encounter/catch at the new location.
- **Stale-destination resolution on wipe recovery (SETTLED — v0.44):** both `endMission()` and `processAideOfflineTime()` resolve the *true* pending destination before deciding whether the aide is "already home" — `(aide.travelPathIndex===-1 && aide.travelPath.length) ? aide.travelPath[aide.travelPath.length-1] : aide.missionDestination` — and collapse `aide.missionDestination` to that resolved value immediately, since a wipe interrupts those plans regardless. Both wipe-recovery rebuild calls to `buildTravelPath()` pass `ignoreDiscovery=true`, matching Wander's own permission model above. **Implementation Note:** two distinct invariants are in play here — (1) any code checking "where is this aide really heading" must resolve through the departure-dwell case (`travelPathIndex===-1`) specially, since `aide.missionDestination` is deliberately left stale during that window (by design, since v0.34); a direct read during a wipe landing in that window reads the old target and wrongly concludes "already home," discarding real progress. (2) a path-rebuild call replacing an interrupted journey must carry the same permission flags as the original call it's replacing — omitting `ignoreDiscovery=true` here meant any wipe while exploring undiscovered territory reset progress to the heal point every time, with each retry just as likely to wipe again before completing. Verified via a 20,000-tick simulation: previously frozen at 2 locations forever with 0 catches; after the fix, 11 unique locations visited, 26 catches, no permanent oscillation.

### Wander v0.48 — Visible-Only Pool, Unexplored Priority, Random Re-Pick (SETTLED — v0.48, supersedes parts of v0.43/v0.44/v0.45 above)
- **Why:** v0.43 let Wander target and route through **undiscovered** locations. On a new game every location sits at 0 encounters, so Wander could pick something far off-map (Diglett's Cave on turn one), route through areas far too strong for the party, wipe, return to the last heal spot, and head for the **same** target again — forever (reported: an aide stuck trying to reach Route 18).
- **Candidate pool (all three metrics):** locations that are **visible and accessible on the map** — `getReachableDiscoveredLocations(currentLoc, trainerBag)`, the same discovered-only, item-gated BFS manual dispatch uses. Every Wander path is built with `buildTravelPath(..., ignoreDiscovery=false)` — Wander never walks through an undiscovered waypoint again. `getWanderReachableLocations()` and the `ignoreDiscovery=true` Wander calls are retired (the `ignoreDiscovery` parameter itself stays on `buildTravelPath()`, default `false`).
- **Encounters & Catches — unexplored first.** New persisted set `state.visitedLocations` (every location the aide has actually stood in, marked in `arriveAtLocation()` and on a new game's starting spot). A location in the pool that is discovered but **not** in `visitedLocations` is **unexplored**. While any unexplored location is in the pool, Wander targets the **nearest** one (fewest connection hops from the aide's current location — v0.54: fewest encounter cycles, see Pathfinding; ties: same max-level-then-name tie-break as v0.44) — **even if it has no wild encounters** (towns, Day Care, etc.), because visiting it is what reveals the next ring of the map. Only when nothing visible is unexplored does Wander fall back to the existing metric logic (lowest encounters / lowest catches, v0.44 3-key tie-break) over the pool filtered to `buildRouteTable(locId).length>0`.
  - Arriving at an unexplored target marks it visited; the next stable-at-destination check (same trigger as before) then picks the next-nearest unexplored location from there, so the map expands outward one ring at a time.
  - **After a wipe — one-pick exclusion (Encounters/Catches).** After recovering at the last heal location, the aide picks again from there instead of resuming toward the same target, and **that one pick may not be the place it was heading to or the place the party wiped**. Later picks are unrestricted, so a hard spot gets retried after the aide has been somewhere else first. If nothing else qualifies, the exclusion is dropped for that pick. *Found in the v0.48 harness run before this rule existed:* a one-Pokémon party targeting Mt. Moon B1F wiped inside Mt. Moon for 46 straight simulated hours while Route 22 (easier, also unexplored) was never tried.
  - **Gym push — level cap reached (Encounters/Catches only).** When the aide's **highest-level** party member is at or above its level cap (`getLevelCap(trainerBag)`, 15 + 10 per badge, max 95 until the Champion), Wander targets the **nearest** visible, reachable location that has a gym the aide can battle (`isGymAccessible()`) and whose badge the aide doesn't hold yet — this overrides the unexplored priority and the metric pick. The aide stays there; gym battles roll passively at a gym city exactly as they already do (v0.40). Highest-level, not lead, by Jack's call: some Pokémon (early Weedle) almost never level because they faint so fast, so waiting for the lowest-level lead to cap could take forever. Earning the badge raises the cap and Wander goes back to normal; EXP banked while capped turns into levels as usual. No visible unbeaten gym → normal exploring continues until one shows up on the map. After a gym wipe, the one-pick exclusion above sends the aide somewhere else first — which is also what lets the v0.44 Post-Wipe Gym Exclusion (no immediate rematch at the wipe-recall spot until the aide leaves) clear — and the following pick brings it back to the gym. Log: `"🧭 <Aide> heads to <city> to challenge the gym — level cap reached."`
    - **Only fights that can still raise the cap (SETTLED — v0.54.1, Jack).** Under 8 badges: any unbeaten gym the aide can battle. At 8+ badges (cap already 95): **the League only** — badges past the 8th don't raise the cap. After the Champion (cap 100 for good): **no gym push at all**. Gym battles in cities where they're switched on still happen as usual, so Johto badges and Red still come in while idle. Before v0.54 this couldn't come up — Kanto had exactly 8 gyms.
    - **Idle-experience players only (Jack, v0.48).** Gym push exists only for saves whose New Player Preamble Gym Battle Default answer was **Yes** (`state.gymBattleDefaultPreference===true`, the "more idle experience" choice). A "No" save never gym-pushes — those players earn badges through the watched Battle Gym button, and Wander keeps exploring/metric-picking at the cap as before.
    - **Only gyms where gym battles are switched on.** Gym push only targets a gym city where the aide would actually roll gym battles — the same rule `pickMethodForLocation()` uses (that location's Gym Battle checkbox if it has been set; otherwise badge already held, or the New Player Preamble's Gym Battle Default). Otherwise an aide would park at a gym that never fights. *Found in testing:* with the default "No", gym push sat at Pewter for 47 hours with zero gym battles. New helper `isGymBattleEnabledAt(locId, trainerBag)`.
    - **Never the post-wipe blocked spot.** Gym push skips the aide's `wipeRecallLocation` (no gym battles there until the aide leaves, v0.44) — otherwise a heal-city gym would hold the aide forever with no fights.
    - **A gym loss counts as a wipe for Wander.** Gym battles heal the party first, and a lost gym battle doesn't faint the party out, so no wipe ever happens. Without this, gym push would just lose to the same gym forever (*found in testing:* 1,250 straight losses in 12 hours). Now any lost gym battle or gauntlet leg, live or offline, runs the same after-wipe re-pick for a Wandering aide (that one pick can't be the gym city), so the aide goes somewhere else and comes back. Helper `wanderAfterGymLoss(idx, silent)`. If the party can't win at its cap, it keeps alternating gym attempts with stops elsewhere until it does (or the player changes the team).
- **Random — re-pick on arrival and on wipe.** Random draws uniformly from the pool filtered to locations that have wild encounters (`buildRouteTable(locId).length>0`) **or** are unexplored — no nearest-first priority, it's random by design. Unexplored no-encounter places (towns) must be included: otherwise, with the visible-only pool, a Random aide could never step into a frontier town, so nothing beyond it would ever be discovered (new game: Route 1 → Viridian City is a town → Random bounces on Route 1 forever). Already-visited no-encounter places stay excluded, since standing there produces nothing. It already re-rolls on the stable-at-destination check (i.e. on arrival); **new:** a party wipe also re-rolls — after recovering at the heal location, a Random aide picks a fresh random target from there instead of resuming toward the old one. Implemented once in a shared helper used by both live `endMission('faint')` and the offline wipe path in `processAideOfflineTime()` (Live/Offline Parity).
- **Initial pick** (`selectWanderMode()`) uses the same rules, so the first destination and every later re-evaluation agree.
- **Land route whenever there is one (SETTLED — v0.56.8, Jack).** For all three metrics, a Wandering aide reaches its target without a boat whenever it can, even when a ferry would be faster; it sails only when no boat-free route is open to that aide right now (discovered places, with the items it holds). When a boat is unavoidable it takes the route with the **fewest sailings**, then the fewest encounters. Boats = every connection with a `travelTime` (S.S. Anne, S.S. Aqua, all Sevii ferries); Surf and every other gate count as land. Applies to the first dispatch, every re-pick and the after-wipe re-pick, live and away. **Only the route changes** — how the target is picked (including "nearest", which still uses normal trip costs) is unchanged, and trips the player picks keep the fastest route, ferries included. Code: `buildTravelPath(..., avoidShips=true)`.
- **Wander skips "all unchecked" places (SETTLED — v0.53.2, Jack).** A location whose Encounter Methods panel has **every wild method unchecked** is never a Wander target, for all three metrics (unexplored-first, lowest-metric and Random picks alike; `isWanderSkipped()` inside `chooseWanderDestination()`). It uses the same reading of the saved checkboxes as `pickMethodForLocation()`: a wild method the aide can use now but that was never offered as a toggle when the panel was last saved (a newly bought rod, Surf) counts as checked, so the place rejoins Wander by itself. Only Wander skips it: passing through, or sending an aide there on purpose, still gives encounters (an all-unchecked panel still rolls every method there, as before). The Gym Battle box doesn't count — gym push has its own rule above. A Repel-style "no encounters here" option is a separate idea for later.
- **Log wording:** an unexplored pick logs `"🧭 <Aide> changes course — exploring: <name>."`; metric picks keep their existing wording.
- **New persisted field → SAVE_VERSION 35.** `state.visitedLocations` is saved as an array (same pattern as `discoveredLocations`). One-time backfill for older saves (`data.version<35`): every aide's current location, last heal location and mission origin; every location with any `locationEncounterLog` entry; and every discovered location whose connection-graph neighbours are all already discovered (it was almost certainly stood in). Worst case of the heuristic is one extra revisit of an old area — harmless.
- **Old saves mid-route through undiscovered territory:** if a wipe-recovery rebuild can't find a discovered-only path, the existing fallback applies (research at the heal location); the next Wander check then picks from the visible pool.

### Travel HUD — Total Encounters to Destination (SETTLED — v0.28)
- The mid-travel HUD text (`'📍 X (→ Dest, N enc left) · Next: ...'`) previously showed only `state.travelCyclesRemaining` — the cycles left in the *current* waypoint only, not the full trip.
- **v0.28 fix:** N now = current waypoint's remaining cycles **+** the full `travelTime` of every waypoint still ahead, **excluding** the destination's own `travelTime` (consistent with the settled `travelTime` rule — a destination's own travel time never delays arrival there). Label wording unchanged.
- Display-only — no `state` schema change.

### Wipe & Return (SETTLED)
- If all party Pokémon faint, the aide returns to **`state.lastHealLocation`** — the most recent location with `heals: true` they passed through
- `lastHealLocation` is updated **only** in `arriveAtLocation()` when the location has `heals: true` — it is never set at mission start or anywhere else
- On recall, the aide also returns to `state.lastHealLocation`
- Auto-heal occurs automatically on arrival at any healing location
- **v0.26:** research now resumes immediately at the heal location after either path, instead of stopping — see "Mission System" for the full Idle State Removal writeup

### Offline Heal-Check Parity (SETTLED — v0.22)
- `checkLocationHeal()` (full-party heal when standing at a `heals:true` location) runs on every simulated encounter cycle inside `processOfflineTime()`, mirroring live `gameTick()` order exactly — an instance of the Live/Offline Parity note above.
- No per-encounter log spam offline — heals tallied silently as `summary.heals`, shown in the offline-return summary banner alongside encounters/catches/wins/income.

### Offline Friendship Tick Parity (SETTLED — v0.38)
- Friendship advances offline via the same rolling `state._friendshipTick` counter live `gameTick()` uses, incremented per offline-loop iteration by that iteration's elapsed time (10s/30s, matching `ENC_INTERVAL_OPEN`/`CLOSED`) — firing +1 friendship per currently-alive party member at each 180-crossing, evaluated at the correct point in simulated time (mirroring live: friendship before that interval's heal/encounter resolution). Any trailing leftover time (loop exits early via `OFFLINE_LOOP_CAP`, or a final partial interval) folds into the same counter using final HP state — same accepted tradeoff the encounter loop already has for that edge case. Another Live/Offline Parity instance — this one is more subtle than a missing call, since a naive single bulk pre-check (gating once on HP evaluated before any offline simulation ran) silently mis-splits friendship between party members who faint/heal at different points in a long offline gap.
- **Accepted granularity difference:** offline advances in 10s/30s chunks rather than live's exact 1-second ticks — intentional, offline can't simulate every second at scale.
- No SAVE_VERSION impact — reuses the existing `state._friendshipTick` field.
- **v0.60 — once per aide, not once for everyone.** Each aide's catch-up run advanced a shared counter and raised every aide's party, so two aides gave double friendship for time away (240 instead of 120 in 6 hours). Each run now keeps its own counter, starting from `state._friendshipTick`, and raises only its own party. The shared counter moves on once, at the end.

---

## Mission System (SETTLED — v0.26 revision: Idle State Removal)

- **Idle no longer exists as a distinct state (v0.26).** Prior to v0.26, a mission would end (going "Idle") on recall or full wipe, and nothing — no wild encounters, no gym encounters, not even friendship ticks — happened again until the player manually started a new mission. As of v0.26, research runs continuously wherever the Aide currently is; there is no stopped/parked state to fall into.
- The "📍 X — Idle" display branch is removed entirely. Location display always shows either "Researching" or "traveling to Y."
- **Current location is now a valid destination.** `getReachableDiscoveredLocations()` previously seeded its BFS `visited` set with the current location before the walk began, permanently excluding it from its own reachable-destination list (bug — see "Pathfinding & Reachability" below). Fixed in v0.26: the current location can be re-selected as a destination, letting the player restart/redirect activity at the same spot they're already standing in.
- **Recall and full-party-wipe both still relocate-heal-resume** at `state.lastHealLocation` — this is unchanged from pre-v0.26 behavior. The only difference is what happens *after*: research resumes immediately at the heal location instead of stopping. Both paths still go through a unified `endMission(reason)` function (`reason` is `'recall'` or `'faint'`), which still always calls `showFindingsReport()`.
- **Auto-repeat is now mandatory, not optional.** The "Auto-repeat on wipe" checkbox is removed from the mission modal — since there's no longer a non-repeating idle state to fall into, relocate-heal-resume is simply what always happens on wipe. `state.autoRepeat` is retired.
- **Party edits and Start Mission are gated on being at a heal location** (`isHealLocation(state.currentLocation)`), replacing the old `missionActive`-based gate. This is a meaningful behavior change, not just a rename: today, idle always happens to coincide with being at a heal location (since `endMission()` force-relocates there) — v0.26 makes that relationship explicit and enforced, rather than incidental. Concretely: `assignToAide()`/`unassignPokemon()` and the Start Mission button both check the new heal-location gate instead of mission status.
- `state.missionDestination` is kept in sync with `state.currentLocation` after every relocate (recall, wipe, or a fresh dispatch), so `atDest`-gated content — including Gym encounters, see "Gym / Trainer Battle System" — continues to roll correctly under continuous research.
- Party order: Pokémon with the **lowest level leads**; fainted Pokémon go to the back; ties broken by inertia
- Party re-sort happens at `getLeadPokemon()` call and at the start of every new mission via `confirmMission()`

### Pathfinding & Reachability (SETTLED — v0.19, revised v0.26, v0.28)
- `buildTravelPath()` restricts its BFS traversal to nodes in `state.discoveredLocations`.
- `getReachableDiscoveredLocations()`'s BFS no longer pre-seeds `visited` with the current location (v0.26) — see "Current location is now a valid destination" above.
- **Implementation Note:** `getReachableDiscoveredLocations()` (which decides what the destination picker shows) and `buildTravelPath()` (which actually walks the path) must apply the identical discovery-gate check on every intermediate node, not just the endpoint — `if(!state.discoveredLocations.has(c.toLocationId)) return false;` alongside the existing `requiresItem` check, in both functions. If the two ever diverge, the picker can offer a destination reachable only through an undiscovered waypoint, which `buildTravelPath()` correctly refuses to walk — the mission confirms but produces an empty path and the aide never moves.
- **Fewest encounters, not fewest stops (v0.54, Jack's call):** `buildTravelPath()` is a cheapest-path search (Dijkstra) over the same gated, discovery-restricted graph. A trip's cost = every waypoint's wait (start free, destination excluded — the travelTime rule) + every ship leg's sailing time. Ties go to fewer stops. `computeMissionDistance()`, the travel HUD (`computeTotalEncLeftToDestination()`) and Wander's nearest-unexplored pick (`getDiscoveredHopDistances()`, now cycle distances) use the same costs. Why: on v0.53's data, fewest stops was 5+ cycles slower than the fastest route on 14,918 of 62,250 trips (9,025 of them by ship — e.g. Olivine → Route 26 sailed to Vermilion and walked back, 92 cycles, against 33 walking). A connection index is built once so the search stays fast.
- **`avoidShips` (v0.56.8):** 5th parameter of `buildTravelPath()`, default `false`. When `true`, each sailing adds `SHIP_AVOID_COST` (1,000,000, far above any whole trip) to the search cost only, so the result is fewest sailings first, then fewest encounters. Real travel time still comes from `locationDwell()` / `shipLegCycles()`. Only Wander passes `true` (`confirmMission()` when Wander is selected, `evaluateWanderTarget()`, `wanderRepickAfterWipe()`).

### Offline Wipe & Auto-Repeat (SETTLED — v0.20, mandatory as of v0.26)
- On a wipe during offline simulation: heal the party at `state.lastHealLocation`, rebuild `state.travelPath` from `lastHealLocation` → the mission destination, reset `travelPathIndex` to 0, set `currentLocation` to `lastHealLocation`, and continue the loop — mirrors live `endMission()`'s relocate-heal-resume path, with no time cost for the heal/redispatch itself.
- This is the *only* behavior since v0.26 — there is no non-repeating branch, since auto-repeat is mandatory (see Mission System above).
- No repeat cap needed — the outer `while(remaining>=nextIn)` loop is already bounded by `secsAway`, so each wipe cycle still consumes real simulated time via `ENC_INTERVAL_CLOSED` ticks.

---

### Offline Catch-Up — 10-Second Limit & Progress Bar (SETTLED — v0.56.4; limit and saving changed v0.59)
- **Replaces the 2,000-encounters-per-aide cap** (`OFFLINE_LOOP_CAP`, v0.33). Measured Dec 2026 in Chrome (2 aides, box ~1,260, species cap 1, nearly every encounter a catch): 2,000 × 2 took ~0.5 s at computer speed and ~2.4 s with the CPU slowed 4× (phone stand-in). At the 30 s offline rate the old cap covered ~16.7 h away.
- **Rule (Jack):** encounters are simulated until the time away is used up or **10 seconds of simulating** have been used (`OFFLINE_TIME_BUDGET_MS = 10000`; 5 seconds until v0.59), whichever comes first — a faster device covers more time away. Money and friendship still count for the whole time away, unchanged.
- **Batches:** the work runs in ~40 ms slices (`OFFLINE_SLICE_MS`) with a yield to the browser between them, so the page never freezes. `runOfflineCatchUp(secsAway, onDone)` serves both real entry points (loading a save, and coming back to the tab). `processOfflineTime(secsAway)` stays as the synchronous form — same limit, no bar — used by tests.
- **Aides take turns by simulated time:** each slice advances whichever aide has simulated the least time so far, so a time limit never starves the second aide (before, aide A ran fully, then aide B). `aidePriorityFlip` still picks who starts. Each step is the unchanged per-encounter body (`makeAideOfflineRun()`), so Live/Offline Parity is untouched.
- **Progress bar:** only if catch-up is still running after ~1 s (`OFFLINE_BAR_AFTER_MS`) — a full-screen overlay "Catching up on time away… N%" that blocks taps until it ends. N = the larger of the simulated-time share and simulating time ÷ 10 s.
- **While it runs:** `gameTick()` does nothing, so live encounters never mix into the simulation. Coming back to the tab while one is running queues that time and runs it right after.
- **Summary line:** when the limit stopped it short, the "Welcome back" summary adds ` · encounters cover <time> of it` (the least-covered aide, as d/h/m). Nothing is added when all of the time was simulated.
- **Time format (v0.56.5, Jack):** "Away for" and "encounters cover" use `formatAwayDuration()`: days, hours, minutes and seconds, e.g. `15h 37m 58s`, `1d 2h 5m 9s`; units that would be zero at the front are left off (never `0d`), under a minute is just seconds. Was `937m 58s`. The banner's counts and money use commas (see "Number Format").
- **Only simulating time counts (v0.59, Jack):** the limit adds up the time spent inside the slices. Before, the clock started when the save loaded and kept running while the phone drew the screen, so a slow start used up the limit: with 12 h away on TurboMode and a slow start, the first open gave 175 encounters and no bar, and a reload gave 7,200. This reverses the choice made around v0.56.4.
- **Saves as soon as it finishes (v0.59, Jack):** `finishOfflineReturn()` calls `saveGame()`, not `requestSave()`. If catch-up ends before `window._booted` is set, the save runs right after boot. Before, the result could wait up to 2 minutes, so reloading threw it away (shinies included) and simulated the same time again. Also reverses a v0.56.4-era choice.
- **The two go together.** Saving right away without the new clock would lock in a short result.
- **How far 10 seconds goes:** Jack's phone did about 7,000 in 5 seconds, so roughly 14,000: about 12 hours with TurboMode and two aides. Longer absences can still be cut short, and the summary line says so.
- **Time not simulated** is handled as the cap was: friendship gets `advanceFriendshipTicks(remaining)` and `aide.nextEncounterIn = max(1, nextIn − remaining)`.

## Encounter Methods (SETTLED — v0.19 implementation pending)

### Method Enum
The full set of valid `encounterMethod` values in `encounters.js` (all six are in use):

| Method | Notes |
|---|---|
| `grass` | Standard land encounters |
| `surf` | Water surface encounters |
| `fish` | Fishing encounters (requires rod in aide inventory). **v0.21: split into three independently-selectable sub-methods in the mission modal** — see "Fishing Rod-Tier Split" below. The underlying `encounterMethod` value in `encounters.js` rows stays `fish`; the split is derived at runtime from each row's `requiresItem`. |
| `cave` | Cave/dungeon encounters |
| `rock-smash` | Rock smash encounters |
| `dive` | Underwater encounters (v0.58), on six Hoenn sea routes: 107, 124, 126, 128, 129, 130. Needs `hm-dive`; its own checkbox in the mission modal, like Surf |

**Purposely left out (Jack, Dec 2026):** `headbutt`, `gift`, `static`, `swarm`, `honey`. Aides find Pokémon by rolling a place's regular encounter table, so one-time or special-trigger encounters don't need their own method. Those Pokémon go in the regular tables instead: starters have a set wild spot, and Snorlax and Sudowoodo need an item to appear (Poké Flute, SquirtBottle). Headbutt-only species in Johto (Aipom, Heracross, Pineco, Exeggcute) can be caught in Kanto or Sevii. These five were listed here as "future-proofing" but never had any rows or code; don't add them back without a new decision.


### `defaultEncounterMethod` (Planned — v0.19)
- A new column `defaultEncounterMethod` on the Locations spreadsheet/`locations.js`
- Specifies the primary method for that location, used for **passthrough waypoints** (both live and offline) and as the pre-selected default in the mission modal on first visit before the player sets a preference
- Most routes: `grass`. Water routes: `surf`. Caves: `cave`.

### `rollEncounter()` — Generalization Required (SETTLED intent, v0.19 fix)
- Currently hardcoded to `grass` only — any row with a non-grass `encounterMethod` is silently excluded
- Must be generalized so any method can fire
- `requiresItem` gate in `buildRouteTable()` must continue to be honored — item-gated methods (e.g. fishing requiring a Rod in the aide's per-aide inventory) remain correctly restricted

### Mission Modal — Method Selection (SETTLED — v0.19, revised v0.34, v0.44.1)
- Mission modal gains **per-location method checkboxes** built from `buildRouteTable()` results for that location — only methods that actually have encounter rows at this location are shown at all
- Methods with encounter rows but whose `requiresItem` the aide doesn't currently own are shown as **disabled** (visible but uncheckable). **v0.53.1:** a method is disabled only when *none* of its rows are open to the aide. A method that mixes open rows with a few item-gated ones (Snorlax needing the Poké Flute on Routes 12/16, Sudowoodo needing the SquirtBottle on Route 36) stays selectable; the gated rows simply don't roll until the aide has the item (`buildRouteTable()` already filtered them). Before v0.53.1 one gated row disabled the whole method.
- Methods with no encounter rows at this location are **invisible entirely** — not shown, not disabled
- Player can optionally assign **relative weights** across checked methods (e.g. 70% fish / 30% grass); if no weights set, defaults to **even split** across all checked methods
- Selection and weights **persist per location** — remembered on return, not re-prompted each mission
- **Default on first visit:** all available (non-disabled) methods checked, evenly distributed
- **Method names (v0.56.5):** the checkboxes use the readable names from Species Detail's Encountered At (`encMethodName()`: Grass, Cave, Surf, Rock Smash, Old Rod, Good Rod, Super Rod). Was the raw keys except for the rods.
- `state.locationMethodPrefs[locId]` gains an additive `knownMethods` field — every available (non-locked) method ever actually offered as a toggle at that location, independent of its checked state. A method missing from `knownMethods` is treated as genuinely new and defaults to checked at render time; a method already in `knownMethods` respects whatever the player last set.
- **Implementation Note (roll-time self-heal, v0.44.1):** the `knownMethods` render-time default above only persists into the saved `prefs.methods` array if the panel actually re-renders and the player interacts with some control on it — Wander routes an aide through and past locations without ever reopening their panels, so a newly-unlocked method could display as checked but never get saved as checked, and `pickMethodForLocation()` would keep reading the stale array forever. Fixed structurally: `pickMethodForLocation()` itself now treats any method available right now but absent from `prefs.knownMethods` as checked by default directly in the roll pool, independent of whether the panel ever re-renders — mirroring the display-side default at the point where it actually matters. A method the player genuinely unchecked (present in `knownMethods` but absent from `methods`) still correctly stays excluded. Both the render-time default and this roll-time self-heal must be kept — the first is what the player sees, the second is what actually fires when they never look.
- In-route resolution is **two-stage**: roll for method first (per player's checked set and weights), then roll within that method's weighted encounter table for the actual Pokémon
- **Encounter method by location role — applies both live and during offline simulation:**
  - **Passthrough waypoints** (locations the aide travels through en route to the destination): always use `defaultEncounterMethod` from `locations.js` — player method preferences are not applied to waypoints
  - **Destination location** (where the aide is stationed): use `state.locationMethodPrefs[locId]` (or `defaultEncounterMethod` if no preference has been set yet for this location)
- Stored in `state.locationMethodPrefs[locationId]` as `{ methods: ['grass','fish'], weights: {'grass':30,'fish':70}, knownMethods: [...] }` — `knownMethods` is additive/degrades gracefully on old saves, no separate SAVE_VERSION bump beyond the field's original introduction.

### Gym Battle — Badge-Aware Default Checkbox (SETTLED — v0.41, NEW)
- **Problem:** the Gym Battle checkbox in the mission modal followed the same generic "all available methods default checked" rule as every other method (see the v0.34 `knownMethods` default above). Since v0.40 made gym eligible for the idle/passive method-selection roll as soon as it's *accessible* (not gated on the badge already being held — see "4. Gym battles available passively/idly at current tier" below), this meant a fresh, unbadged gym defaulted to checked the moment it became reachable — mixing badge-earning attempts into the passive weighted roll by default, with no signal to the player that this was happening.
- **Fix:** Gym Battle's checked state is now computed live from that gym trainer's own badge status via a new `hasGymBadge(trainerId, trainerBag)` helper (mirrors the existing `hasChampionBadge()` pattern) — **unchecked by default while the badge is unearned, checked by default once it's earned.** This is a genuinely live-recomputed default, not a one-time initialization: a new per-location tracking field, `state.locationMethodPrefs[locId].gymBadgeState`, records which badge-state ("earned"/"unearned") the checkbox was last rendered under. On the render immediately after a badge transitions from unearned→earned, the recorded state no longer matches live status — Gym Battle's checked value is recomputed fresh (checked) and `gymBadgeState` updates to match, **overriding whatever the player had manually set beforehand.** Between transitions, manual checks/unchecks behave exactly like every other method (respected, persisted, not reset).
- **Never locked/disabled** — Gym Battle is not in `lockedMethods` before or after this change; the player can manually check it in while unbadged at any time, same as always. Only the *default* value differs.
- **Per-aide** — computed against the specific aide whose mission modal is open (`state.aides[missionModalAideIndex].trainerBag`), same as every other gate in this modal (locked-method checks, forced tier display, etc.).
- No `SAVE_VERSION` bump — `gymBadgeState` is additive and degrades gracefully on old saves (absent field is treated as "no prior render," so the very next render recomputes from live badge status once), same pattern as v0.34's `knownMethods` field above.

### Fishing Rod-Tier Split (SETTLED — v0.21, scoped fix)
- **Problem:** most locations have multiple `fish` rows gated by different rods (`oldRod`/`goodRod`/`superRod` tiers, e.g. Old Rod always yields a guaranteed Lv5 Magikarp). A single `fish` checkbox meant the player couldn't turn off just the Old Rod tier without losing Good/Super Rod encounters too — and separately, `renderMethodPrefs()`'s old locking logic locked the entire `fish` checkbox if *any* rod tier's row was unowned, meaning fishing effectively never unlocked until all three rods were owned.
- **Fix (fishing-specific only — no other method is affected):** in the mission modal, fishing rows render as **three separate checkboxes** — **Old Rod**, **Good Rod**, **Super Rod** — instead of one `fish` checkbox. Each is locked/unlocked independently based on owning that specific rod (`state.trainerBag['oldRod']`, etc.), with no cross-tier interference.
- Internally, each tier is treated as its own selectable/weightable sub-method, keyed `fish-old` / `fish-good` / `fish-super`, derived from each `encounters.js` row's `requiresItem` value. `buildRouteTable()` retains `requiresItem` on its output so `pickMethodForLocation()` and `rollEncounter()` can key on the sub-method.
- All other methods (`grass`, `surf`, `cave`, etc.) are untouched — this is intentionally a scoped, fishing-only fix, not a general "split any multi-item method" mechanism.
- Requires SAVE_VERSION bump — see Versioning section for migration behavior.

### Wild Encounter Table Rules (SETTLED — v0.52)
Every wild table in `encounters.js` is generated by `tools/encounter_builder.py` from the games' own encounter data plus the hand-placed entries in `tools/encounter_config.json`. **Never edit `encounters.js` by hand** — change the config and re-run (`python3 tools/encounter_builder.py`; add `--check` to confirm the file matches a fresh build without writing). These rules are what Jack used by hand for Kanto/Sevii (reverse-engineered and confirmed v0.52), written down so every future region repeats them.

**Sources.** Exact copies of each game's own tables from pret's disassembly/decompilation projects — `pokered`, `pokeyellow`, `pokefirered` for Kanto/Sevii; `pokegold`, `pokecrystal`, `pokeheartgold` for Johto — fetched at the commits pinned in the config. Not PokéAPI (wrong species in 7 of 144 Gold/Silver/Crystal route tables checked; wrong FRLG fishing levels, e.g. Old Rod Magikarp is Lv 5–10) and not Serebii (Gen 1 percentages off by 5–10 points; e.g. Route 1 in Red is Pidgey 50 / Rattata 50, not 55/45). Not PokemonDB either: its Mt. Ember page skips Ruby Path 1F, shifts every floor up one, calls a stairwell room "B4F", lists Rock Smash on Summit Path 1F/3F (no breakable rocks there) and gives wrong Rock Smash levels. Jack's pre-v0.52 Mt. Ember tables matched it line for line.

**Weights.** A species' weight in a table is the sum of its encounter percentage in each of the region's *home games*. The original games each count once; the remake pair counts once together (averaged). Originals deliberately outweigh the remake (Jack's call).
- **Kanto:** Red + Blue + Yellow + ½(FireRed + LeafGreen) → tables total about 400.
- **Sevii Islands:** FireRed + LeafGreen (the only home games) → about 200.
- **Johto:** Gold + Silver + Crystal + ½(HeartGold + SoulSilver) → about 400 (GSC 3 : HGSS 1).
- Only a region's home games count — Kanto ignores the Kanto areas of Gold/Silver/Crystal/HG/SS; Johto ignores later revisits.
- Version exclusives fall out of the sum. Weights are relative within one method's table (the game rolls the method first, then a species within it), so totals don't matter except as the scale added species are placed against.
- Slot odds come from each game's code. Gen 1 grass and Surf: 20/20/15/10/10/10/5/5/4/1 (51/51/39/25/25/25/13/13/11/3 of 256). Gen 1 Old Rod: Magikarp Lv 5. Good Rod: Goldeen/Poliwag 50/50, Lv 10. Red/Blue Super Rod: even split of the map's group; Yellow Super Rod: 40/30/20/10. Gen 1 Old and Good Rod work wherever that version's Super Rod list includes the map (the map has fishable water). Gen 3 land 20/20/10/10/10/10/5/5/4/4/1/1; Surf and Rock Smash 60/30/5/4/1; Old Rod 70/30; Good Rod 60/20/20; Super Rod 40/40/15/4/1. Gold/Silver/Crystal grass 30/30/20/10/5/4/1 per time of day; water 60/30/10; fishing from each fishing group's cumulative thresholds (out of 256), with a "time group" slot giving its day species in the morning and day and its night species at night; Rock Smash 90/10 (Krabby/Shuckle) wherever the map is on the game's rock list. HG/SS land uses the Gen 3 land odds; Surf 60/30/5/4/1; every rod 40/30/15/10/5, with the map's night fish replacing Good Rod slot 4 and Super Rod slot 2 at night; Rock Smash 80/20; Safari Zone areas pick evenly among 10 slots (base tables only — the extra species placed objects attract aren't modelled). (v0.53, read from the HG/SS decompilation's encounter code.)
- A PokeProf location that covers several game maps (Route 21 North/South, Lost Cave rooms 1–10) averages those maps.

**Levels.** Lowest minimum and highest maximum for that species across all the source games in that table.

**Methods and gating.**
- Outdoor walking → `grass`; caves and buildings (towers, mansions, Power Plant, Dojo) → `cave`; plus `surf`, `fish` (rod tier in `requiresItem`) and `rock-smash`.
- `requiresItem` is whatever it takes to reach that patch: the rod tier, `hm-surf`, `hm-rockSmash`; grass only reachable by Surf or Cut gets `hm-surf`/`hm-cut` (Memorial Pillar, Water Path, Three Isle Port, Route 8); special tables use their key item (`pokeFlute`, `coinCase`). Johto adds `hm-whirlpool` (Whirl Islands, Dragon's Den water) and `squirtBottle` (Sudowoodo).
- Sub-areas: each PokeProf sub-area (floors, N/S/E/W) maps to its game map; sub-areas with no data of their own use the parent's map (Route 2 N/S, Seafoam 1F W/E, Rock Tunnel 1F ×3, Diglett's Cave ×3).
- **Floor mapping comes from the game's own map files** (the decomp's `map.json` warps show which room connects to which), never from a website's floor labels. Multi-room dungeons are where aggregator sites go wrong (see Sources).
- **Mt. Ember (settled v0.52).** The game's Ruby Path is 8 rooms: a 6-floor main line (1F → B5F; Strength boulders on B2F and B3F, where PokeProf's Strength gates are) plus two stairwell rooms that loop from B3F back up to 1F. The real B4F (braille room) and B5F (Ruby room) have no wild Pokémon, so PokeProf's B4F uses the B2F_Stairs room's table and B5F the B1F_Stairs room's (both branch off B3F; which goes where is arbitrary — B4F keeps Jack's original table). Summit Path: breakable rocks only on 2F (9) and the mountain's outside (6), so Rock Smash is on Summit Path 2F and Mt. Ember only.
- **Table set = the game's.** Every method table the game has at a spot, none it doesn't (settled v0.52). The builder only builds the location × method tables listed in the config — it never adds a method to a location on its own — so a new region's config must list every game table, and a missing one is a data error. Note the cost when adding one: an aide picks evenly between a location's methods by default, so a new method halves the share of the others unless the player unticks it.

**Added species (config `added`).** Anything not normally caught in the wild gets a regular, low-weight row in a fitting place, so every species stays obtainable without gift/static/trade mechanics (those methods aren't implemented — see Method Enum):
- **Starters, gifts, fossils:** about weight 3 on a 400 table (~0.75%), near where you'd get them — Bulbasaur in Viridian Forest and Route 24, Charmander on Route 24 and in Pokémon Mansion, Squirtle in Seafoam 1F and Vermilion Surf, Eevee on Routes 7–8, Omanyte/Kabuto in Mt. Moon B2F (Aerodactyl 2), Togepi in the Water Labyrinth. Hitmonlee/Hitmonchan 5 each in the Fighting Dojo table.
- **Legendaries and mythicals — tiers (settled Dec 2026 for v0.53; applies to every region and rebalances Kanto).** Each tier has one target: the odds per encounter, with that method, for a species with a single spot, at its static level.
  - Birds and beasts (Articuno, Zapdos, Moltres, Raikou, Entei, Suicune): **1 in 400**.
  - Cover legends (Lugia, Ho-Oh; Mewtwo as Kanto's headline legendary): **1 in 750**.
  - Mythicals (Mew, Celebi): **1 in 5,000**.
  - Spread discount for a species in several spots (odds at each spot): 2–5 spots ×1.2; 6–30 spots ×2; 31+ spots ("everywhere") ×4.
  - Resulting values: Articuno 1 in 400 (Seafoam B4F), Zapdos 1 in 400 (Power Plant), Moltres about 1 in 480 at each of Victory Road 3F, Mt. Ember Summit and Mt. Silver (Jack asked for about 1 in 475), Mewtwo 1 in 750 (Cerulean Cave B1F, Lv 70), Lugia and Ho-Oh 1 in 750, Celebi 1 in 5,000 (Ilex Forest), Mew about 1 in 20,000 on land (unchanged — its per-table values are kept), Raikou/Entei/Suicune about 1 in 800 each per route (about 21 routes; Jack's call after a Random Wander estimate of roughly 3 h live to meet any beast, 8 h for one specific beast).
  - Odds become weights against each table's total, like other added rows. Pre-v0.53 Kanto weights (historical): Zapdos 1, Articuno 1, Moltres 3 (Victory Road 3F) and 2 (Mt. Ember Summit), Mewtwo 2.
  - Not in the tiers: Electrode 5 in the Power Plant; Snorlax (Poké Flute) and Sudowoodo (SquirtBottle) as item-gated grass rows, about 1 in 200 with the item.
- **Trade-only species:** where Let's Go has them in the wild, at Let's Go levels — Mr. Mime (Route 11, Lv 13–18), Jynx (Seafoam), Lapras (Routes 19–20 Surf).
- **Game Corner prizes:** a Coin Case–gated table in the Game Corner. **v0.55:** renamed **Celadon Game Corner** (id `gameCorner` kept; its weights are Jack's original hand-set table). **Goldenrod Game Corner** (`goldenrodGameCorner`, Johto, map spot up-right of Goldenrod above Slowpoke Well B1F, Coin Case gate from Goldenrod) — prizes from the decomp scripts: Gold/Silver Abra 200 coins Lv 10, Ekans (G)/Sandshrew (S) 700 Lv 10, Dratini 2100 Lv 10; Crystal Abra 100 Lv 5, Cubone 800 Lv 15, Wobbuffet 1500 Lv 15; HG/SS Abra 200, Ekans (HG)/Sandshrew (SS) 700, Dratini 2100, all Lv 15. **Rule:** weight = 225 (Celadon's Abra) × Abra's cost ÷ the prize's cost in each version, averaged over Johto's version weights → Abra 225, Ekans 24.11, Sandshrew 24.11, Dratini 16.07, Cubone 7.03, Wobbuffet 3.75 (Abra 75%, Ekans/Sandshrew 8% each, Dratini 5.4%, Cubone 2.4%, Wobbuffet 1.3%). Levels: lowest to highest across versions.
- **Mew:** in every Kanto table, every method, at tiny weights — about 1 in 20,000 on land and Surf, about 1 in 400,000 with the Old Rod; none in Sevii or Johto. The original per-table values are kept exactly. **Except the two Poké Flute (Snorlax) tables on Routes 12 and 16 (v0.53.1, Jack): Mew doesn't need the flute** — it is already on those routes' ordinary grass tables, so its flute copies (weight 0.0001 each) were removed. (The Game Corner's Mew row keeps the Coin Case, because every row there needs it.)
- **Odds are what's preserved.** When the game-data part of a table changes, an added row keeps its share of the table (the v0.52 rebuild rescaled every added row so its odds stayed exactly the same).
- **Manual tables** (config `manualTables`) are emitted verbatim: Game Corner, Fighting Dojo, both Snorlax tables, Altering Cave (one row per Mystery Gift variant), Mt. Ember Summit, and the seven Tanoby chambers (Unown letters).

**Johto (settled v0.52; built v0.53).**
- **Sources pinned (v0.53):** `pokegold` 5141f8d (Gold and Silver, version blocks resolved), `pokecrystal` 96e5274 (Crystal), `pokeheartgold` 1bb969b (HG/SS: `gs_enc_data.json`, `safari_enc.json`, `headbutt.json`). Each Johto location's config lists its Gold/Silver/Crystal map constants (`gsc`) and HG/SS map codes (`hgss`), or a Safari area (`safari`); the map list is the Floor Matching table in Johto Region. Routes 26–28, Tohjo Falls and Mt. Silver come from the Gold/Silver/Crystal Kanto files.
- **Unown** (Ruins of Alph chambers) is split evenly over the 26 letters A–Z (Gold/Silver/Crystal's set), one row per letter `formName`.
- **Radio/swarm/Headbutt weight scales with the table:** weight 3 on a 400 table means 0.75% of the table, so HG/SS-only places (tables of about 100) get the same share.
- **Ruins of Alph** has two land tables: `grass` from the outside map and `cave` (Unown) from the chambers; radio/swarm/Headbutt species go only to the outside table.
- **Time of day — averaged.** Morning, day and night count equally within each game before the games are summed; `encounters.js` has no time field. Time-limited species on Johto land: night only — Hoothoot, Noctowl, Spinarak, Ariados, Gastly, Misdreavus, Oddish, Venomoth (plus Poliwag, Poliwhirl and Psyduck on land; all day on water); morning only — Ledyba, Ledian; day only — Sunkern; morning and night — Venonat; morning and day — Pidgey, Pidgeotto, Sentret, Furret, Doduo, Dodrio, Farfetch'd, Metapod, Kakuna, Arbok; about 40 more are time-limited in one game only (mostly Crystal); GSC fishing has Corsola by day and Staryu at night. The game is idle (offline catch-up runs around the clock), so the real clock would also have worked; averaging was chosen because it needs no code.
- **HG/SS radio (Hoenn and Sinnoh Sound), swarms (GSC and HG/SS) and Headbutt trees (v0.53–v0.56.8; since v0.57 only the 23 species in "Radio, Swarm and Headbutt Homes" get this, and only at their homes):** each species gets weight 3 in the area where it appears, unless it's already in that table. This adds 34 species Johto otherwise lacks — 28 Gen 3–4 species (included by Jack's call) plus Aipom, Heracross, Pineco, Exeggcute, Butterfree and Beedrill.
- **Celebi:** Ilex Forest grass at 1 in 5,000 (about weight 0.08 on a 400 table), Lv 30 — about 14 h live or 42 h offline camping Ilex Forest with only grass checked.
- **Raikou, Entei, Suicune:** on every Johto route's grass table, Lv 40, about 1 in 800 each per route (birds-and-beasts tier with the 6–30 spots discount — see the legendary tiers above; v0.52 had planned 1 in 4,000).
- **Other added species** (starters, gifts, legendaries, trade-only species) follow the Kanto rules above. Johto's placements were settled in Dec 2026 — see Johto Region → Added Species for Johto.
- Routes 26–28, Tohjo Falls, Mt. Silver and the HG/SS Safari Zone appear only in Gold/Silver/Crystal/HG/SS, so they belong to the Johto build.

**v0.52 rebuild of Kanto and Sevii.** Kanto's Gen 1 numbers had come from Serebii; rebuilding from the exact data shifted about 120 tables, mostly by a few points. It also fixed: Route 24's water tables (entered twice); Rock Tunnel B1F (missing Red/Blue/Yellow); Water Path Surf (Tentacool 95%); Altering Cave (rows had no method — now `cave`); Ruby Path 1F–B3F (each floor held the next floor's table and the real 1F's Machop/Machoke table was missing — traced to PokemonDB's floor labels) and B5F (now the B1F_Stairs room's table); Ruby Path Rock Smash levels (now the game's 25–40 / 30–50); Summit Path Rock Smash (only 2F has rocks in FireRed/LeafGreen — the 1F and 3F tables were removed); Mt. Ember outside Rock Smash added (the game has 6 rocks there; the only FireRed/LeafGreen Rock Smash table PokeProf was missing); Pattern Bush (Kakuna 20% / Metapod 5% in both versions); FireRed/LeafGreen rows missing from Cerulean City fishing, Seafoam B3F/B4F Surf, Tanoby Ruins (Slowpoke) and Trainer Tower (Mantine); Gen 1 fishing missing from Route 4; and a Shellder on the Route 25 Super Rod that's in no game (removed). The full before/after list went with the v0.52 pull request.

---

## Johto Region (SETTLED — v0.53)

**Status:** built and shipped in v0.53. Every decision below was settled with Jack in chat (Dec 2026) and is written here so nothing depends on that conversation. The data lives in `locations.js`, `connections.js`, `items.js` and `encounters.js` (built by `tools/encounter_builder.py`).

**Scope of v0.53:** the Johto map (locations, links, gates, heal/shop spots, travel times) and its wild Pokémon. Gyms, trainers and badges come in a later version.

### Decisions (Dec 2026)
None open.

**Settled Dec 2026 (Jack's answers):** Bell Tower gate = Rainbow Wing; no gates for Pokémon blockers (Sudowoodo, like Snorlax); separate Kanto and Johto Safari Passes; links may need two items; Flash is a gate (details in Gates). Mt. Silver uses the game layout (v0.59: HeartGold/SoulSilver's only); Whirl Islands stays as drawn, because Lugia being at the bottom matters (details in Floor Matching). Mt. Mortar 2F's second item is Waterfall.

### Map Source
- Jack's grid map (Kanto in black, Johto in red), decoded into 95 Johto locations and 107 drawn links. Grid positions are checked against Kanto's (Viridian City is col 111, row 95 on both). Every link was re-checked pixel by pixel after one miss (Pokéathlon Dome ↔ National Park).
- Johto is its own region (`region: "Johto"`), so it gets its own map tab automatically (regions come from `LOCATIONS`).
- **v0.56:** dot positions redrawn for the World Map Look (see Map System → World Map Look → Region notes); the links themselves are unchanged.
- Floor and area names follow **Serebii's area names**, which is where Jack's labels came from (Mt. Silver: Outside, 1F, 1F Top, 2F, 3F, 4F, Mountainside, Top, Summit; Mt. Mortar: 1F, 1F-2, 1F-3, B1F; Whirl Islands: 1F, B1F, B2F, B3F, Bottom; Cliff Cave: 1F, 2F, B1F). Serebii's labels are not trusted for the data itself — see Floor Matching.
- **Readings of unclear labels (accepted):** the BT straight north of Ecruteak is Bell Tower, the one up-left is Burned Tower; PD is the Pokéathlon Dome (linked to National Park, matching the games, where the Dome is reached through the Route 35 / National Park gate); Union Cave 1F is drawn twice (north half by Route 32, south half by Route 33) with B1F and B2F as the path between, the same way Jack built Rock Tunnel — kept as drawn even though in the games 1F links Routes 32 and 33 directly; the Safari Zone letters are read as dry areas on top and wet on the bottom (table below).

### Links to Kanto
- **Route 26 ↔ Route 23** and **Route 28 ↔ Route 23**, as drawn. No gate on either: the games need no HM there, and Kanto's Route 22 → Route 23 already needs Surf. In practice Johto opens as soon as an aide can reach Route 23. Mt. Silver's foot (wild Pokémon around Lv 40) opens that early too; the games hold it back with a badge check and PokeProf has no badge gates — flagged, no change.
- **S.S. Aqua ↔ S.S. Anne** (boats connect now): Olivine → S.S. Aqua needs the S.S. Ticket, S.S. Aqua → Olivine is free (mirrors Vermilion ↔ S.S. Anne); S.S. Aqua ↔ S.S. Anne needs the S.S. Ticket both ways (mirrors the S.S. Anne ↔ Sevii legs). The Magnet Train is not added.
- Links to another region are drawn as a short stub on each map (existing behavior, as with Sevii), never as a line across the map. *(Superseded v0.54: cross-region links are real lines on the shared world map — see Full World Map.)*

### Gates
- **Rule (settled):** a link gets a gate only where an HM or key item actually blocks the way in the games. If any home game (Gold, Silver, Crystal, HeartGold, SoulSilver) lets you through without it, no gate. Gates are per direction, and a link may need more than one item (see Two-item gates).
- **Rock Climb added (settled):** new HM `hm-rockClimb` on the standard HM row (full shop, price 100, Trainer bag, once per aide, effect `unlock-rockClimb`), used only where only HG/SS has the spot and needs it — Mt. Silver's upper areas at least (the lower mountainside needs Rock Climb).
- Johto also uses `hm-whirlpool` (gates) and `squirtBottle` (Sudowoodo's encounter rows only, no gates); both were added in v0.52.
- **Pokémon blockers are not gates (settled):** Sudowoodo and Snorlax block the way only at the time of their game's story, not throughout history, so their links stay open. Each stays an encounter that needs its item (SquirtBottle, Poké Flute). This matches Kanto, where Snorlax's routes were never gated.
- **Flash is a gate (settled):** entering a location that is dark in every home game needs Flash; walking out to a lit location doesn't. This is the pattern Kanto already uses for Rock Tunnel (every link into a Rock Tunnel area needs Flash; Route 10 out does not), and Rock Tunnel is dark in Red/Blue/Yellow and FireRed/LeafGreen alike, so Kanto fits the rule. Dark in all five Johto games: Dark Cave (both halves) and Whirl Islands 1F and B1F (from the games' map files: Gold/Silver/Crystal dark-palette maps, HG/SS dark-cave weather). Mt. Silver 1F is dark only in Gold/Silver/Crystal, so no Flash there.
- **Bell Tower needs a new key item, the Rainbow Wing (settled):** every one of the five games requires the Rainbow Wing to climb past 1F, and all of the tower's wild floors are above 1F. Ecruteak → Bell Tower needs it; Bell Tower → Ecruteak doesn't. (The first draft said Crystal/SoulSilver used the Clear Bell instead; that was wrong. In Crystal the Clear Bell only gets you into 1F, where Suicune appears.)
- **Johto Safari Pass (settled):** a separate key item from Kanto's, the same way Kanto's works: Safari Zone Gate → Safari Zone - Meadow needs it, the way back doesn't. Kanto's pass keeps its id (`safariPass`, so saves are unaffected) and is renamed "Kanto Safari Pass" on screen.
- **New key items for v0.53** (standard key-item row like the SquirtBottle: `itemCategory: keyItem`, full shop, price 100, Trainer bag, once per aide): `rainbowWing` "Rainbow Wing" (effect `unlock-rainbowWing`) and `johtoSafariPass` "Johto Safari Pass" (effect `unlock-johtoSafariZone`). Kanto's `safariPass` description becomes "Grants entry to Kanto's Safari Zone".
- **How the gates were found (Dec 2026):** a step-by-step walk of Crystal's own map files (pret disassembly: block collision, ledges, one-sided walls, whirlpools, waterfalls, Cut trees, Strength boulders, Sudowoodo) for every link between the location's wild area and its neighbour's, plus Bulbapedia/StrategyWiki for HeartGold/SoulSilver-only places and for Ice Path (the walk ignores ice sliding). Results are in the Links table.
- **Where one location holds an obstacle in its middle**, the location is placed on the side with its wild area, which keeps its links to as few items as possible: Ilex Forest on the Azalea side of its Cut tree, Route 27 on the Route 26 side (its only grass). (Ice Path was here too, on the Route 44 side; v0.59 splits it instead.) (Route 36 is now one whole area, since Sudowoodo is not a gate; re-checked on the map files: Route 36 ↔ Violet City, Route 37 and Ruins of Alph need nothing, Route 36 ↔ Route 35 still needs Cut.)
- **Route 47's grass needs Waterfall** in HG/SS (reached by the sea path out of Cliff Cave), so its grass rows get `requiresItem: hm-waterfall` — the same way Kanto's Route 8 grass rows need Cut — while its links stay open (the games reach Route 48 and the Safari Zone through Cliff Cave's upper path without HMs).
- **Two-item gates (settled):** a connection's `requiresItem` may be a single item id (as today) or a list of ids, all of which the aide must hold. Used by: Slowpoke Well ↔ B1F (Surf + Strength), Dark Cave West ↔ East (Surf + Flash), Route 41 → Whirl Islands 1F (Whirlpool + Flash), Mt. Silver 1F ↔ 3F (Surf + Waterfall) and Mt. Mortar 1F-2 ↔ 1F-3 (Surf + Waterfall). Guides for both Gold/Silver/Crystal and HG/SS say all of Mt. Mortar 2F needs Surf and Waterfall; the map walk also found a longer route using Strength instead of Waterfall (112 steps against 40), most likely a quirk of how the walk treats boulders, so Waterfall is used (Jack agreed). A gate can't say "either of two items"; if a real either/or turns up, the item on the shorter path is used.
- **Code change for two-item gates:** one helper, `hasGateItems(bag, req)`, true when the bag holds every item in `req` (a string or a list). It replaces the four places that read a connection's `requiresItem` today: `buildTravelPath()` (~line 942), `getReachableDiscoveredLocations()` (~line 998), `getDiscoveredHopDistances()` (~line 1027) and `aideOwnsGate()` (map line colour, ~line 9564). Any screen text that names a gate item lists every item. Encounter rows keep a single item id.

### Heals and Shops (settled — Kanto's pattern)
- Every town heals (New Bark through Elm's Lab, mirroring Pallet). New Bark gets the full shop like Pallet, Goldenrod the full shop like Celadon (Dept. Store), other towns with a Poké Mart the basic shop.
- Also heal (rule: Travel & Location System → Healing Spots): Route 32 (Pokémon Center), Route 26 (heal house), Mt. Silver (Pokémon Center at the foot), Safari Zone Gate and Battle Frontier (HG/SS Pokémon Centers), S.S. Aqua (like the S.S. Anne).
- Cianwood has no Poké Mart in the games (pharmacy only) — it gets the basic shop (Jack's call).

### Travel Times (SETTLED — v0.53)
*(Replaced in v0.58: "1 per floor" for towers and Team Rocket HQ, the Safari Zone's 5, and Bell Tower as one place — see Travel & Location System → Measured Travel Times.)*

**How they were measured.** Walking steps through each game map, from the games' own map files: Kanto and Sevii from FireRed/LeafGreen (pret pokefirered: block collision, elevation levels, ledges, surfing on and off, warps, map connections, each tile's encounter type), Johto from Gold/Silver/Crystal with the same walker used for the gates. Every HM is assumed (travel time is about size; gates are separate). Gate houses and other buildings with no location of their own are walked through. A location's steps are the average of the shortest walks between each pair of its neighbours' entrances, both directions (so one-way ledges count both ways); a dead end is the walk from its entrance to the farthest reachable spot. Surf steps are counted along the walk. The walk's land steps are split into **grass/cave** and **plain** by the location's **grass share** — how much of its walkable land is a tile where wild Pokémon can appear (tall grass outside; every floor tile in a cave or dungeon, except ice in Gold/Silver/Crystal, which the game itself excludes). The share is used rather than the walk's own tiles because a shortest walk can sidestep grass the route really has (Jack, Dec 2026); it also fits Jack's Kanto values better.

**The formula (Jack's rule, Dec 2026: grass counts the same as caves, plain land far less):**
- Grass/cave: 5 steps = 1. Surf: 6 steps = 1. Plain land: 20 steps = 1.
- Dead ends ×0.8 (measured to the far end, Kanto/Sevii dead ends come out about 1.2× Jack's values).
- Ice ×1.7 (Ice Path), from Jack's own Icefall Cave values.
- Rounded, never below 1; every full route at least 2 (Jack, Dec 2026 — as in Kanto, where only partial spots like Route 4 West are 1; only Route 33 is raised). Towns and building floors 1 (Team Rocket HQ: 1 per floor, Jack's call). A single location made of several building floors gets 1 per floor: Bell Tower 9, Sprout Tower 3, Burned Tower 2. Ships fixed (S.S. Aqua 20).
- Safari Zone areas 5 each (Jack's call: his Kanto Safari pace on the smaller HG/SS areas).
- HG/SS-only places (Routes 47–48, Cliff Cave, Cliff Edge Gate, Whirl Islands B3F, Mt. Silver's HG/SS rooms, the Safari Zone) were estimated from map size until v0.59, because this document wrongly said their map tiles aren't in the HG/SS disassembly. They are, in `files/a/0/6/5` (one block per 32 × 32 tiles, placed by `files/fielddata/mapmatrix`; the tiles start at 0x14 plus the block's sound-data size). All are measured now: Split Floors.

**Fit check:** against Jack's 71 non-town Kanto/Sevii values this lands within 30% for 30 of them, with a lower overall error than the earlier versions (walk's own grass tiles: 31 of 71; best-fitting plain-land rate of 10 steps = 1: 30 of 71). Jack's rule is used. Jack's Kanto numbers carry judgment walking distance doesn't capture (Cerulean Cave floors all 10–11, Pokémon Mansion floors 11, Ruby Path and Summit Path low), so the Johto numbers are consistent with each other and in Kanto's range, not a copy of the eyeballing. **Kanto and Sevii values are not changed.**

**Decided with Jack (Dec 2026; Bell Tower split into three in v0.58):** Bell Tower stays one location — every wild floor has the same table in all five games (Gold/Silver/Crystal 2F–9F, HG/SS 2F–10F), the same reason Sprout Tower is one location; Burned Tower stays one location (its two floors differ by one species, kept anyway by averaging). Mt. Mortar 1F-3 keeps its high value (24, the slowest spot in the game). Team Rocket HQ 1 per floor; Safari areas 5.

*(Superseded v0.54 — ships are now timed by sea distance; see Travel & Location System → Ships. S.S. Aqua and S.S. Anne `travelTime` are 1.)* ~~**Ships (settled):** S.S. Aqua `travelTime` 20, twice the S.S. Anne's 10. A ship's time is charged when an aide passes through it, never when it is the destination: Olivine ↔ Vermilion 30, Olivine ↔ any Sevii island 30, Vermilion ↔ Sevii 10 (unchanged), plus the usual departure time of the starting town. May need adjusting when more regions are added.~~

| `locationId` | Name | Steps | Grass/cave · surf · plain steps | `travelTime` | Flags |
|---|---|---|---|---|---|
| `newBarkTown` | New Bark Town | – | – | 1 | town |
| `cherrygroveCity` | Cherrygrove City | – | – | 1 | town |
| `violetCity` | Violet City | – | – | 1 | town |
| `azaleaTown` | Azalea Town | – | – | 1 | town |
| `goldenrodCity` | Goldenrod City | – | – | 1 | town |
| `ecruteakCity` | Ecruteak City | – | – | 1 | town |
| `olivineCity` | Olivine City | – | – | 1 | town |
| `cianwoodCity` | Cianwood City | – | – | 1 | town |
| `mahoganyTown` | Mahogany Town | – | – | 1 | town |
| `blackthornCity` | Blackthorn City | – | – | 1 | town |
| `route26` | Route 26 | 116 | 10/5/100 | 8 |  |
| `route32` | Route 32 | 83 | 13/7/63 | 7 |  |
| `sproutTower` | Sprout Tower | 86 | 86/0/0 | 3 | dead end ×0.8; building floors: 3 (1 per floor); formula 14 |
| `ruinsOfAlph` | Ruins of Alph | 27 | 1/0/26 | 1 |  |
| `unionCave` | Union Cave 1F (v0.59; was Union Cave) | 30 | 30/0/0 | 6 | v0.59: half of the 60 steps from Route 32 to Route 33 |
| `unionCaveB1F` | Union Cave - B1F | 16 | 6/10/0 | 3 | v0.59: the south half, by B2F |
| `unionCaveB1FN` | (half of B1F) | 44 | 33/11/0 | 8 | v0.59: hidden half, by the Ruins of Alph |
| `unionCaveB2F` | Union Cave - B2F | 55 | 18/37/0 | 8 | dead end ×0.8 |
| `unionCave1FS` | (half of Union Cave 1F) | 30 | 30/0/0 | 6 | v0.59: hidden half |
| `slowpokeWell` | Slowpoke Well | 54 | 46/8/0 | 11 |  |
| `slowpokeWellB1F` | Slowpoke Well - B1F | 22 | 11/11/0 | 3 | dead end ×0.8 |
| `ilexForest` | Ilex Forest | 61 | 55/6/0 | 12 |  |
| `nationalPark` | National Park | 50 | 16/0/34 | 5 |  |
| `pokeathlonDome` | Pokéathlon Dome | – | – | 1 | building |
| `burnedTower` | Burned Tower | 32 | 32/0/0 | 2 | dead end ×0.8; building floors: 2 (1 per floor); formula 5 |
| `bellTower` | Bell Tower | 280 | 275/0/5 | 9 | dead end ×0.8; building floors: 9 (1 per floor); formula 44 |
| `sSAqua` | S.S. Aqua | – | – | 1 | ship — boarding only since v0.54 (was 20) |
| `battleFrontier` | Battle Frontier | – | – | 1 | town |
| `whirlIslands` | Whirl Islands 1F | 4 | 4/0/0 | 1 |  |
| `whirlIslandsB1F` | Whirl Islands - B1F | 65 | 65/0/0 | 13 |  |
| `whirlIslandsB2F` | Whirl Islands - B2F | 35 | 0/35/0 | 5 | dead end ×0.8 |
| `whirlIslandsB3F` | Whirl Islands - B3F | 4 | 4/0/0 | 1 | measured v0.59 |
| `whirlIslandsBottom` | Whirl Islands - Bottom | 12 | 12/0/0 | 2 | Lugia's room: small chamber, sized by eye (no wild walk) |
| `cliffEdgeGate` | Cliff Edge Gate | 46 | 0/0/46 | 2 | measured v0.59 (only Surf encounters there, so its land counts as plain) |
| `cliffCave` | Cliff Cave 1F | 4 | 4/0/0 | 1 | measured v0.59 |
| `cliffCave2F` | Cliff Cave - 2F | 10 | 10/0/0 | 2 | measured v0.59 |
| `cliffCaveB1F` | Cliff Cave - B1F | 9 | 9/0/0 | 2 | measured v0.59 |
| `safariZoneGate` | Safari Zone Gate | – | – | 1 | town |
| `safariZoneWasteland` | Safari Zone - Wasteland | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneDesert` | Safari Zone - Desert | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneSavannah` | Safari Zone - Savannah | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZonePeak` | Safari Zone - Peak | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZonePlains` | Safari Zone - Plains | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneMeadow` | Safari Zone - Meadow | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneMountain` | Safari Zone - Mountain | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneRockyBeach` | Safari Zone - Rocky Beach | 32 | – | 3 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneForest` | Safari Zone - Forest | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneMarshland` | Safari Zone - Marshland | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneWetland` | Safari Zone - Wetland | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `safariZoneSwamp` | Safari Zone - Swamp | 26–32 | – | 2 | measured v0.59 (v0.58: 2, v0.53: 5) |
| `mtMortar` | Mt. Mortar 1F | 12 | 12/0/0 | 2 |  |
| `mtMortar1F2` | Mt. Mortar - 1F-2 | 84 | 84/0/0 | 17 |  |
| `mtMortar1F3` | Mt. Mortar - 1F-3 | 157 | 117/40/0 | 24 | dead end ×0.8; slowest spot in the game (Kanto/Sevii top out at 22) — Jack: keep |
| `mtMortarB1F` | Mt. Mortar - B1F | 116 | 28/88/0 | 16 | dead end ×0.8 |
| `lakeOfRage` | Lake of Rage | 99 | 0/0/99 | 4 | dead end ×0.8 |
| `teamRocketHQ` | Team Rocket HQ | – | – | 1 | building floor (Jack: 1 each) |
| `teamRocketHQB2F` | Team Rocket HQ - B2F | – | – | 1 | building floor (Jack: 1 each) |
| `teamRocketHQB3F` | Team Rocket HQ - B3F | – | – | 1 | building floor (Jack: 1 each) |
| `icePath` | Ice Path 1F | 97 | – | 28 | 18 ice, ×1.7 (Jack's Icefall Cave rate). v0.59: all seven Ice Path places are in Split Floors |
| `icePathB1F` | Ice Path - B1F | 34 | – | 12 | v0.59, see Split Floors |
| `icePathB2F` | Ice Path - B2F | 18 | – | 2 | 14 ice; v0.59, see Split Floors |
| `icePathB3F` | Ice Path - B3F | 18 | – | 6 | v0.59, see Split Floors |
| `dragonsDen` | Dragon's Den | 84 | 24/60/0 | 12 | dead end ×0.8 |
| `darkCaveW` | Dark Cave - West | 31 | 20/12/0 | 6 |  |
| `darkCaveE` | Dark Cave - East | 48 | 23/25/0 | 9 |  |
| `tohjoFalls` | Tohjo Falls | 20 | 7/13/0 | 3 | dead end ×0.8 |
| `mtSilver` | Mt. Silver | 30 | 3/0/27 | 2 |  |
| `mtSilver1F` | Mt. Silver - 1F | 26 | 26/0/0 | 5 | v0.59: HeartGold's map, the walk to Mountainside |
| `mtSilver1FN` | (half of 1F) | 61 | 61/0/0 | 12 | v0.59: hidden half |
| `mtSilver1FTop` | Mt. Silver - 1F Top | 181 | 181/0/0 | 36 | measured v0.59: a maze |
| `mtSilver2F` | Mt. Silver - 2F | 30 | 30/0/0 | 5 | v0.59: HeartGold's Moltres chamber; dead end ×0.8 |
| `mtSilver3F` | Mt. Silver - 3F | 9 | 9/0/0 | 1 | measured v0.59; dead end ×0.8 |
| `mtSilverMountainside` | Mt. Silver - Mountainside | 87 | 34/0/53 | 9 | measured v0.59 |
| `mtSilver4F` | Mt. Silver - 4F | 38 | 38/0/0 | 8 | measured v0.59 |
| `mtSilverTop` | Mt. Silver - Top | 99 | 53/0/46 | 13 | v0.59: HeartGold's map, three stretches of mountainside and two small caves |
| `mtSilverSummit` | Mt. Silver - Summit | 27 | 0/0/27 | 1 | measured v0.59; dead end ×0.8 |
| `route27` | Route 27 | 56 | 2/38/16 | 7 |  |
| `route28` | Route 28 | 41 | 7/4/30 | 4 |  |
| `route29` | Route 29 | 53 | 16/0/37 | 5 |  |
| `route30` | Route 30 | 63 | 17/0/46 | 6 |  |
| `route31` | Route 31 | 29 | 7/0/22 | 2 |  |
| `route33` | Route 33 | 17 | 1/0/16 | 2 | routes are at least 2 (formula 1) |
| `route34` | Route 34 | 41 | 11/0/30 | 4 |  |
| `route35` | Route 35 | 37 | 6/0/31 | 3 |  |
| `route36` | Route 36 | 36 | 2/0/34 | 2 |  |
| `route37` | Route 37 | 18 | 5/0/13 | 2 |  |
| `route38` | Route 38 | 41 | 8/0/33 | 3 |  |
| `route39` | Route 39 | 33 | 1/0/32 | 2 |  |
| `route40` | Route 40 | 23 | 0/23/0 | 4 |  |
| `route41` | Route 41 | 64 | 0/45/19 | 8 |  |
| `route42` | Route 42 | 30 | 1/5/24 | 2 |  |
| `route43` | Route 43 | 56 | 9/18/29 | 6 |  |
| `route44` | Route 44 | 63 | 2/0/61 | 3 |  |
| `route45` | Route 45 | 49 | 7/0/42 | 3 |  |
| `route46` | Route 46 | 35 | 4/0/31 | 2 |  |
| `route47` | Route 47 | 73 | 2/21/50 | 6 | measured v0.59 |
| `route48` | Route 48 | 35 | 6/15/14 | 4 | measured v0.59 |

### Floor Matching (done Dec 2026 — from the games' map files)
Each location's game maps, matched by warps (Gold/Silver/Crystal: pret pokecrystal; HG/SS: pret pokeheartgold) and checked against the species and levels on Serebii/veekun for the HG/SS-only names. A location covering several maps averages them. Towns and routes use the map of the same name (Routes 26–28 sit with Kanto's tables in the Gold/Silver/Crystal data).

| Location | Gold/Silver/Crystal maps | HG/SS maps | Notes |
|---|---|---|---|
| Sprout Tower | 1F–3F (wild on 2F, 3F) | 2F, 3F | |
| Ruins of Alph | Outside + Inner Chamber | Ruins of Alph + Underground Hall | Unown come from the chambers |
| Union Cave / Union Cave - 1FS | 1F | 1F | Both halves use the 1F table |
| Union Cave - B1FN | B1F | B1F | v0.59: same table as B1F |
| Mt. Silver - 1F North | Room 1 | 1F | v0.59: same table as 1F |
| Union Cave - B1F / B2F | B1F / B2F | B1F / B2F | |
| Slowpoke Well / - B1F | B1F / B2F | B1F / B2F | Serebii's "1F" is the games' B1F (the floor you enter from Azalea). HG/SS's Entrance map has no wild Pokémon |
| Burned Tower | 1F + B1F | 1F + B1F | |
| Bell Tower | Tin Tower 2F–9F | Bell Tower 2F–10F | Tin Tower = Bell Tower |
| Whirl Islands 1F | NW + NE + SW + SE + Cave (the four island caves) | 1F | |
| Whirl Islands - B1F / B2F | B1F / B2F | B1F / B2F | |
| Whirl Islands - B3F | — | B3F | HG/SS only |
| Whirl Islands - Bottom | Lugia Chamber | B3F Lugia Cave (no wild Pokémon) | Lugia's room is entered from **B2F** in both games; kept behind B3F as drawn (Jack's call: Lugia stays at the bottom) |
| Mt. Mortar 1F / 1F-2 / 1F-3 / B1F | 1F Outside / 1F Inside / 2F Inside / B1F | 1F Entrance / 1F Back / 2F / B1F | Serebii's "1F-3" is the games' 2F |
| Team Rocket HQ (3 floors) | B1F–B3F | B1F–B3F | No wild Pokémon in either |
| Ice Path 1F / B1F / B2F / B3F | 1F / B1F / B2F Mahogany side + Blackthorn side / B3F | 1F / B1F / B2F / B3F | v0.59: 1F, B1F and B2F are two places each (W by Route 44, E by Blackthorn), same table on both |
| Dragon's Den | 1F + B1F (water only) | Dragon's Den | |
| Dark Cave - West / East | Violet entrance / Blackthorn entrance | Route 31 side / Route 45 side | |
| Cliff Cave 1F / 2F / B1F | — | Cliff Cave (one map) | HG/SS only; the three share its table, like Rock Tunnel's sub-areas |
| Cliff Edge Gate | — | Cliff Edge Gate | Has a **Surf table** (Wooper, Quagsire) — not "no wild Pokémon" as first drafted |
| Mt. Silver (Outside) | Silver Cave Outside | Mt. Silver | |
| Mt. Silver - 1F | Room 1 | Cave 1F | |
| Mt. Silver - 1F Top | — | Cave 2F | |
| Mt. Silver - 2F | Room 2 (+ Item Rooms) | **Moltres Chamber** | Moltres goes in this table |
| Mt. Silver - 3F | — | Expert Belt Chamber | |
| Mt. Silver - 4F | — | Cave 3F | |
| Mt. Silver - Mountainside | — | Lower Mountainside | |
| Mt. Silver - Top | Room 3 | Upper Mountainside | |
| Mt. Silver - Summit | — | Summit (no wild Pokémon) | Red's spot |

**Mt. Silver structure (settled Dec 2026 — game layout, Jack's pick after seeing both drawn).** Serebii's floor names aren't the game's floor order, so Jack's chain (1F → 2F → 3F → Mountainside → 4F → Top → Summit) doesn't match the real cave, and the gate rule can't be applied to it. In HG/SS, 1F is a hub: 1F Top (Rock Climb), 2F/Moltres Chamber (Surf, Waterfall, Rock Climb), 3F/Expert Belt Chamber (Surf, Waterfall) and Mountainside (Rock Climb) all branch off it; the climb is 1F → 1F Top → Top → 4F → Summit, Rock Climb at each step. Gold/Silver/Crystal's path is Room 1 → Room 2 → Room 3 with no HMs (Mt. Silver 1F → 2F → Top). The re-link changes only Mt. Silver's lines and five positions:
- Positions: Mountainside (106,95); 3F (108,94); Top (106,93); 4F (106,92); Summit (106,91). Unchanged: Outside (107,95), 1F (107,94), 1F Top (106,94), 2F (107,93).
- Links and gates (10, replacing the 9 drawn): Outside–1F none; 1F–1F Top Rock Climb; 1F–2F none (GSC); 1F–3F Surf + Waterfall; 1F–Mountainside Rock Climb; 1F Top–Top Rock Climb; 2F–Top none (GSC); Top–4F Rock Climb; 4F–Summit Rock Climb; Outside–Route 28 none.

**Whirl Islands structure (settled Dec 2026 — kept as drawn).** In both games Lugia's room is entered from B2F (and in HG/SS, B3F also branches off B2F), but Jack keeps his chain B2F → B3F → Bottom: Lugia being at the bottom matters more than the exact branch. Both options were drawn for him first.

### Radio, Swarm and Headbutt Homes (SETTLED — v0.57, NEW)
- **Johto trim.** The 23 species found no other way keep the homes below; every other radio, swarm and Headbutt row goes. 400 rows → 37; `encounters.js` 3,526 → 3,163. No row was added, 66 places changed, and no species in the game loses its last wild spot.
  - **Rule (Jack):** a species' home must be a place it can really be found by radio, swarm or Headbutt in the games. Among those places, pick the one that fits its type best. Never invent a home for theme.

  | Species | Homes | Real spots in Johto |
  |---|---|---|
  | Numel, Spoink, Budew, Carnivine | Ilex Forest | only Ilex Forest |
  | Luvdisc | Route 27 Surf | only there (swarm) |
  | Ralts | Route 34 | only there (swarm) |
  | Swablu | Route 45 | only there (swarm) |
  | Whiscash | Violet City, Good and Super Rod | only there (swarm) |
  | Absol | Dark Cave East, Mt. Silver Mountainside | caves |
  | Bronzor | Mt. Mortar 1F, Cliff Cave 1F | caves |
  | Chingling | Slowpoke Well, Ice Path B1F | caves |
  | Makuhita | Mt. Mortar B1F, Cliff Cave 1F | caves |
  | Chatot | Sprout Tower, Bell Tower | the three towers |
  | Meditite | Sprout Tower, Burned Tower | the three towers |
  | Spinda | Burned Tower, Bell Tower | the three towers |
  | Zigzagoon | Safari Zone Gate | the three towers, Safari Zone Gate |
  | Bidoof | Routes 31, 43 | 16 places, mostly routes |
  | Buizel | Routes 32, 44 | 15 places, mostly routes |
  | Linoone | Route 47 | 15 places, mostly routes |
  | Whismur | Route 42, Ruins of Alph (outside) | 15 places, mostly routes |
  | Minun | Routes 46, 38 | 9 places |
  | Plusle | Routes 29, 39 | 9 places |
  | Shinx | Routes 33, 48 | 9 places |

  - Numel's only other spot in the games is Viridian Forest, so it can't be matched by type.
  - Odds and levels at each kept home don't change (0.75% weight share, about 1 in 140).
  - Built in the builder, not by hand: `encounter_config.json` gets a homes list, and the builder adds an extra only where the list says so.
  - Past sightings and catches at removed places stay in the player's records.
  - Bug-Catching Contest rows are untouched.
  - The builder stops with an error if the homes list names a place the games never have that species.

### Added Species for Johto (settled)
- **Rule:** after the Johto build, list every species that is neither catchable anywhere nor breedable from one that is; place only those, at weight 3, where the games give them plus a natural fit (Jack's Kanto method). Babies (Pichu, Cleffa, Igglybuff, Smoochum, Elekid, Magby, Tyrogue) are covered by PokeProf's breeding, as in Kanto.
- **Starters (one spot each, weight 3):** Chikorita in Ilex Forest grass, Cyndaquil in Burned Tower, Totodile in Route 27 Surf. Not on Route 29.
- **Ho-Oh** in the Bell Tower table (v0.58: only Bell Tower - 7F-Top, 1 in 728) and **Lugia** in the Whirl Islands Bottom table, cover-legend tier: 1 in 750 each (levels by the levels rule — Gold/Silver 40, Crystal 60, HG/SS 45 or 70). Both spots have regular wild tables in Gold/Silver/Crystal (Tin Tower 2F–9F, Lugia's chamber). If floor matching shows a spot has none, it gets a hand table of nearby species, the way Jack built Mt. Ember Summit's.
- **Moltres** also at Mt. Silver (HG/SS's Moltres chamber, area to be found in floor matching), Lv 50 — birds tier with the 2–5 spots discount, about 1 in 480 like its two Kanto/Sevii spots. Articuno and Zapdos stay Kanto-only: in HG/SS they keep their Kanto spots (Seafoam Islands; Route 10 by the Power Plant), and only Johto locations count toward Johto.
- **Sudowoodo:** Route 36 grass table with `requiresItem: squirtBottle`, so only aides holding the SquirtBottle meet it — the same way Snorlax works with the Poké Flute (about 1 in 200 with the item, Lv 20). Route 36's links have no gate.
- **Celebi, Raikou/Entei/Suicune and the radio/swarm/Headbutt species (homes only since v0.57):** per Wild Encounter Table Rules (legendary tiers; radio/swarm/Headbutt = weight 3, about 1 in 133 encounters with that method).
- **Left out:** Kyogre, Groudon and Rayquaza (left for Hoenn), Latios/Latias (roam Kanto in HG/SS; planned for Hoenn's routes), the Sinjoh Ruins event legendaries.
- **Bug-Catching Contest (v0.54, Jack: "like radio/swarm"):** every contest species not already in the National Park table gets a 0.75% row there (weight 3): from Gold/Silver/Crystal (and HG/SS before the National Dex) Butterfree, Beedrill, Paras, Scyther, Pinsir; from HG/SS after the National Dex (Thursday/Saturday contests) Wurmple, Silcoon, Cascoon, Beautifly, Dustox, Nincada, Volbeat, Illumise, Kricketot, Kricketune, Combee.
- **Gifts get the rare rate where the games give them (v0.54, Jack):** the Johto gifts whose family isn't catchable in Johto, at weight 3: **Eevee** (Bill, Goldenrod — no wild table there, so Routes 34 and 35 next door, like Kanto's Eevee on Routes 7 and 8), **Tyrogue** (Kiyo, Mt. Mortar B1F), **Togepi** (the egg from Elm's aide in Violet — Route 32 only, the way out of Violet toward the next gym; Kanto's Togepi is also in one place), **Pichu** and **Elekid** (Crystal's Odd Egg, Route 34 by the Day Care).

### Delivery Notes (v0.53 build)
- `GAME_VERSION` 0.53. `SAVE_VERSION` unchanged (38): new locations, links and items need no migration — saves hold location and item ids, which only grew.
- `defaultEncounterMethod` for each Johto location is its land table's method (`grass` or `cave`), else `surf` for water-only spots (Johto's towns with water), else `grass` (no wild Pokémon).
- 85 of the 95 Johto locations have wild tables (175 species); the 10 without are Azalea, Goldenrod and Mahogany, the Pokéathlon Dome, Battle Frontier, S.S. Aqua, the three Team Rocket HQ floors and Mt. Silver's Summit, matching the games. After the build every species 1–251 is catchable or comes from one that is (by evolution family), so no further added species were needed.
- Kanto/Sevii rows are unchanged except the four legendary weights retiered (Articuno, Zapdos, Moltres ×2, Mewtwo — see Wild Encounter Table Rules).

### Locations (95)
*(v0.59 adds five hidden halves, never shown: `icePathB2FE`, `icePathB1FE`, `icePath1FE`, `mtSilver1FN`, `unionCaveB1FN`; and `unionCave1FS`, row 95, becomes one. See Hidden Halves.)*
Heals/Shop are the proposals above. `travelTime` is in Travel Times; `defaultEncounterMethod` comes at build time.

| # | Map label | `locationId` | Name | Col, Row | Heals | Shop | Notes |
|---|---|---|---|---|---|---|---|
| 1 | MM3 | `mtMortar1F3` | Mt. Mortar - 1F-3 | 101, 88 |  |  |  |
| 2 | LOR | `lakeOfRage` | Lake of Rage | 102, 88 |  |  |  |
| 3 | IPB3F | `icePathB3F` | Ice Path - B3F | 104, 88 |  |  |  |
| 4 | BT | `bellTower` | Bell Tower 1F-3F (v0.58: `bellTower4F` and `bellTowerTop` above it share this dot) | 98, 89 |  |  | The BT straight north of Ecruteak (Tin Tower in Gold/Silver/Crystal) |
| 5 | MM2 | `mtMortar1F2` | Mt. Mortar - 1F-2 | 101, 89 |  |  |  |
| 6 | IPB2F | `icePathB2F` | Ice Path - B2F | 104, 89 |  |  |  |
| 7 | BT | `burnedTower` | Burned Tower | 97, 90 |  |  | The BT up-left of Ecruteak |
| 8 | MMB1F | `mtMortarB1F` | Mt. Mortar - B1F | 100, 90 |  |  |  |
| 9 | MM | `mtMortar` | Mt. Mortar 1F | 101, 90 |  |  |  |
| 10 | R43 | `route43` | Route 43 | 102, 90 |  |  |  |
| 11 | IPB1F | `icePathB1F` | Ice Path - B1F | 104, 90 |  |  |  |
| 12 | DD | `dragonsDen` | Dragon's Den | 105, 90 |  |  |  |
| 13 | R38 | `route38` | Route 38 | 95, 91 |  |  |  |
| 14 | EC | `ecruteakCity` | Ecruteak City | 98, 91 | ✓ | basic |  |
| 15 | R42 | `route42` | Route 42 | 101, 91 |  |  |  |
| 16 | MT | `mahoganyTown` | Mahogany Town | 102, 91 | ✓ | basic |  |
| 17 | R44 | `route44` | Route 44 | 103, 91 |  |  |  |
| 18 | IP | `icePath` | Ice Path 1F | 104, 91 |  |  |  |
| 19 | BC | `blackthornCity` | Blackthorn City | 105, 91 | ✓ | basic |  |
| 20 | MSS | `mtSilverSummit` | Mt. Silver - Summit | 106, 91 |  |  |  |
| 21 | R39 | `route39` | Route 39 | 95, 92 |  |  |  |
| 22 | PD | `pokeathlonDome` | Pokéathlon Dome | 97, 92 |  |  | No wild Pokémon |
| 23 | R37 | `route37` | Route 37 | 98, 92 |  |  |  |
| 24 | ST | `sproutTower` | Sprout Tower | 100, 92 |  |  |  |
| 25 | RH | `teamRocketHQ` | Team Rocket HQ | 102, 92 |  |  | No wild Pokémon in the games |
| 26 | RH2 | `teamRocketHQB2F` | Team Rocket HQ - B2F | 103, 92 |  |  | No wild Pokémon in the games |
| 27 | RH3 | `teamRocketHQB3F` | Team Rocket HQ - B3F | 104, 92 |  |  | No wild Pokémon in the games |
| 28 | MS4 | `mtSilver4F` | Mt. Silver - 4F | 106, 92 |  |  |  |
| 29 | SSA | `sSAqua` | S.S. Aqua | 94, 93 | ✓ |  | Heals like the S.S. Anne; no wild Pokémon |
| 30 | OC | `olivineCity` | Olivine City | 95, 93 | ✓ | basic |  |
| 31 | NP | `nationalPark` | National Park | 97, 93 |  |  |  |
| 32 | R36 | `route36` | Route 36 | 99, 93 |  |  |  |
| 33 | VC | `violetCity` | Violet City | 100, 93 | ✓ | basic |  |
| 34 | R31 | `route31` | Route 31 | 102, 93 |  |  |  |
| 35 | DCW | `darkCaveW` | Dark Cave - West | 103, 93 |  |  | Route 31 (Violet) side |
| 36 | DCE | `darkCaveE` | Dark Cave - East | 104, 93 |  |  | Route 45 (Blackthorn) side |
| 37 | R45 | `route45` | Route 45 | 105, 93 |  |  |  |
| 38 | MST | `mtSilverTop` | Mt. Silver - Top | 106, 93 |  |  |  |
| 39 | MS2 | `mtSilver2F` | Mt. Silver - 2F | 107, 93 |  |  |  |
| 40 | BF | `battleFrontier` | Battle Frontier | 94, 94 | ✓ |  | Frontier Access Pokémon Center; no wild Pokémon |
| 41 | R40 | `route40` | Route 40 | 95, 94 |  |  |  |
| 42 | WIB | `whirlIslandsBottom` | Whirl Islands - Bottom | 96, 94 |  |  | Lugia's chamber |
| 43 | MS1T | `mtSilver1FTop` | Mt. Silver - 1F Top | 106, 94 |  |  |  |
| 44 | MS1 | `mtSilver1F` | Mt. Silver - 1F | 107, 94 |  |  |  |
| 45 | MS3 | `mtSilver3F` | Mt. Silver - 3F | 108, 94 |  |  |  |
| 46 | W | `safariZoneWasteland` | Safari Zone - Wasteland | 89, 95 |  |  |  |
| 47 | D | `safariZoneDesert` | Safari Zone - Desert | 90, 95 |  |  |  |
| 48 | S | `safariZoneSavannah` | Safari Zone - Savannah | 91, 95 |  |  |  |
| 49 | WIB3F | `whirlIslandsB3F` | Whirl Islands - B3F | 96, 95 |  |  |  |
| 50 | R35 | `route35` | Route 35 | 97, 95 |  |  |  |
| 51 | ROA | `ruinsOfAlph` | Ruins of Alph | 99, 95 |  |  |  |
| 52 | R32 | `route32` | Route 32 | 100, 95 | ✓ |  | Pokémon Center by Union Cave |
| 53 | R30 | `route30` | Route 30 | 102, 95 |  |  |  |
| 54 | MSM | `mtSilverMountainside` | Mt. Silver - Mountainside | 106, 95 |  |  |  |
| 55 | MS | `mtSilver` | Mt. Silver | 107, 95 | ✓ |  | Outside; Pokémon Center at the foot of the mountain |
| 56 | R28 | `route28` | Route 28 | 108, 95 |  |  |  |
| 57 | P | `safariZonePeak` | Safari Zone - Peak | 89, 96 |  |  |  |
| 58 | P | `safariZonePlains` | Safari Zone - Plains | 90, 96 |  |  |  |
| 59 | M | `safariZoneMeadow` | Safari Zone - Meadow | 91, 96 |  |  | Entrance (next to the gate) |
| 60 | SZG | `safariZoneGate` | Safari Zone Gate | 92, 96 | ✓ |  | Pokémon Center (HG/SS) |
| 61 | CC2F | `cliffCave2F` | Cliff Cave - 2F | 93, 96 |  |  |  |
| 62 | WIB2F | `whirlIslandsB2F` | Whirl Islands - B2F | 96, 96 |  |  |  |
| 63 | UC | `unionCave` | Union Cave | 100, 96 |  |  | 1F, north half (by Route 32) — drawn twice on Jack's map |
| 64 | R46 | `route46` | Route 46 | 104, 96 |  |  |  |
| 65 | M | `safariZoneMountain` | Safari Zone - Mountain | 89, 97 |  |  |  |
| 66 | RB | `safariZoneRockyBeach` | Safari Zone - Rocky Beach | 90, 97 |  |  |  |
| 67 | F | `safariZoneForest` | Safari Zone - Forest | 91, 97 |  |  |  |
| 68 | R48 | `route48` | Route 48 | 92, 97 |  |  |  |
| 69 | CC | `cliffCave` | Cliff Cave 1F | 93, 97 |  |  |  |
| 70 | CCB1F | `cliffCaveB1F` | Cliff Cave - B1F | 94, 97 |  |  |  |
| 71 | WIB1F | `whirlIslandsB1F` | Whirl Islands - B1F | 96, 97 |  |  |  |
| 72 | GC | `goldenrodCity` | Goldenrod City | 97, 97 | ✓ | full | Dept. Store — mirrors Celadon |
| 73 | SWB1F | `slowpokeWellB1F` | Slowpoke Well - B1F | 98, 97 |  |  |  |
| 74 | UCB1F | `unionCaveB1F` | Union Cave - B1F | 100, 97 |  |  |  |
| 75 | TF | `tohjoFalls` | Tohjo Falls | 107, 97 |  |  |  |
| 76 | M | `safariZoneMarshland` | Safari Zone - Marshland | 89, 98 |  |  |  |
| 77 | W | `safariZoneWetland` | Safari Zone - Wetland | 90, 98 |  |  |  |
| 78 | S | `safariZoneSwamp` | Safari Zone - Swamp | 91, 98 |  |  |  |
| 79 | R47 | `route47` | Route 47 | 92, 98 |  |  |  |
| 80 | CEG | `cliffEdgeGate` | Cliff Edge Gate | 93, 98 |  |  | Surf table (Wooper, Quagsire) in HG/SS |
| 81 | CC | `cianwoodCity` | Cianwood City | 94, 98 | ✓ | basic | No Poké Mart in the games (pharmacy only); basic shop by Jack's call |
| 82 | R41 | `route41` | Route 41 | 95, 98 |  |  | Sea route |
| 83 | WI | `whirlIslands` | Whirl Islands 1F | 96, 98 |  |  |  |
| 84 | R34 | `route34` | Route 34 | 97, 98 |  |  |  |
| 85 | SW | `slowpokeWell` | Slowpoke Well | 98, 98 |  |  |  |
| 86 | UCB2F | `unionCaveB2F` | Union Cave - B2F | 100, 98 |  |  |  |
| 87 | CC | `cherrygroveCity` | Cherrygrove City | 102, 98 | ✓ | basic |  |
| 88 | R29 | `route29` | Route 29 | 104, 98 |  |  |  |
| 89 | NBT | `newBarkTown` | New Bark Town | 106, 98 | ✓ | full | Elm's Lab heals, full shop — mirrors Pallet Town |
| 90 | R27 | `route27` | Route 27 | 107, 98 |  |  |  |
| 91 | R26 | `route26` | Route 26 | 109, 98 | ✓ |  | Heal house on the route (GSC/HGSS) |
| 92 | IF | `ilexForest` | Ilex Forest | 97, 99 |  |  |  |
| 93 | AT | `azaleaTown` | Azalea Town | 98, 99 | ✓ | basic |  |
| 94 | R33 | `route33` | Route 33 | 99, 99 |  |  |  |
| 95 | UC | `unionCave1FS` | Union Cave - 1FS | 100, 99 |  |  | 1F, south half (by Route 33); uses the 1F table |

### Safari Zone Layout (accepted)
| | Col 89 | Col 90 | Col 91 |
|---|---|---|---|
| Row 95 | Wasteland | Desert | Savannah |
| Row 96 | Peak | Plains | Meadow (entrance, next to the gate at col 92) |
| Row 97 | Mountain | Rocky Beach | Forest |
| Row 98 | Marshland | Wetland | Swamp |

The game lets the player rearrange areas, so any layout is true to the game. Neighbours link up, down, left and right.

### Links (109 = 107 drawn, with Mt. Silver's 9 replaced by the game layout's 10, + S.S. Aqua ↔ S.S. Anne)
Each link goes both ways unless its gate says otherwise.

| # | From | To | Gate |
|---|---|---|---|
| 1 | `lakeOfRage` | `route43` | None |
| 2 | `bellTower` | `ecruteakCity` | Rainbow Wing into Bell Tower (all five games need it to climb past 1F); none back to Ecruteak |
| 3 | `burnedTower` | `ecruteakCity` | None |
| 4 | `dragonsDen` | `blackthornCity` | None |
| 5 | `mtSilver1F` | `mtSilver` | None |
| 6 | `mtSilver1FTop` | `mtSilver1FN` | None (v0.59; was 1F with Rock Climb) |
| 6a | `mtSilver1FN` | `mtSilverMountainside` | None (v0.59) |
| 7 | `mtSilver2F` | `mtSilver1F` | Surf + Waterfall + Rock Climb (v0.59: HG/SS's Moltres chamber; was free, from Crystal's rooms) |
| 8 | `mtSilver3F` | `mtSilver1F` | Surf + Waterfall (HG/SS's Expert Belt chamber; HG/SS only) |
| 9 | `mtSilverMountainside` | `mtSilver1F` | Rock Climb (HG/SS lower mountainside) |
| 10 | `mtSilverTop` | `mtSilver1FTop` | None (v0.59; was Rock Climb, which the way up already needs) |
| 11 | ~~`mtSilverTop`~~ | ~~`mtSilver2F`~~ | Removed v0.59 (Crystal's Room 2 → Room 3) |
| 12 | `mtSilver4F` | `mtSilverTop` | Rock Climb |
| 13 | `mtSilverSummit` | `mtSilver4F` | Rock Climb |
| 14 | `mtSilver` | `route28` | None |
| 15 | `route38` | `ecruteakCity` | None |
| 16 | `route38` | `route39` | None |
| 17 | `ecruteakCity` | `route42` | None |
| 18 | `mahoganyTown` | `teamRocketHQ` | None |
| 19 | `blackthornCity` | `route45` | None |
| 20 | `route39` | `olivineCity` | None |
| 21 | `pokeathlonDome` | `nationalPark` | None |
| 22 | `route37` | `route36` | None (Sudowoodo is not a gate) |
| 23 | `sproutTower` | `violetCity` | None |
| 24 | `olivineCity` | `route40` | None |
| 25 | `nationalPark` | `route36` | None |
| 26 | `nationalPark` | `route35` | None |
| 27 | `route36` | `route35` | Cut (tree on the Route 35 connector) |
| 28 | `route36` | `ruinsOfAlph` | None (Sudowoodo is not a gate) |
| 29 | `violetCity` | `route31` | None |
| 30 | `violetCity` | `route32` | None |
| 31 | `route31` | `route30` | None |
| 32 | `route45` | `route46` | None, and **one way only from v0.59**: the games' ledges only go down from Route 45 to Route 46 |
| 33 | `route40` | `route41` | Surf |
| 34 | `whirlIslandsB3F` | `whirlIslandsB2F` | None (Surf, already needed to enter, reaches B3F) |
| 35 | `route35` | `goldenrodCity` | None |
| 36 | `ruinsOfAlph` | `unionCaveB1FN` | Surf (B1F's pond). v0.59: was `unionCave` |
| 37 | `route32` | `unionCave` | None |
| 38 | `route30` | `cherrygroveCity` | None |
| 39 | `unionCave1FS` | `unionCaveB1F` | None (south stairs). v0.59: was `unionCave` |
| 39a | `unionCave` | `unionCaveB1FN` | None (north stairs; v0.59) |
| 40 | `route46` | `route29` | None |
| 41 | `route48` | `route47` | None (through Cliff Cave's upper path in the games) |
| 42 | `cliffCave` | `route47` | None |
| 43 | `whirlIslandsB1F` | `whirlIslands` | Flash (both floors are dark) |
| 44 | `slowpokeWellB1F` | `slowpokeWell` | Surf + Strength (two-item gate) |
| 45 | `unionCaveB1F` | `unionCaveB2F` | Surf |
| 46 | `tohjoFalls` | `route27` | Surf |
| 47 | `slowpokeWell` | `azaleaTown` | None |
| 48 | `unionCave` | `unionCave1FS` | None (v0.59, straight through 1F as in Crystal; was `unionCaveB2F` ↔ `unionCave1FS` with Surf) |
| 49 | `cherrygroveCity` | `route29` | None |
| 50 | `route29` | `newBarkTown` | None |
| 51 | `route27` | `route26` | None |
| 52 | `route26` | `route23 (Kanto)` | None — settled |
| 53 | `mtMortar1F3` | `mtMortar1F2` | Surf + Waterfall (all of 2F needs both in every home game) |
| 54 | `icePathB3F` | `icePathB2F` | Strength (B3F opens once B1F's boulders fill the holes) |
| 55 | `mtMortar1F2` | `mtMortar` | None |
| 56 | `icePathB2F` | `icePathB1F` | None (drop through the holes) |
| 57 | `mtMortarB1F` | `mtMortar` | None |
| 58 | `mtMortar` | `route42` | None |
| 59 | `route43` | `mahoganyTown` | None |
| 60 | `icePathB1F` | `icePath` | None |
| 61 | `ecruteakCity` | `route37` | None |
| 62 | `route42` | `mahoganyTown` | None |
| 63 | `mahoganyTown` | `route44` | None |
| 64 | `route44` | `icePath` | None |
| 65 | `icePath1FE` | `blackthornCity` | None (v0.59; was `icePath` ↔ Blackthorn with Strength). New with it: `icePathB3F` ↔ `icePathB2FE` ↔ `icePathB1FE` ↔ `icePath1FE`, no gates. See Split Floors |
| 66 | `teamRocketHQ` | `teamRocketHQB2F` | None |
| 67 | `teamRocketHQB2F` | `teamRocketHQB3F` | None |
| 68 | `sSAqua` | `olivineCity` | Olivine → S.S. Aqua: S.S. Ticket; back: none — settled |
| 69 | `route36` | `violetCity` | None (Sudowoodo is not a gate) |
| 70 | `route31` | `darkCaveW` | Flash into Dark Cave; none back to Route 31 |
| 71 | `darkCaveW` | `darkCaveE` | Surf + Flash (the halves are joined by water, and both are dark) |
| 72 | `darkCaveE` | `route45` | Flash into Dark Cave; none out to Route 45 |
| 73 | `battleFrontier` | `route40` | None |
| 74 | `whirlIslandsBottom` | `whirlIslandsB3F` | None (kept as drawn: Lugia stays at the bottom; in the games the chamber is off B2F) |
| 75 | `ruinsOfAlph` | `route32` | None |
| 76 | `route28` | `route23 (Kanto)` | None — settled |
| 77 | `safariZoneMeadow` | `safariZoneGate` | Johto Safari Pass into the Safari Zone (Gate → Meadow); none back, like Kanto's |
| 78 | `safariZoneGate` | `route48` | None |
| 79 | `cliffCave2F` | `cliffCave` | None |
| 80 | `whirlIslandsB2F` | `whirlIslandsB1F` | Flash into B1F; none into B2F (lit in HG/SS) |
| 81 | `cliffCave` | `cliffCaveB1F` | None |
| 82 | `goldenrodCity` | `route34` | None |
| 83 | `route34` | `ilexForest` | Cut (Ilex Forest's Cut tree; Azalea side is free, as in the games where you enter from Azalea) |
| 84 | `route47` | `cliffEdgeGate` | None |
| 85 | `cliffEdgeGate` | `cianwoodCity` | None |
| 86 | `cianwoodCity` | `route41` | Surf |
| 87 | `route41` | `whirlIslands` | Into Whirl Islands: Whirlpool + Flash; back to Route 41: Whirlpool (entrances are ringed by whirlpools; Surf is already needed for Route 41) |
| 88 | `newBarkTown` | `route27` | Surf |
| 89 | `ilexForest` | `azaleaTown` | None |
| 90 | `azaleaTown` | `route33` | None |
| 91 | `route33` | `unionCave1FS` | None |
| 92 | `safariZoneWasteland` | `safariZoneDesert` | None |
| 93 | `safariZoneDesert` | `safariZoneSavannah` | None |
| 94 | `safariZonePeak` | `safariZonePlains` | None |
| 95 | `safariZonePlains` | `safariZoneMeadow` | None |
| 96 | `safariZoneMountain` | `safariZoneRockyBeach` | None |
| 97 | `safariZoneRockyBeach` | `safariZoneForest` | None |
| 98 | `safariZoneMarshland` | `safariZoneWetland` | None |
| 99 | `safariZoneWetland` | `safariZoneSwamp` | None |
| 100 | `safariZoneWasteland` | `safariZonePeak` | None |
| 101 | `safariZoneDesert` | `safariZonePlains` | None |
| 102 | `safariZoneSavannah` | `safariZoneMeadow` | None |
| 103 | `safariZonePeak` | `safariZoneMountain` | None |
| 104 | `safariZonePlains` | `safariZoneRockyBeach` | None |
| 105 | `safariZoneMeadow` | `safariZoneForest` | None |
| 106 | `safariZoneMountain` | `safariZoneMarshland` | None |
| 107 | `safariZoneRockyBeach` | `safariZoneWetland` | None |
| 108 | `safariZoneForest` | `safariZoneSwamp` | None |
| 109 | `sSAqua` | `sSAnne (Kanto)` | S.S. Ticket both ways — settled |

---

## Hoenn Region (SETTLED — v0.58)

**Status: built in v0.58.** Places, links, ships, items, wild Pokémon, the Hoenn start, both Day Cares, 8 gyms, the Hoenn League and Steven are in the game. Trainer Hill, Battle Resort and Contest battles come after 1.0.

**Scope:** the Hoenn map (places, links, gates, heal and shop spots, travel times) and its wild Pokémon. Gyms, trainers and badges were added to the same version (Jack, Dec 29, 2026): Gym Building Guide → Hoenn Gyms, League and Steven.

### Decisions (Jack, Dec 26, 2026)
- **Underwater Pokémon use a new `dive` method** on the route itself, like Surf: a Dive checkbox that needs the Dive HM. Six routes have it: 107, 124, 126, 128, 129 and 130. Relicanth and Clamperl live nowhere else in Hoenn.
- **DexNav and Mirage Spot Pokémon are left out.** Every one PokeProf doesn't already have is from Generations 4–6 (Gible, Axew, Larvesta…) and waits for its own region, like the Johto trim. Hordes add no new species, so they're left out too.
- **Latias and Latios roam every route**, about 1 in 800 each per route, Lv 30–40, the same as Raikou, Entei and Suicune. That is every Hoenn grass or desert table on a route (19 spots).
- **Hoenn is a start region:** Littleroot Town with Zigzagoon.

### More decisions (confirmed by Jack, Dec 29, 2026)
1. **Reaching Hoenn:** see Ships below.
2. **Starters:** Treecko in Petalburg Woods, Torchic in Fiery Path, Mudkip in Route 117 Surf.
3. **Kyogre and Groudon share the bottom of the Cave of Origin**, where Ruby, Sapphire and both remakes have them. Emerald's Marine Cave and Terra Cave move around, so they're left out.
4. **Jirachi in Meteor Falls (B1F Back)** and **Deoxys at the top of Sky Pillar** (its ORAS spot). Jirachi has no wild spot in any game, so this one is a theme pick.
5. **Four new items:** HM Dive, Go-Goggles (desert), Magma Emblem (Magma Hideout) and the **Hoenn Safari Pass**. Price 100, full shop, once per aide. The pass works like Kanto's and Johto's: Route 121 → Area 1 needs it, the way back doesn't. (Ruby, Sapphire and Emerald ask for a Pokéblock Case; the remakes let you in free. Jack chose the pass to match the other regions.)
6. **No bikes.** The Mach and Acro Bikes only block links in Ruby/Sapphire/Emerald; ORAS opens those same links without one.
7. **Floors that share one wild table can be one place, but only if the travel time stays true:** the time is the full measured walk, never capped, and every way through the place really crosses all of it. Combined: Mt. Pyre 2F–3F and 4F–6F, Mirage Tower, Artisan Cave, Seafloor Cavern's rooms, Cave of Origin B1F–B3F, Sky Pillar 1F–2F and 3F–4F.
   - **Mt. Pyre 1F is its own place:** the path to the summit leaves from 1F, so combining it with 2F–3F charged 7 for a walk of about 5.
   - **Magma Hideout is four places, one per floor:** as one place it measured 54, more than twice the slowest place in the game (it had been capped at 24).
8. **Abandoned Ship and Sea Mauville are one place** (same spot on Route 108), as are the Battle Tower, Battle Frontier and Battle Resort.
9. **Left out:** Southern Island (empty, since the Latis roam), Mr. Briney's boat (only runs for part of the story), Trick House, Contest Halls, Seaside Cycling Road, Birth Island, Navel Rock. Faraway Island isn't a place either, but it is drawn on the world map as scenery (Map System → World Map Look → World Plan). Mauville's Game Corner has no Pokémon prizes, so there's no Game Corner place.
10. **Altering Cave (Hoenn) is in,** named that way to tell it from the Sevii Islands' Altering Cave (Jack). Emerald only, off the Route 110 side of Route 103's water, reachable on foot from Route 110. Same nine Pokémon as the Sevii one: Zubat, Mareep, Pineco, Houndour, Teddiursa, Aipom, Shuckle, Stantler, Smeargle.
11. **Trainer Hill is in** (Jack: like the Battle Tower), off Route 111 South. It heals (Emerald has a nurse there), has no wild Pokémon, and gets a "Coming later: Trainer Hill battles" note like Battle Frontier.
12. **Travel time is always the time to walk through, like a route** (Jack, Dec 29, 2026: "that should be true everywhere"). No "1 per floor" for towers and hideouts and no flat Safari value in Hoenn. Kanto, Johto and Sevii follow the same rule from v0.58 (Travel & Location System → Measured Travel Times).

### Sources
- **Ruby, Sapphire, Emerald:** `pokeruby` and `pokeemerald` (pret), pinned in the config — wild tables, map files and scripts.
- **Omega Ruby, Alpha Sapphire:** no decompilation exists. The slot tables come from `altissimo1.github.io` (GitHub, pinned). Checked two ways (Dec 26, 2026): its Ruby/Sapphire/Emerald tables match the game code in all 762 comparisons once rooms are matched by content, and its ORAS tables match PokéAPI's in all 94 that both have outside Mirage Spots.
- **Weights:** Ruby + Sapphire + Emerald + ½(Omega Ruby + Alpha Sapphire), about 400 a table. Where ORAS has both short and long grass, the two tables are averaged. ORAS odds: land 10% × 9 slots then 5/4/1; rods 60/35/5 — taken from the source's own rates.
- **Not checked against a second source:** ORAS tables PokéAPI lacks (mostly sea routes and Seafloor Cavern).

### Wild Pokémon
- 104 places with wild Pokémon, 321 tables, 1,042 rows, 167 species. Kanto, Johto and Sevii rows are unchanged apart from Bell Tower's split.
- **Obtainable species go from 346 to 445** (by catching, evolving or breeding). All of 252–386 are covered.
- **Methods:** `grass` outdoors (including the Route 111 desert, Petalburg Woods, Jagged Pass, Mt. Pyre outside and the Safari Zone), `cave` in dungeons. Route 115's grass needs Surf to reach, so its rows get `hm-surf`.
- **Mirage Island** is its own place off Route 130 with its Wynaut-only table. In the games it appears at random; here it is always there.
- **Feebas** is on Route 119 with every rod, about 1 in 80 (from ORAS; Ruby/Sapphire/Emerald's six hidden tiles aren't in the game's tables).

| Added species | Where | Level | Odds |
|---|---|---|---|
| Treecko / Torchic / Mudkip | Petalburg Woods / Fiery Path / Route 117 Surf | 5 | about 1 in 134 |
| Lileep, Anorith | Mirage Tower (their fossils' spot in Emerald) | 20 | about 1 in 134 each |
| Castform | Route 119 (Weather Institute gift) | 25–30 | about 1 in 134 |
| Beldum | Granite Cave – Steven's Room (Steven's gift) | 1–5 | about 1 in 134 |
| Regirock / Regice / Registeel | Desert Ruins / Island Cave / Ancient Tomb | 40 | 1 in 400 (birds tier) |
| Latias, Latios | every route's land table (19) | 30–40 | 1 in 800 each per route |
| Kyogre, Groudon | Cave of Origin – Depths | 45–70 | 1 in 750 each (cover tier) |
| Rayquaza | Sky Pillar – Top | 70 | 1 in 750 (cover tier) |
| Jirachi / Deoxys | Meteor Falls – B1F Back / Sky Pillar – Top | 5 / 30–80 | 1 in 5,000 (mythical tier) |

- **Five legendary rooms have no wild Pokémon in the games**, so each borrows a table: Desert Ruins from the Route 111 desert, Island Cave from Granite Cave 1F, Ancient Tomb from Scorched Slab, Cave of Origin – Depths from the floor above, Sky Pillar – Top from 5F.

### Gates
- **Same rules as Johto:** a gate only where every home game needs the item; per direction; Pokémon blockers and story events aren't gates; ledges count both ways.
- **How they were found:** a step-by-step walk of the Ruby/Sapphire and Emerald map files (collision, height, ledges, currents, waterfalls, diving, bikes, Cut trees, rocks, boulders), then relaxed where ORAS needs less (from the ORAS source's access notes and Bulbapedia).
- **Dark in every home game, so Flash to enter:** Granite Cave B1F and B2F, Victory Road B1F and B2F (both halves of each B1F).
- **ORAS drops Rock Smash** from Victory Road and Seafloor Cavern, so both need only Strength (plus Surf in the Cavern).
- **Shoal Cave's Ice Room:** Strength, or the Mach Bike in ORAS. A gate can't say "either", so Strength is used.
- **Dive is `hm-dive`**, on the standard HM row, effect `unlock-dive`.

### As Built (v0.58)
- **Wild tables** come from `tools/encounter_config.json` through `tools/encounter_builder.py`, like every other region. A region marked `"planned": true` in the config is still skipped by the normal build (`--planned FILE` builds it into FILE for checking); nothing is marked now.
- **`mapLabel` on a place** (new, optional, `locations.js`): a shorter name used only on the map. Hoenn's Safari areas read "Safari 1" to "Safari 6" there because the full names ran into each other; the League reads "Pokémon League". Everywhere else shows `name`.
- **`defaultEncounterMethod`:** the land method, else `surf`, else `grass`, as in Johto.
- **"Coming later" notes:** Trainer Hill and Battle Resort.
- **Leaving Hoenn's starting area takes one HM ($100, Littleroot's shop), and the choice matters.** Rock Smash opens Rusturf Tunnel and the walk to Mauville and Slateport. Surf opens the short way, Route 103 → Route 110, but owning Surf also adds Route 110's water Pokémon (Lv 5–35, over half its encounters) while a team with no badges is capped at Lv 15. Measured with a Lv 15 team of six, Littleroot → Slateport, 30 tries each: Rock Smash 30 arrived, about 26 minutes; Surf 15 arrived within a day. Without either, 24 places are open, with three gyms (Rustboro, Petalburg, Lavaridge) and no ship.
- **Surf gets no special treatment (Jack, Dec 29, 2026: "the game should operate as it does in every other region").** Owning Surf adds water Pokémon to every place that has them, in every region: a Lv 15 team with Surf reaches Cerulean from Pallet within a day 15 times in 30, and never makes it to Cinnabar over Route 21.
- **Mr. Briney's boat stays out (Jack, Dec 29, 2026).** It was offered as a free way from Route 104 South to Dewford and Slateport. Jack's rule: it's fine for part of a region to be closed until the aide has the HMs. The aide can still leave Littleroot and reach 24 places with nothing bought.

### Map (APPROVED by Jack — position and look Dec 26, 2026; every dot Dec 29, 2026)
- **Position:** Hoenn sits southwest, below Johto, across open sea: columns 62.5–97.5, rows 107.5–125. The world map grows about 16 squares to the west and 1 to the south.
- **Shape:** from the real in-game map, stitched from the Emerald map files. The mainland is 1 square to 20 tiles; the eastern sea is squeezed to 30 tiles a square. The coast was then loosened in the World Plan's land style (the first preview was close to a rectangle), with fixes from Jack's Dec 29, 2026 review (World Plan → Land review). Dots, links and land shapes are in `tools/world_map.py`.
- **Rules:** all 98 drawn lines run straight or at 45°, no two dots are closer than 1 square, and no line crosses another place's dot. **One exception (v0.59, approved by Jack from a picture):** the Safari Zone Gate is 0.7 of a square from Route 121, because the coast leaves no room for a full one.
- **Dungeon dots:** Meteor Falls (5 places); Granite Cave (4); New Mauville (2 places); Magma Hideout (4 places); Mt. Pyre (5 places); Shoal Cave (3); Seafloor Cavern (2 places); Cave of Origin (4 places); Sky Pillar (4 places); Victory Road (3). The Safari Zone keeps a dot per area, like Kanto and Johto. The Cable Car is an ordinary line for now.
- **Ferry lane:** Slateport → south coast → Battle Resort; a branch runs north between Routes 132 and Pacifidlog, past Lilycove, and joins the S.S. Aqua lane at (90, 105.5).
- **Dots (column, row):** Route 115 (63.5, 112.5), Meteor Falls (63.5, 110.5), Route 114 (65, 109), Desert Underpass (64, 108), Fallarbor Town (66.5, 107.5), Route 113 (69.5, 107.5), Route 111 North (73, 107.5), Route 111 Desert (73, 110), Mirage Tower (74, 109), Desert Ruins (74, 111), Route 111 South (73, 112.5), Mauville City (73, 114.5), Route 112 North (71.5, 109), Fiery Path (71.5, 110), Route 112 South (71.5, 111), Mt. Chimney (69.5, 109), Jagged Pass (69.5, 111), Magma Hideout (68.5, 110), Lavaridge Town (70, 112.5), Rustboro City (63.5, 114.5), Route 116 (65.5, 114.5), Rusturf Tunnel (67, 114.5), Verdanturf Town (68.5, 114.5), Route 117 (70.5, 114.5), Pokemon Daycare Hoenn (70.5, 113.5), Route 104 North (63.5, 116.5), Petalburg Woods (63.5, 118), Route 104 South (63.5, 119.5), Petalburg City (65, 119.5), Route 102 (67, 119.5), Oldale Town (68.5, 119.5), Route 101 (68.5, 120.5), Littleroot Town (68.5, 121.5), Route 103 (70, 118), Route 110 (73, 118), New Mauville (74, 117), Slateport City (73, 121), Route 109 (73, 123.5), Route 108 (71.5, 125), Abandoned Ship (71.5, 124), Route 107 (68.5, 125), Dewford Town (66, 125), Route 106 (65, 124), Granite Cave (64, 125), Route 105 (63.5, 122.5), Island Cave (62.5, 121.5), Route 118 (77.5, 114.5), Route 119 (77.5, 110.5), Fortree City (80.5, 107.5), Route 120 (82, 109), Ancient Tomb (81, 110), Scorched Slab (83, 108), Route 121 (85, 112), Safari Zone Gate (85.5, 111.5), Area 1 (86.5, 110.5), Area 2 (85.5, 110.5), Area 3 (85.5, 109.5), Area 4 (86.5, 109.5), Area 5 (87.5, 110.5), Area 6 (87.5, 109.5), Route 122 (85, 113), Mt. Pyre (86, 113), Route 123 (83.5, 114.5), Lilycove City (88, 112), Team Aqua Hideout (89, 111), Route 124 (91, 112), Route 125 (93, 110), Shoal Cave (93, 109), Mossdeep City (95, 112), Route 126 (91, 115), Sootopolis City (91, 116.5), Cave of Origin (92, 116.5), Route 127 (95, 115), Route 128 (95, 119), Seafloor Cavern (93.5, 119), Ever Grande City (97.5, 119), Victory Road (97.5, 117.5), Pokémon League (97.5, 116), Route 129 (95, 121), Route 130 (92, 121), Mirage Island (92, 122), Route 131 (89.5, 121), Sky Pillar (89.5, 120), Pacifidlog Town (87, 121), Route 132 (84, 121), Route 133 (80.5, 121), Route 134 (76.5, 121), Sealed Chamber (76.5, 122), S.S. Tidal (74, 122), Battle Resort (88, 124), Artisan Cave (89, 124), Pokemon Daycare Battle Resort (88, 123), Altering Cave (Hoenn) (72, 117), Trainer Hill (74, 113.5).

### Safari Zone Gate (v0.59, Jack)
- **Safari Zone Gate (Hoenn)** (`hoennSafariGate`, map name "Safari Gate"): between Route 121 and Area 1, replacing their direct link. Heals, no shop, no wild Pokémon, travel time 1, like Johto's Safari Zone Gate.
- **It heals because it has a PC,** the same as the Day Cares (Healing Spots). It is the games' Safari Zone entrance building on Route 121.
- **Gate:** none to reach it; the Hoenn Safari Pass from the gate into Area 1, not on the way back.
- **Map:** the six Safari dots move half a square up and half a square right, in the same arrangement. The gate's name is drawn **beside** its dot (`"labelSide": "right"` in `locations.js`, new and optional), because below it would cover Route 121. Any other crowded place can use the same field.

### Places (129, of which 9 are hidden halves)
*(Hidden halves are the rows numbered 60a, 71a and so on. They're named here by half; the game shows the floor's name. See Hidden Halves.)*

Heals and shops follow Kanto's pattern: every town heals, Littleroot (Birch's Lab) and Lilycove (Dept. Store) get the full shop, other towns the basic one. Dewford and Pacifidlog have no Poké Mart in the games; they get the basic shop like Cianwood. Steps are total (grass or cave / Surf / plain), measured like Johto's; sea crossings are averaged over the whole shared edge. `travelTime` is the full measured walk, with no cap; at a dead end it only counts when a Wandering aide leaves.

| # | `locationId` | Name | Heals | Shop | Wild tables | Steps | `travelTime` | Notes |
|---|---|---|---|---|---|---|---|---|
| 1 | `littlerootTown` | Littleroot Town | ✓ | full | – | – | 1 |  |
| 2 | `oldaleTown` | Oldale Town | ✓ | basic | – | – | 1 |  |
| 3 | `petalburgCity` | Petalburg City | ✓ | basic | Surf, rods | – | 1 |  |
| 4 | `rustboroCity` | Rustboro City | ✓ | basic | – | – | 1 |  |
| 5 | `dewfordTown` | Dewford Town | ✓ | basic | Surf, rods | – | 1 |  |
| 6 | `slateportCity` | Slateport City | ✓ | basic | Surf, rods | – | 1 |  |
| 7 | `mauvilleCity` | Mauville City | ✓ | basic | – | – | 1 |  |
| 8 | `verdanturfTown` | Verdanturf Town | ✓ | basic | – | – | 1 |  |
| 9 | `lavaridgeTown` | Lavaridge Town | ✓ | basic | – | – | 1 |  |
| 10 | `fallarborTown` | Fallarbor Town | ✓ | basic | – | – | 1 |  |
| 11 | `fortreeCity` | Fortree City | ✓ | basic | – | – | 1 |  |
| 12 | `lilycoveCity` | Lilycove City | ✓ | full | Surf, Rock Smash, rods | – | 1 |  |
| 13 | `mossdeepCity` | Mossdeep City | ✓ | basic | Surf, rods | – | 1 |  |
| 14 | `sootopolisCity` | Sootopolis City | ✓ | basic | Surf, rods | – | 1 |  |
| 15 | `pacifidlogTown` | Pacifidlog Town | ✓ | basic | Surf, rods | – | 1 |  |
| 16 | `everGrandeCity` | Ever Grande City | ✓ |  | Surf, rods | – | 1 | The seaside half, with the Pokémon Center by Victory Road |
| 17 | `hoennPokemonLeague` | Pokémon League (Hoenn) | ✓ | basic | – | – | 1 |  |
| 18 | `route101` | Route 101 |  |  | land | 26 (10/0/16) | 3 |  |
| 19 | `route102` | Route 102 |  |  | land, Surf, rods | 59 (17/0/42) | 6 |  |
| 20 | `route103` | Route 103 |  |  | land, Surf, rods | 79 (10/25/44) | 8 |  |
| 21 | `route104S` | Route 104 - South |  |  | land, Surf, rods | 41 (5/4/31) | 3 |  |
| 22 | `route104N` | Route 104 - North |  |  | land, Surf, rods | 41 (2/16/23) | 4 |  |
| 23 | `route105` | Route 105 |  |  | Surf, rods | 87 (0/77/10) | 13 |  |
| 24 | `route106` | Route 106 |  |  | Surf, rods | 42 (0/23/19) | 5 |  |
| 25 | `route107` | Route 107 |  |  | Surf, Dive, rods | 61 (0/59/2) | 10 |  |
| 26 | `route108` | Route 108 |  |  | Surf, rods | 42 (0/40/2) | 7 |  |
| 27 | `route109` | Route 109 |  |  | Surf, rods | 57 (0/44/14) | 8 |  |
| 28 | `route110` | Route 110 |  |  | land, Surf, rods | 120 (15/18/87) | 10 |  |
| 29 | `route111S` | Route 111 - South |  |  | Surf, Rock Smash, rods | 65 (0/0/65) | 3 |  |
| 30 | `route111Desert` | Route 111 - Desert |  |  | land | 32 (22/0/10) | 5 |  |
| 31 | `route111N` | Route 111 - North | ✓ |  | – | 36 (0/0/36) | 2 | Old lady's rest house |
| 32 | `route112S` | Route 112 - South |  |  | land | 35 (2/0/33) | 2 |  |
| 33 | `route112N` | Route 112 - North |  |  | land | 20 (7/0/13) | 2 |  |
| 34 | `route113` | Route 113 |  |  | land | 108 (35/0/73) | 11 |  |
| 35 | `route114` | Route 114 |  |  | land, Surf, Rock Smash, rods | 103 (8/6/88) | 7 |  |
| 36 | `route115` | Route 115 |  |  | land, Surf, rods | 68 (1/9/58) | 5 |  |
| 37 | `route116` | Route 116 |  |  | land | 58 (13/0/46) | 5 |  |
| 38 | `route117` | Route 117 |  |  | land, Surf, rods | 60 (5/0/55) | 4 |  |
| 39 | `route118` | Route 118 |  |  | land, Surf, rods | 62 (12/8/42) | 6 |  |
| 40 | `route119` | Route 119 | ✓ |  | land, Surf, rods | 212 (73/3/136) | 22 | Weather Institute bed |
| 41 | `route120` | Route 120 |  |  | land, Surf, rods | 150 (31/9/110) | 13 |  |
| 42 | `route121` | Route 121 |  |  | land, Surf, rods | 56 (12/0/43) | 5 |  |
| 43 | `route122` | Route 122 |  |  | Surf, rods | 43 (0/38/5) | 7 |  |
| 44 | `route123` | Route 123 |  |  | land, Surf, rods | 136 (18/0/118) | 10 |  |
| 45 | `route124` | Route 124 |  |  | Surf, Dive, rods | 85 (0/82/2) | 14 |  |
| 46 | `route125` | Route 125 |  |  | Surf, rods | 29 (0/18/11) | 4 |  |
| 47 | `route126` | Route 126 |  |  | Surf, Dive, rods | 43 (0/43/0) | 7 |  |
| 48 | `route127` | Route 127 |  |  | Surf, rods | 34 (0/34/1) | 6 |  |
| 49 | `route128` | Route 128 |  |  | Surf, Dive, rods | 41 (0/36/5) | 6 |  |
| 50 | `route129` | Route 129 |  |  | Surf, Dive, rods | 48 (0/48/0) | 8 |  |
| 51 | `route130` | Route 130 |  |  | Surf, Dive, rods | 81 (0/81/0) | 14 |  |
| 52 | `route131` | Route 131 |  |  | Surf, rods | 50 (0/50/0) | 8 |  |
| 53 | `route132` | Route 132 |  |  | Surf, rods | 92 (0/84/8) | 14 |  |
| 54 | `route133` | Route 133 |  |  | Surf, rods | 87 (0/79/9) | 14 |  |
| 55 | `route134` | Route 134 |  |  | Surf, rods | 57 (0/47/10) | 8 |  |
| 56 | `petalburgWoods` | Petalburg Woods |  |  | land | 58 (25/0/33) | 7 |  |
| 57 | `rusturfTunnel` | Rusturf Tunnel |  |  | land, Rock Smash | 18 (18/0/0) | 4 |  |
| 58 | `graniteCave1F` | Granite Cave 1F |  |  | land | 30 (29/0/1) | 6 |  |
| 59 | `graniteCaveB1F` | Granite Cave - B1F |  |  | land | 5 (4/0/1) | 1 |  |
| 60 | `graniteCaveB2F` | Granite Cave - B2F |  |  | land, Rock Smash | 61 | 12 | v0.59; was 5 as a dead end |
| 60a | `graniteCaveB1FW` | Granite Cave - B1FW |  |  | as B1FE | 42 | 8 | v0.59 |
| 60b | `graniteCave1FW` | Granite Cave - 1FW |  |  | as 1FE | 37 | 7 | v0.59 |
| 61 | `graniteCaveStevensRoom` | Granite Cave - Steven's Room |  |  | land | 11 (11/0/0) | 2 |  |
| 62 | `fieryPath` | Fiery Path |  |  | land | 45 (43/0/2) | 9 |  |
| 63 | `mtChimney` | Mt. Chimney |  |  | – | 8 (0/0/8) | 1 |  |
| 64 | `jaggedPass` | Jagged Pass |  |  | land | 33 (3/0/30) | 2 |  |
| 65 | `magmaHideout` | Magma Hideout 1F |  |  | land | 75 (69/0/6) | 14 | Emerald only |
| 66 | `magmaHideout2F` | Magma Hideout - 2F |  |  | land | 80 (74/0/6) | 15 | Emerald only |
| 67 | `magmaHideout3F` | Magma Hideout - 3F |  |  | land | 60 (55/0/5) | 11 | Emerald only |
| 68 | `magmaHideout4F` | Magma Hideout - 4F |  |  | land | 100 (92/0/8) | 15 | Emerald only; Groudon's room in Emerald |
| 69 | `meteorFalls1F` | Meteor Falls 1F |  |  | land, Surf, rods | 38 (26/8/4) | 7 |  |
| 70 | `meteorFalls1FBack` | Meteor Falls - 1F Back |  |  | land, Surf, rods | 18 (10/6/3) | 3 |  |
| 71 | `meteorFallsB1F` | Meteor Falls - B1F |  |  | land, Surf, rods | 32 (16/15/1) | 6 |  |
| 71a | `meteorFalls1FN` | Meteor Falls - 1F North |  |  | as 1F | 3 | 1 | v0.59 |
| 71b | `meteorFalls1FBackW` | Meteor Falls - 1F Back West |  |  | as 1F Back | 39 | 8 | v0.59 |
| 71c | `meteorFallsB1FE` | Meteor Falls - B1F East |  |  | as B1F | 28 (11/17/0) | 5 | v0.59 |
| 72 | `meteorFallsB1FBack` | Meteor Falls - B1F Back |  |  | land, Surf, rods | 15 (6/9/0) | 2 |  |
| 73 | `meteorFallsStevensCave` | Meteor Falls - Steven's Cave |  |  | land | – | 6 | Emerald only |
| 74 | `desertRuins` | Desert Ruins |  |  | land | 23 (19/0/4) | 3 | Regirock |
| 75 | `islandCave` | Island Cave |  |  | land | 23 (19/0/4) | 3 | Regice |
| 76 | `ancientTomb` | Ancient Tomb |  |  | land | 23 (19/0/4) | 3 | Registeel |
| 77 | `mirageTower` | Mirage Tower |  |  | land | 108 (102/0/6) | 17 | Emerald only |
| 78 | `desertUnderpass` | Desert Underpass |  |  | land | 130 (130/0/0) | 21 | Emerald only |
| 79 | `newMauvilleEntrance` | New Mauville - Entrance |  |  | land | 6 (6/0/0) | 1 |  |
| 80 | `newMauville` | New Mauville |  |  | land | 14 (13/0/1) | 2 |  |
| 81 | `mtPyre1F` | Mt. Pyre 1F |  |  | land | 20 (19/0/1) | 4 |  |
| 82 | `mtPyre2F` | Mt. Pyre - 2F-3F |  |  | land | 31 (30/0/1) | 6 |  |
| 83 | `mtPyre4F` | Mt. Pyre - 4F-6F |  |  | land | 97 (89/0/8) | 15 |  |
| 84 | `mtPyreExterior` | Mt. Pyre - Exterior |  |  | land | 90 (10/0/80) | 6 |  |
| 85 | `mtPyreSummit` | Mt. Pyre - Summit |  |  | land | 43 (3/0/40) | 2 |  |
| 85a | `hoennSafariGate` | Safari Zone Gate (Hoenn) | ✓ |  | none | – | 1 | v0.59; see Safari Zone Gate |
| 86 | `hoennSafariArea1` | Safari Zone (Hoenn) - Area 1 |  |  | land, Surf, rods | 47 (9/0/38) | 4 |  |
| 87 | `hoennSafariArea2` | Safari Zone (Hoenn) - Area 2 |  |  | land, Surf, rods | 42 (6/0/37) | 3 |  |
| 88 | `hoennSafariArea3` | Safari Zone (Hoenn) - Area 3 |  |  | land, Surf, rods | 42 (13/0/30) | 3 |  |
| 89 | `hoennSafariArea4` | Safari Zone (Hoenn) - Area 4 |  |  | land, Surf, Rock Smash, rods | 32 (6/0/26) | 2 |  |
| 90 | `hoennSafariArea5` | Safari Zone (Hoenn) - Area 5 |  |  | land, Surf, rods | 23 (6/0/17) | 2 | Emerald only |
| 91 | `hoennSafariArea6` | Safari Zone (Hoenn) - Area 6 |  |  | land, Rock Smash | 42 (5/0/37) | 2 | Emerald only |
| 92 | `aquaHideout` | Team Aqua Hideout |  |  | Surf, rods | 177 (0/39/138) | 11 |  |
| 93 | `abandonedShip` | Abandoned Ship |  |  | Surf, rods | 79 (55/6/18) | 10 | Sea Mauville in ORAS |
| 94 | `shoalCave` | Shoal Cave |  |  | land, Surf, Rock Smash, rods | 78 | 16 | v0.59; was 10 |
| 94a | `shoalCaveStairs` | Shoal Cave - Stairs Room |  |  | as Lower Room | 26 | 5 | v0.59 |
| 94b | `shoalCaveInner` | Shoal Cave - Inner Room |  |  | as Shoal Cave | 83 | 17 | v0.59 |
| 95 | `shoalCaveLower` | Shoal Cave - Lower Rooms |  |  | land | 30 | 6 |  |
| 96 | `shoalCaveIce` | Shoal Cave - Ice Room |  |  | land | 64 (32/0/32) | 6 |  |
| 97 | `seafloorCavernEntrance` | Seafloor Cavern - Entrance |  |  | Surf, rods | 10 (0/4/6) | 1 |  |
| 98 | `seafloorCavern` | Seafloor Cavern |  |  | land, Surf, Rock Smash, rods | 159 (46/111/2) | 22 |  |
| 99 | `caveOfOriginEntrance` | Cave of Origin - Entrance |  |  | land | 16 (16/0/0) | 3 |  |
| 100 | `caveOfOrigin` | Cave of Origin |  |  | land | 24 (23/0/1) | 5 |  |
| 101 | `caveOfOriginB1F` | Cave of Origin - B1F-B3F |  |  | land | 71 (68/0/3) | 14 | Ruby/Sapphire only |
| 102 | `caveOfOriginDepths` | Cave of Origin - Depths |  |  | land | 22 (22/0/0) | 3 | Groudon (Ruby) / Kyogre (Sapphire) |
| 103 | `scorchedSlab` | Scorched Slab |  |  | land, Surf, rods | 16 (7/9/0) | 2 |  |
| 104 | `sealedChamber` | Sealed Chamber |  |  | Surf, rods | 60 (30/0/30) | 6 |  |
| 105 | `skyPillar1F` | Sky Pillar 1F-2F |  |  | land | 108 (44/0/64) | 12 |  |
| 106 | `skyPillar3F` | Sky Pillar - 3F-4F |  |  | land | 76 (40/0/36) | 10 | v0.59; was 4 |
| 107 | `skyPillar5F` | Sky Pillar - 5F |  |  | land | 44 (43/0/1) | 9 |  |
| 108 | `skyPillarTop` | Sky Pillar - Top |  |  | land | 19 (0/0/19) | 1 | Rayquaza |
| 109 | `hoennVictoryRoad1F` | Victory Road (Hoenn) 1F |  |  | land, Surf, rods | 44 | 9 |  |
| 110 | `hoennVictoryRoadB1F` | Victory Road (Hoenn) - B1F |  |  | land, Rock Smash | 68 | 14 |  |
| 111 | `hoennVictoryRoadB2F` | Victory Road (Hoenn) - B2F |  |  | land, Surf, rods | 70 (25/45/0) | 13 | v0.59; was 7 |
| 111a | `hoennVictoryRoadB1FW` | Victory Road (Hoenn) - B1FW |  |  | as B1FE | 24 | 5 | v0.59 |
| 111b | `hoennVictoryRoad1FE` | Victory Road (Hoenn) - 1FE |  |  | as 1FW | 59 | 12 | v0.59 |
| 112 | `battleResort` | Battle Resort | ✓ | basic | Surf, rods | – | 1 | Battle Tower in Ruby/Sapphire, Battle Frontier in Emerald |
| 113 | `artisanCave` | Artisan Cave |  |  | land | 61 (57/0/4) | 9 | Emerald only |
| 114 | `mirageIsland` | Mirage Island |  |  | land | – | 3 | Wynaut |
| 115 | `sSTidal` | S.S. Tidal | ✓ |  | – | – | 1 | Heals like the S.S. Anne (cabin bed) |
| 116 | `pokemonDaycareHoenn` | Pokemon Daycare Hoenn | ✓ |  | – | – | 1 | Route 117 |
| 117 | `pokemonDaycareBattleResort` | Pokemon Daycare Battle Resort | ✓ |  | – | – | 1 |  |
| 118 | `hoennAlteringCave` | Altering Cave (Hoenn) |  |  | land | 32 (30/0/2) | 5 | Emerald only |
| 119 | `trainerHill` | Trainer Hill | ✓ |  | – | – | 1 | Emerald only; battles come later |

### Ships (APPROVED by Jack, Dec 29, 2026)
- **The S.S. Tidal docks only at Slateport** (an ordinary boarding link, like Vermilion ↔ S.S. Anne). **Lilycove is a ferry stop**, like the Sevii Islands, with its own direct sailings. Why: the first draft had free boarding at both towns, so Slateport → Lilycove took 1 encounter by ship against 39 on foot (Surf needed).
- **Battle Resort** connects only to the S.S. Tidal and Lilycove. From Johto or Kanto, aides change ships.
- **Every sailing needs the S.S. Ticket, both ways.** Leaving the S.S. Tidal at Slateport is free. The ticket also gets an aide from Slateport to Lilycove without Surf, which walking can't do.
- **Sailing times (`travelTime` of the ship leg, encounter cycles):**

  | Leg | Cycles | Distance (squares) |
  |---|---|---|
  | S.S. Tidal ↔ Lilycove City | 10 | 18.08 |
  | S.S. Tidal ↔ Battle Resort | 7 | 12.29 |
  | S.S. Tidal ↔ S.S. Aqua | 20 | 35.87 |
  | S.S. Tidal ↔ S.S. Anne | 29 | 52.02 |
  | Lilycove City ↔ Battle Resort | 6 | 11.23 |
  | Lilycove City ↔ S.S. Aqua | 10 | 17.80 |
  | Lilycove City ↔ S.S. Anne | 19 | 34.27 |

- **Whole trips with boarding (1 per ship passed through):** Slateport → Battle Resort 8, Slateport → Lilycove 11, Olivine → Lilycove 11, Olivine → Slateport 22, Vermilion → Lilycove 20, Vermilion → Slateport 31.
- **How measured:** the v0.56 method (Travel & Location System → Ships) on the new land: 0.25-square grid, 0.15 squares off the coast, S.S. Anne → Two Island (16.25 squares) = 9 cycles. Docks: S.S. Tidal (74.5, 122.5), Lilycove (88.9, 112.65), Battle Resort (87, 123.5).
- **Two existing sailings changed with the new coastline (v0.58):** S.S. Anne ↔ S.S. Aqua 22 → 21, Four ↔ Five Island 4 → 5. The other 27 stay the same.
- **Recompute** (`tools/map_build.py --ships`) if the land, a dock or a ship stop moves.

### Links (146)
*(1FW, B1FE and so on name the halves; the game shows one floor.)*

"Out" is the item needed from the first place to the second, "Back" the other way.

| # | From | To | Out | Back | Notes |
|---|---|---|---|---|---|
| 1 | Littleroot Town | Route 101 | – | – |  |
| 2 | Route 101 | Oldale Town | – | – |  |
| 3 | Oldale Town | Route 102 | – | – |  |
| 4 | Oldale Town | Route 103 | – | – |  |
| 5 | Route 102 | Petalburg City | – | – |  |
| 6 | Route 103 | Route 110 | Surf | Surf |  |
| 7 | Petalburg City | Route 104 - South | – | – |  |
| 8 | Route 104 - South | Petalburg Woods | – | – |  |
| 9 | Petalburg Woods | Route 104 - North | – | – |  |
| 10 | Route 104 - North | Rustboro City | – | – |  |
| 11 | Route 104 - South | Route 105 | Surf | – |  |
| 12 | Route 105 | Route 106 | Surf | Surf |  |
| 13 | Route 105 | Island Cave | Surf | Surf | Opens in the games after the Sealed Chamber puzzle; left open |
| 14 | Route 106 | Dewford Town | – | – |  |
| 15 | Route 106 | Granite Cave 1FE | – | – |  |
| 16 | Granite Cave 1FE | Granite Cave - B1FE | Flash | – |  |
| 17 | Granite Cave - B1FE | Granite Cave - B2F | Flash | Flash |  |
| 18 | Granite Cave - B2F | Granite Cave - B1FW | Flash | Flash | v0.59 |
| 18a | Granite Cave - B1FW | Granite Cave - 1FW | – | Flash | v0.59 |
| 18b | Granite Cave - 1FW | Granite Cave - Steven's Room | – | – | v0.59 (was 1FE) |
| 18c | Granite Cave - 1FW | Granite Cave 1FE | – | one way only | v0.59: a ledge |
| 19 | Dewford Town | Route 107 | Surf | – |  |
| 20 | Route 107 | Route 108 | Surf | Surf |  |
| 21 | Route 108 | Abandoned Ship | Surf | Surf |  |
| 22 | Route 108 | Route 109 | Surf | Surf |  |
| 23 | Route 109 | Slateport City | – | – |  |
| 24 | Slateport City | Route 110 | – | – |  |
| 25 | Slateport City | Route 134 | Surf | – |  |
| 26 | Route 110 | Mauville City | – | – |  |
| 27 | Route 110 | New Mauville - Entrance | Surf | Surf |  |
| 28 | New Mauville - Entrance | New Mauville | – | – | Basement Key in Ruby/Sapphire/Emerald, nothing in ORAS |
| 29 | Mauville City | Route 117 | – | – |  |
| 30 | Route 117 | Verdanturf Town | – | – |  |
| 31 | Route 117 | Pokemon Daycare Hoenn | – | – |  |
| 32 | Verdanturf Town | Rusturf Tunnel | – | – |  |
| 33 | Rusturf Tunnel | Route 116 | Rock Smash | Rock Smash |  |
| 34 | Route 116 | Rustboro City | – | – |  |
| 35 | Rustboro City | Route 115 | – | – |  |
| 36 | Route 115 | Meteor Falls 1F | – | – |  |
| 37 | Meteor Falls 1F | Route 114 | – | – |  |
| 38 | Meteor Falls 1F | Meteor Falls - 1F Back | Surf + Waterfall | Surf |  |
| 39 | Meteor Falls - 1F Back | Meteor Falls - B1F | – | – |  |
| 40 | Meteor Falls - B1F East | Meteor Falls - B1F Back | Surf | Surf | v0.59: was B1F |
| 41 | Meteor Falls - B1F | Meteor Falls - 1F North | – | – | v0.59 |
| 41a | Meteor Falls - 1F North | Meteor Falls - Steven's Cave | – | – | Emerald only; v0.59 (was 1F, Surf + Waterfall) |
| 41b | Meteor Falls - B1F | Meteor Falls - 1F Back West | – | one way only | v0.59 |
| 41c | Meteor Falls - 1F Back West | Meteor Falls - 1F Back | – | one way only | v0.59: a ledge |
| 41d | Meteor Falls - 1F Back West | Meteor Falls - B1F East | – | – | v0.59 |
| 42 | Mauville City | Route 111 - South | – | – |  |
| 43 | Route 111 - South | Route 112 - South | Rock Smash | Rock Smash |  |
| 44 | Route 111 - South | Route 111 - Desert | Rock Smash + Go-Goggles | Rock Smash |  |
| 45 | Route 111 - Desert | Route 111 - North | – | Go-Goggles |  |
| 46 | Route 111 - Desert | Desert Ruins | – | – |  |
| 47 | Route 111 - Desert | Mirage Tower | – | – |  |
| 48 | Route 111 - North | Route 112 - North | – | – |  |
| 49 | Route 111 - North | Route 113 | – | – |  |
| 50 | Route 112 - South | Fiery Path | – | – |  |
| 51 | Fiery Path | Route 112 - North | – | – |  |
| 52 | Route 112 - South | Mt. Chimney | – | – | Cable Car |
| 53 | Mt. Chimney | Jagged Pass | – | – |  |
| 54 | Jagged Pass | Route 112 - South | – | – | Acro Bike to climb in Ruby/Sapphire/Emerald, nothing in ORAS |
| 55 | Jagged Pass | Magma Hideout 1F | Magma Emblem | – | Emerald only |
| 56 | Magma Hideout 1F | Magma Hideout - 2F | Strength | Strength | Emerald only; boulders on 1F |
| 57 | Magma Hideout - 2F | Magma Hideout - 3F | – | – | Emerald only |
| 58 | Magma Hideout - 3F | Magma Hideout - 4F | – | – | Emerald only |
| 59 | Route 112 - South | Lavaridge Town | – | – | A ledge in the games; ledges count both ways |
| 60 | Route 113 | Fallarbor Town | – | – |  |
| 61 | Fallarbor Town | Route 114 | – | – |  |
| 62 | Route 114 | Desert Underpass | – | – | Emerald only |
| 63 | Mauville City | Route 118 | Surf | Surf |  |
| 64 | Route 118 | Route 119 | – | – |  |
| 65 | Route 118 | Route 123 | – | – |  |
| 66 | Route 119 | Fortree City | – | – |  |
| 67 | Fortree City | Route 120 | – | – |  |
| 68 | Route 120 | Ancient Tomb | – | – |  |
| 69 | Route 120 | Scorched Slab | Surf | Surf |  |
| 70 | Route 120 | Route 121 | – | – |  |
| 71 | Route 121 | Safari Zone Gate (Hoenn) | – | – | v0.59 |
| 71a | Safari Zone Gate (Hoenn) | Safari Zone (Hoenn) - Area 1 | Hoenn Safari Pass | – | v0.59 (was straight from Route 121) |
| 72 | Safari Zone (Hoenn) - Area 1 | Safari Zone (Hoenn) - Area 2 | – | – |  |
| 73 | Safari Zone (Hoenn) - Area 2 | Safari Zone (Hoenn) - Area 3 | – | – |  |
| 74 | Safari Zone (Hoenn) - Area 1 | Safari Zone (Hoenn) - Area 4 | – | – |  |
| 75 | Safari Zone (Hoenn) - Area 1 | Safari Zone (Hoenn) - Area 5 | – | – | Emerald only |
| 76 | Safari Zone (Hoenn) - Area 5 | Safari Zone (Hoenn) - Area 6 | – | – | Emerald only |
| 77 | Route 121 | Route 122 | Surf | – |  |
| 78 | Route 122 | Route 123 | – | Surf |  |
| 79 | Route 122 | Mt. Pyre 1F | – | Surf |  |
| 80 | Mt. Pyre 1F | Mt. Pyre - 2F-3F | – | – |  |
| 81 | Mt. Pyre - 2F-3F | Mt. Pyre - 4F-6F | – | – |  |
| 82 | Mt. Pyre 1F | Mt. Pyre - Exterior | – | – |  |
| 83 | Mt. Pyre - Exterior | Mt. Pyre - Summit | – | – |  |
| 84 | Route 121 | Lilycove City | – | – |  |
| 85 | Lilycove City | Team Aqua Hideout | Surf | Surf |  |
| 86 | Lilycove City | Route 124 | Surf | – |  |
| 87 | Route 124 | Mossdeep City | – | Surf |  |
| 88 | Route 124 | Route 125 | Surf | Surf |  |
| 89 | Route 124 | Route 126 | Surf | Surf |  |
| 90 | Mossdeep City | Route 125 | Surf | – |  |
| 91 | Mossdeep City | Route 127 | Surf | – |  |
| 92 | Route 125 | Shoal Cave | Surf | Surf |  |
| 93 | Shoal Cave | Shoal Cave - Stairs Room | – | – | v0.59 |
| 93a | Shoal Cave - Stairs Room | Shoal Cave - Inner Room | – | – | v0.59 |
| 93b | Shoal Cave - Inner Room | Shoal Cave - Lower Room | – | – | v0.59 |
| 93c | Shoal Cave - Lower Room | Shoal Cave | – | one way only | v0.59: a ledge |
| 94 | Shoal Cave - Lower Room | Shoal Cave - Ice Room | Strength | Strength |  |
| 95 | Route 126 | Sootopolis City | Dive | Surf + Dive |  |
| 96 | Sootopolis City | Cave of Origin - Entrance | Surf | Surf |  |
| 97 | Cave of Origin - Entrance | Cave of Origin | – | – |  |
| 98 | Cave of Origin | Cave of Origin - B1F-B3F | – | – | Ruby/Sapphire only |
| 99 | Cave of Origin - B1F-B3F | Cave of Origin - Depths | – | – |  |
| 100 | Route 126 | Route 127 | Surf | Surf |  |
| 101 | Route 127 | Route 128 | Surf | Surf |  |
| 102 | Route 128 | Seafloor Cavern - Entrance | Dive | Dive |  |
| 103 | Seafloor Cavern - Entrance | Seafloor Cavern | Surf + Strength | Surf + Strength |  |
| 104 | Route 128 | Ever Grande City | Waterfall | Surf |  |
| 105 | Ever Grande City | Victory Road (Hoenn) 1FW | – | – |  |
| 106 | Victory Road (Hoenn) 1FW | Victory Road (Hoenn) - B1FE | Strength + Flash | Strength |  |
| 107 | Victory Road (Hoenn) - B1FE | Victory Road (Hoenn) - B2F | Flash | Flash |  |
| 108 | Victory Road (Hoenn) - B2F | Victory Road (Hoenn) - B1FW | Flash | Flash | v0.59 |
| 108a | Victory Road (Hoenn) - B1FW | Victory Road (Hoenn) - 1FE | Strength | Strength + Flash | v0.59 |
| 108b | Victory Road (Hoenn) - 1FE | Pokémon League (Hoenn) | – | – | v0.59 (was B2F) |
| 109 | Route 128 | Route 129 | Surf | Surf |  |
| 110 | Route 129 | Route 130 | Surf | Surf |  |
| 111 | Route 130 | Mirage Island | Surf | Surf |  |
| 112 | Route 130 | Route 131 | Surf | Surf |  |
| 113 | Route 131 | Sky Pillar 1F-2F | Surf | Surf |  |
| 114 | Sky Pillar 1F-2F | Sky Pillar - 3F-4F | – | – | Mach Bike in Ruby/Sapphire/Emerald, nothing in ORAS |
| 115 | Sky Pillar - 3F-4F | Sky Pillar - 5F | – | – |  |
| 116 | Sky Pillar - 5F | Sky Pillar - Top | – | – |  |
| 117 | Route 131 | Pacifidlog Town | – | Surf |  |
| 118 | Pacifidlog Town | Route 132 | Surf | – |  |
| 119 | Route 132 | Route 133 | Surf | Surf |  |
| 120 | Route 133 | Route 134 | Surf | Surf | The current only runs west in the games; kept both ways |
| 121 | Route 134 | Sealed Chamber | Dive | Surf + Dive |  |
| 122 | S.S. Tidal | Slateport City | – | S.S. Ticket |  |
| 123 | S.S. Tidal | Lilycove City | S.S. Ticket | S.S. Ticket | Ship leg |
| 124 | S.S. Tidal | Battle Resort | S.S. Ticket | S.S. Ticket | Ship leg |
| 125 | Battle Resort | Artisan Cave | – | – | Emerald only |
| 126 | Battle Resort | Pokemon Daycare Battle Resort | – | – |  |
| 127 | S.S. Tidal | S.S. Aqua | S.S. Ticket | S.S. Ticket | Ship leg |
| 128 | S.S. Tidal | S.S. Anne | S.S. Ticket | S.S. Ticket | Ship leg |
| 129 | Lilycove City | Battle Resort | S.S. Ticket | S.S. Ticket | Ship leg |
| 130 | Lilycove City | S.S. Aqua | S.S. Ticket | S.S. Ticket | Ship leg |
| 131 | Lilycove City | S.S. Anne | S.S. Ticket | S.S. Ticket | Ship leg |
| 132 | Route 110 | Altering Cave (Hoenn) | – | – | Emerald only |
| 133 | Route 111 - South | Trainer Hill | – | – | Emerald only |

### Floor Matching
Game maps behind each dungeon place. Several maps in one place are averaged. The Safari Zone's names differ between games: Ruby/Sapphire's southeast and northeast maps are Emerald's south and north.

| Place | Ruby/Sapphire | Emerald | Omega Ruby/Alpha Sapphire |
|---|---|---|---|
| Petalburg Woods | PETALBURG_WOODS | same | petalburg-woods |
| Rusturf Tunnel | RUSTURF_TUNNEL | same | rusturf-tunnel |
| Granite Cave 1F | GRANITE_CAVE_1F | same | granite-cave_1f |
| Granite Cave - B1F | GRANITE_CAVE_B1F | same | granite-cave_b1f |
| Granite Cave - B2F | GRANITE_CAVE_B2F | same | granite-cave_b2f |
| Granite Cave - Steven's Room | GRANITE_CAVE_STEVENS_ROOM | same | — |
| Fiery Path | FIERY_PATH | same | fiery-path |
| Jagged Pass | JAGGED_PASS | same | jagged-pass |
| Magma Hideout 1F | — | MAGMA_HIDEOUT_1F | — |
| Magma Hideout - 2F | — | MAGMA_HIDEOUT_2F_1R, MAGMA_HIDEOUT_2F_2R, MAGMA_HIDEOUT_2F_3R | — |
| Magma Hideout - 3F | — | MAGMA_HIDEOUT_3F_1R, MAGMA_HIDEOUT_3F_2R, MAGMA_HIDEOUT_3F_3R | — |
| Magma Hideout - 4F | — | MAGMA_HIDEOUT_4F | — |
| Altering Cave (Hoenn) | — | ALTERING_CAVE (its nine tables, like the Sevii one) | — |
| Meteor Falls 1F | METEOR_FALLS_1F_1R | same | meteor-falls_1f-front |
| Meteor Falls - 1F Back | METEOR_FALLS_1F_2R | same | — |
| Meteor Falls - B1F | METEOR_FALLS_B1F_1R | same | meteor-falls_b1f-front |
| Meteor Falls - B1F Back | METEOR_FALLS_B1F_2R | same | meteor-falls_b1f-back |
| Meteor Falls - Steven's Cave | — | METEOR_FALLS_STEVENS_CAVE | — |
| Desert Ruins | ROUTE111 | same | route-111_desert |
| Island Cave | GRANITE_CAVE_1F | same | granite-cave_1f |
| Ancient Tomb | — | same | scorched-slab_1f, scorched-slab_b1f |
| Mirage Tower | — | MIRAGE_TOWER_1F, MIRAGE_TOWER_2F, MIRAGE_TOWER_3F, MIRAGE_TOWER_4F | — |
| Desert Underpass | — | DESERT_UNDERPASS | — |
| New Mauville - Entrance | NEW_MAUVILLE_ENTRANCE | same | — |
| New Mauville | NEW_MAUVILLE_INSIDE | same | new-mauville |
| Mt. Pyre 1F | MT_PYRE_1F | same | mt-pyre_inside |
| Mt. Pyre - 2F-3F | MT_PYRE_2F, MT_PYRE_3F | same | mt-pyre_inside |
| Mt. Pyre - 4F-6F | MT_PYRE_4F, MT_PYRE_5F, MT_PYRE_6F | same | — |
| Mt. Pyre - Exterior | MT_PYRE_EXTERIOR | same | mt-pyre_exterior |
| Mt. Pyre - Summit | MT_PYRE_SUMMIT | same | mt-pyre_summit |
| Safari Zone (Hoenn) - Area 1 | SAFARI_ZONE_SOUTHEAST | SAFARI_ZONE_SOUTH | safari-zone_area-1 |
| Safari Zone (Hoenn) - Area 2 | SAFARI_ZONE_SOUTHWEST | same | safari-zone_area-2 |
| Safari Zone (Hoenn) - Area 3 | SAFARI_ZONE_NORTHWEST | same | safari-zone_area-3 |
| Safari Zone (Hoenn) - Area 4 | SAFARI_ZONE_NORTHEAST | SAFARI_ZONE_NORTH | safari-zone_area-4 |
| Safari Zone (Hoenn) - Area 5 | — | SAFARI_ZONE_SOUTHEAST | — |
| Safari Zone (Hoenn) - Area 6 | — | SAFARI_ZONE_NORTHEAST | — |
| Team Aqua Hideout | — | same | team-magma-aqua-hideout |
| Abandoned Ship | ABANDONED_SHIP_ROOMS_B1F, ABANDONED_SHIP_HIDDEN_FLOOR_CORRIDORS | same | sea-mauville_inside, sea-mauville_outside |
| Shoal Cave | SHOAL_CAVE_LOW_TIDE_ENTRANCE_ROOM, SHOAL_CAVE_LOW_TIDE_INNER_ROOM | same | shoal-cave_entrance, shoal-cave_inner |
| Shoal Cave - Lower Rooms | SHOAL_CAVE_LOW_TIDE_STAIRS_ROOM, SHOAL_CAVE_LOW_TIDE_LOWER_ROOM | same | — |
| Shoal Cave - Ice Room | SHOAL_CAVE_LOW_TIDE_ICE_ROOM | same | shoal-cave_ice-room |
| Seafloor Cavern - Entrance | SEAFLOOR_CAVERN_ENTRANCE | same | seafloor-cavern_entrance |
| Seafloor Cavern | SEAFLOOR_CAVERN_ROOM1, SEAFLOOR_CAVERN_ROOM2, SEAFLOOR_CAVERN_ROOM3, SEAFLOOR_CAVERN_ROOM4, SEAFLOOR_CAVERN_ROOM5, SEAFLOOR_CAVERN_ROOM6, SEAFLOOR_CAVERN_ROOM7, SEAFLOOR_CAVERN_ROOM8 | same | seafloor-cavern_room-1, seafloor-cavern_room-5 |
| Cave of Origin - Entrance | CAVE_OF_ORIGIN_ENTRANCE | same | — |
| Cave of Origin | CAVE_OF_ORIGIN_1F | same | cave-of-origin |
| Cave of Origin - B1F-B3F | CAVE_OF_ORIGIN_B1F, CAVE_OF_ORIGIN_B2F, CAVE_OF_ORIGIN_B3F | — | — |
| Cave of Origin - Depths | CAVE_OF_ORIGIN_1F | same | cave-of-origin |
| Scorched Slab | — | same | scorched-slab_1f, scorched-slab_b1f |
| Sealed Chamber | — | same | sealed-chamber |
| Sky Pillar 1F-2F | SKY_PILLAR_1F | same | sky-pillar |
| Sky Pillar - 3F-4F | SKY_PILLAR_3F | same | — |
| Sky Pillar - 5F | SKY_PILLAR_5F | same | — |
| Sky Pillar - Top | SKY_PILLAR_5F | same | — |
| Victory Road (Hoenn) 1F | VICTORY_ROAD_1F | same | victory-road_entrance |
| Victory Road (Hoenn) - B1F | VICTORY_ROAD_B1F | same | — |
| Victory Road (Hoenn) - B2F | VICTORY_ROAD_B2F | same | victory-road_2f |
| Artisan Cave | — | ARTISAN_CAVE_1F, ARTISAN_CAVE_B1F | — |
| Mirage Island | ROUTE130 | same | — |

---

## Combat System (SETTLED — revised v0.30)

Wild encounters now share the same real battle engine as Trainer/Gym battles (see
"Trainer Battle System" for the damage formula, crit mechanic, and speed check) —
resolved silently and instantly, never as a watched playback.

### Real Catch Formula (SETTLED — v0.30, replaces old ball-only formula)
- Mainline Gen III+ formula:
  ```
  a = ((3×MaxHP − 2×CurrentHP) × SpeciesCatchRate × BallBonus) / (3×MaxHP)
  if a ≥ 255 → guaranteed catch
  else:
    b = 65536 / (255/a)^0.25
    P(catch) = (b / 65536)^4
  ```
- `SpeciesCatchRate` = the Pokédex's existing `catchRate` field (previously unused).
- `BallBonus` = the ball's existing `catchRateModifier` field (Poké Ball 1, Great Ball
  1.5, Ultra Ball 2 — unchanged, already mainline-accurate).
- Master Ball bypasses the formula entirely via its existing `effect: "catch-guaranteed"`
  flag — not the old `modifier >= 255` sentinel.
- No status-condition bonus term — this game has no status-effect system to hang it on;
  deliberate omission, not an oversight.
- Replaces the old `catchRate = modifier >= 255 ? 1 : Math.min(0.99, 0.75 * modifier)`
  everywhere it was used: `throwBall()` (live) and both catch-attempt sites inside
  `processOfflineTime()`.

### Wild Pokémon Move Assignment (SETTLED — v0.30)
- Identical to a freshly-caught Pokémon: `pickDefaultMove()`, one move, power 40, no TM
  investment.
- **Exception:** the existing "can't use a move a 3rd consecutive turn" AI restriction
  does **not** apply to wild Pokémon — they may use their single move every turn,
  unrestricted. (Moot in practice since they only ever have one move, but stated
  explicitly since this diverges from the Trainer Battle System's AI rule.)

### Wild Encounter Turn Loop (SETTLED — v0.32, replaces v0.30 ball-throw rules)
Each round, while the encounter is still active:
1. **Zero-balls guard (checked first, every move):** if `getBallCount()===0`, skip all
   ball logic — always attack. Overrides both the alternating schedule and the
   1HP-forced-throw phase below. Re-checked live every move (balls can run out
   mid-encounter).
2. **Timing** (only reached if ≥1 ball owned): move 1 of the encounter throws a ball;
   then alternates attack/throw/attack/throw... while wild HP > 1. Once wild HP == 1,
   every move is a throw (overrides alternating — no more attacks). Counter resets at
   the start of each new encounter.
3. **Ball selection** (applies to every throw): if the species has never been caught
   (`state.dexHistory[dexId]` is 0/unset), throw the highest-tier owned ball. Otherwise
   throw the lowest-tier owned ball with catch probability ≥50% (per the Real Catch
   Formula above); if none clears 50%, throw the lowest-tier owned ball anyway (worst
   odds, but never skip the throw).
4. **Ball throw resolution:** always resolves before any speed check (bypasses turn
   order entirely). Success → `catchPokemon()`, battle ends immediately, no
   retaliation. Failure → wild retaliates at **full** `calcBattleDamage()` — the old
   flat 25%-of-normal miss penalty no longer applies.
5. **Attack turn** (no ball thrown, or zero-balls guard active): speed-ordered exchange
   (existing effective-speed formula), both sides using the real `calcBattleDamage()` —
   lead via the Trainer Battle System's `selectAIMove()` across its real equipped
   moves, wild always using its single default move.
6. **HP floor (revised v0.44.4):** while a catch attempt is still genuinely possible
   for this species this encounter — owns a ball, AND not blocked by Avoid Capped
   Species (see below) — wild HP is clamped at a minimum of 1; it cannot faint. Once
   that's no longer true (balls exhausted mid-encounter, or the species is at/over
   cap with Avoid Capped on), the floor lifts and a normal KO becomes possible (a
   "win" — EXP only, no catch, matching the old Fight Formula's win condition).
   **Bug, fixed v0.44.4:** previously this checked only "owns any ball at all,"
   without accounting for Avoid Capped Species — so a capped species with that
   toggle on could never actually reach 0 HP (a ball would never be thrown at it,
   but the floor kept assuming one might be), and the fight could only ever end in
   a full party wipe. See "Avoid Capped Species Toggle" below.
7. Loop ends on: capture (success), wild faints (no-balls **or** Avoid-Capped win),
   or the lead's whole party faints (existing Faint-Switch Behavior / flee rule,
   unchanged).
- **Fully silent/instant** — the entire multi-round encounter resolves within a single
  function call, live or offline, with no watched playback (unlike Gym battles).
- **Ball consumption unchanged:** one ball consumed per throw attempt regardless of
  outcome — this was a deliberate, confirmed tradeoff, not a side effect to fix.
- Old `fight()` function (flat `(enc.level/lead.level) × 0.5 × maxHP` formula) remains
  removed, per v0.30.

### Avoid Capped Species Toggle (SETTLED — v0.40, first full spec written v0.44.4)
DESIGN.md never had a real section for this feature before — only a bare
SAVE_VERSION table mention. Documented here from the actual code, confirmed
against its own in-game confirmation-dialog text.
- **Intent:** a global, player-toggleable setting (`state.avoidCappedSpecies`,
  default `false`). When on, a wild encounter against a species already at/over
  its effective species cap (see "Universal Species-Cap Enforcement") is still
  fought normally for EXP — it just never attempts a catch. The point is to stop
  wasting balls/time on species you can't keep without releasing something else.
- `onAvoidCappedSpeciesToggleClick()` — turning it ON requires confirming a native
  `confirm()` dialog (same convention as `onSpeciesCapChange()`) explaining the
  tradeoff: income scales off total catches, and stronger IVs pass down to an
  existing individual on release. Turning it back OFF has no confirmation.
- `decideWildBallThrow()` checks it directly: if on and the species' live box
  count (excluding held/shiny individuals, same rule as the species-cap system
  generally) is at/over `getEffectiveSpeciesCap(dexId)`, returns `null` —
  no ball is ever thrown at this species while the condition holds.
- **Bug, fixed v0.44.4:** the Wild Encounter Turn Loop's HP floor (step 6 above)
  didn't know about this rule — it kept the wild Pokémon's HP floored at 1
  forever, since it only checked "do you own any balls," not "will a ball ever
  actually be thrown at this one." A capped species with the toggle on became
  unwinnable rather than "fight for EXP only" — every such encounter could only
  end in the player's own party getting ground down to a wipe. Confirmed via
  direct harness testing (6/6 trials): before the fix, a capped-species encounter
  always ended in "Your party was defeated"; after, it ends in a normal
  "Won vs X! +EXP" with no catch attempted, exactly matching the documented
  intent. Fix applied identically to both `runWildEncounterLoop()` (live) and
  `runWildEncounterLoopSilent()` (offline) — see the shared `canCatchThisSpecies`
  check both now use in place of the old bare `hasBalls` for the floor decision.
- Still fights and gains EXP completely normally against a capped species —
  only the catch-attempt path is affected. Not fought at all is a different
  (unrelated) setting/behavior, not this one.

### Faint-Switch Behavior (SETTLED — v0.26)
- On lead faint mid-encounter: if `getLeadPokemon()` returns another Pokémon, log
  "X fainted! Y was sent out!" and continue the same encounter against the new lead.
  Only when the whole party is down does the encounter end via `endMission()`, logging
  the actual party-wipe outcome (not a flee message).

### Shiny Auto-Catch (SETTLED)
- Shiny check fires **before** anything else in both `resolveEncounterStep()` (live)
  and `processOfflineTime()` (offline) — before lead fetch, before ball selection
- Chance: 1/4096, independently rolled on each path (see Live/Offline Parity note)
- Auto-caught with no ball consumed
- `makePokemon()` must **never** roll shiny — shiny is set explicitly at each call site
- No per-encounter log spam offline — tallied silently as `summary.shinies`, shown in
  the offline-return summary banner

### Pre-Encounter Healing (SETTLED, timing revised v0.44.3)
- `getWeakestEffectivePotion()` applies **repeatedly** — as many potions as needed
  until the lead is at full HP or no usable potion remains in `state.professorBag`.
  Strictly **between** encounters, never mid-fight.
- **v0.44.3:** now runs at the start of every encounter-cycle boundary,
  unconditionally — previously ran only after an encounter had already been
  rolled (nested inside the encounter-resolution path), meaning a cycle that
  rolled no encounter, or was mid-travel, skipped healing entirely that cycle.
- Applied identically live and offline, in the same step order — an explicit
  case of the Live/Offline Parity note above, not an automatic consequence of it.
- `useItemFromBag()` is the canonical item use function — all item use must route
  through it, never inline

### Revive Logic (SETTLED, materially fixed v0.44.3)
- **Implementation Note:** `getLeadPokemon()` by definition only ever returns a
  **conscious** party member — any gate written as `lead.currentHP<=0` is structurally
  impossible and will never fire. Revive logic must instead check the whole party for
  fainted members directly, independent of `lead`.
- **v0.44.3 fix — two real limitations found and corrected, not just a doc update:**
  1. Previously only revived **one** fainted party member per cycle (stopped after
     the first successful use). Now revives **every** currently-fainted member each
     cycle, subject to available Revives/Max Revives — a multi-faint doesn't queue
     behind a one-at-a-time bottleneck anymore.
  2. Previously only ran when an encounter had **already rolled** that cycle
     (nested inside encounter resolution). Now runs unconditionally at the start
     of every encounter-cycle boundary, before the roll — same fix as Pre-Encounter
     Healing above, and for the same reason: a cycle with no roll, or a
     still-mid-travel aide, previously never got a healing check at all.
- **Why this mattered in practice, not just in theory:** live play has an
  invisible backstop (a present player can just manually use an item), so
  neither limitation was very visible there. Offline/idle play has no such
  backstop — the same rate limit that's harmless when watched could leave a
  partially-fainted team stuck fainted for a large fraction of an idle session,
  with zero friendship accrual for that whole stretch (friendship checks skip
  fainted members with no proration — see the friendship-tick discussion above).
  Confirmed via direct testing: reviving 4 simultaneously-fainted party members
  now happens in one cycle instead of four, and a party sitting fainted between
  otherwise-empty rolls now gets healed on the very next cycle instead of
  waiting for one to actually produce an encounter.
- Cheapest revive used first (Revive before Max Revive), applied lowest-level
  fainted Pokémon first, same as before.
- Applied identically live and offline, at the same point in each cycle (see
  Live/Offline Parity note above).

### EXP Formula (SETTLED — unchanged by v0.30)
- `Math.floor((baseExpYield * enc.level) / 7)`

### EXP Share Item (SETTLED — v0.40)
- New item, `bagType: "Trainer"` (per-aide — each aide needs their own copy), **$100**, one-time purchase (not consumed, `isConsumable: false`), persistent per-aide toggle once owned. Backed by `aide.expShareActive` (default `false`).
- **Formula:** whoever actually earns the EXP (won a fight, made a catch) gets 50%. The other 50% splits evenly across every *other* party member of that same aide, fainted or not. Solo party (nobody to split with) → the battler gets the full normal amount, nothing lost. A recipient already at that aide's level cap still accrues the EXP normally — no special case needed.
- **Implementation:** `distributeExp(pokemon, amount, idx, silent)` is the single entry point every EXP-awarding call site goes through (7 sites: 3 live, 3 offline/silent, plus `awardPerKOExp()` for gym battles). `giveExp()`/`giveExpSilent()` themselves are unchanged; the wrapper calls them multiple times per the split, using `Math.floor()` at each step (a few fractional EXP points can be lost to rounding — standard tradeoff, matches real Exp Share implementations too).
- **UI:** a button in the same row as Send on Mission and Recall (v0.59; it was beside the 6 party sprites), reading `Exp Share: ON`/`OFF` (accent-colored when on, muted when off) — only rendered once that aide's `trainerBag` actually contains the item.

---

## Inventory System (SETTLED intent — v0.19 implementation pending)

### Two-Inventory Split
The single `state.bag` is replaced with two separate inventories:

- **Professor's inventory** (`state.professorBag`): heals (potions, revives), Poké Balls, evolution stones and items, and similar consumables/research items
- **Per-aide inventory** (`aide.trainerBag` on the aide object): badges, HMs, Bicycle, Rods (Old/Good/Super), Safari Pass, and similar field-equipment items

### `bagType` Field on Items
- Every item in `items.js` has a `bagType` column: `"Professor"` or `"Trainer"`
- **`gymType` (v0.56.6):** set only on the 16 gym badges — the leader's type, shown on the mission screen (see "Mission Modal — Location Markers to Match Map"); `null`/absent everywhere else, including the trophies.
- This is the authoritative routing field — shop purchases, item consumption, and `requiresItem` checks all reference `bagType`
- Adding a new item requires explicitly setting `bagType` in the spreadsheet

### `requiresItem` Checks
- `requiresItem` on **encounter rows** (`encounters.js`) checks the **active aide's per-aide inventory**
- `requiresItem` on **connection rows** (`connections.js`) checks the **active aide's per-aide inventory**. **v0.53:** a connection's `requiresItem` may be one item id or a list of ids (two-item gates such as Surf + Strength); the aide must hold every one. All checks go through `hasGateItems(bag, req)` / `gateItems(req)` in `pokeprof.html`. Encounter rows still take a single id (the fishing sub-method is derived from it).
- **Safari Pass** follows the same rule — it is an aide-held item (`bagType: "Trainer"`)
- Pokémon inside the Safari Zone are caught with regular Poké Balls from the Professor's inventory

### Per-Aide Inventory
- Each aide has their own independent inventory — if Carl has an Old Rod, a second aide does not automatically have one
- Item counts are per-aide, not shared

### Shop Routing
- `buyItem()` must route purchases into the correct inventory based on the item's `bagType`

### Save Migration
- SAVE_VERSION 12 (see Versioning table, v0.19 row). On load from a pre-v12 save,
  existing `state.bag` contents migrate based on each item's `bagType` field:
  `professor` items go to `state.professorBag`, `trainer` items go to Carl Oak's `bag`

---

## Pokémon Storage (SETTLED)

### Per-Species Catch Cap (SETTLED — corrected v0.22, editable as of v0.26)
- **Corrected v0.22 — flat cap, does not scale with aide count.**
- **v0.26 — editable, 1–6, default 6.** New `state.speciesCap` field replaces the hardcoded `6`. A new dropdown on the Dex tab (positioned between the stats row and the three top-level sub-tabs — Pokédex/Families/All Catches) lets the player set the cap anywhere from 1 to 6.
  - **Raising** the value applies immediately, no confirmation (nothing gets released by raising it).
  - **Lowering** the value shows a confirm dialog: *"Are you sure you would like to change the species cap for Pokémon in your box? Lowering the cap will result in any excess being dropped. (Earliest caught kept, shiny Pokémon excluded)"* — on confirm, every species currently over the new cap is immediately swept down to it.
  - **Sweep order matches the existing overflow rule below: newest individuals released first, earliest catches kept.** Shinies are always exempt, both from the cap itself and from the sweep.
  - Cancelling the confirm dialog reverts the dropdown to its previous value with no change made.
- **Shinies are exempt** — unlimited shiny individuals of any species, not counted toward the cap.
- **Box-only enforcement (v0.38).** The cap counts and applies to **boxed individuals only** — Pokémon currently held in the party (`state.party`/`p.holder` set) are excluded from the cap count entirely and can never be an auto-release target, no matter how many are caught. A species can therefore exceed the nominal cap in total (party + box combined) as long as the boxed portion alone stays at or under the cap. Family IV Inheritance donation (below) is unaffected — party members remain eligible **recipients** of a donation, since that's a buff, not a removal.
- When a catch would exceed the cap: **catch-then-release** — the catch is fully processed (ball consumed, EXP awarded, `state.dexHistory` incremented, `totalCatches` incremented, `recordNewSpecies` called if applicable) before the overflow individual is silently released
- Cap applies to **live held Pokémon only** — `dexHistory` counts are unaffected by and not involved in the cap check
- The prior "no releasing or selling Pokémon" rule is **superseded** by this mechanic for overflow non-shinies only; manual releasing is still not a player action, except via the explicit cap-lowering sweep above

### Ball-Avoid Toggle for Capped Species (SETTLED — v0.40)
- Global (not per-aide) — lives next to the species-cap setting. When ON: a wild encounter of a species already at its effective cap (respecting per-species overrides via `getEffectiveSpeciesCap()`) still resolves as a normal fight for EXP — the aide just never attempts a catch.
- Shiny individuals are entirely unaffected regardless of the toggle — the shiny auto-catch check fires before the normal ball-throw decision logic is ever reached.
- **Confirmation on enable only** (no downside to warn about on disable) — a themed modal, not a native browser confirm, explaining that income scales with total catches and that stronger IVs pass down to existing Pokémon on release. Cancelling leaves the toggle off.
- **v0.45.5:** the cap-check filter at the wild-encounter resolution site keys on `(dexId, formName)`, not bare `dexId`, whenever the encountered species is Permanent-nature (see Permanent vs. Temporary Form Nature below) — otherwise a boxed "A" Unown would incorrectly block ball-throws at a wild "B."

### Select Pokémon to Release (SETTLED — v0.40)
Button beneath the per-species cap override control on Species Detail. Opens a modal with checkboxes for every **boxed** (`!p.holder`) individual of that exact species+form — held/party members excluded entirely. Shinies included and selectable (the player's explicit choice here, unlike cap-overflow auto-release). "Release Selected" requires a confirmation prompt before anything is removed; removal reuses the existing `removePokemonFromBoxAndParty(id)` mechanism per selected individual.

### Release from the Card (SETTLED — v0.55, Jack)
- A red **🗑 Release** button at the very bottom of an individual Pokémon's card, below Close, so it's usually scrolled out of sight. Tapping it asks *"Release Pidgey #123 (Lv 12)? This cannot be undone."* (✨ added for a shiny).
- **Box Pokémon only**, same rule as the species page's release: one in a party or the Day Care shows *"In Carl Oak's party — return it to the box to release."* / *"At the Day Care — …"* instead. Never shown for the starter (Catch #1).
- Release uses `removePokemonFromBoxAndParty()` like every other path, logs "Pidgey #123 released.", closes the card and saves. Research and Pokédex records stay.

### Rattata #1 (Starter) Can Never Be Released (SETTLED — v0.43)
`removePokemonFromBoxAndParty(id)` — the shared low-level function every release path calls — has `if(id===1) return;` at the top, structurally protecting all current call sites (`checkSpeciesCap()` auto-release, `sweepSpeciesToCap()` cap-lowering sweep, `confirmReleaseSelected()` manual release, `performCheatReplace()` cheat release-and-replace) and any future one. `checkSpeciesCap()`'s weakest-picker additionally excludes `id===1` from candidacy so cap enforcement keeps working correctly (releases the next-weakest instead of silently no-op'ing). `showReleaseModal()` also excludes `id===1` from ever appearing as a checkable candidate, even when unassigned.

### Universal Species-Cap Enforcement — Box Membership Only (SETTLED — v0.44)
`checkSpeciesCap()`'s exemption guard is `if(individual.holder||individual.breeding) return;` (not `holder` alone), and its `liveNonShinyBox` filter excludes both `p.holder` and `p.breeding`. `sweepSpeciesToCap()` (the global cap-lowering sweep) has the identical exclusion on its `allBoxed` filter. `checkSpeciesCap(p)` is called at every point a Pokémon becomes box-eligible (`holder` and `breeding` both become falsy): `unassignPokemon()` (after `p.holder=null`), `releaseDaycarePair()` (after `p.breeding=false`, both parents), and Day Care Research Mode's pair-release step (functionally identical to `releaseDaycarePair()`). No call needed on the reverse transition (into party or into breeding) — that direction can only hold steady or reduce a species' box count, never push it over cap.
- **v0.45.5:** `liveNonShinyBox` (and the identical `allBoxed` filter in `sweepSpeciesToCap()`) key on `(dexId, formName)` instead of bare `dexId` whenever the species is Permanent-nature — see Permanent vs. Temporary Form Nature below.

### Family IV Inheritance on Species-Cap Overflow (SETTLED — v0.32, NEW; re-scoped v0.45.7)
- **v0.45.7 — this is now a bonus applied to whichever individual "Species Cap Enforcement on Evolution + Release Priority" (below) has already selected for release by move-power ranking, not an independent first-checked mechanism with its own trigger/recipient logic.** The description below (recipient selection, IV total comparison, discard-the-donor mechanics) is otherwise unchanged — only *which individual* it's evaluated against has changed: always the move-power-selected release target, never whatever individual happened to call `checkSpeciesCap()`. See that section for the bug this fixes and why the distinction matters.
- **Trigger:** only when a catch of species X would exceed `state.speciesCap` for
  species X specifically (the per-species check above). Shiny catches are exempt from
  the cap (existing rule) and never trigger this.
- **If the cap has room:** no change — this feature doesn't engage, wild is added to
  the box normally.
- **If the cap would be exceeded** (the "overflow individual" case above), instead of
  simply releasing the wild:
  1. Build the full evolutionary family pool via `EVO_TREE` — the whole connected tree,
     all branches (e.g. all 8 Eeveelutions count as one pool), every currently-owned
     individual across every species in that family, **shinies included**.
  2. Sort that pool by level, **descending**.
  3. Walk the sorted list; the **first individual whose current IV total is less than
     the wild's IV total** inherits the wild's full IV set (`p.ivs` replaced,
     `stats`/`maxHP` recalculated via the existing formula, HP healed to new full).
     The wild is then discarded (not added to box).
  4. If no pool member qualifies (wild's IV total ≤ everyone's): wild is released as
     before — unchanged catch-then-release/overflow behavior, no change.
- **IV total** = sum of all 6 IV stats (`hp+atk+def+spatk+spdef+spd`, max 186).
- **`getFamilyDexIds(dexId)`** — returns every dexId in a species' evolutionary family, by calling `getFamilyMembers(entry.familyId)` (never a raw `EVO_TREE` walk — see the Implementation Note below for why). Did not exist prior to v0.32.
- **v0.37:** now also triggers for perfect-IV incoming individuals, since they're no longer exempt from `checkSpeciesCap()` entirely (see "Perfect-IV Species-Cap Exemption" below). A donor that isn't itself perfect can never make a recipient perfect — donation copies IVs wholesale, so this can't manufacture additional perfect-IV individuals beyond ones directly rolled at creation.
- **Implementation Note:** family-pool lookups (here and anywhere else that needs "every dexId in this evolutionary family") must go through `getFamilyMembers(familyId)`, never a raw `EVO_TREE` edge-walk — `EVO_TREE` only holds the ~27 rows for branching-evolution special cases; ordinary single-path lines are defined purely via `evolvesIntoId` in `pokedex.js` and are invisible to an EVO_TREE-only walk. See Data Architecture / Species Identity and Resolved Bug Index.

### Per-Species Cap Overrides (SETTLED — v0.38, NEW)
- New `state.speciesCapOverrides = {dexId: number}` map (default `{}`) — lets a specific species' effective cap differ from `state.speciesCap`, in either direction (higher or lower).
- **Set/edit:** a field at the bottom of Species Detail (above the caught-individuals list) shows this species' effective cap (override if set, else the global default) and is directly editable inline.
- **Audit/bulk view:** a "View All" button next to that field opens a modal listing every species with an active override — each row inline-editable, plus a ✕ to delete (reverting that species to the global default).
- **Range: 0–99.** 0 is valid — that species can never be held in the box at all (party-only), same box-only semantics as the global cap.
- Slots into the same `checkSpeciesCap()` logic as the global cap: box-only counting (**v0.49: every held copy counts — see "Shiny Cap + Caps Count Every Held Copy"**), box-only release pool, same IV-donation eligibility rules — the override value is simply substituted for `state.speciesCap` when one exists for that dexId.
- **Lowering an override** (including deleting one that drops the effective cap) triggers the same confirm-and-sweep behavior as lowering the global cap dropdown — box-only, shiny-exempt. *(v0.49: shiny-exempt no longer — shinies sweep against their own cap; held copies count, boxed still the only release pool.)*
- Part of the SAVE_VERSION 24 → 25 bump (see Versioning). Migration: `speciesCapOverrides:{}` defaulted on every load.
- **v0.45.5:** stays keyed by bare `dexId` even for Permanent-nature species — one override value applies uniformly to every form of that species (e.g. one "Unown cap" field governs all 28 letters individually), not a per-form override. See Permanent vs. Temporary Form Nature below.

### Shiny Cap + Caps Count Every Held Copy (SETTLED — v0.49, NEW)
- **v0.49.1 — cap pools fixed (bug since v0.45.5).** `sameCapPool()` only checked the *triggering* individual's form nature, so a base-form trigger (formNature null) lumped every form of that species into one pool — at cap 1, a new Weezing could release the Galarian Weezing. Now symmetric: same form → same pool; two different forms share a pool only if **neither** is Permanent/Cosmetic (Temporary forms still share with their base). `sweepSpeciesToCap()` groups per individual by the same rule instead of deciding from the first individual.
- **Shiny per-species cap (new).** `state.shinyCap` (default 6) plus `state.shinyCapOverrides = {dexId: number}` (default `{}`, range 0–99), mirroring `speciesCap` / `speciesCapOverrides` exactly: the global value sits beside the existing species-cap dropdown; the per-species override sits beside the species override field in Species Detail and in the same "View All" overrides modal. Shinies were previously never released; now shinies have their own pool and cap, and the non-shiny cap continues to ignore shinies (two separate pools per species, same `sameCapPool()` form rules).
- **Both caps now count every held copy of that species:** boxed, in an aide's party, and at the Day Care — reversing v0.38's box-only counting. **Release targets are still boxed only** — party and Day Care individuals are never auto-released. So the box keeps `cap − (party + Day Care count)`, floored at 0 (e.g. cap 6 with 2 Pidgey in a party → up to 4 boxed).
- **Shiny release choice:** exactly the standing rule used for non-shiny — release the boxed individual with the **lowest total equipped-move power** (spent TMs, which don't inherit), **newer catch released on ties**; Family IV Inheritance bonus unchanged. No special protection for 🦄 (Jack, v0.49): move power is what doesn't inherit down — IVs do — so a released 🦄 just means another one is made eventually.
- **Lowering either cap or override** runs the existing confirm-and-sweep, now per pool (non-shiny sweep ignores shinies; shiny sweep only touches shinies), boxed only.
- **SAVE_VERSION 35 → 36.** New fields `shinyCap:6`, `shinyCapOverrides:{}` defaulted on load. **No automatic sweep on upgrade** — existing saves keep every shiny they have; the caps only apply from the next catch/evolution/unassign onward, or when the player lowers a cap.

### Species Cap Enforcement on Evolution + Release Priority (SETTLED — v0.35; priority corrected v0.45.7)
- Cap check fires from every point an individual becomes box-eligible: catches, evolutions (via `applySpeciesSwap()`, called by every evolution path — not just `catchPokemon()`), and unassignment from a party or breeding pair (`unassignPokemon()`, `releaseDaycarePair()`, Day Care Research Mode's pair-release step) — see "Universal Species-Cap Enforcement." **`checkSpeciesCap()` has no awareness of which of these triggered it**, so the release decision must be identical regardless of source.
- **v0.45.7 — corrected priority order (was inverted; see bug below):**
  1. **Release target is always chosen first by move-power ranking** — the weakest individual across the full same-species **boxed** pool (box-only since v0.38), compared by **total equipped-move power** (sum of all 4 `equippedMoves[].power` slots), lowest total loses. Ties broken by **catch order** (`p.id`, ascending = earlier): the **later** catch is released, keeping the original/longest-held individual. This step runs unconditionally — every cap overflow resolves this way, with no exception based on why the individual entered `checkSpeciesCap()`.
  2. **IV-donation is then applied as a bonus to that already-chosen release target**, not as an independent, earlier-checked path: if the release target's IV total is higher than some other family member's, that member inherits its IVs (see "Family IV Inheritance on Species-Cap Overflow") before the release target is actually removed. If no eligible donation recipient exists, the release target is simply released with no donation.
- **The bug this replaced (found and fixed v0.45.7):** the previous implementation ran IV-donation *first*, independently of move power, on whichever individual triggered the check — if any family member had lower IVs than the trigger individual, IVs were donated and **the trigger individual itself was deleted outright**, before move-power ranking ever ran. This meant an individual's fate depended on *why* it entered `checkSpeciesCap()` rather than on the documented rule. Concretely: moving an existing, leveled, moves-equipped party member into an at-cap box (via `unassignPokemon()`) could get that real, invested individual deleted as an IV "donor" — its higher IVs got copied onto whichever box member had the lowest IVs, and the leveled/moves-equipped individual itself was discarded — even though it was never the weakest by move power and the move-power comparison never ran at all. The original v0.32 design intent for IV-donation was specifically a fresh wild catch overflowing the cap (nothing of real value lost by discarding it), but the same code path fired identically for a trained individual re-entering the box, with no distinction. Reported live via exactly this scenario (a level 65 moves-equipped Clefairy moved party→box, deleted in favor of upgrading a box Clefairy's IVs).
- This replaces the old "always release the newcomer on overflow" fallback for both catches and evolutions — an existing weaker individual can now be released instead of the new arrival, per the (now-corrected) priority above.
- No SAVE_VERSION impact.

### Species Detail Form Selection (SETTLED — v0.41)
- Every "click into Species Detail" handler must set `dexSelectedFormName=entry.formName||null` — reading the clicked entry's actual form, never hardcoding `null` — because "form-only" species (whose only Pokédex row already has a non-null `formName`, with no null-form sibling row at all; 35 dexIds dataset-wide, Nidoran♀/♂ are the only two reachable in this Kanto-scoped game) get force-mismatched against every filter keyed on `(p.formName||null)===(dexSelectedFormName||null)` otherwise.
- `dexSelectedFormName` is transient, page-local UI state, never written to `state` — no SAVE_VERSION impact, and a fix here self-heals every existing save on load.

### Permanent vs. Temporary vs. Cosmetic Form Nature (SETTLED — v0.45.5, extended v0.45.6)
- **`formNature` column** on `pokedex.js` rows: exactly `"Permanent"`, `"Temporary"`, or `"Cosmetic"` (Excel-authored). Unlike `ENCOUNTERS.formName` below, `convertPokedex()` builds its output from an explicit, hardcoded field list rather than passing every column through generically — so this required a one-line addition to the converter itself (bumped **v9 → v10**; see "Excel → JS Pipeline"), not just a new Excel column. Any value other than the exact strings `"Permanent"` or `"Cosmetic"` — including `"Temporary"`, blank, or a row that hasn't been given one yet — is treated as Temporary. No backfill required on ship: every pre-existing multi-form species (Deoxys, Rotom, Mega Raichu, existing Alolan/Galarian rows) keeps today's exact behavior until explicitly marked otherwise.
- **The distinction — three natures, two different axes:**
  - **Temporary:** the same individual capable of changing (Deoxys, Rotom's appliance forms, Mega evolution, Giratina's Altered/Origin shift) — one catch, one cap slot; sprite/base stats differ per form but cap/species identity does not.
  - **Permanent:** in practice a different species (Alolan/Galarian/Hisuian/Paldean regional variants) — each form caught and capped independently, **and** gets its own row in the evolution chain visual (see "Cosmetic-Nature Forms Excluded from Chain Fan-Out" under Evolution Chain Visual).
  - **Cosmetic (v0.45.6, NEW):** caught/capped/dex-tracked independently exactly like Permanent — `isPermanentFormNature()` treats the two identically for every cap/dex/catch purpose — but does **not** get its own line in the evolution chain visual. For a species with dozens of same-tier variants that carry no evolutionary significance of their own (Unown's 28 letters, future Pikachu costume forms), a full fan-out of one line per form is unreadable clutter; Cosmetic exists specifically to opt a form out of that fan-out while keeping every gameplay behavior (cap pooling, dex completion, research tracking) identical to Permanent.
- **Research tracking is unaffected by this field.** `researchLog`/`formsDiscovered` have been keyed by `(dexId, formName)` for every form, Permanent or Temporary, since v0.45.4's Per-Form Identity work (see Research & Pokédex) — this field doesn't change or duplicate that.
- **Species cap** (`checkSpeciesCap()`, `getEffectiveSpeciesCap()`, the box-count filter behind the Ball-Avoid toggle, and `sweepSpeciesToCap()`) keys its box-count pool by `(dexId, formName)` instead of bare `dexId` when `isPermanentFormNature()` is true (`formNature` is `"Permanent"` **or** `"Cosmetic"`); a Temporary or unmarked entry keeps today's dexId-only pool. Catching a 6th "A" Unown triggers catch-then-release against other boxed "A"s only — no effect on "B" or "!" counts.
- **`speciesCapOverrides` stays keyed by bare `dexId`** (see Per-Species Cap Overrides above) — one override value governs every Permanent- or Cosmetic-nature form of that species uniformly. A Unown override of 3 caps all 28 letters at 3 individually, not a combined pool of 3 across the species.
- **No Pokédex grid, dex-completion count, or Species Detail UI changes required.** The existing Per-Form Species Detail Navigation mechanism (below) already filters the caught-individuals list, its count, and research/evolution data to the selected form tab for any multi-row dexId, regardless of nature — Unown gets 28 tabs (A–Z, `!`, `?`) automatically, no special-casing. The Pokédex grid/dex-completion count itself stays one collapsed entry per dexId, unchanged across all three natures.
- **First real case:** Unown — `formNature:"Cosmetic"` on all 28 chamber-letter rows once Jack updates the Excel sheet (currently still `"Permanent"` from v0.45.5; see Outstanding Data Tasks). Cap/dex/catch behavior is identical either way; only the evolution-chain fan-out differs (see "Cosmetic-Nature Forms Excluded from Chain Fan-Out"). See Wild Encounter Form Resolution, Research & Pokédex for the rest of Unown's v0.45.5 work.
- No SAVE_VERSION impact — `p.formName` already exists on every individual since v0.33 (Same-DexId Branching Form Evolutions); this is read-time logic keyed off existing fields, no new persisted state.

---

## Day Care / Breeding System (SETTLED — v0.26, revised v0.27, v0.28, v0.29)

### Location & Slots (revised v0.27)
- **v0.27:** Day Care is its own standalone map location — `locationId: pokemonDaycare` ("Pokemon Daycare"), connected only to Route 5 (`travelTime: 1`, `heals: true`, `mapCol: 121`, `mapRow: 94`). `defaultEncounterMethod` is populated (`"cave"`, an Excel-template artifact) but functionally inert — the Daycare has zero `encounters.js` rows, so the value is never read. `DAYCARE_LOCATION_ID` points at `pokemonDaycare` instead of `route5` (previously buried inside Route 5's generic location panel).
- The Day Care section still renders inside `showMapDetail()` for whichever location `DAYCARE_LOCATION_ID` currently points to, alongside the existing Shop-style section pattern — no change to that rendering logic itself, only to which location triggers it.
- ~~1 free slot by default, purchasable up to 3 total, $100 per additional slot~~ — **replaced v0.56.2 (Jack): one slot per Day Care discovered** (Kanto, Johto, Sevii and, from v0.58, two in Hoenn → up to 5). Slots bought before v0.56.2 are kept: the slot count is whichever is higher, `state.daycareSlots.purchased` (now only a floor, never raised again) or the number of discovered Day Cares (`getDaycareSlotCount()`). No Buy Slot button, no money involved; no save change. A new region's Day Care adds a slot (New Region Checklist).
- `state.daycareSlots` field (introduced v0.26) tracks slot count purchased and the current occupants/state of each slot — unaffected by the v0.27 location move.

### Day Care Network (SETTLED — v0.55, Jack)
- **Three Day Cares, one network:** **Pokemon Daycare Kanto** (`pokemonDaycare`, next to Route 5 — the old "Pokemon Daycare", id kept for saves), **Pokemon Daycare Johto** (`pokemonDaycareJohto`, next to Route 34, map spot down-left of it — where HG/SS has it) and **Pokemon Daycare Sevii Islands** (`pokemonDaycareSevii`, next to Four Island, map spot north of it — where FR/LG has it). Each heals, `travelTime` 1, no wild encounters.
- **v0.58 adds two in Hoenn:** **Pokemon Daycare Hoenn** (`pokemonDaycareHoenn`, next to Route 117) and **Pokemon Daycare Battle Resort** (`pokemonDaycareBattleResort`).
- **They share everything:** the same slots, pairs and eggs (`state.daycareSlots` is global). An aide at any of them can drop off and collect; every one shows the same Day Care panel and "manage breeding on arrival" in the mission modal. Research Mode works at any of them.
- Code: `DAYCARE_LOCATION_IDS` + `isDaycareLocation()` / `isAnyAideAtDaycare()` replace single-id checks; `DAYCARE_LOCATION_ID` stays as Kanto's (fallback view).
- **Naming:** "Pokemon Daycare <Region>". A region with two (Hoenn: Route 117 + Battle Resort; Galar's two Nurseries) names the second by place, e.g. "Pokemon Daycare Battle Resort". See the New Region Checklist.

### Mission Modal Messaging (SETTLED — v0.27, NEW)
- In the "Choose Destination" modal, `selectMissionDest()` special-cases `DAYCARE_LOCATION_ID`: instead of the generic "(research on arrival)" summary text, it shows **"Carl Oak → Pokemon Daycare (manage breeding on arrival)"** — since there's nothing to research at the Daycare, and this clarifies that breeding itself is managed via the Map tab node, not the destination modal.
- Dispatch mechanics are otherwise unaffected — selecting Daycare still sends the aide there normally via the standard travel system.

### Assigning a Pair
- Any 2 owned Pokémon — party or box — can be assigned to an open slot.
- Once assigned, both are reserved/unavailable for Aide missions until collected — same restriction as being actively assigned to the Aide.
- The Aide must physically travel to the Day Care to drop off a pair and again to collect completed eggs — the normal travel-time mechanic, same as visiting any other location. Once dropped off, incubation runs indefinitely in the background — it does **not** block the Aide from being dispatched elsewhere in the meantime; only the drop-off/collect actions themselves require the Aide's physical presence at the Day Care.

### Multi-Aide Access (SETTLED — v0.40)
The facility (`state.daycareSlots`) is global/shared — no per-aide state exists there at all. Any aide physically present at the Day Care can manage breeding (breeding-pair selection, egg pickup, etc.) — the deciding check is "is *this* aide at `DAYCARE_LOCATION_ID`," not a hardcoded Carl Oak check. Both aides can be at the Day Care simultaneously with zero conflict, since nothing about the feature is aide-scoped once past the "who unlocked the UI" gate.

### Pair Selection UI (SETTLED — v0.56.2, Jack; replaces the v0.28/v0.29 row lists)
The pop-up opened by "+ Drop Off Pair". **Goal-first:** you pick the family you want eggs of, then only partners that actually produce it.
- **Screen 1 — "Breed for":** a grid of **family boxes**, 6 per row (half a Pokédex grid box), 44 px sprite (Pokédex 48 px), a short family name under it (cut short with "…") and a small count of how many of that family you can use. The box shows the **lowest family member you've seen** (`seenDexIds`); the family name is that member's name. Families are listed in family order. Only families with at least one usable individual (owned, party or box, not already breeding, not in a "No eggs"-only species) appear. **Ditto never appears here** (nothing hatches as Ditto).
- **Tapping a family** lists its usable individuals (sprite row: name, #id, rarity badge, level, gender, 👤 held / 📦 box) — the step is **skipped when there's only one**.
- **Screen 2 — partner:** family boxes again (Ditto's box first), showing only families with an individual that can pair with the chosen one (`canBreedPair()`) **and** whose egg is the chosen family (`getBreedResultDexId()` lands in the same family — the mother, or the non-Ditto parent, decides). In practice:
  - chosen **female** → every family with a male in a shared egg group, plus Ditto;
  - chosen **male** → females of his own family, plus Ditto — with a note: *"A male only passes on his family with a female of his family or a Ditto. To breed with another family, pick a female first."* If there are neither, the note says so and nothing is listed;
  - chosen **genderless** → Ditto only (same kind of note).
  Tapping a partner family lists its usable individuals (skipped when there's only one).
- **Footer pinned at the bottom** of the pop-up (`position:sticky`): the F + M = C preview, "Will produce", hatch time, and **Drop Off Pair** (disabled until a partner is chosen). "◀ Back" steps back one screen; ✕ closes.
- Research Mode's automatic pairing is unchanged. Display/interaction-only — no `state` schema change.
- *History:* v0.28 replaced the two dropdowns with a two-step sprite-row list (Parent A, then compatible Parent B); v0.29 sorted it by family; v0.44 put Ditto first.

### Day Care Research Mode (SETTLED — v0.44)
New per-aide checkbox, backed by persisted `aide.researchMode` (boolean, default `false`) and `aide.researchPair` (`{parentAId, parentBId, resultDexId, nextReadyAt, eggsQueued}` or `null`) — **requires the SAVE_VERSION 28→29 bump**, see central Versioning table. Lives inside `renderMethodPrefs()`'s Encounter Methods panel, scoped to when the Day Care itself is the selected destination, not a global toggle. Toggling it on immediately attempts pair selection if none is active, independent of hitting Dispatch. `researchPair` is functionally parallel to a `daycareSlots.slots[]` entry but tracked separately and never counted against `daycareSlots.purchased` capacity.

Selection pool is box-only (`!p.holder && !p.breeding`), restricted to `canBreedPair()`-compatible pairs, preferring a pairing whose result species isn't yet `breedingTested`; falls back to any valid compatible pair if none are untested; stays `null` if no valid pair exists at all. Selected parents are locked (`p.breeding=true`) exactly like a manual pair.

`updateResearchModePairs()`, called once per aide at the top of `gameTick()` alongside `professorAutoTestEvolutions()`: for every aide with `researchMode` and no active `researchPair`, attempts selection. **v0.45.3 fix (behavior corrected from the original description below):** while an aide with an active `researchPair` is away from the Day Care, its egg queue still advances via the same remainder-preserving interval loop `updateDaycareQueue()` uses, uncapped — the clock never pauses. But while the aide **is** physically at the Day Care, the switch now processes **one interval at a time**: accumulate exactly one egg, collect it immediately through the same pipeline `collectDaycareSlot()` uses, set `breedingTested` for the result species, release both parents (including the `checkSpeciesCap()` call from "Universal Species-Cap Enforcement"), then — only if `researchMode` is still `true` — immediately select a new pair, continuing from the exact moment that egg hatched (not from "now"), and loop again against any remaining unconsumed elapsed time. Bounded by a 1000-iteration guard, the same spirit as `OFFLINE_LOOP_CAP` elsewhere. This mirrors what live, unthrottled ticking always did naturally — with the aide parked at the Day Care and `gameTick()` firing every second, `eggsQueued` reaches 1 and the very next tick collects and switches, one egg per pair, always. **Original bug:** the very first implementation instead let the whole elapsed backlog accumulate on the *current* pair before ever checking for a switch — so a single actual `gameTick()` firing after a browser-throttled background tab (which can go long stretches between firings) would let one species absorb dozens of eggs before switching, then switch at most once per call regardless of how much real time that call covered. Reported live: 32 eggs collected, only ~8 families newly researched from a single idle-offscreen session — confirmed root cause and confirmed fixed via direct testing (a 30-hatch-interval backlog in one call now spans 5 distinct species instead of 1). Unchecking the box takes effect the same way as before: it doesn't stop anything mid-cycle, it just prevents the next pair from being picked once the aide is next physically present for a switch.

Read-only "Research Pairs" section on the Day Care screen — sprite row (reusing `daycareSpriteRowHtml()`) + live countdown per aide with an active `researchPair`, no manual buttons; fully automatic. Multiple aides can run Research Mode in parallel, naturally non-colliding since a locked individual (`p.breeding`) can't be selected by a second aide's pair-selection pass.

**v0.45.7 — `findResearchPair()` freeze bug, found and fixed.** `findResearchPair()` shuffles the entire eligible box pool and does an **O(n²) exhaustive scan** — every pair against every other pair — looking for a match whose result species isn't yet `breedingTested`, and critically **does not exit early** once no untested match exists: it scans the full n² combination space before falling back to any valid pair. At a realistic box size (~1,000 eligible individuals after extended play), that's on the order of 500,000 pair-checks per call. `updateResearchModePairs()`'s catch-up loop (the `guard<1000` cap in "v0.45.3 fix" above) can call this **up to 1,000 times in a single pass** when reopening after a long gap — and the guard only bounds the *number* of pair-switches attempted, not the cost of finding each one. Confirmed via direct test: a single catch-up pass with a ~1,000-entry box, a research pair 10 real days stale, and most species already breeding-tested (both conditions naturally arising from extended, successful play — hence why this only surfaces after roughly a week or more of active use) exceeded 60 seconds without completing. **This, not TurboMode or the offline encounter-simulation loop (both confirmed fast via direct testing — see "Cheat Codes" above), is the actual cause of reported multi-minute freezes on reopen.** Fix: `findResearchPair()`'s search is now bounded to a capped random sample of candidate pairs (rather than an exhaustive shuffle-scan), falling back to the first valid pair found within that budget if no untested match turns up — preserves "prefer untested" behavior for the common case without guaranteeing a full scan of a large box. No `SAVE_VERSION` impact — this is a pure algorithmic fix, no schema change.

### Breeding Sprite Preview — F + M = C (SETTLED — v0.29, NEW)
- **Result Preview (step 2, pre-drop-off):** the existing text prediction gains a sprite row — Parent A sprite + Parent B sprite = predicted Child sprite, using the same `?` placeholder as before if the result species hasn't been seen yet (no new silhouette asset).
- **Active slot display:** while a slot is breeding, a persistent sprite row — Female/A sprite + Male/B sprite = Child sprite (or `?`) — renders **above** the existing "🥚 N eggs ready · next in M:SS" queue line. Both coexist; the queue text is not replaced.
- **Ditto positioning:** in both the preview and the persistent slot row, Ditto always renders in the **second** position, regardless of whether it was actually selected as Parent A or Parent B.
- Display-only — no `state` schema change, no new fields on the daycare slot record.

### Compatibility — Full Egg-Group Rules
- Undiscovered egg group (legendary/mythical species) → not breedable at all.
- Opposite genders required, **or** one parent is Ditto (any gender accepted with a Ditto pairing).
- A shared value between `eggGroup1`/`eggGroup2` is required on both parents, unless Ditto is one of the pair.
- Two Dittos together → not breedable.
- Genderless non-Ditto species → can only pair with Ditto.
- **Cross-family breeding is fully supported** — two different families can interbreed if they share an egg group; this is not restricted to same-family pairs.
- **Implementation Note:** egg-group and breedability checks must match the data's actual string values, not an assumed/mainline-style label — `isUndiscoveredOnly()` matches literal `'No eggs'` in this dataset, not `'Undiscovered'`.

### Result Species
- The result is always the **lowest-evolution root** of the **female** parent's family (or the non-Ditto parent's family, if Ditto is involved) — mirrors the mainline "mother determines species" rule.
- **Dual-root family exception (v0.38, NEW):** a small number of families have no shared baby stage at all — two (or more) independent roots instead (currently just Nidoran♀/Nidoran♂ in this dex's data). For these, species determination is **random among the family's roots** (50/50 for a 2-root family), regardless of which parent, gender, or Ditto involvement produced the egg — matching the real games' handling of this specific case, which is an explicit exception to "mother determines species," not an application of it. Generalizes automatically to any future dual-root family (derived from the data, not hardcoded to Nidoran specifically) — single-root families are completely unaffected.
- **No incense mechanic, no variability** — explored and deliberately dropped in favor of a fully deterministic result (the one explicit dual-root exception above aside).

### Result Preview
- Shows the real predicted species name if it has already been seen by any means (`seenDexIds`) — reuses existing dex-tracking infrastructure, no new "confirmed breeding result" system.
- Shows `?` if the predicted species hasn't been seen yet, resolving automatically once it's collected (same seen-based reveal pattern used throughout the Families Tab — see "Evolution Chain Visual").

### Storage & Timing
- Hatched babies are subject to the existing per-species cap (see "Per-Species Catch Cap" above, now player-editable) — applied individually per egg, same as any other catch.
- **Hatch time formula:** `minutes = max(1, round(eggCycles × 0.176))`, derived from each species' existing `eggCycles` field (already present in the data — no new column needed). Calibrated so a ~20-cycle species lands at ~5 minutes; range across the actual data (5–120 cycles) works out to roughly 1–21 minutes.
- Processed like a mission — live countdown while the app is open, offline catch-up on return.

### Continuous Batch Hatching (SETTLED — v0.28, log events extended v0.37)
- Slot record fields: single-use `readyAt` replaced by `eggsQueued` (int, starts 0) + `nextReadyAt` (an ongoing anchor that keeps advancing, doesn't reset until pulled) — supports offline accumulation instead of one baby per drop-off.
- `updateDaycareQueue(slotIndex)`: while `Date.now() >= rec.nextReadyAt`, increments `eggsQueued` and advances `rec.nextReadyAt += hatchMinutes*60000` — a remainder-preserving loop, same pattern as `processOfflineTime()`'s mission catch-up. Called on `buildDaycareHtml()` render and at the top of `collectDaycareSlot()`, so it's correct whether the app was open or closed.
- **Collection:** `collectDaycareSlot()` runs the queue update, then hatches **all** queued babies in one go, each individually through the full pipeline: `makePokemon` → `dexHistory` → `recordAbilityObserved` → `recordCapture` → `checkSpeciesCap` → `logCaptureRarity` → `recordNewSpecies` (per-species cap release still applies per-egg). The slot is **not** cleared — `eggsQueued` resets to 0, the pair stays assigned, `nextReadyAt` keeps counting from where it left off. Log line is a batch summary, e.g. "Collected 20 eggs at the Day Care! (18 kept, 2 released — species cap) — 3 new species, 1 shiny!" (each category omitted if zero).
- **Uncapped** — however many intervals fit in the elapsed time, same philosophy as mission offline catch-up.
- `releaseDaycarePair()` ("Pull Out") ends the loop and returns parents to the box, forfeiting any uncollected `eggsQueued`. Confirm dialog warns about this if `eggsQueued > 0` at the time.
- `buildDaycareHtml()` slot display shows a live queue count (e.g. "3 eggs ready · next in 1:24") — Collect button enabled whenever `eggsQueued > 0`.
- SAVE_VERSION 19 migration: any slot with the legacy `readyAt` field converts to `nextReadyAt: readyAt, eggsQueued: 0` on load.
- **Implementation Note:** any acquisition pathway that bypasses the normal wild-encounter flow (breeding is the current example) must explicitly call the full side-effect pipeline above — `logCaptureRarity()` and `recordNewSpecies()` are not fired automatically just because `recordCapture()` ran, since eggs skip the normal encounter/sighting phase entirely.

### Shiny Rolls at Hatching (SETTLED — v0.30)
- Day Care eggs roll for shiny: `Math.random() < 1/4096` per egg, no ball consumed.
- **Rolled at pickup, not at incubation** — `eggsQueued` is a plain counter with no
  per-egg record, so no Pokémon object (and thus no shiny flag) exists until
  `collectDaycareSlot()` calls `makePokemon()` for each egg. Collecting a large batch
  at once rolls shiny independently for each egg in that same batch, all at the moment
  of collection — not spread out chronologically as each egg finished incubating.

### Dex Display — Breeding Status (SETTLED — v0.30)
- Three display sites check `p.breeding` first, ahead of the `holder`/unassigned fallback, and show **"🥚 At Day Care"** in place of "📦 Unassigned" / "Held by: —" (no dimmed `.unassigned` styling, since it isn't idle): `renderDexViewAll()` (All Catches tab), `renderDexDetail()` (a species' "Your Catches" list), `showPokemonDetail()` (individual Pokémon modal's "Holder:" line).
- The other Dex views (`renderDexPokedexGrid()`, `renderDexFamilies()`, `renderDexSpecies()`) don't show per-individual Held/Boxed status at all — nothing to change there.
- Reads the existing `p.breeding` field — no schema change, no SAVE_VERSION impact.

### Interaction with the Families Tab Root-Placeholder Fix
- Day Care is the primary intended path for filling in a family's previously-unseen root (e.g. Pichu) — see "Evolution Chain Visual" for the display-side fix this feeds into. No special-cased interaction is needed: once a bred Pokémon is collected, it's logged into `seenDexIds` exactly like any other catch, which is what resolves the root placeholder.

---

## Nicknames (SETTLED — v0.20)
- New optional field `nickname` on individual Pokémon objects (`state.dex` entries, referenced by `state.party`)
- **Trigger:** editable only via poke-modal detail view — no prompt on catch
- **Display rule:** anything referring to a specific Pokémon instance uses `getDisplayName(p)` — `p.nickname` if set; otherwise `p.species`, with `" ("+p.formName+")"` appended for a form-variant individual (e.g. "Raichu (Alolan)"); anything species-wide (Family/Species cards, route encounter tables, shop, evolution method lists) continues to use the species name directly. `getDisplayName()` replaces raw `p.species` at every instance-level display/log site: party list, poke-modal header, all `addLog()` calls referencing a specific Pokémon (catch, faint, win, EXP, level-up, evolution, revive)
- **Input:** plain text input in poke-modal, max length 30, no other character constraints
- **Clearing:** submitting an empty/whitespace-only input sets `nickname` back to `null` (reverts display to species name)
- **Evolution:** nickname persists unchanged across evolution — only the underlying `species`/`pokedexId` change
- **Save migration:** backfills `nickname: null` on all existing `state.dex` entries for pre-v13 saves

---

## Evolution Block (SETTLED — v0.20)
- New optional field `evolveBlocked` (boolean, default `false`) on individual Pokémon objects
- **Scope:** per-individual, not per-species — blocking evolution on one Caterpie has no effect on any other Caterpie owned
- **Effect on level-up evolutions:** `checkEvolution()` gains an early-out — if `p.evolveBlocked` is true, skip evolution entirely (Pokémon still levels up and gains EXP normally, it just doesn't transform)
- **Effect on item-based evolutions:** the manual Evolve button(s) in poke-modal are disabled/hidden whenever `evolveBlocked` is true for that individual, even if a confirmed item-based method exists
- **UI:** checkbox lives in poke-modal, alongside the nickname field
- **Save migration:** backfills `evolveBlocked: false` on all existing `state.dex` entries for pre-v13 saves

---

## Research & Pokédex (SETTLED)

### Philosophy
- The Dex never reveals data the player hasn't earned through gameplay

### Dex Navigation (SETTLED — v0.22 restructure)
- Top-level **3-tab bar**: **Pokédex** / **Families** / **All Catches** — replaces the old breadcrumb+button header.
- **Families** tab keeps its existing drill-down: Family Cards (Layer 1) → Species Cards (Layer 2) → Species Detail (Layer 3), with the existing Back-breadcrumb, unchanged.
- **Families open in place (v0.56.7, Jack — Your Pokédex):** tapping a Family Card no longer goes to Species Cards; it opens a list right under the card of every Pokémon you hold from that line (box, parties, Day Care), drawn with the All Catches row (`fillViewAllRow()`), ordered by dex #, then form (`compareFormNames()`), then catch #. Tapping the card again closes it (▶ / ▼ on the card). Several can be open at once. Tapping a row opens the Pokémon pop-up (`showPokemonDetail()`), so nicknaming, releasing and the species-page link work as in All Catches. The list ends with a small **"Species ›"** link that goes to that family's Species Cards (the old tap target). A family seen but with nothing held shows "None held" and the link. Tapping a chain node still works as before. Open families are JS-only (`dexOpenFamilies`): kept while you stay in the Dex, cleared when you switch to another main tab (Party/Log/Map) or reload. The list follows the family, not Hide Researched — when a family is shown, all of it is shown. **Official Pokédex:** unchanged (tap goes to Species Cards; there's nothing held to list).
- **All Catches** tab: unchanged flat list — see "All Catches View — Sorting" below.
- **Collapse Menus (v0.56.4; extended v0.56.8, Jack):** every Dex screen in both Pokédexes (Pokédex grid incl. Living Dex, Family Cards, Species Cards, Species Detail, All Catches, Official Species) has a right-aligned `Collapse Menus` / `Expand Menus` button in the title row (`#dex-subnav`; the grid shows this row too as of v0.56.8). The Official / Your chooser has none. Collapsed hides the Party/Log/Dex/Map tab bar (`#tab-bar`), `#dex-stats`, `#dex-top-controls` and `#dex-toptabs`. The title row (with ◀ Back), sort, filter, search and the list stay.
  - **Stays collapsed while moving around the Dex** (v0.56.8; before, any view change reopened the menus) until Expand is tapped or the page reloads. One setting shared by both Pokédexes.
  - **Log and Map (v0.56.8):** each has its own, separate setting. **Log** gains a title row ("Log — Full / Condensed / Custom") with the button; collapsed hides the tab bar, the Encounter box, the Full/Condensed/Custom buttons and Filter. **Map** has it on the Discovered Locations row; collapsed hides the tab bar and the region buttons, so the map gets the space. Party has none (each aide already collapses).
  - **Not saved** — JS only (`menusCollapsed` `{dex,log,map}`). While collapsed the main tabs are hidden, so Expand first to switch tabs.
  - **Implementation Note:** `applyMenusCollapse()` sets the shared `#tab-bar` from the **active** tab's setting and must run on every tab switch and every Dex view change; otherwise a jump made by code (a Pokémon's pop-up → species page) can leave the tab bar hidden on a tab that isn't collapsed.
- **Pokédex** tab (new, v0.22): see "Pokédex Grid View" below.

### Official Pokédex / Your Pokédex (SETTLED — v0.37, NEW)
- **Entry screen:** tapping the Dex bottom-nav tab now first shows a chooser — **"Official Pokédex"** / **"Your Pokédex"**. First-ever visit (per device) defaults here; every subsequent visit auto-jumps to the last-visited mode + sub-tab combo.
- **Persistence: device-local, outside the save file** — same pattern as the Theming System (see below), a single "last destination" value overwritten on every navigation. No SAVE_VERSION impact.
- **Your Pokédex:** unchanged from pre-v0.37 behavior — Pokédex/Families/All Catches sub-tabs, all existing research-gating (silhouettes, ability/gender/evolution/encounter reveals) untouched.
- **Official Pokédex:** same visual shell, but every research-gated section is bypassed to show complete data regardless of research/catch progress:
  - Grid: full-color sprite for every species, always clickable — no `?`/silhouette states.
  - Abilities: always shows the real name, never "Unknown."
  - Gender ratio: true canonical `genderMalePct` from data, not the observed-count % used in Your Pokédex (see "Gender Ratio Display" below).
  - Evolution Chain visual: fully connected, no "unconfirmed via breeding" placeholders.
  - Evolution Methods panel: pulled directly from `EVO_TREE`, no confirmed/tested/ruled-out gating.
  - Encountered At: all locations from `ENCOUNTERS` data, not gated by `locationEncounterLog` visit history.
  - Species Detail's "Caught individuals" list: hidden entirely — pure species-level reference, decoupled from ownership.
  - Sub-tabs: **Pokédex, Families, Species** — no "All Catches" (ownership-only concept, doesn't apply here).
- **New "Species" sub-tab** (Official Pokédex only): same list mechanics as "All Catches" (see "All Catches View — Sorting, Filtering, Search" below), one row per dexId — forms handled via the existing form-tab toggle after drilling into Detail, not a separate row per form.
  - **Sort:** Dex #, Family #, Total (species base stat total, `entry.bst` — same underlying value as "BST" in All Catches, relabeled here since there's no individual "Stats" to disambiguate from), HP, ATK, DEF, SpATK, SpDEF, SPD (all from the species' base stat columns).
  - **Filter:** All, Type, Move Type — reuses `getAvailableMoveSlots(entry)` (the same helper that picks a wild Pokémon's default move) to match species that can ever use a move of the selected type against their possible move pool. Ownership-only filters (Un/Assigned, Shiny, Perfect IV) don't apply at species level and are dropped.
  - **Search:** same live "contains" match, against species name and Dex #.
  - **Row layout:** `#Dex Name` + type badge(s) (shared `typeBadgeHtml()`) on the header line; details line shows `Total: ###`; no catch-# text (nothing replaces it).
- **Top control row** (species-cap row, repurposed): now holds, left to right:
  - **"◀ Back"** — returns to the Official/Your Pokédex chooser. Separate from the existing subnav "◀ Back," which still handles Detail→Species/Families drill-down within whichever mode is active.
  - **"Shiny" toggle** (Official Pokédex only) — forces every sprite in Official mode to its shiny palette when ON. No effect in Your Pokédex mode, which always reflects real caught/individual shiny status regardless of toggle position.
  - **Per-Species Cap dropdown** (Your Pokédex only, hidden in Official mode — this setting only governs your own roster).
- No SAVE_VERSION impact.

### Only Forms You've Seen (v0.60, Jack)
- **Your Pokédex never shows a form you haven't seen:** not as a form button, not as the picture or card a list opens. Owning only Alolan Raichu opens Alolan Raichu. The Living Dex already worked this way.
- **Seen** = `isFormSeen(dexId, formName)`: in the research log, in `formsDiscovered`, or held. `shownForm(dexId)` is the base form if seen, else the first seen form in the data's order; the Grid, Species Cards, Families, the Day Care picker and Species Detail all use it.
- The Official Pokédex shows every form. Mega, Gmax and other battle forms are buttons at the top of the page there, never in the Evolution Chain (Jack).

### "Hide Fully Researched" Toggle (SETTLED — v0.45.7, NEW)
- New button in the top-controls bar, next to "Avoid Capped" — that bar sits above all three Pokédex tabs already, so one button covers all of them.
- **Active/inactive styling** (no ON/OFF text-swap, unlike its neighbor).
- **Transient, not saved** — resets to off on every reload, same pattern as the existing Shiny-preview toggle. No `SAVE_VERSION` impact.
- Uses the existing `isDexPageComplete()` check — no new completion logic, purely a filter. Touches four views (the third tab renders two different things depending on Official vs. Your Pokédex mode — see "Official Pokédex / Your Pokédex" above):
  - **Pokédex Grid:** hides any species whose page is complete.
  - **Families list:** hides a whole family row only once **every** species in that line is complete — a half-done line stays visible.
  - **All Catches (Your Pokédex mode):** hides individual caught Pokémon belonging to a fully-researched species.
  - **Species tab (Official Pokédex mode):** hides fully-researched species rows — same filter as the Grid, applied to this list instead.
- **Does not touch Species Detail itself** — a fully-researched species stays directly reachable; the toggle only keeps it out of these list/grid views.
- **v0.56.7 — three settings (Jack):** the button cycles **Off → Hide researched → Only researched** (`dexResearchFilter` = `'off'`/`'hide'`/`'only'`; labels "🔬 Researched: All" / "🔬 Hide Researched" / "🔬 Only Researched", accent-coloured when not Off). Still transient. *Only researched* is the exact opposite of *Hide researched* in every view: Grid and Official Species list show only species with nothing left (per species, forms counted as below); Families show only lines where every shown member is complete (whole line); All Catches shows only Pokémon whose own page is complete (per Pokémon — Jack chose to keep All Catches per Pokémon); Living Dex shows only 🔬 cells. Empty Grid in Only mode says "Nothing fully researched yet."
- **v0.49 — regional/alternate forms count.** The Grid and Families checks previously looked at one page per species — the base form only — so a family was hidden once Koffing and Weezing were complete even with Galarian Weezing's page still open (its `?` visible on the family card's chain). Now a Grid cell / Family row stays visible while **any discovered form** (`isFormDiscovered()`) of any shown species still has research left; in Official mode, any form at all. Applies to every alternate form (Alolan, Galarian, Unown letters, etc.).

### Three Views Within "Families"
1. **Family Cards** (Layer 1): Groups Pokémon by evolutionary family (`familyId`). Shows base sprite, family number, known species count, evolution chain with `???` if the final known member hasn't confirmed no-evolution yet
2. **Species Cards** (Layer 2): Lists known species within a family. Shows total-ever caught vs currently-held count. Shows `???` placeholder if last known species hasn't confirmed non-evolution
3. **Species Detail** (Layer 3): Full data page for one species

### Living Dex Toggle (SETTLED — v0.49, NEW)
- **Where:** a "Living Dex" toggle on the Pokédex Grid (Your Pokédex mode). Transient, not saved — same as Hide Fully Researched.
- **One cell per form** — every row in the obtainable set below, so Galarian Weezing and each Unown letter get their own cell, in National Dex order with forms right after their base form.
- **Cell:** sprite, name, and a **badge row under the name** showing what the player holds of that exact form, in this order: 🔬 fully researched (`isDexPageComplete(dexId, formName)`) · 💥 a held perfect-IV copy (`isPerfectIV`) · ✨ a held shiny · 🦄 a held shiny perfect-IV copy. Badges for things not achieved are simply absent. Tapping a cell opens that form's Species Detail (same handler rules as every other entry — `dexSelectedFormName` from the cell).
- **"Held / owned"** = any live individual of that form: boxed, in an aide's party, or at the Day Care.
- **Progress bars at the top, which are also the filter:** Owned · 🔬 · 💥 · ✨ · 🦄, each `X / total (percent)`. Tapping a bar selects it; the selected bar gets a **secondary-color outline** (`var(--accent-light)` border — the theme's secondary accent; no separate "secondary" variable exists). The selected bar decides which cells show full sprites: cells meeting that bar's condition are full color, the rest are dimmed silhouettes; never-seen forms stay `?` (no identity leak, same as the normal Grid). **Default: Owned.** Hide Fully Researched still applies on top.
- **Total = every obtainable form in the current data**, computed at boot (not hardcoded), so it grows when new regions are added: start from every `encounters.js` (dexId, formName); repeatedly add every evolution edge target (`getFormEvolutionEdges`), every `shed` result, and the family root (`getFamilyRootDexId`, base form) of any form that isn't Undiscovered-egg-group-only (`isUndiscoveredOnly`), until nothing new is added. **As of v0.49 data: 252 species / 284 forms** (251 base forms + 28 Unown letters — Unown has no letterless form — + Alolan Raichu, Exeggutor, Marowak + Galarian Weezing, Mr. Mime). *(The pre-build estimate of 285 wrongly let "No eggs" species breed, adding a letterless Unown that doesn't exist; the build uses the game's own `isUndiscoveredOnly()`.)* Cheat-only species (Nincada, Ninjask, Shedinja today — no wild row and nothing evolves into Nincada) aren't counted; if a cheat-only form is held it still shows a cell, but the totals don't include it. All five bars use the same total.
- No `SAVE_VERSION` impact.
- **Shinydex = the Living Dex ✨ bar, finished off.** The Living Dex already counts held shinies with every obtainable form as its own entry, out of the same total as the other four bars. That is the count Jack asked for, so there is no second screen and no second total. v0.57 added two things: with ✨ or 🦄 selected, cells show the **shiny** sprite; and Objectives opens straight to it.

### Pokédex Grid View (SETTLED — v0.22)
- New `renderDexPokedexGrid()`. **3 cells per row**, one slot per unique dexId (form-deduped identically to `getFamilyMembers()` — Mega/Alolan/regional variants collapse to their base slot), ordered by dex # ascending, covering the **full roster** including never-encountered species.
- Each cell shows dex # plus one of three states:
  - **Captured** (`state.dexHistory[dexId]` ever-caught ≥1): real sprite via `getSpriteUrl()`
  - **Seen** (`isSpeciesKnown(dexId)` true, not yet captured): the same real sprite with a `brightness(0)` CSS filter (accurate silhouette shape, no identity leak beyond what's already implied by "seen")
  - **Unknown** (neither): `?` placeholder, no sprite fetch
- Tapping a Captured or Seen cell navigates straight to Species Detail (Layer 3), skipping the Family Card layer. `?` cells are inert — no tap action.
- **v0.23:** Captured/Seen cells display the species name alongside the dex number on one line (`#27 Sandshrew`), instead of number-only. Unknown (`?`) cells unaffected — no name shown, preserving no-spoiler behavior.
- **New field:** `researchLog[dexId].firstCaught` — fires a new finding, **"🎯 Captured: [name]"**, on first successful catch (distinct from "🆕 New Species", which fires on first *sighting* instead of first catch).
- **Implementation Note:** `recordSighting()`/`recordNewSpecies()` must fire at encounter generation (`resolveEncounterStep()` live, `processOfflineTime()` offline) regardless of catch outcome — a flee/loss/missed-ball still counts as "seen." Gating these on catch success alone silently breaks the Seen state for anything only ever encountered, not caught.
- **Findings report dedupe:** findings are tagged with `dexId`. If a species has both a "seen" and "captured" finding pending in the same `showFindingsReport()` batch, only "🎯 Captured" renders.

### All Catches View — Sorting, Filtering, Search (SETTLED — v0.22, extended v0.36, overhauled v0.37)
- `sort-select` gains a `family` option alongside Catch #/Dex #/Level/HP/BST — sorts by `familyId` (via `getPokemonEntry(p.pokedexId).familyId`), with `dexId` as a secondary tiebreaker so same-family members stay grouped and ordered sensibly.
- **Forms in order (v0.56.6, Jack):** Dex # and Family # break ties within a species by form — base form first, then forms alphabetically (Alolan before Galarian; Unown A → Z), with symbol forms after letters in the games' order (Unown `!` then `?`) — `compareFormNames()`. Flipping the sort direction reverses the form order; copies of the same form always keep catch order (stable sort). Was: same-species Pokémon stayed in catch order, so forms were mixed. All Catches only; the Official Species list is unchanged.
- **v0.36:** filter dropdown gains **💥 Perfect IV** (`isPerfectIV(p)`, inclusive of unicorns) and **🦄 Shiny+Perfect** (exact intersection). Sort dropdown gains **Sort: IV Total** (sum of the 6 IVs, descending — matches the existing Level/HP/BST convention). No SAVE_VERSION impact.
- **v0.37 — full sort/filter/search overhaul:**
  - **Sort** (unchanged dropdown, left side): Dex #, Family #, Stats (individual's actual current stat total via `calcBST(individual)` — HP+ATK+DEF+SpATK+SpDEF+SPD at current level/IV/nature), BST (species' static base stat total, `entry.bst` — distinct from Stats), Level, IV Total, Catch #.
  - **Filter (right side) — converted from single-select dropdown to a checkbox popup:** All, Unassigned, Assigned, Shiny, Perfect IV, Type (single-select popup using the existing colored type-rectangle picker), Move Type (single-select popup, same picker — matches if any of the individual's 4 `equippedMoves[]` slots is that type).
    - **Cross-category logic: AND** (e.g. Shiny + Type:Fire → must be both).
    - **Same-category logic: OR** (applies to Assigned/Unassigned specifically, since Type/Move Type are single-select and Shiny/Perfect IV are standalone).
    - **Assigned/Unassigned are mutually exclusive checkboxes** — checking one auto-unchecks the other, rather than a same-category OR exception living in an otherwise-uniform AND engine. Unchecking either restricts nothing (shows both).
    - **All:** stays checked visibly; other checkboxes remain checked underneath but grayed out/inactive while All is active — unchecking All restores their previous state.
  - **Search bar**, new, below the dropdowns: live-filter as you type, case-insensitive "contains" match against species name, nickname, catch #, dex #, and holder name.
  - **Type badge on each entry:** shows both of the individual's type(s) — using their actual **form's** type, not base species — as colored rounded-rectangle badges (same component as Species Detail), positioned after the name and before the catch #.
  - Shared `typeBadgeHtml()` helper extracted to global scope (previously duplicated as a locally-scoped arrow function inside `renderDexDetail()`/`showPokemonDetail()`) so it can be reused across this list, the Species tab (see "Official Pokédex / Your Pokédex" below), and the new Type/Move Type popups.
  - No SAVE_VERSION impact — sort/filter/search state is transient UI state, same as before. *(v0.52: sort, direction and filters are now saved — see below; search stays transient.)*
- **Bidirectional sorting (v0.43):** a ▲/▼ toggle button sits next to the sort dropdown, backed by `DEX_SORT_DEFAULT_DIR` (per-field defaults: `id`/`dexid`/`family` ascending, everything else descending) plus transient `dexCatchesSortDir`/`dexSpeciesSortDir` state. Selecting a *different* field resets to that field's own default direction; the toggle flips the *current* field's direction. Both `renderDexViewAll()` and `renderDexOfficialSpeciesList()` comparators are rewritten to a canonical ascending expression per field, wrapped `dir==='asc'?cmp:-cmp`.
- **Friendship display (v0.44):** each catch's detail line shows `· Friendship:X` (`p.friendship||0`), matching the format `renderDexDetail()` already shows on the species-detail individuals list, appended after the BST readout.
- **Sort: Friendship (v0.56.8, Jack):** new sort option, highest first by default (`DEX_SORT_DEFAULT_DIR.friendship='desc'`); ▲/▼ flips it. Ties go in Pokédex order, then form (`compareFormNames()`), then catch order, whichever way the sort points. The number is already on every row (Friendship display above). Saved in `dexListPrefs` like the other sorts.
- **"Has Nickname" filter (v0.44):** new boolean checkbox in `renderDexFilterPopupContent()`'s filter popup, positioned after Perfect IV, before the Type/Move Type pickers — `matchesCatchesFilters()` gains `if(f.hasNickname&&!p.nickname) return false;`. A simple boolean, not a mutually-exclusive has/doesn't-have pair like Assigned/Unassigned. `dexCatchesFilters` is transient UI state, not persisted — no schema impact.
- **"Hide Lv 100" filter (v0.52):** new checkbox **💯 Hide Lv 100** in the same popup, right after Has Nickname. Same rules as every other checkbox: it only takes effect once "All" is unchecked, and it ANDs with the rest. `matchesCatchesFilters()` gains `if(f.hideLv100&&p.level>=100) return false;`. `dexCatchesFilters` gains `hideLv100:false`.
- **Sort, direction and filters are remembered (v0.52, supersedes "transient" above):** both lists' sort field, sort direction and filter set (All Catches: every checkbox plus Type/Move Type; Species tab: All plus Type/Move Type) are saved in the save file as `dexListPrefs` `{catchesSort, catchesSortDir, catchesFilters, speciesSort, speciesSortDir, speciesFilters}` — so they come back after a reload and follow cloud saves/export. The search box is still transient (clears on reload). On load, `applyDexListPrefs()` keeps only known filter keys (new keys such as `hideLv100` default when absent), accepts a sort field only if it's in `DEX_SORT_DEFAULT_DIR`, and a direction only if it's `asc`/`desc` — anything else falls back to today's defaults, so an old save behaves exactly as before. Every control that changes these calls `requestSave()`. No SAVE_VERSION impact beyond v0.52's own bump (the field is additive and degrades gracefully).

### Family Grouping — `getFamilyMembers()` (SETTLED — v0.18 fix)
- Returns one entry per unique `dexId` within a family, preferring the `formName: null` row where one exists, but **including dexIds whose only database rows have a non-null `formName`** (gender-locked base species like Nidoran♂/♀, which have no null-form sibling)
- True alternate-form variants (Mega, Alolan, regional forms) that share a `dexId` with an existing null-form row still collapse to a single representative entry — they are not multiplied
- Generated by `converter.html` — this fix must land in both the generator and the current `pokedex.js` output, or it is lost on the next Excel→JS regeneration
- **Nidoran naming (v0.22):** the two Nidoran rows are named `Nidoran♀` (dexId 29) / `Nidoran♂` (dexId 32) in the Excel sheet, not `Nidoran` twice — disambiguates every name-string display site (family card, species card, species detail, logs, findings) and the legacy name-keyed fallback lookup in `makePokemon()`. Data-only change, no code required.

### Species Detail Page
- Header: sprite (91×91), name, type badges, all observed stats
- Height/weight shown in feet/lbs (converted from metric)
- Ability observation tracker — see "Persistent Ability-Observation Display" below (v0.36 rebuild)
- Gender observation tracker — see "Persistent Gender-Observation Tracking" below (v0.36, NEW)
- Evolution research section (see below)
- **Encounter % text (v0.55, Jack):** 1% and up shows whole numbers; under 1% rounds to the nearest first non-zero digit with a leading zero (0.75% → 0.8%, 1 in 800 → 0.1%, 1 in 5,000 → 0.02%), so nothing that can be encountered shows 0% (`formatEncounterPct()`).
- **Encountered At (v0.22):** lists every location where `state.locationEncounterLog[locId][dexId].seen ≥ 1` for the viewed species. Per the Dex philosophy above, unvisited-with-this-species locations don't appear at all — not even as `???`. For each qualifying location, shows the actual table percentage(s) and method(s) — reusing the same normalization the Map Detail Panel already uses for `encounters.js` rows, so numbers always match between the two screens. Multiple methods/rod-tiers at the same location each get their own line. Positioned below the ability/gender-ratio stats, above the individual-catches list.
- **Encountered At is collapsible (v0.56.3, Jack):** a `📍 Encountered At ▼` button styled like the Evolution Methods button, **closed by default**, in both Your and Official Pokédex. Open/closed is kept in JS per species+form (`expandedEncKeys`, separate from the Evolution Methods set) so the per-tick redraw doesn't close it — see the Implementation Note under "Three-Bucket UI on Species Cards". Session only, not saved.
- **Encountered At method names (v0.56.4):** Grass, Cave, Surf, Rock Smash, Old Rod, Good Rod, Super Rod (`ENC_METHOD_NAMES` / `encMethodName()`), e.g. `Dark Cave - West — Cave 1% · Rock Smash 20%`. Was the raw keys (`cave`, `rock-smash`, `fish-old`).
- List of all individual catches: "X held / Y total ever"

### Dex Tab Lifetime Stats (SETTLED — v0.20)
- Header row: `Catches | Encounters | Species | Dex Pages Completed` — replaces the prior `Catches | Families` row (Families stat removed entirely)
- **Catches:** `state.totalCatches` (unchanged)
- **Encounters:** `state.totalSightings` — total wild encounters ever, online + offline. **v0.52 fix:** counted exactly once per wild encounter, at the moment it appears — live in `processAideTick()`, offline in `processAideOfflineTime()` right where the encounter is logged as seen. Before v0.52, live catches added a second count (in `catchPokemon()` and the live shiny auto-catch) and offline only counted encounters that ended in a catch. Existing totals are left as they are; only counting from v0.52 on is corrected.
- **Species:** count of keys in `state.dexHistory` — unique dexIds ever discovered (caught or evolved into)
- **v0.49.1:** now counts **every seen page** — one per (species, form) in `researchLog`, so each regional form and Unown letter is its own page — and displays `completed / seen`. The "both are true" conditions below apply per page.
- **Dex Pages Completed:** count of species where BOTH are true:
  - Evolution research complete: every entry of `EVOLUTION_METHODS` is present in `testedMethods` (content check since v0.33 — see "Research State per Species"; read live — see "Evolution Method Enum" above). `isFullyTested()` already reads this live and is the canonical check — `isDexPageComplete()` reuses the same pattern rather than a separate hardcoded threshold. **v0.47:** this now also implies every evolution branch on that form is confirmed — see "Same-Method Multi-Branch Completeness."
  - All ability slots observed: every non-null ability the species has (`ability1`, `ability2`, `hiddenAbility`) has been seen at least once, per `researchLog[dexId].abilitiesObserved`
- **New field:** `researchLog[dexId].abilitiesObserved` — tracks which ability slots (`ability1`/`ability2`/`hiddenAbility`) have been observed at least once for that species. Written whenever a Pokémon is caught or evolves into that species, checking its `p.ability` value against the species' ability slots. Survives releases and cap overflow — never decremented.
- **Save migration:** backfills `abilitiesObserved` by scanning all current `state.dex` individuals' `ability` field against their species at load time (best-effort — cannot recover abilities from Pokémon already released before v0.20)

### Persistent Ability-Observation Display (SETTLED — v0.36 fix)
- The "Observed Abilities" section on Species Detail was built from **currently-held individuals only** — releasing or evolving away the one individual with a given ability slot silently removed it from this display, even though `researchLog[dexId].abilitiesObserved` (used elsewhere to gate dex completeness) correctly remembers it forever.
- Fixed: rebuilt to list every ability slot the species has (Ability 1, Ability 2 if present, Hidden Ability if present), each showing the real name if `abilitiesObserved` has it flagged, or **"Unknown"** (dimmed) if not — directly mirroring what `isDexPageComplete()` actually requires, which was previously invisible to the player (methods could show 100% tested while the page still wasn't "complete," with no explanation why). No SAVE_VERSION impact — reads existing data.

### Ability Slot Tracking — Fixes Ability Loss/Mismatch on Evolution (SETTLED — v0.38 fix, NEW)
- **Bug:** an individual's `.ability` was only ever rolled once, at creation (`assignAbility()`, the sole call site). Evolution (`applySpeciesSwap()`, shared by every evolution path) never touched it — the pre-evolution species' ability name carried over unchanged after evolving. Since evolution stages almost always have disjoint ability pools, `recordAbilityObserved()` would then compare a stale, non-matching name against the *new* species' ability list and silently fail every time — meaning any species typically obtained by evolving (not caught wild) could show "Unknown" for every ability slot forever, regardless of how many times it was evolved into. Not just cosmetic: the individual's actual stored `.ability` was a name that didn't exist anywhere on its current species at all.
- **Fix — ability slot, not ability name, is the persistent identity** (matches how the real games handle it: an individual is tied to a fixed slot — Ability 1, 2, or Hidden — set once at origin; evolution keeps the same slot, only the resulting name changes). New field `p.abilitySlot` (`'ability1'|'ability2'|'hidden'`), set by `assignAbility()` alongside the name at creation. `applySpeciesSwap()` now recomputes `p.ability` from the individual's existing `abilitySlot` against the **new** species entry on every evolution (falling back to `ability1` if the new species doesn't populate that slot). `recordAbilityObserved()` now always matches correctly post-evolution as a result.
- **One-time migration:** for every existing individual, `abilitySlot` is backfilled by matching current `p.ability` against the current species' three ability fields; where no match is found (the bug's existing mismatched cases), a fresh ability+slot is rolled via `assignAbility()` against the individual's *current* species. `recordAbilityObserved()` is then re-run across the full dex so previously-blocked `abilitiesObserved` flags backfill retroactively too.
- Part of the SAVE_VERSION 24 → 25 bump (see Versioning).

### Gender Ratio Display (SETTLED — v0.36, revised v0.37)
- **v0.36:** same problem existed for the Gender line as the ability fix above, except there was no persistent flag at all to begin with. New `recordGenderObserved(dexId, gender)`, mirroring `recordAbilityObserved()`, added at all 7 of its existing call sites (4 catch paths, evolution's `applySpeciesSwap`, Day Care hatch, load-time backfill sweep). New persisted field `researchLog[dexId].gendersObserved = {M: bool, F: bool}`, displayed as "Seen"/"Unknown."
- **v0.37 — replaced with running counts and a percentage display.** `gendersObserved` changes shape to `{M: count, F: count}`; `recordGenderObserved()` increments instead of setting a flag. Once at least one individual of either gender has been recorded, Species Detail shows `Male: X% · Female: Y%`, computed as `Male% = round(M/(M+F)*100)`, `Female% = 100 - Male%` (always sums to 100, no decimals). If one gender has 0 recorded and the other has ≥1, the 0-count gender shows `0%` immediately, not "Unknown."
- Stays combined across all forms per dexId (unchanged convention, matches the Abilities section), only for genders the species can actually have (per `genderMalePct`); fully genderless species show nothing.
- Species with `genderMalePct: null` on every form (genderless species — Ditto, legendaries, several golems) continue to skip this section entirely — pre-existing, correct exclusion, unaffected by this change.
- Part of the SAVE_VERSION 23 → 24 bump (see Versioning). Migration: booleans convert to counts, best-effort backfill from currently-held individuals only (same limitation as the original v0.36 backfill — historical released/evolved-away individuals aren't recoverable).

### Evolution Doesn't Log New Species as Captured (SETTLED — v0.36 fix)
- `applySpeciesSwap()` called `recordNewSpecies()` on evolution but never `recordCapture()`, despite `dexHistory` incrementing correctly — the "🎯 Captured" finding never fired on evolution, only "🆕 New Species." Fixed: added the missing `recordCapture(newEntry.dexId, p.species)` call. No SAVE_VERSION impact.

### Species Card — Party Sprite Size (SETTLED — v0.19)
- The `party-sprite` class image (the sprite displayed next to each Pokémon's name, level, HP, and XP bar in the party list) is **112×112px**
- This is **not** the 6-sprite row displayed inline next to Carl Oak's name in the aide header — those (`aide-sprite-mini`) are 42×42px since v0.59 (28 before)

### Dex History Tracking — `state.dexHistory` (SETTLED)
- `state.dexHistory` is a flat map `{[dexId]: count}` tracking **all-time catches per species**
- Incremented on every catch, including overflow catches that are immediately released per the per-species cap
- Incremented on every evolution for the **evolved-into** species — the pre-evolution count is preserved, not decremented
- Family cards and species cards count from `dexHistory` so intermediate evolutions appear even with no live specimen
- On load from a pre-v11 save, `dexHistory` is backfilled from live `state.dex` entries
- `dexHistory` is saved and loaded as part of `state` — required field from SAVE_VERSION 11 onward

### Evolution System (SETTLED)

#### `checkEvolution()` — standalone function, never inline
- Two code paths inside `checkEvolution()`:
  1. **SPECIES lookup** (`getPokemonEntry(p.pokedexId)`): handles simple linear (single-target) evolutions from `pokedex.js`. Active for species with exactly one possible evolution. **Must use `p.pokedexId` (dexId), never `p.species` name string** — some names (Nidoran♂/♀) map to multiple distinct rows.
  2. **EVO_TREE lookup** (`getEvolutions(p.pokedexId)`): handles branching (multi-target) evolutions from `evotree.js`. Was a no-op for Gen 1; now active as of v0.20 for branching species (Eevee, etc.) — see "Branching Evolutions" below.
- **Do not remove the SPECIES lookup path** — most species still resolve through it
- **`evolveBlocked` early-out (v0.20):** if `p.evolveBlocked` is true, skip evolution entirely regardless of path — Pokémon still levels up/gains EXP, it just doesn't transform
- After a successful evolution via the SPECIES (single-target) path, `checkEvolution()` must:
  1. Call `recordEvolution(prevDexId, newEntry.dexId, 'level', p.level)`
  2. Call `recordNewSpecies(newEntry.dexId, p.species)`
  3. Increment `state.dexHistory[newEntry.dexId]`

#### `giveExp()` — required call order after level-up
```
pokemon.level++;
// recalc HP...
addLog(...level up...);
checkEvolution(pokemon);  // must come before saveGame
saveGame();
```
After the while loop: `if(levelled) renderDex();`

### Evolution Research (SETTLED)
- You don't know if or how a Pokémon evolves until you **observe it happening** (level-up) or the Professor **tests it** (item-based)
- Evolution chain shows `???` at the end until the final species confirms it doesn't evolve
- **v0.47:** a node that already shows one evolution keeps a `? → ???` hint while the data still has another branch from it that hasn't been found. See "Evolution Chain Visual."

### Evolution Display Text (SETTLED — v0.18)
- `getEvolutionDisplayText(dexId)` reads from `state.researchLog[dexId]` to determine *whether* to show evolution data — that gating is unchanged
- When evolution is confirmed, the displayed level comes from the **database** (`getPokemonEntry(dexId).evolveLevel`, i.e. the pre-evolution species' own `evolveLevel` field) — not the observed level the player happened to witness it at, with fallback to `highestLevelObserved` if database field is null
- ~~Format: `"Evolves into: #N Name (level LvX)"` where X = the database `evolveLevel`~~ — superseded v0.56.3:
- **Format (v0.56.3, Jack):** each confirmed branch reads `Name · <label>`, where the label is the same `evoMethodLabel()` text as that edge's Evolution Chain arrow, taken from the exact edge (flat or EVO_TREE) — e.g. `Evolves into: Ivysaur · Lv 16`, `Evolves into: Vaporeon · Water Stone, Jolteon · Thunder Stone`, `Evolves into: Dudunsparce · Normal Physical Move (Max)`. A target form keeps its tag: `Raichu (Alolan) · Thunder Stone`. Replaces `(level LvX)` (the word doubled, and EVO_TREE level branches such as Tyrogue's read the flat row's level or the highest level seen) and raw method keys like `(use-move)`.
- When not yet confirmed: `"Evolves into: ??? (unconfirmed)"`
- When non-evolution is confirmed: `"Does not evolve"` — **v0.56.3:** only when every method is tested **and** no branch is confirmed. Confirmed branches are always shown first; before v0.56.3 a page with every method tested said "Does not evolve" even with its evolution confirmed (`isNonEvolutionConfirmed()` means "every method tested", nothing more).

### Evolution Research System (SETTLED intent — v0.19 implementation pending)

#### Evolution Method Enum (SETTLED — v0.33: derived live, never hardcoded)
- `EVOLUTION_METHODS` is computed live at load time (after `items.js` loads, before it's ever referenced): the 7 non-item methods (`level`, `friendship`, `friendship-day`, `friendship-night`, `use-move`, `in-party`, `shed` — `shed` added v0.42 for Shedinja) plus the name of every item in `ITEMS_DATA` where `effect==='evolve-stone'` or `effect==='evolve-trade'`. Current total: **51**.
- **Implementation Note:** never hand-maintain this (or any similarly derived) enum as a static array kept "in sync" with `items.js` by hand — it will drift the moment an item is added with a matching `effect` and the array isn't also updated, and any completeness check built on `.length` (e.g. `nonEvolutionConfirmed`, above) will silently miscount as a result. Always derive live from the actual data.
- All UI/logic referencing the total reads `EVOLUTION_METHODS.length` live, unchanged principle from prior versions — only the array's construction differs.

#### Professor Auto-Test Loop
- Evolution stones and items live in the **Professor's inventory** (`state.professorBag`)
- `level`, `friendship`, `friendship-day`, and `friendship-night` evolutions are confirmed automatically when observed in the field — they do not require a separate Professor action
- **v0.24 — `use-move` and `in-party` added to the same auto-confirm treatment as level/friendship:** both are checked on level-up (not via the Professor's item-test loop) and confirmed automatically when observed — see "Move-Based Evolution" and "Party-Based Evolution" below for the condition checks themselves.
- **v0.20:** `professorAutoTestEvolutions()` is extended to also test EVO_TREE `use-item` branches (branching species only), matching directly by itemId. Confirmed branches are appended to `confirmedBranches`, not overwritten.
- **v0.45.4 — iterates per (dexId, formName), not per dexId:** the loop's outer key is now every `state.formsDiscovered` entry (i.e. every form the player has actually encountered), not every `state.dexHistory` key. For each, the branch list to test comes from `getFormEvolutions(dexId, formName)` (new — filters `getEvolutions(dexId)` down to branches whose `fromFormName` matches this exact form) instead of every branch the dexId has across all its forms. See "Research Log — Per-Form Identity" below for why this replaced the old dexId-wide branch list.

##### Trigger — Per-Tick Passive Check (SETTLED — v0.33)
- `professorAutoTestEvolutions()` runs unconditionally at the very top of `gameTick()`, on every 1-second base tick, before any of that function's early `return`s — regardless of how or where a Pokémon was created. Cheap in steady-state: already-tested species×item pairs are skipped via `testedMethods.includes()`.
- **Implementation Note:** this must be a single centralized per-tick check, not an explicit call at each Pokémon-creation site — a species' first individual can arrive via wild catch, shiny auto-catch (live or offline), offline regular battle-catch, or Day Care hatching, and any creation path that instead relies on someone remembering to call the trigger explicitly will eventually miss one.

##### Party-Priority Reservation (SETTLED — v0.44)
On purchase of an evolve-stone/evolve-trade item, `buyItem()` scans all aides' parties (not just the shopping aide's) via an extended `getPartyEligibleForItem()` for eligible individuals — confirmed or unconfirmed branches both count, same exclusions as today (`evolveBlocked`, nickname-lock narrowing). 0 eligible → unchanged, `professorAutoTestEvolutions()` proceeds normally next tick. Exactly 1 → evolves it immediately and synchronously (same pipeline `confirmBatchEvolve()` uses), no modal, 1 unit consumed. 2+ → shows the existing checkbox modal and adds the full purchased quantity to a transient (non-saved) `itemReservations[itemId]` map; `professorAutoTestEvolutions()`'s box-eligibility check treats available stock as `(professorBag[itemId]||0) - (itemReservations[itemId]||0)`. The reservation releases when the modal resolves via either Skip or Evolve Selected. Replacing an already-open modal with a new one (a second evolve-item purchase before the first resolves) releases the old modal's reservation first, keyed off its own itemId, to prevent a permanently stuck reservation.

##### Confirmation Requires a Live Candidate — Test and Apply Are One Event (SETTLED — v0.33 revision)
- **Design correction (v0.33):** a species×item combination splits into two structurally different kinds of "knowing," previously conflated:
  - **Ruling an item out** (no matching `EVO_TREE`/single-target branch exists for that species at all) is a **data fact** — no live subject needed, checkable from the reference data alone. Marked tested/ruled-out immediately, unchanged from prior versions.
  - **Confirming an item works** is an **experimental claim** — it requires an actual live trial on a real, eligible individual. Prior versions (v0.21 through v0.32) confirmed a branch into `confirmedBranches` the moment a matching item+species pair was found, *independent* of whether an eligible individual existed to receive it — so owning e.g. a Water Stone alongside a single Eevee that had already evolved via Fire Stone would still confirm "Eevee → Vaporeon (Water Stone)" as known Professor research, despite that evolution never having actually happened. This let players see the full branching evolution map for a species (Eevee, Raichu, etc.) from partial ownership, contradicting the stated design intent under "Evolution Research" above ("You don't know if or how a Pokémon evolves until you observe it happening").
- **Fix (v0.33):** for a matching item+species pair, `testedMethods`/`confirmedBranches` are **not** written unless an eligible candidate (`!holder && !evolveBlocked`, same eligibility rule as before) actually exists at test time. If found: that candidate evolves immediately, the item is consumed, and that single event is both the test and the confirmation — they can no longer happen independently. If no candidate exists: the method stays genuinely untested for that species — not confirmed, not ruled out — and is retried automatically on the next tick (see Per-Tick Passive Check above) with zero additional plumbing, so a later-caught eligible individual picks it up automatically.
- With multiple eligible items and/or multiple candidates present simultaneously, evolutions still happen one at a time in loop order — each consumed candidate stops matching for the next item's check within the same pass, exactly as before this fix (this part of the mechanism, and the "highest-level individual wins ties" rule, is unchanged).
- The manual per-Pokémon evolve button (see Manual Evolution Trigger below) is unaffected — it still exists for additional individuals of an already-confirmed species, or a different branch of a branching species.
- **Migration (v0.33, folded into the SAVE_VERSION 21 bump):** existing saves cannot retroactively distinguish a legitimately-earned confirmation from a phantom one under the old rule — the old data doesn't track which. For every species' research log, any `testedMethods`/`confirmedBranches` entry for an item that **has** a real matching branch is wiped; entries for items correctly ruled out (no matching branch) are left untouched, since those were never phantom. Non-item methods (`level`, `friendship`, `friendship-day`, `friendship-night`, `use-move`, `in-party`) are untouched — those were already gated on real individual state via other mechanisms and were never phantom. This is a real, visible loss of dex research completion for existing saves — most of it self-heals quickly post-update since the per-tick check immediately re-evaluates every species against whatever is already sitting in the bag.
- **v0.21 — shared apply-logic (unchanged by v0.33):** the species-swap block (species/dexId swap, `maxHP` recalc, `SPECIES` registration, `recordNewSpecies`, `recordAbilityObserved`, `dexHistory` increment) is extracted into one helper, `applySpeciesSwap(p, newEntry)`. All call sites — `checkEvolution()`'s three branches, `applyItemEvolution()`, and the auto-apply path above — call this helper instead of duplicating the block. Do not re-duplicate this logic in future changes. **v0.33 addition:** also writes `p.formName` from the target entry — see "Same-DexId Branching Form Evolutions" below.
- **Fix (v0.26) — unified item matching:** Path 1's matching is a single check, independent of the item's `effect` field: `entry.evolveMethod==='use-item' && entry.evolveItem===itemName`. This covers stones and Link Cable-style items identically — `effect: evolve-stone` vs `effect: evolve-trade` has no functional difference anywhere in the codebase as a result.
- **Implementation Note:** never key evolution-item matching on the item's `effect` field alone (`evolve-stone`/`evolve-trade`) — match on `evolveMethod==='use-item'` + `evolveItem` name. Once the data standardizes on a single `evolveMethod` value for all item-based evolutions, an `effect`-keyed check silently stops matching anything for whichever `effect` it doesn't cover.
- **Data audit (v0.26, ongoing — not a code fix):** a full pass of every unique `evolveMethod`/`evolveLevel`/`evolveItem` triple against the matching code turned up 18 evolution items referenced in the Pokédex sheet with no corresponding row in the Items sheet at all — resolved and verified v0.28, see Resolved Bug Index.

##### Migration-Wipe Gating (SETTLED — v0.35)
- The v0.33 migration that wipes `testedMethods`/`confirmedBranches` for use-item evolutions (see above) is gated behind `data.version<21` — it runs exactly once, only for saves genuinely predating v0.33's confirmation-semantics change.
- **Implementation Note:** any one-time data migration must be gated on the save's version, never run unconditionally in `loadGame()` on every load. **One exception (v0.59):** a step that only *adds* discovered places next to visited ones runs on every load (Discovery); it removes and resets nothing. An ungated migration silently re-fires on every single load — including already-current saves — which for this one meant confirmed research kept getting wiped and immediately re-earned (evolving a fresh individual) every session, compounding indefinitely with zero manual action.

#### Research Log — Per-Form Identity (SETTLED — v0.45.4, NEW)
- **A form is a different species for research purposes.** Completing base Growlithe's research page (evolution methods, abilities, gender ratio, breeding-tested) has no bearing on Hisuian Growlithe's — catching one for the first time starts its own page from scratch, exactly like catching any other new species would. This applies to every research field, not just evolution: `confirmedBranches`, `testedMethods`, `evolutionConfirmed`, `abilitiesObserved`, `gendersObserved`, `breedingTested`, `highestLevelObserved`, `firstSeen`, `firstCaught`, `knownSince`. `pokedex.js` already gives every form its own row with its own abilities/stats/gender ratio — this makes the research system agree with that, instead of quietly aggregating multiple forms' research into one shared record.
- **Does not change species/family identity elsewhere.** `getFamilyMembers()`, the Family/Species dex counts, `dexHistory`, and the Evolution Chain Visual's discovery gating are untouched — those already treat forms as distinct where it matters (each form is its own line/node) and continue to do so. This section is scoped to the research record only.
- **Root cause this replaces:** before this change, `state.researchLog[dexId]` was one shared record across every form of that dexId, but `getEvolutions(dexId)` (and every consumer of it) returned branches from *every* form indiscriminately, with no way to tell "the branches this specific form can actually confirm" from "every branch anything with this dexId has, anywhere." Two symptoms of this, both reported live:
  - **Growlithe showed Fire Stone as both ✓ Confirmed and ? Unknown simultaneously.** Growlithe has two Fire Stone branches sharing one dexId — base (`fromFormName:null`) and Hisuian (`fromFormName:'Hisuian'`). `professorAutoTestEvolutions()` only marked an item "fully tested" once *every* branch sharing that item resolved; the base branch confirmed fine, but the Hisuian branch could never resolve without an owned Hisuian Growlithe, so `testedMethods` never got 'Fire Stone' even after `confirmedBranches` already had it — and the two lists are built independently in `buildEvoMethodsHtml()`, so the same item rendered in both buckets at once.
  - **Vulpix's Ice Stone stayed at `?` forever**, with every other item correctly ruled out. Ice Stone's only branch requires `fromFormName:'Alolan'`; a player who only owns regular Vulpix can never produce a matching candidate, so the branch (and the item) could never resolve to either Confirmed or Ruled Out — a permanently unresolvable state with nothing distinguishing it from "haven't gotten to this yet."
- **Why per-form identity fixes both, structurally, not by patching either symptom:** once a research record belongs to one specific form, its branch list (`getFormEvolutions(dexId, formName)`) only ever contains branches whose `fromFormName` matches that exact form. Base Growlithe's own page never sees the Hisuian branch at all — it reaches "fully tested" the moment its own single Fire Stone branch resolves, regardless of whether Hisuian is ever owned (Hisuian isn't obtainable outside cheats — its own page simply doesn't exist until someone spawns one). Base Vulpix's own page never sees the Ice Stone branch either — with zero branches for that item on its own form, Ice Stone is ruled out immediately, cleanly, the same as every other inapplicable stone, instead of hanging at `?`. Alolan Vulpix and Hisuian Growlithe each get their own separate page (once owned) where their own item confirms normally.
- **Key format:** `getResearchKey(dexId, formName)` → `` `${dexId}|${formName||''}` `` — same convention as `state.formsDiscovered`'s key (see SAVE_VERSION 30→31). `getResearch(dexId, formName=null)` reads/creates through this key; every function that previously took a bare `dexId` (`recordSighting`, `checkMethodRuleOut`, `recordAbilityObserved`, `recordGenderObserved`, `recordNewSpecies`, `recordCapture`, `isSpeciesKnown`, `isDexPageComplete`, `speciesHasEvolveMethod`, `recordEvolution`) gains a trailing `formName=null` parameter, threaded from the individual Pokémon's own `p.formName` at every call site — `formName=null` is not a placeholder default that happens to work, it's the correct value for the large majority of species that only ever have one form.
- **Dex-complete IV bonus (`rollIVs()`) and `isDexPageComplete()`/`isSpeciesKnown()` are threaded the same way** — a newly-created individual's IV-roll advantage now checks its own form's completion, not a combined figure that could be satisfied partly by a form it isn't. `rollIVs(dexId, formName=null)`, called from `makePokemon()` with the already-resolved `entry.formName`.
- **Migration:** see SAVE_VERSION 31→32. Old aggregate research becomes the base form's record; any other form already owned starts fresh and self-heals on its own next natural trigger — no dedicated backfill code needed for that, since the same per-individual sweeps that already run on every load (ability/gender observation, method rule-out) simply create that form's record the first time they touch an individual of that form.
- **Data-side note (not a code fix):** this only works when a branch's `evolveItem` actually matches the item's real `itemId` slug, not its display name — `professorAutoTestEvolutions()`'s Path 2 always matched by slug, never by name. An audit of every `use-item` row in `evotree.js` against `items.js` found 3 rows using the item's display name instead (Vulpix and Growlithe's base rows: `"Fire Stone"` instead of `"fire-stone"`; Graveler's base row: `"Link Cable"` instead of `"link-cable"`) — corrected in the spreadsheet and `evotree.js` directly, no code involved. Without this fix, base Growlithe's own Fire Stone branch would still never match regardless of per-form scoping — see Resolved Bug Index.

#### Wild Encounter Form Resolution (SETTLED — v0.45.5, NEW)
- `ENCOUNTERS` rows gain an optional `formName` field (Excel column, flows through `convertEncounters()` unchanged — it's a fully generic pass-through; blank cells become `null` via the existing `val()` helper, same convention as every other form-aware field). Every pre-v0.45.5 encounter row has no value and resolves as `null` (base form), identical to today's behavior.
- `rollFromTable()` resolves the rolled entry via `getPokemonEntry(e.dexId, e.formName)` instead of base-only, and returns `formName` on the encounter object it produces.
- `makeWildBattler()` uses the same form-aware resolution, so a wild opponent's stats/catch rate/moves in the trainer-battle-shaped wild fight loop match its actual form, not always base.
- The 4 `makePokemon(enc.species, ...)` call sites — shiny auto-catch and `catchPokemon()` (live), and their 2 offline equivalents — pass `enc.formName` through.
- The 4 `getPokemonEntry(enc.pokedexId)` EXP-yield lookup sites gain the same form parameter.
- `recordSighting()` / `recordNewSpecies()` (live + offline encounter generation) pass the encounter's form through, so first-seen/first-caught research state lands on the correct form's record — no change to either function's own logic, since both already take `formName` as of v0.45.4's Per-Form Identity work above.
- **`state.locationEncounterLog` and the Species Detail "seen at X%" location-odds math are re-keyed from `dexId` alone to `dexId+'|'+(formName||'')`**, matching the `researchLog`/`formsDiscovered` key convention. Prior to this, both assumed one dexId = one form per location; a form-restricted encounter row would otherwise lump every form's sightings into a single dexId count. No location currently has more than one form-restricted species sharing it, but the fix is general, not chamber-specific.
- **First real case:** Tanoby Ruins' 7 chambers (Monean, Liptoo, Weepeth, Dilford, Scufib, Rixy, Viapois), each with 2–5 Unown letters as its only encounters, 28 rows total, no chamber's letters overlapping another's.
- No converter change.
- **`state.locationEncounterLog` re-keying IS a save-schema change** (correction — an earlier pass through this section said no SAVE_VERSION impact; wrong, since this field is persisted by `saveGame()` and already carries its own v11→v12 migration). Part of the SAVE_VERSION 32→33 bump: new `migrateLocationEncounterLogKeys()`, same pattern as v0.45.4's `migrateResearchLogKeys()` — every existing `{[dexId]: {seen,caught}}` entry is renamed to the base-form key `dexId+'|'` on load, no data loss. Must run before the existing v11→v12 shape migration reads the same object (same ordering constraint `migrateResearchLogKeys()` has relative to its own downstream consumers).

#### Research State per Species (`state.researchLog[dexId+'|'+(formName||'')]`, v0.45.4 — see Per-Form Identity above)
Each **form** tracks:
- `testedMethods[]` — all methods attempted (confirmed and ruled out)
- `evolutionConfirmed` — boolean
- `confirmedBranches[]` — **(v0.20, replaces singular `confirmedMethod`/`confirmedIntoId`; v0.33 revision adds `toFormName`)** array of `{method, intoId, toFormName}` — supports species with more than one simultaneously-confirmed evolution (e.g. Eevee can have Water Stone→Vaporeon, Thunder Stone→Jolteon, and Fire Stone→Flareon all confirmed at once). Single-evolution species simply end up with a one-item list. Migration converts any pre-v13 `confirmedMethod`/`confirmedIntoId` pair into a one-item `confirmedBranches` list. **`toFormName` (v0.33, `null` for base-form branches):** see "Same-DexId Branching Form Evolutions" below for why this field exists and what it fixes.
- `abilitiesObserved` — **(v0.20)** which ability slots (`ability1`/`ability2`/`hiddenAbility`) have been observed at least once, see Dex Tab Lifetime Stats
- `nonEvolutionConfirmed` — **(v0.23 correction, v0.33 hardened)** no longer a persisted write-once flag. Never write `true` to this field. Computed live everywhere it's read. **v0.33:** the check changes from a length comparison (`r.testedMethods.length >= EVOLUTION_METHODS.length`) to a content check — every entry in `EVOLUTION_METHODS` must be individually present in `testedMethods` (`EVOLUTION_METHODS.every(m => r.testedMethods.includes(m))`). The length-only version was the mechanism behind the "38/36 Methods Tested" bug — a species could reach or exceed the target *count* via untracked/stray entries without every real method having actually been attempted. The content check is immune to that regardless of source, not just the specific cause fixed in the Evolution Method Enum section above. *(Pre-v0.23 behavior was dead code — the flag was initialized `false` and never actually set `true` anywhere in v0.22.)*
- `highestLevelObserved` — for research purposes
- `knownSince` — timestamp

#### Three-Bucket UI on Species Cards
Each species card shows a button: **"X/N Evolution Methods Tested"** where X = confirmed + ruled-out (methods actually attempted), N = `EVOLUTION_METHODS.length` (read live, never hardcoded — see Evolution Method Enum above).

- **v0.45.4 — per-form, not per-dexId:** `buildEvoMethodsHtml(dexId, formName=null)` reads the specific form's own research record. Two forms of the same dexId (e.g. base and Hisuian Growlithe) show independent X/N counts and independent ✓/?/Ruled Out buckets — see "Research Log — Per-Form Identity" above. Official Pokédex mode (spoiler-free reference, not gated by research) switches from listing every form's branches combined to only the currently-selected form's own (`dexSelectedFormName`), matching how the rest of that page already treats forms separately.
- **v0.47:** a method confirmed on one branch but not yet resolved on all of them shows as `✓ +?` — see "Same-Method Multi-Branch Completeness."
- **Residual edge case, display-layer guarded in v0.45.4:** `confirmedBranches` and `testedMethods` are still two independently-maintained lists, so a species with *two branches for the same item on the same form* could in principle have an item confirm on one branch while `professorAutoTestEvolutions()`'s "every branch must resolve" rule still keeps it out of `testedMethods` (the same structural gap that caused the original cross-form Growlithe bug). `buildEvoMethodsHtml()`'s Unknown-bucket filter now explicitly excludes anything already in the Confirmed bucket (`!confirmedMethods.includes(m)`), so the visible double-listing itself can no longer happen even in this same-form case — the item simply won't count toward "Ruled Out" or the N-tested total until every branch resolves, same as before. No such same-form multi-branch-per-item case exists in the data today.

Clicking expands a list:
- Shows only **Confirmed (✓)** and **Unknown (?) methods by name** — ruled-out methods are hidden entirely
- At the bottom: **"N Ruled Out"** as a count only, no names

Example — partially researched:
```
Level        ✓
Moon Stone   ?
30 Ruled Out
```

Example — fully researched (**v0.56.3, Jack:** every method tested → the methods that work, then "All evolution methods tested"; no ruled-out count):
```
Level        ✓
All evolution methods tested
```
A species that doesn't evolve shows only `All evolution methods tested`.

- **v0.56.3 fix:** at N/N the panel showed "Does not evolve" in place of everything, hiding the confirmed methods even for species that evolve.
- **Method names (v0.56.3):** non-item methods show as **Level, Friendship, Friendship (Day), Friendship (Night), Use Move, In Party, Shed** (`EVO_METHOD_NAMES` / `evoMethodName()`); items show their item name. Before, the raw keys showed (`level`, `friendship-day`, `use-move`). The ✓ and ? rows use the general name only — which move or level is shown on the chain arrow and Species Card once confirmed.
- **One ✓ row per method (v0.56.3):** a method confirmed on several branches (Tyrogue's three Level branches, Mime Jr.'s two Use Move branches) is listed once; before, it repeated per branch.

A new species with nothing tested shows **"0/N Evolution Methods Tested"** and all N methods listed as `?`.

**Implementation Note:** expand/collapse (and similar) UI toggle state must be backed by JS state keyed appropriately (e.g. per dexId), never by DOM alone (`section.style.display` with no backing variable) — any panel subject to periodic re-render (here, Species Detail rebuilt every tick via `renderDex()` while the Dex tab is visible — see "Render Performance") will silently reset a DOM-only toggle to its default on every rebuild, which looks like the UI "auto-collapsing" but is actually the whole panel being torn down and redrawn. `renderDexDetail()` now restores toggle state from JS on every rebuild instead of defaulting to collapsed.

#### Manual Evolution Trigger
- **Level-up evolutions remain fully automatic** — `checkEvolution()` fires after every level-up as before, no player action required
- The manual trigger is **for item-based evolutions only** — it does not apply to level or friendship (or friendship-day/night) methods
- **v0.21 — role clarified:** since the *first* eligible individual of a newly-confirmed species now evolves automatically as part of the auto-test itself (see Professor Auto-Test Loop above), the manual button's role is for **additional** individuals of an already-confirmed species (2nd, 3rd, etc. owned), or for applying a *different* confirmed branch to another individual of a branching species
- Once an item-based method is **Confirmed** for a species, a button appears in the poke-modal for individual Pokémon of that species
- The button is **disabled** (not hidden) if the Professor does not currently have the required item in `state.professorBag`
- Also disabled/hidden if `p.evolveBlocked` is true (v0.20)
- **v0.20 — branching species:** if multiple `use-item` branches are confirmed simultaneously (e.g. Eevee with both Water Stone and Thunder Stone confirmed), poke-modal shows **one button per confirmed branch** side by side, rather than a single button
- On use: consumes one unit of the required item from `state.professorBag`, applies the selected branch's evolution via the shared `applySpeciesSwap(p, newEntry)` helper (v0.21) — do not duplicate this logic
- `useItemFromBag()` needs an `evolve-stone` branch (and `evolve-trade` for Link Cable) added
- **v0.33 — `toFormName` threading:** `applyItemEvolution(catchId, intoId, toFormName)` gains a third parameter, and its button `onclick` handlers pass it through, so branches sharing the same `intoId` but different `toFormName` (see "Same-DexId Branching Form Evolutions" below) each apply the correct specific form rather than always resolving to the base form.

#### Party-Only Batch Evolution Prompt on Item Purchase (SETTLED — v0.38, NEW)
- Fires immediately after `buyItem()` completes, for items where `item.effect==='evolve-stone'` or `'evolve-trade'` — same item-effect gate `professorAutoTestEvolutions()` already uses.
- **Scans party (held) members only.** The box is never considered by this prompt, at any step — this is explicitly narrower than the Manual Evolution Trigger above, which works on any held individual.
- Collects every eligible party individual across both evolution paths (Path 1 single-target, Path 2 `EVO_TREE` branches) matching the purchased item, regardless of whether the branch is already confirmed — excludes `evolveBlocked` individuals and any nickname-locked (`getNicknameEvolveLock()`) to a different branch.
- **Zero eligible party individuals → no prompt at all**; the purchase completes silently exactly as before.
- One or more eligible → a checkbox list (one row per eligible party individual, current → target species), capped by the quantity of the item just purchased/on hand.
- **Confirmed already-confirmed-branch selections** apply exactly like the Manual Evolution Trigger (consume item, `applySpeciesSwap`, log).
- **Confirmed not-yet-confirmed-branch selections** also confirm the branch via `recordEvolution()` — choosing which party member confirms it replaces `professorAutoTestEvolutions()`'s old auto-pick-highest-level-**box** individual default, for this purchase only.
- **Declining/closing without selecting** falls back to the existing default unchanged: the item sits in the bag, and if the branch is still unconfirmed, `professorAutoTestEvolutions()` confirms it on a later tick via a boxed candidate as it always has — party members are untouched by that fallback path.
- No SAVE_VERSION impact — reuses existing `confirmedBranches`/`testedMethods` state.

### Findings Report (Post-Mission) (SETTLED)
- `showFindingsReport()` is called from `endMission()` — always, including in the auto-repeat path
- Reports new species first sighted (v0.24: "🆕 New Species", fires on first *sighting*, not first catch), new species captured (v0.24: "🎯 Captured", fires on first catch — see "Pokédex Grid View" above for the full sighting/capture/dedupe fix), first evolutions observed
- **v0.24 dedupe:** if a species has both a "seen" and "captured" finding pending in the same report batch, only "🎯 Captured" renders
- `state.pendingFindings` is cleared after display
- **v0.56.2:** the list scrolls inside the pop-up (phone height cap) and "✔ Got it" is pinned at the bottom, so a long report can always be closed.

---

## Log Tab — Full / Condensed Sub-Tabs (SETTLED — v0.33, NEW)

- New sub-tab toggle atop the Log panel — **Full** (existing rolling `state.log`, unchanged, capped at 200 in memory / persisted 50) and **Condensed** (new).
- **Collapse Menus (v0.56.8):** title row above the Encounter box — see "Dex Navigation" → Collapse Menus.
- **New persisted field:** `state.significantLog` — a second log array with its own independent 200-entry cap, entirely separate from `state.log`'s existing cap. **Rationale:** if Condensed were just a filtered *view* of the shared log, routine activity (ordinary catches, misses, travel) could push a rare event out of the shared 200-entry buffer before the player ever saw it — defeating the purpose of a tab meant to surface exactly those events. A separately-capped list guarantees a significant event can't be silently lost to unrelated noise.
- New helper `addSignificantLog(msg, type)`, called alongside `addLog()` at six trigger points:
  1. **New Species Found** — `recordNewSpecies()`. **Also newly appears in Full as of v0.33** — previously this event only reached the separate `state.pendingFindings`/Findings Report mechanism and never touched the Log tab in any form.
  2. **New Species Captured** — `recordCapture()`. Same "newly appears in Full" note as above.
  3. **Shiny Capture** — at catch resolution, `caught.isShiny`.
  4. **Perfect IV Capture** — at catch resolution, `isPerfectIV(caught)` (existing helper, see "Perfect-IV / Shiny+Perfect Badges").
  5. **Unicorn Capture** — `caught.isShiny && isPerfectIV(caught)` (both at once — same condition already backing the existing 🦄 `getRarityBadge()` badge, see "Perfect-IV / Shiny+Perfect Badges"). Logs **only** the Unicorn line, not also separately as Shiny and Perfect IV, to avoid three lines for one catch.
  6. **Badge Earned** — existing `addLog('🎖 Badge earned...')` call site gains the paired `addSignificantLog()`.
- SAVE_VERSION 21 migration: `state.significantLog` defaults to `[]` for existing saves, folded into the same combined migration pass as the other v0.33 schema additions.
- **Custom log view (v0.44; checkboxes superseded v0.56.4 — see "Custom filters reworked" below):** third `logViewMode='custom'` tab. `addLog(msg, type, category, aideId)` — every existing call site gets a `category` tag from a fixed 15-value set (Catches, Wild Encounters, Evolutions, Level Ups & EXP, Gym Battles & Badges, Travel & Discovery, Healing, Fainting, Item Usage, Shop Purchases, Day Care/Breeding, Roster Management, Move/TM Management, Aide Management, System/Errors) and an `aideId` (`aide.id`, or `null`/`'general'` when not attributable to one aide — funds, Professor's-bag purchases, species-cap changes, validation errors). `state.logCustomFilters={categories:{},aides:{}}`, persisted, all `false` by default. Filter semantics: **category group** — empty selection shows nothing, checking any OR's together; **aide group** — empty selection means no additional narrowing (any aide), checking one or more AND-narrows the category results down to just those aides/General. Reuses the existing `dex-filter-modal` checkbox-popup styling.
- Both Full and Condensed sub-tabs display newest-first (`renderLogPanel()` reads `state.log`/`state.significantLog` directly — both are already newest-first via `.unshift()`; no `.reverse()` anywhere in the render path).
- **Custom filters reworked (v0.56.4, Jack):** 41 toggles in 15 groups replace the 15 category checkboxes. Tapping a group name switches the whole group (all on if any is off, else all off).
  - **Catches:** New species seen · New species caught · Shiny · Perfect IV · Unicorn · Other catches
  - **Wild battles:** Wild Pokémon appeared · Attacks · Wins (+EXP) · Ball missed
  - **Fainting:** Fainted / sent out · Party wiped
  - **Level ups & EXP:** Level ups · EXP gains
  - **Evolutions:** Evolutions · Research confirmations · Fully researched (v0.56.7)
  - **Gyms & League:** Battle started · Wins · Losses · Badges & TM rewards · Elite Four / Champion — League leg wins/losses count as Wins/Losses; Elite Four / Champion is only "🏆 Elite Four and Champion defeated!"; Badges & TM rewards covers badge-earned and TM-reward lines
  - **Travel:** New areas · Arrivals · Wander course changes · Missions sent · Recalled
  - **Healing:** Party healed · **Items:** Potions & revives · Nature Mints · **Shop:** Purchases
  - **Day Care:** Drop-offs · Eggs collected · Research Mode on/off
  - **Roster:** Released · IV inheritance · Assigned / unassigned · Cap changes
  - **Moves & TMs:** Upgrades & changes · **Aides:** Hiring · EXP Share on/off
  - **Warnings:** every "can't do that" message (not enough money, party full, wrong place, …)
- **Kinds:** each log entry stores a `kind` (`LOG_KINDS`). `addLog(msg, type, category, aideId, kind)` — the 5th argument is passed where a group has more than one toggle; otherwise the group's default kind is used (`LOG_DEFAULT_KIND`). Any `fail`-type line without its own kind is a Warning; the `fail` lines with their own kind are Ball missed, Party wiped and gym/League losses. Entries saved before v0.56.4 have no kind: `fail` → Warnings, else their category's default.
- **Kept forever (`state.logMilestones`, Jack):** New species seen, New species caught, Badges earned, Elite Four & Champion defeated — never trimmed. Each entry is a compact `[code, text, minute, aideId]` (codes `s`/`c`/`b`/`e`; species lines store just the name and are rebuilt by `newSpeciesSeenMsg()`/`newSpeciesCaughtMsg()`). Worst case ~1,375 species and forms × 2 ≈ 70 KB, saved whole (cloud save already splits big saves). Started fresh at v0.56.4 — nothing backfilled (Jack). **v0.56.7:** code `r` = Fully researched (text = species name with form; time 0 = added at the v0.56.7 upgrade, shown "(before v0.56.7)").
- **Where Custom reads each kind:** the kept-forever kinds from `state.logMilestones`; Shiny / Perfect IV / Unicorn from `state.significantLog` (Condensed's last 200 rare events, which also holds catches made while away — those never reach `state.log`); everything else from `state.log` (last 200). Merged newest-first by a time stamp now stored on every entry (`t`); entries saved before v0.56.4 have none and sort last. Live lines are inserted only from the source that owns their kind, so nothing shows twice.
- **Condensed now saves all 200 (v0.56.4):** `state.significantLog` was saved trimmed to 50 (only memory held 200); it's saved whole now so Custom's Shiny / Perfect IV / Unicorn lines survive a reload.
- Aide filter unchanged — it still narrows (ANDs with) the toggles; Condensed-sourced entries carry the catching aide (`addSignificantLog(msg, type, kind, aideId)`), older ones count as General.
- **Fully researched line (v0.56.7, Jack):** "📗 Bulbasaur fully researched!" (forms as "Raichu (Alolan)", the game's usual form label) is written the moment a species page becomes complete — the same `isDexPageComplete()` rule as Hide Researched, the 🔬 badge and the "Dex Pages Completed" count. Once per page ever: the page's research record gets `completeLogged:true` (a page that later reopens — e.g. a research cleanup — is never announced twice). Checked by `noteResearchProgress(dexId, formName)` right after every live change that can complete a page: level/friendship rule-outs (`checkMethodRuleOut()`), confirmed evolutions (`recordEvolution()`), abilities seen (`recordAbilityObserved()`) and Professor item tests (both rule-out pushes); plus a full sweep after loading. Written to Full (`addLog`, category Evolutions, kind `researched`), Condensed (`addSignificantLog`) and the kept-forever list (`logMilestone('r', name)`); Custom reads it only from the kept-forever list (`LOG_KIND_SOURCE.researched='milestone'`), so it shows once. New toggle "Fully researched" starts off. Pages already complete when v0.56.7 first loads are added to the kept-forever list only, in Pokédex order, marked "(before v0.56.7)" with no time, so they sort below dated lines — not to Condensed (about 280 of them would push out its 200 recent lines). See SAVE_VERSION 42.
- **Migration (SAVE_VERSION 41):** `logCustomFilters.toggles` is built from the old `categories` — every group whose old category was on starts with all its toggles on (System / Errors → Warnings).

---

## Friendship Evolutions (SETTLED — v0.20)
- `checkEvolution()`'s SPECIES (single-target) path has a friendship branch parallel to the level branch: `s.evolveMethod==='friendship' && s.evolvesIntoId && p.friendship>=FRIENDSHIP_THRESHOLD`
- `FRIENDSHIP_THRESHOLD = 220` — top-level constant, alongside `ENC_INTERVAL` and similar
- `p.friendship` has **no cap** — it may continue climbing past 255 indefinitely; the threshold check is `>=220`, not `===220`
- On success: identical apply-logic to the level branch (species swap, HP recalc, `recordEvolution(prevDexId, newEntry.dexId, 'friendship', p.level)`, `recordNewSpecies`, `dexHistory` increment, log message) — reuse, don't duplicate
- **Known separate data issue:** `evolveMethod: "level"` with `evolveLevel: null` coerces to `p.level >= 0` (always true) — an instant-evolve bug. **Open Excel task for Jack:** Charjabug (dexId 737) currently has this exact data shape — needs `evolveMethod: "use-item"` with `evolveItem: "Thunder Stone"` instead. This is an Excel/`converter.html`-side data correction, not a `pokeprof.html` code fix.

---

## Evolution Method Rule-Out (SETTLED — v0.22)

- **Bug:** `testedMethods` only ever received `level`/`friendship`/`friendship-day`/`friendship-night` from inside `recordEvolution()` — i.e. only on **success**. There was no path to mark these methods "ruled out" on failure, unlike item/trade methods (handled by `professorAutoTestEvolutions()`, which marks a method tested whether it matches or not). Structurally, these four methods could never appear in a species' "Ruled Out" count.
- **Fix — new constant:** `LEVEL_RULEOUT_THRESHOLD = 65` (highest level-based evolution across the whole franchise is Zweilous→Hydreigon at level 64; 65 clears it by the minimum safe margin).
- **Rule:** checked inline whenever a specific Pokémon's level or friendship changes (on level-up, on each friendship tick, live and offline) — no full-roster rescan. If that individual's level `≥65` and `level` isn't already in that species' `testedMethods`, push it in. If friendship `≥220` (`FRIENDSHIP_THRESHOLD`, existing constant) and friendship isn't already tested, push **all three** variants (`friendship`, `friendship-day`, `friendship-night`) in together.
- **Retroactive:** the same check also runs once for every owned individual across `state.dex` at game load, so already-existing saves with qualifying Pokémon get correctly ruled out immediately, not just going forward.
- No SAVE_VERSION bump — uses the existing `testedMethods` array, no new fields.
- **v0.47 — rule-out only applies to methods with no branch on that form.** See "Same-Method Multi-Branch Completeness" below: the level ≥65 / friendship ≥220 rule-out now pushes a method only if this form has **no** real evolution edge using it. A method that *does* have an edge is resolved only by confirming every such edge.

### Same-Method Multi-Branch Completeness (SETTLED — v0.47, NEW)
- **Bug this replaces:** research was tracked per *method*, not per *branch*. Confirming one branch pushed its method into `testedMethods`, which closed the method for every other branch sharing it. Tyrogue's three branches are all `level` (Lv20, chosen by Atk vs Def): confirming Hitmonlee marked `level` tested, so once the other methods were ruled out Tyrogue's page counted as **complete** with Hitmonchan and Hitmontop still undiscovered — also unlocking the dex-complete IV bonus and hiding it under Hide Fully Researched. Reproduced in the harness on live v0.46. Same exposure for the friendship rule-out (≥220 friendship pushed all three friendship variants at once — an evolve-blocked Eevee could close `friendship-night` with Umbreon unconfirmed).
- **Invariant — a method is in a form's `testedMethods` only when either:** (a) that form has **no** real evolution edge using the method (ruled out), or (b) **every** edge on that form using the method is in `confirmedBranches`. This is the rule `professorAutoTestEvolutions()` already enforced for items ("every branch must resolve"); v0.47 applies it to the non-item methods too, so there is one rule everywhere.
- **Where it's enforced:** `recordEvolution()` (pushes the method only once the last same-method edge confirms) and `checkMethodRuleOut()` (rule-out only for methods with zero edges on that form). Both read one new helper, `getFormEvolutionEdges(dexId, formName)` — the same edge set the Evolution Chain Visual draws for that node (EVO_TREE rows for that `fromFormName`, plus the flat `pokedex.js` edge for the base form under the existing "Per-Form Edge Resolution" rule), with each edge's method key as stored in `confirmedBranches` (item name for `use-item`, the method string otherwise).
- **Affected species in today's data** (2+ non-item edges sharing a method on one form): Dunsparce (v0.57: Two- or Three-Segment, 99 to 1 — see the `evolveWeight` rule below), Cubone, Koffing, Quilava, Tyrogue, Wurmple, Burmy, Mime Jr., Dewott, Rufflet, Espurr, Sliggoo, Bergmite, Dartrix, Rockruff, Cosmoem. Every one of those branches is reachable (random pick among qualifying branches, Tyrogue's stat rule, gender restriction, or a nickname lock) — none becomes permanently incomplete. Hitmontop specifically needs an Atk = Def tie or a "Hitmontop" nickname lock.
- **Uneven odds — `evolveWeight` (SETTLED — v0.57, Jack):** an optional number on an `evotree.js` row. When several rows qualify, each is picked in proportion to its weight; a row without one counts as 1, so every other species keeps its even pick. Only Dunsparce uses it: Two-Segment 99, Three-Segment 1, the games' 1 in 100. A nickname lock still removes the other rows first, so a Dunsparce nicknamed "Three-Segment" always becomes that form.
- **`isDexPageComplete()` needs no change of its own** — it already requires every method in `testedMethods`, which now implies every branch confirmed.
- **Species Detail methods panel:** a method that is confirmed on at least one branch but not yet resolved shows as `Level ✓ +?` in the Confirmed bucket — tells the player there is more to find without revealing how many branches exist. It counts toward neither "Ruled Out" nor the X/N tested total until resolved.
- **Migration:** SAVE_VERSION 33→34 one-time cleanup — see the Versioning table. Existing saves' affected pages correctly drop back to not-complete; anything already earned through them (e.g. IV-bonus rolls on individuals already created) stays.
- **Nincada / Shedinja (v0.47, folded in):** `maybeCreateShedFriend()` created Shedinja without recording anything — no confirmed `shed` branch (so Nincada's page could never reach complete under any rule), no `dexHistory` increment, no new-species/captured findings, no ability/gender observation. It now records the branch via `recordEvolution(prevDexId, shedinjaDexId, 'shed', level, toFormName, prevFormName)` and runs the same bookkeeping every other new-individual path runs. It was also only called from the live evolution path — the offline `applyEvolutionSilent()` path never created a Shedinja at all; added there too (Live/Offline Parity). The SAVE_VERSION 34 migration also backfills: any save holding a Shedinja gets the Nincada → Shedinja `shed` branch confirmed and `dexHistory[292]` raised to at least the number held.

---

## Branching Evolutions (SETTLED — v0.20)

### Scope
- Species in scope for v0.20: **Eevee** — Vaporeon (Water Stone), Jolteon (Thunder Stone), Flareon (Fire Stone), Leafeon (new "Leaf Stone" substitute item), Glaceon (new "Ice Stone" substitute item), Espeon (`friendship-day`), Umbreon (`friendship-night`)
- **Sylveon — deferred v0.20 through v0.23, activated v0.24.** Its placeholder `use-move` row in `evotree.js` (`133→700`) is now functional — see "Move-Based Evolution (`use-move`)" below. Values: `evolveItem: fairy-special`, `evolveLevel: null` (no power requirement). This is a simplified stand-in for the real game's combined Fairy-move + high-friendship requirement — this game checks move qualification only, no friendship component.
- **Leafeon/Glaceon rationale:** the real games use location-based triggers (Mossy Rock/Icy Rock); this game has no location-flag mechanic, so these are implemented as item-based substitutes instead, reusing the existing stone system. "Leaf Stone" and "Ice Stone" are new items Jack will add to the Excel `Items` sheet (`bagType: professor`, `effect: evolve-stone`) — not part of the `pokeprof.html` code change.
- **Espeon/Umbreon day/night:** no in-game time-of-day system exists — day/night is derived from the **client's real-world system clock**: 6am–6pm = day, 6pm–6am = night. No new state field.

### Data (`evotree.js` / EvoTree sheet)
- The EvoTree sheet's `evolveItem` column stores an **itemId slug string** (e.g. `"fire-stone"`) for `use-item` branches — matched against `state.professorBag`'s keys, which are always string slugs, never numeric. This differs from the single-target `pokedex.js` `evolveItem` field, which stores the item **display name** as a string for `use-item` (e.g. `"Fire Stone"`). Both are strings; neither is ever numeric. The two evolution paths intentionally use two different string formats for that method; code must handle both.
- **Implementation Note:** `evolveItem` must never be cast via `numVal()` in `convertEvoTree()`, for any method — always passed through raw via `val()`, exactly like `convertPokedex()` already does. Only `fromDexId`/`toDexId`/`evolveLevel` are legitimately numeric. (This duplicates a gotcha also tracked separately in `technical-learnings.md`, being merged into Data Architecture — flagging the overlap rather than the third copy.)

### `checkEvolution()` — EVO_TREE (Path 2) expansion
- `level` branches: unchanged, existing behavior
- **`friendship-day` / `friendship-night` (new):** auto-fires on the same level-up check as `level`/`friendship`, gated on `p.friendship>=FRIENDSHIP_THRESHOLD` AND the client system clock matching day (6am–6pm) or night (6pm–6am) respectively
- **v0.56.5 — every path knows all three friendship methods:** `isFriendshipMethodMet(method, p)` is the one rule (threshold, plus day 6:00–17:59 / night on the device clock), used by the single-target and EVO_TREE paths, live (`checkEvolution()`) and offline (`applyEvolutionSilent()`). Before, single-target rows only checked plain `friendship` (so Budew, Riolu, Chingling and Snom never evolved) and EVO_TREE rows only checked day/night (so Alolan Meowth never evolved). Audit (Dec 2026): every other method in both files is handled on both paths; Meltan's `use-item` row has no target (intended).
- **`use-item` branches:** NOT auto-applied in `checkEvolution()` — confirmed via `professorAutoTestEvolutions()` (see below), then manually triggered per-branch via poke-modal buttons
- **`use-move` / `in-party` branches (v0.24):** auto-fire on the same level-up check as `level`/`friendship` — fully automatic, no Professor/manual step. See "Move-Based Evolution (`use-move`)" and "Party-Based Evolution (`in-party`)" below.

### Research & Display
- `researchLog[dexId].confirmedBranches` (see Research State per Species above) allows multiple simultaneously-confirmed evolutions per species
- **Family/Species card display:** superseded v0.22 — see "Evolution Chain Visual" below. Per-branch `???` granularity now exists.

### `fromFormName` and `requiredGender` Branch Restrictions (SETTLED — v0.42)
- Two `EVO_TREE` columns, blank by default. `fromFormName` restricts a branch to individuals currently in a specific form (Wooper→Clodsire Paldean-only, Meowth's Galarian branch, Rockruff's Dusk branch). `requiredGender` restricts by gender (Kirlia→Gallade, Snorunt→Froslass, Burmy's two branches, Combee→Vespiquen, Salandit→Salazzle). Enforced in `professorAutoTestEvolutions()`'s item-candidate filter and in **both** of `checkEvolution()`'s and `applyEvolutionSilent()`'s Path 2 branch-qualifying filters (see v0.45.2 note below): `if((b.fromFormName||null)!==(p.formName||null)) return false;` / `if(branch.requiredGender && p.gender!==branch.requiredGender) return false;`
- **v0.45.2 fix — the two Path 2 filters had drifted.** `applyEvolutionSilent()` (offline/batch processing's counterpart to `checkEvolution()`, used specifically to avoid log spam over long away periods) carries its own separate copy of this branch filter, and that copy was missing the `fromFormName`/`requiredGender` lines entirely — an omission dating back to when this restriction was first added in v0.42, never mirrored into the silent path. Confirmed root cause of a base-form Meowth evolving into Perrserker at level 28 while an aide was away: with form unchecked, both the Persian branch and the Perrserker branch satisfy `level>=28` simultaneously, and `selectEvolutionBranch()`'s tie-break for a multi-candidate result is an unweighted random pick between them. Every species with a form-branch in EVO_TREE was equally exposed to this — Meowth was simply the one it happened to hit. A live evolution was never affected, since it always went through `checkEvolution()` instead, which had the filter correctly since v0.42. The two functions' Path 2 filters are now identical line-for-line; a Pokémon that already wrong-evolved before this fix isn't retroactively corrected.
- **Implementation Note:** an exact-match-with-null comparison must not carry a wildcard exception for blank values — a blank `fromFormName` means "must currently be the base form," not "skip this check." Two different attempts at this comparison each reintroduced a bypass before landing on the correct form, with no trailing condition at all.
- **The Rule for `fromFormName`:** it only belongs on a branch when the *source* species genuinely has that form as a real, separately-existing thing — not just because the target does. Pikachu, Koffing, Mime Jr., Dartrix, Dewott, Bergmite, Petilil, Rufflet, and Goomy all correctly have `fromFormName: null` on their form-producing branches, because none of those species has a regional pre-evolution at all (there is no "Alolan Pikachu" — an ordinary Pikachu can become either Raichu form). Setting `fromFormName` to the target's form name in these cases would make that branch permanently unreachable, since no real individual could ever carry a matching `formName`. Contrast with Voltorb, Growlithe, Wooper, Sneasel, Zorua, and Sliggoo, where both the pre-evolution and evolution genuinely exist as separate forms — there, the restriction is required.
- **Implementation Note (architectural, general risk for future branching species):** `checkEvolution()`'s Path 1 (flat `pokedex.js` columns) runs *before* Path 2 (`EVO_TREE`) and is completely blind to both form and gender — it resolves the species via `getPokemonEntry(p.pokedexId)` with no form argument. Whenever a species' flat row uses the *same trigger* as a competing EVO_TREE branch, Path 1 fires first and returns immediately, before Path 2's restriction ever runs — confirmed independently on Wooper, Meowth, Rockruff, and Combee. Resolution is always the same: clear the flat row (`evolveMethod`/`evolvesIntoId` blank) and represent the base-form outcome as an explicit `fromFormName: null` EVO_TREE entry instead — the same "no single flat answer, all branches in EVO_TREE" treatment as true multi-path species (Eevee, Kubfu, Applin). Check for this on every future branching species entered by hand.
- **v0.45 — same blind spot, second call site:** the Evolution Chain Visual's edge-resolution code had an equivalent gap independently of `checkEvolution()` — see "Per-Form Edge Resolution & Discovery Gating" under Evolution Chain Visual. A species migrated to the "clear the flat row, add an explicit `fromFormName:null` EVO_TREE row" pattern above fixes both the gameplay path and the chain visual at once, since both now key off the same `fromFormName` column the same way. Ten Kanto-era species (Rattata, Sandshrew, Vulpix, Diglett, Growlithe, Geodude, Graveler, Ponyta, Grimer, Voltorb) were migrated to this pattern as part of v0.45's data changes; migrating them is what fixes their cheat-spawned regional individuals' evolution outcome, not just their chain display (which the chain-visual fix alone already corrects, since it stops trusting the flat row's target once a same-form EVO_TREE row exists).
- The Excel column is `requiredGender`, not `requireGender`.

---

## Move-Based Evolution — `use-move` (SETTLED — v0.24)

- `use-move` existed as a reserved-but-inert value in `EVOLUTION_METHODS` from v0.19 through v0.23 — no logic anywhere checked for it. v0.24 makes it fully functional.
- **Condition:** checked on level-up, same hook as `level`/`friendship` (`checkEvolution()`, `applyEvolutionSilent()`, and the EVO_TREE branch filter) — does the Pokémon have a qualifying move in `p.equippedMoves`?
- **Field reuse — no new columns added:**
  - `evolveItem` — descriptor string, one of two shapes: `type` alone (e.g. `"fairy"`), or `type-category` (e.g. `"ghost-physical"`). Category is `physical` or `special` only.
  - `evolveLevel` — ~~optional power threshold~~ **not used for `use-move` since v0.56.3** — blank on every `use-move` row; the power rule below decides. (Before v0.56.3, eight rows had hand-set thresholds: Aipom 70, Yanma 60, Girafarig 80, Dunsparce 100, Poipole 85, Dipplin 85, Hisuian Qwilfish 60, White-Striped Basculin 120 — cleared.)
- Works identically on both the single-target (`pokedex.js`) and branching (`EVO_TREE`) evolution paths.
- **Power rule (v0.56.3, Jack) — replaces per-row thresholds:** if the move's type is one of the Pokémon's own types (`type1`/`type2` of its current species and form), the equipped move must be **maxed** — power at that slot's cap for this species (`getMoveCap()`, never above 120). Any other type counts at any power (moves start at 40). Why: a Pokémon's starting move is usually its own type (`pickDefaultMove()`), so a same-type move with no power need would evolve it on its first level-up. Still one method (`use-move`). `hasQualifyingMove(p, evolveItem)` applies the rule, so single-target and EVO_TREE, live and offline, all agree.
- **Shown as "(Max)" (v0.56.3):** the chain arrow, the Official Dex's Evolution Methods list and the Species Card line read e.g. `Normal Physical Move (Max)` when the rule needs a maxed move (`evoMethodLabel()` checks the pre-evolution's types). Nothing new shows before an evolution is confirmed.
- **Lv 100 stays a dead end (Jack, v0.56.3):** the check runs on level-up only, like the games — a Lv 100 Pokémon can't evolve this way; finish the research with another of the species. No check after using a TM.
- **Every row must name a move the species can learn** (a non-null `{type}{Category}` slot on the pre-evolution). v0.56.3 found Clobbopus asking for Dark Special, which it has no slot for (its real trigger, Taunt, is a status move) — changed to Dark Physical, its only Dark slot.
- **All 20 `use-move` evolutions (v0.56.3):**

| From | Into | Move | Needs | Where |
|---|---|---|---|---|
| Primeape | Annihilape | Ghost Physical | any power | pokedex.js |
| Lickitung | Lickilicky | Rock Physical | any power | pokedex.js |
| Tangela | Tangrowth | Rock Special | any power | pokedex.js |
| Aipom | Ambipom | Normal Physical | Max (120) | pokedex.js |
| Yanma | Yanmega | Rock Special | any power | pokedex.js |
| Girafarig | Farigiraf | Psychic Special | Max (120) | pokedex.js |
| Dunsparce | Dudunsparce | Normal Physical | Max (120) | pokedex.js |
| Piloswine | Mamoswine | Rock Special | any power | pokedex.js |
| Stantler | Wyrdeer | Psychic Physical | any power | pokedex.js |
| Bonsly | Sudowoodo | Normal Physical | any power | pokedex.js |
| Steenee | Tsareena | Normal Physical | any power | pokedex.js |
| Poipole | Naganadel | Dragon Special | any power | pokedex.js |
| Clobbopus | Grapploct | Dark Physical | any power | pokedex.js |
| Dipplin | Hydrapple | Dragon Special | Max (120) | pokedex.js |
| Galarian Farfetch'd | Sirfetch'd | Grass Physical | any power | EVO_TREE |
| Eevee | Sylveon | Fairy Special | any power | EVO_TREE |
| Hisuian Qwilfish | Overqwil | Poison Physical | Max (120) | EVO_TREE |
| Mime Jr. | Mr. Mime | Normal Physical | any power | EVO_TREE |
| Mime Jr. | Galarian Mr. Mime | Normal Physical | any power | EVO_TREE |
| White-Striped Basculin | Basculegion | Normal Physical | any power | EVO_TREE |

  "Max (120)" is that species' cap for the slot today (each is 120 after the flat cap); Max always means the species' own cap, whatever it is.
- **Confirmed use cases:**
  - **Primeape** (single-target): `evolveMethod: use-move`, `evolveItem: ghost-physical`, `evolveLevel: null` (no power requirement — just needs a Ghost-type Physical move equipped). Homebrew stand-in for the real game's Rage Fist/×20-uses mechanic — no Rage Fist move exists in this game's dataset.
  - **Sylveon** (branching, `EVO_TREE`, `133→700`): `evolveMethod: use-move`, `evolveItem: fairy-special`, `evolveLevel: null` (no power requirement — just needs a Fairy-type Special move equipped). Simplified from the real game's Fairy-move + high-friendship combo — no friendship component here.
- **Auto-confirm:** same treatment as level/friendship — no Professor/manual step, confirms the instant the condition is met on level-up.

---

## Party-Based Evolution — `in-party` (SETTLED — v0.24, new method)

- New addition to `EVOLUTION_METHODS` — not a prior placeholder, built from scratch in v0.24.
- **Condition:** checked on level-up, same hook as `level`/`friendship`/`use-move` — does `state.party` contain any Pokémon with `pokedexId === parseInt(evolveItem)`?
- **Field reuse:** `evolveItem` holds the required party-mate's dexId, stored as a string (matches the existing single-target `evolveItem` string-field convention).
- **Confirmed use case: Mantyke** — `evolveMethod: in-party`, `evolveItem: 223` (Remoraid's dexId). Evolves into Mantine when leveled up with a Remoraid in the active party — accurate to the real mechanic.
- **Auto-confirm:** same treatment as level/friendship/use-move.

---

## Evolution Research Tracking — `use-move`/`in-party` Gaps (SETTLED — v0.24)

Two structural gaps existed once `use-move`/`in-party` became real, functional methods, beyond just making them evolve correctly:

- **Gap 1 — success not tracked:** `recordEvolution()` (the function that marks a method "tested" the instant a Pokémon successfully evolves) only included `level`/`friendship`/`friendship-day`/`friendship-night` in its tracking list. **Fix:** `use-move` and `in-party` added to that list — a successful Primeape/Sylveon/Mantyke evolution now correctly marks the method tested.
- **Gap 2 — no rule-out path for species that structurally can't use these methods:** unlike `level`/`friendship` (scalar values with a real ceiling — `LEVEL_RULEOUT_THRESHOLD`/`FRIENDSHIP_THRESHOLD`) or `use-item` (universal ownership sweep via `professorAutoTestEvolutions()`, which tests every owned item against every known species regardless of match), `use-move`/`in-party` had no equivalent sweep. Without one, almost every species in the dex — anything that doesn't specifically evolve via one of these two methods, e.g. Sandslash — could never reach 100% tested, since neither method could ever be marked ruled-out for it.
  - **Fix:** on first research of a species (research-log entry creation), check whether it has *any* `use-move` or `in-party` branch defined — single-target (`pokedex.js`, `evolveMethod==='use-move'`/`'in-party'`) or branching (`EVO_TREE`). If none exists, immediately mark that method tested/ruled-out for that species — a structural, data-driven fact, knowable instantly with no gameplay required.
  - Species that *do* have a `use-move`/`in-party` branch skip this immediate rule-out and stay untested until a successful evolution (same as how a species with a real stone-evolution stays untested until the player actually owns and tries that stone).
  - **No rule-out-on-failure path exists for species that do have a qualifying branch** — `use-move`/`in-party` aren't scalar/threshold-based, so there's no valid "proven impossible past this point" condition (a player can swap moves or party members at any time). These two methods only clear via the structural check above or a successful evolution.

---

## Shedinja Creation — `shed` Evolution Method (SETTLED — v0.42, auto rule-out added v0.44)
- Nincada evolving into Ninjask via the normal level-20 path also creates a second individual, Shedinja, as a side effect — not a branch choice between competing outcomes, both happen at once. `'shed'` is part of `EVOLUTION_METHODS`' base list so Nincada's species page can register full research completion.
- Hooked into all five successful-evolution exit points in `checkEvolution()` (Path 1's level/friendship/use-move/in-party, and Path 2), keyed off `getEvolutions(prevDexId)` finding a `shed`-method entry — not hardcoded to Nincada's dexId, so any future species with the same mechanic works with no code change.
- **Deliberate simplification vs. the real games:** the real mechanic requires an empty party slot *and* a spare Poké Ball (consumed on creation); this implementation checks party space only.
- New individual is created via the normal `makePokemon()` path (correct ability roll, nature, equipped moves), then has `level`/`ivs` overwritten with the evolving individual's own values and `recalcStats()` re-run — reuses existing, tested stat math rather than duplicating it.
- **Auto rule-out (v0.44):** `getResearch()`'s structural rule-out block — which already handles `use-item`/`in-party` this way — also marks `shed` tested/ruled-out for any species without a `shed`-method branch, via the generic `speciesHasEvolveMethod(dexId,'shed')` helper (checks live `EVO_TREE` data; not hardcoded to Nincada). `loadGame()` runs an unconditional backfill sweep over `state.researchLog` applying the same check retroactively — a logic correction, not a schema change, so no `SAVE_VERSION` bump.

---

## Evolution Chain Visual (SETTLED — v0.22, revised v0.23 / v0.26)

- `renderEvolutionChainVisual(famId, highlightDexId)` is a **shared component** used on both Family Cards (Layer 1) and Species Detail (Layer 3), replacing the old flat `chainParts.join(' → ')` text line on the Family Card.
- Built on a **root-based walk of `EVO_TREE`**: a "root" is any dexId in the family with no incoming edge from another family member. Each root gets its own display row — Nidoran ♀/♂ (two independent roots, no shared egg/breeding stage) renders as two rows; Eevee (one root, many branches) renders as one row that fans out with `/` between simultaneous confirmed branches (e.g. `#133 Eevee → Vaporeon / Jolteon / Flareon`).
- Each node = `getSpriteUrl()` sprite (~40–48px) + name + dexId, matching existing pixelated sprite styling.
- Arrows carry **text** method labels (`Lv 16`, `Water Stone`, gender symbol at a Nidoran-style split) — no item-sprite lookup (`items.js` has no sprite-URL helper yet; text labels were chosen over building one).
- Unconfirmed nodes render as a greyed `???` placeholder box in place of the sprite. **Evaluated independently per row** — one branch can show `???` while a sibling branch (or a different root, for Nidoran) is fully resolved. This replaces the old single shared `???` check for the whole card.
- On Species Detail specifically, the node matching the currently-viewed species gets a highlight border. `buildEvoMethodsHtml()`'s collapsible "X/N Evolution Methods Tested" breakdown stays underneath, unchanged — this visual doesn't replace it, it fixes the fact that Species Detail previously showed *no* evolution summary at all (`getEvolutionDisplayText()` was never called there, only on Species Cards).
- **v0.23 — terminal-node further-evolution indicator:** a node with **zero data-defined outgoing edges** (e.g. Sandslash, which has no further evolution in the data) previously returned silently with no `???`. Now: unless that species is ruled out (`nonEvolutionConfirmed`, computed live — see Research State per Species above), append `? → ???` after it, same visual treatment as an unconfirmed branch. This makes "no further evolution" a claim the player has to earn through exhaustive testing, not something the UI assumes from missing data.
- **v0.47 — a node that already shows a branch keeps the hint while real branches are still unfound.** Previously a node got the `? → ???` hint only when *none* of its branches were known yet; once any one branch was confirmed or its target discovered, the hint disappeared even with sibling branches still unfound — reported live on Eevee and Tyrogue. Now: a seen node that shows at least one branch also gets one extra `? → ???` branch (in the vertical branch stack) whenever the data has at least one edge from that node that is neither confirmed nor drawn. Nodes with no known branch, and terminal nodes, behave exactly as before. **Deliberate, accepted spoiler (Jack, v0.47):** the extra `?` reveals that more evolutions exist, but never how many; chosen over showing a `?` on every not-yet-complete node, which would have changed the look of nearly every chain in the game. Official Pokédex mode: unchanged, never shows the hint.
- **Root rendering (v0.26):** true structural roots (no incoming edge, by data alone) always render, seen or not — an unseen root renders as a `?` placeholder (`evoPlaceholderHtml()`) with an arrow into the first known member, resolving to a real sprite automatically once seen by any means (Day Care being the primary intended path). **Implementation Note:** root selection must not require the root itself to be in `seenDexIds` — gating on that can zero out the entire family's root list (not just that one root) when nothing else in the family qualifies structurally as a root either, hiding the whole chain instead of just the unseen node.
- **v0.47 — slug vs. name on confirmed stone arrows:** `isEdgeConfirmed()` compared an EVO_TREE `use-item` edge's item **slug** (`"water-stone"`) against `confirmedBranches[].method`, which stores the item's **name** (`"Water Stone"`) — so a confirmed tree stone branch (Eevee → Vaporeon, etc.) never counted as confirmed in the chain and its arrow showed `?` instead of the stone's name (the node still appeared, via discovery). Now resolved through `evoEdgeKey()` (slug → name; a `pokedex.js` flat edge already stores the name). Found while testing the v0.47 `?` fix.
- **Item-based branch confirmation (v0.26):** when an edge's method is `"use-item"`, matching uses the edge's item name instead of its generic method string (`const matchKey = e.method==='use-item' ? e.item : e.method`) — `recordEvolution()` stores the item's name as the method (e.g. `"Water Stone"`), which never equals the edge's literal `"use-item"` field. A branch also renders its real species node if the target has been **seen by any means** (`seenDexIds`), not only if the specific method was formally confirmed via `recordEvolution()` — covers species obtained via Day Care or any other path outside the normal evolution-checking flow. The connecting arrow shows the real method label if formally confirmed, or a generic `?` if the species is known but the method itself hasn't been tested.

### Two Rendering Modes — Overview vs. Single Line Per Selected Form (SETTLED — v0.45.6, NEW)
- **Bug this replaces:** `renderEvolutionChainVisual()` always rendered *every* line a structural root had — one per distinct starting `formName` — regardless of context. On Species Detail this meant Unown (28 forms, one shared dexId) showed all 28 letter-boxes stacked under itself, and Hisuian Arcanine's detail page showed the regular Kantonian Growlithe→Arcanine line right alongside its own.
- **New rule — the function branches on whether a specific form is being viewed** (`highlightDexId===null` or not; Species Detail's call site passes both `highlightDexId` and the new third argument `highlightFormName`, sourced from `dexSelectedDexId`/`dexSelectedFormName`; the Family Card call site passes `highlightDexId:null` and no form, unchanged):
  - **Overview mode (`highlightDexId===null` — the Family Card list):** renders **every** eligible candidate line for the root, restoring/preserving today's fan-out — this is what shows Vulpix's regular *and* Alolan lines side by side on the Family Card. "Eligible" excludes Temporary- and Cosmetic-nature forms (see below); it does not otherwise change from pre-v0.45.6 behavior.
  - **Focused mode (`highlightDexId` given — Species Detail):** renders exactly the **one** line containing the currently-viewed `(highlightDexId, highlightFormName)`. If the highlighted node **is** the root itself, the target line is simply the root's own `highlightFormName` (added back in as a one-off candidate even if it's Cosmetic-nature and would otherwise be excluded — see below). Otherwise, each candidate starting `formName` is walked forward through the edge graph (same traversal `walk()` already performs) to check whether the highlighted node is reachable along it; the first line that reaches it is the one rendered. Falls back to the base (`null`) line if the highlighted species isn't reachable from this root at all (it belongs to a different structural root in the same family).
- **Scope note — genuine multiple structural roots are unaffected in either mode.** Nidoran ♂/♀ are two separate structural roots, not two lines of one root, and both continue to render together regardless of mode — they're connected by the shared unconfirmed-predecessor/egg placeholder at the start of the chain.
- Display-only. No SAVE_VERSION impact — `highlightFormName` is passed straight from the existing in-page-only `dexSelectedFormName`.

### Temporary- and Cosmetic-Nature Forms Excluded from Chain Fan-Out (SETTLED — v0.45.6, NEW)
- **v0.60 (Jack):** a Temporary form (Mega, Gmax, Eternamax…) never gets a chain line, not even on its own page: the base form's line shows. A Cosmetic form (an Unown letter) still does on its own page.
- **Bug this replaces:** a species' evolution-chain lines were previously generated from *every* `formName` present in `pokedex.js` for that dexId, with no distinction between a real alternate species (Hisuian, Alolan) and either a same-individual cosmetic/battle form (Mega, Gmax, Deoxys forms, Rotom appliances) or a large same-tier cosmetic set (Unown's 28 letters). Because only a handful of species currently have a Mega/Gmax row filled in at all, the Temporary case produced an arbitrary-looking result — Mewtwo and Lapras showing an extra Mega/Gmax line, most other Mega/Gmax-capable species showing nothing. The Cosmetic case produced the opposite problem — a real fan-out, just an unreadably large one (28 lines under Unown on both the Family Card and, pre-"Two Rendering Modes" above, Species Detail too).
- **New rule:** line generation uses a new, narrower helper, `formGetsOwnChainLine()` — true only for the exact `formNature==="Permanent"`; the base/null form always qualifies regardless. Both `formNature:"Temporary"` (Mega, Gmax, Deoxys, Rotom, etc.) **and** `formNature:"Cosmetic"` (Unown's letters, future Pikachu costumes) are excluded from line generation entirely in overview mode — no row, no placeholder, no count badge, nothing shown for them. This is deliberately narrower than `isPermanentFormNature()` (used everywhere else — cap/dex/catch — which treats Cosmetic as Permanent); the two helpers exist specifically because chain display and cap/dex membership are different concerns for a Cosmetic form.
- **Cosmetic forms remain fully viewable — just not fanned out.** A Cosmetic form's own single-node line still renders correctly when the player is actually viewing it on Species Detail (see "Two Rendering Modes" above, focused-mode one-off inclusion) — Unown's existing 28-tab form-tab switcher (v0.45) is unaffected and remains the way to browse between letters. Excluding Cosmetic forms only removes them from the *unrequested* fan-out on the Family Card (and from Species Detail's own chain box when a *different* form of the same species is what's on screen).
- **Explicitly deferred:** showing a Temporary- or Cosmetic-nature form hanging off its base node (rather than as a full independent line, or nothing at all) is a real future idea, not part of this pass.
- Display-only. No SAVE_VERSION impact.

### Clickable Sprite Nodes (SETTLED — v0.28)
- Sprite nodes in the chain visual — in **both** the Family Card (Layer 1) and Species Detail (Layer 3) contexts — are now clickable, jumping directly to that species' own detail page. Previously, Family Card chain sprites were dead clicks (wrapped only in `event.stopPropagation()`, blocking the card's own navigate-to-species-list action with no replacement), and Species Detail chain sprites had no click handling at all.
- `evoNodeHtml()` gains a `data-dexid` attribute + `cursor:pointer`; a new shared delegated handler `familyChainNodeClick(event)` walks up from the click target to the nearest `[data-dexid]` ancestor and navigates (`dexSelectedDexId` updates, `dexView='detail'`, `renderDex()`). Reused identically at both call sites.
- Placeholder/unseen nodes (`evoPlaceholderHtml()`) remain non-interactive — no detail page exists for a species not yet seen.
- On the Family Card, clicking elsewhere on the card (name, background, the ▶ arrow) keeps its existing behavior — navigates to that family's species list. This is purely an added shortcut on the sprite icons themselves.
- Display/interaction-only — no `state` schema change.

### Per-Form Edge Resolution & Discovery Gating (SETTLED — v0.45, supersedes v0.35 rule below)
- **Bug this replaces:** the v0.35 rule below decided "flat vs. EVO_TREE" per **species**, not per **form** — any EVO_TREE row for a dexId, regardless of whose form it actually belonged to, suppressed that species' flat edge entirely. For ~27 species where a regional/alt form's branch lives in EVO_TREE (Rattata, Sandshrew, Vulpix, Slowpoke, Meowth, Wooper, etc.), this meant the base form's real flat evolution was hidden and the alt-form's EVO_TREE edge was drawn in its place — reported live as "Rattata → Alolan Raticate."
- **New rule — edge selection is per node, keyed by `(dexId, formName)`, not per dexId alone:**
  - A node drawn as form F shows only EVO_TREE edges whose `fromFormName` equals F (`null`/blank = base form).
  - The flat `pokedex.js` edge is used for the base-form node **only when** it has a real `evolveMethod` **and** EVO_TREE has zero `fromFormName:null` rows for that dexId. A half-cleared flat row (method blank, `evolvesIntoId` still set, or vice versa) draws nothing — treated as absent, not as a dangling edge.
  - **v0.50 — the same rule now governs actual evolution, not just display/research.** `checkEvolution()` and `applyEvolutionSilent()` skip the flat edge for a base-form individual whenever EVO_TREE has any `fromFormName:null` row for its dexId (`flatEdgeSuperseded(p)`). Today only Espurr (Male/Female Meowstic by `requiredGender`) and Bergmite (Avalugg / Hisuian Avalugg by nickname) have both; male Meowstic is the null-form row, so a male Espurr evolves to `formName: null`.
  - This scopes the old v0.35 "EVO_TREE wins outright" rule down to the matching form only — EVO_TREE having *a* row for the species no longer suppresses the *base* form's own flat row if that row is a genuinely different, unrelated form's branch.
- **Discovery gating, new axis orthogonal to "confirmed":** a node — base form included — only renders once that exact `(dexId, formName)` pair has been individually discovered, tracked by the new `state.formsDiscovered` record (see Versioning, SAVE_VERSION 31). This is separate from and stricter than the existing dexId-level `seenDexIds` used elsewhere (Pokédex grid, etc.) — `seenDexIds` doesn't distinguish forms, so it can't tell "regular Raichu seen" from "Alolan Raichu seen." Owning one form of a species never reveals a different form of that same species, in either direction — this is symmetric (regular Raichu doesn't reveal Alolan Raichu; Alolan Raichu doesn't reveal regular Raichu) and applies to branch targets too, so Pikachu's chain gives no hint that alternate Raichu forms exist until each is separately discovered.
- **Separate lines per source form, gated as a unit:** each distinct `fromFormName` among a species' EVO_TREE rows (plus the base flat edge, if eligible above) renders as its own row under the species' entry — same multi-root layout `renderEvolutionChainVisual()` already uses for true structural roots (Nidoran ♀/♂). A line appears at all only once **at least one form within that line** has been discovered; a line with zero discovered forms is omitted entirely — **no floating `?` placeholder for a wholly-undiscovered line.** This differs from the existing "unconfirmed branch" `???` treatment (still used, unchanged, for a discovered-but-not-yet-evolved node within a line that is already showing) — discovery gates whether the *line* appears at all; confirmation gates what a *visible* node inside that line looks like.
- **v0.45.1 — line ordering.** The base line (`fromFormName: null`) always renders first among a root's lines, regardless of which form was discovered first or which order EVO_TREE happens to list the rows in. Previously unsorted (`Set` iteration order = data order), which meant a regional/alt form's row could render ahead of the base line purely because it appeared earlier in `evotree.js` — reported live as an Alolan line showing above the regular one even with the regular form long since owned.
- **v0.45.3 fix — a non-evolving form could be silently dropped from the line list entirely.** `formNames` (which lines to render) was derived only from which forms had an outgoing edge — but `allMembers` (from `getFamilyMembers()`) deliberately collapses a species' forms down to one representative row per dexId, so a form that never evolves contributes zero edges and, under the old logic, got zero lines: not gated by discovery, just never considered at all. Confirmed on Farfetch'd — base Farfetch'd never evolves (no edge from it), Galarian Farfetch'd does (→ Sirfetch'd); only the Galarian line ever rendered, and the base line — Farfetch'd itself — never appeared regardless of research state. A species with only one form, or where every form evolves, never hit this, which is why Ditto and Mew rendered correctly the whole time on the exact same code path. Fixed by deriving `formNames` from the real forms present in `POKEDEX_DATA` for that dexId, unioned with any form appearing in an edge (belt-and-suspenders) — a non-evolving form now gets its own single-node line exactly like any other terminal species.
- **Worked example — Slowpoke:** regular Slowpoke (Slowbro/Slowking) and Galarian Slowpoke (Galarica Cuff/Wreath branches) are two separate lines under the same species entry. Owning only regular Slowpoke shows one line (Slowbro/Slowking, with the usual `?`/`???` treatment for whichever hasn't been confirmed yet); the Galarian line doesn't appear until a Galarian Slowpoke is itself discovered by any means.
- **Official Pokédex mode is unchanged** — everything renders regardless of discovery, exactly as it already does for the confirmed/unconfirmed distinction elsewhere in the chain.
- Display-only for the edge-resolution half of this rule; the discovery-gating half needs the new per-form record above (`state.formsDiscovered`), incremented alongside every existing `dexHistory` increment site via one shared helper (`recordFormDiscovered()`) — not scattered across all 8 call sites individually.
- **Implementation Note:** form keys must be normalized through `getPokemonEntry(dexId, formName)` before comparison — Nidoran's rows carry non-null `formName` values (`"Female"`/`"Male"`) while its EVO_TREE edges use `fromFormName:null`, which is a pre-existing, unrelated quirk of that species' data and must not be disturbed by this rule; Nidoran's existing two-root rendering stays exactly as-is.

### Two-Word Label Line Break (SETTLED — v0.45.1/v0.45.2)
- Any label rendered in the chain visual that contains a space forces a line break at the **first** space, unconditionally — not CSS `max-width` auto-wrap, which only kicked in once a label happened to overflow its box and was inconsistent across labels and container widths. Applies to:
  - **Evolution method/item arrow labels** (`evoArrowHtml()`, `evoArrowDownLabeledHtml()`) via a shared `forceTwoLineLabel(label)` helper — `"Moon Stone"` → `Moon`/`Stone`, `"Lv 7"` → `Lv`/`7`, `"Friendship (Night)"` → `Friendship`/`(Night)`. A label with more than one space (e.g. the Tyrogue special-case `"Lv20 · A>D"`) still only breaks once, at the first space, giving exactly two lines rather than one per space.
  - **Form-name node annotations** (`evoNodeHtml()`) — `"Dugtrio (Alolan)"` → `Dugtrio`/`(Alolan)`. This one does **not** reuse `forceTwoLineLabel()` — inserted as a direct break between the species name and the `(Form)` parenthetical instead, since a species name can itself contain a space (`"Mr. Mime"`), and a first-space split would wrongly break the name itself before ever reaching the form annotation.
- Fixes a reported case where a long item name (`"Moon Stone"`) pushed a family line's total width over the container, wrapping the next node down onto its own visual row — the same problem that made `"#51 Dugtrio (Alolan)"` overflow its 52px node box, since that label also had `white-space:nowrap` forcing it onto one line with no forced break to fall back on.

### Evolution Item Display — Slug vs. Display Name (SETTLED — v0.45.2)
- `evotree.js`'s `evolveItem` values are a genuine mix: the ten Kanto-era species added in v0.45 (Rattata, Sandshrew, etc.) hold a typed display string (`"Fire Stone"`), while most pre-existing branched rows hold a raw PokéAPI-style slug (`"leaf-stone"`, `"up-grade"`, `"dawn-stone"`, etc.). These slugs are exact matches for real `itemId`s in `items.js` — `getItem()` resolves them correctly — but `evoMethodLabel()`'s `use-item` branch previously only ever tried `getItem()` for a *numeric* `e.item`, so a string slug fell straight through to raw, unformatted display (`"leaf-stone"` shown verbatim in-game instead of `"Leaf Stone"`).
- **Fix:** `getItem(e.item)` is tried first regardless of type; only a string with no matching `itemId` falls back to raw display (covers this version's own typed values, e.g. `"Fire Stone"`, which correctly aren't in `items.js` under that exact casing). Verified `"up-grade"` resolves to the real `"Up-Grade"` (preserves its legitimate hyphen) rather than a naive space-substitution guess.

### Duplicate Branch on Legacy `evolvesIntoId` (SETTLED — v0.35, scope narrowed by the per-form rule above)
- Whenever `getEvolutions(m.dexId)` returns any branch rows for a species, `EVO_TREE` is treated as the sole/authoritative edge source and the flat `evolvesIntoId` edge is skipped entirely for that species.
- **Implementation Note:** a species with both a legacy flat `evolvesIntoId` (`pokedex.js`) and `EVO_TREE` branch rows for the same dexId will draw the same evolution twice (plus any genuine additional branches) if both sources are counted — `EVO_TREE` must win outright, not merge, whenever it has any **same-form** rows for that species. As of v0.45 this comparison is scoped per `(dexId, formName)` — see the rule above — not per dexId alone.
- Display-only — `professorAutoTestEvolutions()` was never affected (already deduped via `alreadyConfirmed`). No SAVE_VERSION impact from this v0.35 rule itself (the v0.45 discovery-gating addition above is what carries the SAVE_VERSION bump).

### Branch Line-Break (SETTLED — v0.36, superseded v0.37)
- Any node with 2+ simultaneous confirmed branches (Slowpoke, Eevee, Poliwhirl, Gloom, etc.) renders as a vertical stack instead of one wrapped inline row: row 1 = the node; row 2 = each branch target with its normal right-arrow + method label, wrapping as needed. The `/` separator between simultaneous branches is removed. Applies uniformly and recursively to every branch point. Single-branch chains are unchanged. No SAVE_VERSION impact.
- **v0.37 correction (found via code review, not previously documented):** the down-arrow connecting row 1 to row 2 carries the method label *above* the arrow itself (`evoArrowDownLabeledHtml(label)`), not the plain unlabeled arrow this section originally described. The original `evoArrowDownHtml()` (v0.36, no label) is confirmed dead code — defined but never called anywhere in the file; `evoArrowDownLabeledHtml()` is the only variant actually used, at the single real call site.

### Method Label Sizing (SETTLED — v0.36)
- `evoArrowHtml()`'s method-label text: 7px → 10px, `white-space:nowrap` dropped in favor of a modest `max-width` so longer labels ("Dubious Disc," "Friendship (Night)") wrap to a second line — using the vertical space already sitting empty next to the 40px sprites. Sprite/species-name labels (8px) are unchanged. No SAVE_VERSION impact.

### Per-Form Species Detail Navigation (SETTLED — v0.36, NEW)
- New in-page-only state `dexSelectedFormName` (not persisted). Pokédex grid keeps one cell per dex # (dedup logic unchanged); species with multiple `POKEDEX_DATA` rows sharing a dexId get a form tab/toggle on their Species Detail page, hidden entirely for single-form species.
- Switching tabs re-renders stats/type/flavor/sprite via `getPokemonEntry(dexId, formName)`; caught-individuals list filters to the selected form tab.
- Evolution chain nodes gain a `data-formname` attribute alongside the existing `data-dexid`; `familyChainNodeClick()` now also sets `dexSelectedFormName`, so tapping an alt-form node navigates with the correct tab pre-selected.
- **Correction (v0.45.5 — this line was stale):** originally documented here as "research/ability/evolution data stays combined per dex # regardless of form tab (intentionally dexId-keyed, not form-keyed)." That was superseded by v0.45.4's Research Log — Per-Form Identity work and never updated to match — research/evolution data on this page is genuinely per-form-tab today (`getResearchKey(dexSelectedDexId, dexSelectedFormName)`, confirmed live in code), not combined. See "Research Log — Per-Form Identity" under Research & Pokédex for the actual current behavior.
- Default landing form via the main grid: base/null; in Your Pokédex the first form seen (v0.60, Only Forms You've Seen). No SAVE_VERSION impact.

### Form-Tab Button Wrapping (SETTLED — v0.45.6, NEW)
- The form-tab row (`renderDexDetail()`) used `display:flex` with `flex:1` on each button and no `flex-wrap` — fine for 2–4 forms, but a species with many forms (Unown's 28, Pikachu's cap/costume set) can't shrink buttons below their minimum content width, so the row overflowed the card's right edge instead of laying out within it.
- **Fix:** the row gains `flex-wrap:wrap`, and buttons drop `flex:1` in favor of a fixed minimum width (`flex:0 0 auto;min-width:32px`), so extra forms wrap onto additional lines instead of running off-card.
- Display-only — no functional change to tab selection or `dexSelectedFormName`. No SAVE_VERSION impact.

### Unconfirmed Predecessor via Breeding (SETTLED — v0.36, NEW)
- Previously, a root species only ever showed a "?" placeholder before it if a real (but unseen) predecessor row already existed in the data (e.g. Pichu for Pikachu, Munchlax for Snorlax) — species with no such row at all (fossils, etc.) showed nothing before them, silently assuming "confirmed no predecessor" from the mere absence of data.
- **New rule:** a structural root only renders with nothing before it once breeding has actually been tested on it. New persisted field `state.researchLog[dexId].breedingTested` (boolean, default `false`), set `true` in `collectDaycareSlot()` on any successful egg collection, keyed on the hatched species (`rec.resultDexId`) — one hatch confirms that lineage either way, regardless of outcome.
- Species with **no valid egg group at all** (`getEggGroups(dexId).length===0` — legendaries, etc.) auto-skip the placeholder — breeding is impossible for them, so there's nothing to test.
- Species that already have a real predecessor row in the data (Pichu, Munchlax) are unaffected by this — that's the separate, pre-existing, already-correct mechanism.
- No recursion: a revealed baby form (Pichu) is always treated as the true end of the line.
- Part of the SAVE_VERSION 22 → 23 bump (see Versioning, shared with "Research & Pokédex — Persistent Gender-Observation Tracking"). Migration: `breedingTested:false` defaulted on every existing research record — no backfill possible, starts false for everyone going forward.
- **Implementation Note:** the auto-skip condition (no valid egg group) must be checked via the same `isUndiscoveredOnly()` logic as breeding compatibility itself (see "Compatibility — Full Egg-Group Rules") — a separate/divergent check here can disagree with the actual breeding block and show the placeholder on species that are structurally unbreedable (Mewtwo was the case that surfaced this, v0.37).
- **Implementation Note:** a species that structurally can never produce itself as a breeding result must be explicitly excluded from this requirement, or the "confirm via breeding" prompt becomes permanently unsatisfiable. Ditto is the current example — two Ditto can't pair, and Ditto paired with anything else always produces the other parent's species — so the root `canBreed` check also excludes Ditto (`isDitto(root.dexId)`) alongside the egg-group/undiscovered-only exclusions (v0.38).
- **v0.45.3 fix — this placeholder also requires the root itself to already be discovered.** Previously it didn't check that at all, so an evolution confirmed without ever personally owning its pre-evolution (e.g. a branch confirmed via research testing, but the base species never actually caught) rendered two leading "?"s stacked — one asking "might there be an even earlier unknown ancestor?", immediately in front of the root's own placeholder box for being unseen itself. Asking about an ancestor of something not yet known to exist doesn't make sense; the root's own unseen-placeholder already is the correct single indicator. Reported live on Cubone (Marowak owned, base Cubone never personally caught, branch confirmed via testing) — confirmed fixed: the redundant leading placeholder no longer appears while the root is undiscovered, and correctly re-engages once it is.

---

## Shiny Symbol on Species (SETTLED — v0.23)

- New helper `hasLiveShiny(dexId)`: `state.dex.some(p => p.pokedexId === dexId && p.isShiny)`. Purely derived from existing state — no new field, no SAVE_VERSION impact.
- Reflects **currently held** shinies only — the badge disappears automatically if released or evolved past (individual re-evaluated live, not a permanent record).
- Applied in three places: Pokédex grid cells (`renderDexPokedexGrid()`), Family/Species-Detail evolution chain nodes (`evoNodeHtml()`, shared by both), and the Species Detail header (`renderDexDetail()`).

---

## Map System (SETTLED — v0.18 architecture)

- `renderMap()` reads node positions directly from `LOCATIONS` (via `getLocation()`, using the `mapCol`, `mapRow` fields) instead of the hardcoded `MAP_NODES` object — `MAP_NODES` is removed entirely
- Renders as an SVG using a **dynamic viewBox** computed from discovered node coordinates
- ViewBox is calculated from the min/max col/row of visible (discovered) nodes plus padding — never a fixed grid
- Only discovered locations with valid `mapCol`/`mapRow` are rendered
- Node color is derived via `getMapNodeStyle()`: locations with a `shopTier` render city-style (green), heal-only locations render town-style (red), everything else (routes, dungeons) renders route-style (blue)
- Connections between discovered locations are drawn as lines; free connections use solid blue. v0.56: a dungeon's floors share one dot, so lines join dots, not floors (see World Map Look → Dungeon dots); a connection a tunnel stands in for is not drawn as a line.
- **Gated (`requiresItem`) connections — per-aide, two lines (v0.45, doc corrected; supersedes v0.39.1 "most permissive" reading below):**
  - Two parallel dashed lines per gated connection, drawn with a small fixed pixel offset perpendicular to the connection — same fan-out approach as the existing same-location aide-marker offset (see Aide Roster & Hiring → Map). Carl Oak's line and Faraday's line, each **colored by that aide's own `trainerBag` only** — red (`#e63946`) if that specific aide doesn't own `requiresItem`, green (`#2ecc71`) once they do (v0.53: for a two-item gate, green only once the aide owns every item — `aideOwnsGate()` uses `hasGateItems()`). No cross-aide check. `state.trainerUnlocks` — a dead stub from v0.19 that was never wired up (see Resolved Bug Index) — is removed from this check entirely; it was already inert.
  - **Orientation, derived from the connection's own geometry, not hardcoded per connection:** horizontal connection → Carl Oak's line on top, Faraday's on bottom. Vertical connection → Carl Oak's line on the left, Faraday's on the right. Diagonal connection → Carl Oak's line on the upper-left side of the pair, Faraday's on the lower-right.
  - **Before a second aide is hired:** a single centered dashed line, styled and positioned exactly as a gated connection rendered pre-v0.45 — no empty second slot is reserved or implied.
  - Ungated connections are unaffected — one solid blue line regardless of aide count.
  - **v0.56:** each dashed line gets a faded grey outline underneath (see World Map Look).
  - Re-evaluated on every `renderMap()` call, same as before; in practice one-directional per aide (red→green only) since every gating item in the data is permanent once acquired.
  - **Cross-region stub lines (v0.45):** see "Region Tabs" below — a connection whose target lies in a different region (or lacks map coordinates) draws as a truncated stub rather than a full line to a destination node, using this same per-aide red/green coloring.
- *(Pre-v0.45, for reference: connections were colored by "any aide owns it" — `state.aides.some(a=>a.trainerBag[requiresItem]>0) || state.trainerUnlocks[requiresItem]` — a most-permissive/informative-for-a-shared-map reading. Superseded because `buildTravelPath()`/`getReachableDiscoveredLocations()` have always gated actual travel per-aide, so the shared line was cosmetically optimistic about what a specific aide could actually do.)*
- Clicking a location node calls `selectMapLocation(locId)` → updates `mapSelectedLoc`, re-renders map, then calls `showMapDetail(locId)`
- The map tab triggers `renderMap()` on switch

### Label Positioning (SETTLED — v0.22)
- `renderMap()` label y-offset is column-parity staggered to prevent adjacent-column label overlap: even `mapCol` → `y+26` (unchanged), odd `mapCol` → `y+38` (12px extra stagger).
- No connector/leader line between node and label — straight vertical offset only.
- Pixel value is a tuned starting point, not a hard constant — adjust if visual review calls for it.
- v0.56: a dot on a half square (e.g. col 111.5) counts as odd (`y+38`).
- **v0.59:** a full shop's name is 7 lower (its ring is bigger). A place with `"labelSide": "right"` has its name beside the dot (`x+20`, `y+4`) instead of below; the only one so far is Hoenn's Safari Zone Gate.

### Map Detail Panel — Encounter Display (SETTLED — v0.19 update pending)
- `showMapDetail()` currently shows: location name, region, heal status, shop tier, whether Carl is currently there, and a full encounter panel with 48px sprites, level ranges, encounter method, percentage bars, and seen count
- **Percentages (v0.56.8, Jack):** Observed Encounters uses the same text rule as Encountered At (`formatEncounterPct()`): whole numbers from 1% up, one non-zero digit under 1% (14 of 10,500 → 0.1%), so anything seen never shows 0%. Was rounded to whole numbers. This is the share of what's been **seen** there, not the table's odds. The bar uses the exact share.
- **v0.19 update:** change `(N seen)` display to `(N seen, M caught)` per species per location
- This requires a **schema change** to `state.locationEncounterLog`: currently a flat count `{[dexId]: N}` per location — must become `{[dexId]: {seen: N, caught: M}}` per location
- Currently `gameTick()` writes to the log when an encounter appears ("seen") and `catchPokemon()` also writes to the same counter ("caught") — these must be separated into distinct `seen` and `caught` keys
- SAVE_VERSION bump to 12 required; migration: treat all existing flat counts as `seen`, initialize `caught: 0`

### Encounter Log — `state.locationEncounterLog` (SETTLED)
- Every encounter (online or offline) must be written to `state.locationEncounterLog[locationId][dexId]`
- The key is always an **integer** `dexId` — use `parseInt()` on the dexId
- **Online path**: `gameTick()` increments `seen` at the moment an encounter appears; `catchPokemon()` increments `caught` on a successful catch
- **Offline path**: `processOfflineTime()` increments `seen` for every simulated encounter, `caught` for every simulated catch
- **Implementation Note (v0.56.8):** a live encounter spans two ticks (appears, then resolves), and a time-away catch-up can run in between and move the aide. The encounter therefore carries where it appeared (`currentEncounter.seenAt`, set beside the `seen` write), and both live catch writes (`catchPokemon()` and the shiny auto-catch) log `caught` there, never at `aide.currentLocation`. `currentEncounter` isn't saved, so no save change. Entries mislogged before v0.56.8 are left as they are.

### Missing-Item Gates in Map Detail Panel (SETTLED — v0.43)
`showMapDetail()` uses a `getMissingItemGatesForLocation(locId)` helper — scans `CONNECTIONS_DATA` for any row touching `locId` where `requiresItem` is set and the same `gatedOwned` ownership check `renderMap()`'s line-coloring already uses evaluates false. Renders one `🔒 Requires: {getItem(itemId).name}` line per missing item (v0.53: each item of a two-item gate that no aide owns gets its own line), listed regardless of whether another already-open connection also reaches the node. Direct connections only, matching the map's existing line-coloring scope, not a full path trace.

### Locks, Label Size and "Coming Later" Notes (SETTLED — v0.57, NEW)
- **Gate lines:** a locked line gets a small lock mark (with two aides, a third and two thirds of the way along); an open one has none. Colors and dashes stay. With two aides, each line gets its own mark.
- **Map labels:** 9 → 11 px, checked with phone-width screenshots of the crowded areas; the stagger distances didn't need to change.
- **"Coming later" notes.** A `note` field in `locations.js`, shown in the map's detail panel and the mission screen, for Battle Frontier, Pokéathlon Dome and Trainer Tower.
- ~~Known gap: the green/red rings on towns and cities have the same color problem as the lines had.~~ **Fixed v0.59** (Map Rings and Legend).

### Map Rings and Legend (v0.59, approved by Jack from a preview)
- **Rings tell places apart by shape as well as color:**

| Place | Ring |
|---|---|
| Full shop, heals | green, **double** (a second ring outside, r 20.5) |
| Basic shop, heals | green, single |
| Heals only | red, **dotted** |
| Everywhere else | blue, single |
| Selected | gold; a full shop keeps both rings, a heal-only place becomes solid |

- **Numbers:** dot r 14; ring width 3 (was 2), selected 3.5. Double: outer ring r 20.5, width 3, filled `#0a1626`. Dotted: `stroke-dasharray` 0.1 6.27, width 4.4, round caps. A full shop's name sits 7 lower to clear the outer ring.
- **The mission list's borders match:** double, solid and dotted, same colors (Mission Modal — Location Markers to Match Map).
- **Legend:** top left of the map, over it. Rows: Full shop, heals · Basic shop, heals · Heals only · Everywhere else · Selected · Item needed: have it (dashed green line) · Item needed: missing (dashed red line and lock) · Ferry (dashed blue line).
- Tapping "Legend" closes or opens it. **It starts open and then stays how the player left it,** saved on the device, not in the save file.
- Like every map color, these are fixed, never theme colors.

### Aide Pins and Jump Buttons (v0.60, Jack)
- **Pins:** each aide is a colored pin pointing at its dot, with its emoji inside: 34 px at every zoom, drawn over the map (`#map-pins`), not in it. Two aides on one dot stand side by side. Pins don't take taps, so the dot under one still works.
- **Colors** (fixed, like every map color): `#ff9f43` orange for the first aide, `#ff6bd6` pink for the second; the next ones are in `AIDE_PIN_COLORS`.
- **Jump buttons:** one round 42 px button per aide, side by side at the top right, same colors. A tap centers the map on that aide, zoomed in enough to read names, or the current zoom if that's closer.
- They replace the small emoji inside the dot. An aide on a hidden half or a floor shows at the place's dot, as before.

### Fixed Palette Restoration (SETTLED — v0.36, reverses part of v0.35 theming)
- `MAP_COLORS` and all map rendering colors are fixed constants, joining type colors, HP bars, success-green, and currency-gold — see "Fixed Constants" list in Theming System.
- Node fill: uniform bright navy (`#22406b`) for all location types — type is conveyed by the stroke ring alone (green/red/blue). Current-location fill: `#245a8a`.
- Labels: uniform bright near-white (`#f0f0f0`) for all locations. Current-location label stays gold (`#f4d03f`) — state indicator, not type indicator.
- Selected-node ring: fixed gold (`#f4d03f`) — never tied to the theme's Accent color.
- Default connector lines: fixed `#4a5a6a`. Gated/purple dashed lines unchanged.
- Node size (r=14) and label font (9px, 11px since v0.57) unchanged — map is adaptive/zoomable. Ring widths and shapes: Map Rings and Legend (v0.59). No SAVE_VERSION impact.
- **Implementation Note:** see Theming System's "Fixed Constants" section for the general rule this follows (any new subsystem's colors must be added to that list explicitly, or a theme sweep will silently absorb them) — this section is the specific incident that established the rule.

### Gym Badge Display — Map Node & Detail Panel (SETTLED — v0.41, NEW)
- **Map node label:** any discovered location with a gym (`getGymTrainerIdsAtLocation(locId).length>0`) renders a small (~10px) badge-sprite `<image>` next to its name label in `renderMap()`. Uses the existing `BADGE_SPRITE_MAP` lookup (same source as the Aide Panel badge sprites — see "Aide Panel — Badge Sprite Display"), with the same 🏆 emoji fallback for the Champion Badge (no real sprite exists for it). Shown **regardless of whether the gym is currently accessible** — confirmed: a discovered gym location always shows its badge icon, even if the player hasn't unlocked it yet (e.g. a high-badge-count gym).
- **Map detail panel (`showMapDetail()`):** for any location with a gym, adds a block under the location name/region showing the badge sprite (or 🏆 fallback), the badge's display name (`getItem(badgeItemId).name`), and one line per aide reading `<emoji> <name>: Tier <highest cleared>` — sourced from the existing `aide.gymProgress[trainerId]` tracker (see "Gym / Trainer Battle System — Progress Tracking"), or "Not yet challenged" if that aide has no entry for this trainer yet. Same accessibility-independent display rule as the map node icon above.
- No new state — reuses `BADGE_SPRITE_MAP`, `getItem()`, `getGymTrainerIdsAtLocation()`, and each aide's existing `gymProgress` field verbatim. No `SAVE_VERSION` impact.

### Map Zoom & Pan (SETTLED — v0.45, NEW)
- Zoom/pan is layered on top of the existing auto-fit `viewBox` computation — `renderMap()` still computes the fit-all `viewBox` exactly as before; a separate scale+translate transform is applied on top of that base, scoped entirely to `#map-container`/`#map-svg`. No other panel (header, tab bar, `#map-detail`) is touched by this feature.
- **Gestures:** pinch-to-zoom and one-finger drag-to-pan on touch; scroll-wheel (and trackpad-pinch, reported by browsers as `wheel`+`ctrlKey`) to zoom, click-drag to pan, on desktop. Both sets attach to `#map-container` only.
- **Bounds:** minimum zoom = the current fit-all (can't zoom out past the whole discovered region's extent). Maximum zoom: see Full World Map → Zoom limit (it was 6× fit-all in v0.45).
- **Reset triggers (three, all snap to fit-all — no zoom state is ever preserved across these):**
  1. Leaving and re-entering the Map tab.
  2. Any `renderMap()` redraw triggered by a newly discovered location.
  3. Switching region tabs (see "Region Tabs" below).
  - v0.54: these now re-fit to the chosen region (see Full World Map); every other redraw keeps the current zoom/pan.
- **Hit-testing unaffected:** `handleMapClick(event)` and node click targets resolve correctly at any zoom level — the transform applies to the SVG's coordinate space; existing element coordinates and click handlers need no change.
- Display/interaction-only — no `state` schema change, no SAVE_VERSION impact.

### Full World Map (SETTLED — v0.54, NEW; supersedes Region Tabs' per-region scoping and stubs)
- **The map always draws every discovered place from every region** on the shared grid; the fit-all view is the whole discovered world.
- **Region buttons** (one per region, auto-derived from `LOCATIONS` as before, plus **All**) zoom and pan to fit that region's discovered places. Opening the map shows the selected aide's region. An undiscovered region's button stays grayed out. A newly discovered place, a region switch or re-entering the tab redraws and re-fits the chosen view.
- **Labels thin out when zoomed far:** below 1.6× the fit-all scale only town labels (places that heal) show — plus the place an aide is standing and the selected place; zoom in and every label returns. A gym badge icon follows its label.
- **The view is kept across other redraws** (an aide arriving, tapping a place) — only the three re-fit triggers above reset it. Before v0.54 every redraw snapped back to fit-all.
- **Cross-region links are real lines** (Route 23 ↔ Routes 26/28). The edge stubs are gone.
- **Ship connections are not drawn as lines.** Instead the map draws dashed sea lanes, hand-placed in `connections.js` (`MAP_SEA_LANES`). A lane piece shows once some ship connection that uses it has both ends discovered. Lanes are one sea-blue color — the S.S. Ticket gate is still enforced, but not colored per aide. The lanes are the player's picture, not the calculation path (see Ships).
- **v0.56 lanes (redrawn for the new map):** every piece is straight or at 45° and none crosses land. From the S.S. Anne west across Vermilion's bay, out its southwest opening, south past Cinnabar, then one trunk down through Sevii with a short branch to each island's dock (One, Two, Three Isle Port, Four, Five, Six, Seven). The S.S. Aqua lane runs from Olivine's pier down the Route 40/41 strait, along the sea south of Johto, and joins the trunk south of Cinnabar.
- **Zoom limit (v0.59, Jack: "it can be hard to read"):** set by text size, not by a fixed multiple. You can zoom in until place names are about **15 pixels** tall on screen, and never less than 8×. At the old 8× they were about 7 pixels on an iPhone, and every new region would have made them smaller. On today's map that's about 16×. History: 6× (v0.45), 8× (v0.54). Check the land's sharpness and `tools/map_speed.py` at the new limit.
- **Region buttons (v0.59, Jack):** the names sit in the middle of their buttons, so one-line names line up with "Sevii Islands". The LOG tab's label lines up with the other three tabs.
- Display only — no `state` change.

### Region Tabs (SETTLED — v0.45, NEW; per-region scoping and edge stubs superseded v0.54 — see Full World Map)
- **Motivation:** `renderMap()`'s viewBox auto-fit previously spanned every discovered location regardless of `region` (a field that already existed on `LOCATIONS` but was previously display-only, shown in `showMapDetail()` and nowhere else). Once Sevii Islands locations receive real `mapCol`/`mapRow` values, a single shared grid would stretch across two geographically separate landmasses — the Kanto view would distort to accommodate Sevii coordinates far outside its own extent.
- **Tabs are auto-derived, never hardcoded:** one tab per distinct `region` value present in `LOCATIONS`, ordered by first appearance in that file. A future third region needs a data change only — no code change.
- **Enabled/disabled:** a tab is enabled once `state.discoveredLocations` contains at least one location in that region; otherwise it renders grayed out and non-interactive. Tabs for every region always render, discovered or not.
- **Default tab on opening Map:** whichever region contains the most recently active aide's current location; falls back to the first tab (by file order) if that can't be determined (e.g. immediately post-load).
- **Per-region viewBox scoping:** `renderMap()`'s min/max col/row computation filters `visibleKeys` to the active tab's `region` before computing the fit-all extent — this is the actual fix for the cross-region-stretch problem above. Sevii's grid never factors into Kanto's fit, and vice versa.
- **Cross-region connections draw as edge stubs, not dropped:** previously, a connection whose target lacked `mapCol`/`mapRow` (Sevii's current state) was silently skipped by the existing "both endpoints must have coordinates" guard. As of v0.45, a connection whose two discovered endpoints sit in **different regions** — or whose target has no map coordinates yet — draws as a short dotted stub extending from the source node past the current grid's edge, in the direction away from the grid's geometric center (computed from the grid extent, not hardcoded per connection — this naturally points the S.S. Anne stub "south," since Vermillion City/S.S. Anne already sit near the bottom of Kanto's current extent, without that direction being special-cased). No destination node is drawn. Colored red/green by the same live per-aide ownership check as any other gated connection (see Map System → Connections). This rule is symmetric — Sevii's own map will show a matching stub back toward Kanto once Sevii's grid has real coordinates.
- **Worked example — S.S. Anne:** `sSAnne → oneIsland` (gated on `sSTicket`) is the first connection this applies to. `sSAnne` is a real, positioned Kanto node; `oneIsland` (Sevii Islands) currently has `mapCol`/`mapRow` both `null`. Before v0.45 this edge was invisible. As of v0.45 it renders as a red/green dotted stub trailing off the bottom of the Kanto map.
- **Data note (not a code gap):** six locations (Two Island, Cape Brink, Three Isle Port, Three Island, Bond Bridge, Berry Forest) carry `region: null` in the live data as of v0.45 — they belong to no tab until tagged. Flagged under Outstanding Data Tasks below; does not block this feature, since the tab system degrades gracefully (a `null`-region location is simply unreachable via any tab until tagged).
- No `state` schema change — `region` already existed on location data; this is new read-side logic only. No SAVE_VERSION impact.

---

### World Map Look — Terrain, Fog of War, Dungeon Dots (SETTLED — v0.56, NEW)
Built for Kanto, Johto and the Sevii Islands from previews Jack approved region by region (Dec 2026). The drawing is generated offline from those previews, not hand-edited in the repo.

**Art file — `mapart.js` (new, v0.56).** Generated by the map build (Python + shapely, from the approved preview scripts); regenerate it whenever a dot moves or a region is added. One global, `MAP_ART`, in grid units (1 = one map square, the same units as `mapCol`/`mapRow`) — its fields are listed below.

**Map build — `tools/map_build.py` (v0.56).** Run `python3 tools/map_build.py` (needs `pip install shapely`) to rewrite `mapart.js`. **From v0.58 the land comes from `tools/world_map.py`,** which map_build.py runs itself; map_build.py adds the roads, bridges, towns, tunnels and dungeon groups. Inputs are the repo's own data: dot positions (`mapCol`/`mapRow`) and names from `locations.js`, links from `connections.js`, sea lanes from `MAP_SEA_LANES`. The land itself (coasts, mountains, forests, rivers) and its colours are in `world_map.py`; the dungeon groups and the tunnels are in `map_build.py`. It prints a problem line for a land dot too close to water, a sea dot on land or a sea lane crossing land, and lists the roads drawn as bridges. `--ships` (also needs `numpy`) prints the sailing-time table (see Ships) and any `connections.js` travel time that differs; it doesn't edit `connections.js`. Same inputs give the same file, byte for byte.
- **To move a dot:** change its `mapCol`/`mapRow` in `locations.js`, rerun, check the problem lines.
- **To add a dungeon or a region:** add its floors to the script's group lists and its land shapes to `world_map.py`, rerun, then preview before shipping (New Region Checklist).

**`MAP_ART` fields:**
- `terrain` — SVG markup for sea, shallow water, coasts, beaches, rivers and lakes, land, forests, mountains, Mt. Silver's snow and Icefall Cave's ice.
- `outline` — coast and mountain-edge lines, used only just past the fog's edge.
- `edges` — per connection, keyed `"<idA>|<idB>"` (the two map dots' ids, sorted): the road and bridge paths drawn for it.
- `places` — per place: town squares (places that heal and have a shop) and the 12 Johto Safari Zone tiles.
- `tunnels` — `{name, ends:[idA,idB], points:[[col,row],…], replaces:[connection keys]}`: Underground Path (×2), Diglett's Cave, Union Cave ↔ Ruins of Alph (from v0.59 the link's cave end is `unionCaveB1FN`; it looks the same). Drawn dotted.
- `groups` — the dungeon dots (see Dungeon dots below).
- `bounds` — `[col, row, width, height]` of the map's rectangle. **v0.56.1 (Jack):** the rectangle is fixed around the whole world, **5 squares past the furthest places** in each direction (west: Johto's Safari Zone, east: Three Island, north: Lake of Rage, south: Tanoby's chambers) — `[74, 83, 56, 46.5]` until v0.57. **v0.58: `[57.5, 83, 72.5, 50.5]`,** set in `tools/map_build.py`: 5 squares past Hoenn in the west, and far enough south to show Faraway Island whole. The sea background (`#2aa6c8`) is the first thing in `terrain` and fills it; nothing is drawn outside it. (v0.56 used a fixed `[68, 78, 72, 56]` box.)
- Kept under about 1 MB (repeated tree and peak marks reuse one shape each).

**How the map draws (bottom to top):** sea background → terrain (inside the fog) → faint outlines (within half a square past the fog) → roads, bridges, town squares, Safari tiles and tunnels for discovered things → sea lanes → connection lines → dots, labels, aide markers. All art colors are fixed constants (see Theming → Fixed Constants).

**Drawn as a picture (v0.56.1 — speed, Jack):** v0.56 drew the land as ~6,600 separate SVG shapes under two blurred masks and redrew all of them on every frame of a drag (measured ~200 ms a frame, about 5 frames a second, against 17 ms for the v0.55 map). From v0.56.1:
- **Requirement:** the map pans and zooms as smoothly as the v0.55 map (checked by measuring frame time against v0.55 before each delivery that touches the map).
- Everything up to the tunnels (sea, terrain, fog, outlines, roads, towns, Safari tiles, tunnels) is one **picture** — an HTML canvas under the SVG, moved and scaled with CSS transforms in step with the map's zoom and pan. Sea lanes, connection lines, dots, labels and aide markers stay in the SVG, exactly as before; taps work unchanged.
- The terrain and outlines are drawn into the picture **once per session**, at 32 pixels per square, the first time the map opens (shortly after the dots appear). A new discovery only re-applies the fog and the roads, which is quick.
- **Sharpen when you stop (Jack):** a moment (about ¼ s) after zooming or panning stops, if the screen shows more detail than the picture holds, the area on screen (plus a margin) is drawn again at screen resolution and laid over the picture. It stays while you keep panning and is redrawn after the next stop at a new zoom, or after a new discovery.
- **Kept lined up (v0.56.2):** the picture is re-measured whenever the map area changes size — a `ResizeObserver` on the map SVG, with the window `resize` event as a fallback — not only on a redraw. The place panel under the map opening, closing or changing height (tapping a place, Day Care refreshes, the floor list) changes the map's height; the SVG re-fits by itself, so the picture has to follow.
- A browser with no 2D canvas (headless test browsers) draws no land — dots and lines only, like v0.55.

**Look (as approved):**
- Flat world-map style. Mountains build in height: small at a range's edge, bigger toward its middle. Mt. Silver rises out of the shared Kanto–Johto range as one snowy summit, north and a little west of Indigo Plateau. Mt. Ember is an ordinary (dormant) mountain. Icefall Cave sits in an ice cliff.
- Rivers join the sea seamlessly. Forests are plain green, except the woods from the Bell Tower to Lake of Rage, which fade from fall colors (Bell Tower) to green (Lake of Rage).
- Towns get a small square of buildings. Johto's Safari Zone is 12 fenced square tiles, one landscape each.
- **Labels get a dark outline** (`#14324a`, 3 px, drawn under the text) so they read on land.
- **Dashed gate lines get a faded grey outline underneath** (`#3b4752`, 50% opacity, 4.5 px, round ends) so the green/red dashes read on any background. Colors and per-aide rules are unchanged.

**Discovered only (Jack):** the map still shows only discovered dots and connection lines, exactly as before. The drawn roads and bridges for a connection appear once both of its map dots are discovered; a town square or Safari tile once its place is discovered; a tunnel once both its ends are discovered. Only the land itself (sea, coast, mountains, forests, rivers) shows ahead of discovery, through the fog.

**Fog of war (v0.56.1 rule — Jack, "B: nearest place"):**
- **A patch of the map shows once the place nearest to it is discovered.** "Nearest" is over every place with a dot, discovered or not. So dark stays only around places you haven't found yet; land or sea between discovered places clears, all the way to the rectangle's edge. Discover everything and the whole rectangle shows, with no fog.
- **Lines and ferry lanes count as discovered:** each discovered connection line and each sea-lane piece the map draws also clears a band 0.55 squares either side of it.
- The edge is soft (blurred). **v0.56.2 (Jack):** for **half a square** past it the `outline` lines show at **30%** (half of v0.56's 60%); beyond that, nothing. (With the nearest-place rule many dark patches are narrow wedges, and v0.56's one-square band showed outlines across most of them, like seepage.) Zooming out never reveals more.
- Worked out in plain JavaScript whenever the shown dots, lines or lanes change, on a grid of 8 cells per square over the rectangle; unchanged discovery reuses the last result. Then combined into the picture (see Drawn as a picture).
- *History:* v0.56 showed land within 2 squares of a discovered dot (only the part nearer to it than to any other dot) and cleared only pockets cut off from the edge of the drawing, so the sea around the Sevii Islands never cleared. For v0.56.1 Jack compared that "connected area" rule (A — one undiscovered place kept the whole open sea dark) with this one (B) side by side and chose B. A new save looks about the same under both.

**Dungeon dots (v0.56):** a dungeon is one dot. Its floors stay separate places for everything else — encounters, travel, missions, discovery, Wander, the encounter log — only the map groups them.
- `MAP_ART.groups[<dotId>] = {label, floors:[[placeId, floorLabel], …]}`. The dot is drawn at the group dot's own `mapCol`/`mapRow` with `label` as its name; member floors have `mapCol`/`mapRow` `null` in `locations.js`.
- A group dot shows once the dot's place or any floor is discovered.
- Lines: a connection is drawn between the two dots its ends belong to; a connection inside one dungeon isn't drawn. If several connections join the same two dots, one line is drawn: solid if any of them is ungated, otherwise gated, and an aide's line is green if that aide can use any of them. **As built:** each place-to-place link counts once, and its first direction in `connections.js` decides whether it is gated — exactly as the map always drew one-way gates (e.g. Route 10 North → Rock Tunnel stays dashed). No dot pair in today's data merges more than one link; the rule is there for future dungeons.
- An aide on any floor shows on the dungeon dot, and the dot's label names the floor while an aide is on it ("Silph Co · 7F"; two aides on different floors: "Silph Co · 3F, 7F"). Tapping the dot opens a floor list (name, number of floors, one row per floor, "🧑‍🔬 <aide> here" on the floor an aide is on); tapping a floor opens that floor's usual detail panel with a "‹ All floors" link back. **As built:** only discovered floors get a row (the map never shows undiscovered places); the count reads "11 floors" once all are found, otherwise "3 of 11 floors found".
- **v0.58: 32 groups** — the 21 below, Bell Tower (3), and Hoenn's ten (listed in Hoenn Region → Map). **v0.59:** still 32, and the floor lists don't grow: hidden halves aren't rows (Hidden Halves). Union Cave goes from 4 rows to 3.
- The first 21: Kanto — Silph Co (11 floors), Seafoam Islands (9), Pokémon Tower (7), Rock Tunnel (5), Pokémon Mansion (4), Mt. Moon (3), Cerulean Cave (3), Victory Road (3), Diglett's Cave (3); Johto — Mt. Silver (9: Outside, Mountainside, 1F, 1F Top, 2F, 3F, 4F, Top, Summit), Whirl Islands (5), Union Cave (4), Mt. Mortar (4), Ice Path (4), Cliff Cave (3), Team Rocket HQ (3), Slowpoke Well (2), Dark Cave (2); Sevii — Mt. Ember (11: Outside, Summit Path 1F–3F, Summit, Ruby Path 1F, B1F–B5F), Icefall Cave (4), Lost Cave (2). The Kanto and Johto Safari Zones are not dungeons and keep a dot per area. Underground Path 5–8 have no dot; the tunnels stand in for them. **As built:** an aide passing through an Underground Path isn't shown on the map until it comes out (they have no encounters, so nobody researches there). The Ruins of Alph ↔ Union Cave link needs Surf; its tunnel is drawn dotted like the others (no red/green line), and the 🔒 Surf line still shows in both places' panels while no aide has Surf.

**Dot placement rules (Jack, for every region):**
- Dots sit on whole or half squares. A quarter square only to centre a dot on a straight run that has no other bend.
- Links run horizontal, vertical or at exactly 45° — a strong preference, not absolute (kept as exceptions: Route 45 ↔ Route 46, Tanoby's chambers, the Diglett's Cave links). Never a near-miss angle (a line a few degrees off straight reads as a mistake).
- A dot centred on its stretch of route; dungeon dots sit on their mountain or island.
- Placement follows the games: town maps for arrangement, stitched in-game maps for relative position, then nudged to fit the grid.

**Region notes (as built):**
- **Kanto:** the B5 layout (dots moved and centred), Route 12 as the offshore Silence Bridge, Cycling Road an L-shaped bridge onto the Route 18 peninsula, Pallet on a peninsula, Route 3 in a valley under a southern ridge, the Underground Paths and Diglett's Cave (stair-stepped) as dotted tunnels, Cerulean Cave at a river mouth, Seafoam as two islands.
- **Johto:** Crystal's town map and the HG/SS world, matched to Jack's poster and a stitched in-game map. Mt. Silver north of Indigo; Mt. Mortar between Ecruteak and Mahogany; Lake of Rage at the top of the Route 43 valley; Mahogany and Blackthorn in valleys along the roads; Route 45 a trail with a stream from Blackthorn's pond down to a pond by Route 46; mountains from Mt. Mortar south through Dark Cave and from Mt. Silver to the coast; Cherrygrove Bay; Cianwood's island to the west with the Safari Zone on its north side and cliffs on its south; Olivine level with Violet. Mt. Silver's dot sits at its foot, straight above Route 28. Blackthorn stays level with Route 44 (town map) and Ilex Forest beside Azalea (Jack).
- **Sevii Islands:** arranged as FireRed's Town Map (Islands 1–3 across the top, 4–5 in the middle, 6–7 at the bottom); island shapes from the games' own maps stitched together. Berry Forest is the wooded island at Bond Bridge's west end. Tanoby's seven chambers keep the original layout (two beside Tanoby Ruins, five in a row below). Navel Rock and Birth Island are not in PokeProf and are not drawn.

#### Later — not in v0.56
- ~~**Big region names**~~ — **v0.59**, see Region Names below. They were due with Hoenn in v0.58 and were missed.
- ~~**Condensed All view**~~ — **done for the regions in the game (v0.58):** they share the World Plan's layout. New regions join it as they're built.
- **New Region Checklist link:** when a region is built, its terrain drawing (and fog) is part of "Map" on the checklist.

#### Region Names (v0.59, approved by Jack from a preview)
- KANTO, JOHTO, HOENN and SEVII ISLANDS (two lines) across the land in the All view, white with a dark outline, **under** the dots. They never take taps.
- **Fade:** full strength up to 1.1× zoom, gone by 1.7× (strongest opacity 0.92). A region's own view starts past that, so none show there.
- A name shows only once its region is discovered.
- **Position (column, row, size in map units):** KANTO 116.5, 96.6, 210 · JOHTO 95.6, 95.4, 230 · HOENN 72.2, 115.4, 230 · SEVII 117.6, 115.2, 165 · ISLANDS 117.6, 117.9, 165. Bold Arial/Helvetica, letter spacing 12% and outline 16% of the size.
- **New regions:** pick a position, and show Jack a picture.

#### World Plan (layout and land style approved by Jack, Dec 26, 2026; Kanto, Johto, Sevii and Hoenn are in the game from v0.58, the rest is a picture only)
Where every region goes and how the land is drawn. `python3 tools/world_map.py OUT.png` draws it (`--no-names` for the land alone; `--game` for the game's format). It replaces the Dec 5, 2026 plan, which followed Jack's first fan world map.

**Arrangement.** From a later fan map Jack picked (Mossen1998's world map, updated to 2023's Kitakami), used **for arrangement only**; the land itself is our own drawing. Three changes to it:
1. The **Crown Tundra** is on Galar's south end (that map had it in the north; Postwick is north of it in the game).
2. **Blueberry Academy** is added, in the sea off Unova.
3. An **open sea channel** separates Johto from Unova, so it never looks like you can walk between them.

Also different from that map, and accepted with the plan: Hoenn stays southwest of Johto (the map has it due south), Alola keeps Sun/Moon's own island arrangement instead of a long chain, and Galar and Alola are pulled closer so there's less empty sea.

| Region | Where | Columns | Rows | Status |
|---|---|---|---|---|
| Kanto, Johto, Sevii Islands | unchanged | 74–130 | 83–129.5 | Built |
| Hoenn | southwest of Johto, by sea | 61–98 | 104–126 | Built v0.58 (Hoenn Region → Map) |
| Sinnoh | north of Kitakami, by sea; Battle Zone island northeast | 89–136 | 35–66 | Later (after Hoenn) |
| Kitakami | the land north of Johto and Kanto | 73–125 | 67–88 | Later |
| Kalos, Paldea, Unova | one western continent: Kalos north, Paldea west, Unova south | 2–71 | 55–127 | Later |
| Blueberry Academy | sea south of Unova | 56 | 125 | Later |
| Galar + Crown Tundra | island in the far northwest | -1–17 | 36–76 | Later |
| Isle of Armor | off Galar's east coast | 17–23 | 53–59 | Later |
| Alola | due east of Kanto | 136–163 | 79–103 | Later |
| Winds and Waves (2027 games) | open sea kept free, southwest | 7–38 | 129–139 | Unknown region |

Positions are the rough outlines in the tool; real coasts vary by about a square.

**Scenery only — drawn, with no places or routes:** Orre (west of Unova), Fiore (southwest Sinnoh), Almia (southeast Sinnoh) and Faraway Island (south of the map, around 102, 131).

**Not drawn:** Oblivia, Pasio, Tumblecube Island, Aeos Island and every other standalone spin-off island. **Hisui** is Sinnoh in the past, so it isn't on the map (it may come later as its own content). Not from any game, so also left out: Orange Islands, Decolore Islands, Pokélantis, Holon, Guyana, "Tokyo City".

**Rules**
- **Which regions:** every mainline region and its DLC. A region that can never be played is drawn as plain land only if it's part of a bigger landmass; a standalone island isn't drawn. Faraway Island is Jack's exception.
- **Hoenn is reached by sea** through the strait between it and Johto. The S.S. Aqua lane (`MAP_SEA_LANES`) stays as built.
- **Placing something new:** game hints first, real-world inspiration otherwise (Bulbapedia's real-world maps).

**Land style** (why: the first draft's smooth outlines with mountains and lakes dropped on top didn't look believable)
- **Coasts** have bays, capes, inlets and small offshore islands. No long straight or perfectly round edges.
- **Mountains are ranges, not patches.** They run on from one region to the next: Kalos → Paldea, Kalos → Unova → Orre, and Kitakami → Mt. Silver → Johto. Each has foothills, a body and higher peaks.
- **Rivers** start in the hills, join, and run downhill to the sea.
- **Rivers and lakes are cut into the land, never painted on top** (Dec 29, 2026). They share the sea's colours and open out at the mouth, and sand stops there. Painted on top, they left a blunt end and a different blue at every river mouth.
- **Check every new region's coast against its official map** before showing it, islands included (Dec 29, 2026: a real island off Slateport was nearly removed as a mistake).
- **Climate changes gradually:** snow in the far north and on high peaks; desert fading through dry grass to green; woods in patches that thin out at the edge.
- **Sea:** shallows around land, deeper water between regions.
- **Places come first.** Beside a place or road the land is held still. No place, road or ship lane has moved, no new island sits on a ship lane, and Mt. Silver, Icefall Cave and the autumn woods keep their look.
- Colours are the live map's own, plus a few in-between shades.

**Land review (Dec 29, 2026, Jack; labelled close-ups of all four regions).** No dot, link or ship lane moved.
- **Hoenn:** the island off Slateport, east of Route 110, is real (it's on the official map) and now has that map's shape and place. The bay between Routes 103 and 110 sits on the road, so Surf makes sense there. Route 119's river runs beside the road to the sea at Route 118. Sootopolis's lagoon is a round lake. Mt. Pyre is its own island.
- **Kanto and Johto:** the Lake of Rage is one lake, the rivers by Cerulean and the Power Plant reach the sea, and three unnamed islands east of Kanto are gone.
- **Sevii Islands:** Six Island's forest no longer has a straight edge. Small cave islands (Lost Cave, Altering Cave, and Hoenn's Shoal Cave, Sky Pillar and Island Cave) show rock around the cave.
- **Cleaned up in v0.58:** the tiny sand dots around the snow on Four Island.

**Still rough:** town markers in regions not built yet are approximate, and each region's coast will move a little once its real routes go in.

**Going into the game** (decided by Jack, Dec 26, 2026; done in v0.58)
- **The whole map switched together.** Kanto, Johto and Sevii changed to the new land in the version that added Hoenn (v0.58).
- **Still a picture under the dots.** The new land uses the same method as today (see Drawn as a picture): the land is drawn once as one picture, dragging and zooming move that picture, and the dots, lines and names sit on top. Only the land shapes in `mapart.js` change.
- **Making the land for the game:** `python3 tools/world_map.py OUT.json --game=57.5,83,72.5,50.5` (run by `tools/map_build.py`) gives `bounds`, `terrain` and `outline` for the map with Hoenn. `tools/map_build.py` still makes roads, towns and places.

**Speed test (Dec 26, 2026).** Test copies of the game with only map data changed (Hoenn's 91 dots added where it says so), every place discovered, in Chrome at iPhone screen size with the processor slowed 4×, three runs each. The frame times are the middle one / the slowest 5%; 17 ms is 60 frames a second.

| | Live map | New land | New land + Hoenn | Whole world as one picture | Whole world, fixed (below) |
|---|---|---|---|---|---|
| Drag, zoomed out | 17 / 17 ms | 17 / 17 | 17 / 17 | 17 / 67 | 17 / 17 |
| Drag, zoomed in | 17 / 17 ms | 17 / 17 | 17 / 17 | 17 / 67 | 17 / 33 |
| Pinch zoom | 17 / 17 ms | 17 / 17 | 17 / 33 | 50 / 83 | 17 / 17 |
| First opening of the map | 1.4 s | 1.2 s | 1.6 s | 6.6 s | 1.5 s |
| Longest freeze while it sharpens after a stop (4× zoom) | 0.68 s | 0.65 s | 0.80 s | 2.0 s | 0.68 s |
| `mapart.js` | 620 KB | 589 KB | 736 KB | 2.5 MB | — |

- The new land is **not heavier** than the live map: 4,727 trees and peaks against about 6,600, and a slightly smaller file.
- **Not tested on a real iPhone or in Safari.** Jack tries it on his phone before that version ships.

**Whole world, for regions after Hoenn:** one picture at 32 pixels per square would be 5472 × 3520 (19.3 million pixels). iPhones before iOS 18 can't show a canvas over about 16.8 million, and it's choppy anyway. What worked in the test: a small ready-made overview image (16 pixels per square, 277 KB) as the picture under the dots, and close-ups drawn only from the pieces of land on screen (the world cut into 54 pieces). This needs game code changes, and that test code is not in the repo.

**Edges of the map (settled by Jack, Dec 29, 2026):** the land carries on past the last places, under the usual fog. A corner of the western continent shows at the top left once the fog lifts there, and Faraway Island is drawn whole at the bottom. No new fog rule: the fog lifts by nearest discovered place, as everywhere.

**Speed as shipped (v0.58, Dec 29, 2026, same test, three runs each):** live map / v0.58 — first opening 1.6 / 1.7 s, dragging 17 / 17 ms a frame, longest freeze while sharpening 0.80 / 0.80 s, `mapart.js` 673 KB.

**Fit with PokeProf** (Dec 2026 snapshot — wild tables + routes + gyms, out of 5): Kanto, Johto, Sevii 5 (built); Hoenn, Sinnoh 5; Unova, Kalos 4; Alola, Galar, Paldea 3; Isle of Armor, Crown Tundra, Kitakami, Blueberry Academy 2; Orre 2 (scenery: only three spots with wild Pokémon, no gyms); Hisui 2 (not on the map); Faraway Island 3 (scenery: Jack doubts he'll want it as a place); spin-off settings 1 — Fiore, Almia, Oblivia (Ranger), White City (Stadium), Ransei (Conquest), Ferrum (Pokkén), Lental (New Snap), Pokémon Island (Snap), Pasio (Masters EX), Ryme City (Detective Pikachu), Carmonte Island (Duel), Mintale Town (the first fan map's "Milote Town"; spelling unconfirmed), TCG Islands (TCG Game Boy), Tumblecube Island (Quest), Aeos Island (Unite).

## Trainer / Aide System (SETTLED)

- Carl Oak is the starting aide, comes with a level 5 Rattata
- Each aide has their own **per-aide inventory** (`aide.trainerBag`) containing field equipment: badges, HMs, Bicycle, Rods (Old/Good/Super), Safari Pass
- Per-aide inventory is **not shared** between aides — Carl having an Old Rod doesn't give a second aide one
- `state.trainerUnlocks` — **resolved v0.45.** Had existed as a dead, never-wired-up stub since this v0.19 note was first written; confirmed to have no live writer anywhere in the code. Removed from every place still reading it — the map's gated-connection ownership check (Connections under Map System), `buildTravelPath()`, the reachability BFS behind the mission-destination picker, and `getMissingItemGatesForLocation()`. Its "relationship to per-aide inventory" is retroactively "none — it was inert."
- Trainer abilities, new trainer recruitment, etc. are **future features** — do not implement yet
- Party list entries show just the name for a non-fainted Pokémon; a fainted one gets a 💀 prefix (no 🐾 prefix on the non-fainted case).

### Aide Panel — Badge Sprite Display (SETTLED — v0.27)
- The aide panel layout changes to two lines: **Line 1** is the aide name (e.g. "🧑‍🔬 Carl Oak") followed inline by sprite icons for every badge currently held in that aide's `aide.trainerBag`. **Line 2** is the party Pokémon mini-sprites, moved down from their previous spot on the name line.
- Badge sprites are resolved via a hardcoded `BADGE_SPRITE_MAP` in `pokeprof.html` (itemId → image URL), **not** the Items sheet's `sprite` column — that column is currently unused dead data (a slug intended for a future general item-sprite pipeline against a different base path) and doesn't fit the Kanto badge sprites' numbered (not slug-named) filenames in the source repo anyway.
  - Source: `ASSET_BASE + 'badges/'` (our own copy since v0.57; originally PokéAPI's) — `1.png`–`8.png` map to Boulder/Cascade/Thunder/Rainbow/Soul/Marsh/Volcano/Earth respectively (verified visually against Bulbapedia's official badge images).
  - ~~`champion-badge` has no real-game sprite — renders as a 🏆 emoji~~ — **v0.58 (Jack): it's now the "Champion Ribbon"** with the games' own picture (FireRed/LeafGreen give it at Indigo Plateau). The id stays `champion-badge`, so saves keep it.
- The `#aide-bag-items` "Aide bag: ..." text row is **removed as of v0.30** — see "Party Tab — Bag Summary & Full Inventory Modal" below.
- The `🎖 Badges: X/8 · Level Cap: X` summary line is unchanged, unaffected by this display change.
- **v0.54 — first 8 badges + View All, every region:**
  - The badge row shows the **first 8 gym badges the aide earned, in the order earned** (`aide.badgeOrder`, SAVE_VERSION 39). Johto's badges use the same PokeAPI folder: `9.png`–`16.png` = Zephyr, Hive, Plain, Fog, Storm, Mineral, Glacier, Rising.
  - A small **🏅 All** chip after the row (shown once the aide holds any badge or trophy) opens **View All Badges**: every gym badge grouped by region (earned bright, not yet earned dimmed), then **Trophies** — the Champion Ribbon (v0.58; "Champion Badge" 🏆 before) and Red's **Legend Ribbon** (PokeAPI `ribbons/generation-iv/legend-ribbon.png`; HG/SS's reward for beating Red). Tapping the chip doesn't collapse the card.
  - The Champion Badge moves from the badge row to Trophies.
  - The readout reads `🎖 Badges: X · Level Cap: Y` — a total across regions, no "/8".
- **v0.54 — collapsed card shows location:** a collapsed aide card shows the same 📍 line as the open card (where the aide is, where it's headed with encounters left or "Researching", and the next-encounter timer). The skip and gym buttons stay open-card only (so did the mission buttons until v0.59, below).
- **v0.59 — mission buttons on top, bigger sprites (Jack, approved from a preview; replaces "mission buttons stay open-card only"):**
  - **Order, open or collapsed:** name and badges · party sprites · 📍 location · **Send on Mission, Recall, Exp Share**. The open card then has the badge and level cap line, Skip to Encounter, Battle Gym and the party. The buttons are no longer at the bottom.
  - **Party sprites are 42×42** (`.aide-sprite-mini`, was 28: 1.5×). Six need about 272 px, which fits a phone only without a button beside them, so **Exp Share moves down** to the mission buttons' row.
  - All three buttons fit on one line at 375 px wide and up, with Exp Share saying ON or OFF; narrower than that, Exp Share drops to a second line. Their text lines up.
  - Recall still acts in one tap, no confirmation (Jack).
  - Skip to Encounter gets a small gap below it, so it no longer touches the first Pokémon's card.
  - The skip and gym buttons stay open-card only.
- **v0.54 — Johto and Red portraits:** `TRAINER_SPRITE_MAP` gains the eight Johto leaders and Red, from Bulbagarden Archives' HG/SS sprite set (`Spr_HGSS_<Name>.png`), with the usual 🧑 fallback. **v0.59:** from our own copy (Images — Our Own Copy).
- **v0.29 addition:** a new `TRAINER_SPRITE_MAP` (trainerName → portrait image URL) follows the exact same hardcoded-map pattern as `BADGE_SPRITE_MAP` above. All 13 entries (8 gym leaders + 4 Elite Four + Champion) sourced from Bulbagarden Archives' **FRLG** trainer sprite set — chosen for a single consistent era across all 13, since Agatha and Lorelei have no HGSS sprites at all (HGSS's Kanto post-game rematch reuses Johto's own Elite Four — Will/Koga/Bruno/Karen — not a Lorelei/Agatha reunion). Falls back to a 🧑 emoji if a URL ever breaks, same pattern as the Champion badge's 🏆 fallback. Used by the new Watched Gym Battle screen (see "Gym / Trainer Battle System") to show the opposing trainer's name + portrait briefly before battle. No Excel/converter change — code-side only, same as badges.

### Party Tab — Bag Summary & Full Inventory Modal (SETTLED — v0.30, NEW)
- **Scope:** Party tab only — not a persistent/global row across other tabs.
- Removes both existing inventory displays from the Party screen: `#aide-bag-display`
  (ball count + non-ball professor items) and `#aide-bag-items` (aide/trainer bag text
  list) are deleted entirely.
- Replaced with a single line: **"Balls | TMs | Potions | Revives"** (the "Professor:" label was dropped from `renderBagDisplay()` after initial release), plus
  a **Bag** button.
  - Balls = existing `getBallCount()` helper.
  - TMs = `state.professorBag['tm']`.
  - Potions = sum of every `state.professorBag` item whose `effect` is `heal-hp` or
    `heal-hp-full`.
  - Revives = sum of every `state.professorBag` item whose `effect` is `revive-half`
    or `revive-full`.
- **Bag button** opens a modal showing full inventory for everyone, structured as a
  Professor section followed by one section per aide (future-proofed for multi-aide,
  even though only Carl exists today) — each listing item name + quantity.
- **Unaffected:** aide name, badge sprites, party Pokémon mini-sprites, location text,
  and the "🎖 Badges: X/8 · Level Cap: X" line all stay exactly as they are.

---

## Money (SETTLED)

- Universal resource, no other survival resources exist
- Base income: $1.00/min passive, scales with catches
- Current funds always visible in the game header
- Starting funds: **$100.00** (raised from $5.00 in v0.28)

---

## Data Architecture (SETTLED)

### CRITICAL: Party/Dex Object Reference (SETTLED — do not break)
- `state.party` and `state.dex` must always contain references to the **same JavaScript objects**
- **`JSON.stringify` + `JSON.parse` (save/load) breaks this link** — after loading, re-link in `loadGame()`:
  ```js
  // Re-link party entries to canonical dex objects — do not remove, JSON parse breaks references
  state.party = state.party.map(pp => state.dex.find(d => d.id === pp.id) || pp);
  ```
- This line must always be present in `loadGame()`, immediately after state is restored

### Species Identity — Always Use dexId (SETTLED)
- Species identity must always use `dexId` (integer), never name strings
- Nidoran♂ and Nidoran♀ share a name but have unique dex IDs — name-keyed lookups collapse them
- Resolution pattern: `getPokemonEntry(dexId)` with two-step fallback everywhere (`makePokemon`, `checkEvolution`, `giveExp`, `giveExpSilent`, `calcMaxHP`, `calcBST`, encounter speed check)
- **This is a recurring failure class, not a one-off rule** — every instance found so far has been a variant of "something keyed or matched on the wrong identity/format": `getFamilyDexIds()` walking `EVO_TREE` edges instead of using `getFamilyMembers(familyId)` (Family IV Inheritance), `evolveItem` cast to a number instead of kept as a string slug (Branching Evolutions), `EVOLUTION_METHODS` hand-maintained instead of derived live (Evolution Method Enum), item-evolution matching keyed on `effect` instead of `evolveMethod`+`evolveItem` (Evolution Research System), `dexSelectedFormName` hardcoded instead of read from the clicked entry (Species Detail Form Selection). When adding new species/item/form lookups, check whether an existing helper already encodes the correct identity resolution before writing a new comparison by hand.
- **`fromFormName` rule:** enforced in both branch-matching functions — applies when the source species has genuine regional varieties (Meowth/Wooper style), not to true multi-path species with one form and multiple simultaneous evolutions (Eevee). See "Same-DexId Branching Form Evolutions" below for the full mechanism this rule protects.

### Sprites
- PokeAPI form sprites use numeric IDs, not slug-based filenames.
- Koraidon/Miraidon alternate build/mode form variants have no sprites in the source repository. *(Flagging for a look, not resolving: this game is Kanto-scoped — worth confirming whether this note is still relevant to anything reachable, or a leftover from an earlier broader-scope draft.)*
- **Shiny-aware `spriteUrl` resolution (SETTLED — v0.43):** `getSpriteUrl()`'s early-return path for a populated `entry.spriteUrl` must still branch on `isShiny` — `return isShiny?entry.spriteUrl.replace('/pokemon/','/pokemon/shiny/'):entry.spriteUrl;` — rather than returning the stored URL unconditionally. Dormant until `spriteURL` values are populated in the data, but required before shiny form sprites can ever work correctly; this is the only read site of `entry.spriteUrl` in the codebase.

### Images — Our Own Copy (SETTLED — v0.57, NEW)
- 2,710 Pokémon sprites (normal and shiny), 24 gym badges, 4 trophy ribbons and 45 trainer portraits (36 until v0.59) load from our own copy, not other people's sites. Not kept in this repo: the Claude Project that syncs it holds 2.0 MB. (Measured Jan 2, 2027: v0.59 used 1.81 of it, not the 1.5 this line used to say; v0.60 cuts about 0.3 by trimming old comments and packing `encounters.js`. Syncing only `DESIGN.md` would be enough, since Claude works from the repo.)
- **Repo (approved Dec 26, 2026):** a separate repo, `pokeprof-assets`, served by GitHub Pages at `snipesmcgeee.github.io/pokeprof-assets/`. Not `snipesmcgeee.github.io`: a copyright takedown on GitHub hits a whole repo, and that one also holds the landing page and the Google sign-in helper.
- Sprites, badges and the ribbon: copied from the PokéAPI sprites repo at a pinned commit. The hand-set `spriteUrl` values keep pointing at the same pictures at the new address, and shiny still swaps `/pokemon/` for `/pokemon/shiny/`.
- Kanto portraits (13): FireRed's own trainer pictures from pret's `pokefirered` (already the encounter source), background made transparent. Same art as today's.
- **Johto leaders and Red (9): our own copy from v0.59.** The HeartGold/SoulSilver portraits, from the `smogon/sprites` repo on GitHub (`src/_uncategorized/canonical/trainers/gen4/heartgold-soulsilver/`). They're cropped, so each is padded to a square before it's saved in `trainers/`; the game draws portraits square and would stretch them. Bulbagarden, the old source, blocks automated downloads.
- The images go live before the game that points at them. A test checks that every picture address points at our copy. A new form needs its normal and shiny sprite added there first.

### Testing Infrastructure
- jsdom smoke testing: use `win.eval()` / `window.eval()` to work around the jsdom quirk where `let`/`const` are not attached to `window` — all data files plus the game script are combined into a single eval call.

### Data Pipeline (SETTLED — v0.52, Excel retired)
- **The data files on GitHub `main` are the source of truth** (`pokedex.js`, `evotree.js`, `encounters.js`, `locations.js`, `connections.js`, `items.js`, `trainers.js`, `typechart.js`, `info.js`). Claude edits them directly and delivers changes by pull request; Jack merges. Data fixes go through the normal versioned workflow, same as code.
- **Excel and `converter.html` are retired.** `converter.html` was deleted in v0.57.
- **`encounters.js` is one short list per row (v0.60):** `[place, dex number, min level, max level, rate, method, item needed, form]`, with empty ends left off. The file turns them into the same `ENCOUNTERS` objects as before when it loads, so the game code didn't change. 870 KB → about 200. Tools read `ENCOUNTER_ROWS`.
- **`encounters.js` is never hand-edited:** it is generated by `tools/encounter_builder.py` from the games' own data plus `tools/encounter_config.json` (see "Wild Encounter Table Rules"). Change the config and re-run; `--check` confirms the file matches a fresh build. A region marked `"planned": true` in the config is skipped; `--planned FILE` builds it into a separate file for checking (Hoenn, Dec 2026).
- The other data files keep the converter's formatting (2-space JSON objects, header comment with an entry count) so diffs stay readable; update the `// Entries:` count when rows are added or removed.
- **`pokedex.js` and `trainers.js` are one row a line, without empty fields (v0.58).** A missing field means empty. Two are always written, because the code tests them for `null`: `formName` (both files) and `gauntletOrder` (`trainers.js`). Leaving those out breaks gyms, forms and the Avoid Capped setting; a regression test checks for them. Why: with Hoenn the repo came to 2.07 MB against the 2.0 MB the Claude Project that syncs it can hold, and 2.5 MB of files was empty fields (now about 1.5 MB). Turn a fetcher's output into this style before replacing either file.
- **History (Excel era, through v0.51):** master data lived in Excel and was converted by `converter.html`; the generated JS files were never hand-edited. The column notes below still describe the files' fields.
- `bagType` column (`"Professor"` / `"Trainer"`) is required on all items in `items.js`
- `defaultEncounterMethod` column is required on all locations in `locations.js` (v0.19)
- **`Trainers` tab (v0.25)** — required for the Gym Battle System; see "Data Model — `trainers.js`" under Gym / Trainer Battle System for the full column schema. Converter bumped to **v7** (v6 added `convertTrainers()`; v7 revised the move columns to combined type+category strings).
- **`Info` tab (v0.43)** — required for the Info Menu; see "`INFO_TOPICS` Extracted to `info.js`" under Info Menu. Converter bumped to **v9** (v8 added shiny-URL auto-building for `spriteUrl`; v9 added `convertInfo()`).
- **`formNature` column on `pokedex.js` (v0.45.5)** — Converter bumped to **v10**. `convertPokedex()` is a hand-written, explicit-field converter (unlike `convertEncounters()`, which is a genuine generic pass-through), so the new Excel column needed a dedicated line — `formNature: val(r[col('formNature')])` — added to its output object; without this the column is silently dropped no matter what the Excel sheet contains.

### Pokédex Compared with PokéAPI (SETTLED — v0.57, NEW)
- Every `pokedex.js` row was compared with PokéAPI's data (commit acf7a9d): types, base stats, abilities, height, weight, catch rate, EXP yield, growth rate, gender ratio, egg groups, egg cycles, and which forms exist. Replaces the planned full regen (Jack, Dec 2026).
- Never overwritten by a comparison: `familyId`, evolution fields, `formNature`, `spriteUrl`, names, flavor text.
- **Corrected (approved by Jack):** Dipplin's weight (9.7 → 4.4 kg); gender ratios of 88 and 13 → 87.5 and 12.5 (169 rows); 15 rows of ability names with wrong capitals or punctuation; abilities filled in on 9 Mega rows. Everything else matched. Calyrex's "As One Glastrier" and "As One Spectrier" stay as they are, so the two can be told apart.
- `loadGame()` updates a held Pokémon's stored ability when the only difference from its species' ability is capitals or punctuation.
- **Forms added:** Dudunsparce Three-Segment (Permanent, obtainable: 1 in 100, or by nickname) and Zygarde 10% (Permanent, not obtainable yet).
- **No Totem forms (Jack, Dec 2026).** Totems don't belong in the game. The 11 Totem rows were removed; don't add them back from PokéAPI.
- **Gmax and Eternamax weight is unknown (v0.60).** The games and the official site show "????.? lbs." for them. PokéAPI gives 1,000 kg for the 34 Gmax forms and 0 for Eternamax, which are fillers. The rows have no `weightKg`; the page shows "???" for a Gmax or Eternamax form without one. Don't copy the fillers back.
- **Mega abilities nobody has published (v0.60, checked Jan 2, 2027).** Mega Darkrai, Mega Zygarde, both Mega Magearnas and Mega Zeraora come from Legends: Z-A, which has no abilities, and aren't in Pokémon Champions yet. Sites that list one are guessing or repeating a leak. The Official Pokédex says "Not revealed yet"; fill them in when a game does.
- **Mega Zygarde's picture** (`pokemon/10301.png`) was missing until v0.60.
- Look-only forms (Burmy, Shellos, Vivillon, Alcremie and so on) are added with the region that has them.

### Data Corruption Incident — `pokedex.js` dexId 659–784 (v0.39)
`pokedex.js` dexId 659–784 (126 species, Bunnelby through Kommo-o) had every row's content (stats, category, flavor text, abilities, `isLegendary`/`isMythical` flags — everything except `name`/`dexId`) shifted +1 relative to its label, from a manual Excel paste misalignment. Found via a full dex-wide diff against an independent reference dataset; fixed by re-fetching the range fresh. Re-verified clean: 0 mismatches across the full national dex.

**Standing limitation surfaced by this incident (not itself resolved):** `fetcher.html` only ever produces one base-form row per species — alternate/regional/cosmetic forms are always hand-added rows. Re-fetching any dexId range collaterally wipes every manually-added alternate-form row interleaved in that same range. The v0.39 re-fetch above wiped Vivillon (18 patterns), Aegislash, Pumpkaboo/Gourgeist, Zygarde, Oricorio, Rockruff, Lycanroc, Wishiwashi, Minior, Mega Diancie, and several Hisuian forms — re-added by hand afterward. Any future range re-fetch needs the same manual re-add pass; see "Outstanding Data Tasks" at the end of this document.

---

## Trainer Battle System (SETTLED — v0.23, revised v0.30)

Originally applied only to trainer/gym battles, with wild encounters (`fight()`,
ball-throwing, `resolveEncounterStep()`, `processOfflineTime()`) completely untouched.
**As of v0.30, wild encounters now share this same damage formula, crit mechanic, and
speed check** — see "Combat System" for the wild-specific turn loop, catch formula,
and move-assignment rules layered on top of this shared engine.

### Move Mechanic
- 18 types × 2 categories (Physical/Special) = 36 possible move slots per species. Every Pokémon starts each available slot at power 40.
- A Pokémon has up to 4 **equipped** move slots at a time, chosen from its species' available pool (defined by 36 new nullable Pokedex columns — `null` = species has no access to that slot, number = `powerCap`).
- Form-variant rows (Alolan, Galarian, etc.) already exist as separate full rows in the Pokedex sheet keyed by `dexId`+`formName` — this schema handles them natively.
- **`formNature` column (v0.45.5):** `"Permanent"` or `"Temporary"`, marking whether a form-variant row is caught/capped/dex-tracked as its own species (Permanent — Unown, regional variants) or shares its base species' cap/identity (Temporary — Deoxys, Rotom, Mega, default when blank). See "Permanent vs. Temporary Form Nature" under Pokémon Storage for the full mechanism.
- Accepted tradeoff: fixed-width schema. Adding a 19th type later requires restructuring every existing row, not just adding new rows.

### Per-Pokémon State
- `p.equippedMoves[]` — up to 4 entries `{type, category, power}`. Power starts 40, +5 per TM use, capped at that slot's `powerCap`.
- Swapping a move out of the 4 equipped slots and back in later **resets its power to 40** — investment is not remembered outside the 4 active slots (deliberate save-size tradeoff).
- **Default move at catch/migration:** type1 slot if the species has one available (random Physical/Special if both exist for that type) → else type2 slot (same logic) → else Normal-Physical fallback (always Physical, no randomness on the fallback path). Only 1 slot is filled by default; slots 2–4 start empty.

### TM Item — Gates All Move Manipulation
- No free-form equip/swap. One TM item, 3 possible actions, 1 (or more, see Bulk Upgrade below) consumed per action:
  - **Add** — fill an empty slot with a move from the species' available pool
  - **Upgrade** — +5 power per TM on an equipped move, blocked outright at the slot's cap
  - **Change** — swap an equipped move for a different pool option (new slot starts at power 40)
- Add/Change picker hides/grays any type+category already equipped elsewhere on that same Pokémon — no duplicate slots.
- Upgrade/Add/Change buttons are disabled outright (not just blocked on confirm) with a "Need 1 TM" label when `state.professorBag['tm']` is 0 (TM's `bagType` is Professor).
- **Items sheet row:** `itemId: tm`, `name: TM`, `itemCategory: tm`, `effect: modify-move`, `bagType: Professor`, `shopTier: basic`, `shopPrice: 25`, `isConsumable: TRUE`, `requiresTarget: TRUE`, `usableInField: TRUE`, `usableInBattle: FALSE`.

### Move Power Cap Fix (SETTLED — v0.26)
- `getMoveCap(entry, type, category)` reads the raw cap (highest-power move of that type+category the species/family can learn, aggregated across the whole evolution chain) and clamps it to a flat maximum of **120**, applied at both read sites — `getAvailableMoveSlots()` (the source of every displayed/usable cap) and the direct read in `openMoveSlot()`.
- **Implementation Note:** self-KO moves (Self-Destruct/Explosion at 200+/250, Final Gambit at the user's current HP) must not be allowed to inflate a slot's TM-upgrade ceiling — the battle system abstracts moves to type+category+power only, with no way to represent a self-KO drawback, so including them in the raw aggregation lets any species able to learn one push that slot's cap far past what the formula is balanced for. 120 was chosen because mainline's strongest non-drawback moves top out around 110–120.

### Bulk TM Upgrade (SETTLED — v0.26)
- *v0.60: the dropdown and the confirm dialog are replaced by the shared picker (Choosing How Many TMs, below). The amounts are unchanged.*
- The single "⬆ Upgrade (1 TM)" action is replaced with a quantity dropdown + upgrade button in `openMoveSlot()`.
- Dropdown range: 1 up to `min(TMs owned, TMs needed to reach the slot's cap)`, where TMs-to-cap = `Math.max(1,Math.ceil((cap - slot.power) / 5))` — `ceil`, not `floor`: guarantees the max offered quantity actually reaches the cap even when the gap isn't a multiple of 5, consistent with "use everything I have on this slot" being the common case below.
- **Defaults to the max useful amount**, not 1 — the common case is "use everything I have on this slot," and the dropdown can be lowered from there if a smaller amount is wanted.
- Confirm dialog scales with the selected quantity (e.g. "Use 6 TMs to upgrade Electric Special from 40 to 70?"), and applies all selected TMs in a single action — one `state.professorBag['tm']` decrement, one power update.

### Choosing How Many TMs (v0.60, Jack)
- Adding, changing and upgrading a move share one picker (`showTMPicker()`): − / + / **Max**, the power it will end at, Back, and a button that does it. No second confirmation.
- **Add / Change:** the first TM teaches the move at power 40, every further one adds 5. Starts at 1. **Upgrade:** 5 per TM. Starts at Max, as before.
- Max is what reaches the move's cap, or the TMs owned. Power never goes over the cap.

### Move UI
- 4 rounded-rectangle slots at the bottom of each party card — 💥 (Physical) or 🌀 (Special) + type icon + power number, read-only on the card itself.
- Tapping the card opens the existing `showPokemonDetail` modal, extended with tappable move slots → Upgrade/Change options (or "Add Move" if the slot is empty) → confirmation modal before spending the TM.
- **v0.24 — Species Detail modal move display overhaul:** the 4 equipped moves in the Pokémon detail modal changed from a single row of plain power numbers to a **2×2 grid of individually boxed moves**. Each box's background/accent is colored using the existing type-color palette (same as Pokédex/type badges) — color-only, no text type label, consistent with the rest of the game's visual language. Category icon (💥/🌀) and power number are retained inside each box.

### Damage Formula (matches the real mainline games)
```
Damage = floor(floor(floor(2×Level/5 + 2) × Power × A/D) / 50) + 2
       × STAB(1.5x if move type matches attacker's type1/type2)
       × TypeEffectiveness (existing TYPE_CHART/getTypeEffectiveness())
       × Random(0.85–1.00)
```
- `A`/`D` = level-scaled stats via `calcStat(base, level, iv, natureMod)` — see "IVs + Natures... — Stat Calculation" for the full current signature and formula (extended in v0.31; this section originally introduced it as a simpler `calcStat(base, level)` before IVs/Natures existed). Applies to Atk/Def (Physical) or SpAtk/SpDef (Special) on both sides.
- No status, no priority, 100% accuracy, unlimited PP. (Crits added v0.30 — see below.)

### Critical Hits (SETTLED — v0.30, NEW)
- Modern mainline mechanic: flat **1/24 (≈4.17%)** chance, **×1.5** damage multiplier,
  applied uniformly to every attacker (gym trainer AI, lead, and wild Pokémon alike —
  all route through `calcBattleDamage()`).
- No high-crit-ratio moves, no crit-boosting items/abilities — this game's moves are
  abstracted to type+category+power only with no per-move flags, and there's no held-
  item system, so a flat uniform rate is the only version that fits; documented here as
  a deliberate simplification, not a partial implementation.
- **Watched Gym Battle screen only:** a crit gets a `"A critical hit! "` prefix on the
  existing per-turn move/damage text line (e.g. "A critical hit! Weedle used Bug
  Physical — 19 dmg!"). Silent paths (offline gym catch-up, silent wild encounters)
  compute the same math with no display change, consistent with their existing
  no-per-instance-text design.

### Battle Loop
- Speed-based turn order, reusing the existing IV/nature-aware effective-speed formula (`calcStat(baseSpd, level, iv, natureMod)`, same as any other stat — see "IVs + Natures... — Stat Calculation") — an individual's actual Speed IV and nature genuinely affect turn order, not just base species speed and level. Evaluated every round (not once per battle), random tie-break.
- Multi-Pokémon gauntlet — fainted Pokémon auto-cycle to the next non-fainted teammate on either side; battle ends when a full team of up to 6 is fainted.

### AI Move Selection
- Of the 4 equipped moves, compute expected damage against the current target (type effectiveness + STAB) and pick the highest.
- A move cannot be used a 3rd consecutive turn in a row — if the top pick was just used twice, it's excluded and the next-highest is chosen instead.
- This "recently used" tracker resets whenever the Pokémon switches out and back in.

### converter.html
- **Retired v0.52** — kept in the repo for reference only; see "Data Pipeline". The notes below are historical.
- `convertPokedex()` extended to read and pass through the 36 new columns as plain numeric/null fields (no ID casting needed).
- **v0.34: `spriteUrl` field** — if the Excel `spriteURL` cell is a bare number, the converter now builds the full PokeAPI sprite URL automatically (`https://raw.githubusercontent.com/PokeAPI/sprites/master/sprites/pokemon/{number}.png`); a full URL pasted directly still passes through unchanged. Converter bumped to **v8** for this (v7 was the last logic change — Trainers move-column revision).
- **v0.43: `convertInfo()`** — new Info sheet (`category | subCategory | text`, one row per idea), grouped by `category` in first-appearance order into `{id, title, sections:[{header, text}]}`, output as `info.js`. Blank `category`/`text` rows are silently skipped unless the row has other non-blank cells, in which case a warning is surfaced with the row number. Called from `convertAll()` alongside the other converters. Converter bumped to **v9** for this.

### MoveFetcher.html — Cross-Game Learnset Tool (BUILT — confirmed via cross-file audit; this document previously, incorrectly, described it as designed but not built)
- Same dexId-range + single-name UX as the existing Pokedex fetcher.
- Pulls cross-game learnsets from PokéAPI, filters out status moves, groups by `(type, damage_class)`, takes max real-world `power` per group, outputs one row in the 36-column format.
- Output is pasted directly into the Pokedex sheet (sorted identically by dexId, no VLOOKUP/XLOOKUP due to doc-weight concerns).
- Form variants aren't reachable via the dexId-range pull (PokéAPI indexes them by name-slug) — fetched via the single-name field.
- Inline form-variant flagging via PokéAPI `varieties` — surfaces a one-click "fetch this form too" button when extra varieties exist beyond the base form.
- Accepted gap: a species never re-fetched won't trigger this flag if a form is added to PokéAPI later — will show as a visibly blank row in the maintained sheet.
- **Evolution inheritance (found in the live tool, not previously documented here):** an evolved form's power cap is automatically raised to match anything its pre-evolution could already reach, so an evolved form never shows a lower cap than what it evolved from. Walks the evolution chain backward silently as needed — fetching only a final-stage species (e.g. Steelix) also pulls its pre-evolution's data (Onix) purely to source the inheritance check, without adding that pre-evolution as its own visible row or including it in the copied output.
- Move data is cached globally per session (`moveCache`) — a move referenced by many species (Tackle, Thunderbolt, etc.) is only fetched from PokéAPI once, not once per species that knows it.

### Explicitly Out of Scope for v0.23
- Battle triggers (how/when a trainer battle starts — no design exists yet)
- Badge tracking/rewards
- Opposing trainer AI/team composition
- Any change to wild encounter resolution

---

## Gym / Trainer Battle System — Triggers, Badges, Level Cap (SETTLED — v0.25, revised v0.29)

Builds on the v0.23 battle engine (above) with 8 regular Gyms + Indigo Plateau (Elite Four + Champion), badges, aide-specific level caps, and a forced-tier progression model. **As of v0.29**, there are two distinct battle triggers depending on badge status — see "Watched Gym Battle — Aide Card Trigger" and the revised "Trigger — Mission Modal Integration" below.

### Data Model — `trainers.js` (new)
- New Excel `Trainers` tab, generated via `converter.html` (**bumped to v7** for this) following the same converter pattern as `encounters.js`/`locations.js`.
- **One row per team-slot.** `(trainerId, tier[, gauntletOrder])` groups rows into a single battle roster — same denormalized-flat-row approach as `encounters.js` (one row per species per location per method).
- **Trainers tab columns:** `trainerId, trainerName, locationId, tier, isGauntlet, gauntletOrder, badgeItemId, slotIndex, dexId, formName, level, move1, move1Power, move2, move2Power, move3, move3Power, move4, move4Power`
  - **`moveN` is a combined type+category string (v0.25 revision)** — matches the Pokedex sheet's own column-naming convention exactly: lowercase type + capitalized category, no separator (e.g. `rockSpecial`, `fairyPhysical`). Originally spec'd as three separate columns (`moveNType`/`moveNCategory`/`moveNPower`); combined per Jack's request to cut 4 columns and match a format he's already using elsewhere. `converter.html` (bumped to **v7**) parses this back into separate `moveNType`/`moveNCategory` fields internally, so `trainers.js` output and `buildEnemyTeam()` in `pokeprof.html` are unaffected — only the Excel-facing column count changed.
  - Blank `moveN` = that slot is empty (same rule as before).
  - `isGauntlet` — `TRUE` on **every** Indigo Plateau row, at **both** tier 9 and tier 10 (identifies "this trainer belongs to the Indigo roster," read by `isIndigoTrainer()` at any tier — it is not, by itself, what triggers 5-leg battle behavior; that's a separate runtime check, see "Elite Four/Champion Gauntlet Bug Fix" below). `gauntletOrder` (1–5) is populated on Indigo rows at both tiers and marks which of the 5 legs that slot belongs to.
  - `badgeItemId` — repeated identically on every row for a given `trainerId`, **including** `isGauntlet` rows (corrects earlier doc text claiming this was blank/null on gauntlet rows — it isn't; `awardGymWin()` relies on it being present to look up the Champion badge)
  - **Known dead columns, found via cross-file audit:** every row also carries a `"look"` field and the full 36-column type×category power-cap schema (`normalPhysical`, `normalSpecial`, ... `fairySpecial`) copy-pasted from the Pokédex sheet's template — confirmed via full-file search that `pokeprof.html` never reads any of these 37 fields. Harmless (unread), but they shouldn't be in this sheet at all, and at least one row (Brock, tier 6, slot 3, Omanyte) has actual leaked non-null values sitting in them — worth a cleanup pass on the Trainers sheet whenever convenient, not urgent.
  - `slotIndex` — position (1–6) within that specific battle's team
- `trainers.js` exposes `getTrainerRoster(trainerId, tier, gauntletOrder)`, `getTrainerBadge(trainerId)`, and `getAllTrainerIds()` helpers, generated by the converter.
- **8 regular gyms**: each bound to one city location, with hand-authored rosters for tiers 1–8 (species/level/equipped moves per team slot). **v0.54:** 16 regular gyms (8 Kanto + 8 Johto), same tiers.
- **Indigo Plateau**: a 9th location, inaccessible until the aide holds all 8 regular gym badges. **v0.54:** any 8 gym badges, from any region.
  - **Tier 9**: Elite Four + Champion gauntlet — 5 hand-authored battles resolved as a single unit. Exclusive to Indigo Plateau; regular gyms never have a tier 9.
  - **Tier 10**: post-game superboss content, unlocked at **all 9 locations** (8 gyms + Indigo) once the Champion badge is earned. **v0.54:** every gym in every region (16) + Indigo.
- Schema should leave room for future gauntlet-style sub-trainers within regular gyms (mainline-game precedent) — **not implemented in v0.25**, see Future Goals.

### Badges
- New item type in `items.js`: `itemCategory: badge`, `bagType: trainer`, `isConsumable: FALSE`.
- 9 badges total: 8 regular gym badges + 1 Champion badge (earned by clearing the tier-9 gauntlet).
- **v0.54:** 17 badges total (8 Kanto + 8 Johto gym badges + the Champion Badge) plus trophies — a new `itemCategory: trophy` for prizes that are not badges and never count toward tier or level cap (first: Red's Legend Ribbon).
- **Earned on first win against a given gym, at whatever tier is currently forced at the time of that win** — there is no requirement to reach tier 8 first. Re-battling a gym after its badge is already earned has no further badge effect (tracking/grinding only).
- Badges live in the earning aide's per-aide inventory (`aide.trainerBag`), routed and isolated identically to HMs/Rods/Safari Pass — never shared between aides.

### Level Cap
- **v0.33:** `cap = beatChampion ? 100 : 15 + (aide's badge count × 10)` — range 15–100. Progression: 15, 25, 35, 45, 55, 65, 75, 85, 95 (8 badges), then 100 once the Champion is beaten. The final pre-Champion→Champion step is +5 rather than the +10 of every other step, an unavoidable consequence of shifting the start while keeping the ceiling pinned at 100. Live-computed — no SAVE_VERSION impact, takes effect immediately for existing saves on next load. In-game "Level Caps" Info Menu copy updated to match (`10`→`15`).
- *(Formula prior to v0.33: `10 + badges×10`, range 10–100 — superseded above.)*
- **v0.54 — badges count across regions:** `cap = beatChampion ? 100 : min(95, 15 + badges × 10)`. `countRegularBadges()` counts every gym badge from every region (items with `itemCategory: badge`, Champion Badge excluded) — trophies like the Legend Ribbon never count. Info → Level Caps copy (v0.54.1): *"Each Aide begins with a Level Cap of 15. Each of its first 8 badges raises it by 10, up to 95. Defeating the Elite Four raises it to 100."* The party-assign error says "cannot assign until the Elite Four is defeated" once the aide has 8+ badges (was always "until more badges are earned").
- Evaluated **live**, per-aide, per-Pokémon-currently-in-that-aide's-active-party. Not baked in at catch or assignment time.
- The professor cannot assign a Pokémon above the holding aide's current cap to that aide's party. A capped Pokémon does not gain XP/levels above the cap while held by that aide.
- Box'd/unassigned Pokémon are never capped. Moving a Pokémon to a different aide re-evaluates the cap live against that aide's current badge count.

### Forced Tier Logic
- Tier = `(aide's current badge count) + 1`. **Never player-selectable** — no tier dropdown or override anywhere in the mission modal.
- **Clamp rule:** once an aide holds all 8 regular gym badges but has not yet beaten the Champion, the formula would output tier 9 for a regular gym rematch — but tier 9 doesn't exist for regular gyms (Indigo-exclusive). In this window, regular gym rematches **clamp at tier 8**.
- **Badges 9–16 before the Champion (clarified Dec 2026):** gyms stay at tier 8 and the level cap stays 95 — those badges change neither. They still give the badge and the first-win TMs (tier 8 + 4 = 12). After the Champion, an unbeaten gym is fought at tier 10 straight away (14 TMs on the first win).
- Once the Champion badge is earned: forced tier becomes **10 everywhere** (every gym in every region + Indigo Plateau — 16 gyms as of v0.54) — tier 9 is skipped entirely for gyms, remaining a one-time-only Indigo Plateau gauntlet.
- **v0.54 — any region, any order:** tier = total badges from every region + 1, held at 8 for regular gyms until the Champion is beaten. The League (tier 9) opens at **any 8 badges**.
- **v0.54 — trainers that need the Champion (`requiresChampion: true` on their rows — Red):** locked until the aide holds the Champion Badge; then tier 9 until the aide holds that trainer's own trophy (`badgeItemId`), tier 10 after. A single battle, not a gauntlet. The first win gives the trophy and, like the League, no TMs.

### Trigger — Mission Modal Integration (revised v0.29)
- "Gym Battle" is selectable in the mission modal for: any regular gym (1–8) whose badge is already earned, at any tier; and **Indigo Plateau, but only at tier 10**, once the Champion badge is earned.
- **Indigo Plateau tier 9 never appears in the mission modal**, badge status irrelevant — it's always watched-only (see below).
- Unbadged regular gyms do not appear in the mission modal at all — the only way to earn a badge is the watched trigger below.
- Once eligible, reuses `buildRouteTable()` and existing method-weighting logic unchanged — no new trigger paradigm for this path.
- **This path never grants a badge**, even against a gym it can technically reach (impossible in practice, since unbadged gyms are excluded) — farm-only, by design.

### Passive/Idle Gym Battles at Current Tier (SETTLED — v0.40)
- `isGymGrindEligible()` matches `isGymAccessible()` exactly (the same rule the watched-battle button uses) — idle gym-grinding is no longer gated on the badge already being held, so a first attempt (and a first badge) can happen through purely idle/Wander play, not only as a rematch mechanic. Elite Four/Champion stays correctly locked until 8 regular badges, enforced by `isGymAccessible()` itself.
- Waypoints (locations passed through en route, not the final mission destination) go through the same weighted method-selection system (`pickMethodForLocation()`) a destination gets, rather than always using the location's flat `defaultEncounterMethod` — gym becomes available while genuinely passing through a gym city, not just upon arrival, naturally rate-limited by the normal encounter cadence. As a side effect, waypoints also start respecting any `locationMethodPrefs` configured for that location, where they previously ignored it in favor of the flat default.

### Post-Wipe Gym Exclusion — Wander Deadlock Fix (SETTLED — v0.44)
A dedicated per-aide flag, `aide.wipeRecallLocation`, is set **only** by an actual party wipe (`endMission('faint', idx)` sets it to the return location; a deliberate `'recall'` does not) and cleared the moment the aide genuinely arrives anywhere else (`arriveAtLocation(locId, aide)` clears it as soon as `locId!==aide.wipeRecallLocation`). `rollEncounter()`'s gym-eligibility check is simply `locId===aide.wipeRecallLocation` — blocking only the one immediate re-fight right after a wipe, never touching gym battling otherwise. `pickMethodForLocation()` (taking a `trainerBag` param) mirrors the checkbox's own default in its no-prefs fallback: gym only joins the random pool if `hasGymBadge()` is already true (or per the New Player Preamble preference under Onboarding), matching what the UI would show as checked by default for a city Wander reaches without ever having its panel opened. `wipeRecallLocation` is a plain property on the aide object, flowing through existing generic per-aide serialization with no dedicated migration entry.

**Implementation Note:** when a fix needs to detect one *specific* transition (here: "did an aide just wipe, versus arrive normally"), reusing an existing multi-purpose location field is not equivalent to a dedicated flag scoped to that transition — two earlier attempts each reused a field with unrelated update semantics (`aide.missionOrigin`, then `aide.lastHealLocation`) and each failed differently: the first left every new city unprotected until a manual re-dispatch, the second over-corrected and blocked gym battles almost everywhere, since that field updates on every heal-location arrival, not just wipes. Verified via 15,000-tick simulation instrumentation: 2 genuine gym battles fired during ordinary idle play, 7 rolls correctly blocked in the post-wipe window.

### Watched Gym Battle — Aide Card Trigger (SETTLED — v0.29, NEW)
- *v0.60 changed the screen, the order of things and who you meet first: where Gym Trainers or Picking Your Own Moves (below) says something else, they win.*
- A "Battle Gym" button is always visible on the aide card whenever the aide's current location is a gym (any of the 8 regular gyms, or Indigo Plateau once accessible) — no readiness/level gating, always tappable.
- Tapping it opens a **team-order prompt**: a draggable list of the player's current party sprites/icons, letting them set active lineup before the battle begins.
- The battle then plays back **turn-by-turn at ~0.5 seconds per move, mandatory, no skip option.**
- **This is the only path that can earn a badge on first win.**
- **Battle screen layout (mainline-style):** opponent's active Pokémon sprite + name + level + HP bar at the top, player's active Pokémon sprite + name + level + HP bar at the bottom, sprites swap immediately on faint as the next non-fainted teammate cycles in. A compact move/damage text line appears each turn (e.g. "Weedle used Bug Physical — 12 dmg!"), advancing at the playback pace. The opposing trainer's name + portrait (via new `TRAINER_SPRITE_MAP`, see "Aide Panel — Badge Sprite Display") is shown **briefly at the start only**, then gives way to the Pokémon sprites for the rest of the fight. Sprites correctly reflect `isShiny`, same as every other sprite call site in the file. **Implementation Note:** a derived/snapshot copy of a Pokémon (here, `playerSnapshot`, built fresh for this screen) doesn't automatically carry every field the real party object has — `isShiny` was missing from an earlier version of the snapshot mapping, so shiny sprites silently rendered as non-shiny here even though the rest of the file already handled `isShiny` correctly. Any new per-battle snapshot needs to be checked against the real object's full field set, not assumed complete.
- **Blocking flow:** once a fight starts, the player stays on-screen through team order → playback → result. No leaving mid-battle, for single fights and each gauntlet leg alike.
- **Indigo Plateau gauntlet (tier 9 and tier 10) specifics:** between each of the 5 legs, team order can be reshuffled and healing items may be used (existing `getWeakestEffectivePotion()` inter-battle auto-heal logic, unchanged). No-heal-*within*-a-leg and full-reset-on-loss-resets-to-leg-1 rules are unchanged — this only opens a management window *between* legs.
- **Indigo Plateau tier 9** (the original Elite Four/Champion clear) is always watched via this button — never offline, regardless of badge status. **Indigo Plateau tier 10** (postgame rebattle) can also be watched via this button, but isn't required to be — see the mission-modal grind path above for the offline alternative.
- **Immediate post-battle heal (v0.44.2):** both `finishWatchedBattle()` and the automatic gym-battle resolution path call the existing party-heal logic immediately once a battle concludes (win or lose), rather than waiting for the next tick's heal check. **Implementation Note:** `startWatchedGymBattle()` refuses to start (with a "team needs to heal first" message) if the party has no conscious Pokémon, and `runWatchedBattleLeg()`'s empty-team early-exit calls `showBattleScreen()` (or an equivalent minimal result render) before `finishWatchedBattle()` as a backstop, so `#battle-result-area` always exists and the Close button is always reachable. A plain `let` module-level variable used as a UI-visibility flag (here, `watchedBattle`, checked by `updateBattleGymButton()`) is never part of `state` and never saved — if the only code path that clears it (`closeWatchedBattle()`, tied to the Close button) is guarded behind a DOM element that might not exist (an early-exit branch that skips rendering), the flag can get stuck indefinitely with no way to clear it except a full page reload. Any such flag needs either a guaranteed clear path independent of rendering, or to be recomputed from real state rather than held as an independent boolean.

### Gym Trainers (v0.60, Jack)
- **Who:** up to 4 of the gym's own trainers stand before the leader, with their real class, name and picture, in the game's order. Kanto from FireRed, Johto from HeartGold, Hoenn from Emerald. Olivine has none, as in the games, so Jasmine fights alone.
- **Data:** `GYM_TRAINERS` in `trainers.js` (`trainerId` → `[class, name, picture]`), written by `tools/gym_trainers.py` from the games' files. A gym with more than 4 keeps the highest levels; on a tie, a class that isn't in yet, then the game's order. Pictures: `pokeprof-assets/trainers/gym/`.
- **Teams are worked out in the game, never stored** (`buildGymTrainerTeam()`), from the leader's team at the tier the aide faces:

| Tier | Team size |
|---|---|
| 1–2 | 1 |
| 3–4 | 1, 2, 1, 2 |
| 5–8 | 2, and 3 for the last trainer |
| 10 (a badge still missing after the League) | 3 |

  - **Pokémon:** the leader's own, without the ace from tier 3 up, plus the ones the leader has a tier lower. Each trainer starts at a different one. Moves are that Pokémon's in the leader's team.
  - **Levels:** the leader's highest level minus 5, and 1 lower per extra Pokémon in the team. The real games' strongest gym trainers sit 1 to 7 under the leader.
- **Only until that aide has the badge.** Rematches are the leader alone.
- **Beaten trainers stay beaten,** per aide, saved in `aide.gymTrainers`. The entry is dropped when the badge is won.
- **Free full heal before each fight.** Every regular gym is in a town that heals. Watched: a "Heal (free)" button between fights. Idle and away: automatic. Red and Steven aren't in towns and keep the potion rule.
- **Idle and away:** one gym battle is the whole run: every trainer still standing, then the leader, in one go. It stops only on a loss or the badge, so Wander or a mission can never leave a gym halfway. After a loss, the next try starts at the first trainer still standing. Only the leader counts in the welcome-back wins; losing to a trainer counts as a loss.
- **Watched:** Battle Gym opens the gym's list: the trainers with ✓ Beaten, Next and how many Pokémon they have, the leader, the party with health, and Heal, Battle, Team order, Leave. Leaving keeps what's beaten.
- No TMs or money from gym trainers; EXP as in every battle.

### Picking Your Own Moves (v0.60, Jack — optional)
- A switch, **I pick the moves**, on the gym's list and on the team order screen. Off by default, kept on this device (`localStorage['pokeprof_pick_moves']`), works in every watched battle: gyms, Leagues, Red, Steven. Idle and away fights are always automatic.
- **A turn:** pick a move or switch. The faster Pokémon goes first (same speed rule as always). Switching uses the turn: the enemy attacks the one coming in. When yours faints you choose the next one, which is free.
- **Same rules as the computer:** damage, crits, and no move three turns in a row. The resting move shows "rest 1 turn". If it's the only move, it can be used.
- **Move buttons:** type color, 💥 or 🌀 with the power, the type, and the exact multiplier against the Pokémon facing it (×0, ×0.25, ×0.5, ×1, ×2, ×4).
- **Auto** lets the computer finish this one fight, after a confirmation: "You can't take it back until the next trainer."
- **One battle screen for both ways:** the enemy's team as Poké Balls (empty circle = fainted) at the top right, the log line with the multiplier when it isn't ×1, and our whole team with health along the bottom, the one fighting outlined.
- **Switch screen:** each Pokémon's health and its four moves, fainted ones last and greyed.
- **A watched fight counts only when it ends.** HP, EXP and the win are applied together at the end, so closing the game mid-fight means the fight didn't happen. Before v0.60 the HP and EXP were applied before the playback.
- **That aide waits** while its fight is on screen: no encounters, no walking. The other aide carries on, heals included. Coming back after less than 10 minutes, the fight is still there; after longer, a fight being picked is dropped (didn't happen), one playing by itself is finished, and the time away is caught up as usual.
- **Implementation Note:** every watched path must end in `closeWatchedBattle()`, or `watchedBattle` stays set, the Battle Gym button stays hidden and the aide never moves again.

### Loss / Retry Behavior (SETTLED — wording revised v0.30)
- Regular gym battles: auto-retry, no gameplay penalty — behavior unchanged.
  **v0.30:** the "No penalty — try again" phrasing is dropped from all three
  player-facing strings (mission-modal grind-path log line, watched-battle log line,
  watched-battle result text) — now reads "Lost to [gym] (Tier [tier]). Try again."
  / "Lost a gym battle. Try again." / "Defeated. Try again." Wording only; the actual
  no-penalty behavior is unchanged. (DESIGN.md's own description of the mechanic is
  documentation, not player-facing copy, and is unaffected.)
- Tier-9 gauntlet: **no passive/free heal between the 5 legs** (e.g. no location-based auto-heal) — healing between legs is items-only, via the inter-leg auto-heal logic below. A loss at any point resets the entire attempt back to battle 1 (first Elite Four member).

### Inter-Battle Healing
- Reuses existing `getWeakestEffectivePotion()` auto-heal logic unchanged (smallest potion that heals without waste, no HP threshold), pulling from `state.professorBag`.
- Fires **only before each battle instance starts** (including before each of the 5 gauntlet legs) if not at full HP. Never mid-battle — individual battles remain single-tick resolutions with no interruption point, consistent with existing wild-encounter behavior.
- `checkLocationHeal()` (the passive per-tick heal at any `heals:true` location) is guarded with `if(isAideFighting(idx)) return;` (v0.60; it used to stop every aide's heals) — suppresses the passive heal only while a gym/gauntlet encounter is actively in progress. **Implementation Note:** a location-based passive heal must be suppressed during any active watched battle, or it silently bypasses battle-specific healing rules — Indigo Plateau is itself a heal location, so without this guard the passive tick-heal fully healed the party for free throughout Elite Four/Champion gauntlets, including between legs, defeating the "items only, no free heal" gauntlet rule above. Normal in-town heal-on-arrival/heal-on-tick behavior is unaffected everywhere else.

### Gauntlet Full-Heal (SETTLED — v0.36)
- **Scope:** Elite Four/Champion gauntlet only (tier 9 and tier 10). Regular gym battles keep the original single-application logic.
- `healPartyFullBeforeGauntletLeg()`, replacing the gauntlet-specific call sites only (live `runGymEncounter()`, silent/offline `runGymEncounterSilent()`, and `runWatchedBattleLeg()` conditional on `watchedBattle.isGauntlet`).
- Algorithm, looped per Pokémon until full HP or bag exhausted: strongest available potion that heals with zero waste first (Max Potion valued at 121 for this comparison — Hyper Potion 120 → Super Potion 60 → Potion 20), falling back to the weakest available potion to finish (overheal capped at max HP) once nothing fits without waste.
- No SAVE_VERSION impact.

### Per-KO EXP Attribution (SETTLED — v0.32)
- After `runTrainerBattle()` returns, walk `result.log`. For each `{faint:X}`
  entry where X belongs to the enemy team, the immediately preceding log entry's
  `attacker` field is the player Pokémon that landed that KO. Award that enemy's EXP
  (`baseExpYield×level/7`, unchanged formula) to that specific attacker via
  `giveExp`/`giveExpSilent`, looked up by id in the real `state.party` (not the
  battle-copy) — so credit persists even if that Pokémon faints later in the same
  battle. Applies identically to both the live (`runOneGymBattle`) and offline/silent
  (`runOneGymBattleSilent`) paths.
- **Implementation Note:** multi-KO battle EXP must be attributed per-KO by walking the battle log for the actual attacker, never pooled into one total and handed to whoever survives — a pooled total lets the strongest/highest-level survivor absorb credit for KOs it never landed, and can produce a level-up cascade whose HP-catch-up looks like a free heal as a side effect.
- **EXP banking past the level cap (confirmed intended):** `pokemon.exp`
  accumulates unconditionally regardless of the level cap; a capped Pokémon's excess
  EXP resolves in a burst of level-ups the moment the cap rises (e.g. a new badge). Not
  a bug.
- **Batched to one log line per Pokémon (v0.44.1):** for gym battles specifically, `giveExp()`'s per-call logging is replaced by `applyExpBatched()`/`emitExpSummary()` — EXP from every KO in the battle accumulates into a `{catchId: total}` map instead of logging immediately, and exactly one summary line per Pokémon ("Name #id +TOTAL EXP") emits once the battle concludes. Level-up transitions still log individually. `distributeExp()` and `awardPerKOExp()` both take an optional trailing `totals` parameter; every other caller (ordinary wild-encounter EXP) omits it and falls through to the original per-call behavior. The Elite Four/Champion gauntlet's 5-leg loop gets one summary per leg automatically, since each leg is its own `runOneGymBattle()` call.

### Progress Tracking
- Per-gym "highest tier reached" tracked as a **display/achievement stat only** — no gameplay effect, purely informational (trophy-style).

### SAVE_VERSION
- Badges (`aide.trainerBag`) and per-gym highest-tier tracker (`aide.gymProgress[gymId]`) are part of the v0.25 SAVE_VERSION 16→17 bump — see the central Versioning table, not repeated here.
- **v0.29 team-order prompt and battle playback require no bump** — transient UI state only, nothing new persists across app close (a watched battle is atomic once triggered — blocking flow, no leave-mid-battle).

### Elite Four/Champion Gauntlet (SETTLED — v0.28)
- All five Elite Four/Champion members' rows are consolidated to a single shared `trainerId: eliteFourChampion`, at **both** tier 9 and tier 10, with `gauntletOrder` 1–5 populated identically at both tiers (1=Lorelei, 2=Bruno, 3=Agatha, 4=Lance, 5=Blue). `isGauntlet: TRUE` on all these rows.
- `runGymEncounter()`/`runGymEncounterSilent()`: `isGauntlet=isIndigoTrainer(trainerId)&&(tier===9||tier===10)` — the postgame Indigo Plateau rebattle is a full 5-leg gauntlet at tier-10 rosters, same heal-before-leg/no-partial-credit rules as the first clear.
- **Implementation Note:** a schema field being supported end-to-end by the read side (`getTrainerRoster()`, `converter.html`) doesn't mean it's functional — `gauntletOrder` existed and was read correctly for years while never actually being populated in the data, because the gauntlet's five members were entered as five independent `trainerId`s instead of one shared id with the field populated. Roster-lookup code that filters on a field can fail silently (empty roster, not an error) if nothing ever populates that field.
- No further badge/TM re-grant risk — `awardGymWin()`/`awardGymWinSilent()`'s existing "already earned" guards already prevent double-granting on repeated wins.

### Offline Gym Battle Simulation (SETTLED — v0.26, re-scoped v0.29)
- **v0.25 gap (deliberate, not an oversight):** `processOfflineTime()` discarded gym encounters outright — `if(enc.type==='gym'){ advanceTravelPath(); continue; }` — because gym battles are full team-vs-team fights using the live turn-based engine (speed-order turns, `calcBattleDamage`, possible 5-leg gauntlet chains), and the wild-encounter offline path's simplified one-hit formula doesn't apply to them.
- **v0.26 fix:** offline catch-up now runs gym encounters through the exact same real functions the live path uses — `healPartyBeforeGymBattle()` → `buildEnemyTeam()` → `runOneGymBattle()` (or the 5-leg gauntlet loop for Indigo tier 9) → `awardGymWin()` on a win — silently, with no per-instance DOM/log calls, consistent with offline processing's existing batched-summary design.
- **v0.29 scope change:** this offline path now applies only to (a) regular gyms 1–8 whose badge is already earned, any tier, and (b) **Indigo Plateau tier 10**, once the Champion badge is earned — matching the mission-modal gating above. It does **not** apply to unbadged regular gyms (never offered as a method) or to **Indigo Plateau tier 9** under any circumstance — tier 9 is always watched-only, no exceptions, regardless of badge status. The engine call itself is unchanged from v0.26/v0.28; only eligibility to reach it changed.
- New offline summary fields: `gymWins`, `gymLosses`, `badgesEarned` — surfaced in the existing offline-return summary banner alongside encounters/catches/wins/income/heals/shinies. **As of v0.29, `badgesEarned` from this path is always 0** — since this path is only reachable post-badge (and tier 9 is excluded entirely), `awardGymWin()`'s "already earned" guard means it never grants a new badge, only TM/reward grants and tier-progression tracking.
- **Repeat-win tier progression requires no new logic** — `awardGymWin()` already gates badge/TM grants to first-win-only and only advances `gymProgress` when `getForcedTier()` rises (which only happens via a genuinely new badge), so repeated offline wins at an already-cleared gym behave identically to live: no further badge, no further TM, no tier change.
- A loss during offline catch-up has no penalty (matches live) and the loop continues to the next cycle.
- If an offline gym result leaves the party fully wiped, it flows into the existing offline wipe/heal-relocate handling (see "Offline Wipe & Auto-Repeat") with no separate wipe-handling logic needed.

---

## New Region Playbook (v0.58 — how to build Sinnoh and every region after it)

Written right after Hoenn (v0.58), from everything that build needed, everything that had to be done twice, and every comment Jack made that an earlier decision already answered. **Start here for any new region.** If a step turns out wrong or missing, fix it here in the same pull request.

**A region is finished when `tools/region_check.cjs` has nothing to fix and Jack has already been told about every LOOK line.** Run on Hoenn's half-built versions, it reports the missing gyms and League, the README, the Day Cares, the overlapping Safari labels and the hard start, all of which Jack or a late test had to find.

### Settled — build it this way and don't ask again
| Topic | Rule |
|---|---|
| **What a region includes** | Everything, in one version: places, links, ships, wild Pokémon, items, Day Care, gyms, League and boss (if it has its own), trophies, a button on the "Where will you start?" screen (if Jack wants one), new land on the map, texts. Not "gyms later" (Hoenn's were added at the end because Jack asked). |
| **Same rules as every other region** | No exceptions, shortcuts or softer rules for one region, even when a test looks harsh. Surf adds water Pokémon everywhere. Areas closed until the aide has HMs are fine. Report the finding; don't propose a special case. |
| **Which places** | Every place in the region's main games, including the third version and the remakes. A facility with nothing to do yet (battle facilities, contests) still goes in: it heals if the games have a nurse there, and gets a "Coming later: …" note. Left out: event-only islands, empty rooms, transport that only runs for part of the story. Give Jack the left-out list with a reason for each **before** he asks. |
| **Names** | The games' spelling. A name another region already uses gets the region in brackets: "Victory Road (Hoenn)", "Altering Cave (Hoenn)". Long names that collide on the map get a short `mapLabel`. |
| **Floors** | Floors that share a wild table can be one place only if every way through crosses all of it and the travel time stays the true walk. Split when one place would be far slower than the game's slowest. A legendary sits only on its real floor. |
| **Real paths through dungeons (v0.59, Jack)** | An aide gets to every floor by the path the games make you take, so build it in from the start. Steps in **Dungeon paths**, below. A floor whose halves don't connect gets a **hidden half** (`partOf`): its own travel time and links, same wild Pokémon, never shown as its own place. Never average the halves, and never add one floor's walk to another's. A ledge or hole that only works one way is a one-way link. |
| **Clean lists (Jack)** | The mission list, Wander and the map's floor lists only show places worth going to. A place that's only there to walk through is a hidden half or `waypointOnly`. (Travel & Location System → Hidden Halves and Waypoint-Only Places.) |
| **"Can't be measured"** | Look again before writing it. Sky Pillar, Pokémon Mansion's doors and every HeartGold/SoulSilver floor were all called unmeasurable, and all could be measured. |
| **Travel time** | The measured walk through the place, averaged over its pairs of exits: 5 steps of grass or cave = 1, 6 of water = 1, 20 of plain ground = 1; a dead end is its far end × 0.8. A split floor or a loop uses the walk you need to get through. No "1 per floor", no flat Safari number, no cap. (Travel & Location System → Measured Travel Times.) |
| **Healing** | A place heals if the games have a Pokémon Center, a PC or a bed to rest in there, or anything else that heals on every visit. One-time story heals don't count. Check each game's files for every place, buildings included. (Travel & Location System → Healing Spots.) |
| **Safari Zone** | If its entrance building has a PC, it's a "Safari Zone Gate" place that heals, between the route and the first area; the pass is needed from the gate inward. |
| **Gates** | Only where every home game needs the item; per direction; Pokémon blockers and story events aren't gates. New gate items cost $100, full shop, once per aide. |
| **Towns and shops** | Every town and city heals and has a basic shop; the start town and the department-store city have the full shop. |
| **Day Care** | "Pokemon Daycare <Region>" where the games have it; a second one is named by place. Each adds a slot. |
| **Wild Pokémon** | From the games' own data through `encounter_builder.py`. Main games weigh 1, remakes ½. Starters, fossils and gifts about 1 in 134; legendaries by tier; roamers 1 in 800 on every route. No honey, swarm, radio, Headbutt, DexNav or other one-off methods. A species found no other way gets one real home (Johto's rule). No species from a later region. |
| **Gyms** | One level template for all (Gym Building Guide). Teams of the leader's type, families that are wild in that region, signature Pokémon last. |
| **Cast** | **Not one rule for every region (Jack: "it is possible other regions aren't exactly like these").** Work out each region's leaders, League, Champion and boss from its own games and bring Jack a recommendation. Start from the third version if there is one (Hoenn uses Emerald's). Regions can share people and places: Kanto and Johto share Red and Indigo Plateau. A boss after the League isn't required; when there is one, build it like Red and Steven (opens after any League, real levels, rematch +12). |
| **League** | Its own if the games give it one; Johto shares Kanto's. Opens at any 8 badges from any region. Normal (tier 9) until that League's own trophy is won, then tier 10. Winning any League makes the aide a Champion everywhere. |
| **Trophies are ribbons** | The region's real Champion Ribbon from the games. If the games have none for the boss, draw one in the same style (`ribbons/pokeprof/`, keep the SVG). |
| **Map** | One picture under the dots, never shapes. The whole map keeps one style. Land follows the World Plan and its Land style rules. The land carries on past the last places under the normal fog. |
| **Long lists** | Anything that lists places groups by region, opens on the aide's own region and has a way back to the region list. |
| **Pop-ups** | Closing buttons are visible without scrolling. Look at every new or grown pop-up at phone size. |
| **What's New** | Four to six very short lines, one per change, no explanation: "Sinnoh added as a region", "New items added: …", "New map design". Jack approves the wording once, after the build and before the push (v0.59). |
| **Saves** | A new save version is routine. Don't present it as a risk; a backup is optional, as always. |

### What Jack decides — ask once, near the start, as one quiz with a recommendation for each
1. The left-out places list, with reasons.
2. Whether a new game can start there and, if so, the town and starter Pokémon (Kanto, Johto and Hoenn use the early-route Normal type: Rattata, Sentret, Zigzagoon).
3. New items: name, what it does in the games, what it does here, price.
4. Anything the table above doesn't answer: floors to split or combine, odd wild Pokémon homes, how the region connects by ship.
5. The cast: gym leaders, League, Champion, and whether there's a boss after it, with one line on who each person is and which games they're from.
6. OK for the long balance run (a few minutes).

Then he approves, in this order: the land picture, the dots and links, the gym teams, the numbered change list with the version number, and, after the build, the What's New wording. Nothing else should need a question.

### Steps
Work on one branch named for the version. **Any script that makes a number or a file we use goes into `tools/` the same day,** with a note at the top saying how to run it. Hoenn's step counter was overwritten, the balance script was written twice and the screenshot script several times, all because they lived in a scratch folder.

1. **Read** this section, the Gym Building Guide, the last region's section and World Plan. Run `node tools/region_check.cjs . Hoenn` to see what done looks like.
2. **Sources.** Pin each game's source (pret decompilations) in `tools/encounter_config.json`. Remakes without one need two independent sources that agree.
3. **Places.** List every map in the games, match it to a place, then list what's left out. Check each place for a Pokémon Center, PC or bed. Write the table in the region's DESIGN.md section (id, name, heals, shop, steps, time) and the floor-matching table.
4. **Links and gates.** Walk the game's map files with every item, then with each item missing. Write the table.
5. **Travel times.** Follow **Dungeon paths**, below, for anything with more than one floor. Measure from the map files. `tools/travel_times.py` walks Game Boy Advance maps; `tools/floor_paths.py` (v0.59) also reads Crystal and HeartGold maps; Sinnoh's use the same DS format as HeartGold's. Test it on two or three places counted by hand.
6. **Wild tables.** Add the region to `encounter_config.json` with `"planned": true`, build with `--planned FILE`, and check for species with no home and evolution items not for sale.
7. **Quiz** (list above).
8. **Land.** Draw it in `tools/world_map.py`. Before Jack sees it: lay it beside the official map (islands, lakes, river mouths, bays), look at close-ups of the whole region, not one corner, and fix blunt river ends, stray sand and straight edges. Send the whole map and the new region on its own.
9. **Dots.** Whole or half squares, links straight or at 45°, 1 square apart, no line over another dot. If a name covers something, use `labelSide` before moving dots. Place the region's big name (Region Names).
10. **Data.** Put places, links, ships, lanes and items in a region file, then `python3 tools/region_data.py add FILE --dry` and without `--dry`. `export Hoenn FILE` writes a worked example. Remove `planned`, run `encounter_builder.py`.
11. **Map build.** `python3 tools/map_build.py` (dungeon groups, tunnels, bounds), then `--ships` for sailing times. Changing the land can change old sailings too.
12. **Gyms.** The trainers before each leader: add the region's gyms to `tools/gym_trainers.py` and run it (v0.60, Gym Trainers). Add the region to `tools/gym_config.json`; `python3 tools/gym_builder.py REGION` prints teams and rule problems; `--write` once Jack has approved the teams.
13. **Pictures.** `python3 tools/region_pictures.py` into a branch of `pokeprof-assets`, plus one per gym trainer class in `trainers/gym/`. Look at `check.png`.
14. **Game code** (`pokeprof.html`): `GAME_VERSION` and the same version in all 10 data file addresses; `SAVE_VERSION` + 1, so an old page refuses a save with places it doesn't know (no discovery step: it runs on every load since v0.59, and looks through hidden halves); `START_REGIONS` and its button; `DAYCARE_LOCATION_IDS`; `ENC_METHOD_NAMES` if there's a new method; `BADGE_SPRITE_MAP`, `TRAINER_SPRITE_MAP`; `objectiveProgressHtml()` for the boss. Badge counts, region buttons, the badge pop-up and the mission region list follow the data by themselves.
15. **Texts:** `info.js` (Objectives: League, Every Badge, the boss; start towns; Day Cares; encounter types; `WHATS_NEW`), `README.md`, `privacy.html` if anything about data changes.
16. **Tests.** Update tests that count things (badges, places, trip lengths) and add the region's own: gym list, trip lengths, trophies, start, an older save opening.
17. **Checks** (below), then DESIGN.md, then the pull requests.

### Dungeon paths — do this for every place with more than one floor (v0.59, Jack)
1. **Trace, don't eyeball.** `python3 tools/floor_paths.py` walks the games' own maps tile by tile, from every outside door to every floor, and prints the real path with its steps. Checking by eye found 3 of the 9 wrong dungeons. Use the map's real rules: height, ledges, holes, switch doors, Surf and Waterfall, Rock Climb, cracked floors, boulders that open the way.
2. **Compare** each path with our route for the same trip, both ways. Any difference is a missing half, a shortcut link or a one-way link.
3. **Split** each floor that the path crosses in two places that don't connect. The half entered first keeps the floor's id; the other is a hidden half.
4. **Time each half** on its own: the walk between its two exits, with the usual rates (5 grass or cave, 6 water, 20 plain).
5. **Gate each link** by walking it again with one item missing at a time.
6. **Look for a way around.** A real, long dungeon makes other routes win. For every dungeon that joins two places, ask for the cheapest route with all items. If it goes around, check that the games allow that way (Route 46 up to Route 45 wasn't real; Dark Cave to Blackthorn is).
7. **Check the lists:** only real floors in the mission list, no cut-off places, and everything beyond a hidden half is discovered.
8. **Show Jack one table:** dungeon, path in order with each floor's number, total. He approves the numbers with the dots and links.

`tools/region_check.cjs` checks what can be checked without the game maps (from v0.59): every `partOf` points to a real floor in the same region and dungeon; halves have no dot, wild rows, shop or heal of their own; no half is a dead end that nothing needs; `waypointOnly` places have nothing to do in them; every place is reachable with all items, and every place beyond a half gets discovered.

### Checks, in this order
Libraries as in Regression Suite. Everything but the last two takes seconds to a minute.

| Command | It answers |
|---|---|
| `node .claude/skills/verify/check.cjs .` | Does the game still work? |
| `node tests/regression.cjs .` | Did anything old break? |
| `node tools/region_check.cjs . REGION` | Is the region finished, and can a beginner get going? |
| `python3 tools/encounter_builder.py --check`, `gym_builder.py REGION --check`, `map_build.py --ships` | Does the data still match its builders? |
| `python3 tools/phone_shots.py OUT.png REGION` | How do the main screens look on a phone? **Look at the picture.** |
| `python3 tools/map_speed.py /tmp/live .` | Is the map as smooth as the live one? |
| `node tools/balance_run.cjs . REGION 16 500`, and the other starts on both versions | How long do badges, League and Red take? Did other regions change? |

### Telling Jack
- Lead with what's ready and what he has to decide. Number the questions and give a recommendation for each.
- Explain a number in game terms the first time: "travel time 5 means five encounters while walking through".
- Say who a person or what an item is the first time it comes up (Juan, Magma Emblem).
- Compare with what he knows: old number → new number, or the same place in Kanto.
- Say plainly what "can't reach" means. Aides could always leave Littleroot; "stuck in the start area" was wrong.
- Two repos means two pull requests, pictures first. Say so with both links.
- He tests on his iPhone after merging, because the site only shows the merged version.

### What went wrong with Hoenn, so it doesn't again
| What happened | Now |
|---|---|
| Scripts lost or written again (step counter, balance run, screenshots, speed test) | All in `tools/`; new ones go there the same day |
| v0.58 would have refused every current save | The load check is a range, and a test opens an older save |
| Gyms, League, trophy and boss came after the region was "ready" | Part of the region from the first list; `region_check.cjs` fails without gyms and points out a missing League or boss |
| A Champion's first try at the second League was the rematch version, which nobody could win | Settled rule and test |
| A Surf exception, a free boat and unticked boxes were proposed for Hoenn | "Same rules as every other region" |
| River mouths, a removed island and stray sand reached Jack | Step 8's comparison and close-ups |
| What's New buttons were off the screen | Pop-up rule; `phone_shots.py` shows it |
| The repo outgrew the Claude Project's 2.0 MB | Empty fields taken out of the two biggest files; `region_check.cjs` measures the size |
| Players saw v0.58 without Hoenn for about 10 minutes, and some saves kept it hidden | Versions in the data file addresses, and discovery on every load (v0.59) |
| Aides could skip floors in nine dungeons, and a first check by eye found only three of them | Floors rule: trace the real path to every floor with `tools/floor_paths.py` and compare it with our route |
| HeartGold/SoulSilver floors were guessed for five versions because this document said the maps weren't available | Look for the data again before calling anything unmeasurable |
| The fix for skipped floors would have put 18 near-copies in the mission list, and Jack had to ask for it to stay clean | Clean lists rule: hidden halves |
| With Ice Path at its real length, aides would have walked around it by a way the games don't have | Dungeon paths, step 6 |
| The Safari Zone had no heal spot, though its entrance has a PC | Healing and Safari Zone rules |
| The big region names, due with Hoenn, were forgotten | On step 9 |

### Head start on Sinnoh
Checked Dec 29, 2026: decompilations exist (`pret/pokeplatinum`, `pret/pokediamond`); the badge pictures are numbers 25–32 and the ribbon is `generation-viii/sinnoh-champion-ribbon` in our picture source; World Plan puts Sinnoh at columns 89–136, rows 35–66, reached by sea.
Not checked yet, so look these up first:
- **Map size.** Sinnoh sits far north, so the one picture under the dots grows by about 50 rows, to roughly double its height. Run `map_speed.py` on a trial before drawing details. The fallback is already tested (World Plan → Whole world).
- **DS map files** use a different format from everything measured so far.
- **Phone width.** A fourth start button and a sixth region button have to fit.
- **Cast.** Bring Jack a recommendation from Diamond, Pearl and Platinum (gym order, League, Champion), and whether there's anyone like Red or Steven worth adding. None is obvious yet.

## Gym Building Guide — New Regions (SETTLED — v0.53.2, from a study of Kanto's `trainers.js`)

How Kanto's gyms are built, written as rules so every new region's gyms match. Johto's decisions follow.

### How Kanto's gyms are built
- **One gym per gym city, 8 per region, plus one League location** (Elite Four + Champion as one 5-leg gauntlet under a single `trainerId`, `gauntletOrder` 1–5).
- **Every gym has a roster for every tier 1–8, plus tier 10.** The tier is forced from the aide's badge count (badges + 1), so gyms can be beaten in any order and every leader scales to the player. The League has tiers 9 and 10.
- **Tier N copies the N-th gym of the region's first game — the same levels and team size at every gym.** All 8 Kanto gyms share one level template, and it is Red/Blue's gym order:

| Tier | Team | Slot levels | From |
|---|---|---|---|
| 1 | 2 | 12, 14 | Brock |
| 2 | 2 | 18, 21 | Misty |
| 3 | 3 | 21, 18, 24 | Lt. Surge |
| 4 | 3 | 29, 24, 29 | Erika |
| 5 | 4 | 37, 39, 37, 43 | Koga |
| 6 | 4 | 38, 37, 38, 43 | Sabrina |
| 7 | 4 | 42, 40, 42, 47 | Blaine |
| 8 | 5 | 45, 42, 43, 45, 50 | Giovanni |
| 10 | 6 | all 75 | postgame |

- **Species.** The leader's own type. Early tiers use basic forms that evolve as the tiers climb (Geodude → Graveler → Golem); a new member joins at tiers 3, 5 and 8. The tier-8 ace (last slot, highest level) is a signature Pokémon, often from a later game (Aerodactyl, Magmar, Crobat, Espeon). Tier 10 is six fully evolved Pokémon and may use later-generation evolutions of the same families (Rhyperior, Tangrowth, Magnezone, Electivire, Kingdra, Steelix) plus the matching Eeveelution (Flareon, Jolteon, Espeon).
- **Moves** (every move needs `moveNType`, `moveNCategory` and `moveNPower`; a move missing its type or category is silently dropped by `buildEnemyTeam()`):

| Tiers | Moves per Pokémon | Power |
|---|---|---|
| 1–3 | 2 | 40–60 |
| 4–5 | 2 | up to 75 |
| 6 | 2–3 | up to 90 |
| 7 | 3 | 60–110 |
| 8 | 3–4 | up to 120 |
| 10 | 4 | 70–120 |

  About half the moves match the Pokémon's own type (about 40% at tier 10, which leans on coverage). Physical and Special are split about evenly.
- **Move caps (v0.54, Jack's rule):** every move must be a type and category the species has a cap for (its Pokédex `{type}{Category}` field, e.g. `firePhysical`), at or under that cap and at or under 120 (`MOVE_POWER_CAP`). A species that learns a 40- and a 120-power Normal move may know a 75-power one — only the cap matters. The game clamps TM upgrades to 120 on its own, but trainer rows are used as written, so the data must obey it. v0.54 fixed 38 existing Kanto/Elite Four moves (see Resolved Bug Index).
- **League.** Tier 9 (first clear, watched only) uses the first game's Elite Four and Champion levels — Kanto: Lorelei 51–54, Bruno 51–56, Agatha 53–58, Lance 54–60, Blue 57–63 — 5 Pokémon each, 6 for the Champion. Tier 10: 6 each at Lv 80, the Champion at 85.
- **Rewards.** One badge per gym on the first win (watched battle only), plus 1 TM per gym; the Champion badge for the League. Level cap 15 + 10 per badge (max 95 — v0.54), 100 once the Champion is beaten.

### Decisions for regions after Kanto (Jack, Dec 2026)
- **Badges count globally.** Every region's gyms join one pool: the forced tier is the aide's total badges + 1, held at 8 for regular gyms until the Champion is beaten, then 10 everywhere. The level cap stops at 95 until the Champion, then 100. (Code note for the first build with more than 8 gyms: clamp both — today's formulas assume at most 8 badges.)
- **The League opens at any 8 badges**, from any region.
- **The aide's badge row shows the first 8 badges that aide earned**, in the order earned, plus a way to **view all badges** (and trophies).
- **Johto shares Indigo Plateau and Kanto's Elite Four.** No Johto Elite Four is built. Plan for **each region's Elite Four to get its own Champion icon** when a region gets its own League.
- **Johto gyms mirror Kanto as closely as possible:** the same tier level template and team sizes above, with Johto's leaders and types — Falkner (Violet, Flying), Bugsy (Azalea, Bug), Whitney (Goldenrod, Normal), Morty (Ecruteak, Ghost), Chuck (Cianwood, Fighting), Jasmine (Olivine, Steel), Pryce (Mahogany, Ice), Clair (Blackthorn, Dragon) — each leader's signature Pokémon as the tier-8 ace.
- **Red at Mt. Silver's Summit**, built like the League: unlocked by the Champion trophy from any region. Tier 9 is the first clear (watched only) at about Lv 85 (HG/SS's team: Pikachu, Espeon, Snorlax, Venusaur, Charizard, Blastoise); tier 10 is the rematch at about Lv 95–100. First win gives a trophy shown in the view-all-badges area — the **Legend Ribbon** (v0.54: no hat image exists in our sources, and the Legend Ribbon is HG/SS's own reward for beating Red).
- **When a new region is added (v0.54.1):** update Info → Objectives by hand — the Pokemon League and Collect Every Badge lines name the regions (v0.58: "Kanto, Johto and/or Hoenn", "Kanto, Johto and Hoenn"). Badge counting, the View All Badges groups and the map region buttons are data-driven and need no change.

### New Region Checklist (SETTLED — v0.55, Jack: "ensure this stuff is caught for future builds/regions")
**This is now part of the New Region Playbook, and `tools/region_check.cjs` checks most of it.** Details behind each point:
- **Day Care:** a "Pokemon Daycare <Region>" place joined to the Day Care network (`DAYCARE_LOCATION_IDS`), placed where the games have it. Two in one region → name the second by place. Each one discovered adds a Day Care slot (v0.56.2), and Info → Daycare's Interaction line names the places by hand.
- **Game Corner:** a "<City> Game Corner" if the games have one — Coin Case gate from its city, prize table from the decomp's prize script (cost and level per version), weighted by the Goldenrod rule (see Encounter Methods → Game Corner prizes).
- **Shops and healing:** full and basic shops (`shopTier`), Pokémon Centers (`heals`); aide hiring comes free with any full shop.
- **Gyms:** leaders, badges (item order, `BADGE_SPRITE_MAP`), trainer portraits, the Gym Building Guide rules, Info → Objectives wording (the League and Collect Every Badge lines name regions by hand).
- **Other places:** Safari Zone and its pass, gifts/contests/special encounters (Added Species), legendaries (tiers).
- **Map:** free grid spots, sea lanes for any ferry (straight or 45°, never over land), region button (automatic). **v0.56:** a terrain preview approved by Jack, then regenerated into `mapart.js` (terrain, roads and bridges per connection, town squares, tunnels, dungeon `groups`); dots placed by the World Map Look placement rules; ship sailing times recomputed on the drawn map (Ships). The region goes where the World Plan puts it.
- **Start option:** decide whether the region gets its own entry in `START_REGIONS` (town + starter).
- **Start option, continued (v0.58):** walk a Lv 15, no-badge team from the start town to the nearest gym with each HM a player might buy first. It's how Hoenn's Surf problem was found.
- **Johto audit (v0.55):** everything above exists in Kanto and Johto except what v0.55 added (Johto/Sevii Day Cares, Goldenrod Game Corner).

### Johto Gyms and Red (BUILT — v0.54)
- **Built from the rules above**, rosters approved by Jack in chat (Dec 2026); `trainers.js` is the record of every team. Badges: `zephyr-badge`, `hive-badge`, `plain-badge`, `fog-badge`, `storm-badge`, `mineral-badge`, `glacier-badge`, `rising-badge`.
- **Signature ace in the last slot from tier 1**, evolving up and reaching its final form by tier 8 (Kanto instead adds a new ace at tier 8 — Johto's signatures are already in each leader's first team). Level evolutions happen at their real levels; stone/trade evolutions wait for the tier-8 reveal.
- **Every family must be catchable in that region** (Jack: "Rhyperior evolves from the native Rhyhorn") — checked against `encounters.js`. Kanto's gyms and Elite Four all pass. Later-generation evolutions of native families are fine (Ursaluna, Farigiraf, Annihilape, Weavile, Mamoswine, Magnezone, Honchkrow, Lickilicky, Yanmega, Mismagius); Glaceon goes to Pryce, the only matching Eeveelution.
- **Gym type first in early tiers.** A real-team Pokémon whose early forms are off-type (Poliwag, Onix, Seel) joins at tier 5 already evolved (Poliwrath, Steelix, Dewgong). Exceptions: Clair keeps Horsea (Dratini is Johto's only early Dragon), Whitney keeps Clefairy (her real team).
- **Morty repeats Pokémon**: Johto has only two Ghost families (Gastly, Misdreavus) plus Annihilape from native Mankey — his real team repeats too.
- **Moves** follow the tier table and the move caps above (generated by rule: about half STAB, physical/special split evenly, coverage from the species' highest caps).
- **Red** at Mt. Silver Summit (`requiresChampion`): tier 9 = HG/SS's team (Pikachu 88, Espeon 84, Snorlax 82, Venusaur 84, Charizard 84, Blastoise 84); tier 10 = the same +12 (Pikachu 100, the rest 94–96). Trophy: `legend-ribbon` (`itemCategory: trophy`). No TMs.

### Hoenn Gyms, League and Steven (BUILT — v0.58, Jack)
- **Emerald's cast (Jack, Dec 29, 2026):** Juan runs the Sootopolis gym, Wallace is Champion, and Steven is a challenge in Meteor Falls - Steven's Cave. (Ruby, Sapphire and the remakes have Wallace at the gym and Steven as Champion.)
- **Gyms:** same level template, team sizes, move powers, move caps and TM rewards as Kanto and Johto; every family is catchable in Hoenn; signature Pokémon last. `trainers.js` is the record of every team.

| Gym | Badge | Tier 1 | Tier 8 | Tier 10 adds |
|---|---|---|---|---|
| Rustboro, Roxanne, Rock | `stone-badge` | Geodude, Nosepass | Golem, Cradily, Armaldo, Aggron, Probopass | Relicanth |
| Dewford, Brawly, Fighting | `knuckle-badge` | Machop, Makuhita | Machamp, Medicham, Breloom, Heracross, Hariyama | Gallade |
| Mauville, Wattson, Electric | `dynamo-badge` | Voltorb, Electrike | Electrode, Magnezone, Ampharos, Raichu, Manectric | Lanturn |
| Lavaridge, Flannery, Fire | `heat-badge` | Numel, Torkoal | Camerupt, Magcargo, Ninetales, Houndoom, Torkoal | Blaziken |
| Petalburg, Norman, Normal | `balance-badge` | Zigzagoon, Slakoth | Linoone, Spinda, Exploud, Zangoose, Slaking | Kecleon |
| Fortree, Winona, Flying | `feather-badge` | Wingull, Swablu | Pelipper, Tropius, Skarmory, Swellow, Altaria | Crobat |
| Mossdeep, Tate & Liza, Psychic | `mind-badge` | Lunatone, Solrock | Lunatone, Claydol, Xatu, Grumpig, Solrock | Gardevoir |
| Sootopolis, Juan, Water | `rain-badge` | Luvdisc, Horsea | Luvdisc, Whiscash, Sealeo, Crawdaunt, Kingdra | Starmie (Sealeo is Walrein) |

- **Hoenn League** (`hoennLeague`, at `hoennPokemonLeague`): Sidney, Phoebe, Glacia, Drake, Wallace. Opens at any 8 badges. Tier 9 is Emerald's teams and levels (46–58, including its unevolved Sealeo and Shelgon); tier 10 is six each at Lv 80, Wallace at 85.
- **More than one League:** the Champion badge is every gauntlet's `badgeItemId` (`getChampionBadgeIds()`). Beating either League gives cap 100 and tier 10 at every gym, and opens Red and Steven. 
- **Trophies are four matching ribbons (Jack, Dec 29, 2026):** Kanto League "Champion Ribbon" (id `champion-badge`), Hoenn League "Hoenn Champion Ribbon" (`hoenn-champion-ribbon`), Red "Legend Ribbon" (`legend-ribbon`), Steven "Steel Ribbon" (`steel-ribbon`). The first three are real ribbons; the games have none for Steven, so his is drawn for PokeProf (steel medal, blue gem; the SVG is kept next to the picture). A later region's League uses its own Champion Ribbon.
- **Each League works like Red (Jack, Dec 29, 2026):** tier 9 until that League's own trophy is held, tier 10 after, even for an aide who is already Champion of the other one. Tier 10 is far harder: Lv 100 teams with trained moves won 0 of 100 at either League. Gyms are still tier 10 everywhere once an aide is Champion of either League.
- **Steven** (`steven`, `requiresChampion`, like Red): tier 9 is Emerald's team and levels (Skarmory 77, Claydol 75, Aggron 76, Cradily 76, Armaldo 76, Metagross 78); tier 10 is the same +12, like Red. Trophy: `steel-ribbon`. No TMs. Jack kept Emerald's levels, knowing he's easier than Red: ordinary Lv 100 Hoenn teams beat him 100 times in 100 (Red 89) and win 95 rematches in 100 (Red 1).
- **Difficulty check:** random teams three levels under the cap, 250 fights per tier. Every Hoenn gym falls inside the range of Kanto's and Johto's. Norman's Slaking isn't an outlier, though PokeProf has no Truant. Tate & Liza are the hardest as a first or second badge, like Morty and Sabrina.
- **Pictures:** badges 17–24, the Champion, Hoenn Champion and Legend Ribbons (`ribbons/generation-viii/`, PokéAPI sprites), 14 portraits from `pret/pokeemerald` and our own `ribbons/pokeprof/steel-ribbon.png`, all in `pokeprof-assets`. The old Legend Ribbon picture (`generation-iv/`) stays there because older versions of the game use it.

## Onboarding — New Player Preamble Modal (SETTLED — v0.27, NEW)

- Triggers exactly once: only when `!hasSave` on boot (i.e. a brand-new save is being created), using the existing boot logic. No new `state` field, no SAVE_VERSION impact.
- Full-screen modal, dismissed by clicking through — matches the existing modal visual pattern used elsewhere in the game.
- Copy (final):
  > Welcome to PokeProf where you are a budding professor, looking to research Pokemon and compile your findings into your very own Pokedex.
  >
  > You are in full control of your aides' movements, though they will research for you around the clock whether you have the game open or not. They will keep researching the same area until you direct them to move to a new location.
  >
  > If you would like to learn more about any aspects of the game, press the "Info" button in the bottom right of the screen.

### Start Region Choice (SETTLED — v0.55, Jack)
- **Second step of the Preamble**, after Welcome and before the Gym Battle Default question: **"Where will you start?"** with three buttons — **Kanto** (Pallet Town, starter **Rattata**), **Johto** (New Bark Town, starter **Sentret**) or **Hoenn** (Littleroot Town, starter **Zigzagoon**, v0.58). Explicit choice only, no tap-outside dismiss.
- **Carl Oak keeps his name** in every region. The starter is Lv 5, 50/50 gender, Catch #1 (so AdminMode/TurboMode and the "#1 can never be released" rule work the same).
- **How it works:** boot always creates a Kanto start (`buildNewGameState('palletTown')` + `init('Rattata')`). Choosing Johto replaces that brand-new save with `buildNewGameState('newBarkTown')` + `init('Sentret')` (`startNewGameIn()`); Kanto keeps it. The start place plus every place one step away is discovered (New Bark: Route 29, Route 27); the start place is visited. Region data lives in `START_REGIONS`.
- **A reload before choosing keeps the Kanto start** — the save already exists by then, so the Preamble doesn't come back. No new saved field, no SAVE_VERSION change.
- **No lockout:** every connection's gate item is sold at New Bark's full shop, so a Johto start can always reach Kanto (Surf via Route 27, or the S.S. Ticket ferries). Hoenn's gate items are sold at Littleroot's full shop the same way, but the first HM matters there (Hoenn Region → As Built).
- Map opens on Johto automatically (the selected aide's region).

### Gym Battle Default Question (SETTLED — v0.44)
A second one-time modal chains immediately after the welcome preamble (same `!hasSave`-gated trigger, no dismiss-by-clicking-outside — requires an explicit NO/YES choice), asking whether the player wants to manually fight each gym for the first time (NO) or a more idle experience (YES). Sets a persisted `state.gymBattleDefaultPreference` boolean (`false` for NO; defaults `false` for any save predating this question). **Not a master switch** — every location's Gym Battle checkbox stays individually overridable via the mission modal afterward; it only changes what an as-yet-untouched location's checkbox starts as, for an unearned badge: `renderMethodPrefs()`'s `gymChecked` default becomes `gymHasBadge||!!state.gymBattleDefaultPreference`, and `pickMethodForLocation()`'s no-prefs roll-time fallback gets the identical addition, keeping the displayed default and actual roll-time behavior in sync. The post-wipe gym exclusion (`aide.wipeRecallLocation`, see Gym System) applies unconditionally regardless of this preference — YES makes gym battles more common everywhere, but never reintroduces the recall-and-repeat loop right after a wipe. `SAVE_VERSION` bumped to `30` for the new field.

---

## Info Menu (SETTLED — v0.27, NEW)

- New "Info" button, fixed bottom-right, **visible on the Party tab only** (not Log/Dex/Map).
- Opens a 2-level flow styled like the existing Mission Behavior selector:
  - **Level 1:** a list of 9 topic tiles — titles only, no numbers: Objectives, Playable Characters, Dex Completion, Cash Generation, Level Caps, Time, Battles, Map, Wild Encounters.
  - **Level 2:** clicking a topic opens one scrollable text page for that topic. Sub-items from the source copy (e.g. "Moves" under Battles, "Evolution" under Dex Completion) render as **in-page bold headers** with their text underneath — not additional clickable tiles. A Back button returns to the topic list.
- No `state` changes — this is UI/content only, no SAVE_VERSION impact.
- **Evolution Thresholds text (v0.56.4):** `Friendship (220), Level [rule-out] (65), Use Move (any power; a move of the Pokémon's own type must be maxed)`. Was `Friendship (225)` — the game has always used 220 — and `Use Move (40 Power for most)`, which predated the v0.56.3 Max rule.
- All copy was verified against the actual live game constants before being locked in: shiny rate 1/4096, income formula ($1.00/min base + $0.01 per 100 catches), and tick intervals (10s open / 30s closed) all match code exactly. **Level cap formula:** the "Level Caps" topic must track the live formula in "Level Cap" above (currently `min(95, 15 + badges×10)` — v0.54; `15 + badges×10` from v0.33, `10 + badges×10` before) — this copy was updated to match at that time; re-verify this line whenever the Level Cap formula changes again, since it's easy for topic copy to silently drift from a game constant it merely quotes.
- Full topic copy lives in the v0.27 change-request thread / commit message — not duplicated here to avoid drift between two copies of the same text; treat the in-code strings as canonical once implemented.

### Live Objectives, What's New, Privacy (SETTLED — v0.57, NEW)
- **Live Objectives.** The Info → Objectives page keeps its text and gains a progress line under each: Pokédex (owned and fully researched forms, from the Living Dex counts) · Pokémon League (each aide's badges out of 8, then Champion ✅) · Every badge (each aide, out of all gym badges: 24 from v0.58) · Defeat Red (each aide's Legend Ribbon) · Defeat Steven (v0.58: Steel Ribbon) · Shiny Hunting (the ✨ count). Computed when the page opens; nothing new is saved. One shared function supplies the Living Dex numbers to both screens.
- **What's New:** shown once per version on a device that already has a save, and any time from the Info menu. Text lives in `info.js` (`WHATS_NEW`), with the same wording as the Discord patch notes. The last version seen is device-local.
  - **Buttons on top (v0.58, Jack):** Got it and Join the Discord sit above the list, so nobody has to scroll to close it.
  - **Style (Jack):** short lines, one change each, plain words ("X now does Y", "X added", "…, fixed"). **Jack approves the wording before every release** — all lines at once, after the build and before the push (v0.59).
- **Discord link (Jack, Dec 2026):** a "Join the Discord" button in What's New and in the Info menu, from `DISCORD_URL` in `info.js` (an invite that never expires, opening on #patch-notes). It's the only way to reach players who haven't been in touch.
- **Privacy and support:** a short `privacy.html`, linked from Save & Cloud. Says what cloud save stores, that it's optional, how to have it deleted, and the support account's address.
- **Fan-project note** in the Info menu, `README.md` and `privacy.html`: free, non-commercial, not affiliated with Nintendo, Game Freak or The Pokémon Company.

### `INFO_TOPICS` Extracted to `info.js` (SETTLED — v0.43)
- **Hand-maintained since v0.52** (Excel and `converter.html` retired — see Data Pipeline): edit `info.js` directly, same `{id, title, sections:[{header, text}]}` shape. Its header comment says so as of v0.54.1. The converter history below is kept for reference. **v0.55 copy:** Map → *"You start in Pallet Town (Kanto), New Bark Town (Johto) or Littleroot Town (Hoenn) and can only see the places right next to it."* (Hoenn added v0.58); both cheat codes say *"Nickname your starter (Catch #1)…"*; Daycare → Interaction lists all three Day Cares and says they share slots and pairs; Daycare → Slots typo fixed ("purchased").
- **Objectives (v0.54.1, Jack's wording):** Complete the Pokedex · Pokemon League — *"Earn 8 gym badges from any Gym in Kanto and/or Johto, in any order, then take on the Elite Four to become the Champion!"* · Collect Every Badge (new) — *"Earn every gym badge in Kanto and Johto. Track each Aide's progress with 🏅 All on its badge row."* · Defeat Red (new) — *"After becoming the Champion, climb to the summit of Mt. Silver and defeat Red to earn the Legend Ribbon."* · Shiny Hunting.
`INFO_TOPICS` is generated data, not a hardcoded inline array — sourced from a dedicated Excel **Info** tab (`category | subCategory | text`, one row per idea) via `converter.html`'s `convertInfo()`, which groups rows by `category` in first-appearance order into `{id: category, title: category, sections: [{header: subCategory||null, text}]}` and outputs `info.js`'s `const INFO_TOPICS = [...]`. `text` is stored/rendered as raw HTML (`<br><br>` authored directly in the cell for line breaks). `showInfoMenu()`/`renderInfoTopicList()`/`renderInfoTopicPage()` and the hardcoded "🎨 Display" tile (first, unaffected — it's not part of `INFO_TOPICS`) are otherwise unchanged.

### Battles Topic — Copy Correction (SETTLED — v0.30)
- The "Battles" topic's first line — *"Wild encounters are simplified and solely based
  on level, no moves or type advantages"* — is now false as of v0.30 (see "Combat
  System") and is replaced with: *"Wild encounters now use the same battle engine as
  trainer fights — type matchups, moves, and catch odds based on the wild Pokémon's
  remaining HP all come into play."*
- The rest of the Battles topic (trainer-fight description, the "Moves" sub-header)
  remains accurate as-is and is unchanged.

---

## Theming System (SETTLED — v0.35, NEW)

- **Motivation:** the game's entire color scheme was 262 hardcoded hex instances (88 in the static `<style>` block, 174 scattered through JS-generated inline `style="..."` attributes) with zero CSS custom properties anywhere in the file. This section replaces that with a small set of CSS variables driving the whole visual identity, plus a player-facing picker.

### Token Model — Main + Accent
- **Two tokens, not three.** An earlier draft included a separate "Text" seed; it was folded entirely into Main — a single hue, ramped from darkest (backgrounds) to lightest (primary text), rather than three independently-picked colors.
- **Main** (1 seed color) → 4 derived values via one lightness ramp on the same hue:
  - `bg` — page/panel background (darkest)
  - `card` — card/tab-bar/button background
  - `border` — card/button/tab-bar borders
  - `text` — all text. Text *hierarchy* (primary names vs. secondary labels vs. tertiary captions like Level text or research-tested captions) is achieved via CSS `opacity` on this single value, not additional derived hues.
  - **Black seed:** gets its own floor approaching true `0%` lightness (not the ~8% floor shared by hue-based colors, which read as "dark gray" rather than black) — `bg` reaches `0%`, with `card`/`border` compressed tightly above it (`0/3/6/10` lightness steps) so the chrome reads as authentically black against a true-black anchor.
  - **White seed:** ramp direction flips (light-mode) — `bg` becomes the lightest value, `text` the darkest, rather than extending the dark-mode ramp further.
  - **Warm/yellow hues (30°–70°):** saturation is tapered on the background/card/border steps specifically — a fully saturated dark yellow is physically mustard/olive, not "dark yellow"; tapering keeps those steps a clean warm dark neutral instead of muddy sludge. The swatch preview itself also uses a per-color tuned preview lightness rather than one flat value across all 20 colors, since yellow needs to preview much brighter than e.g. blue or red to read as "yellow" at all.
- **Accent** (1 seed color) → 3 derived values: `dark` (pressed/active-state background, mirrors the existing `button:active` pattern already used in the real game, e.g. `button.danger:active`), `base`, `light`.
  - **Scope — Accent covers, and only covers:** header title + header border, active-tab underline, aide name, Battle Gym button, and all modal titles/borders (Pokémon detail modal, Day Care modal, Welcome modal, and the Destination/Mission modal — currently inconsistently red vs. light-blue across these; unified under Accent). *(v0.36: the map's selected-node ring, briefly moved to Accent here in v0.35, reverted to fixed gold — see "Map System — Fixed Palette Restoration." No longer part of Accent's scope.)*
  - Everything else that currently reads as "interactive-ish" but isn't brand/critical — informational captions, Level text, research-tested text — pulls from Main's `text` (at reduced opacity), not Accent.

### Fixed Constants (never theme-driven)
The following stay hardcoded regardless of theme choice, for the same legibility reasons as the existing HP-bar-state convention:
- `TYPE_COLORS` (the 18-entry type-chart map)
- HP bar states (high/mid/low)
- Success-green (primary/positive actions)
- Currency-gold
- Log-category colors (catch/evolve/damage/etc.)
- **v0.35 addition:** all warning/error states — fainted-Pokémon border, save-indicator error state, "Database not loaded" messages, "Need 1 TM" warnings, gym-battle-lost text. These previously reused the same red hex as the (now theme-driven) Accent color; consolidated onto the existing danger constant (`#e74c3c`, already used for damage-log/low-HP) so they read consistently as "something's wrong" independent of the player's theme.
- **v0.36 addition:** Map System colors — node fills, location labels, connector lines, and the selected-node ring (see "Map System — Fixed Palette Restoration").
- **v0.56 addition:** all `mapart.js` terrain colors, the fog, the label outline (`#14324a`) and the gate-line outline (`#3b4752`) — see Map System → World Map Look.
- **Implementation Note:** any new subsystem's colors must be added to this list explicitly, at the time that subsystem is built or first themed — a theme sweep pass will otherwise pull it into theme tokens by default, and if that subsystem's default colors happen to collide with the background/panel tokens (as Map System's route-node color did against the page background under v0.35's sweep), the result is a silent legibility regression rather than an error. This has already happened once (Map System, v0.36) — check this list before assuming any color is safe to leave untouched.

### Presets & Picker UI
- **20-color preset grid**, shared list for both Main and Accent: Red, Orange, Amber, Yellow, Lime, Green, Teal, Cyan, Sky Blue, Blue, Indigo, Purple, Violet, Magenta, Pink, Rose, Brown, Gray, Black, White.
- **Plus a custom color picker** alongside the grid, for unlimited freedom beyond the curated 20 — the grid is for fast/scannable browsing, the custom picker is the escape valve for anyone who wants an exact color.
- Black and White are included in the shipped set (not just a derivation-testing aid) — both use the special-cased ramp handling described above.
- **UI location:** inside the existing Info button/modal (see "Info Menu" above), new "Display" section.
- **Persistence (changed v0.57.1, Jack):** each device keeps its choice in `localStorage['pokeprof_theme']`, applied before the first paint, **and the choice is written into the save** (`theme:{main,accent}`, `null` if never picked). Loading a save onto a device (cloud, file or Restore previous) brings its colors with it; a save without colors leaves the device's own alone. On a normal start the device's own choice wins. Seeds are checked on the way in (`cleanThemeSeed()`). No SAVE_VERSION change: an older save simply has no `theme`. *Before v0.57.1 colors were deliberately device-only, so they were lost when a save moved to the Home Screen app.*
- **Default ("Classic") values:** Main = Blue, Accent = Red — chosen to most closely match the pre-v0.35 look, though not pixel-identical (the pre-v0.35 game used both red *and* light-blue as brand/interactive colors across different elements; Accent now unifies those under one seed).

### Screen Readers (SETTLED — v0.57, NEW)
- Buttons that only show a symbol get a spoken name, and pop-ups (`…-modal`, `…-popup`) are marked as dialogs, by one watcher on `<body>` (`watchPopups()`). Pictures have empty `alt` text because the name is always written beside them.

---

## Shop UI (SETTLED — v0.27, NEW)

### Category Condensing (full-tier shops only)
- Applies **only** to `shopTier: "full"` locations (currently Celadon City, 58 purchasable items). `basic`- and `lab`-tier shops (4 and 1 items respectively) remain flat lists — not worth condensing.
- Full-tier shop UI becomes a 2-level flow: category tiles → item list within the selected category, reusing the existing item-row/buy-button UI unchanged. A Back button returns from the item list to the category tiles.
- Category mapping, by each item's `itemCategory`:
  - **Evolution Items** — `evolutionItem` (38 items)
  - **Key Items** — `keyItem` + `hm` + `rod` + `tool` (4+6+3+2 = 15 items at v0.27; v0.52: 5+7+3+3 = 18 — HM Fly removed because it did nothing; HM Whirlpool and the SquirtBottle added for Johto's `requiresItem` gates, both on the standard HM/key-item row: `shopTier: full`, price 100, Trainer bag, once per aide; **v0.53: 7+8+3+3 = 21** — HM Rock Climb, the Rainbow Wing and the Johto Safari Pass added on the same row; Kanto's `safariPass` is shown as "Kanto Safari Pass")
  - **Consumables** — `ball` + `consumable` + `tm` (2+2+1 = 5 items)
- This is purely a shop-tier-scoped UI reorganization — no changes to `buyItem()`, pricing, or stock logic.

### Purchase Quantity Buttons (SETTLED — v0.27)
- Global change: every shop's buy buttons go from ×1 / ×10 / ×100 to **×1 / ×100 / ×1000**.
- Applies to every shop regardless of tier — same `buyItem(itemId, qty)` call as before, which already clamps to the max affordable quantity. No logic changes required, button-value-only.

### Pallet Town → Full Shop; Aide Hiring Relocated to Key Items (SETTLED — v0.44)
Pallet Town's `shopTier` changed from `"lab"` to `"full"` in `locations.js`; `aide-hire-2`'s `shopTier` changed from `"lab"` to `"full"` in `items.js` (`itemCategory` stays `"aide-hire"`). `SHOP_CATEGORY_MAP` gains `'aide-hire':'keyItems'`, surfacing it in the shop's existing Key Items tile alongside `hm`/`keyItem`/`rod`/`tool`. `buildShopItemRowHtml()` special-cases `item.effect==='hire-aide'`: renders a single button calling `hireAide()` directly (not `buyItem()` — `hireAide()` independently handles its own funds check and the `confirmHireAide()` emoji-picker flow), no ×1/×100/×1000, no bag-count display, disabled/hidden once `state.aides.length>1` (the same one-time-ever gate as before, just relocated). `buildHireAideButtonHtml()` and its standalone call in `renderParty()` are removed entirely, since the shop listing fully replaces it. This makes the previously-outstanding "`hasLab` boolean field" idea moot — Pallet Town now uses the real `shopTier:'full'` mechanism instead of a hardcoded `currentLocation==='palletTown'` check (struck from "Things That Are Future Goals").

### Once-Per-Aide Purchase Limit for Key Items (SETTLED — v0.44)
Applies to every item where `SHOP_CATEGORY_MAP[item.itemCategory]==='keyItems'` except the hire-aide item (governed entirely by the section above instead). Every other item in that group (`hm-*`, `pokeFlute`, `safariPass`, `silphScope`, `sSTicket`, `goodRod`/`oldRod`/`superRod`, `bicycle`/`coinCase`/`expShare`) is `bagType:"Trainer"` and `isConsumable:false`, so "already purchased by this aide" is fully answered by the existing `aide.trainerBag[itemId]` count — no new state needed. `buildShopItemRowHtml()` renders a single "Buy" button for these (no ×100/×1000 — never useful for a non-stacking one-per-aide item), showing a disabled "Owned" state once `(aide.trainerBag[itemId]||0)>=1` for the currently-shopping aide. `buyItem()` gets the identical check as a defensive backstop and clamps `qty` to 1 for these items regardless of the value passed in.

### `shopTier` String Comparison — Intended (Jack, Dec 2026; discovered v0.27)
- **Decided v0.54: intended, not a bug.** Full shops showing basic-tier items too is how Jack wants it. The notes below explain the mechanism and stay for reference.
- `getShopItems()` filters items with `i.shopTier<=loc.shopTier`, comparing tier values as **strings**, not by rank. Since `"basic"<="full"` is true lexicographically, a `full`-tier location's shop actually shows the union of `basic`-tier and `full`-tier items combined — not just its own tier, and `lab`-tier items are similarly excluded from `full` shops via the same string-ordering accident rather than deliberate rank logic.
- Concretely: Celadon City's category-condensed shop (see above) currently also surfaces Poké Balls, Potions, Revives, and TMs — all `basic`-tier — folded in alongside the intended `full`-tier catalog, because of this comparison, not because of the v0.27 category design itself.
- **Deliberately left unfixed in v0.27** — out of scope for the shop condensing change; flagged here for a future pass. Fix would replace the string comparison with an explicit rank map (`{basic:1, full:2, lab:3}` or similar).

### Selling Items (SETTLED — v0.57, NEW)
- **Selling.** A **Sell** view in every shop, listing what's in the Professor's bag that has a shop price: ×1, ×100, All. "All" asks first.
  - Price: half of what the shop charges right now, so $0 under AdminMode (otherwise free items could be sold for money). `sellPrice` in `items.js` overrides the half when it's filled in; all are empty today.
  - Never sellable: anything in an aide's own bag (badges, trophies, HMs, key items, rods, tools) and Hire Second Aide.
  - **TMs can't be sold (Jack, Dec 2026).** An aide left at a gym it has already beaten wins 1 TM per encounter, 120 an hour while away. At half price that would be $1,500 an hour against a normal income of about $60.

---

## Gym TM Rewards — Tiered Scaling (SETTLED — v0.31, revised)

- First badge win (regular gyms, tier 1–8): awards `tier+4` TMs (5 at tier 1, up to 12 at tier 8), replacing the previous flat 1 TM.
- Rematch win (badge already held — live re-tap of "Battle Gym," or the offline/mission-modal grind path): awards flat 1 TM. Previously 0 (the award function returned early once the badge was already held).
- Indigo Plateau (gauntlet, tier 9/10): unchanged, 0 TM always.
- Red (`requiresChampion`, tier 9/10, v0.54): 0 TM, like the League. Johto gyms follow the regular-gym rule.
- Applies identically to `awardGymWin()` (live) and `awardGymWinSilent()` (offline simulation).

---

## Individual Values (IVs) + Natures + Cached Per-Individual Stats (SETTLED — v0.31, NEW)

### Data Model
- `p.ivs = {hp,atk,def,spatk,spdef,spd}`, 0–31 each (standard mainline range).
- `p.nature` (string) — full standard 25-nature table (5 neutral, 20 that boost one stat +10%/reduce another −10%; nature never affects HP).
- `p.stats = {atk,def,spatk,spdef,spd}` — cached computed stats. HP remains represented by the existing `p.maxHP` field, not duplicated into `p.stats`.
- Both `p.ivs` and `p.nature` are rolled once, at individual creation, inside `makePokemon()` — covers every new individual (wild catch, egg hatch, starter) at a single choke point.

### Roll Timing (SETTLED)
IVs/Nature are rolled at the moment of capture/hatch/creation — **not** when a wild encounter first appears. Wild encounters are ephemeral (`enc` objects, no persisted identity) until a catch succeeds; a failed catch or flee never generated IVs to begin with.

### Dex-Complete IV Advantage Roll (SETTLED — v0.31, NEW)
- `rollIVs(dexId)` checks `isDexPageComplete(dexId)` (existing helper) at creation time. If that species' dex page is complete, each of the 6 IV stats is rolled **10× and the best kept**, instead of a single roll.
- Checked fresh at every creation — a species completed mid-game benefits immediately on its next catch. No retroactive reroll for individuals caught before completion.
- 🔬 icon added to the Pokédex grid cell (species overview) for any species where `isDexPageComplete(dexId)` is true. Species-level only — not applied to per-individual displays. **Resolves "Per-species dex completion tracking UI" from Future Goals** (partial — grid icon only, no dedicated tracking screen).

### Stat Calculation
- `calcStat(base, level, iv=0)` → `floor((2×base+iv)×level/100)+5`, then × nature modifier (1.1/0.9) if that stat is nature-boosted/-reduced, floored again.
- `calcMaxHP(sp, lv, dexId=null, iv=0, formName=null)` → resolves the species via `getPokemonEntry(dexId, formName)` if `dexId` given, else falls back to `SPECIES[sp]`; then `floor((2×base+iv)×level/100)+level+10`. Nature never applies to HP. (`formName` param added v0.33 for Same-DexId Branching Form Evolutions — after this section was originally written; call sites needing a specific form's base HP must pass it explicitly.)
- Default `iv=0` param means any call site that doesn't pass one is byte-identical to pre-v0.31 output — zero regression for `calcBST()`'s species-reference usage (`entry.bst`, unaffected) and `makeWildBattler()` (ephemeral pre-catch display).
- New central helper `recalcStats(p)` computes `p.maxHP` and `p.stats` together, called at every existing `maxHP`-recalculation site: creation, level-up, evolution (`applySpeciesSwap`), migration.

### Battle System (SETTLED)
- `calcBattleDamage()`/`getBattleSpeed()` read `attacker.stats.atk/.spatk`, `defender.stats.def/.spdef`, `p.stats.spd` directly — no IV/nature/formula logic inside battle functions themselves.
- Player-team battle copies (`runOneGymBattle`/`runOneGymBattleSilent`) carry `stats:p.stats` through, same as `maxHP` already does.
- Enemy trainer teams (`buildEnemyTeam`, rebuilt fresh each battle, never persisted) get flat IVs by tier: tiers 1–8 → IV 20, tier 9 (Elite Four/Champion first clear) → IV 25, tier 10 (any postgame rematch) → IV 31. All stats, no nature (neutral).

### Tyrogue Evolution Fix (SETTLED — v0.31)
- **Root cause:** Tyrogue's flat `pokedex.js` fields (`evolveMethod:"level", evolveLevel:20, evolvesIntoId:106`) were checked and auto-applied by `checkEvolution()`'s Path 1 *before* the branching `EVO_TREE` entries (Hitmonlee/Hitmonchan/Hitmontop, all previously `evolveMethod:"unknown"`) were ever reached — every Tyrogue evolved into Hitmonlee, unconditionally. Hitmonchan/Hitmontop were unreachable.
- **Data fix (Jack's Excel task):** `Pokedex` sheet, Tyrogue row — `evolvesIntoId`/`evolveMethod`/`evolveLevel` cleared to blank. `EvoTree` sheet, all 3 Tyrogue branch rows — `evolveMethod` set to `level`, `evolveLevel` set to `20`.
- **Code fix:** at level 20, `checkEvolution()` special-cases dexId 236 — compares already-recomputed `p.stats.atk` vs `p.stats.def` (IV + nature both baked in): Atk>Def→Hitmonlee(106), Def>Atk→Hitmonchan(107), tie→Hitmontop(237). Intercepts before the generic (dormant, previously unexercised by any other species) random-among-qualifying-branches fallback.
- Pokédex "Evolution Methods Tested" list stays unspoiled — shows generic "Level" for all 3 branches (v0.56.3 method names; was "Level Lv20") (driven by the `EvoTree` fields, unchanged).
- Evolution Chain diagram (`evoMethodLabel()`) gets a Tyrogue-specific arrow-label override: "Lv20 · A>D" → Hitmonlee, "Lv20 · D>A" → Hitmonchan, "Lv20 · A=D" → Hitmontop, replacing three otherwise-identical "Lv 20" labels.

### Dex List "BST" (SETTLED)
- `calcBST()` updated to sum `p.maxHP + p.stats.atk+def+spatk+spdef+spd` for a real individual — both call sites (display, sort-by-total comparator) now pass the actual Pokémon object instead of bare species+level, so it correctly reflects that individual's IV/nature, not just species+level.
- Unrelated to `entry.bst` (the static species-reference field on the Species Detail page), which is untouched.

### Pokémon Detail Modal Redesign (SETTLED — v0.31)
- Header: unchanged (dex#, nickname/species, catch #).
- **Name opens the species page (v0.56.5, Jack):** tapping the header (dex#, name) — dotted underline — closes the pop-up and opens that species' Species Detail page for the Pokémon's own form (e.g. Alolan Raichu's page) in Your Pokédex (`openSpeciesPageFor()`), wherever the pop-up was opened from. Back works as usual: to that family's Species Cards. (The pop-up has no sprite, so the name is the link.)
- Level/Gender — one line.
- Type — image badges (`typeBadge()`, matching the Species Detail page), not text.
- **Ability/Nature — one line** (moved up from separate lines).
- **Friendship — bumps down to its own line.**
- Height/Weight — one line.
- New stat table: columns HP/ATK/DEF/SATK/SDEF/SPD, with an IV row and a Current Stat row beneath, plain numbers (no colored bars). IV row shows a `+`/`−` marker on whichever stat that individual's nature boosts/reduces.
- Existing "HP: current/max" line (battle-injury status) is **kept**, separate from the table's HP column (full/max stat).
- Holder, nickname input, Block Evolution, moves, action buttons — unchanged.

### Perfect-IV / Shiny+Perfect Badges (SETTLED — v0.31, NEW)
- New helper `isPerfectIV(p)` — all 6 IV stats at 31.
- New helper `getRarityBadge(p)`: Shiny+Perfect → 🦄, Perfect only → 💥, Shiny only → ✨ (unchanged), neither → nothing.
- Applied **only** at true per-individual displays: party card, `showPokemonDetail` modal (including its standalone status line, now "💥 PERFECT IV" / "🦄 SHINY + PERFECT IV" as appropriate), Day Care parent-picker rows, both Dex list entry variants.
- **Not** applied to species-level aggregate indicators (evolution chain nodes, Pokédex grid, Species Detail header) — those stay shiny-only via `hasLiveShiny(dexId)`, unchanged.

### Pokédex-Wide Perfect IV / Unicorn Indicators (SETTLED — v0.40)
- Species-level aggregate indicators, reusing the exact `getRarityBadge()` convention above rather than inventing new emoji: 💥 for Perfect IV, 🦄 for Unicorn (shiny AND perfect IV on the same individual). Two new aggregate functions, mirroring `hasLiveShiny()`'s "any live individual of this species" pattern: `hasLivePerfectIV(dexId)`, `hasLiveUnicorn(dexId)`.
- **Suppression rule:** unicorn supersedes, doesn't stack — check unicorn first; if true, show only 🦄. Otherwise check shiny and perfect-IV independently.
- **Scope — all three sites the shiny badge already appears:** Pokédex grid cells, evolution-chain nodes, species detail page header. Official Pokédex mode is unaffected — it uses a decoupled "preview" concept (`dexOfficialShinyPreview`) rather than real ownership, and Perfect IV/Unicorn have no equivalent "official" concept to preview.

### Perfect-IV Species-Cap Exemption (SETTLED — v0.31, NEW; REVERSED v0.37)
- ~~`checkSpeciesCap()`'s auto-release-on-catch-overflow check extended from `if(caught.isShiny) return;` to also exempt `isPerfectIV(caught)` — mirrors existing shiny behavior exactly.~~
- ~~The manual cap-lowering sweep (`onSpeciesCapChange`) gets the same exemption — perfect-IV individuals excluded from the release-eligible pool alongside shinies, regardless of how low the cap is set.~~
- **v0.37 — exemption removed entirely.** Perfect-IV individuals now behave exactly like any normal individual for species-cap purposes: they count toward the per-species cap total, can trigger and receive Family IV Inheritance donation (see below), and can be released via either fallback path (batch-collect weakest-by-move-power, or manual cap-lower sweep) with no special protection. **Shiny exemption is untouched** — shinies remain fully exempt everywhere this section describes.
- Confirm dialog text (see "Per-Species Catch Cap" above) updated: *"shiny/perfect-IV Pokémon excluded"* → *"shiny Pokémon excluded."*
- Rationale: previously, a perfect-IV individual could never donate its IVs via Family IV Inheritance, since it short-circuited out of `checkSpeciesCap()` before reaching that logic — meaning a freshly-rolled perfect individual could never upgrade an existing weaker family member. Removing the exemption lets that donation actually happen.

### SAVE_VERSION
- 19→20 bump — see the central Versioning table for the migration (retroactive `ivs`/`nature` roll + `recalcStats()` for existing party/dex Pokémon, not repeated here).

### Nature Mint (SETTLED — v0.36, NEW; category corrected v0.44)
- New item `natureMint` — Excel: `consumable` category (was mis-set to `"tool"` in the data at some point after this spec, silently shop-grouped alongside reusable tools instead of Consumables; corrected v0.44, data-only, no code change), $100, shop tier Full, `requiresTarget: TRUE`, `bagType: Professor`.
- Poke-modal's Friendship line gets a "Change Nature" button, disabled at 0 Nature Mints owned.
- New nature-picker modal (layered like the move picker): lists all 25 `NATURES`, each labeled with its effect (e.g. "Adamant — +ATK/-DEF"). The individual's current nature is shown grayed out/disabled. Requires a confirmation step before committing.
- On confirm: consumes 1 Nature Mint, sets `p.nature`, calls `recalcStats(p)`, logs it, refreshes the poke-modal. `confirmNatureChange()` already correctly decrements bag stock on use, matching its `isConsumable: true` flag.
- No SAVE_VERSION impact (`p.nature` already exists since v0.31).
- **Implementation Note:** new UI elements must use theme tokens (`var(--accent)`, `var(--main-*)`) from the start, never a hardcoded hex — this button and its modal shipped with `#9b59b6` hardcoded in three spots instead of `var(--accent)`, a gap in Theming System's Accent scope that wasn't caught until v0.37.
- **Implementation Note:** don't use the native HTML `disabled` attribute when a control needs to give feedback on why it can't be used — `disabled` silently blocks click events, so clicking with 0 Nature Mints gave no feedback at all. Fixed (v0.37): `disabled` removed (dimming replicated manually via `opacity:0.4`), and clicking at 0 now opens a themed message modal explaining what's needed.

---

## Nickname-Triggered Evolution Branches (SETTLED — v0.31, NEW, revised v0.36)

- New `EvoTree` column `evolveNickname` (blank for most rows) — fully generic, species-agnostic. No dexId is ever referenced in this logic; it applies to any branch a nickname trigger is set on, present or future.
- New "Evolution Secrets" entry in the in-game Info menu (`INFO_TOPICS`) — general hint that nicknames can lock in certain evolutions, without spoiling species or exact trigger words.
- Jack's data task (any time, no code changes required): populate `evolveNickname` on whichever `EvoTree` rows desired — no hardcoded list, works on any row it's set on. Already near-comprehensive as of this audit: **86 of 109 EVO_TREE branches (79%)** have it populated, covering Raichu, Vileplume/Bellossom, Poliwrath/Politoed, Slowbro/Slowking, and most Alolan/Galarian/Hisuian form branches — well beyond the original Koffing/Weezing and Espeon/Umbreon pilot pairs.

### Full Exclusivity Lock (SETTLED — v0.36, corrects v0.31 design)
- The nickname lock is purely **exclusionary**, not a substitute qualifier. `getNicknameEvolveLock(p)` returns the one branch (if any) whose `evolveNickname` is a substring of the nickname (case-insensitive, trimmed) — or `null`. A lock does **not** make its branch fire early or bypass its natural condition (day/night clock, friendship threshold, move equipped, etc.). It only removes every *other* branch from consideration until the locked branch's own real condition is met naturally.
- **Implementation Note:** an exclusivity lock must be checked before natural-condition qualification narrows the candidate list, not after — the original v0.31 design let a nickname match win only among branches that had *already* passed their own natural condition check, which meant a lock could never override anything for mutually-exclusive natural conditions (e.g. day/night): only one branch was ever a candidate at all by the time the nickname check ran.
- Scope spans **all three** evolution touchpoints:
  - `checkEvolution()`/`applyEvolutionSilent()` — branch qualification is otherwise unchanged; the naturally-qualifying list is simply narrowed to the locked branch when a lock is active. If the locked branch isn't naturally qualifying yet, evolution just doesn't happen this check.
  - `professorAutoTestEvolutions()` — the background stone-testing sweep excludes any individual whose lock target doesn't match the item/branch being tested.
  - `applyItemEvolution()` — manual item use refuses (same style as the existing `evolveBlocked` message) if the target doesn't match the individual's lock.
- **UI:** poke-modal shows a lock indicator near the nickname field when active (e.g. "🔒 Locked — will only evolve into Espeon").
- Match stays substring-based. No SAVE_VERSION impact.

---

## Raichu / Alolan Raichu — Player-Choice Item Evolution (SUPERSEDED v0.33)

Fully superseded by "Same-DexId Branching Form Evolutions" below — the mechanism this section originally described (per-branch confirmation via `.filter()` instead of `.find()`) is still true, but the identity-collision bug it left unfixed (Kantonian/Alolan Raichu sharing `{method, intoId}`) is what the next section's fix addresses. See the Resolved Bug Index for the specific v0.31/v0.33 history; nothing here is current behavior on its own anymore.

---

## Same-DexId Branching Form Evolutions (SETTLED — v0.33, NEW, supersedes v0.31 Raichu section above)

### Scope
Any species where two `EVO_TREE` branches share a `toDexId` but differ by `toFormName` — confirmed affected: Raichu (Kantonian/Alolan, Thunder Stone), Sandshrew→Sandslash (Kantonian/Alolan, Leaf Stone), Marowak (Kantonian level-up/Alolan friendship-night), Weezing (Kantonian level-up/Galarian level-up). Fixed at the mechanism level — no per-species special-casing, applies automatically to any future dual-form branch pair too.

### Compounding Gaps (all keyed on dexId alone)
Any species where two `EVO_TREE` branches share a `toDexId` but differ by `toFormName` exposed the same underlying gap in four places at once: the `confirmedBranches` duplicate-guard (compared only `{method, intoId}`, so form-variant branches collided into one entry), Evolution Chain Visual's edge construction (dropped `toFormName`, rendering colliding duplicate boxes), `getPokemonEntry(dexId)` (always resolved the `formName: null` row — no way to fetch a specific alternate-form row at all), and individual Pokémon objects themselves (`applySpeciesSwap()` wrote `species`/`pokedexId` only, so an evolved Alolan Raichu was indistinguishable from a regular one everywhere downstream). Fixed at the mechanism level below — no per-species special-casing, applies automatically to any future dual-form branch pair too.

### Fix
- **New persisted field:** `p.formName` (string or `null`) on every Pokémon object, written by `applySpeciesSwap()` alongside `species`/`pokedexId`.
- **`getPokemonEntry(dexId, formName)`** — new optional second parameter fetches a specific form row; calls omitting it keep existing behavior (prefer `formName: null`).
- **`recordEvolution(fromDexId, toDexId, method, level, toFormName)`** — new 5th parameter. `confirmedBranches` entries become `{method, intoId, toFormName}` (see "Research State per Species" above); duplicate-guard now compares all three fields, so same-`intoId`/different-`toFormName` branches confirm independently.
- **`professorAutoTestEvolutions()`'s branch loop** passes `b.toFormName` through to `recordEvolution()`.
- **`applyItemEvolution(catchId, intoId, toFormName)`** — new 3rd param (see "Manual Evolution Trigger" above); resolves via `getPokemonEntry(intoId, toFormName)` so the correct specific form is applied, not always the base form.
- **`recalcStats()`** uses `getPokemonEntry(p.pokedexId, p.formName)` so base stats reflect the individual's actual form.
- **`getSpriteUrl()`** gains a `formName` parameter, threaded from every live-Pokémon call site (`p.formName`), so form-specific sprites resolve.
- **`getDisplayName(p)`** — for un-nicknamed Pokémon, appends the form when present: `"Raichu (Alolan)"` instead of `"Raichu"`. Nicknamed individuals are unaffected (nickname still takes priority, unchanged).
- **`SPECIES{}` name-keyed dict fix:** since form variants share the same `name` string (both are literally `"Raichu"`), the existing name-only key collides for them — this is the same class of collision already documented under "Species Identity — Always Use dexId" for Nidoran♂/♀, now confirmed to also apply to any same-name form pair. Fix: build a second, form-aware key (`name + '|' + (formName||'')`) alongside the existing name-only entry. The three fallback read sites (`renderParty()`'s growth-rate lookup; the two `getPokemonEntry(dexId)||SPECIES[p.species]` stat/speed fallbacks) build the compound key from the live Pokémon's `species`/`formName` when falling back from `getPokemonEntry()`. This gap was latent and harmless prior to v0.33 — no save could contain an alt-form individual before this fix existed to let one be created — but v0.33 is exactly what makes it reachable, so it ships in the same pass.
- **Evolution Chain Visual:** edges preserve `toFormName`; same-`toDexId`/different-`toFormName` branches render as separate side-by-side boxes, each labeled with its form (e.g. "Raichu" / "Raichu (Alolan)"), instead of colliding into duplicate nodes.

### SAVE_VERSION
- Part of the v0.33 SAVE_VERSION 20→21 bump — see the central Versioning table for the `p.formName` backfill migration, not repeated here. The accompanying `confirmedBranches` reset migration (see "Confirmation Requires a Live Candidate" above) is folded into the same pass, not a separate bump.

### Move-Picker, Battle-Math, and Display Fixes (SETTLED — v0.36, extended v0.34/v0.40)
- Several `getPokemonEntry(dexId)` call sites were still missing the individual's `.formName`, silently falling back to base-form data — the same class of bug this section already exists to prevent, found recurring in new areas:
  - `buildMovePickerHtml()` — TM picker showed only the base form's learnable move slots (e.g. Alolan Raichu's Psychic slot never appeared).
  - `openMoveSlot()` — viewing/upgrading a form-exclusive equipped move read the base form's power cap.
  - `confirmMoveAction()` — same fix, for consistency.
  - `calcBattleDamage()`/`getBattleSpeed()` — STAB and type-effectiveness silently used base-form typing during real battles. **This fix didn't work until v0.59:** both read the form, but the player's team was handed to the battle without it.
  - Watched-battle screen and battle-log lines — showed the base form's name mid-battle.
  - `getEvolutionDisplayText()` — a confirmed alt-form branch displayed using the base form's name.
  - `showPokemonDetail()`'s type/height/weight — read the base form's data for a form-variant individual, despite the stat table (fetched correctly elsewhere in the same function) already reflecting the true form-specific base stats.
- Fix: thread `.formName`/`toFormName` through all of the above. No SAVE_VERSION impact.
- **v0.59 — gym and League battles:** the player's team keeps `formName` when a watched, automatic or offline battle starts, and the watched-battle screen passes it to `getSpriteUrl()`. A Galarian Mr. Mime showed Kanto's sprite (shiny too) and fought as Psychic/Fairy instead of Ice/Psychic. Stats were always right. Some matchups change for any form whose types differ.
- **Implementation Note:** any copy of a Pokémon made for a battle must carry `formName`. Every later lookup falls back to the regular form without an error.
- **Poke-modal title duplication (v0.34):** the title concatenated `getDisplayName(p)` — which already appends `(formName)` for un-nicknamed form-variant individuals, see Nicknames — with a second, redundant `(p.formName)` append, producing e.g. "Raichu (Alolan) (Alolan)". Fixed by removing the redundant append.

---

## Cheat Codes — AdminMode, TurboMode (SETTLED — v0.32, revised v0.33)

- Purely live-derived, nothing persisted, no SAVE_VERSION impact — matches the v0.23 shiny-badge pattern (reflects current state only, no cached flag).
- Both cheats key on `p.id===1` — the literal first-ever catch, by permanent catch-order identity, never touched by evolution (`applySpeciesSwap()` only ever writes `species`/`pokedexId`/`formName`, never `id`) — checked against the **full `state.dex`** (every ever-owned individual, not just the active party — a boxed Catch #1 still activates either cheat), plus a nickname match (trimmed/lowercased).
- **Implementation Note:** anything meant to persist across evolution must key on catch-order identity (`p.id`), never species identity (`pokedexId`/`dexId`) — the same class of mistake as the dexId-identity pattern in Data Architecture, but inverted: here the bug was using species identity where permanent individual identity was the actual intent. AdminMode originally also required `pokedexId===19` (Rattata) and silently stopped working the moment Catch #1 evolved into Raticate; fixed v0.33 by dropping that check entirely.
- `isAdminModeActive()`: true if any individual in `state.dex` has `id===1` and nickname (trimmed/lowercased) equals `"adminmode"`.
  - `buyItem()`: when active, price is treated as `$0` for all shop purchases (both `professorBag` and `trainerBag` items) — funds check skipped entirely, full requested quantity granted, `state.funds` untouched.
  - Shop display shows `$0 ea` per item while active, for visible confirmation the cheat is live.
- **`isTurboModeActive()` (v0.33, NEW; interval revised v0.45.7):** true if any individual in `state.dex` has `id===1` and nickname (trimmed/lowercased) equals `"turbomode"`.
  - **v0.45.7 — interval now visibility-aware, not a flat 1s.** `getEncounterInterval(isOpen)` returns **2s while the tab is visible ("active", `!document.hidden`) and 6s while hidden/backgrounded ("idle")**, else the normal `ENC_INTERVAL_OPEN`/`ENC_INTERVAL_CLOSED`. Every site that sets `state.nextEncounterIn` — live `gameTick()`, mission-modal resets, initial party-member creation, and `processOfflineTime()`'s catch-up loop — reads through this helper instead of the raw constants. `processOfflineTime()`'s catch-up specifically uses the **idle (6s)** rate, since the elapsed gap it's simulating occurred while backgrounded by definition. Reasoning for the flat-1s → 2s/6s change: TurboMode's forced short interval means live play (while visible) runs a full, real (non-silent) encounter-and-render cycle every tick instead of the normal ~once-per-30-90-ticks — doubling the interval to 2s halves that sustained per-second cost while still being far faster than normal play; the idle rate being slower still (6s) matters less for direct CPU cost (a hidden tab isn't rendering) but changes how much of a long offline gap the iteration cap below can cover.
  - **Offline catch-up safety cap:** `processOfflineTime()`'s `while(remaining>=nextIn)` loop gets a hard cap (2,000 iterations). If a long offline gap is processed while TurboMode is active, remaining offline time past the cap stops simulating individual encounters — funds/friendship still accrue from `secsAway` directly, unaffected, only encounter-by-encounter simulation stops. **v0.45.7:** at the idle 6s rate (up from the old flat 1s), this cap now covers up to ~3.3 hours of real simulated time before the ceiling hits, versus ~33 minutes previously — reduces (but does not eliminate) how much of a very long TurboMode-active gap falls back to friendship-only credit. Originally added to prevent a real freeze/hang on reopen; **confirmed via direct testing (v0.45.7 investigation) that this loop was never actually the freeze's cause** — even at the old 1s rate with a realistic ~1,000-catch box, a full 4,000-iteration (2 aides) catch-up completed in ~1 second. The actual freeze source was misattributed here; see "Day Care Research Mode" below for the real cause. **Superseded v0.56.4:** the 2,000 cap is gone — see "Offline Catch-Up — 5-Second Limit & Progress Bar".
- Either cheat deactivates immediately (next check) if its nickname is changed or Catch #1 is released — no extra logic needed since nothing is cached; this is the intended "removing the nickname stops the mode" behavior, achieved for free by being purely derived.
- Precedent-setting pattern for future cheat codes via nickname parsing (see "Things That Are Future Goals").

### CheatN — Nickname-Triggered Release-and-Replace (SETTLED — v0.40)
Hooked into `saveNickname(catchId)`, checked *before* the literal nickname is applied: if the trimmed input matches `/^cheat(\d+)$/i` (case-insensitive) and the captured number is a real `dexId`:
1. If that `dexId` has more than one form in `POKEDEX_DATA`, show a picker modal listing every raw form (unfiltered — no Mega/cosmetic exclusion). Nothing is released or created until a form is chosen; cancelling leaves the original individual and its nickname-in-progress untouched.
2. Single-form species skip the picker and proceed directly.
3. Once the form is resolved: release the original individual (same mechanism as "Select Pokémon to Release" under Pokémon Storage), generate a replacement at the chosen `dexId`/form via `makePokemon()` **at the same level** as the one just released, taking the same held/boxed status and slot as the original.
4. **Shiny/Normal question (v0.43):** shown for **every** CheatN invocation, including single-form species (which previously replaced instantly with zero questions) — a `showCheatShinyPicker(catchId, targetDexId, formName)` modal with "✨ Shiny" / "Normal" buttons. `performCheatReplace()` takes a 4th param `isShiny=false`, setting `replacement.isShiny` post-creation (purely cosmetic) and adjusting the log message when true. Flow: single-form → shiny choice → replace; multi-form → form choice → shiny choice → replace. Nothing is created until the final choice is made.

If the captured number doesn't correspond to a real `dexId`, no special behavior fires — the input just applies as a literal nickname.

**Implementation Note:** required extending `makePokemon()` with an optional trailing `formName` parameter (default `null`, so all pre-existing call sites are unaffected) — it never supported spawning a specific form before this.

---

## Universal Selection Highlight (SETTLED — v0.39)

Standardizes the visual "selected" state across every selectable-item modal where a selection persists on screen (list stays visible, confirmed via a separate action) — full modal audit done v0.39, see below for what's excluded and why. Same treatment for single-select and multi-select.

**Standard:** 2–3px solid border in the accent color family (`var(--accent)` or `var(--accent-light)`, matched per-element to whichever the surrounding UI already uses for that element type — e.g. filled/dark backgrounds get the lighter variant for contrast), replacing whatever ad-hoc highlight (or lack of one) previously existed.

**Added (previously no highlight):**
- Mission destination picker (`renderDestList()`) — highlights the button matching `state._missionDest`; `selectMissionDest()` now calls `renderDestList()` after setting the destination so the highlight actually renders.
- Daycare breeding Parent B picker (`renderDaycareModalStep2()`) — `daycarePickerRowHtml()` takes a new optional `isSelected` param; highlights the row matching `daycareParentB`. Parent A (step 1) intentionally does NOT pass this param — picking a row there immediately navigates to step 2, so nothing persists on screen to highlight.

**Restyled (previously highlighted, inconsistent style):**
- Dex Type/Move-Type filter swatches (`openDexTypePicker()`) — was `outline:2px solid #fff`, now the standard border.
- Wander mode buttons (`selectWanderMode()`/`selectMissionDest()`) — was a full inline style-swap (border-color only, no explicit border-width, relying on the button's default) — now explicit `border:2px solid var(--accent)`.
- Theme custom-color swatch picker (`themeSwatchButtonHtml()`) — was `3px solid var(--accent-light)`, now the standard 2px accent.

**Explicitly out of scope:**
- Nature picker, Move add/change picker, TM-quantity picker, evolution-branch resolution — all fire their action and close the modal immediately on click; no selected-but-unconfirmed state ever persists on screen, so there's nothing to highlight.
- Map location node (SVG circle, map click handler) — structurally different (SVG `stroke`/`stroke-width`, not a CSS `border`) from every other case here; left with its existing gold-stroke treatment rather than forced into an ill-fitting spec.

No `SAVE_VERSION` impact — purely presentational.

---

*Generation-themed Silph Tower encounter floors were built and shipped in v0.39, then fully reverted in v0.39.1 due to a boot-time performance regression (~560ms added at every page load, worse on mobile) — not pursuing this approach again without a fundamentally different implementation.*

---

## Aide Roster & Hiring (SETTLED — v0.39.1)

Introduces a second aide, purchasable once. Restructures aide-owned state from singular fields into a `state.aides[]` array — **true parallel play**: two aides can be at different locations, on different missions, rolling encounters independently and simultaneously, every tick. This is a real architecture change, not a UI-only addition.

### Scope decision (confirmed)
Two aides run **fully in parallel** (not a "one active at a time" roster). Cost: `gameTick()`/`rollEncounter()`/`processOfflineTime()`'s per-tick simulation work now runs once per aide, so it scales linearly with aide count — permanent and compounding for any future 3rd+ aide, unlike the Silph Tower regression (which was a one-off fixable inefficiency, not an inherent cost of the feature). Accepted as the correct tradeoff for true parallel play.

### `state.aides[]` structure
Carl Oak is migrated into slot 0 (not special-cased separately from the new hire). Each aide entry owns:
- `id`, `name`, `emoji`
- `party` (was `state.party`)
- `trainerBag` (was `state.trainerBag` — **badges live here too**, as `itemCategory:'badge'` entries; no separate badge field needed, confirmed against `items.js`)
- `currentLocation` (was `state.currentLocation`)
- `missionDestination`, `currentEncounter`, `nextEncounterIn`, travel-path state (was `state.missionDestination`/`state.currentEncounter`/`state.nextEncounterIn`/etc.)

**`dex` (the box) is explicitly NOT per-aide — corrected in v0.39.3.** It shipped as per-aide in v0.39.1, which was wrong and directly caused a real bug: the box-browsing UI, breeding, and cheat-code detection all only ever read `aides[0].dex`, so anything Faraday caught himself was invisible and there was no way to assign anything to his party at all. `state.dex` is a single shared box (Professor-managed storage) across every aide — same "shared ledger" framing Jack applied to the log. Only the active 6-slot `party` is per-aide; any aide can be assigned any box individual, from either aide's own catches.

**Stays global/shared (Professor-owned, unaffected):** Pokédex/species-seen/caught records, `state.dex` (the box, corrected above), `state.funds`, Professor-side inventory (`state.professorBag`). Only party/inventory(+badges)/location/mission/travel state moves into `aides[]`.

**`SAVE_VERSION` bump required**, with a migration: existing saves' singular `state.party`/`state.trainerBag`/`state.currentLocation`/etc. get wrapped into `state.aides[0]` (Carl Oak, name/emoji preserved as `"Carl Oak"`/🧑‍🔬 — his existing emoji, not drawn from the new hire palette) on first load post-upgrade. **v0.39.3 — a second migration step**, since `dex` moved back out of `aides[]`: every aide's pre-existing `dex` array (not just `aides[0]`'s) is merged into the new shared `state.dex`, so a save where Faraday had already caught something doesn't lose it. Verified via a hand-crafted fake v26 two-aide save with a real individual in each aide's box.

**Who holds a Pokémon is stored by aide `id` (v0.60).** `p.holder` is the aide's `id`, or `null`. It used to be the name, and 35 places compared names, so a renamed aide would have lost its party's log lines, party evolutions and level checks. Use `holderAide(p)`, `holderId(p)` (for logs, `'general'` when nobody) and `holderName(p)` (for showing); never compare names.

### Hiring
- New Lab shop item, Professor-side purchase (`professorBag`), **$100**, `itemCategory` new value (e.g. `aide-hire`), **max 1 purchasable ever**. Precedent for a hard purchase cap needs establishing during implementation — no existing item currently enforces "buy once only," this will be new logic, not a reuse of an existing pattern.
- Purchasing immediately creates the second aide: fixed name **"M. Faraday"** (not player-editable), blank-slate `party: []` (player assigns from box manually — no starter given, unlike Carl Oak's `Rattata` at game init), blank `trainerBag` (starts with zero badges/items, same as a fresh aide would), starting `currentLocation: 'palletTown'`. **v0.55 (Jack): starts where it was bought** — the shop is the hiring aide's current location (any full shop: Pallet, Celadon, Goldenrod, New Bark), which is also Faraday's first heal spot.
- At purchase time, player picks Faraday's `emoji` from a fixed palette grid: gender-presentation × skin-tone head emoji (e.g. 👨🏻👨🏽👨🏿👩🏻👩🏽👩🏿🧑🏻🧑🏽🧑🏿 — ~9-12 options). This picker is Faraday-specific; Carl Oak's emoji is not reassignable through it.

### Map
*v0.60: colored pins over the map instead (Aide Pins and Jump Buttons).* Each aide renders its own emoji marker at its own `currentLocation`. Same-location collision: small fixed pixel offset (e.g. ~8px left/right of the node's true position) rather than a stacked counter-badge — chosen because it generalizes cleanly to 3+ aides at one node (fan out further) without needing a redesign later.

### Party/roster screen
Per-aide collapsible sections. **Fixed order, not reorderable:** Carl Oak always first (slot 0), Faraday second, any future aide appended after in hire order. Collapsed state still shows name, party, and badges — collapse is purely visual density control, never hides status info. Start/Recall mission control requires expanding that aide's section (not exposed in the collapsed view).

### Mission assignment
No shared/global mission modal entry point anymore. Each aide's section in the Party/roster screen gets its own "Send on Mission" button, opening the existing mission-destination flow scoped to that specific aide (destination picker, confirm, etc. — same flow as today, just invoked per-aide instead of globally).

### Box assignment (SETTLED — v0.39.3)
`assignToAide(catchId, idx=0)` and `unassignPokemon(catchId)` — the functions behind the Pokémon detail modal's "+ Party"/"− Remove" buttons — were still entirely hardcoded to Carl Oak through v0.39.2, on top of the `dex` field-ownership bug above: even after that's fixed, nothing let the player choose *which* aide received an assignment. Fixed together: `assignToAide()` now takes a target aide index (the heal-location gate checks that specific aide's own location, not always Carl Oak's), and the detail modal renders one "+ [Aide Name]" button per aide instead of a single hardcoded "+ Party". `unassignPokemon()` searches every aide's `party` to find whichever one currently holds the individual, rather than assuming Carl Oak.

### v0.39.5 — Comprehensive Carl-Oak-Hardcoding Audit
Triggered by real-play reports (a `checkSpeciesCap` crash, a cross-aide level-cap bug, Faraday's items missing from the bag, and a confusing "3 catches in a row" log read that turned out to be two aides' unattributed encounters interleaved). Jack asked for a full pass finding every place the code assumes Carl Oak specifically.

**Implementation Note — this is a recurring failure class, not ten independent bugs:** once a second aide exists, *any* function that reads `state.aides[0]` (or a Carl-Oak-specific field) directly instead of taking an aide index/reference will work correctly for Carl Oak and silently misbehave for every other aide — often invisibly, since Carl Oak was the only aide during most of development and testing. This pattern recurred across at least ten unrelated subsystems in one pass: species-cap checking (crashed on virtually any catch — a stale search pattern missed an arrow-param `a.dex` reference), level-cap lookup (`getLevelCap()` called with no argument — Faraday's Pokémon frozen at the wrong level), the bag/inventory modal (`showBagModal()` only built a section for `state.aides[0]` — Faraday's items invisible), wild-encounter log messages (no aide attribution, reading as one confused story instead of two parallel ones), mission-modal summary text, the Findings Report title, the entire watched gym battle system (`renderTeamOrderModal()`, `confirmTeamOrder()`, `runWatchedBattleLeg()`, `finishWatchedBattle()` — despite `watchedBattle.aideIndex` already tracking the real triggering aide; a second aide's battle would run and award the badge to Carl Oak's team), route-table/pathfinding `requiresItem` gating (`buildRouteTable()`, `buildTravelPath()`, `getReachableDiscoveredLocations()`, `computeMissionDistance()` — checked the wrong aide's inventory), the `in-party` evolution condition (`hasPartyMate()`), and shop purchases (routed into the wrong aide's bag). Every one of these had already been "fixed" once in a prior pass under the assumption that fixing the obvious call sites was sufficient — it wasn't. When adding a second (or third) actor to a previously-singleton system, audit for the literal string pattern *and* equivalent short-variable-name forms (`a.dex`, not just `aide.dex`), and verify by directly testing the second actor's own state, not just that the first one still works.
- **Audited and confirmed correct, no change needed:** every remaining `state.aides[0]` reference is now either a legitimate default parameter (safely overridable by every real caller), `loadGame()`'s migration fallback, `init()`'s fresh-game creation, or the Daycare/breeding lines — confirmed intentionally deferred (see "Explicitly out of scope" above).

### v0.39.6 — Badges/Level Cap Readout Restored, Genuinely Per-Aide
`buildAideCapReadoutHtml(aide)` renders "🎖 Badges: X/8 · Level Cap: Y" (+ Champion note if applicable) inline inside each aide's own expanded Party-tab section, computed from that aide's own `trainerBag` — resolves the display gap v0.39.5 flagged when it removed the old Carl-Oak-only `#badge-cap-display` element. Only shown once `TRAINERS_DATA` is loaded.

### Explicitly out of scope for v0.39.1
- Firing/releasing an aide once hired
- Reordering aides
- More than 2 aides (though the array structure and map-offset mechanic are both designed to extend cleanly to a 3rd+ if that's ever revisited)

### Implementation notes — deviations from the original spec above, and known limitations

- **Hiring is NOT routed through the location-based shop system.** `shopTier:'lab'` is referenced in pre-existing code comments but was never actually wired to any location or to `getShopItems()`'s `tierOrder` (confirmed dormant — same root cause as the earlier "duplicate poke-ball, shopTier:lab" bug history entry). Rather than risk touching the shared shop-rendering system for one narrow, one-time special purchase, hiring gets its own dedicated "🧑‍🔬 Hire Second Aide — $100" button directly in the Party/roster screen (shown only while `state.aides.length===1` AND at least one aide is at Pallet Town), wired to `hireAide()`/`showAideEmojiPicker()`/`confirmHireAide()`. The `aide-hire-2` item still exists in `items.js` (itemCategory `aide-hire`, `shopPrice:100`, `bagType:'Professor'`) for data-consistency/documentation, but its `shopPrice` is read for display only — the purchase itself bypasses `buyItem()` entirely. **Gating stays `currentLocation==='palletTown'` directly, NOT `shopTier`, confirmed as the settled approach** — Pallet Town's existing `shopTier:'basic'` already drives its normal field shop, and `shopTier` is a single value, not a list, so setting it to a Lab-specific tier would have silently removed that basic shop. Jack confirmed the fix (a separate `hasLab` boolean field, so both can coexist) as a real future idea, not urgent — see "Things That Are Future Goals" below.
- **`aide-hire-2` was added directly to the local `items.js` file, not via Excel/`converter.html`, at the time.** Copyable Excel row provided to Jack directly in chat. **Resolved, confirmed via cross-file audit:** Jack maintains JS data files as an exact mirror of their Excel-tab source, so the row's presence in `items.js` (verified with the correct `shopTier:"full"`) confirms it's in the real Excel Items sheet too — not at risk of being lost on a future regen.
- **v0.39.2 — the battle engine is now fully aide-parameterized, live AND offline/TurboMode.** `runWildEncounterLoop()`/`runWildEncounterLoopSilent()`, `runGymEncounter()`/`runGymEncounterSilent()`, `runOneGymBattle()`/`runOneGymBattleSilent()`, `awardGymWin()`/`awardGymWinSilent()`, `healPartyBeforeGymBattle()`/`healPartyFullBeforeGauntletLeg()`, `awardPerKOExp()`, `catchPokemon()` — all now accept an aide index (default 0, so every pre-existing call site stays correct). **`processOfflineTime()` was previously entirely single-aide-only** (confirmed during this pass — closing and reopening the app, or any TurboMode catch-up, only ever simulated Carl Oak) — rewritten into a per-aide `processAideOfflineTime(idx,...)`, called once per aide with its own full simulation budget (each aide's own `remaining`/`nextIn`/2000-iteration cap, not split between them). A second aide now genuinely earns their own badges, both live and offline.
- **Per-species cap (`checkSpeciesCap`) is global across all aides' boxes combined, not per-aide** — this was already the stated design intent in the function's own pre-existing doc comment ("regardless of aide count"), now actually implemented: `sweepSpeciesToCap()`/`checkSpeciesCap()`/`removePokemonFromBoxAndParty()` all operate on `state.aides.flatMap(a=>a.dex)`. A wild caught by Faraday can donate IVs to (or trigger release of) an individual sitting in Carl Oak's box, and vice versa.
- **v0.39.2 — alternating collision priority, resolving the v0.39.1 "simultaneous encounters" flag.** If 2+ aides both roll a brand-new encounter in the same tick, they're processed in alternating order — first collision Carl-first, next collision Faraday-first, flipping only on a genuine collision (not every tick). Implemented via a single shared `aidePriorityFlip` toggle used by both `gameTick()` and `processOfflineTime()`, so the same fairness applies live, backgrounded, and under TurboMode (TurboMode is this same loop on a shorter interval, not a separate code path — confirmed, not assumed). **Confirmed by Jack as accepted, not a gap:** whichever aide processes second in a colliding tick still has its `#enc-body` text overwritten by whichever went first. Jack's framing — the log/encounter feed is conceptually "the Professor's Ledger," a single shared record, not per-aide attribution that needs preserving — means this is the correct final design, not a placeholder awaiting a two-modal fix.
- *v0.60: time away now counts once per aide; the shared counter made it double (Offline Friendship Tick Parity).* **Friendship ticking (`advanceFriendshipTicks()`) is a single shared global timer, not per-aide** — when it fires, it ticks every aide's party together. This was already gameTick()'s design (documented in the v0.39.1 entry above); `processOfflineTime()` is now consistent with it rather than trying to give each aide their own independent friendship clock, which would have meant sequentially-run offline loops fighting over a counter that was never designed to be split.
- **`watchedBattle`** (the full-screen watched-battle flow, gym or gauntlet) stays a single global variable with an `aideIndex` field added, rather than becoming a per-aide array — deliberate: the player can only watch one battle at a time regardless of aide count, so blocking a second aide's gym-trigger button while one is in progress is correct behavior, not a limitation.
- **Still explicitly out of scope, unrelated to battle resolution:** Daycare/breeding, Pokédex rendering (`renderDex*`), nickname/nature/move-editing modals, and item-usage-target pickers are still hardcoded to `aides[0]` by default-param fallback. None of these block a second aide from fighting, earning badges, or catching Pokémon — they're player-driven UI interactions the player would trigger while looking at a specific Pokémon, and converting all of them was judged lower priority than the battle-engine fix Jack explicitly asked for. Confirmed via `grep` that ~50 functions still reference `state.aides[0]` in this category — a bounded, known backlog, not a hidden gap.
- **Two data-loss-adjacent bugs found during v0.39.1 implementation:** (1) `saveGame()` initially still wrote the pre-v26 flat single-aide shape even after `state.aides[]` existed — would have silently discarded any hired aide's entire save on every autosave; found via an actual save→reload round-trip test, not just "does gameTick throw." (2) `loadGame()`'s tail section referenced old singular `#btn-start`/`#btn-recall` DOM elements (removed during the Party-tab restructure), throwing and getting silently swallowed by `loadGame()`'s own try/catch — a fully valid, correctly-migrated save would still report "load failed." Both fixed, covered by regression tests.
- **Verification:** 95 automated assertions across 11 jsdom-based test scripts (fresh boot, full mission flow, dual-aide `gameTick()` stress test, full save→reload round-trip, map rendering with both aides at the same location, full hire-flow, a complete realistic session end-to-end, a dedicated battle-engine test confirming Faraday's gym win credits his own `trainerBag` specifically not Carl Oak's, a CSS-layout regression test, a dedicated test assigning a box Pokémon to Faraday specifically, and a migration test using a hand-crafted fake v26 two-aide save to confirm no data loss when `dex` moved back to shared).

### Migration Correctness Lessons (v0.39.4)

Two data-loss bugs surfaced after real extended play (20 Pokémon across two aides, worked fine live, reload wiped the entire box) — both in `loadGame()`'s migration logic, both missed by v0.39.3's own tests.

- **Implementation Note — infer format from a direct structural check, not a sibling field's presence.** The v27-vs-v26 dex-source check used `s.aides && s.aides.length` to mean "this is a v26 save, dex is nested per-aide" — but `s.aides` exists on every save from v26 onward, including v27+ saves where `dex` is already correctly shared and top-level. Every reload of an already-migrated save re-derived `dex` from a per-aide field that doesn't exist there, silently producing an empty array. Fixed with a check on `s.dex !== undefined` itself — the field actually in question — instead of inferring format from something merely correlated with it.
- **Implementation Note — a per-object fix written against a single hardcoded instance doesn't generalize to a collection for free.** The party↔dex re-link (`state.party = state.party.map(...)`, restoring shared object references after a JSON round-trip) ran against the old flat `state.party` field during migration and never touched any additional aide's party — Faraday's party held disconnected copies after reload. Fixed with a second re-link pass, after the `aides[]` wrap completes, looping every aide.
- **Testing gap:** v0.39.3's migration test only covered the v26→v27 upgrade path (a hand-crafted v26 fixture), never reloading a save already in native v27 format — the actual scenario every real player hits on their second-and-later session. The round-trip test also only asserted on `aides[1].party`, not `state.dex`, missing the empty box entirely. Fixed: the round-trip test now populates a realistic ~20-Pokémon box split across two aides, asserts `state.dex.length` directly, verifies reference re-linking for both aides, and reloads twice to rule out a one-shot fluke.
- No `SAVE_VERSION` change — this was a load-logic bug, not a schema change; `saveGame()`'s output was already correct in v0.39.3, only the *reading* of it was broken.

---

*Generation-themed Silph Tower encounter floors were built and shipped in v0.39, then fully reverted in this version (v0.39.1) due to a boot-time performance regression (~560ms added at every page load, worse on mobile) — not pursuing this approach again without a fundamentally different implementation.*

---

## Version-to-Section Index (v0.40 through v0.44.4)

Every item shipped in these versions has been relocated to its topical section — nothing below is unique content, only a map from version number to where it actually lives, kept for anyone tracing a change back to when it shipped.

| Version | Items | Where they live |
|---|---|---|
| v0.40 | 7 | Day Care System (multi-aide access), Combat System (EXP Share), Pokémon Storage (ball-avoid toggle, Select Pokémon to Release), Gym System (passive/idle gym battles), Cheat Codes (CheatN), IVs/Natures cluster (Perfect IV/Unicorn indicators) |
| v0.41 | 4 | Game Loop (Render Focus-Guard), Encounter Methods (Gym Battle badge-aware checkbox), Map System (gym badge info), Pokémon Storage (Species Detail form-selection fix) |
| v0.42 | 3 | Branching Evolutions (`fromFormName`/`requiredGender`), Shedinja Creation (`shed`), Resolved Bug Index (Rockruff casing — since resolved) |
| v0.43 | 9 | Mission Modal — Wander Mode (discovery-ignoring) and Destination Sorting (level range), Data Architecture/Sprites (shiny-aware `spriteUrl`), Map System (missing-item gates), All Catches View (bidirectional sorting), Log Tab (Custom log view), Info Menu (`INFO_TOPICS` extraction), Pokémon Storage (Rattata #1 protection), Cheat Codes (shiny/normal question) |
| v0.44 | 15 | Evolution Research System (party-priority reservation), Mission Modal — Destination Sorting (location markers) and Wander Mode (tie-break, stale-destination fix), Shedinja Creation (auto rule-out), All Catches View (friendship display, Has Nickname filter), Day Care System (Ditto-first sorting, Research Mode), Pokémon Storage (universal species-cap enforcement), IVs/Natures cluster (Nature Mint category fix), Shop UI (Pallet Town full shop / aide-hire relocation, once-per-aide purchase limit), Gym System (post-wipe exclusion flag), Onboarding (Gym Battle Default question) |
| v0.44.1 | 2 | Mission Modal — Method Selection (newly-unlocked methods self-heal), Gym System (EXP batching). Versioning correction starts here — every prior v0.44-line delivery after the initial build was mislabeled "v0.44" instead of incrementing; see workflow.md for the standing rule going forward. |
| v0.44.2 | 1 | Gym System (Watched Gym Battle — Battle Gym button fix) |
| v0.44.3 | 2 | Revive Logic and Pre-Encounter Healing (both fixed to revive every fainted member per cycle, unconditionally, not gated behind an encounter rolling — see Trainer Battle System), dead code removal (`evoArrowDownHtml()`, see Branch Line-Break) |
| v0.44.4 | 2 | Combat System (Avoid Capped Species Toggle — first full spec written, and its HP-floor interaction bug fixed), version display (single `GAME_VERSION` source of truth, see Game Loop) |
| v0.45 | 7 | Evolution Chain Visual (per-form edge resolution + discovery gating), Data Architecture/spreadsheet (family-number renumbering + `FullFetcher.html` derivation logic), Map System (per-aide gated-connection lines, Map Zoom & Pan, Region Tabs), Mission Modal — Wander Mode (third "random" metric) |
| v0.45.1 | 3 | Evolution Chain Visual (`formsDiscovered` load-restore bug + self-heal, line-ordering fix, Two-Word Label Line Break for arrow/method labels) |
| v0.45.2 | 3 | Evolution Chain Visual (Two-Word Label Line Break extended to form-name node annotations, Evolution Item Display slug-vs-name fix), Branching Evolutions (`applyEvolutionSilent()` `fromFormName`/`requiredGender` parity fix) |
| v0.45.3 | 3 | Evolution Chain Visual (non-evolving-form line-drop fix, redundant breeding-placeholder fix), Day Care Research Mode (per-egg switch loop, replacing the one-switch-per-call cap) |
| v0.45.4 | 4 | Research & Pokédex (Research Log — Per-Form Identity, replacing the shared-per-dexId research record; Three-Bucket UI now per-form), Tech Stack (canonical-current-version note), data-only `evotree.js` slug fix (Vulpix/Growlithe/Graveler base rows), Resolved Bug Index |
| v0.45.5 | 12 | Research & Pokédex (Wild Encounter Form Resolution — encounters gain `formName`, wild catches/EXP/sightings resolve the correct form), Pokémon Storage (Permanent vs. Temporary Form Nature — new `formNature` Pokédex column splits species-cap pooling per form for Permanent-nature species), Data Architecture (`formNature` schema addition), doc correction to stale v0.36 Per-Form Species Detail Navigation line |
| v0.45.6 | 3 | Species Detail Form Selection (Form-Tab Button Wrapping), Evolution Chain Visual (Two Rendering Modes — Overview vs. Single Line Per Selected Form; Temporary- and Cosmetic-Nature Forms Excluded from Chain Fan-Out), Pokémon Storage (`formNature` gains third value "Cosmetic") |
| v0.45.7 | 4 | Research & Pokédex ("Hide Fully Researched" toggle, new), Day Care Research Mode (`findResearchPair()` O(n²) freeze bug — the actual cause of reported reopen freezes, previously misattributed to TurboMode/offline catch-up), Cheat Codes (TurboMode interval now 2s active/6s idle, was flat 1s), Species Cap Enforcement (release-priority bug fix — move-power ranking now always decides the release target; IV donation is a bonus on that target, not an independent path that could consume a different, possibly trained, individual) |
| v0.47 | 6 | Save System & Cloud Save (new — optional Google sign-in, gzip-compressed chunked Firestore save, daily auto-backup, Export/Import, restore-previous, size readout; `firestore.rules`), Game Loop (Render Performance — Dex renders only while visible, `POKEDEX_DATA` lookup indexes, group-once Dex views), Evolution Method Rule-Out (Same-Method Multi-Branch Completeness + SAVE_VERSION 34 cleanup), Evolution Chain Visual (`?` hint kept while a shown node still has unfound branches), Shedinja creation (records its branch + bookkeeping, offline parity), repo cleanup (stray lowercase `design.md` removed), Tech Stack (Firebase), Versioning (stale "current save version" line corrected) |
| v0.47.1 | 1 | Save System & Cloud Save (sign-in works in iPhone Chrome: `authDomain` moved to `snipesmcgeee.github.io` with self-hosted helper files, redirect flow on iOS non-Safari browsers, clearer blocked-sign-in message) |
| v0.48 | 3 | Wander v0.48 (visible-only pool, unexplored-first for Encounters/Catches, one-pick exclusion after a wipe, gym push at the level cap, Random re-picks on arrival and wipe from encounter areas + unexplored places; `state.visitedLocations`), Render Performance (All Catches updates rows in place), Versioning (SAVE_VERSION 35) |
| v0.48.1 | 1 | Pop-up Sizing on Phones + Pinned Mission Buttons (new — `dvh` caps + `overscroll-behavior:contain` on every pop-up; sticky Cancel/Dispatch) |
| v0.49 | 3 | Hide Fully Researched (forms count), Living Dex Toggle (new — per-form grid, badge row, clickable progress-bar filters, obtainable-form total), Shiny Cap + Caps Count Every Held Copy (new; reverses v0.38 box-only counting), Versioning (SAVE_VERSION 36) |
| v0.49.1 | 2 | Species cap pools symmetric (Permanent/Cosmetic forms always their own pool), Dex Pages Completed counts every form page as completed / seen |
| v0.50 | 3 | Render Performance (Party draws only while visible, write-if-changed), Live/Offline Parity (shiny location count + cap, wipe heal + marker both paths, no extra offline travel step after a re-routed gym loss), Per-Form Edge Resolution (branch data wins over the flat edge in actual evolution — Espurr/Bergmite) |
| v0.51 | 3 | Save System (Per-Record Storage in IndexedDB, batched 2-minute writes, async boot, verified one-time migration, legacy key kept until v0.54, storage readout), Versioning (SAVE_VERSION 37), Resolved Bug Index (iPad storage growth) |
| v0.52 | 7 | Wild Encounter Table Rules (new — formulas, levels, gating, added species, Johto decisions, floor mapping from game map files, table set = the game's, Mt. Ember mapping; Kanto/Sevii rebuilt from exact game data by `tools/encounter_builder.py`; Mt. Ember outside Rock Smash added), Data Pipeline (repo data files are the source of truth; Excel and `converter.html` retired), Shop UI (HM Fly removed; HM Whirlpool and SquirtBottle added), Versioning (SAVE_VERSION 38 — Fly refund, `dexListPrefs`), Tech Stack, All Catches View (Hide Lv 100 filter; sort/direction/filters remembered), Stats + Resolved Bug Index (Total Sightings counted once per encounter) |
| v0.53 | 8 | Johto Region (new — 95 locations, 109 links, gates, heals/shops, travel times, floor matching, added species), Wild Encounter Table Rules (Johto built: Gold/Silver/Crystal + HG/SS sources, legendary tiers, Kanto legendaries retiered), Travel & Location System + Map System (two-item gates via `hasGateItems()`), Shop UI (HM Rock Climb, Rainbow Wing, Johto Safari Pass; Kanto Safari Pass renamed; 21 key items), Versioning (no SAVE_VERSION bump) |
| v0.53.1 | 2 | Mission Modal — Method Selection (a method is disabled only when none of its rows are open to the aide), Wild Encounter Table Rules (Mew removed from the Poké Flute tables) |
| v0.53.2 | 3 | Wander v0.48 (skips places with every wild method unchecked), Gym Building Guide — New Regions (new), Resolved Bug Index (two untyped gym moves) |
| v0.54 | 13 | Travel & Location System (Ships — sailing time by sea distance, Sevii Transit Hub removed, direct ferries; Pathfinding — fewest encounters), Map System (Full World Map, sea lanes), Gym Building Guide (move caps; Johto Gyms and Red built), Gym System (badges across regions, League at any 8, `requiresChampion`), Aide Panel (first 8 badges, View All, Legend Ribbon, collapsed location, Johto portraits), Added Species for Johto (Bug-Catching Contest, gifts), Shop UI (`shopTier` intended), Resolved Bug Index (38 moves over caps), Outstanding Data Tasks (cleaned), Versioning (SAVE_VERSION 39) |
| v0.54.1 | 6 | Wander v0.48 (gym push only where it can raise the cap: League-only at 8+ badges, none after the Champion), Level Cap (Info copy, assign message), Info Menu (`info.js` hand-maintained; Objectives: League wording, Collect Every Badge, Defeat Red), Gym Building Guide (new-region checklist), Gym System (tier 10 everywhere = 16 gyms; Kanto cap note), Versioning (no SAVE bump) |
| v0.55 | 9 | Onboarding (Start Region Choice), Aide Roster & Hiring (starts where bought), Pokémon Storage (Release from the Card), Day Care (Day Care Network), Research & Pokédex (encounter % text), Encounter Methods (Celadon/Goldenrod Game Corner prizes rule), Gym Building Guide (New Region Checklist), Outstanding Data Tasks (Backlog: encounter extras audit, map look, Pokéathlon), Versioning (no SAVE bump) |
| v0.56 | 15 | Tech Stack (`mapart.js` + `tools/map_build.py` listed; script-tag list), Map System (World Map Look built — `mapart.js` terrain, discovered-only roads/towns, fog of war, dungeon dots, tunnels, label and gate-line outlines, dot placement rules, map build `tools/map_build.py`; Full World Map sea lanes redrawn), Travel & Location System (Map-Look Data Changes — Power Plant Surf gate, name fixes, positions; Ships recomputed on the drawn map), Johto Region (positions), Gym Building Guide (New Region Checklist map items), Theming (Fixed Constants), Outstanding Data Tasks (map look built), Versioning (SAVE_VERSION 40) |
| v0.56.1 | 1 | Map System → World Map Look (drawn as a picture for speed — canvas under the SVG, sharpen when you stop; fog clears wherever the nearest place is discovered; ferry lanes reveal; fixed rectangle 5 squares past the furthest places as `bounds`). No save change. |
| v0.56.2 | 6 | World Map Look (picture re-measured on map size change; fog outlines half a square at 30%), Pop-up Sizing (10 missed pop-ups capped; pinned-button rule), Findings Report (scroll + pinned Got it), Day Care Location & Slots (one slot per Day Care discovered, bought slots kept), Pair Selection UI (goal-first family-box picker, pinned footer), New Region Checklist (Day Care adds a slot), Resolved Bug Index. No save change. |
| v0.56.3 | 7 | Move-Based Evolution (power rule: own-type move must be maxed, any other type any power; "(Max)" label; all 20 listed; `evolveLevel` cleared on `use-move` rows; Clobbopus Dark Physical), Evolution Display Text (chain-arrow wording; confirmed branches before "Does not evolve"), Three-Bucket UI (N/N shows the methods that work + "All evolution methods tested"; method names), Species Detail Page (Encountered At collapsible, closed by default), Gym System (wording: 16 gyms; badges 9–16 before the Champion), Tyrogue Evolution Fix (method name), Resolved Bug Index (3). No save change. |
| v0.56.4 | 7 | Offline Catch-Up — 10-Second Limit & Progress Bar (5 seconds until v0.59; new; replaces the 2,000 cap), Info Menu (Evolution Thresholds text), Species Detail Page (Encountered At method names), Dex Navigation (Collapse Menus), Log Tab (Custom filters: 41 toggles, kinds, kept-forever list, sources), SAVE_VERSION History (41), Resolved Bug Index (3). |
| v0.56.5 | 7 | Number Format (new: commas over 999, Pokédex numbers plain), Offline Catch-Up (time as d h m s), Mission Modal — Method Selection (readable names), Pokémon Detail Modal (name opens the species page), Friendship evolutions (`isFriendshipMethodMet()` on every path), Resolved Bug Index (1). No save change. |
| v0.56.6 | 4 | Mission Modal — Location Markers (leader's type chip), `gymType` field on Items (new), All Catches View — Sorting (forms in order). No save change. |
| v0.56.7 | 5 | Log Tab (Fully researched line + toggle, kept forever, Condensed), Dex Navigation (Families open in place, "Species ›" link), "Hide Fully Researched" Toggle (three settings: Off / Hide / Only), SAVE_VERSION History (42 — `completeLogged`, backfill of pages already complete), Versioning (current save version line corrected). |
| v0.56.8 | 5 | Wander v0.48 + Pathfinding (land route whenever there is one, `avoidShips`), All Catches View — Sorting (Friendship), Dex Navigation (Collapse Menus on every Dex screen, Log and Map; stays collapsed) + Log Tab, Map Detail Panel (decimals in Observed Encounters), Encounter Log (catches logged where seen), Resolved Bug Index (2). No save change. |
| v0.57 | 14 | Save Protection (new), Images — Our Own Copy (new), Radio, Swarm and Headbutt Homes (new), Pokédex Compared with PokéAPI (new), Selling Items (new), Living Dex Toggle (Shinydex), Info Menu (live Objectives, What's New, privacy), Map System (locks, label size, notes), Theming System (screen readers), Branching Evolutions (Dunsparce), Data Pipeline, Future Goals, Road to v1.0, Resolved Bug Index. No save change. |
| v0.57.1 | 2 | Save Protection → Home Screen App Edges (new: top bar, bottom space), Theming System → Persistence (colors saved with the game). No SAVE_VERSION change. |
| v0.57.2 | 1 | Save Protection → Home Screen App Edges (spacing setting, blur bar switch, tighter defaults). Display screen no longer says colors are device-only. No SAVE_VERSION change. |
| v0.58 | 15 | Hoenn Region (built), Hoenn Gyms, League and Steven (new), Measured Travel Times (built), Ships (two sailings changed, seven added), Mission Modal — Region Picker (new), Method Enum (`dive`), World Map Look + World Plan (new land, bounds, edges, speed), Day Care Network (five), Start Region Choice (Hoenn), New Region Checklist, Johto Region (Bell Tower split), SAVE_VERSION History (43, load gate is a range), Balance run, "Vermilion City" spelling, Outstanding Data Tasks. |
| v0.59 (list approved by Jack Dec 31, 2026; built the same day) | 16 | 1 Page and Files Match After an Update (new) · 2 Discovery (every load), Migration-Wipe Gating (exception) · 3 this document: Versioning (release order), New Region Playbook, Road to v1.0, Future Goals · 4 What's New (wording approved at the end) · 5 Map Rings and Legend (new), Mission Modal — Location Markers · 6 Images — Our Own Copy (9 portraits; `pokeprof-assets`, merged first) · 7 Region Names (new) · 8 Move-Picker, Battle-Math, and Display Fixes · 9 Hoenn → Safari Zone Gate (new), Label Positioning (`labelSide`) · 10 Healing Spots (new) · 11 Offline Catch-Up, Local Save · 12 Full World Map (region buttons, LOG label) · 13 Full World Map (zoom limit) · 14 Split Floors (new: real paths in 12 dungeons, every HeartGold/SoulSilver estimate measured), Hidden Halves and Waypoint-Only Places (new) · 15–16 Aide Panel (buttons on top, bigger sprites), EXP Share. SAVE_VERSION 44. |
| v0.60 (list approved by Jack Jan 2, 2027; built the same day) | 17 | 1 Only Forms You've Seen (new), Per-Form Species Detail Navigation · 2 Picking Your Own Moves (new), Watched Gym Battle · 3 Gym Trainers (new), New Region Playbook (steps 12, 13) · 4 Playing Without Internet (new, `sw.js`), Save Protection · 5 Offline Friendship Tick Parity · 6 Data Pipeline (`encounters.js` packed), Code Style (comments trimmed) · 7 Aide Roster (holder by `id`) · 8 Pokédex Compared with PokéAPI (Gmax weight, unpublished Mega abilities, Mega Zygarde), Evolution Chain (no battle forms) · 9 Choosing How Many TMs (new) · 10 Aide Pins and Jump Buttons (new) · also Document Maintenance Rules 7–8, Future Goals (sorted backlog). SAVE_VERSION 45. |


*Note: the v0.45.7 row above shipped to players as **v0.46** (renamed at the last moment before release; there is no live v0.45.7).*

`SAVE_VERSION`: 27→28 (v0.40), stays on 28 (v0.41–v0.43), reaches 30 across two bumps (v0.44), no bump (v0.44.1–v0.44.4), 30→31 (v0.45), no bump (v0.45.1–v0.45.3), 31→32 (v0.45.4), 32→33 (v0.45.5), no bump (v0.45.6 — display-only), no bump (v0.45.7/v0.46 — bugfixes + UI-only, no schema change), 33→34 (v0.47 — research cleanup migration only), no bump (v0.47.1 — sign-in only), 34→35 (v0.48 — `visitedLocations`), no bump (v0.48.1 — display-only), 35→36 (v0.49 — shiny cap), no bump (v0.49.1), no bump (v0.50), 36→37 (v0.51 — storage move, no new fields), 37→38 (v0.52 — Fly refund cleanup; additive `dexListPrefs`), no bump (v0.53 — Johto data, two-item gates), no bump (v0.53.1), no bump (v0.53.2), 38→39 (v0.54 — `badgeOrder`, hub removed), no bump (v0.54.1 — copy + gym push), no bump (v0.55 — start region, Day Care network and Goldenrod Game Corner are data/UI only), 39→40 (v0.56 — aides moved off the Power Plant without Surf), no bump (v0.56.1–v0.56.3), 40→41 (v0.56.4 — kept-forever log list and Custom log toggles), no bump (v0.56.5–v0.56.6), 41→42 (v0.56.7 — `completeLogged` on research pages, fully researched backfill). 42→43 (v0.58 — discovers places behind links added to visited places), no bump (v0.59 — the v0.58 step now runs on every load; no new saved fields).

---

## Things That Are Future Goals (Do Not Implement Yet)

**The backlog, in Jack's order (Jan 2, 2027).** Everything here waits until he picks it.

1. **Aide system — v0.61.** Renaming an aide, changing its look, reordering, more aides, skills and perks, letting one go or benching it (badges belong to the aide). **Open questions (Jack decides):** how a new aide joins (current idea: recruit one in each region's lab town), how the map shows paths for more than two (idea: only the selected aide's).
2. **Regions:** Sinnoh, Unova, Kalos, Alola, Galar, Paldea, then Other (Hisui). DLC areas are part of their region.
3. **Mega Evolution and Gmax** as something a Pokémon can do, with its icons. (Their pages in the Official Pokédex are done, v0.60.)
4. **Trainer Tower, Battle Frontier, Battle Resort, Trainer Hill** — long term, built as one shared system.
5. **Pokéathlon Dome minigames** — long term.

**Dropped by Jack:** height and weight charts (Pokémon have no sizes of their own; maybe if a fan asks; the official height and weight stay as they are), sound, contests.

**Done since the old list:** watched battles v0.29, selling v0.57, Shinydex v0.57, gym trainers, picking your own moves and playing without internet v0.60. `swarm` and `honey` are purposely left out (Encounter Methods → Method Enum).

---

## Road to v1.0 (PLANNED — Dec 2026, Jack)

**No rush (Jack):** finishing this list doesn't mean 1.0 ships. 1.0 happens only when Jack decides it's ready.

**Build plan (Jack, Dec 2026):** everything on the pre-1.0 list is built as **one version, v0.57**, delivered once — a long list is no reason to split versions. Then:
1. v0.57 ships with the full list.
2. Jack exports a backup, then plays it on his real save.
3. Bugs found are fixed in v0.57.1, v0.57.2 and so on.
4. If and when Jack is happy with it, it's labelled v1.0 and launched. No separate v0.99 release candidate.

**Status: v0.57 is live (merged Dec 29, 2026).** Everything on the pre-1.0 list is in it:
- Save safety, crash notice, Home Screen install → Save System → Save Protection
- Own copy of the images → Data Architecture → Images
- `formtriggers.js` and `converter.html` removed; README written
- Privacy page, What's New, fan-project note, live Objectives → Info Menu
- Selling → Shop UI · Shinydex → Living Dex Toggle · two-aide check (tested, no gaps found)
- Johto trim → Johto Region → Radio, Swarm and Headbutt Homes · Pokédex check → Data Architecture
- "Coming later" notes, locks, bigger map labels → Map System · screen readers → Theming System

**After it's live (Jack):**
- On a real iPhone: ~~add to the Home Screen, sign in and move a save by cloud~~ **works (Jack, Dec 29, 2026)**; it showed the edge and color problems fixed in v0.57.1. ~~Moving a save by file there hasn't been tried.~~ **Works too (Jack, Dec 31, 2026). Nothing on the pre-1.0 list is left.**
- Cloud account check: **settled Dec 27, 2026.** Jack's Safari save and Chrome test game use two separate Google accounts, so they don't overwrite each other.

**Balance run (Dec 26, 2026; 4 simulated players, one aide, always away, Kanto start):**
- First badge 18–22 h, 8 badges 122–127 h, League 140–146 h, Red 148–154 h. With the game open, encounters come 3 times as fast, so Red is roughly 45 h by encounter count. Money stayed tight until badge 7 (under about $500 most of the time) and was never short enough to block progress. Level caps were reached at every step.
- The League isn't a wall: a Lv 95 team with all four moves maxed won every one of 480 test fights, even with common early-route Pokémon. With only one good move each, the same teams mostly lost.
- The simulated player goes straight for badges. It doesn't fill the Pokédex, watch fights or make a person's mistakes, so real players will take longer.

**Balance run, v0.58 (Dec 29, 2026; one aide, always away, checks in every hour, 16 simulated players per start and version).** The Dec 26 script wasn't kept, so this is a new simulated player: compare the columns with each other, not with the run above. Median hours:

| Start | Version | First badge | 8 badges | League | Red |
|---|---|---|---|---|---|
| Kanto | v0.57.2 | 6 | 111 | 183 | 210 |
| Kanto | v0.58 | 6 | 106 | 170 | 192 |
| Johto | v0.57.2 | 37 | 116 | 172 | 195 |
| Johto | v0.58 | 37 | 116 | 172 | 194 |
| Hoenn, before its gyms were added | v0.58 | 34 | 136 | 233 | 277 (4 of 16 got there) |
| **Hoenn, as shipped** | v0.58 | 16 | 129 | 203 | 274 (15 of 16) |

- **The new travel times don't slow the game down.** Johto is the same; Kanto is a little faster. Adding Hoenn's gyms changed neither.
- **Hoenn's own gyms halve the wait for the first badge.** Later badges still take longer than elsewhere, because most of the region needs HMs.
- **Red from a Hoenn start is about the team, not a wall.** The simulated player keeps early bugs and grass (Beautifly, Dustox, Roselia) to Lv 100, a team that wins 0 of 100. Ordinary Hoenn teams with trained moves win 89 (Manectric, Sharpedo, Camerupt, Tropius, Hariyama, Wailord) to 100 (Manectric, Aggron, Walrein, Flygon, Hariyama, Milotic) of 100.

**Settled for launch:** cheat codes stay listed openly (single-player game). IP risk: Nintendo / The Pokémon Company regularly take down fan games, so stay non-commercial, keep the fan-project note and keep backups (not legal advice). Cloud save's free plan covers about 10,000 daily players (see Quota Math). The regression suite is in the repo (`tests/regression.cjs`).

**Regions (Jack, Dec 2026; Hoenn moved ahead of 1.0 on Dec 29, 2026):** Hoenn came in **v0.58, before 1.0**, together with the new land for the whole map. Sinnoh comes after 1.0. Unlike Johto, Hoenn's gyms and League came in the same version (Jack, Dec 29, 2026). Kyogre, Groudon and Rayquaza were held for it, and the S.S. Aqua lane already leaves room for it. Details: Hoenn Region.

**Everything else:** see the backlog under Things That Are Future Goals.

## Outstanding Data Tasks

- ~~"Vermillion City" spelling~~ — **fixed v0.58** (display name only; the id `vermillionCity` stays so saves are unaffected).

*v0.52: these were "Jack's side — spreadsheet, not code" while Excel was the source of truth. With Excel retired (see "Data Pipeline"), they're now direct edits to the repo's data files, done by Claude in a versioned pull request once Jack picks them up.*

- **Radio / swarm / Headbutt extras — trimmed v0.57** (Johto Region → Radio, Swarm and Headbutt Homes).
- **Map look — built v0.56** for Kanto, Johto and Sevii (Map System → World Map Look). Big region names: v0.59 (Region Names). The all-regions world is there as the World Plan; the regions in the game use it since v0.58.
- **Pokédex regen — replaced by the v0.57 comparison** (Data Architecture → Pokédex Compared with PokéAPI).

*Cleaned up v0.54 (the list had also been pasted twice):* Charjabug's evolution (already `use-item` + Thunder Stone in the data), the six Sevii places with `region: null` (already tagged), and Unown's 28 sprites (already set) were done in earlier data passes; Unown's last two `formNature` rows (Y, Z) moved from `"Permanent"` to `"Cosmetic"` in v0.54, so all 28 are Cosmetic.
