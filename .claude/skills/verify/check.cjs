// PokeProf quick check. Usage: node check.cjs [repoPath]   (needs jsdom + fake-indexeddb, see SKILL.md)
// Loads the real pokeprof.html with its real <script> tags, so it can never test a stale copy.
const fs=require('fs'), path=require('path'), {execFileSync}=require('child_process');
const {JSDOM,VirtualConsole}=require('jsdom');
const {IDBFactory}=require('fake-indexeddb');
const root=path.resolve(process.argv[2]||'.');
const read=f=>fs.readFileSync(path.join(root,f),'utf8');
const git=(...a)=>{ try{ return execFileSync('git',['-C',root,...a],{encoding:'utf8',maxBuffer:1<<28,stdio:['ignore','pipe','ignore']}); }catch(e){ return null; } };
let failed=0;
const report=(ok,name,detail)=>{ if(!ok) failed++; console.log((ok?'PASS  ':'FAIL  ')+name+(detail?' - '+detail:'')); };
const skip=(name,why)=>console.log('SKIP  '+name+' - '+why);
const sleep=ms=>new Promise(r=>setTimeout(r,ms));
const list=a=>a.length+(a.length?': '+a.slice(0,5).join(', '):'');

function checkFiles(){
  const html=read('pokeprof.html'), design=read('DESIGN.md');
  const ver=(html.match(/const GAME_VERSION = '([^']+)'/)||[])[1];
  const save=(html.match(/const SAVE_VERSION=(\d+)/)||[])[1];
  const docSave=(design.match(/Current save version: (\d+)/)||[])[1];
  report(!!save&&save===docSave,'Save version matches DESIGN.md',`code ${save}, doc ${docSave}`);

  const want=['pokedex','encounters','locations','connections','mapart','typechart','evotree','items','trainers','info'];
  const found=[...html.slice(0,html.indexOf('</head>')).matchAll(/<script src="([^"?]+)\.js(?:\?v=([^"]*))?">/g)].filter(m=>want.includes(m[1]));
  const have=found.map(m=>m[1]), tags=found.map(m=>m[2]||'none').filter(v=>v!==ver); // v0.59 — every data file's address carries this version, or a new page can run on old data
  report(want.join()===have.join(),'Data files all load, in order',have.length+' of '+want.length);
  report(!tags.length,'Every data file address carries this version',tags.length?'found '+[...new Set(tags)].join(', ')+', want '+ver:ver);

  const base=git('show','origin/main:pokeprof.html');
  const changed=(git('diff','--name-only','origin/main')||'').split('\n').filter(Boolean);
  if(base===null) skip('Version bumped and DESIGN.md updated','no origin/main to compare with');
  else if(!changed.some(f=>/^(pokeprof\.html|[a-z]+\.js)$/.test(f))) skip('Version bumped and DESIGN.md updated','no game files changed');
  else {
    const old=(base.match(/const GAME_VERSION = '([^']+)'/)||[])[1];
    report(ver!==old,'Version bumped',`main ${old}, here ${ver}`);
    report(changed.includes('DESIGN.md')&&design.includes(ver),'DESIGN.md updated for this version','looking for '+ver);
  }
}

async function openGame(idb,errors){
  const vc=new VirtualConsole();
  vc.on('jsdomError',e=>{ if(!/Not implemented/.test(e.message)) errors.push(String((e.cause||e.detail||e).message||e.message)); });
  vc.on('error',(...a)=>errors.push(a.map(String).join(' ')));
  const dom=await JSDOM.fromFile(path.join(root,'pokeprof.html'),{
    url:'file://'+root+'/pokeprof.html', runScripts:'dangerously', resources:'usable', pretendToBeVisual:true, virtualConsole:vc,
    beforeParse(w){
      w.indexedDB=idb; w.confirm=()=>true; w.alert=m=>errors.push('alert: '+m); w.scrollTo=()=>{};
      w.addEventListener('unhandledrejection',e=>errors.push('promise: '+e.reason));
    }
  });
  const w=dom.window;
  for(let i=0;i<300&&!w._booted;i++) await sleep(100);
  if(!w._booted) throw new Error('game did not finish starting in 30 s. '+errors.slice(0,3).join(' | '));
  await sleep(50);
  w.eval('clearInterval(window._gameTickInterval);clearInterval(window._autoSaveInterval);');
  return w;
}

function checkData(w){
  const bad=JSON.parse(w.eval(`(()=>{
    const loc=new Set(LOCATIONS.map(l=>l.locationId)), dex=new Set(POKEDEX_DATA.map(p=>p.dexId)), item=new Set(ITEMS_DATA.map(i=>i.itemId));
    const dup=a=>a.filter((x,i)=>a.indexOf(x)!==i), u=a=>[...new Set(a)];
    return JSON.stringify({
      'Travel links point to real places':u(CONNECTIONS_DATA.flatMap(c=>[c.fromLocationId,c.toLocationId]).filter(x=>!loc.has(x))),
      'Wild encounters use real places and Pokemon':u(ENCOUNTERS.filter(e=>!loc.has(e.locationId)||!dex.has(e.dexId)).map(e=>e.locationId+'/'+e.dexId)),
      'Trainers use real places and Pokemon':u(TRAINERS_DATA.filter(t=>(t.locationId&&!loc.has(t.locationId))||(t.dexId&&!dex.has(t.dexId))).map(t=>t.trainerId+'/'+t.dexId)),
      'Evolutions point to real Pokemon':u(EVO_TREE.filter(e=>!dex.has(e.fromDexId)||!dex.has(e.toDexId)).map(e=>e.fromDexId+'>'+e.toDexId)),
      'Every Pokemon has its EXP, catch rate, growth and type (Megas skipped)':u(POKEDEX_DATA.filter(p=>!/mega/i.test(p.formName||'')).filter(p=>!p.baseExpYield||!p.catchRate||!p.growthRate||!p.type1).map(p=>p.dexId+' '+(p.formName||p.name))),
      'No duplicate item or place IDs':u(dup(ITEMS_DATA.map(i=>i.itemId)).concat(dup(LOCATIONS.map(l=>l.locationId))))
    });})()`));
  for(const k in bad) report(!bad[k].length,k,bad[k].length?list(bad[k]):'');
}

const snap=`JSON.stringify({catches:state.totalCatches,sightings:state.totalSightings,box:state.dex.length,exp:state.dex.reduce((s,p)=>s+(p.exp||0),0),funds:state.funds,at:state.aides[0].currentLocation,places:state.discoveredLocations.size})`;
const badNumbers=`(()=>{const out=[],seen=new Set();const walk=(o,p)=>{if(typeof o==='number'){if(!Number.isFinite(o))out.push(p);return;}if(!o||typeof o!=='object'||seen.has(o))return;seen.add(o);for(const k in o)walk(o[k],p+'.'+k);};walk(state,'state');return JSON.stringify(out);})()`;

async function checkPlay(){
  const errors=[], idb=new IDBFactory();
  let w=await openGame(idb,errors);
  report(true,'Game starts','v'+w.eval('GAME_VERSION'));
  checkData(w);
  // A new game stands in Pallet Town, which has no grass: send Carl to Route 1 through the real mission button code.
  w.eval("state.professorBag['poke-ball']=200;"); // a new game has none, and catching needs testing
  w.eval("missionModalAideIndex=0; state._missionDest='route1'; confirmMission();");
  const start=JSON.parse(w.eval(snap));
  w.eval('for(let i=0;i<300;i++) gameTick();');
  const live=JSON.parse(w.eval(snap));
  report(live.sightings>start.sightings,'Live play finds Pokemon',`${live.sightings-start.sightings} sightings in 300 ticks`);
  w.eval('processOfflineTime(3600);');
  const off=JSON.parse(w.eval(snap));
  report(off.sightings>live.sightings,'Time away finds Pokemon',`${off.sightings-live.sightings} sightings in 1 hour`);
  report(off.catches>0&&off.box>1,'Pokemon get caught',`${off.catches} caught, ${off.box} in box`);
  report(off.exp>start.exp,'Battles give EXP',`+${off.exp-start.exp}`);
  const tabs=[...w.document.querySelectorAll('.tab-btn[id^="tab-"]')].map(b=>b.id.slice(4)), badTabs=[];
  for(const t of tabs){ try{ w.eval(`switchTab(${JSON.stringify(t)});render();`); if(!w.document.getElementById('panel-'+t).textContent.trim()) badTabs.push(t+' is empty'); }catch(e){ badTabs.push(t+': '+e.message); } }
  report(tabs.length>0&&!badTabs.length,'Every tab opens',badTabs.length?badTabs.join('; '):tabs.join(', '));
  const nan=JSON.parse(w.eval(badNumbers));
  report(!nan.length,'No broken numbers in the save',nan.length?list(nan):'');
  await w.eval('saveGame()');
  const before=w.eval(snap); w.close();
  w=await openGame(idb,errors);
  const after=w.eval(snap); w.close();
  report(before===after,'Save survives a reload',before===after?`${JSON.parse(after).box} in box`:`before ${before} after ${after}`);
  report(!errors.length,'No errors along the way',errors.length?list([...new Set(errors)]):'');
}

(async()=>{
  try{ checkFiles(); }catch(e){ report(false,'File checks',e.message); }
  try{ await checkPlay(); }catch(e){ report(false,'Play checks',e.message); }
  console.log(failed?`\n${failed} FAILED`:'\nALL PASSED');
  process.exit(failed?1:0);
})();
