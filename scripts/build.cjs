// Draws every picture in assets/ from the website's own photos, frames and lettering.
// SITE=<website repo> PW=<playwright-core> node scripts/build.cjs   (needs Chrome and cwebp)
const path=require('path'),fs=require('fs'),os=require('os'),{execFileSync:run}=require('child_process');
const ROOT=path.join(__dirname,'..'),OUT=path.join(ROOT,'assets'),SITE=process.env.SITE||path.join(ROOT,'..','Portfolio-Website');
const {chromium}=require(process.env.PW||'playwright-core'),T=fs.mkdtempSync(path.join(os.tmpdir(),'readme-'));
const mime={'.html':'text/html','.css':'text/css','.js':'text/javascript','.webp':'image/webp','.svg':'image/svg+xml','.woff2':'font/woff2','.png':'image/png'};
const webp=(buf,name,q=82)=>{const a=path.join(T,name+'.png'),b=path.join(T,name+'.webp');fs.writeFileSync(a,buf);run('cwebp',['-quiet','-q',q,'-alpha_q',90,a,'-o',b]);return fs.readFileSync(b)};
const uri=b=>'data:image/webp;base64,'+b.toString('base64');
const CSS=`.w{clip-path:inset(-20% 100% -20% 0);animation:w 2.2s .5s cubic-bezier(.5,.1,.3,1) forwards}.s{opacity:0;animation:f 1.2s .2s forwards}.s2{animation-delay:1.5s}.l{transform-origin:70% 0;animation:l 9s ease-in-out infinite alternate}@keyframes w{to{clip-path:inset(-20% 0 -20% 0)}}@keyframes f{to{opacity:1}}@keyframes l{from{transform:rotate(-1.4deg)}to{transform:rotate(1.6deg) translate(16px,8px)}}@media(prefers-reduced-motion:reduce){.w,.s,.l{animation:none;clip-path:none;opacity:1}}`;
const svg=(name,w,h,layers)=>fs.writeFileSync(path.join(OUT,name+'.svg'),`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${w} ${h}" width="${w}" height="${h}"><style>${CSS}</style>${layers.map(([b,c,x=0,y=0,W=w,H=h])=>`<image href="${uri(b)}" x="${x}" y="${y}" width="${W}" height="${H}"${c?` class="${c}"`:''}/>`).join('')}</svg>\n`);
(async()=>{
 fs.mkdirSync(OUT,{recursive:true});
 const b=await chromium.launch({channel:'chrome'});
 const open=async(w,h,url,scale=1)=>{const p=await b.newPage({viewport:{width:w,height:h},reducedMotion:'reduce',deviceScaleFactor:scale});
  await p.route('http://readme.test/**',r=>{const u=new URL(r.request().url()).pathname;const f=u.startsWith('/site/')?path.join(SITE,u):path.join(__dirname,u);return fs.existsSync(f)?r.fulfill({body:fs.readFileSync(f),contentType:mime[path.extname(f)]||'text/plain'}):r.fulfill({status:404,body:''})});
  await p.goto('http://readme.test'+url);await p.evaluate(()=>{document.querySelectorAll('img').forEach(i=>i.loading='eager')});await p.waitForLoadState('networkidle');await p.evaluate(()=>document.fonts.ready);return p};
 const only=(p,css)=>p.evaluate(c=>{let s=document.getElementById('only');if(!s){s=document.createElement('style');s.id='only';document.head.append(s)}s.textContent=c},css);

 // first screen of the website, taken apart so her name can write itself behind her
 const hero=async(name,w,h)=>{const p=await open(w,h,'/site/index.html',name=='header'?1:2.2),L=[],base='.top,.know,.first::after{display:none!important}';
  const see=async(sel,clear=true,q)=>{await only(p,base+`.first *{visibility:hidden}${sel},${sel} *{visibility:visible!important}`+(clear?'html,body,.first{background:transparent!important}':''));return webp(await p.screenshot({omitBackground:clear}),name+L.length,q)};
  L.push([await see('.photo:not(.front)',false,80)]);L.push([await see('.jessica'),'w']);L.push([await see('.side'),'s s2']);L.push([await see('.photo.front',true,80)]);
  svg(name,w,h,L);await p.close()};
 await Promise.all([hero('header',1600,800),hero('header-phone',400,540)]);

 const p=await open(1600,900,'/panels.html');
 // leaf shadow as see-through brown
 const leaf=Buffer.from((await p.evaluate(async()=>{const i=new Image();i.src='/site/img/leaf-light.webp';await i.decode();const c=document.createElement('canvas');c.width=900;c.height=Math.round(900*i.height/i.width);const x=c.getContext('2d');x.drawImage(i,0,0,c.width,c.height);const d=x.getImageData(0,0,c.width,c.height);for(let k=0;k<d.data.length;k+=4){const a=(255-d.data[k])*d.data[k+3]/255;d.data[k]=38;d.data[k+1]=14;d.data[k+2]=6;d.data[k+3]=a*.5}x.putImageData(d,0,0);return c.toDataURL('image/png')})).split(',')[1],'base64');
 const leafW=webp(leaf,'leaf',70);
 const el=async(id,sel,q)=>{await only(p,sel?`.p *{visibility:hidden}#${id} ${sel},#${id} ${sel} *{visibility:visible!important}`:'');return webp(await p.locator('#'+id).screenshot({omitBackground:true}),id+(sel||'').replace(/\W/g,''),q)};
 svg('wall',1600,900,[[await el('wall','.bg')],[leafW,'l',-150,-160,1900,1250],[await el('wall','[data-top]',84)],[await el('wall','[data-write]'),'w']]);
 svg('love',1600,430,[[await el('love','.bg')],[leafW,'l',-150,-260,1900,1250],[await el('love','[data-write]'),'w']]);
 for(const id of ['cateroute','whitespace','transfer','ishowstream','cyclistic','bnpl','tools','cateroute-phone','whitespace-phone','b-site','b-linkedin','b-email']) fs.writeFileSync(path.join(OUT,id+'.webp'),await el(id,'',84));
 for(const id of ['h-work','h-projects','h-tools']) for(const [m,c] of [['light','#9e4b30'],['dark','#e9b99c']]){await only(p,`html,body{background:transparent!important}#${id}{color:${c}}`);fs.writeFileSync(path.join(OUT,`${id}-${m}.webp`),webp(await p.locator('#'+id).screenshot({omitBackground:true}),id+m,90))}
 await b.close();fs.rmSync(T,{recursive:true});
})();
