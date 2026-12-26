// PokeProf regression suite. Usage, from the repo root (libraries kept outside the repo):
//   npm i --prefix /tmp/pokeprof-verify jsdom fake-indexeddb --silent
//   NODE_PATH=/tmp/pokeprof-verify/node_modules node tests/regression.cjs [repoPath]
// Starts the real pokeprof.html and checks past fixes and settled rules. Every version adds its own tests;
// see DESIGN.md "Regression Suite" for the rules. Runs on top of .claude/skills/verify/check.cjs.
const path=require('path');
const {JSDOM,VirtualConsole}=require('jsdom');
const {IDBFactory}=require('fake-indexeddb');
const root=path.resolve(process.argv[2]||'.');
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const pageErrors=[];

async function openGame(idb){
  const vc=new VirtualConsole();
  vc.on('jsdomError',e=>{ if(!/Not implemented/.test(e.message)) pageErrors.push(String((e.cause||e).message||e.message)); });
  vc.on('error',(...a)=>pageErrors.push(a.map(String).join(' ')));
  const dom=await JSDOM.fromFile(path.join(root,'pokeprof.html'),{
    url:'file://'+root+'/pokeprof.html',runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,
    beforeParse(w){ w.indexedDB=idb; w.confirm=()=>true; w.alert=()=>{}; w.scrollTo=()=>{}; }
  });
  const w=dom.window;
  for(let i=0;i<300&&!w._booted;i++) await sleep(100);
  if(!w._booted) throw new Error('game did not finish starting in 30 s');
  await sleep(50);
  w.eval('clearInterval(window._gameTickInterval);clearInterval(window._autoSaveInterval);');
  return w;
}

// Runs INSIDE the game page (sent over as text), so every game function and `state` is in reach.
// A test returns true, or a string saying what went wrong.
function pageTests(){
  const out=[];
  const a=state.aides[0], $=id=>document.getElementById(id), realRandom=Math.random;
  const starter=state.dex[0];
  const add=(dexId,level,opt)=>{
    opt=opt||{};
    const e=getPokemonEntry(dexId,opt.form||null);
    const p=makePokemon(e.name,level,opt.gender||'M',opt.party?a.name:null,dexId,opt.form||null);
    if(opt.friendship!=null) p.friendship=opt.friendship;
    if(opt.shiny) p.isShiny=true;
    state.dex.push(p); if(opt.party) a.party.push(p);
    return p;
  };
  const strong=()=>add(150,95,{party:true,gender:'—'});
  const reset=()=>{ // a clean, everything-open world before each test
    Math.random=realRandom;
    state.aides.length=1; state.dex.length=0; state.dex.push(starter); a.party=[]; a.trainerBag={};
    state.professorBag={}; state.locationEncounterLog={}; state.locationMethodPrefs={}; state.researchLog={}; state.dexHistory={};
    state.speciesCap=6; state.shinyCap=6; state.speciesCapOverrides={}; state.shinyCapOverrides={}; state.avoidCappedSpecies=false;
    LOCATIONS.forEach(l=>{ state.discoveredLocations.add(l.locationId); state.visitedLocations.add(l.locationId); });
    CONNECTIONS_DATA.forEach(c=>gateItems(c.requiresItem).forEach(i=>a.trainerBag[i]=1));
    a.wanderMode=false; a.wanderMetric=null; a.currentEncounter=null; a.travelPath=[]; a.travelPathIndex=0; a.travelCyclesRemaining=0;
    a.currentLocation=a.missionDestination=a.lastHealLocation='palletTown'; a.wipeRecallLocation=null;
  };
  const test=(name,f)=>{
    let r; try{ reset(); r=f(); }catch(e){ r='threw '+e.message; }
    Math.random=realRandom;
    out.push([r===true,name,r===true?'':String(r)]);
  };
  const same=(got,want)=>JSON.stringify(got)===JSON.stringify(want)||'got '+JSON.stringify(got)+', want '+JSON.stringify(want);
  const all=(list,bad)=>{ const b=list.filter(bad); return !b.length||b.length+' wrong, e.g. '+JSON.stringify(b[0]).slice(0,160); };
  const ids=LOCATIONS.map(l=>l.locationId);
  const sailings=(from,p)=>{ let n=0,at=from; p.forEach(x=>{ if(shipLegCycles(at,x)) n++; at=x; }); return n; };
  const byLand=(from,bag)=>{ const s=new Set([from]),q=[from]; while(q.length){ const u=q.pop(); (getConnIndex().get(u)||[]).forEach(c=>{ if(!c.travelTime&&!s.has(c.toLocationId)&&state.discoveredLocations.has(c.toLocationId)&&hasGateItems(bag,c.requiresItem)){ s.add(c.toLocationId); q.push(c.toLocationId); } }); } return s; };

  // ── Version ──
  test('v0.44.4 title and header show GAME_VERSION',()=>same([document.title,$('game-version-display').textContent],['PokeProf v'+GAME_VERSION,'v'+GAME_VERSION]));

  // ── Travel and Wander ──
  test('v0.28 every pickable destination has a route, with the map half discovered',()=>{
    ids.forEach((l,i)=>{ if(i%3===0&&l!=='palletTown') state.discoveredLocations.delete(l); });
    return all(getReachableDiscoveredLocations('palletTown',a.trainerBag).filter(l=>l!=='palletTown'),l=>{ const p=buildTravelPath('palletTown',l,a.trainerBag); return !p.length||p.some(x=>!state.discoveredLocations.has(x)); });
  });
  test('v0.53 two-item gates need both items',()=>same([hasGateItems({x:1},['x','y']),hasGateItems({x:1,y:1},['x','y']),hasGateItems({},null)],[false,true,true]));
  const wanderTo=(how,from,to)=>{
    const pick=chooseWanderDestination; chooseWanderDestination=()=>({loc:to,exploring:false});
    try{
      strong(); a.currentLocation=a.missionDestination=from; a.wanderMode=true; a.wanderMetric='encounters';
      if(how==='first'){ missionModalAideIndex=0; state._missionDest=to; state._wanderSelected=true; state._wanderMetric='encounters'; confirmMission(); }
      else if(how==='next') evaluateWanderTarget(0);
      else wanderRepickAfterWipe(a,from,true,null,null);
      return a.travelPath.slice();
    }finally{ chooseWanderDestination=pick; state._wanderSelected=false; }
  };
  ['first','next','after a wipe'].forEach(how=>test('v0.56.8 Wander goes by land, '+how+' pick',()=>{ const p=wanderTo(how,'olivineCity','vermillionCity'); return same([p[p.length-1],sailings('olivineCity',p)],['vermillionCity',0]); }));
  test('v0.56.8 Wander still sails to an island, once',()=>same(sailings('olivineCity',wanderTo('next','olivineCity','fiveIsland')),1));
  test('v0.56.8 a picked trip still takes the fastest route',()=>{
    strong(); a.currentLocation='olivineCity'; missionModalAideIndex=0; state._missionDest='vermillionCity'; state._wanderSelected=false; confirmMission();
    return same(sailings('olivineCity',a.travelPath),1);
  });
  test('v0.56.8 avoidShips sails only when there is no land route',()=>{
    const bad=[]; ids.filter((x,i)=>i%25===0).forEach(f=>{ const land=byLand(f,a.trainerBag); ids.forEach(g=>{ const p=f===g?[]:buildTravelPath(f,g,a.trainerBag,false,true); if(p.length&&(sailings(f,p)>0)===land.has(g)) bad.push(f+'>'+g); }); });
    return all(bad,()=>true);
  });
  test('v0.33 Wander on a new game leaves Pallet Town',()=>{ state.discoveredLocations.clear(); state.visitedLocations.clear(); a.trainerBag={}; ['palletTown','route1'].forEach(l=>state.discoveredLocations.add(l)); state.visitedLocations.add('palletTown'); const p=chooseWanderDestination('palletTown','encounters',a.trainerBag,{party:[]}); return same(p&&p.loc,'route1'); });
  test('v0.48 Wander only targets discovered places',()=>{ state.discoveredLocations.clear(); ['palletTown','route1','viridianCity'].forEach(l=>state.discoveredLocations.add(l)); for(let i=0;i<40;i++){ const p=chooseWanderDestination('palletTown','random',a.trainerBag,{party:[]}); if(p&&!state.discoveredLocations.has(p.loc)) return 'picked '+p.loc; } return true; });
  test('v0.53.2 Wander skips a place with every wild box unchecked',()=>{ const known=[...new Set(buildRouteTable('route1',a.trainerBag).map(e=>e.method))]; state.locationMethodPrefs.route1={methods:[],knownMethods:known}; const off=isWanderSkipped('route1',a.trainerBag); state.locationMethodPrefs.route1={methods:[],knownMethods:[]}; return same([known.length>0,off,isWanderSkipped('route1',a.trainerBag)],[true,true,false]); });

  // ── Encounters, healing and catching ──
  test('v0.44.1 a method unlocked later is rolled without reopening its panel',()=>{ state.locationMethodPrefs.t={methods:['grass'],knownMethods:['grass']}; const t=[{method:'grass'},{method:'surf'}]; for(let i=0;i<200;i++) if(pickMethodForLocation('t',t,[],a.trainerBag)==='surf') return true; return 'surf never rolled'; });
  test('v0.44.3 every fainted Pokémon is revived in one cycle, live',()=>{ const ps=[1,4,7,25].map(d=>add(d,30,{party:true})); ps.forEach(p=>p.currentHP=0); strong(); state.professorBag={revive:10}; a.currentLocation='route1'; a.nextEncounterIn=1; processAideTick(0); return ps.every(p=>p.currentHP>0)||'some still fainted'; });
  test('v0.44.3 every fainted Pokémon is revived, away',()=>{ const ps=[1,4,7,25].map(d=>add(d,95,{party:true})); ps.forEach(p=>p.currentHP=0); strong(); state.professorBag={revive:500}; a.currentLocation=a.missionDestination='route1'; processOfflineTime(120); return ps.every(p=>p.currentHP>0)||'some still fainted'; });
  test('v0.30 catch odds match the formula',()=>same([calcCatchProbability(1,250,3,2).toFixed(4),calcCatchProbability(250,250,3,2).toFixed(4),calcCatchProbability(1,50,255,1)>0.98],['0.0235','0.0078',true]));
  test('v0.32 a never-caught species gets the best ball, a caught one the weakest that will do',()=>{ state.professorBag={'poke-ball':5,'great-ball':5,'ultra-ball':5}; const x=decideWildBallThrow(1,250,3,250,true).ballId; state.dexHistory[19]=1; return same([x,decideWildBallThrow(1,20,255,19,true).ballId],['ultra-ball','poke-ball']); });
  test('v0.44.4 Avoid Capped: a capped species can be beaten and is never caught',()=>{
    for(let i=0;i<6;i++) add(19,5); const l=strong(), s={catches:0,wins:0}; state.avoidCappedSpecies=true; state.professorBag={'poke-ball':50}; state.locationEncounterLog={x:{'19|':{seen:0,caught:0}}};
    for(let i=0;i<20;i++){ l.currentHP=l.maxHP; runWildEncounterLoopSilent(l,{species:'Rattata',level:4,gender:'M',pokedexId:19,formName:null},s,'x',19,0); } return same(s,{catches:0,wins:20});
  });
  const catchAfterMove=shiny=>{ // the aide is moved between the encounter appearing and resolving
    let wrong=0; for(let i=0;i<25;i++){ state.locationEncounterLog={}; const l=a.party[0]||strong(); l.currentHP=l.maxHP; state.professorBag={'master-ball':9}; state.speciesCap=6; a.currentEncounter=null; a.currentLocation=a.missionDestination='route1'; for(let g=0;g<50&&!a.currentEncounter;g++){ a.nextEncounterIn=1; processAideTick(0); } a.currentLocation='bellTower'; if(shiny) Math.random=()=>0.0001; processAideTick(0); Math.random=realRandom; const n=k=>Object.values(state.locationEncounterLog[k]||{}).reduce((s,v)=>s+v.caught,0); if(n('route1')!==1||n('bellTower')) wrong++; } return !wrong||wrong+' of 25 logged at the wrong place';
  };
  test('v0.56.8 a catch is logged where the Pokémon appeared',()=>catchAfterMove(false));
  test('v0.56.8 so is a live shiny (and v0.50: it counts at its place)',()=>catchAfterMove(true));
  test('v0.52 each encounter counts once in Seen, live and away',()=>{
    strong(); state.professorBag={'poke-ball':9999}; const seen=()=>Object.values(state.locationEncounterLog).reduce((s,l)=>s+Object.values(l).reduce((x,v)=>x+v.seen,0),0);
    a.currentLocation=a.missionDestination='route1'; const t0=state.totalSightings; for(let i=0;i<150;i++) processAideTick(0); const live=state.totalSightings-t0, liveLog=seen(); processOfflineTime(3600);
    return (live>0&&live===liveLog&&state.totalSightings-t0===seen()&&seen()>liveLog)||'live '+live+'/'+liveLog+', total '+(state.totalSightings-t0)+'/'+seen();
  });
  test('v0.44 / v0.50 a wipe heals the party and marks the heal spot while the aide stays there',()=>{ const p=add(1,5,{party:true}); p.currentHP=0; a.currentLocation='route1'; a.lastHealLocation=a.missionDestination='viridianCity'; endMission('faint',0); return same([p.currentHP===p.maxHP,a.wipeRecallLocation],[true,'viridianCity']); });

  // ── Gyms ──
  test('v0.31 level cap: 15, +10 a badge, 95 at 8, 100 as Champion',()=>{ const b=getAllGymBadgeIds(), bag=n=>Object.fromEntries(b.slice(0,n).map(x=>[x,1])); const champ=TRAINERS_DATA.find(t=>t.isGauntlet).badgeItemId; return same([getLevelCap({}),getLevelCap(bag(1)),getLevelCap(bag(8)),getLevelCap(bag(12)),getLevelCap(Object.assign(bag(8),{[champ]:1}))],[15,25,95,95,100]); });
  test('v0.54 the League opens at any 8 badges; Red waits for the Champion',()=>{ const b=getAllGymBadgeIds(), g=TRAINERS_DATA.find(t=>t.isGauntlet), bag=Object.fromEntries(b.slice(-8).map(x=>[x,1])); return same([getForcedTier(g.trainerId,{}),getForcedTier(g.trainerId,bag),getForcedTier('red',bag),getForcedTier('red',Object.assign({[g.badgeItemId]:1},bag))],[null,9,null,9]); });
  test('v0.28 every gym tier and League leg has a team',()=>{ const seen=new Set(TRAINERS_DATA.map(t=>JSON.stringify([t.trainerId,t.tier,t.gauntletOrder]))); return all([...seen],k=>{ const [t,tier,o]=JSON.parse(k); return !buildEnemyTeam(t,tier,o).length; }); });
  test('v0.53.2 / v0.54 every gym move is complete and within its species cap',()=>all(TRAINERS_DATA.flatMap(t=>[1,2,3,4].filter(n=>t['move'+n+'Power']).map(n=>[t.trainerId,t.tier,t.dexId,t['move'+n+'Type'],t['move'+n+'Category'],t['move'+n+'Power'],t.formName||null])),m=>{ const cap=m[3]&&m[4]?getMoveCap(getPokemonEntry(m[2],m[6]),m[3],m[4]):null; return cap==null||m[5]>cap; }));
  test('v0.26 no move cap goes over 120',()=>all(POKEDEX_DATA.flatMap(e=>getAvailableMoveSlots(e).filter(s=>s.powerCap>120).map(s=>e.name+' '+s.type+' '+s.powerCap)),()=>true));
  test('v0.25 beating a gym gives its badge',()=>{ strong(); strong(); strong(); a.currentLocation='pewterCity'; const id=TRAINERS_DATA.find(t=>t.trainerId==='brock').badgeItemId; runGymEncounter('brock',getForcedTier('brock',a.trainerBag),0); return a.trainerBag[id]===1||'no '+id; });

  // ── Evolution ──
  const evolves=(dexId,level,opt)=>{ const p=add(dexId,level,Object.assign({party:true},opt)); checkEvolution(p); return p.pokedexId; };
  test('level evolution fires on time, and not when blocked',()=>{ const early=evolves(1,15), ok=evolves(1,16); const p=add(1,30,{party:true}); p.evolveBlocked=true; checkEvolution(p); return same([early,ok,p.pokedexId],[1,2,1]); });
  test('v0.20 friendship evolution at 220',()=>same([evolves(42,40,{friendship:219}),evolves(42,40,{friendship:220})],[42,169]));
  test('v0.56.5 day/night friendship: Riolu by day, Snom by night; Alolan Meowth any time',()=>{ const h=new Date().getHours(), day=h>=6&&h<18; return same([evolves(447,10,{friendship:220}),evolves(872,10,{friendship:220}),evolves(52,10,{friendship:220,form:'Alolan'})],[day?448:447,day?872:873,53]); });
  test('v0.50 a female Espurr becomes a female Meowstic',()=>{ const p=add(677,30,{party:true,gender:'F'}); checkEvolution(p); return same([p.pokedexId,/female/i.test(p.formName||'')],[678,true]); });
  test('v0.42 / v0.47 Nincada leaves a Shedinja, and it counts as caught',()=>{ state.professorBag={'poke-ball':5}; evolves(290,20); return same([state.dex.some(p=>p.pokedexId===291),(state.dexHistory[291]||0)>0],[true,true]); });
  test('v0.45.5 an Alolan Rattata never becomes a Kantonian Raticate, live or away',()=>{ const x=[]; for(let i=0;i<20;i++){ const p=add(19,25,{party:true,form:'Alolan'}); if(i%2) checkEvolution(p); else applyEvolutionSilent(p); if(p.pokedexId===20&&p.formName!=='Alolan') x.push(p.formName); } return all(x,()=>true); });
  test('every evolution item exists',()=>all([...EVO_TREE.filter(e=>e.evolveMethod==='use-item').map(e=>e.evolveItem),...POKEDEX_DATA.filter(e=>e.evolveMethod==='use-item').map(e=>e.evolveItem)],i=>!ITEMS_DATA.some(x=>x.itemId===i||x.name===i)));

  // ── Species caps ──
  test('v0.43 catch #1 is never released',()=>{ removePokemonFromBoxAndParty(1); return state.dex.some(p=>p.id===1)||'released'; });
  test('v0.35 the cap releases the weakest boxed copy',()=>{ const ps=[1,2,3,4,5,6,7].map(()=>add(4,10)); ps.forEach((p,i)=>p.equippedMoves=[{type:'Fire',category:'Special',power:i===3?40:80},null,null,null]); checkSpeciesCap(ps[6]); return same([state.dex.filter(p=>p.pokedexId===4).length,state.dex.includes(ps[3])],[6,false]); });
  test('v0.49.1 regional forms and Unown letters have their own cap',()=>{ state.speciesCap=1; const f=[add(19,5,{form:'Alolan'}),add(201,5,{form:'A'}),add(201,5,{form:'B'})]; checkSpeciesCap(add(19,5)); checkSpeciesCap(f[1]); checkSpeciesCap(f[2]); return f.every(p=>state.dex.includes(p))||'a form was released'; });
  test('v0.49 shinies have their own cap',()=>{ state.speciesCap=1; const s=add(4,5,{shiny:true}); checkSpeciesCap(add(4,5)); return state.dex.includes(s)||'shiny released'; });

  // ── Numbers ──
  test('v0.56.5 commas over 999 and d/h/m/s time',()=>same([fmtNum(999),fmtNum(1234567),formatAwayDuration(93784)],['999','1,234,567','1d 2h 3m 4s']));
  test('v0.55 percentages under 1% show one digit',()=>same([0,0.02,0.125,0.75,0.96,1.4,42].map(formatEncounterPct),['0','0.02','0.1','0.8','1','1','42']));

  // ── Screens ──
  const visible=id=>$(id).style.display!=='none';
  const dexTo=(mode,view)=>{ dexMode=mode; dexView=view; renderDex(); };
  const listed=()=>[...$('dex-list').children].map(d=>state.dex.find(p=>String(p.id)===d.dataset.viewAllId)).filter(Boolean);
  test('v0.56.8 Friendship sort: highest first, ties in Pokédex and form order',()=>{
    [[25,50],[26,200,'Alolan'],[1,200],[26,200],[4,0],[7,255]].forEach(([d,f,form])=>add(d,10,{friendship:f,form})); state.dex.splice(0,1);
    switchTab('dex'); dexCatchesSort='id'; dexTo('your','viewall'); $('sort-select').value='friendship'; onDexListControlsChange();
    const read=()=>listed().map(p=>p.pokedexId+(p.formName?'A':'')).join(' '), down=read(); toggleDexSortDir(); const up=read(), saved=buildDexListPrefs().catchesSort; dexCatchesSort='id'; dexCatchesSortDir='asc';
    return same([down,up,saved],['7 1 26 26A 25 4','4 25 1 26 26A 7','friendship']);
  });
  test('v0.56.6 forms in order: base, then A to Z, then ! and ?',()=>same(['?','B','!',null,'A'].sort(compareFormNames),[null,'A','B','!','?']));
  test('v0.52 Hide Lv 100 filter',()=>same([matchesCatchesFilters({level:100},{hideLv100:true}),matchesCatchesFilters({level:99},{hideLv100:true})],[false,true]));
  const dexMenus=['tab-bar','dex-stats','dex-top-controls','dex-toptabs'];
  test('v0.56.8 Collapse Menus: on every Dex screen, and it stays',()=>{
    switchTab('dex'); dexSelectedDexId=1; dexSelectedFormName=null; dexSelectedFamily=getPokemonEntry(1).familyId; dexTo('your','grid'); const bad=[]; $('dex-collapse-btn').click();
    ['your','official'].forEach(m=>['grid','families','species','detail',m==='your'?'viewall':'officialSpeciesList'].forEach(v=>{ dexTo(m,v); if(dexMenus.some(visible)||!visible('dex-subnav')||$('dex-collapse-btn').textContent!=='Expand Menus') bad.push(m+' '+v); }));
    $('dex-collapse-btn').click(); if(!dexMenus.every(visible)) bad.push('Expand'); return all(bad,()=>true);
  });
  test('v0.56.8 Collapse Menus: Log and Map have their own, and other tabs keep the tab bar',()=>{
    const s=[]; switchTab('log'); $('log-collapse-btn').click(); s.push(!visible('tab-bar')&&!visible('log-menus')); switchTab('party'); s.push(visible('tab-bar')); switchTab('map'); s.push(visible('tab-bar')); $('map-collapse-btn').click(); renderMap(); s.push(!visible('tab-bar')&&!visible('map-region-tabs')); $('map-collapse-btn').click(); s.push(visible('tab-bar')&&visible('map-region-tabs')); switchTab('log'); s.push(!visible('tab-bar')); $('log-collapse-btn').click(); s.push(visible('tab-bar')&&visible('log-menus'));
    return same(s,s.map(()=>true));
  });
  test('v0.56.8 the map shows decimals under 1%',()=>{ switchTab('map'); state.locationEncounterLog.bellTower={'250|':{seen:14,caught:0},'19|':{seen:10486,caught:9}}; showMapDetail('bellTower'); return $('map-detail-content').textContent.includes('0.1% (14 seen, 0 caught)')||'not shown as 0.1%'; });
  test('v0.56.5 a Pokémon pop-up opens the species page for its form',()=>{ const p=add(26,10,{form:'Alolan'}); switchTab('party'); showPokemonDetail(p.id); openSpeciesPageFor(p.id); return same([dexView,dexSelectedDexId,dexSelectedFormName,!!$('poke-modal')],['detail',26,'Alolan',false]); });
  test('v0.56.7 a family opens in place',()=>{ const p=add(1,10), f=getPokemonEntry(1).familyId; state.dexHistory[1]=1; recordSighting(1,10,null); switchTab('dex'); dexTo('your','families'); const n=$('dex-list').querySelectorAll('.dex-entry').length; dexOpenFamilies.add(f); renderDex(); const m=$('dex-list').querySelectorAll('.dex-entry').length; dexOpenFamilies.clear(); return m>n||n+' rows before, '+m+' after'; });
  test('v0.34 the log is newest first',()=>{ switchTab('log'); addLog('older','info','travel','general'); addLog('newer','info','travel','general'); const t=[...$('log').children].map(d=>d.textContent); setLogViewMode('full'); const r=[...$('log').children].map(d=>d.textContent); return (t.indexOf('newer')<t.indexOf('older')&&r.indexOf('newer')<r.indexOf('older'))||'order wrong'; });
  test('mission, info and bag pop-ups open',()=>{ strong(); a.currentLocation='viridianCity'; startMission(0); const m=!!$('mission-modal'); if(m) $('mission-modal').remove(); const n=document.body.children.length; showInfoMenu(); showBagModal(); const k=document.body.children.length-n; [...document.body.children].slice(n).forEach(e=>e.remove()); return same([m,k],[true,2]); });

  // ── A short real game ──
  test('Wander plays live and away without a needless boat',()=>{
    strong(); strong(); strong(); state.professorBag={'poke-ball':99999}; a.currentLocation=a.missionDestination=a.lastHealLocation='olivineCity'; a.wanderMode=true;
    let trips=0; const bad=[], real=buildTravelPath; buildTravelPath=function(f,g,bag,i,av){ const p=real(f,g,bag,i,av); if(p.length){ trips++; if(sailings(f,p)&&byLand(f,bag).has(g)) bad.push(f+'>'+g); } return p; };
    try{ ['encounters','catches','random'].forEach(m=>{ a.wanderMetric=m; for(let k=0;k<3;k++){ processOfflineTime(3600); for(let i=0;i<20;i++) gameTick(); } }); }finally{ buildTravelPath=real; }
    return trips<3?'only '+trips+' trips':all(bad,()=>true);
  });

  // ── Set up a save for the reload test ──
  reset(); switchTab('party');
  const f=makeAide('faraday','M. Faraday','👩🏽','route1'); state.aides.push(f);
  const p1=add(6,40,{party:true}), p2=add(26,33,{form:'Alolan',friendship:77}); p2.holder=f.name; f.party=[p2]; p2.nickname='Zap';
  recordFormDiscovered(26,'Alolan'); state.locationEncounterLog={route1:{'26|Alolan':{seen:3,caught:1}}}; state.professorBag={'ultra-ball':7}; dexCatchesSort='friendship'; dexCatchesSortDir='desc';
  return JSON.stringify(out);
}
// Read before and after a reload; the two must match.
function saveSnapshot(){
  return JSON.stringify({aides:state.aides.map(a=>[a.name,a.currentLocation,a.party.map(p=>[p.id,p.pokedexId,p.formName,p.level,p.friendship,p.nickname]),a.party.every(p=>state.dex.includes(p))]),
    box:state.dex.length,log:state.locationEncounterLog,bag:state.professorBag,places:[state.discoveredLocations.size,state.visitedLocations.size],sort:[dexCatchesSort,dexCatchesSortDir],forms:state.formsDiscovered});
}

(async()=>{
  let results=[];
  try{
    const idb=new IDBFactory(); let w=await openGame(idb);
    console.log('PokeProf v'+w.eval('GAME_VERSION'));
    results=JSON.parse(w.eval('('+pageTests+')()'));
    const before=w.eval('('+saveSnapshot+')()'); await w.eval('saveGame()'); w.close();
    w=await openGame(idb); const after=w.eval('('+saveSnapshot+')()'); w.close();
    results.push([before===after,'v0.39.4 a two-aide save survives a reload',before===after?'':'before '+before.slice(0,400)+' after '+after.slice(0,400)]);
  }catch(e){ results.push([false,'suite finished',e.message]); }
  const errs=[...new Set(pageErrors)];
  results.push([!errs.length,'no page errors',errs.slice(0,3).join(' | ')]);
  results.forEach(([ok,name,why])=>console.log((ok?'PASS  ':'FAIL  ')+name+(why?' - '+why:'')));
  const failed=results.filter(r=>!r[0]).length;
  console.log(failed?`\n${failed} of ${results.length} FAILED`:`\nALL ${results.length} PASSED`);
  process.exit(failed?1:0);
})();
