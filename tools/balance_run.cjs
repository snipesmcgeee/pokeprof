// PokeProf balance run (v0.58) — how long simulated players take to reach each badge, the League and Red.
// See DESIGN.md "Road to v1.0" -> Balance run. It runs the real pokeprof.html and never changes a file.
//
//   NODE_PATH=/tmp/pokeprof-verify/node_modules node tools/balance_run.cjs [repo folder] [Kanto|Johto|Hoenn] [players] [hours]
//   e.g. node tools/balance_run.cjs . Hoenn 16 500        (needs jsdom and fake-indexeddb, like tests/regression.cjs)
//
// Each player has one aide, is always away, checks in every hour of game time and goes straight for badges.
// It doesn't fill the Pokedex, never replaces a Lv 100 team, and isn't a person: compare two versions with
// each other, not with a real player. Same player number = same random numbers. DBG=1 prints a trace.
const path=require('path'),cp=require('child_process');
const root=path.resolve(process.argv[2]||'.'), START=process.argv[3]||'Kanto', maxH=+(process.argv[5]||500), seed=+(process.env.PLAYER||0);
if(!seed){ // no player number: run them all, one process each, and print the summary
  const R=[]; for(let k=1;k<=+(process.argv[4]||8);k++){ const o=cp.spawnSync(process.execPath,[__filename,root,START,'1',String(maxH)],{env:{...process.env,PLAYER:String(k)},encoding:'utf8',maxBuffer:1<<26}).stdout.trim(); if(process.env.DBG) console.log(o); try{ R.push(JSON.parse(o.split('\n')[0])); }catch(e){ console.log('player '+k+' failed: '+o.slice(0,400)); } }
  const med=a=>{ a=[...a].sort((x,y)=>x-y); const n=a.length>>1; return a.length%2?a[n]:(a[n-1]+a[n])/2; };
  console.log(START+' start, '+R.length+' players, up to '+maxH+' hours');
  for(const m of [1,2,3,4,5,6,7,8,'League','Red']){ const t=R.flatMap(x=>x.out.filter(o=>o[0]===m).map(o=>o[1])); console.log(String(typeof m==='number'?m+' badges':m).padEnd(10),t.length+'/'+R.length+' reached',t.length?'median '+med(t)+' h ('+Math.min(...t)+'-'+Math.max(...t)+')':''); }
  process.exit(0);
}
const {JSDOM,VirtualConsole}=require('jsdom'),{IDBFactory}=require('fake-indexeddb');
function page(maxH){
  render=function(){}; saveGame=function(){}; requestSave=function(){}; updateAllAideLocations=function(){}; window.confirm=()=>true;
  document.querySelectorAll('[id$="-modal"]').forEach(m=>m.remove()); state.gymBattleDefaultPreference=false; state.avoidCappedSpecies=false;
  if(REGION!=='Kanto'){ state=buildNewGameState(START_REGIONS[REGION].locationId); init(START_REGIONS[REGION].starter); state.gymBattleDefaultPreference=false; state.avoidCappedSpecies=false; }
  const a=state.aides[0], tr=[], out=[], avg=()=>a.party.reduce((s,p)=>s+p.level,0)/(a.party.length||1), cap=()=>getLevelCap(a.trainerBag), badges=()=>countRegularBadges(a.trainerBag);
  const GYMS=[...new Set(TRAINERS_DATA.filter(t=>!t.isGauntlet&&!t.requiresChampion).map(t=>t.locationId))], gymAt=l=>getGymTrainerIdsAtLocation(l)[0];
  const buy=(id,n)=>{ const it=getItem(id), loc=getLocation(a.currentLocation); if(!loc.shopTier) return false; if(it.shopTier==='full'&&loc.shopTier!=='full') return false; if(state.funds<it.shopPrice*n) return false; missionModalAideIndex=0; buyItem(id,n); return true; };
  const lvl=l=>{ const t=buildRouteTable(l,a.trainerBag).filter(r=>r.method==='grass'||r.method==='cave'); if(!t.length) return null; const w=t.reduce((s,r)=>s+r.weight,0); return t.reduce((s,r)=>s+(r.minLv+r.maxLv)/2*r.weight,0)/w; };
  const go=l=>{ if(l===a.currentLocation){ a.missionDestination=l; a.travelPath=[]; return true; } if(!state.discoveredLocations.has(l)) return false; missionModalAideIndex=0; state._missionDest=l; state._wanderSelected=false; confirmMission(); return a.travelPath.length>0; };
  const full=(f,t)=>buildTravelPath(f,t,a.trainerBag,true);           // ignores discovery
  const team=()=>{ const c=cap(); const s=p=>{ const e=getPokemonEntry(p.pokedexId,p.formName)||{}; return p.level*3+((e.bst||((e.hp||0)+(e.attack||0)+(e.defense||0)+(e.spAttack||0)+(e.spDefense||0)+(e.speed||0)))||300)/12; };
    const best=[...state.dex].filter(p=>p.level<=c&&!p.breeding).sort((x,y)=>s(y)-s(x)); const pick=[]; best.forEach(p=>{ if(pick.length<6&&pick.filter(q=>q.pokedexId===p.pokedexId).length<1) pick.push(p); }); best.forEach(p=>{ if(pick.length<6&&!pick.includes(p)) pick.push(p); });
    a.party.forEach(p=>p.holder=null); a.party=pick; pick.forEach(p=>{ p.holder=a.name; p.currentHP=p.maxHP; }); };
  const train=()=>{ // TMs: main move to its cap, then a second and third move
    let n=0; const reserve=badges()<2?60:200; while(state.funds>reserve+25&&n<400){ let done=true;
      for(const p of [...a.party].sort((x,y)=>y.level-x.level)){ const e=getPokemonEntry(p.pokedexId,p.formName); const m=p.equippedMoves; const slots=getAvailableMoveSlots(e); let act=null;
        const want=badges()>=6?4:badges()>=3?3:2;
        for(let i=0;i<want&&!act;i++){ if(!m[i]){ const have=new Set(m.filter(Boolean).map(x=>x.type)); const o=slots.filter(x=>!have.has(x.type)).sort((x,y)=>((y.type===e.type1||y.type===e.type2?1.5:1)*y.powerCap)-((x.type===e.type1||x.type===e.type2?1.5:1)*x.powerCap))[0]; if(o) act=['add',i,o]; } else { const c=getMoveCap(e,m[i].type,m[i].category); const lim=Math.min(c||m[i].power,champ?999:45+badges()*11); if(m[i].power<lim) act=['up',i]; } }
        if(!act) continue; if(!(state.professorBag.tm>0)&&!buy('tm',1)) return; done=false; n++;
        if(act[0]==='add'){ m[act[1]]={type:act[2].type,category:act[2].category,power:40}; } else m[act[1]].power+=5; state.professorBag.tm--; if(state.professorBag.tm<=0) delete state.professorBag.tm; if(n>=400) break; }
      if(done) break; } };
  const supply=(lean)=>{ const b=state.professorBag, q=id=>b[id]||0, ball=lean?'poke-ball':badges()>=5?'ultra-ball':badges()>=3?'great-ball':'poke-ball'; (lean?[['poke-ball',20],['potion',3]]:[['poke-ball',30],[ball,30],['potion',10],['revive',badges()<1?1:6]]).forEach(([id,w])=>{ for(let k=0;k<8&&q(id)<w;k++){ const n=Math.max(1,Math.min(w-q(id),Math.floor((state.funds-5)/getItem(id).shopPrice))); if(state.funds-5<getItem(id).shopPrice||!buy(id,n)) break; } }); };
  const ALL=Object.fromEntries(ITEMS_DATA.filter(i=>i.bagType==='Trainer').map(i=>[i.itemId,1])), LEAGUES=[...new Set(TRAINERS_DATA.filter(t=>t.isGauntlet).map(t=>t.locationId))];
  const moves=()=>a.party.reduce((s,p)=>s+p.equippedMoves.filter(m=>m&&m.power>=75).length,0)/6;
  const KEYS=['expShare','hm-flash','hm-cut','hm-surf','hm-strength','hm-rockSmash','silphScope','pokeFlute'];
  const need=t=>{  // items missing on the shortest way to t
    const all={}; ITEMS_DATA.forEach(i=>{ if(i.bagType==='Trainer') all[i.itemId]=1; }); const p=buildTravelPath(a.currentLocation,t,all,true); let f=a.currentLocation; const miss=new Set(); p.forEach(x=>{ const c=CONNECTIONS_DATA.find(c=>c.fromLocationId===f&&c.toLocationId===x); [].concat((c&&c.requiresItem)||[]).forEach(i=>{ if(!(a.trainerBag[i]>0)) miss.add(i); }); f=x; }); return [...miss]; };
  let h=0, stay=0, toShop=null, champ=false, tries=0, goalLv=null, lost=0, travelled=0;
  const T0=performance.now();
  while(h<maxH){
    // at a check-in the player can always call the aide back to the last place that heals
    const moving=a.travelPath.length>0&&a.travelPathIndex<a.travelPath.length;
    if(!moving&&champ&&a.currentLocation==='mtSilverSummit'&&moves()>=2.5&&avg()>=97){ const id=gymAt('mtSilverSummit'); let won=false; for(let k=0;k<6&&!won;k++){ a.party.forEach(p=>p.currentHP=p.maxHP); runGymEncounter(id,getForcedTier(id),0); won=a.trainerBag[getTrainerBadge(id)]>0; if(!won) lost++; if(a.currentLocation!=='mtSilverSummit') break; } if(won){ out.push(['Red',+h.toFixed(1),Math.round(state.funds)]); break; } if(state.funds>600){ const fs=[...state.discoveredLocations].filter(l=>getLocation(l).shopTier).map(l=>[l,buildTravelPath(a.currentLocation,l,a.trainerBag)]).filter(x=>x[1].length).sort((x,y)=>computeMissionDistanceX(a.currentLocation,x[1])-computeMissionDistanceX(a.currentLocation,y[1]))[0]; if(fs&&go(fs[0])){ toShop=fs[0]; step(); continue; } } }
    if(toShop&&!moving&&a.currentLocation===toShop){ toShop=null; team(); train(); }
    if(toShop){ step(); continue; }
    if(!moving&&!isHealLocation(a.currentLocation)){ stay++; const b0=badges(); if(stay>=(b0<1?1:4)||(b0<8&&avg()>=cap()-(b0<1?3:6))){ stay=0; recallMission(0); } }
    if(isHealLocation(a.currentLocation)&&!(a.travelPath.length>0&&a.travelPathIndex<a.travelPath.length)){
      team();
      const b=badges(), target=b<8?null:LEAGUES.map(l=>[l,l===a.currentLocation?0:computeMissionDistanceX(a.currentLocation,buildTravelPath(a.currentLocation,l,ALL,true))]).sort((x,y)=>x[1]-y[1])[0][0];
      let dest=target; if(!dest){ const left=GYMS.filter(g=>!hasGymBadge(gymAt(g))); dest=left.map(g=>[g,full(a.currentLocation,g)]).filter(x=>x[1].length||x[0]===a.currentLocation).map(([g,p])=>[g,p.length?computeMissionDistanceX(a.currentLocation,p):0]).sort((x,y)=>x[1]-y[1]).map(x=>x[0])[0]||left[0]; }
      if(champ) dest='mtSilverSummit';
      const ready=avg()>=Math.min(cap(),100)-(b<1?3:b<8?6:3)-0.01&&a.party.length>=(b<1?4:6);
      // key items: one at a time from the second badge on, walking to a full shop when the money is there
      const nk=b>=1?KEYS.slice(0,1+b*2).find(i=>!(a.trainerBag[i]>0)):null;
      if(nk&&state.funds>=getItem(nk).shopPrice+20){ if(getLocation(a.currentLocation).shopTier==='full'){ buy(nk,1); if(nk==='expShare') a.expShareActive=a.trainerBag.expShare>0; } else { const fs=[...state.discoveredLocations].filter(l=>getLocation(l).shopTier==='full').map(l=>[l,buildTravelPath(a.currentLocation,l,a.trainerBag)]).filter(x=>x[1].length).map(([l,p])=>[l,computeMissionDistanceX(a.currentLocation,p)]).sort((x,y)=>x[1]-y[1])[0]; if(fs&&go(fs[0])){ step(); continue; } } }
      const miss0=ready?need(dest):[]; const lean=!!nk||b>=8||miss0.length>0; if(!(miss0.length&&state.funds<100*miss0.length+20)) supply(lean);
      if((!nk||ready)&&!miss0.length) train();
      const miss=need(dest); if(miss.length&&ready){ if(getLocation(a.currentLocation).shopTier==='full') miss.forEach(i=>buy(i,1)); else{ const fs=[...state.discoveredLocations].filter(l=>getLocation(l).shopTier==='full'&&buildTravelPath(a.currentLocation,l,a.trainerBag).length); if(state.funds>=100*miss.length+5&&fs.length&&go(fs[0])){ step(); continue; } } }
      if(ready){
        if(a.currentLocation===dest&&(b<8||moves()>=2.5)){ const id=gymAt(dest), tier=getForcedTier(id); tries++; const had=badges(), hc=hasChampionBadge(a.trainerBag); for(let k=0;k<6;k++){ runGymEncounter(id,getForcedTier(id),0); if(badges()>had||hasChampionBadge(a.trainerBag)!==hc||(champ&&a.trainerBag[getTrainerBadge(id)]>0)) break; lost++; }
          if(badges()>had){ out.push([badges(),+h.toFixed(1),Math.round(state.funds)]); continue; } if(!hc&&hasChampionBadge(a.trainerBag)){ out.push(['League',+h.toFixed(1),Math.round(state.funds)]); champ=true; continue; } if(champ&&a.trainerBag[getTrainerBadge(id)]>0){ out.push(['Red',+h.toFixed(1),Math.round(state.funds)]); break; } }
        else { const p=full(a.currentLocation,dest); if(p.length){ let last=null; p.forEach(l=>{ if(state.discoveredLocations.has(l)) last=l; }); const heal=[...p].reverse().find(l=>state.discoveredLocations.has(l)&&isHealLocation(l)); if(state.discoveredLocations.has(dest)) last=dest; if(last&&go(last)){ step(); continue; } } }
      }
      // grind: the strongest place in reach that the team can handle, not far away
      const L=avg(), c=[...state.discoveredLocations].map(l=>[l,lvl(l)]).filter(x=>x[1]!==null&&x[1]<=L+(L<12?1:4)).map(([l,v])=>[l,v,l===a.currentLocation?0:computeMissionDistance(a.currentLocation,l,a.trainerBag)]).filter(x=>isFinite(x[2])&&x[2]>=0&&x[2]<150).sort((x,y)=>(y[1]-y[2]/12)-(x[1]-x[2]/12)); if(c.length) go(c[0][0]);
    }
    if(h%10===0) tr.push([h,a.currentLocation,'>'+a.missionDestination,'b'+badges(),'n'+a.party.length,'L'+avg().toFixed(0),'m'+moves().toFixed(1),'$'+Math.round(state.funds),'d'+state.dex.length].join(' '));
    step();
  }
  function computeMissionDistanceX(f,p){ let s=0,prev=f; p.forEach((l,i)=>{ if(i<p.length-1) s+=locationDwell(l); s+=shipLegCycles(prev,l)||0; prev=l; }); return s; }
  function step(){ processOfflineTime(3600); h+=1; }
  return JSON.stringify({tr:DBG?tr:undefined,out,h,lost,lv:+avg().toFixed(1),at:a.currentLocation,badges:badges(),funds:Math.round(state.funds),caught:state.dex.length,party:a.party.map(p=>p.species+p.level),secs:Math.round((performance.now()-T0)/1000)});
}
(async()=>{
  const vc=new VirtualConsole(); const errs=[]; vc.on('jsdomError',e=>{ if(!/Not implemented|Could not load/.test(e.message)) errs.push(String((e.cause||e).stack||e.message).slice(0,300)); });
  const dom=await JSDOM.fromFile(path.join(root,'pokeprof.html'),{url:'file://'+root+'/pokeprof.html',runScripts:'dangerously',resources:'usable',pretendToBeVisual:true,virtualConsole:vc,beforeParse(w){ w.indexedDB=new IDBFactory(); const kv=new Map(); Object.defineProperty(w,'localStorage',{value:{getItem:k=>kv.get(k)??null,setItem:(k,v)=>kv.set(k,String(v)),removeItem:k=>kv.delete(k),clear:()=>kv.clear()}}); w.alert=()=>{}; w.confirm=()=>true; w.scrollTo=()=>{};
    let s=seed*2654435761>>>0; w.Math.random=()=>{ s=(s+0x6D2B79F5)>>>0; let t=Math.imul(s^s>>>15,1|s); t=t+Math.imul(t^t>>>7,61|t)^t; return ((t^t>>>14)>>>0)/4294967296; }; }});
  const w=dom.window; while(!w._booted) await new Promise(r=>setTimeout(r,100)); await new Promise(r=>setTimeout(r,100)); w.eval('clearInterval(window._gameTickInterval);clearInterval(window._autoSaveInterval);');
  try{ console.log(w.eval('var REGION='+JSON.stringify(START)+';var DBG='+(process.env.DBG?1:0)+';('+page+')('+maxH+')')); }catch(e){ console.log('ERR',e.stack.slice(0,600)); } if(errs.length) console.log(errs.slice(0,2)); process.exit(0);
})();
