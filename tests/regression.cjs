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

async function openGame(idb,opt){
  opt=opt||{};
  const vc=new VirtualConsole();
  vc.on('jsdomError',e=>{ if(!/Not implemented/.test(e.message)) pageErrors.push(String((e.cause||e).message||e.message)); });
  vc.on('error',(...a)=>pageErrors.push(a.map(String).join(' ')));
  const dom=await JSDOM.fromFile(path.join(root,'pokeprof.html'),{
    url:'file://'+root+'/pokeprof.html',runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,
    beforeParse(w){ w.indexedDB=idb; const kv=new Map(); Object.defineProperty(w,'localStorage',{value:{getItem:k=>kv.has(k)?kv.get(k):null,setItem:(k,v)=>{ kv.set(String(k),String(v)); },removeItem:k=>{ kv.delete(k); },clear:()=>kv.clear()}}); // pages opened from a file have no localStorage of their own
      w.confirm=()=>true; w.alert=()=>{}; w.scrollTo=()=>{}; if(opt.before) opt.before(w); }
  });
  const w=dom.window;
  for(let i=0;i<300&&!w._booted&&!w._bootFailed&&!(opt.mayFail&&i>30);i++) await sleep(100);
  if(opt.mayFail&&!w._booted) return w;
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
    const p=makePokemon(e.name,level,opt.gender||'M',opt.party?a.id:null,dexId,opt.form||null);
    if(opt.friendship!=null) p.friendship=opt.friendship;
    if(opt.shiny) p.isShiny=true;
    state.dex.push(p); if(opt.party) a.party.push(p);
    return p;
  };
  const strong=()=>add(150,95,{party:true,gender:'—'});
  const reset=()=>{ // a clean, everything-open world before each test
    Math.random=realRandom;
    state.aides.length=1; state.dex.length=0; state.dex.push(starter); a.party=[]; a.trainerBag={}; a.gymTrainers={};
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
  test('v0.58 the data files leave out empty fields but keep the two the code tests for null',()=>same([POKEDEX_DATA.filter(p=>!('formName' in p)).length,TRAINERS_DATA.filter(t=>!('formName' in t)||!('gauntletOrder' in t)).length,[...POKEDEX_DATA,...TRAINERS_DATA].filter(r=>Object.entries(r).some(([k,v])=>v===null&&k!=='formName'&&k!=='gauntletOrder')).length],[0,0,0]));
  test('v0.58 Hoenn has 8 gyms after Johto in the badge list, each at its own town',()=>{ const h=getAllGymBadgeIds().slice(16); return same(h.map(b=>{ const t=TRAINERS_DATA.find(x=>x.badgeItemId===b); return [t.trainerName,t.locationId,getItem(b).gymType,getLocation(t.locationId).region].join('/'); }),['Roxanne/rustboroCity/Rock/Hoenn','Brawly/dewfordTown/Fighting/Hoenn','Wattson/mauvilleCity/Electric/Hoenn','Flannery/lavaridgeTown/Fire/Hoenn','Norman/petalburgCity/Normal/Hoenn','Winona/fortreeCity/Flying/Hoenn','Tate & Liza/mossdeepCity/Psychic/Hoenn','Juan/sootopolisCity/Water/Hoenn']); });
  test('v0.58 every regular gym uses the same levels at every tier',()=>{ const lv={}; TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion).forEach(t=>((lv[t.trainerId]=lv[t.trainerId]||{})[t.tier]=(lv[t.trainerId][t.tier]||[])).push(t.level)); const k=x=>JSON.stringify(x), b=k(lv.brock); return same([Object.keys(lv).length,Object.keys(lv).filter(t=>k(lv[t])!==b)],[24,[]]); });
  test('v0.58 either League makes a Champion (cap 100, Red and Steven open); each League is tier 9 until its own trophy is held',()=>{ const b=getAllGymBadgeIds(), eight=Object.fromEntries(b.slice(-8).map(x=>[x,1])); const v=bag=>[getLevelCap(bag),getForcedTier('eliteFourChampion',bag),getForcedTier('hoennLeague',bag),getForcedTier('red',bag),getForcedTier('steven',bag),isGymAccessible('steven',bag)]; return same([v(eight),v({...eight,'champion-badge':1}),v({...eight,'hoenn-champion-ribbon':1}),v({...eight,'hoenn-champion-ribbon':1,'steel-ribbon':1})],[[95,9,9,null,null,false],[100,10,9,9,9,true],[100,9,10,9,9,true],[100,9,10,9,10,true]]); });
  test('v0.58 the four trophies are ribbons, each with its own picture; the Kanto one keeps its old id for saves',()=>{ showBadgesModal(0); const m=$('badges-modal'), t=m.textContent, n=m.querySelectorAll('img[src*="/ribbons/"]').length; m.remove(); return same([n,['Champion Ribbon','Hoenn Champion Ribbon','Legend Ribbon','Steel Ribbon'].filter(x=>!t.includes(x)),getItem('champion-badge').name,getChampionBadgeIds()],[4,[],'Champion Ribbon',['champion-badge','hoenn-champion-ribbon']]); });
  test('v0.58 the Hoenn League gives its trophy once, no TMs, and it is not a gym badge',()=>{ const n=getAllGymBadgeIds().length, tm=state.professorBag.tm||0, before=a.trainerBag['hoenn-champion-ribbon']||0; delete a.trainerBag['hoenn-champion-ribbon']; const c=countRegularBadges(a.trainerBag); awardGymWin('hoennLeague',9,0); awardGymWin('hoennLeague',10,0); const r=[a.trainerBag['hoenn-champion-ribbon'],(state.professorBag.tm||0)-tm,countRegularBadges(a.trainerBag)-c,n,isTrophyItem('hoenn-champion-ribbon'),isTrophyItem('champion-badge'),isTrophyItem('steel-ribbon')]; if(before) a.trainerBag['hoenn-champion-ribbon']=before; else delete a.trainerBag['hoenn-champion-ribbon']; return same(r,[1,0,0,24,true,true,true]); });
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
  test('v0.56.8 the map shows decimals under 1%',()=>{ switchTab('map'); state.locationEncounterLog.bellTowerTop={'250|':{seen:14,caught:0},'19|':{seen:10486,caught:9}}; showMapDetail('bellTowerTop'); return $('map-detail-content').textContent.includes('0.1% (14 seen, 0 caught)')||'not shown as 0.1%'; });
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

  // ── v0.57 ──
  const EXTRA_HOMES={Absol:'darkCaveE mtSilverMountainside',Bidoof:'route31 route43',Bronzor:'mtMortar cliffCave',Budew:'ilexForest',Buizel:'route32 route44',Carnivine:'ilexForest',Chatot:'sproutTower bellTower',Chingling:'slowpokeWell icePathB1F',Linoone:'route47',Luvdisc:'route27',Makuhita:'mtMortarB1F cliffCave',Meditite:'sproutTower burnedTower',Minun:'route46 route38',Numel:'ilexForest',Plusle:'route29 route39',Ralts:'route34',Shinx:'route33 route48',Spinda:'burnedTower bellTower',Spoink:'ilexForest',Swablu:'route45',Whiscash:'violetCity',Whismur:'route42 ruinsOfAlph',Zigzagoon:'safariZoneGate'};
  test('v0.57 radio and swarm species live only at the approved Johto homes',()=>all(Object.entries(EXTRA_HOMES),([n,h])=>{ const d=POKEDEX_DATA.find(e=>e.name===n).dexId; return [...new Set(ENCOUNTERS.filter(e=>e.dexId===d&&getLocation(e.locationId).region!=='Hoenn').map(e=>e.locationId))].sort().join(' ')!==h.split(' ').sort().join(' '); }));
  // ── v0.58 ──
  const HOENN=LOCATIONS.filter(l=>l.region==='Hoenn'), allItems=()=>Object.fromEntries(ITEMS_DATA.filter(x=>x.bagType==='Trainer').map(x=>[x.itemId,1]));
  test('v0.58 Hoenn: 120 places and 9 hidden halves, only the 4 real one-way links, and all of it can be reached with every item',()=>{
    const ids=new Set(HOENN.map(l=>l.locationId)), pair=new Set(CONNECTIONS_DATA.map(c=>c.fromLocationId+'>'+c.toLocationId)), oneWay=CONNECTIONS_DATA.filter(c=>!pair.has(c.toLocationId+'>'+c.fromLocationId)).length;
    const seen=new Set(['littlerootTown']), q=['littlerootTown'], bag=allItems(); while(q.length){ const f=q.pop(); CONNECTIONS_DATA.forEach(c=>{ if(c.fromLocationId===f&&hasGateItems(bag,c.requiresItem)&&!seen.has(c.toLocationId)){ seen.add(c.toLocationId); q.push(c.toLocationId); } }); }
    return same([ids.size-HOENN.filter(l=>l.partOf).length,HOENN.filter(l=>l.partOf).length,CONNECTIONS_DATA.filter(c=>ids.has(c.fromLocationId)&&!pair.has(c.toLocationId+'>'+c.fromLocationId)).length,oneWay,LOCATIONS.filter(l=>!seen.has(l.locationId)).map(l=>l.locationId)],[120,9,4,7,[]]);
  });
  test('v0.58 every place has a dot or shares a dungeon\'s dot, inside the map',()=>{ const g=new Set(Object.values(MAP_ART.groups).flatMap(x=>x.floors.map(f=>f[0]))), B=MAP_ART.bounds; const bad=LOCATIONS.filter(l=>l.partOf?l.mapCol!==null||g.has(l.locationId)||!g.has(l.partOf):l.mapCol===null?!g.has(l.locationId)&&!/^undergroundPath/.test(l.locationId):!(l.mapCol>B[0]&&l.mapCol<B[0]+B[2]&&l.mapRow>B[1]&&l.mapRow<B[1]+B[3])).map(l=>l.locationId); return all(bad,()=>true); });
  test('v0.58 Dive: six sea routes, only with the HM',()=>{ const at=[...new Set(ENCOUNTERS.filter(e=>e.encounterMethod==='dive').map(e=>e.locationId))].sort(); const n=b=>buildRouteTable('route124',b).filter(x=>x.method==='dive').length; return same([at,n({'hm-surf':1}),n({'hm-dive':1})>0,encMethodName('dive')],[['route107','route124','route126','route128','route129','route130'],0,true,'Dive']); });
  test('v0.58 new items cost $100 in full shops, one per aide',()=>same(['hm-dive','goGoggles','magmaEmblem','hoennSafariPass'].map(i=>{ const x=getItem(i); return [x.shopPrice,x.shopTier,x.bagType,x.isConsumable]; }),Array(4).fill([100,'full','Trainer',false])));
  test('v0.58 Bell Tower: Ho-Oh only at the top, 30 encounters up',()=>{ const ho=[...new Set(ENCOUNTERS.filter(e=>e.dexId===250).map(e=>e.locationId))]; ['ecruteakCity','bellTower','bellTower4F','bellTowerTop'].forEach(l=>state.discoveredLocations.add(l)); return same([ho,computeMissionDistance('ecruteakCity','bellTowerTop',{rainbowWing:1}),computeMissionDistance('ecruteakCity','bellTowerTop',{})===30],[['bellTowerTop'],30,false]); });
  test('v0.58 trip lengths match DESIGN.md',()=>{ LOCATIONS.forEach(l=>state.discoveredLocations.add(l.locationId)); const b=allItems(), t=(x,y)=>computeMissionDistance(x,y,b); return same([t('slateportCity','battleResort'),t('slateportCity','lilycoveCity'),t('olivineCity','lilycoveCity'),t('olivineCity','slateportCity'),t('vermillionCity','lilycoveCity'),t('vermillionCity','slateportCity'),computeMissionDistance('pewterCity','ceruleanCity',{}),t('pewterCity','ceruleanCity'),t('lavenderTown','pokemonTower7F'),t('viridianCity','indigoPlateau')],[8,11,11,22,20,31,66,46,22,69]); });
  test('v0.58 five Day Cares, and Hoenn starts at Littleroot with Zigzagoon',()=>{ DAYCARE_LOCATION_IDS.forEach(l=>state.discoveredLocations.add(l)); return same([DAYCARE_LOCATION_IDS.every(l=>!!getLocation(l)),getDaycareSlotCount(),START_REGIONS.Hoenn],[true,5,{locationId:'littlerootTown',starter:'Zigzagoon'}]); });
  test('v0.58 the mission list opens on the aide\'s region, and Regions goes back to pick another',()=>{
    strong(); a.currentLocation='violetCity'; a.trainerBag=Object.assign({},a.trainerBag,allItems()); LOCATIONS.forEach(l=>state.discoveredLocations.add(l.locationId)); startMission(0);
    const names=()=>[...$('dest-list-container').querySelectorAll('button')].map(x=>x.getAttribute('onclick')), inR=r=>{ const d=names().map(o=>(/selectMissionDest\('(\w+)'\)/.exec(o)||[])[1]); return d.length>20&&d.every(x=>getLocation(x).region===r); };
    const out=[$('dest-region-bar').textContent.includes('Johto'),inR('Johto')]; $('dest-region-bar').querySelector('button').click(); out.push(names().length,$('dest-sort-buttons').style.display);
    selectMissionRegion('Hoenn'); out.push(inR('Hoenn'),$('dest-sort-buttons').style.display); selectMissionDest('route119'); selectMissionRegion('Kanto'); out.push(state._missionDest,$('confirm-mission').disabled); selectMissionRegion('All'); out.push(names().length>300); $('mission-modal').remove();
    return same(out,[true,true,5,'none',true,'flex','route119',false,true]);
  });
  test('v0.58 with one region in reach there is no region bar',()=>{ strong(); const keep=state.discoveredLocations; state.discoveredLocations=new Set(['palletTown','route1','viridianCity']); a.currentLocation='palletTown'; a.trainerBag={}; startMission(0); const r=[$('dest-region-bar').innerHTML,$('dest-list-container').querySelectorAll('button').length>0]; $('mission-modal').remove(); state.discoveredLocations=keep; return same(r,['',true]); });

  test('v0.57 every picture comes from our own copy',()=>{
    const urls=[...POKEDEX_DATA.flatMap(e=>[false,true].map(x=>getSpriteUrl(e.dexId,e.name,x,e.formName))),...Object.values(BADGE_SPRITE_MAP),...Object.values(TRAINER_SPRITE_MAP)];
    const other=[...new Set(urls)].filter(u=>!u.startsWith('https://snipesmcgeee.github.io/pokeprof-assets/')); return same(other,[]);
  });
  test('v0.57 no Totems; Dudunsparce is Three-Segment 1 time in 100, or always when nicknamed for it',()=>{
    const totems=POKEDEX_DATA.filter(e=>/totem/i.test(e.formName||'')).length, got=(nick,n)=>{ const s=new Set(); for(let i=0;i<n;i++){ const p=add(206,30); p.nickname=nick; p.holder=a.id; a.party=[p]; p.equippedMoves=[{type:'Normal',category:'Physical',power:150},null,null,null]; checkEvolution(p); s.add(p.pokedexId+'|'+(p.formName||'')); } return [...s].sort().join(); };
    const real=Math.random, pick=r=>{ Math.random=()=>r; try{ const x=selectEvolutionBranch({pokedexId:206},getEvolutions(206)); return x.toFormName; }finally{ Math.random=real; } }, evens=['Silcoon','Cascoon'].map((n,i)=>{ Math.random=()=>i?0.51:0.49; try{ return getPokemonEntry(selectEvolutionBranch({pokedexId:265},getEvolutions(265)).toDexId).name===n; }finally{ Math.random=real; } });
    return same([totems,[pick(0),pick(0.9899),pick(0.9901),pick(0.9999),...evens],got('Three-Segment',12),got('Dudunsparce',12),getObtainableForms().has('982|Three-Segment'),getPokemonEntry(718,'10%').ability1],[0,[null,null,'Three-Segment','Three-Segment',true,true],'982|Three-Segment','982|',true,'Aura Break']);
  });
  const shop=()=>{ if(!a.party.length) strong(); a.currentLocation='viridianCity'; startMission(0); missionModalAideIndex=0; };
  const closeAll=()=>document.querySelectorAll('[id$="-modal"]').forEach(m=>m.remove());
  test('v0.57 selling pays half, and never more than is held',()=>{
    shop(); state.funds=10; state.professorBag={'ultra-ball':3,tm:2,'poke-ball':1}; sellItem('ultra-ball',1); const x=[state.funds,state.professorBag['ultra-ball']]; sellItem('ultra-ball',100); x.push(state.funds,'ultra-ball' in state.professorBag); sellItem('tm','all'); x.push(state.professorBag.tm); sellItem('poke-ball',1); x.push(state.funds); sellItem('poke-ball',1); x.push(state.funds); closeAll();
    return same(x,[20,2,40,false,2,40.5,40.5]);
  });
  test('v0.57 TMs, badges, HMs, key items and hiring can\'t be sold; AdminMode sells for $0',()=>{
    const no=ITEMS_DATA.filter(i=>String(i.bagType).toLowerCase()==='trainer'||i.itemCategory==='aide-hire'||i.itemId==='tm').filter(i=>getSellPrice(i)!==null).map(i=>i.itemId); starter.nickname='AdminMode'; const free=getSellPrice(getItem('ultra-ball')); starter.nickname=null; return same([no,free],[[],0]);
  });
  test('v0.57 every shop has a Sell list',()=>{ const bad=[]; strong(); ['viridianCity','celadonCity'].forEach(l=>{ a.currentLocation=l; startMission(0); missionModalAideIndex=0; state.professorBag={potion:4}; const c=$('shop-section-container'); renderShopSection(l); if(!/Sell items/.test(c.textContent)) bad.push(l); selectShopCategory('sell'); if(!/Potion.*Sell all/.test(c.textContent)) bad.push(l+' list'); shopCategoryBack(); closeAll(); }); return all(bad,()=>true); });
  test('v0.57 Shinydex: the Living Dex ✨ bar counts forms and shows shiny sprites',()=>{
    add(26,10,{shiny:true}); add(26,10,{shiny:true,form:'Alolan'}); add(26,10,{shiny:true,form:'Alolan'}); const d=livingDexInfo(); openShinydex(); const t=$('dex-list').textContent, imgs=[...$('dex-list').querySelectorAll('img')].map(i=>i.src);
    const r=[d.count('shiny'),d.total===getObtainableForms().size,t.includes('✨2 / '+d.total),imgs.length>0&&imgs.every(u=>u.includes('/pokemon/shiny/'))]; dexLivingDex=false; dexLivingFilter='owned'; return same(r,[2,true,true,true]);
  });
  test('v0.57 Objectives show live progress for each aide',()=>{
    const b=getAllGymBadgeIds(); getAllGymBadgeIds().forEach(i=>delete a.trainerBag[i]); b.slice(0,3).forEach(i=>a.trainerBag[i]=1); const f2=makeAide('faraday','M. Faraday','F','route1'); f2.trainerBag={[getChampionBadgeId()]:1,'legend-ribbon':1}; state.aides.push(f2);
    showInfoMenu(); renderInfoTopicPage('Objectives'); const t=$('info-modal').textContent; closeAll(); return all(['Carl Oak: 3 / 8 badges','M. Faraday: Champion ✅','Carl Oak: 3 / 24 badges','M. Faraday: Legend Ribbon ✅','Defeat Steven','Carl Oak: not yet','Owned: '],x=>!t.includes(x));
  });
  test('v0.57 "coming later" notes on the map and the mission screen',()=>{ const bad=[]; ['battleFrontier','pokeathlonDome','trainerTower'].forEach(l=>{ switchTab('map'); showMapDetail(l); if(!/Coming later/.test($('map-detail-content').textContent)) bad.push(l+' map'); shop(); selectMissionDest(l); if(!/Coming later/.test($('method-prefs').textContent)) bad.push(l+' mission'); closeAll(); }); return all(bad,()=>true); });
  test('v0.57 locked paths carry a lock, open ones don\'t',()=>{ activeMapRegion=MAP_ALL_REGIONS; switchTab('map'); const open=document.querySelectorAll('.map-lock').length; a.trainerBag={}; renderMap(); const one=document.querySelectorAll('.map-lock').length; state.aides.push(makeAide('faraday','M. Faraday','F','route1')); renderMap(); return (open===0&&one>10&&document.querySelectorAll('.map-lock').length===one*2)||[open,one].join(); });
  test('v0.57 a species seen at a place it has left is still listed',()=>{ state.locationEncounterLog.route30={'399|':{seen:4,caught:1}}; switchTab('map'); showMapDetail('route30'); const m=$('map-detail-content').textContent; dexMode='your'; return (/No longer found here/.test(m)&&/4 seen/.test(m)&&/no longer found here/.test(buildEncounteredAtHtml(399,null)))||m.slice(-160); });
  test('v0.57 the second aide\'s Pokémon: nickname, nature, moves and party evolution',()=>{
    const f2=makeAide('faraday','M. Faraday','F','route1'); state.aides.push(f2); a.party=[]; const p=add(1,10); p.holder=f2.id; f2.party=[p]; state.professorBag={natureMint:1,tm:3}; const x=[];
    showPokemonDetail(p.id); $('nickname-input').value='Zed'; saveNickname(p.id); x.push(p.nickname); confirmNatureChange(p.id,p.nature==='Bold'?'Calm':'Bold'); x.push(/Bold|Calm/.test(p.nature)); p.equippedMoves=[{type:'Grass',category:'Special',power:40},null,null,null]; openMoveSlot(p.id,0); showTMPicker(p.id,0,'upgrade'); setTMPick(2); confirmTMPick(); x.push(p.equippedMoves[0].power); openMoveSlot(p.id,1); showTMPicker(p.id,1,'add','Normal','Physical'); confirmTMPick(); x.push(p.equippedMoves[1].type,state.professorBag.tm||0);
    const m=add(458,20); m.holder=f2.id; const rem=add(223,20); rem.holder=f2.id; f2.party=[p,m,rem]; checkEvolution(m); x.push(m.pokedexId); closeAll(); switchTab('party'); x.push($('aide-roster').textContent.includes('Zed')); return same(x,['Zed',true,50,'Normal',0,226,true]);
  });
  test('v0.57 the crash log counts repeats, keeps 20, and skips network errors',()=>{
    localStorage.removeItem('pokeprof_error_log'); const fire=m=>window.dispatchEvent(Object.assign(new Event('error'),{error:new Error(m),message:m})); for(let i=0;i<5;i++) fire('same'); const x=[PokeProfCrash.read().length,PokeProfCrash.read()[0].n,document.querySelectorAll('#crash-notice').length]; $('crash-notice').remove(); fire('Failed to fetch'); fire('again'); x.push(PokeProfCrash.read().length,!!$('crash-notice')); for(let i=0;i<30;i++) fire('e'+i); x.push(PokeProfCrash.read().length); localStorage.removeItem('pokeprof_error_log'); return same(x,[1,5,1,2,false,20]);
  });
  test('v0.57 backup reminder: 100+ catches, no cloud, no export in 14 days',()=>{ const day=864e5, now=Date.now(), ask=(c,meta,cloud)=>{ state.totalCatches=c; localStorage.setItem('pokeprof_backup_meta',JSON.stringify(meta)); setCloudMeta({signedIn:cloud}); return needsBackupReminder(now); }; const x=[ask(99,{},false),ask(100,{},false),ask(100,{},true),ask(100,{lastExport:now-13*day},false),ask(100,{lastExport:now-15*day},false),ask(100,{snoozeUntil:now+day},false)]; localStorage.clear(); return same(x,[false,true,false,false,true,false]); });

  // ── v0.59 ──
  const names=()=>[...$('dest-list-container').querySelectorAll('button')].map(x=>(/selectMissionDest\('(\w+)'\)/.exec(x.getAttribute('onclick'))||[])[1]);
  const HALVES=LOCATIONS.filter(l=>l.partOf), WAYS=LOCATIONS.filter(l=>l.waypointOnly).map(l=>l.locationId), trip=(x,y,bag)=>[computeMissionDistance(x,y,bag||a.trainerBag),buildTravelPath(x,y,bag||a.trainerBag).slice(0,-1).map(i=>i+' '+locationDwell(i)).join()];
  const walk=(from,to)=>{ a.currentLocation=from; const p=buildTravelPath(from,to,a.trainerBag); beginTravel(a,from,p); const seen=[a.currentLocation]; for(let i=0;i<400&&a.travelPathIndex<a.travelPath.length;i++){ advanceTravelPath(0); if(seen[seen.length-1]!==a.currentLocation) seen.push(a.currentLocation); } return seen; };
  test('v0.59 every trip in DESIGN.md "Split Floors": the real path and its total, both ways',()=>{
    const T=[['route4W','route4',52,'mtMoon 19,mtMoonB1F 7,mtMoonB2F 25,mtMoonB1FE 1',52],['route44','blackthornCity',62,'icePath 28,icePathB1F 12,icePathB2F 2,icePathB3F 6,icePathB2FE 3,icePathB1FE 7,icePath1FE 4',28,{'hm-strength':1}],
      ['route23','indigoPlateau',51,'victoryRoad 13,victoryRoad2F 18,victoryRoad3F 17,victoryRoad2FE 3',51],['everGrandeCity','hoennPokemonLeague',53,'hoennVictoryRoad1F 9,hoennVictoryRoadB1F 14,hoennVictoryRoadB2F 13,hoennVictoryRoadB1FW 5,hoennVictoryRoad1FE 12',53],
      ['route106','graniteCaveStevensRoom',34,'graniteCave1F 6,graniteCaveB1F 1,graniteCaveB2F 12,graniteCaveB1FW 8,graniteCave1FW 7',13],['cinnabarIsland','pokemonMansionB1F',18,'pokemonMansion 4,pokemonMansion2F 8,pokemonMansion3F 2,pokemonMansion1FE 4',4],
      ['route114','meteorFallsStevensCave',17,'meteorFalls1F 7,meteorFalls1FBack 3,meteorFallsB1F 6,meteorFalls1FN 1',17],['route114','meteorFallsB1FBack',29,'meteorFalls1F 7,meteorFalls1FBack 3,meteorFallsB1F 6,meteorFalls1FBackW 8,meteorFallsB1FE 5',23],
      ['route125','shoalCaveIce',44,'shoalCave 16,shoalCaveStairs 5,shoalCaveInner 17,shoalCaveLower 6',22],['route24','ceruleanCaveB1F',36,'ceruleanCave 21,ceruleanCave2F 14,ceruleanCave1FW 1',36],
      ['mtSilver','mtSilverSummit',83,'mtSilver1F 5,mtSilverMountainside 9,mtSilver1FN 12,mtSilver1FTop 36,mtSilverTop 13,mtSilver4F 8',83],['route32','route33',12,'unionCave 6,unionCave1FS 6',12]];
    return all(T.map(([x,y,n,path,back,bag])=>same([trip(x,y,bag),trip(y,x,bag)[0]],[[n,path],back])),r=>r!==true);
  });
  test('v0.59 Route 46 doesn\'t lead up to Route 45; with the ledges unknown, Blackthorn to Route 44 is Ice Path, 62',()=>{ const r=[buildTravelPath('route45','route46',{})]; state.discoveredLocations.delete('route45'); const t=trip('blackthornCity','route44',{'hm-strength':1}); return same([r[0],buildTravelPath('route46','route45',{}).length,t],[['route46'],0,[62,'icePath1FE 4,icePathB1FE 7,icePathB2FE 3,icePathB3F 6,icePathB2F 2,icePathB1F 12,icePath 28']]); });
  test('v0.59 hidden halves: a floor\'s name and time, and nothing else of their own',()=>all(HALVES,l=>{ const f=getLocation(l.partOf); return !f||f.partOf||f.name!==l.name||f.region!==l.region||l.mapCol!==null||l.heals||l.shopTier||!(l.travelTime>0)||ENCOUNTERS.some(e=>e.locationId===l.locationId)||TRAINERS_DATA.some(t=>t.locationId===l.locationId); })===true&&same([HALVES.length,WAYS],[19,['undergroundPath5','undergroundPath6','undergroundPath8','undergroundPath7']]));
  test('v0.59 the mission list has every floor once, and no hidden half or Underground Path',()=>{ strong(); a.currentLocation='viridianCity'; startMission(0); selectMissionRegion('All'); const n=names(), want=LOCATIONS.filter(l=>!l.partOf&&!l.waypointOnly).map(l=>l.locationId); $('mission-modal').remove(); return same([n.length,new Set(n).size,want.filter(x=>!n.includes(x)),n.includes('hoennSafariGate'),want.length],[want.length,want.length,[],true,369]); });
  test('v0.59 picking a floor goes to its nearest half, and already being on either half means staying',()=>{
    const r=[buildTravelPath('blackthornCity','icePath',a.trainerBag),buildTravelPath('route44','icePath',a.trainerBag)]; a.currentLocation='icePath1FE'; r.push(computeMissionDistance('icePath1FE','icePath',a.trainerBag)); strong(); missionModalAideIndex=0; state._missionDest='icePath'; state._wanderSelected=false; confirmMission(); r.push([a.currentLocation,a.missionDestination,a.travelPath.length]);
    a.currentLocation='blackthornCity'; state._missionDest='icePath'; confirmMission(); r.push([a.currentLocation,a.missionDestination]); return same(r,[['icePath1FE'],['icePath'],0,['icePath1FE','icePath1FE',0],['icePath1FE','icePath1FE']]);
  });
  test('v0.59 an aide walks the whole of Ice Path, and the log names floors, not halves',()=>{ strong(); delete a.trainerBag['hm-surf']; state.log=[]; const s=walk('route44','blackthornCity'), t=state.log.map(l=>l.message||l.msg||l.text||'').filter(x=>/arrived at/.test(x)).map(x=>x.replace(/.*arrived at |!/g,'')).reverse(); return same([s.join(),a.currentLocation===a.missionDestination,t.join()],['icePath,icePathB1F,icePathB2F,icePathB3F,icePathB2FE,icePathB1FE,icePath1FE,blackthornCity',true,'Ice Path 1F,Ice Path - B1F,Ice Path - B2F,Ice Path - B3F,Ice Path - B2F,Ice Path - B1F,Ice Path 1F,Blackthorn City']); });
  test('v0.59 stepping from one half straight into the other isn\'t a second arrival',()=>{ state.log=[]; walk('route32','route33'); return same(state.log.filter(l=>/arrived at Union Cave/.test(JSON.stringify(l))).length,1); });
  test('v0.59 what\'s past a hidden half or an Underground Path is discovered too, and never announced as itself',()=>{
    const from=l=>{ state.discoveredLocations=new Set([l]); const said=[]; discoverAround(l,x=>said.push(x)); return [said.sort().join(),state.discoveredLocations.size>1]; };
    return same([from('mtMoonB2F')[0],from('route5')[0],from('blackthornCity')[0].split(',').filter(x=>/ice/.test(x)),from('graniteCaveB2F')[0]],['mtMoonB1F,route4','ceruleanCity,pokemonDaycare,route6,saffronCity',['icePath','icePathB1F','icePathB2F','icePathB3F'],'graniteCave1F,graniteCaveB1F,graniteCaveStevensRoom']);
  });
  test('v0.59 both halves share one wild table, one record and one set of method checkboxes',()=>{
    strong(); const t=x=>JSON.stringify(buildRouteTable(x,a.trainerBag)), sameTable=HALVES.every(l=>t(l.locationId)===t(l.partOf)&&t(l.partOf).length>5);
    state.professorBag={'poke-ball':999}; a.currentLocation=a.missionDestination='mtMoonB1FE'; for(let i=0;i<400;i++) gameTick(); const live=Object.keys(state.locationEncounterLog).join(); state.locationEncounterLog={}; a.nextEncounterIn=10; processOfflineTime(3600); const keys=Object.keys(state.locationEncounterLog), off=keys.includes('mtMoonB1F')&&keys.every(k=>!getLocation(k).partOf);
    state.locationMethodPrefs={meteorFalls1F:{methods:['surf'],weights:{surf:1},knownMethods:['cave','surf']}}; a.currentLocation='meteorFalls1FN'; const e=new Set(); const pick=pickMethodForLocation; pickMethodForLocation=function(){ const r=pick.apply(null,arguments); e.add(r); return r; }; try{ for(let i=0;i<40;i++) rollEncounter(0); }finally{ pickMethodForLocation=pick; }
    return same([sameTable,live,off,[...e].join()],[true,'mtMoonB1F',true,'surf']);
  });
  test('v0.59 Wander: a floor is one target, explored from either half, and never a waypoint',()=>{
    strong(); const r=[]; state.visitedLocations.delete('icePath'); r.push(chooseWanderDestination('blackthornCity','encounters',a.trainerBag,{party:[]}).loc); arriveAtLocation('icePath1FE',a); r.push(state.visitedLocations.has('icePath'));
    WAYS.concat(HALVES.map(l=>l.locationId)).forEach(x=>state.visitedLocations.delete(x)); const p=new Set(); for(let i=0;i<300;i++) p.add(chooseWanderDestination('route5','random',a.trainerBag,{party:[]}).loc); r.push([...p].filter(x=>getLocation(x).partOf||getLocation(x).waypointOnly).length,floorOf(chooseWanderDestination('route5','encounters',a.trainerBag,{party:[]}).loc)===chooseWanderDestination('route5','encounters',a.trainerBag,{party:[]}).loc);
    a.wanderMode=true; a.wanderMetric='encounters'; a.currentLocation=a.missionDestination='icePath1FE'; a.travelPath=[]; a.travelPathIndex=0; const real=chooseWanderDestination; chooseWanderDestination=()=>({loc:'icePath',exploring:false}); try{ evaluateWanderTarget(0); }finally{ chooseWanderDestination=real; } r.push(a.travelPath.length);
    return same(r,['icePath',true,0,true,0]);
  });
  test('v0.59 a wipe on the way to a floor sends the aide to its nearest half again',()=>{ strong(); a.currentLocation='icePathB1FE'; a.lastHealLocation='blackthornCity'; a.missionDestination='icePathB1F'; a.travelPath=['icePathB1F']; a.travelPathIndex=1; endMission('faint',0); document.querySelectorAll('[id$="-modal"]').forEach(m=>m.remove()); return same([a.currentLocation,a.missionDestination],['icePath1FE','icePathB1FE']); });
  test('v0.59 the map shows one dot and one floor row for both halves, with the aide on it',()=>{
    a.currentLocation='mtMoonB1FE'; activeMapRegion='Kanto'; renderMap(); showMapDetail('mtMoon'); const rows=[...document.querySelectorAll('.map-floor-row')].map(x=>x.textContent), head=$('map-detail-content').textContent; const dot=getMapDotId('mtMoonB1FE'), label=[...document.querySelectorAll('#map-zoom-group text')].map(t=>t.textContent).find(t=>/^Mt. Moon/.test(t)); showMapDetail('mtMoonB1F',true); const here=/Carl Oak here/.test($('map-detail-content').textContent);
    return same([dot,rows.length,/here/.test(rows[1]),/3 floors/.test(head),label,here,MAP_ART.groups.unionCave.floors],['mtMoon',3,true,true,'Mt. Moon · B1F',true,[['unionCave','1F'],['unionCaveB1F','B1F'],['unionCaveB2F','B2F']]]);
  });
  test('v0.59 healing spots: the five new ones heal, National Park doesn\'t',()=>same(['kindleRoad','seavaultCanyon','trainerTower','silphCo9F','hoennSafariGate','nationalPark'].map(isHealLocation),[true,true,true,true,true,false]));
  test('v0.59 Hoenn Safari Zone Gate: free to reach, the pass to go in, none to leave',()=>{ const no={}, yes={hoennSafariPass:1}; return same([buildTravelPath('route121','hoennSafariGate',no),buildTravelPath('hoennSafariGate','hoennSafariArea1',no),buildTravelPath('hoennSafariGate','hoennSafariArea1',yes),buildTravelPath('hoennSafariArea1','route121',no),buildRouteTable('hoennSafariGate',a.trainerBag).length],[['hoennSafariGate'],[],['hoennSafariArea1'],['hoennSafariGate','route121'],0]); });
  test('v0.59 regional forms keep their form in gym battles: types in both kinds, sprite and name on screen',()=>{
    add(122,60,{party:true,form:'Galarian'}); const asked=new Set(), real=getPokemonEntry, fight=runTrainerBattle; let inside=false; getPokemonEntry=function(d,f){ if(inside&&d===122) asked.add(String(f)); return real.apply(this,arguments); }; runTrainerBattle=function(){ inside=true; try{ return fight.apply(this,arguments); }finally{ inside=false; } };
    const buildEnemy=()=>[{id:'e1',pokedexId:74,level:10,currentHP:30,maxHP:30,stats:{hp:30,atk:20,def:20,spatk:10,spdef:10,speed:5},equippedMoves:[{type:'Rock',category:'Physical',power:40},null,null,null]}], r=[];
    try{ [runOneGymBattle,runOneGymBattleSilent].forEach(f=>{ asked.clear(); f(buildEnemy(),0); r.push([...asked].join()); a.party[0].currentHP=a.party[0].maxHP; }); }finally{ getPokemonEntry=real; runTrainerBattle=fight; }
    const url=getSpriteUrl, drawn=new Set(); getSpriteUrl=function(d,b,sh,f){ if(d===122) drawn.add(String(f)); return url.apply(this,arguments); }; const st=window.setTimeout; window.setTimeout=(f,ms)=>{ if(!(setTimeout.n>6)){ setTimeout.n=(setTimeout.n||0)+1; f(); } return 0; };
    try{ a.currentLocation='pewterCity'; watchedBattle={trainerId:'brock',tier:1,isGauntlet:false,leg:0,aideIndex:0}; runWatchedBattleLeg(); }finally{ getSpriteUrl=url; window.setTimeout=st; document.querySelectorAll('#battle-modal').forEach(m=>m.remove()); watchedBattle=null; }
    r.push([...drawn].join(),url(122,'',false,'Galarian')!==url(122,'',false,null)); return same(r,['Galarian','Galarian','Galarian',true]);
  });
  test('v0.59 map rings: double for a full shop, dotted for heals only; the mission list matches',()=>{
    renderMap(); const ring=id=>{ const l=getLocation(id), t=[...document.querySelectorAll('#map-zoom-group > g')].find(g=>[...g.querySelectorAll('text')].some(x=>x.textContent===(l.mapLabel||l.name))), c=t.querySelectorAll('circle'); return [c.length,c[c.length-1].getAttribute('stroke'),!!c[c.length-1].getAttribute('stroke-dasharray')]; };
    const b=id=>getDestMarkerBorder(getLocation(id)); return same([ring('celadonCity'),ring('ceruleanCity'),ring('hoennSafariGate'),ring('route1'),b('celadonCity'),b('ceruleanCity'),b('hoennSafariGate'),b('route1')],[[2,'#2ecc71',false],[1,'#2ecc71',false],[1,'#e63946',true],[1,'#5dade2',false],'border:3px double #2ecc71;','border-color:#2ecc71;','border:2px dotted #e63946;','']);
  });
  test('v0.59 the map legend opens and closes, and the device remembers it',()=>{ localStorage.removeItem('pokeprof_map_legend'); mapLegendOpen=true; renderMap(); const el=$('map-legend'), r=[/Full shop, heals/.test(el.textContent)]; $('map-legend-title').click(); r.push(/Full shop/.test(el.textContent),localStorage.getItem('pokeprof_map_legend')); renderMap(); r.push(/Full shop/.test($('map-legend').textContent)); $('map-legend-title').click(); r.push(/Ferry/.test(el.textContent),localStorage.getItem('pokeprof_map_legend')); return same(r,[true,false,'closed',false,true,'open']); });
  test('v0.59 region names: discovered regions only, gone once zoomed in',()=>{ const t=()=>{ renderMap(); return [...document.querySelectorAll('#map-region-names text')].map(x=>x.textContent).join(); }; const r=[t()]; state.discoveredLocations=new Set(['newBarkTown','route29']); r.push(t(),mapRegionLabelOpacity(1),mapRegionLabelOpacity(1.7),mapRegionLabelOpacity(8)); return same([r[0].split(',').sort().join(),...r.slice(1)],['HOENN,ISLANDS,JOHTO,KANTO,SEVII','JOHTO',0.92,0,0]); });
  test('v0.59 zoom goes as far as 15-pixel names, never less than 8 times',()=>{ const g=_mapGeom, b=_mapBox; _mapGeom={gridW:4000,gridH:3000}; _mapBox={w:375,h:400}; const x=getMapZoomMax(); _mapGeom={gridW:400,gridH:300}; const y=getMapZoomMax(); _mapBox=null; const z=getMapZoomMax(); _mapGeom=g; _mapBox=b; return same([Math.round(x*11*375/4000),y,z],[15,8,8]); });
  test('v0.59 trainer card: mission buttons above the party, open or collapsed, with Exp Share beside them',()=>{
    strong(); a.trainerBag.expShare=1; const look=()=>{ renderParty(); updateAllAideLocations(); const s=$('aide-section-0'), c=s.querySelector('.aide-controls'), o=['aide-party-sprites-row-0','aide-location-0'].every(i=>$(i).compareDocumentPosition(c)&4), list=$('party-list-0'); return [[...c.querySelectorAll('button')].map(b=>b.textContent.replace(/[^A-Za-z: ]/g,'').trim()).join('|'),!!o,list?!!(c.compareDocumentPosition(list)&4):null,s.querySelectorAll('#btn-recall-0').length]; };
    collapsedAides.delete(0); const open=look(); collapsedAides.add(0); const shut=look(); collapsedAides.delete(0); renderParty(); const btn='Send on Mission|Recall|Exp Share: '+(a.expShareActive?'ON':'OFF'); return same([open,shut],[[btn,true,true,1],[btn,true,null,1]]);
  });

  // ── v0.60 ──
  const instant=f=>{ const st=window.setTimeout, q=[]; window.setTimeout=(g,ms)=>{ q.push(g); return 0; }; const run=()=>{ for(let n=0;q.length&&n<20000;n++) q.shift()(); }; try{ return f(run); }finally{ window.setTimeout=st; closeWatchedBattle(); localStorage.removeItem('pokeprof_pick_moves'); } };
  const dexCell=n=>[...document.querySelectorAll('#dex-list div')].find(d=>d.onclick&&d.textContent.startsWith('#'+n+' ')), formBtns=()=>[...document.querySelectorAll('#dex-list button')].filter(b=>/selectDexForm/.test(b.getAttribute('onclick')||'')).map(b=>b.textContent);
  test('v0.60 Your Pokédex only shows forms you have seen: the list, the card and the buttons',()=>{
    state.formsDiscovered={}; const q=add(26,20,{form:'Alolan'}); state.dexHistory={26:1}; recordFormDiscovered(26,'Alolan'); recordNewSpecies(26,'Raichu','Alolan'); dexMode='your'; dexLivingDex=false; dexResearchFilter='off'; dexView='grid'; switchTab('dex');
    const c=dexCell(26), r=[c.querySelector('img').src===getSpriteUrl(26,'',false,'Alolan')]; c.click(); r.push(dexSelectedFormName,formBtns()); dexSelectedFormName=null; renderDex(); r.push(dexSelectedFormName);
    dexSelectedFamily=getPokemonEntry(26).familyId; dexView='species'; renderDex(); r.push(/Raichu \(Alolan\)/.test($('dex-list').textContent)); dexMode='official'; dexSelectedDexId=26; dexSelectedFormName=null; dexView='detail'; renderDex(); r.push(formBtns().length>1,dexSelectedFormName);
    add(26,20); recordNewSpecies(26,'Raichu',null); dexMode='your'; dexView='grid'; renderDex(); dexCell(26).click(); r.push(dexSelectedFormName,formBtns().length); return same(r,[true,'Alolan',[],'Alolan',true,true,null,null,2]);
  });
  test('v0.60 Growlithe and the other species with an unmet regional form show no buttons for it',()=>{ state.formsDiscovered={}; add(58,10); state.dexHistory={58:1}; recordNewSpecies(58,'Growlithe',null); dexMode='your'; dexSelectedDexId=58; dexSelectedFormName=null; dexView='detail'; switchTab('dex'); return same(formBtns(),[]); });
  test('v0.60 time away gives each aide its own friendship, once',()=>{
    const b=makeAide('faraday','M. Faraday','F','palletTown'); state.aides.push(b); const p=strong(), q=add(151,95); q.holder=b.id; b.party=[q]; state._friendshipTick=0; processOfflineTime(6*3600); const two=[p.friendship,q.friendship]; state.aides.length=1; p.friendship=0; state._friendshipTick=100; processOfflineTime(3600); return same([two,p.friendship,state._friendshipTick],[[120,120],20,100]);
  });
  test('v0.60 Pokémon belong to an aide by id: a renamed aide keeps its party, log lines and party evolutions',()=>{
    const p=add(458,20,{party:true}), rem=add(223,20,{party:true}); a.party=[p,rem]; const was=a.name; a.name='Zelda'; try{ checkEvolution(p); const line=state.log[0]; switchTab('party'); showPokemonDetail(p.id); const card=$('poke-modal').textContent; $('poke-modal').remove(); assignToAide(add(1,5).id,0); return same([p.pokedexId,line.aideId,/Holder: Zelda/.test(card),a.party[a.party.length-1].holder],[226,a.id,true,'carl-oak']); }finally{ a.name=was; }
  });
  test('v0.60 TMs: choose how many for a new move, up to the cap or what you own; Back uses none',()=>{
    const p=add(150,30), slot=getAvailableMoveSlots(getPokemonEntry(150)).filter(s=>s.powerCap>=100)[0], r=[]; p.equippedMoves=[null,null,null,null]; state.professorBag={tm:9}; showPokemonDetail(p.id); openMoveSlot(p.id,0); showTMPicker(p.id,0,'add',slot.type,slot.category); r.push($('tm-pick-power').textContent); setTMPick(99); r.push($('tm-pick-n').textContent,$('tm-pick-power').textContent); openMoveSlot(p.id,0); r.push(state.professorBag.tm,p.equippedMoves[0]);
    showTMPicker(p.id,0,'add',slot.type,slot.category); setTMPick(3); confirmTMPick(); r.push(state.professorBag.tm,p.equippedMoves[0].power); state.professorBag.tm=500; openMoveSlot(p.id,0); showTMPicker(p.id,0,'upgrade'); confirmTMPick(); r.push(p.equippedMoves[0].power===slot.powerCap,500-state.professorBag.tm===(slot.powerCap-50)/5);
    openMoveSlot(p.id,0); showTMPicker(p.id,0,'change',slot.type,slot.category==='Physical'?'Special':'Physical'); setTMPick(2); confirmTMPick(); r.push(p.equippedMoves[0].power); closeAll(); return same(r,['New move at power 40','9','New move at power 80',9,null,6,50,true,true,45]);
  });
  test('v0.60 Gmax and Eternamax weight is ???; unpublished Mega abilities say so; battle forms stay out of the chain',()=>{
    dexMode='official'; dexView='detail'; switchTab('dex'); const page=(d,f)=>{ dexSelectedDexId=d; dexSelectedFormName=f; renderDex(); return $('dex-list').textContent; }, g=POKEDEX_DATA.filter(p=>/g?max$/i.test(p.formName||'')), m=[[491,'Mega'],[718,'Mega'],[801,'Mega'],[801,'Original mega'],[807,'Mega']];
    const chain=()=>[...document.querySelectorAll('#dex-list [data-dexid]')].map(n=>n.dataset.formname).filter(Boolean); page(718,'Mega'); const z=chain(); page(6,'Gmax'); return same([g.length,g.filter(p=>!/⚖️ \?\?\?/.test(page(p.dexId,p.formName))).length,m.filter(([d,f])=>!/Not revealed yet/.test(page(d,f))).length,/Not revealed/.test(page(150,'Mega x')),z,chain(),/10301/.test(getSpriteUrl(718,'',false,'Mega'))],[35,0,0,false,[],[],true]);
  });
  test('v0.60 the packed wild Pokémon file gives whole rows',()=>all(ENCOUNTERS,e=>Object.keys(e).join()!=='locationId,dexId,minLevel,maxLevel,encounterRate,encounterMethod,requiresItem,formName'||!(e.minLevel<=e.maxLevel)||!(e.encounterRate>0)||!e.encounterMethod||e.requiresItem===undefined||e.formName===undefined));

  // Gym trainers
  const gyms=[...new Set(TRAINERS_DATA.filter(t=>isTownGym(t.trainerId)).map(t=>t.trainerId))], crew=()=>{ for(let i=0;i<5;i++) strong(); a.party.forEach(p=>{ p.equippedMoves=[{type:'Psychic',category:'Special',power:120},{type:'Fire',category:'Special',power:120},{type:'Ice',category:'Special',power:120},null]; }); };
  test('v0.60 every gym has its trainers, 4 at most, each with a picture; Jasmine has none',()=>same([gyms.length,gyms.filter(g=>!Array.isArray(GYM_TRAINERS[g])),gyms.filter(g=>!gymTrainersOf(g).length),Object.keys(GYM_TRAINERS).filter(g=>!gyms.includes(g)),Object.values(GYM_TRAINERS).flat().filter(t=>t.length!==3||!/^(kanto|johto|hoenn)-[a-z-]+$/.test(t[2])).length,Math.max(...Object.values(GYM_TRAINERS).map(x=>x.length))],[24,[],['jasmine'],[],0,4]));
  test('v0.60 gym trainers\' teams: 1 to 3 of the gym\'s own, under the leader\'s level, every tier',()=>{
    const bad=[]; gyms.forEach(g=>[1,2,3,4,5,6,7,8,10].forEach(t=>{ const lead=buildEnemyTeam(g,t), top=Math.max(...lead.map(x=>x.level)), types=new Set([...lead,...(t>1&&t<9?buildEnemyTeam(g,t-1):[])].map(x=>x.pokedexId)); gymTrainersOf(g).forEach((_,i)=>{ const team=buildGymTrainerTeam(g,t,i), want=t<3?1:t<5?1+i%2:t>8||i===gymTrainersOf(g).length-1?3:2; if(team.length!==want||team.some(x=>x.level!==top-4-want||!types.has(x.pokedexId)||!(x.maxHP>0)||!x.equippedMoves.some(Boolean))) bad.push(g+t+'/'+i); }); })); return all(bad,()=>true);
  });
  test('v0.60 an idle gym battle is the whole gym: every trainer, then the leader, then only the leader',()=>{
    crew(); a.currentLocation=a.missionDestination='celadonCity'; a.party.forEach(p=>{ p.currentHP=1; }); const order=[], real=runTrainerBattle; runTrainerBattle=function(p,e){ order.push(e[0].id.replace(/-\d+$/,'')+(p.every(x=>x.currentHP===x.maxHP)?'':' hurt')); return real.apply(this,arguments); };
    try{ runGymEncounter('erika',1,0); const first=order.splice(0), left=JSON.stringify(a.gymTrainers); runGymEncounter('erika',2,0); return same([first,left,hasGymBadge('erika',a.trainerBag),order],[['enemy-erika-1-t0','enemy-erika-1-t1','enemy-erika-1-t2','enemy-erika-1-t3','enemy-erika-1-0'],'{}',true,['enemy-erika-2-0']]); }finally{ runTrainerBattle=real; }
  });
  ['live','away'].forEach(how=>test('v0.60 a lost idle gym ('+how+') keeps the beaten trainers, and the next try starts after them',()=>{
    strong(); a.currentLocation=a.missionDestination='celadonCity'; const order=[], real=runTrainerBattle; let lose=3; runTrainerBattle=function(p,e){ order.push(e[0].id.split('-')[3]); const w=--lose?'player':'enemy'; (w==='player'?e:p).forEach(x=>{ x.currentHP=0; }); return {winner:w,log:[]}; }; const sum={gymWins:0,gymLosses:0}, go=()=>how==='live'?runGymEncounter('erika',1,0):runGymEncounterSilent('erika',1,sum,0);
    try{ go(); const kept=a.gymTrainers.erika, badge=hasGymBadge('erika',a.trainerBag), save=buildSaveObject().state.aides[0].gymTrainers.erika; lose=99; go(); return same([kept,badge,save,order,hasGymBadge('erika',a.trainerBag),how==='live'||[sum.gymWins,sum.gymLosses].join()],[2,false,2,['t0','t1','t2','t2','t3','0'],true,how==='live'||'1,1']); }finally{ runTrainerBattle=real; }
  }));
  test('v0.60 beaten trainers are kept per aide',()=>{ const b=makeAide('faraday','M. Faraday','F','celadonCity'); state.aides.push(b); markGymTrainerBeaten(a,'erika',1); return same([nextGymTrainer(a,'erika'),nextGymTrainer(b,'erika'),nextGymTrainer(a,'jasmine')],[2,0,-1]); });
  test('v0.60 Red keeps the potion rule: no free heal away from a town',()=>{ const p=strong(); p.currentHP=1; state.professorBag={}; healBeforeGymFight('red',0); const r=[p.currentHP]; healBeforeGymFight('erika',0); r.push(p.currentHP===p.maxHP); return same(r,[1,true]); });

  // Watched battles
  test('v0.60 the gym list: beaten, next, leader, free heal; winning brings you back, the last win gives the badge',()=>instant(run=>{
    crew(); a.currentLocation=a.missionDestination='vermillionCity'; a.party[0].currentHP=1; startWatchedGymBattle('ltSurge',0); const rows=()=>[...document.querySelectorAll('.gymlist-row')].map(x=>x.textContent.replace(/^🧑/,'')), r=[rows()]; $('gymlist-modal').querySelector('button').click(); r.push(a.party[0].currentHP===a.party[0].maxHP);
    runWatchedBattleLeg(); run(); r.push(/Sailor Dwayne is beaten/.test($('battle-result-area').textContent)); $('battle-result-area').querySelector('button').click(); r.push(rows().slice(0,2)); closeWatchedBattle(); startWatchedGymBattle('ltSurge',0); r.push(rows()[0]); for(let i=0;i<3;i++){ runWatchedBattleLeg(); run(); if(i<2) $('battle-result-area').querySelector('button').click(); } r.push(/Victory/.test($('battle-result-area').textContent),hasGymBadge('ltSurge',a.trainerBag),watchedBattle!==null); $('battle-result-area').querySelector('button').click(); r.push(watchedBattle); startWatchedGymBattle('ltSurge',0); r.push(!!$('teamorder-modal'),!!$('gymlist-modal'));
    return same(r,[['Sailor DwayneNext · 1 Pokémon','Engineer Baily1 Pokémon','Gentleman Tucker1 Pokémon','Lt. SurgeLeader · 2 Pokémon'],true,true,['Sailor Dwayne✓ Beaten','Engineer BailyNext · 1 Pokémon'],'Sailor Dwayne✓ Beaten',true,true,true,null,true,false]);
  }));
  const pickFight=(team,foe)=>{ localStorage.setItem('pokeprof_pick_moves','1'); a.currentLocation='vermillionCity'; watchedBattle={trainerId:'ltSurge',tier:1,isGauntlet:false,leg:1,aideIndex:0,list:true,trainer:0,screen:null}; const f=makeFight(partyForBattle(a),foe); showBattleScreen(f); return f; };
  const tank=(id,o)=>Object.assign({id,pokedexId:101,level:50,currentHP:9999,maxHP:9999,stats:{atk:5,def:400,spatk:5,spdef:400,spd:1},equippedMoves:[{type:'Electric',category:'Special',power:40},null,null,null]},o||{});
  test('v0.60 you pick the move; three in a row rests it; the real party waits for the end',()=>instant(run=>{
    const p=strong(); p.equippedMoves=[{type:'Psychic',category:'Special',power:90},{type:'Ground',category:'Physical',power:40},null,null]; const f=pickFight(a,[tank('e1')]); run(); const r=[watchedBattle.screen.view,[...document.querySelectorAll('.battle-move')].map(b=>b.textContent)];
    pickBattleMove(0); run(); pickBattleMove(0); run(); r.push([...document.querySelectorAll('.battle-move')].map(b=>b.disabled+b.textContent.slice(-11))); const n=f.log.length; pickBattleMove(0); r.push(f.log.length===n); pickBattleMove(1); run(); r.push(f.log.filter(x=>x.attacker===p.id).map(x=>x.move.type),document.querySelectorAll('.battle-move')[0].disabled,f.p.currentHP<p.maxHP,p.currentHP===p.maxHP);
    return same(r,['moves',['🌀 90Psychic×1','💥 40Ground×2'],['truerest 1 turn','false 40Ground×2'],true,['Psychic','Psychic','Ground'],false,true,true]);
  }));
  test('v0.60 switching uses the turn; after a faint the next one is your choice and free',()=>instant(run=>{
    const p=strong(), q=strong(), z=strong(); const f=pickFight(a,[tank('e1')]); run(); setBattleView('switch'); const rows=document.querySelectorAll('.battle-switch-row').length, chips=$('battle-modal').textContent.includes('Uses your turn'); pickBattleSwitch(q.id); run(); const r=[rows,chips,f.p.id===q.id,f.log.map(x=>x.send?'send':x.attacker)];
    f.p.currentHP=1; f.e.stats.spatk=900; f.e.stats.spd=999; f.p.equippedMoves=[{type:'Normal',category:'Physical',power:40},null,null,null]; pickBattleMove(0); run(); const n=f.log.length; r.push(watchedBattle.screen.view,/Who's next/.test($('battle-modal').textContent)); pickBattleSwitch(q.id); r.push(watchedBattle.screen.view); pickBattleSwitch(z.id); run(); r.push(f.log.length-n,f.p.id===z.id,watchedBattle.screen.view); return same(r,[2,true,true,['send','e1'],'send',true,'send',1,true,'moves']);
  }));
  test('v0.60 Auto asks first, then finishes this fight; everything lands together at the end',()=>instant(run=>{
    const p=strong(); p.level=50; recalcStats(p); p.currentHP=p.maxHP; const e0=p.exp; const foe=buildGymTrainerTeam('ltSurge',1,0); const f=pickFight(a,foe); run(); askBattleAuto(true); const r=[/Let Auto finish this fight/.test($('battle-modal').textContent)]; askBattleAuto(false); r.push(watchedBattle.screen.view,p.exp===e0); askBattleAuto(true); confirmBattleAuto(); run(); r.push(watchedBattle.screen.view,p.exp>e0,a.gymTrainers.ltSurge,[...document.querySelectorAll('.battle-balls svg')].length); return same(r,[true,'moves',true,'done',true,1,1]);
  }));
  test('v0.60 closing mid-fight means it didn\'t happen; the fighting aide waits, the other carries on',()=>instant(run=>{
    const p=strong(), b=makeAide('faraday','M. Faraday','F','route1'), q=add(151,95); q.holder=b.id; b.party=[q]; state.aides.push(b); pickFight(a,[tank('e1')]); run(); pickBattleMove(0); run(); const saved=buildSaveObject().state; a.nextEncounterIn=b.nextEncounterIn=50; for(let i=0;i<5;i++) gameTick(); const r=[saved.aides[0].party[0].currentHP===p.maxHP,JSON.stringify(saved.aides[0].gymTrainers||{}),a.nextEncounterIn,b.nextEncounterIn]; b.currentLocation='viridianCity'; q.currentHP=1; checkLocationHeal(1); r.push(q.currentHP===q.maxHP);
    endWatchedBattleAfterAway(300); r.push(!!watchedBattle); const at=a.currentLocation; processOfflineTime(300); r.push(a.currentLocation===at); endWatchedBattleAfterAway(900); r.push(watchedBattle,!!$('battle-modal')); return same(r,[true,'{}',50,45,true,true,true,null,false]);
  }));
  test('v0.60 a long time away lets the computer\'s own fight count before the catch-up',()=>instant(()=>{ crew(); a.currentLocation='vermillionCity'; startWatchedGymBattle('ltSurge',0); runWatchedBattleLeg(); endWatchedBattleAfterAway(3600); return same([a.gymTrainers.ltSurge,watchedBattle],[1,null]); }));
  test('v0.60 picking moves works in a League and keeps its rules: a lost leg resets it',()=>instant(run=>{
    const p=strong(); localStorage.setItem('pokeprof_pick_moves','1'); getAllGymBadgeIds().slice(0,8).forEach(x=>{ a.trainerBag[x]=1; }); a.currentLocation='indigoPlateau'; startWatchedGymBattle('eliteFourChampion',0); const r=[!!$('teamorder-modal').querySelector('.pick-moves-row')]; confirmTeamOrder(); run(); r.push(watchedBattle.screen.view,watchedBattle.screen.f.enemy.length); watchedBattle.screen.f.p.currentHP=1; watchedBattle.screen.f.enemy.forEach(x=>{ x.stats.spd=999; x.currentHP=x.maxHP=9999; }); pickBattleMove(0); run(); r.push(/Lost at leg 1\/5/.test($('battle-result-area').textContent),p.currentHP); return same(r,[true,'moves',5,true,0]);
  }));

  // Map
  test('v0.60 a colored pin and a jump button for each aide; jumping centers the map on it',()=>{
    state.aides.push(makeAide('faraday','M. Faraday','F','mtMoonB1F')); a.currentLocation='goldenrodCity'; activeMapRegion='Johto'; switchTab('map'); const g=getLocation('goldenrodCity'), m=getLocation('mtMoon'), pins=[...document.querySelectorAll('.map-pin')].map(p=>[+p.dataset.col,+p.dataset.row,p.textContent]), btn=document.querySelectorAll('#map-jump button'); mapView.scale=3; btn[1].click(); const G=_mapGeom, x=mapView.tx+mapView.scale*((m.mapCol-G.minCol)*G.CELL+G.PAD), y=mapView.ty+mapView.scale*((m.mapRow-G.minRow)*G.CELL+G.PAD);
    return same([pins,btn.length,Math.abs(x-G.gridW/2)<0.01,Math.abs(y-G.gridH/2)<0.01,activeMapRegion,[...document.querySelectorAll('#map-svg text')].filter(t=>t.textContent===a.emoji).length],[[[g.mapCol,g.mapRow,a.emoji],[m.mapCol,m.mapRow,'F']],2,true,true,'Kanto',0]);
  });

  // ── Set up a save for the reload test ──
  reset(); switchTab('party');
  const f=makeAide('faraday','M. Faraday','👩🏽','route1'); state.aides.push(f);
  const p1=add(6,40,{party:true}), p2=add(26,33,{form:'Alolan',friendship:77}); p2.holder=f.id; f.party=[p2]; p2.nickname='Zap';
  recordFormDiscovered(26,'Alolan'); state.locationEncounterLog={route1:{'26|Alolan':{seen:3,caught:1}}}; state.professorBag={'ultra-ball':7}; dexCatchesSort='friendship'; dexCatchesSortDir='desc';
  return JSON.stringify(out);
}
// Read before and after a reload; the two must match.
function saveSnapshot(){
  return JSON.stringify({aides:state.aides.map(a=>[a.name,a.currentLocation,a.party.map(p=>[p.id,p.pokedexId,p.formName,p.level,p.friendship,p.nickname]),a.party.every(p=>state.dex.includes(p))]),
    box:state.dex.length,log:state.locationEncounterLog,bag:state.professorBag,places:[state.discoveredLocations.size,state.visitedLocations.size],sort:[dexCatchesSort,dexCatchesSortDir],forms:state.formsDiscovered});
}

// v0.57 — start-up and cloud tests: they need their own page, storage or a pretend cloud.
const idbRun=(idb,mode,f)=>new Promise((res,rej)=>{ const q=idb.open('pokeprof'); q.onerror=()=>rej(q.error); q.onsuccess=()=>{ const db=q.result, tx=db.transaction('records',mode), st=tx.objectStore('records'), out=f(st); tx.oncomplete=()=>{ db.close(); res(out&&out.result); }; }; });
async function startupTests(results){
  const check=async(name,f)=>{ let r; try{ r=await f(); }catch(e){ r='threw '+e.message; } results.push([r===true,name,r===true?'':String(r)]); };
  const same=(got,want)=>JSON.stringify(got)===JSON.stringify(want)||'got '+JSON.stringify(got)+', want '+JSON.stringify(want);
  const saved=async()=>{ const idb=new IDBFactory(), w=await openGame(idb); w.eval('state.funds=4321'); await w.eval('saveGame()'); w.close(); return idb; };
  for(const [name,key,val] of [['a save from a newer version','meta','{"version":999,"savedAt":5}'],['a damaged save','core','{"dexOrder":["mon:77"],"researchOrder":[],"funds":4321}'],['a save the game trips over','core','{"dexOrder":[],"researchOrder":[],"funds":4321,"aides":7}']])
    await check('v0.57 '+name+' is never replaced by a new game',async()=>{
      const idb=await saved(); await idbRun(idb,'readwrite',st=>st.put(val,key)); const w=await openGame(idb,{mayFail:true}); await sleep(200);
      const r=[!!w._booted,!!w.document.getElementById('boot-failure'),(await idbRun(idb,'readonly',st=>st.get(key)))===val]; w.close(); return same(r,[false,true,true]);
    });
  await check('v0.57 a corrected ability name is updated on a Pokemon already held',async()=>{ const idb=new IDBFactory(); let w=await openGame(idb); await w.eval("(()=>{ const p=makePokemon('Grimer',20,'M',null,88,'Alolan'); p.ability='Power Of Alchemy'; p.abilitySlot='hidden'; state.dex.push(p); return saveGame(); })()"); w.close(); w=await openGame(idb); const r=w.eval("state.dex.find(p=>p.pokedexId===88).ability"); w.close(); return same(r,'Power of Alchemy'); });
  await check('v0.57 a Home Screen app\'s first launch asks to bring the save over, and keeps asking',async()=>{
    const idb=new IDBFactory(), store={}, before=w=>{ Object.defineProperty(w.navigator,'standalone',{value:true}); Object.entries(store).forEach(([k,v])=>w.localStorage.setItem(k,v)); };
    let w=await openGame(idb,{before}); const has=id=>!!w.document.getElementById(id), r=[has('transfer-modal'),has('preamble-modal')]; await w.eval('saveGame()'); store.pokeprof_transfer_pending=w.localStorage.getItem('pokeprof_transfer_pending'); w.close();
    w=await openGame(idb,{before}); r.push(has('transfer-modal')); w.eval('transferStartNew()'); r.push(has('transfer-modal'),has('preamble-modal'),w.localStorage.getItem('pokeprof_transfer_pending')); w.close(); return same(r,[true,false,true,false,true,null]);
  });
  await check('v0.57.1 colors travel with the save, and a save without colors changes nothing',async()=>{
    const theme='pokeprof_theme', green={main:{h:145,s:55},accent:{h:50,s:90}}, bg=w=>w.document.documentElement.style.getPropertyValue('--main-bg'), ls=(w,v)=>v===undefined?JSON.parse(w.localStorage.getItem(theme)||'null'):w.localStorage.setItem(theme,JSON.stringify(v));
    let w=await openGame(new IDBFactory()); const none=w.eval('buildSaveObject().state.theme'); w.eval("setTheme({h:145,s:55},{h:50,s:90})"); const str=w.eval('JSON.stringify(buildSaveObject())'), want=bg(w); w.close();
    const bring=async(text,own)=>{ const idb=new IDBFactory(), kv={}; let v=await openGame(idb,{before:x=>own&&ls(x,own)}); await v.eval('replaceLocalSave('+JSON.stringify(text)+',true)'); kv.t=ls(v); await sleep(50); v.close(); v=await openGame(idb,{before:x=>kv.t&&ls(x,kv.t)}); const r=[ls(v),bg(v)===want]; v.close(); return r; };
    const plain=JSON.parse(str); delete plain.state.theme; const bad=JSON.parse(str); bad.state.theme={main:{h:'x',s:1},accent:null}; const red={main:{h:355,s:70},accent:{h:0,s:0,special:'white'}};
    const idb=new IDBFactory(); let v=await openGame(idb); v.eval("setTheme({h:145,s:55},{h:50,s:90})"); await v.eval('saveGame()'); v.close(); v=await openGame(idb); const lost=[ls(v),bg(v)===want]; v.close();
    return same([none,await bring(str,null),await bring(str,red),await bring(JSON.stringify(plain),red),await bring(JSON.stringify(bad),red),lost],[null,[green,true],[green,true],[red,false],[red,false],[green,true]]);
  });
  const asApp=(wd,ht,edges)=>({before:w=>{ if(wd){ Object.defineProperty(w.navigator,'standalone',{value:true}); Object.defineProperty(w.screen,'width',{value:wd}); Object.defineProperty(w.screen,'height',{value:ht}); } if(edges) w.localStorage.setItem('pokeprof_edges',edges); }});
  const edgeVars=w=>['--edge-top','--edge-bottom'].map(v=>w.document.documentElement.style.getPropertyValue(v));
  const barShown=w=>w.getComputedStyle(w.document.getElementById('ios-top-bar')).display;
  await check('v0.57.1 the solid top bar and bottom space are only for the iPhone Home Screen app',async()=>{
    const look=async(...a)=>{ const w=await openGame(new IDBFactory(),asApp(...a)); const r=[barShown(w),...edgeVars(w),!!w.document.querySelector('meta[name="apple-mobile-web-app-status-bar-style"]')]; w.close(); return r; };
    return same([await look(),await look(393,852),await look(375,667),await look(393,852,'{"top":-9,"bottom":999,"bar":0}'),await look(393,852,'junk')],[['none','','',false],['block','0px','14px',false],['block','0px','0px',false],['block','0px','60px',false],['block','0px','14px',false]]);
  });
  await check('v0.58 an older save sees what was added next to places it has been, and nothing else',async()=>{
    const idb=new IDBFactory(); let w=await openGame(idb); await w.eval(`(async()=>{ state.discoveredLocations=new Set(['ecruteakCity','bellTower','olivineCity','sSAqua','route1']); state.visitedLocations=new Set(['bellTower','sSAqua']); state.aides[0].currentLocation='olivineCity'; const b=buildSaveObject; buildSaveObject=function(){ const o=b.apply(this,arguments); o.version=42; return o; }; await saveGame(); })()`); w.close();
    w=await openGame(idb); const d=JSON.parse(w.eval("JSON.stringify(['bellTower4F','bellTowerTop','sSTidal','lilycoveCity','slateportCity'].map(x=>state.discoveredLocations.has(x)))")), v=w.eval('buildSaveObject().version'); w.close(); return same([d,v],[[true,false,true,true,false],45]);
  });
  const oldSave=async(ver,setup)=>{ const idb=new IDBFactory(), w=await openGame(idb); await w.eval(`(async()=>{ ${setup}; const b=buildSaveObject; buildSaveObject=function(){ const o=b.apply(this,arguments); o.version=${ver}; return o; }; await saveGame(); })()`); w.close(); return idb; };
  await check('v0.59 a save that crossed the old shortcuts can still reach all of it, and isn\'t shown anything else',async()=>{
    const ends="['mtMoonB1F','route4','icePath','blackthornCity','route44','victoryRoad3F','indigoPlateau','hoennVictoryRoadB2F','hoennPokemonLeague','graniteCave1F','graniteCaveStevensRoom','pokemonMansion','pokemonMansionB1F','meteorFalls1F','meteorFallsStevensCave','shoalCave','shoalCaveLower','ceruleanCave2F','ceruleanCaveB1F','mtSilver1F','mtSilver1FTop','unionCave1FS','unionCaveB2F']";
    const idb=await oldSave(43,`state.discoveredLocations=new Set(${ends}); state.visitedLocations=new Set(${ends})`), w=await openGame(idb);
    const r=JSON.parse(w.eval("(()=>{ const all={}; CONNECTIONS_DATA.forEach(c=>gateItems(c.requiresItem).forEach(i=>all[i]=1)); const ok=(x,y)=>buildTravelPath(x,y,all).length>0; return JSON.stringify([[['mtMoonB1F','route4'],['icePath','blackthornCity'],['victoryRoad3F','indigoPlateau'],['hoennVictoryRoadB2F','hoennPokemonLeague'],['graniteCave1F','graniteCaveStevensRoom'],['pokemonMansion','pokemonMansionB1F'],['meteorFalls1F','meteorFallsStevensCave'],['shoalCave','shoalCaveLower'],['ceruleanCave2F','ceruleanCaveB1F'],['mtSilver1F','mtSilver1FTop'],['unionCaveB2F','unionCave']].filter(([x,y])=>!ok(x,y)),state.discoveredLocations.has('newBarkTown'),buildSaveObject().version]); })()")); w.close(); return same(r,[[],false,45]);
  });
  await check('v0.60 an older save: holders become aide ids, from the parties themselves',async()=>{
    const idb=await oldSave(44,"const b2=makeAide('faraday','M. Faraday','F','route1'); state.aides.push(b2); const p=makePokemon('Mew',50,'—','M. Faraday',151,null), lost=makePokemon('Mew',50,'—','Nobody',151,null); state.dex.push(p,lost); b2.party=[p]; state.dex[0].holder='Carl Oak'; state.aides.forEach(x=>delete x.gymTrainers)"), w=await openGame(idb);
    const r=JSON.parse(w.eval("JSON.stringify([state.dex.map(p=>p.holder||null),state.aides.map(x=>x.gymTrainers),buildSaveObject().version])")); w.close(); return same(r,[['carl-oak','faraday',null],[{},{}],45]);
  });
  await check('v0.60 beaten gym trainers survive a reload, for both aides',async()=>{ const idb=new IDBFactory(); let w=await openGame(idb); await w.eval("(async()=>{ state.aides.push(makeAide('faraday','M. Faraday','F','route1')); state.aides[0].gymTrainers={erika:2}; state.aides[1].gymTrainers={brock:1}; await saveGame(); })()"); w.close(); w=await openGame(idb); const r=JSON.parse(w.eval("JSON.stringify(state.aides.map(x=>x.gymTrainers))")); w.close(); return same(r,[{erika:2},{brock:1}]); });
  await check('v0.60 without internet: the site comes first, a kept version is whole, Google is never touched',async()=>{
    const code=require('fs').readFileSync(path.join(root,'sw.js'),'utf8'), B='https://x.io/pokeprof/', store=new Map(), on={}, bad=new Set(); let online=true, ver='1';
    const res=(body,ok=true)=>({ok,body,clone(){ return res(body,ok); },text:async()=>body}), url=u=>String(u&&u.url||u);
    const cacheOf=n=>{ if(!store.has(n)) store.set(n,new Map()); const m=store.get(n); return {match:async u=>m.get(url(u))||undefined,put:async(u,r)=>{ m.set(url(u),r); },addAll:async us=>{ const rs=[]; for(const u of us){ const r=await net(u); if(!r.ok) throw new Error('bad '+u); rs.push([u,r]); } rs.forEach(([u,r])=>m.set(u,r)); }}; };
    const net=async u=>{ if(!online) throw new Error('offline'); return bad.has(url(u))?res('broken',false):res(url(u)===B+'pokeprof.html'?"const GAME_VERSION = '"+ver+"'":'v'+ver+' '+url(u)); };
    const self={registration:{scope:B},location:{origin:'https://x.io'},addEventListener:(k,f)=>{ on[k]=f; },skipWaiting(){},clients:{claim(){}}}, caches={open:async n=>cacheOf(n),keys:async()=>[...store.keys()],delete:async n=>store.delete(n)};
    new Function('self','caches','fetch','URL','setTimeout',code)(self,caches,net,URL,()=>0);
    const keep=async v=>{ let p; on.message({data:{keep:v,files:['pokedex.js?v='+v]},waitUntil:x=>{ p=x; }}); await p; }, ask=async u=>{ let p=null; on.fetch({request:{method:'GET',url:u},respondWith:x=>{ p=x; }}); if(!p) return 'untouched'; try{ return (await p).body; }catch(e){ return 'failed'; } };
    const out=[], page=B+'pokeprof.html'; await keep('1'); online=false; out.push(await ask(page+'?a=1'),await ask(B+'pokedex.js?v=1')); online=true; ver='2'; out.push(await ask(page)); bad.add(B+'pokedex.js?v=2'); await keep('2'); online=false; out.push(await ask(page)); online=true; bad.clear(); await keep('2'); online=false; out.push(await ask(page),await ask(B+'pokedex.js?v=2'),[...store.keys()].filter(k=>/game/.test(k)).length,await ask('https://www.gstatic.com/firebasejs/x.js'),await ask('https://x.io/__/auth/handler'));
    online=true; await ask('https://x.io/pokeprof-assets/a.png'); online=false; out.push(await ask('https://x.io/pokeprof-assets/a.png'),await ask('https://x.io/pokeprof-assets/b.png')); const g=v=>"const GAME_VERSION = '"+v+"'";
    return same(out,[g(1),'v1 '+B+'pokedex.js?v=1',g(2),g(1),g(2),'v2 '+B+'pokedex.js?v=2',1,'untouched','untouched','v2 https://x.io/pokeprof-assets/a.png','failed']);
  });
  await check('v0.59 Union Cave - 1FS\'s records move into Union Cave 1F, once',async()=>{
    const idb=await oldSave(43,"state.aides[0].currentLocation=state.aides[0].missionDestination='unionCave1FS'; state.visitedLocations.add('unionCave1FS'); state.locationEncounterLog={unionCave:{'41|':{seen:5,caught:2}},unionCave1FS:{'41|':{seen:3,caught:1},'74|':{seen:1,caught:0}}}; state.locationMethodPrefs={unionCave1FS:{methods:['surf'],weights:{surf:1},knownMethods:['cave','surf']}}"), out=[];
    for(let i=0;i<2;i++){ const w=await openGame(idb); out.push(JSON.parse(w.eval("JSON.stringify([state.locationEncounterLog,Object.keys(state.locationMethodPrefs),state.visitedLocations.has('unionCave'),state.aides[0].currentLocation])"))); await w.eval('saveGame()'); w.close(); }
    const want=[{unionCave:{'41|':{seen:8,caught:3},'74|':{seen:1,caught:0}}},['unionCave'],true,'unionCave1FS']; return same(out,[want,want]);
  });
  await check('v0.59 places next to visited ones appear on every load, whatever the save version',async()=>{
    const idb=await oldSave(44,"state.visitedLocations=new Set(['lilycoveCity','mtMoonB2F','route5']); state.discoveredLocations=new Set(['lilycoveCity','mtMoonB2F','route5']); state.aides[0].currentLocation='lilycoveCity'"), w=await openGame(idb); const r=JSON.parse(w.eval("JSON.stringify(['sSTidal','route121','route4','mtMoonB1FE','route6','route122'].map(x=>state.discoveredLocations.has(x)))")); w.close(); return same(r,[true,true,true,true,true,false]);
  });
  await check('v0.59 a catch-up is saved at once, so reloading right after opening keeps it',async()=>{
    const idb=new IDBFactory(); let w=await openGame(idb); await w.eval("(async()=>{ const p=makePokemon('Mewtwo',90,'—',state.aides[0].id,150,null); state.dex.push(p); state.aides[0].party=[p]; state.aides[0].currentLocation=state.aides[0].missionDestination='route1'; state.totalSightings=0; const b=buildSaveObject; buildSaveObject=function(){ const o=b.apply(this,arguments); o.savedAt=Date.now()-6*3600e3; if(o.state) o.state.lastSaved=o.savedAt; return o; }; await saveGame(); })()"); w.close();
    w=await openGame(idb); for(let i=0;i<60&&w.eval('!!_offlineJob');i++) await sleep(50); await sleep(150); const n=w.eval('state.totalSightings'); w.close(); w=await openGame(idb); for(let i=0;i<20;i++) await sleep(20); const m=w.eval('state.totalSightings'); w.close(); return n>300&&m>=n&&m<n+20||'first open '+n+', after the reload '+m;
  });
  await check('v0.59 the catch-up limit is 10 seconds of working time, not of waiting',async()=>{
    const w=await openGame(new IDBFactory()); const r=JSON.parse(await w.eval(`new Promise(res=>{ let t=0; const step=stepOfflineCatchUp; offlineNow=()=>t; let calls=0; stepOfflineCatchUp=(job,until)=>{ calls++; t=until; return false; }; const st=setTimeout; window.setTimeout=(f,ms)=>st(()=>{ t+=1000; f(); },0); runOfflineCatchUp(999999,()=>{ window.setTimeout=st; stepOfflineCatchUp=step; res(JSON.stringify([OFFLINE_TIME_BUDGET_MS,calls*OFFLINE_SLICE_MS])); }); })`)); w.close(); return same(r,[10000,10000]);
  });
  await check('v0.58 choosing Hoenn starts a new game there',async()=>{ const w=await openGame(new IDBFactory()); w.eval("showStartRegionModal()"); const n=w.document.querySelectorAll('#start-region-modal button').length; w.eval("startNewGameIn('Hoenn')"); const r=JSON.parse(w.eval("JSON.stringify([state.aides[0].currentLocation,state.dex[0].species||state.dex[0].name,[...state.discoveredLocations]])")); w.close(); return same([n,r],[3,['littlerootTown','Zigzagoon',['littlerootTown','route101']]]); });
  await check('v0.57.2 spacing: top, bottom and the blur bar change separately, stay on this device, and reset',async()=>{
    let w=await openGame(new IDBFactory(),asApp(393,852)); const out=[], see=()=>out.push([...edgeVars(w),barShown(w),w.document.getElementById('edge-top-value').textContent,w.document.getElementById('edge-bottom-less').disabled]);
    w.eval('showInfoMenu();renderDisplaySettings()'); see(); w.document.getElementById('edge-top-more').click(); see(); for(let i=0;i<5;i++) w.document.getElementById('edge-bottom-less').click(); see(); w.document.getElementById('edge-bar-btn').click(); see();
    const kept=w.localStorage.getItem('pokeprof_edges'), inSave=/edge/i.test(w.eval('JSON.stringify(buildSaveObject())')); w.close();
    w=await openGame(new IDBFactory(),asApp(393,852,kept)); w.eval('showInfoMenu();renderDisplaySettings()'); see(); w.eval('resetEdges()'); see(); const gone=w.localStorage.getItem('pokeprof_edges'); w.close();
    w=await openGame(new IDBFactory()); w.eval('showInfoMenu();renderDisplaySettings()'); const browser=[!!w.document.getElementById('edge-top-value'),/Colors save with your game/.test(w.document.getElementById('info-modal').textContent)]; w.close();
    const start=['0px','14px','block','0',false], off=['2px','10px','none','2',true];
    return same([out,inSave,gone,browser],[[start,['2px','14px','block','2',false],['2px','10px','block','2',true],off,off,start],false,null,[false,true]]);
  });
  await check('v0.58 What\'s New has both buttons above the list',async()=>{ const w=await openGame(new IDBFactory()); w.eval('showWhatsNew()'); const m=w.document.getElementById('whats-new-modal'), ul=m.querySelector('ul'), b=[m.querySelector('button.primary'),m.querySelector('a')].map(x=>!!x&&!!(x.compareDocumentPosition(ul)&4)); m.querySelector('button.primary').click(); const gone=!w.document.getElementById('whats-new-modal'); w.close(); return same([...b,gone],[true,true,true]); });
  await check('v0.57 the Discord link is in the Info menu and What\'s New',async()=>{ const w=await openGame(new IDBFactory()), url='https://discord.gg/xhjmHmxDZd'; w.eval('showInfoMenu(); showWhatsNew()'); const r=['info-modal','whats-new-modal'].map(id=>w.document.querySelectorAll('#'+id+' a[href="'+url+'"]').length); w.close(); return same(r,[1,1]); });
  await check('v0.57 a browser\'s first launch doesn\'t ask, and What\'s New waits for an update',async()=>{ const idb=new IDBFactory(); let w=await openGame(idb,{before:w=>w.localStorage.clear()}); const has=id=>!!w.document.getElementById(id), r=[has('transfer-modal'),has('preamble-modal'),has('whats-new-modal')]; await w.eval('saveGame()'); w.close(); w=await openGame(idb,{before:w=>w.localStorage.setItem('pokeprof_seen_version','0.56.8')}); r.push(has('whats-new-modal')); w.close(); w=await openGame(idb,{before:w=>w.localStorage.setItem('pokeprof_seen_version',w0)}); r.push(has('whats-new-modal')); w.close(); return same(r,[false,true,false,true,false]); });
  await check('v0.57 signing in on a new game never uploads over the account\'s cloud save unasked',async()=>{
    const w=await openGame(new IDBFactory(),{before:w=>w.localStorage.clear()});
    const r=await w.eval(`(async()=>{ let uploads=0; const u={uid:'jack',email:'j@x'}; const cloud={savedAt:1000,storedBytes:5,chunkCount:1};
      _fb={auth:{currentUser:u},db:{},authM:{},fsM:{doc:()=>0,getDoc:async()=>({exists:()=>true,data:()=>cloud}),writeBatch:()=>({set(){},commit:async()=>{uploads++;}}),Bytes:{fromUint8Array:x=>x},serverTimestamp:()=>0}};
      loadFirebase=async()=>_fb; gzipString=async()=>null; if(typeof TextEncoder==='undefined') window.TextEncoder=class{encode(x){return new Uint8Array(x.length);}};
      cloudUser=u; _bootLocalSavedAt=Date.now(); const has=()=>!!document.getElementById('cloud-newer-modal'), out=[];
      await cloudCheckNewer(); out.push(has()); cloudAutoCheck(); await cloudUpload(true); await cloudSaveManual(); out.push(uploads);
      document.getElementById('cloud-newer-keep').click(); out.push(has()); await cloudUpload(true); out.push(uploads);
      await cloudCheckNewer(); out.push(has()); return JSON.stringify(out); })()`); w.close(); return same(JSON.parse(r),[true,0,false,1,false]);
  });
  await check('v0.57 pop-ups are announced as dialogs with named close buttons',async()=>{ const w=await openGame(new IDBFactory()); w.eval('showInfoMenu()'); await sleep(20); const m=w.document.getElementById('info-modal'), bad=[...m.querySelectorAll('button')].filter(b=>b.textContent.trim().length<2&&!b.getAttribute('aria-label')).length, r=[m.getAttribute('role'),bad]; w.close(); return same(r,['dialog',0]); });
}
let w0='';

(async()=>{
  let results=[];
  try{
    const idb=new IDBFactory(); let w=await openGame(idb);
    w0=w.eval('GAME_VERSION'); console.log('PokeProf v'+w0);
    results=JSON.parse(w.eval('('+pageTests+')()'));
    const before=w.eval('('+saveSnapshot+')()'); await w.eval('saveGame()'); w.close();
    w=await openGame(idb); const after=w.eval('('+saveSnapshot+')()'); w.close();
    results.push([before===after,'v0.39.4 a two-aide save survives a reload',before===after?'':'before '+before.slice(0,400)+' after '+after.slice(0,400)]);
    await startupTests(results);
  }catch(e){ results.push([false,'suite finished',e.message]); }
  const errs=[...new Set(pageErrors)];
  results.push([!errs.length,'no page errors',errs.slice(0,3).join(' | ')]);
  results.forEach(([ok,name,why])=>console.log((ok?'PASS  ':'FAIL  ')+name+(why?' - '+why:'')));
  const failed=results.filter(r=>!r[0]).length;
  console.log(failed?`\n${failed} of ${results.length} FAILED`:`\nALL ${results.length} PASSED`);
  process.exit(failed?1:0);
})();
