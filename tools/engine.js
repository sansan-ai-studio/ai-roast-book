/* 网页版的查法。跟 roast/slides.py、roast/script.py 是同一套，改了一边记得改另一边（tests 里有对照） */
const NS={a:'http://schemas.openxmlformats.org/drawingml/2006/main',p:'http://schemas.openxmlformats.org/presentationml/2006/main',r:'http://schemas.openxmlformats.org/officeDocument/2006/relationships',w:'http://schemas.openxmlformats.org/wordprocessingml/2006/main'};
const LIM={words:40,lines:4,small:24,times:1.5};
const r1=(v,k=1)=>Math.round(v*10**k)/10**k,sum=a=>a.reduce((x,y)=>x+y,0),words=s=>(s.match(/[\u4e00-\u9fff]|[A-Za-z0-9][A-Za-z0-9.,%:/+\-]*/g)||[]).length,bare=s=>s.replace(/[^\u4e00-\u9fffA-Za-z0-9]/g,'');

/* ---- 拆开 .pptx / .docx（就是个压缩包） */
async function unzip(buf){
  const d=new DataView(buf),u=new Uint8Array(buf),out={};let e=buf.byteLength-22;
  while(e>=0&&d.getUint32(e,true)!==0x06054b50)e--;if(e<0)throw new Error('这个文件打不开，不像是 .pptx 或者 .docx。老格式的 .ppt、.doc 先另存一份新的。');
  let n=d.getUint16(e+10,true),q=d.getUint32(e+16,true);
  while(n--){const m=d.getUint16(q+10,true),cs=d.getUint32(q+20,true),ln=d.getUint16(q+28,true),lx=d.getUint16(q+30,true),lc=d.getUint16(q+32,true),at=d.getUint32(q+42,true),name=new TextDecoder().decode(u.subarray(q+46,q+46+ln)),s=at+30+d.getUint16(at+26,true)+d.getUint16(at+28,true),raw=u.subarray(s,s+cs);
    out[name]=async()=>m===0?raw:new Uint8Array(await new Response(new Blob([raw]).stream().pipeThrough(new DecompressionStream('deflate-raw'))).arrayBuffer());q+=46+ln+lx+lc}
  return out}
const kid=(e,ns,n)=>{if(e)for(const c of e.children)if(c.localName===n&&c.namespaceURI===NS[ns])return c;return null},kids=(e,ns,n)=>e?[...e.children].filter(c=>c.localName===n&&c.namespaceURI===NS[ns]):[],way=(e,s)=>s.split('/').reduce((x,q)=>kid(x,...q.split(':')),e),deep=(e,ns,n)=>[...e.getElementsByTagNameNS(NS[ns],n)];

/* ---- PPT */
const KIN={ctrTitle:'title',subTitle:'body'};
async function deck(buf){
  const z=await unzip(buf),X={},xml=async n=>X[n]??=new DOMParser().parseFromString(new TextDecoder().decode(await z[n]()),'application/xml').documentElement;
  const rels=async n=>{const i=n.lastIndexOf('/'),d=n.slice(0,i),f=`${d}/_rels/${n.slice(i+1)}.rels`,o={};if(!z[f])return o;for(const x of (await xml(f)).children){const t=x.getAttribute('Target')||'',p=t.startsWith('/')?t.slice(1).split('/'):[...d.split('/'),...t.split('/')],q=[];p.forEach(k=>k==='..'?q.pop():k!=='.'&&q.push(k));o[x.getAttribute('Id')]=[(x.getAttribute('Type')||'').split('/').pop(),q.join('/')]}return o};
  const link=async(n,k)=>{for(const [a,t] of Object.values(await rels(n)))if(a===k&&z[t])return t;return null};
  if(!z['ppt/presentation.xml'])throw new Error('这个文件里没有幻灯片。');
  const root=await xml('ppt/presentation.xml'),sz=kid(root,'p','sldSz'),W=+sz.getAttribute('cx'),H=+sz.getAttribute('cy'),R0=await rels('ppt/presentation.xml'),list=deep(root,'p','sldId').map(s=>R0[s.getAttributeNS(NS.r,'id')][1]);
  const ph=sp=>{const e=deep(sp,'p','ph').find(x=>x.parentNode.localName==='nvPr');return e?[e.getAttribute('type')||'body',e.getAttribute('idx')||'0']:null};
  const same=(t,k)=>{if(!t||!k)return null;const L=deep(t,'p','sp').map(s=>[ph(s),s]).filter(x=>x[0]),f=k[1]!=='0'&&L.find(([q])=>q[1]===k[1]);if(f)return f[1];const g=KIN[k[0]]||k[0],h=L.find(([q])=>(KIN[q[0]]||q[0])===g);return h?h[1]:null};
  const size=(st,l)=>{const d=st&&way(st,`a:lvl${l+1}pPr/a:defRPr`);return d&&d.getAttribute('sz')?+d.getAttribute('sz'):null};
  const box=e=>{if(!e)return null;const x=way(e,'p:spPr/a:xfrm')||kid(e,'p','xfrm');if(!x||!kid(x,'a','off'))return null;const o=kid(x,'a','off'),s=kid(x,'a','ext');return[+o.getAttribute('x'),+o.getAttribute('y'),+s.getAttribute('cx'),+s.getAttribute('cy')]};
  const fill=(e,th)=>{if(!e||kid(e,'a','noFill'))return null;let f=kid(e,'a','solidFill');if(!f)f=way(e,'a:gradFill/a:gsLst/a:gs');const c=f&&f.children[0];return c?c.localName==='srgbClr'?'#'+c.getAttribute('val'):th[c.getAttribute('val')]||'#888888':null};
  function* walk(t,f=[1,0,1,0]){for(const e of t.children){if(e.localName==='grpSp'){const x=way(e,'p:grpSpPr/a:xfrm');let g=f;if(x&&kid(x,'a','chExt')){const v=(n,k)=>+kid(x,'a',n).getAttribute(k),kx=v('ext','cx')/Math.max(1,v('chExt','cx')),ky=v('ext','cy')/Math.max(1,v('chExt','cy'));g=[f[0]*kx,f[1]+f[0]*(v('off','x')-kx*v('chOff','x')),f[2]*ky,f[3]+f[2]*(v('off','y')-ky*v('chOff','y'))]}yield*walk(e,g)}else if(['sp','pic','graphicFrame'].includes(e.localName))yield[e,f]}}
  const thumb=async n=>{try{const b=await createImageBitmap(new Blob([await z[n]()])),k=Math.min(1,360/Math.max(b.width,b.height)),c=document.createElement('canvas');c.width=b.width*k;c.height=b.height*k;c.getContext('2d').drawImage(b,0,0,c.width,c.height);return c.toDataURL('image/jpeg',.8)}catch{return null}};
  const slides=[];
  for(const [i,name] of list.entries()){
    const t=await xml(name),rel=await rels(name),ln=await link(name,'slideLayout'),mn=ln&&await link(ln,'slideMaster'),lt=ln&&await xml(ln),mt=mn&&await xml(mn),tn=mn&&await link(mn,'theme'),th={};
    if(tn){const s=deep(await xml(tn),'a','clrScheme')[0];for(const c of s?s.children:[]){const v=c.children[0];th[c.localName]='#'+(v.localName==='srgbClr'?v.getAttribute('val'):v.getAttribute('lastClr')||'000000')}}
    Object.assign(th,{tx1:th.dk1||'#000000',bg1:th.lt1||'#FFFFFF',tx2:th.dk2||'#333333',bg2:th.lt2||'#EEEEEE'});
    const st=mt&&kid(mt,'p','txStyles'),unit=540*12700/H,page={n:i+1,shapes:[],bg:'#FFFFFF'};
    for(const x of [t,lt,mt]){const c=x&&fill(way(x,'p:cSld/p:bg/p:bgPr'),th);if(c){page.bg=c;break}}
    const S=[],all=[];let lines=0;
    for(const [el,f] of walk(way(t,'p:cSld/p:spTree'))){
      const key=ph(el);if(key&&['dt','ftr','sldNum'].includes(key[0]))continue;
      const la=same(lt,key),ma=same(mt,key),b=box(el)||box(la)||box(ma)||[0,0,W,H],s={x:(f[0]*b[0]+f[1])/W,y:(f[2]*b[1]+f[3])/H,w:f[0]*b[2]/W,h:f[2]*b[3]/H,fill:fill(kid(el,'p','spPr'),th),text:[]};
      if(el.localName==='pic'){const e=deep(el,'a','blip')[0],g=e&&(rel[e.getAttributeNS(NS.r,'embed')]||[])[1];s.pic=g&&z[g]?await thumb(g):null;s.fill=s.fill||'#9AA0A6'}
      for(const body of [...deep(el,'p','txBody'),...deep(el,'a','txBody')]){
        const fit=way(body,'a:bodyPr/a:normAutofit'),shrink=fit?+(fit.getAttribute('fontScale')||100000)/100000:1,kind=key&&['title','ctrTitle'].includes(key[0])?'titleStyle':key?'bodyStyle':'otherStyle';
        for(const p of kids(body,'a','p')){
          const pr=kid(p,'a','pPr'),l=pr?+(pr.getAttribute('lvl')||0):0;let base=size(kid(body,'a','lstStyle'),l);for(const up of [la,ma])base=base||size(up&&way(up,'p:txBody/a:lstStyle'),l);base=base||size(st&&kid(st,'p',kind),l)||1800;
          let line='',big=0,col=null;
          for(const run of p.children){if(!['r','fld'].includes(run.localName))continue;const q=kid(run,'a','t'),x=q?q.textContent:'',rp=kid(run,'a','rPr'),pt=(rp&&rp.getAttribute('sz')?+rp.getAttribute('sz'):base)/100*shrink*unit;if(words(x)){S.push(pt);big=Math.max(big,pt);col=col||fill(rp,th)}line+=x}
          if(words(line)){lines++;all.push(line.trim());s.text.push({t:line.trim(),pt:r1(big),color:col||th.tx1,align:pr&&pr.getAttribute('algn')||'l'})}}}
      page.shapes.push(s)}
    const nn=await link(name,'notesSlide');let talk='';if(nn)for(const sp of deep(await xml(nn),'p','sp'))if((ph(sp)||[''])[0]==='body')talk=deep(sp,'a','t').map(x=>x.textContent).join('');
    const o=[...new Set(S.map(v=>r1(v)))].sort((a,b)=>b-a);
    Object.assign(page,{words:words(all.join(' ')),lines,smallest:S.length?r1(Math.min(...S)):null,biggest:o.length?o[0]:null,ratio:o.length>1?r1(o[0]/o[1],2):null,notes:words(talk),bad:[]});
    if(page.words>LIM.words||lines>LIM.lines)page.bad.push('报01');if(page.smallest!=null&&page.smallest<LIM.small)page.bad.push('报02');if(page.ratio!=null&&page.ratio<LIM.times)page.bad.push('报03');
    slides.push(page)}
  return{pages:slides.length,aspect:r1(W/H,4),words:sum(slides.map(p=>p.words)),slides}}
const chk=(rule,name,value,unit,limit,better,scale,note='',where=[])=>({rule,name,value,unit,limit,better,scale,note,where,ok:limit==null||value==null?null:better==='low'?value<=limit:value>=limit}),low=(a,f)=>a.reduce((x,y)=>f(y)<f(x)?y:x),top_=(a,f)=>a.reduce((x,y)=>f(y)>f(x)?y:x);
function judgeDeck(m){
  const P=m.slides.filter(p=>p.words),out=[];if(!P.length)return out;const no=f=>P.filter(f).map(p=>p.n);
  const a=top_(P,p=>p.words);out.push(chk('报01','字最多的一页',a.words,'字',LIM.words,'low',Math.max(120,a.words),`第 ${a.n} 页有 ${a.words} 个字，念一遍要 ${Math.round(a.words/5.8)} 秒。留一件事，剩下的搬到备注里。`,no(p=>p.words>LIM.words)));
  const b=top_(P,p=>p.lines);out.push(chk('报01','行最多的一页',b.lines,'行',LIM.lines,'low',Math.max(12,b.lines),`第 ${b.n} 页塞了 ${b.lines} 行。`,no(p=>p.lines>LIM.lines)));
  const c=low(P,p=>p.smallest);out.push(chk('报02','最小的字',c.smallest,'磅',LIM.small,'high',60,`第 ${c.n} 页有 ${c.smallest} 磅的字，坐后排看不清。`,no(p=>p.smallest<LIM.small)));
  const r=P.filter(p=>p.ratio!=null);if(r.length){const d=low(r,p=>p.ratio);out.push(chk('报03','最大的字比第二大的大几倍',d.ratio,'倍',LIM.times,'high',6,`第 ${d.n} 页最大的字只比第二大的大 ${d.ratio} 倍，不知道先看哪儿。`,r.filter(p=>p.ratio<LIM.times).map(p=>p.n)))}
  out.push(chk('报04','写了备注的页',P.filter(p=>p.notes>0).length,'页',null,'high',P.length));return out}

/* ---- 稿子 */
async function docx(buf){const z=await unzip(buf);if(!z['word/document.xml'])throw new Error('这个文件里没有正文。');const d=new DOMParser().parseFromString(new TextDecoder().decode(await z['word/document.xml']()),'application/xml');return deep(d,'w','p').map(p=>deep(p,'w','t').map(t=>t.textContent).join('')).join('\n')}
const trim=t=>t.split(/^---\s*$/m)[0].replace(/（画面[：:][\s\S]*?）/g,'').split(/\r?\n/).filter(l=>!/^\s*(#|>|---)/.test(l)).join('\n').trim();
function sameLength(t,least=30,ratio=1.28){const P=[...t.matchAll(/[^\n]+/g)].map(x=>[x.index,bare(x[0]).length]).filter(p=>p[1]>=least);let best=[];for(let i=0;i<P.length;i++)for(let j=i+1;j<=P.length;j++){const r=P.slice(i,j).map(p=>p[1]);if(Math.max(...r)>ratio*Math.min(...r))break;if(j-i>best.length)best=P.slice(i,j)}return best}
function measure(text){
  const s=trim(text),c=bare(s),L=s.split(/[。？！?!\n]/).map(bare).filter(Boolean),m={chars:c.length,seconds:Math.round(c.length/5.8),mean:r1(sum(L.map(x=>x.length))/Math.max(1,L.length)),longest:Math.max(0,...L.map(x=>x.length)),text:s,marks:[]};
  for(const [kind,[rule,,p]] of Object.entries(PATTERNS))for(const x of s.matchAll(new RegExp(p,'g')))m.marks.push({kind,rule,start:x.index,end:x.index+x[0].length,word:x[0]});
  m.even=sameLength(s).map(([a,n])=>({start:a,end:a+s.slice(a).split('\n',1)[0].length,n}));return m}
function judgeText(m){
  const out=Object.entries(PATTERNS).map(([k,[rule,name,,say]])=>{const w=m.marks.filter(x=>x.kind===k).map(x=>x.word);return chk(rule,name,w.length,'处',0,'low',5,say,[...new Set(w)].sort())});
  if(m.even.length>1)out.push(chk('稿13','几段一样长',m.even.length,'段',3,'low',8,`有 ${m.even.length} 段差不多长（${m.even.map(e=>e.n).join('、')} 个字）。该长的长，该短的短。`));
  out.push(chk('声02','最长一句几个字',m.longest,'字',45,'low',90,`最长一句 ${m.longest} 个字，一口气念不完，拆开。`));return out}

/* ---- 拼成一份报告 */
const CHAP={slides:['汇报和PPT'],script:['稿子和标题','声音']};
function pack(kind,file,meta,checks){
  const used=new Set(checks.map(c=>c.rule)),J=checks.filter(c=>c.ok!==null),now=new Date,p2=n=>String(n).padStart(2,'0');
  return{kind,file,meta,checks,added:[],rules:Object.fromEntries([...used].filter(n=>BOOK[n]).map(n=>[n,BOOK[n]])),eyes:Object.values(BOOK).filter(r=>CHAP[kind].includes(r['章'])&&!used.has(r['编号'])).map(r=>({编号:r['编号'],一句话:r['一句话'],怎么查:r['怎么查']})),score:{passed:J.filter(c=>c.ok).length,total:J.length,thorns:J.filter(c=>!c.ok).length},version:VERSION,repo:REPO,time:`${now.getFullYear()}-${p2(now.getMonth()+1)}-${p2(now.getDate())} ${p2(now.getHours())}:${p2(now.getMinutes())}`}}
async function inspect(file){
  const k=(file.name.split('.').pop()||'').toLowerCase();
  if(['pptx','pptm','potx'].includes(k)){const m=await deck(await file.arrayBuffer());if(!m.words)throw new Error('这份 PPT 里一个字都没有。要是字都做在图片里，它看不见。');return pack('slides',file.name,m,judgeDeck(m))}
  if(['txt','md','docx'].includes(k)){const w=k==='docx'?await docx(await file.arrayBuffer()):await file.text();if(!w.trim())throw new Error('这份稿子是空的，一个字都没有。');const m=measure(w);return pack('script',file.name,m,judgeText(m))}
  if(k==='ppt'||k==='doc')throw new Error(`这是老格式的 .${k}。用 WPS 或者 Office 打开，另存为 .${k}x 再来。`);
  if(/^(jpg|jpeg|png|webp|mp4|mov|mkv)$/.test(k))throw new Error('图和片子得用命令那一版查，这一页只查 PPT 和稿子。');
  throw new Error(`不认识 .${k} 这种文件。PPT（pptx）、稿子（docx、txt）都行。`)}
window.inspectFile=inspect;window.inspectText=(t,n='贴进来的稿子')=>{const m=measure(t);return pack('script',n,m,judgeText(m))};

/* ---- 首页：拖进来就查 */
window.home=()=>{
  document.title='AI 挨骂手册 · 体检';document.body.replaceChildren();document.body.classList.add('home');
  document.body.append($(`<header><div class="mark">骂</div><h1>AI 挨骂手册</h1><span class="kind">体检</span><div class="meta"><span>不上传，全在你自己这台机器上算</span></div></header>
  <main class="gate"><label class="drop" id="drop"><input type="file" id="pick" accept=".pptx,.pptm,.potx,.docx,.txt,.md"><span class="hit"></span><b>把 PPT 拖进来</b><i>稿子也行：Word、记事本。手机上点一下选文件</i></label>
  <div class="paste"><textarea id="text" placeholder="或者把稿子贴这儿，年终总结、口播稿都行"></textarea><button id="go">查这篇</button></div><p class="oops" id="oops" hidden></p>
  <div class="what">${[['报01','一页塞了几件事'],['报02','坐后排看不看得清'],['稿13','是不是每段一样长'],['稿14','换谁的名字都能用的话']].map(([n,t])=>`<div><span class="chip">${n}</span>${t}</div>`).join('')}</div>
  <section class="grab"><h2>没东西可查？先抄一句</h2><p>碰上哪件事，点哪张，贴给你用的那个 AI。</p><div>${SAY.map((r,k)=>`<button data-k="${k}"><small>${r[0]}</small><b>${r[1].replace(/＿+/g,'<u>　　　</u>')}</b><i>点一下，抄走</i></button>`).join('')}</div></section></main>`));
  document.querySelectorAll('.grab button').forEach(b=>b.onclick=async()=>{await copyText(SAY[b.dataset.k][1]);b.classList.add('ok');b.querySelector('i').textContent='抄好了，去贴给它';setTimeout(()=>{b.classList.remove('ok');b.querySelector('i').textContent='点一下，抄走'},2200)});
  const drop=document.getElementById('drop'),oops=document.getElementById('oops'),run=async f=>{oops.hidden=true;drop.classList.add('busy');try{const R=await f();document.body.classList.remove('home');document.body.replaceChildren();scrollTo(0,0);show(R);const b=$('<button class="again">再查一份</button>');b.firstChild.onclick=home;document.querySelector('header .meta').append(b)}catch(e){oops.textContent=e.message;oops.hidden=false}drop.classList.remove('busy')};
  window.take=f=>run(()=>inspect(f));
  document.getElementById('pick').onchange=e=>e.target.files[0]&&take(e.target.files[0]);
  document.getElementById('go').onclick=()=>{const t=document.getElementById('text').value;t.trim()?run(async()=>inspectText(t)):document.getElementById('text').focus()};
  let deep_=0;ondragenter=e=>{e.preventDefault();deep_++;drop.classList.add('over')};ondragleave=()=>{if(--deep_<=0){deep_=0;drop.classList.remove('over')}};ondragover=e=>e.preventDefault();ondrop=e=>{e.preventDefault();deep_=0;drop.classList.remove('over');const f=e.dataTransfer.files[0];if(f){if(!document.body.classList.contains('home'))home();take(f)}}};
