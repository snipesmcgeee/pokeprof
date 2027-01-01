// PokeProf region check (v0.58) — is a region finished? See DESIGN.md "New Region Playbook".
//
//   NODE_PATH=/tmp/pokeprof-verify/node_modules node tools/region_check.cjs [repo folder] REGION [--fast]
//   e.g. node tools/region_check.cjs . Hoenn          (about a minute; --fast skips the simulated trips and fights)
//
// PASS = done. FAIL = missing or wrong: fix it. LOOK = a person should decide; say it to Jack before he finds it.
// Runs the real pokeprof.html and never changes a file. On top of the verify check and tests/regression.cjs, not instead.
const path=require('path'),fs=require('fs'),cp=require('child_process'),{JSDOM,VirtualConsole}=require('jsdom'),{IDBFactory}=require('fake-indexeddb');
const args=process.argv.slice(2).filter(a=>!a.startsWith('--')), root=path.resolve(args.length>1?args[0]:'.'), REGION=args[args.length-1], FAST=process.argv.includes('--fast');
if(!REGION||REGION==='.'){ console.log('Which region? node tools/region_check.cjs . Hoenn'); process.exit(1); }

function inPage(REGION,FAST){
  render=function(){}; saveGame=function(){}; requestSave=function(){}; updateAllAideLocations=function(){}; window.confirm=()=>true;
  const out=[], add=(k,name,bad,note)=>{ const l=Array.isArray(bad)?bad:bad===true?[]:[bad]; out.push([l.length?k:'PASS',name,l.length?(note?note+': ':'')+l.slice(0,12).join(', ')+(l.length>12?' … and '+(l.length-12)+' more':''):'']); };
  const fail=(n,b,t)=>add('FAIL',n,b,t), look=(n,b,t)=>add('LOOK',n,b,t);
  const L=LOCATIONS.filter(l=>l.region===REGION), ids=new Set(L.map(l=>l.locationId)), nm=id=>(getLocation(id)||{}).name||id;
  if(!L.length) return JSON.stringify([['FAIL','the region has places','none called '+REGION]]);
  const gates=c=>[].concat(c.requiresItem||[]).filter(Boolean), C=CONNECTIONS_DATA, mine=C.filter(c=>ids.has(c.fromLocationId)||ids.has(c.toLocationId));
  const reach=(from,bag)=>{ const s=new Set([from]),q=[from]; while(q.length){ const f=q.shift(); C.forEach(c=>{ if(c.fromLocationId===f&&!s.has(c.toLocationId)&&gates(c).every(g=>bag==='all'||bag[g]>0)){ s.add(c.toLocationId); q.push(c.toLocationId); } }); } return s; };
  const wildAt={}; ENCOUNTERS.forEach(e=>(wildAt[e.locationId]=wildAt[e.locationId]||[]).push(e));

  // ── places, links, map ──
  const all=reach('palletTown','all');
  fail('every place can be reached',L.filter(l=>!all.has(l.locationId)).map(l=>l.name));
  look('one-way links: only real ledges and holes',mine.filter(c=>!C.some(d=>d.fromLocationId===c.toLocationId&&d.toLocationId===c.fromLocationId)).map(c=>nm(c.fromLocationId)+' > '+nm(c.toLocationId)));
  // v0.59 — DESIGN.md "Dungeon paths": hidden halves, waypoint-only places, and nobody cut off
  const H=L.filter(l=>l.partOf), P=L.filter(l=>!l.partOf); const nb=id=>C.filter(c=>c.fromLocationId===id).map(c=>c.toLocationId);
  fail('every hidden half belongs to a real floor with its name, and has no dot, wild Pokemon, shop or heal',H.filter(l=>{ const f=getLocation(l.partOf); return !f||f.partOf||f.region!==REGION||f.name!==l.name||l.mapCol!==null||wildAt[l.locationId]||l.shopTier||l.heals; }).map(l=>l.locationId));
  fail('every hidden half leads somewhere: two or more links',H.filter(l=>nb(l.locationId).length<2).map(l=>l.locationId));
  fail('waypoint-only places have nothing to do in them',L.filter(l=>l.waypointOnly&&(wildAt[l.locationId]||l.shopTier||l.heals||getGymTrainerIdsAtLocation(l.locationId).length||isDaycareLocation(l.locationId))).map(l=>l.name));
  fail('you can get back from every place',(()=>{ const back=new Set(['palletTown']),q=['palletTown']; while(q.length){ const t=q.shift(); C.forEach(c=>{ if(c.toLocationId===t&&!back.has(c.fromLocationId)){ back.add(c.fromLocationId); q.push(c.fromLocationId); } }); } return L.filter(l=>!back.has(l.locationId)).map(l=>l.name); })());
  fail('every place gets discovered by going next to it',(()=>{ const keep=state.discoveredLocations; try{ state.discoveredLocations=new Set(['palletTown']); const seen=new Set(),q=['palletTown']; while(q.length){ const u=q.shift(); if(seen.has(u)) continue; seen.add(u); discoverAround(u,()=>{}); state.discoveredLocations.forEach(x=>{ if(!seen.has(x)) q.push(x); }); } return L.filter(l=>!state.discoveredLocations.has(l.locationId)).map(l=>l.name); }finally{ state.discoveredLocations=keep; } })());
  const names={}; LOCATIONS.filter(l=>!l.partOf).forEach(l=>(names[l.name]=names[l.name]||[]).push(l)); const plain=s=>s.replace(/ \([^)]*\)/,'');
  fail('no two places share a name',P.filter(l=>names[l.name].length>1).map(l=>l.name));
  look('names used in another region say which region they are',P.filter(l=>l.name===plain(l.name)&&LOCATIONS.some(o=>o.region!==REGION&&plain(o.name).replace(/ - .*/,'')===l.name.replace(/ - .*/,''))).map(l=>l.name));
  fail('travel times are whole numbers, 1 or more',L.filter(l=>!(Number.isInteger(l.travelTime)&&l.travelTime>=1)).map(l=>l.name));
  look('no place takes far longer than any other region\'s slowest',L.filter(l=>l.travelTime>Math.max(...LOCATIONS.filter(o=>o.region!==REGION).map(o=>o.travelTime))).map(l=>l.name+' '+l.travelTime));
  const dot=id=>{ const g=getMapDotId(id); const l=g&&getLocation(g); return l&&l.mapCol!=null?[l.mapCol,l.mapRow]:null; };
  fail('every place has a dot, or belongs to a dungeon that has one',L.filter(l=>!dot(l.locationId)&&!MAP_ART.tunnels.some(t=>l.name.startsWith(t.name))).map(l=>l.name));
  look('dots sit on whole or half squares',L.filter(l=>l.mapCol!=null&&((l.mapCol*2)%1||(l.mapRow*2)%1)).map(l=>l.name));
  look('links run straight or at 45 degrees',[...new Set(mine.filter(c=>!c.travelTime).map(c=>{ const a=dot(c.fromLocationId),b=dot(c.toLocationId); if(!a||!b) return ''; const x=Math.abs(a[0]-b[0]),y=Math.abs(a[1]-b[1]); return x&&y&&Math.abs(x-y)>.01?[nm(c.fromLocationId),nm(c.toLocationId)].sort().join(' - '):''; }))].filter(Boolean));
  // labels: about 0.1 squares a letter at the zoom where names show; two on one row overlap when closer than their half-widths
  const lab=L.filter(l=>l.mapCol!=null).map(l=>({l,t:(MAP_ART.groups[l.locationId]||{}).label||l.mapLabel||l.name})); const over=[];
  lab.forEach((a,i)=>lab.slice(i+1).forEach(b=>{ if(Math.abs(a.l.mapRow-b.l.mapRow)<.3&&Math.abs(a.l.mapCol-b.l.mapCol)<(a.t.length+b.t.length)*.05) over.push(a.t+' / '+b.t); }));
  look('map labels have room (a short mapLabel fixes it)',over);
  const B=MAP_ART.bounds; fail('the map picture covers the region',L.filter(l=>l.mapCol!=null&&!(l.mapCol>B[0]&&l.mapCol<B[0]+B[2]&&l.mapRow>B[1]&&l.mapRow<B[1]+B[3])).map(l=>l.name));
  const art=k=>k in MAP_ART.edges, land=mine.filter(c=>!c.travelTime&&ids.has(c.fromLocationId)&&ids.has(c.toLocationId)&&wildAt[c.fromLocationId]&&!wildAt[c.fromLocationId].every(e=>e.encounterMethod!=='grass')).map(c=>[getMapDotId(c.fromLocationId),getMapDotId(c.toLocationId)].sort());
  look('the map picture has roads for the region (rerun map_build.py)',land.length&&!land.some(p=>p[0]!==p[1]&&art(p.join('|')))?['no road drawn at all']:[]);

  // ── towns, shops, items ──
  look('every town and city heals and has a shop',L.filter(l=>/(Town|City)$/.test(plain(l.name))&&!(l.heals&&l.shopTier)).map(l=>l.name));
  look('at least one full shop',L.some(l=>l.shopTier==='full')?[]:['none']);
  const gi=[...new Set(mine.flatMap(gates))]; fail('every gate is an item you can buy',gi.filter(g=>!getItem(g)||!getItem(g).shopPrice));
  const ownGi=gi.filter(g=>!C.some(c=>!mine.includes(c)&&gates(c).includes(g))); look('new gate items (name and price need Jack\'s OK)',ownGi.map(g=>(getItem(g)||{}).name+' $'+(getItem(g)||{}).shopPrice));

  // ── wild Pokemon ──
  look('a place with no wild Pokemon, no healing and no note needs a reason',P.filter(l=>!l.waypointOnly&&!wildAt[l.locationId]&&!l.heals&&!l.note).map(l=>l.name));
  const NAMES=new Set(Object.keys(ENC_METHOD_NAMES).map(k=>k.replace(/^fish-.*/,'fish'))); fail('every encounter method has a name in the game',[...new Set(L.flatMap(l=>(wildAt[l.locationId]||[]).map(e=>e.encounterMethod)))].filter(m=>!NAMES.has(m)));
  const sp=new Set(L.flatMap(l=>(wildAt[l.locationId]||[]).map(e=>e.dexId))), sold=new Set(ITEMS_DATA.map(i=>i.name)), need=new Set();
  [...sp].forEach(d=>getFormEvolutionEdges(d,null).forEach(e=>{ if(e.evolveItem&&/item|stone|trade/.test(e.evolveMethod||'')&&!sold.has(e.evolveItem)) need.add(e.evolveItem); })); fail('every evolution item its Pokemon need is sold',[...need]);
  const fac=L.filter(l=>/Tower|Frontier|Resort|Hill|Dome|Park|Contest|Factory|Hall|Arena|Subway|Zone/.test(l.name)&&!wildAt[l.locationId]&&!l.note&&!isDaycareLocation(l.locationId)&&!getGymTrainerIdsAtLocation(l.locationId).length); look('facilities that do nothing yet have a "Coming later" note',fac.map(l=>l.name));

  // ── Day Care, start, texts ──
  const dc=L.filter(l=>/Daycare|Day Care|Nursery/.test(l.name)); fail('the region has a Day Care',dc.length?[]:['none']); fail('its Day Cares are in the network',dc.filter(l=>!isDaycareLocation(l.locationId)).map(l=>l.name));
  const info=JSON.stringify(INFO_TOPICS), topic=t=>JSON.stringify((INFO_TOPICS.find(x=>x.title===t)||{sections:''}).sections);
  const gymIds=[...new Set(TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion&&ids.has(t.locationId)).map(t=>t.trainerId))], league=[...new Set(TRAINERS_DATA.filter(t=>t.isGauntlet&&ids.has(t.locationId)).map(t=>t.trainerId))], chal=[...new Set(TRAINERS_DATA.filter(t=>t.requiresChampion&&ids.has(t.locationId)).map(t=>t.trainerId))];
  if(gymIds.length) fail('Info > Objectives names the region (League and Every Badge)',(topic('Objectives').split(REGION).length-1)>=2?[]:['found '+(topic('Objectives').split(REGION).length-1)+' of 2']);
  dc.length&&fail('Info names its Day Care places',info.includes(REGION)&&dc.every(l=>info.includes(l.name)||info.includes(l.name.replace('Pokemon Daycare ','')))?[]:['not all']);
  const st=START_REGIONS[REGION]; look('a new game can start there',st?[]:['no: fine if Jack said so']);
  if(st){ fail('its start town and starter are real',[getLocation(st.locationId)&&ids.has(st.locationId)?'':'town',POKEDEX_DATA.some(p=>p.name===st.starter)?'':'starter'].filter(Boolean)); fail('Info names its start town',info.includes(nm(st.locationId))?[]:[nm(st.locationId)]); }

  // ── gyms, League, challenge ──
  fail('it has 8 gyms',gymIds.length===8?[]:['has '+gymIds.length]); look('it has its own League',league.length?[]:['no: fine if the games share one, like Johto and Indigo Plateau']); look('it has a boss after the League (like Red and Steven)',chal.length?[]:['no: fine if Jack said so']);
  const T=id=>TRAINERS_DATA.filter(t=>t.trainerId===id), badge=id=>(T(id).find(t=>t.badgeItemId)||{}).badgeItemId;
  const everyone=[...gymIds,...league,...chal]; if(everyone.length){
    fail('every badge and trophy is an item with a picture',everyone.map(badge).filter(b=>!b||!getItem(b)||!BADGE_SPRITE_MAP[b])); fail('every gym badge has its type',gymIds.map(badge).filter(b=>!(getItem(b)||{}).gymType));
    fail('every trainer has a portrait',[...new Set(everyone.flatMap(id=>T(id).map(t=>t.trainerName)))].filter(n=>!TRAINER_SPRITE_MAP[n]));
    fail('League and challenge prizes are trophies, not badges',[...league,...chal].map(badge).filter(b=>getAllGymBadgeIds().includes(b)||!isTrophyItem(b)));
    const lv=id=>JSON.stringify(T(id).filter(t=>t.tier!==9).map(t=>[t.tier,t.slotIndex,t.level]).sort((a,b)=>a[0]-b[0]||a[1]-b[1])); fail('gyms use the same levels as every other gym',gymIds.filter(id=>lv(id)!==lv('brock')));
    const obj=topic('Objectives'); chal.length&&fail('Info > Objectives names the challenge',chal.map(id=>T(id)[0].trainerName).filter(n=>!obj.includes(n)));
  }

  // ── a beginner's first trips, and how hard the gyms are ──
  if(!FAST&&st){
    state=buildNewGameState(st.locationId); init(st.starter); const a=state.aides[0]; const gymTowns=new Set(TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion).map(t=>t.locationId));
    const near=(wildAt&&[...reach(st.locationId,{})].flatMap(l=>wildAt[l]||[])).filter(e=>e.minLevel<=12&&['grass','cave'].includes(e.encounterMethod)); const pool=[...new Set(near.map(e=>e.dexId))].slice(0,12);
    const trip=(dest,bag)=>{ state=buildNewGameState(st.locationId); init(st.starter); state.gymBattleDefaultPreference=false; const b=state.aides[0]; b.party=[]; for(let i=0;i<6;i++){ const e=getPokemonEntry(pool[Math.floor(Math.random()*pool.length)],null); const p=makePokemon(e.name,15,'M',b.name); b.party.push(p); state.dex.push(p); } bag.forEach(i=>b.trainerBag[i]=1); state.professorBag={'poke-ball':30,potion:10,revive:1}; LOCATIONS.forEach(l=>state.discoveredLocations.add(l.locationId));
      missionModalAideIndex=0; state._missionDest=dest; state._wanderSelected=false; confirmMission(); let m=0; while(m<720&&b.currentLocation!==dest){ processOfflineTime(60); m++; } return b.currentLocation===dest?m:null; };
    const free=[...reach(st.locationId,{})].filter(l=>gymTowns.has(l)); out.push([free.length?'PASS':'LOOK','a gym can be reached from the start with nothing bought',free.length?'('+free.map(nm).join(', ')+')':'none: the first $100 matters. Closed areas are fine (Jack); just say so']);
    const buy=ITEMS_DATA.filter(i=>i.bagType==='Trainer'&&i.shopPrice&&C.some(c=>gates(c).includes(i.itemId))).map(i=>i.itemId); const rows=[], seen=new Set(free);
    [null,...buy].forEach(i=>{ const bag=i?{[i]:1}:{}; const towns=[...reach(st.locationId,bag)].filter(l=>gymTowns.has(l)&&ids.has(l)); const next=i?towns.filter(t=>!seen.has(t)):free.filter(t=>ids.has(t)); next.slice(0,2).forEach(t=>{ let ok=0; const ms=[]; for(let k=0;k<12;k++){ const m=trip(t,i?[i]:[]); if(m!==null){ ok++; ms.push(m); } } ms.sort((x,y)=>x-y); if(ok<10) rows.push((i?getItem(i).name:'nothing')+' > '+nm(t)+' '+ok+'/12 in 12 h'); }); });
    look('a Lv 15 team gets from the start town to its first gyms (nothing bought, then each single gate item)',rows,'slow or stuck. Surf adding water Pokemon is the same in every region; only tell Jack');
  }
  if(!FAST&&gymIds.length){
    const LV={1:14,2:23}, base=POKEDEX_DATA.filter(p=>!p.formName&&p.evolvesIntoId&&p.baseHP+p.baseAtk+p.baseDef+p.baseSpatk+p.baseSpdef+p.baseSpd<330).slice(0,60);
    const win=(id,t)=>{ let k=0; for(let i=0;i<150;i++){ const team=[]; for(let j=0;j<5;j++){ const e=base[Math.floor(Math.random()*base.length)]; const p=makePokemon(e.name,LV[t]-3,null,null); const m=getAvailableMoveSlots(e).sort((x,y)=>((y.type===e.type1||y.type===e.type2)?1:0)-((x.type===e.type1||x.type===e.type2)?1:0))[0]; p.equippedMoves=[m?{type:m.type,category:m.category,power:Math.min(m.powerCap,50)}:null,null,null,null]; team.push({...p}); } if(runTrainerBattle(team,buildEnemyTeam(id,t)).winner==='player') k++; } return k/1.5; };
    const others=[...new Set(TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion&&!ids.has(t.locationId)).map(t=>t.trainerId))]; const rows=[];
    [1,2].forEach(t=>{ const o=others.map(id=>win(id,t)), lo=Math.min(...o), hi=Math.max(...o); gymIds.forEach(id=>{ const w=win(id,t); if(w<lo-15||w>hi+15) rows.push(T(id)[0].trainerName+' tier '+t+': '+Math.round(w)+'% (others '+Math.round(lo)+'-'+Math.round(hi)+'%)'); }); });
    look('its gyms are as hard as the other regions\' (tiers 1 and 2, random starter teams)',rows);
  }
  return JSON.stringify(out);
}

(async()=>{
  const vc=new VirtualConsole(), dom=await JSDOM.fromFile(path.join(root,'pokeprof.html'),{url:'file://'+root+'/pokeprof.html',runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){ w.indexedDB=new IDBFactory(); w.alert=()=>{}; w.confirm=()=>true; w.scrollTo=()=>{}; }});
  const w=dom.window; while(!w._booted) await new Promise(r=>setTimeout(r,100)); await new Promise(r=>setTimeout(r,100)); w.eval('clearInterval(window._gameTickInterval);clearInterval(window._autoSaveInterval);');
  let R; try{ R=JSON.parse(w.eval('('+inPage+')('+JSON.stringify(REGION)+','+FAST+')')); }catch(e){ console.log(String(e&&e.stack||e).slice(0,900)); process.exit(1); }
  const read=f=>{ try{ return fs.readFileSync(path.join(root,f),'utf8'); }catch(e){ return ''; } }, D=read('DESIGN.md');
  R.push([read('README.md').includes(REGION)?'PASS':'FAIL','README.md lists the region','']);
  R.push([D.includes('## '+REGION+' Region')?'PASS':'FAIL','DESIGN.md has the region\'s section','']);
  let files=[]; try{ files=cp.execSync('git ls-files',{cwd:root,encoding:'utf8',stdio:['ignore','pipe','ignore']}).trim().split('\n'); }catch(e){ files=fs.readdirSync(root).filter(f=>/\.(js|html|md)$/.test(f)); }
  const mb=files.reduce((s,f)=>{ try{ return s+(/\.(png|ico)$/.test(f)?0:fs.statSync(path.join(root,f)).size); }catch(e){ return s; } },0)/4/1e6; R.push([mb<1.95?'PASS':'FAIL','the repo fits in the Claude Project (2.0 MB)','about '+mb.toFixed(2)+' MB']);
  console.log(REGION+', PokeProf v'+w.eval('GAME_VERSION')); const o={FAIL:0,LOOK:1,PASS:2}; R.sort((a,b)=>o[a[0]]-o[b[0]]).forEach(([k,n,t])=>console.log(k+'  '+n+(t?' - '+t:'')));
  const n=k=>R.filter(r=>r[0]===k).length; console.log(`\n${n('FAIL')} to fix, ${n('LOOK')} to look at, ${n('PASS')} done`); process.exit(n('FAIL')?1:0);
})();
