// Trims pokeprof.html's comments to DESIGN.md's "Code Style & Commenting" rule (v0.60, Jack): no version
// history, only warnings and the reasons behind them. The history stays in git.
//   NODE_PATH=<folder with acorn>/node_modules node tools/trim_comments.cjs pokeprof.html [--write]
// Keeps section headings, and the sentences of a comment that warn or explain why. Stops without writing if
// the code itself would change: both versions are parsed and compared token by token.
const fs=require('fs'), acorn=require('acorn');
const file=process.argv[2], html=fs.readFileSync(file,'utf8');
const WHY=/\b(must|never|don't|do not|always|required|otherwise|because|breaks?|exactly once|order matters|on purpose|deliberate(ly)?|safe only|stays|not used|needs? to|has to|can't|cannot|so (that|a|an|the|it|no|two|every)\b)/i;
const PAST=/\b(previously|used to|was |were |had |fix(ed|es)?\b|formerly|before this|now (also|returns?|accepts?|lives?|runs?|reads?)|replace[sd]|extracted|promoted|renamed|removed|no longer|unchanged|existing|pre-v|reported|confirmed|revised|corrected|superse|bug)\b/i;
const clean=s=>s.replace(/\s*\((?:[^()]*\bv0\.\d+[^()]*)\)/g,'').replace(/^\s*(?:v0\.\d+(?:\.\d+)?(?:\/v?[\d.]+)?[^—:.]{0,40}[—:]\s*)/i,'').replace(/^NEW\s*[—:]\s*/,'').trim();
const sentences=s=>s.replace(/\s+/g,' ').split(/(?<=(?<!\b(?:e\.g|i\.e|vs|etc))[.!?])\s+(?=[A-Z`'"(])/);
const balanced=x=>(x.split('(').length===x.split(')').length)&&x.split('"').length%2===1&&x.split('`').length%2===1; // no half sentences
function keepText(text){
  const out=sentences(text).map(clean).filter(x=>x&&WHY.test(x)&&!PAST.test(x)&&!/\bv0\.\d/.test(x)&&x.length<260&&balanced(x));
  return out.slice(0,3).join(' ').replace(/^./,c=>c.toUpperCase());
}
function wrap(text,indent){
  const max=Math.max(60,110-indent.length), lines=[]; let cur='';
  text.split(' ').forEach(w=>{ if((cur+' '+w).length>max){ lines.push(cur); cur=w; } else cur=cur?cur+' '+w:w; }); if(cur) lines.push(cur);
  return lines.map(l=>indent+'// '+l).join('\n')+'\n';
}
function trim(code){
  const comments=[]; acorn.parse(code,{ecmaVersion:'latest',onComment:(block,text,start,end)=>comments.push({block,text,start,end})});
  const edits=[]; let i=0;
  const lineStart=p=>code.lastIndexOf('\n',p-1)+1;
  while(i<comments.length){
    const c=comments[i], ls=lineStart(c.start), indent=code.slice(ls,c.start), whole=/^\s*$/.test(indent);
    if(c.block){ i++; continue; }
    if(!whole){ // at the end of a line of code
      const k=/\bv0\.\d/.test(c.text)?clean(c.text):c.text.trim();
      const keep=k&&!/\bv0\.\d/.test(k)&&!(/\bv0\.\d/.test(c.text)&&!WHY.test(k))&&!PAST.test(k)&&k.length<140;
      let s=c.start; while(code[s-1]===' ') s--;
      edits.push([s,c.end,keep?' // '+k:'']); i++; continue;
    }
    const block=[c]; let j=i+1; // a run of whole-line comments
    while(j<comments.length&&!comments[j].block&&/^\s*$/.test(code.slice(block[block.length-1].end,comments[j].start))&&code.slice(block[block.length-1].end,comments[j].start).split('\n').length===2) block.push(comments[j++]);
    let out='', text=[];
    const flush=()=>{ const t=keepText(text.join(' ')); if(t) out+=wrap(t,indent); text=[]; };
    block.forEach(b=>{ if(/^\s*──/.test(b.text)){ flush(); const h=b.text; out+=indent+'//'+(balanced(h)?h:h.replace(/\s*\([^)]*$/,' ──')).replace(/\s*\((?:[^()]*\bv0\.\d[^()]*)\)/g,'').replace(/\s+$/,'')+'\n'; } else text.push(b.text.trim()); });
    flush();
    const end=block[block.length-1].end;
    edits.push([ls,code[end]==='\n'?end+1:end,out]); i=j;
  }
  let r=code; edits.reverse().forEach(([a,b,t])=>{ r=r.slice(0,a)+t+r.slice(b); });
  return r.replace(/\n{3,}/g,'\n\n');
}
const tokens=code=>[...acorn.tokenizer(code,{ecmaVersion:'latest'})].map(t=>t.type.label+'|'+(typeof t.value==='object'&&t.value?JSON.stringify(t.value.pattern||'')+t.value.flags:t.value)).join('\n');
const out=html.replace(/(<script>)([\s\S]*?)(<\/script>)/g,(m,a,code,z)=>{
  const t=trim(code); if(tokens(code)!==tokens(t)) { console.error('STOP: the code would change'); process.exit(1); }
  return a+t+z;
});
console.log(Buffer.byteLength(html)+' -> '+Buffer.byteLength(out)+' bytes, '+html.split('\n').length+' -> '+out.split('\n').length+' lines, code identical');
if(process.argv.includes('--write')) fs.writeFileSync(file,out);
