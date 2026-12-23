const $=s=>document.querySelector(s),el=(t,p={},...k)=>{const e=Object.assign(document.createElement(t),p);e.append(...k);return e};
const cap=s=>s.replace(/_/g,' ').replace(/^./,c=>c.toUpperCase()),PLAY='<svg viewBox="0 0 24 24"><path d="M8 5v14l11-7z"/></svg>',STOP='<svg viewBox="0 0 24 24"><path d="M7 5h4v14H7zM13 5h4v14h-4z"/></svg>';
const paint=id=>{const h=195+(id*47)%190;return`linear-gradient(135deg,hsl(${h} 58% 46%),hsl(${h-40} 60% 34%))`};
let timer;const toast=t=>{$('#toast').textContent=t;clearTimeout(timer);timer=setTimeout(()=>$('#toast').textContent='',6000)};

// ---- header
$('.burger').onclick=e=>e.currentTarget.setAttribute('aria-expanded',$('#menu').classList.toggle('open'));
$('.theme').onclick=()=>{localStorage.theme=document.documentElement.dataset.theme=document.documentElement.dataset.theme==='dark'?'light':'dark'};
document.querySelectorAll('.top nav a').forEach(a=>{if(a.getAttribute('href')===location.pathname)a.setAttribute('aria-current','page')});

// ---- one sound at a time
const sound=new Audio;let current=null,meter=null,levels=null,turn=0;
function listenTo(){if(meter)return meter.context.resume();try{const c=new AudioContext;meter=c.createAnalyser();meter.fftSize=256;meter.smoothingTimeConstant=.75;c.createMediaElementSource(sound).connect(meter);meter.connect(c.destination);levels=new Uint8Array(meter.frequencyBinCount)}catch{}}
const mark=(b,on)=>{if(!b)return;b.classList.toggle('on',on);b.classList.remove('wait');if(b.classList.contains('play'))b.innerHTML=on?STOP:PLAY};
async function load(req){let r;try{r=await req}catch{throw Error('The website could not be reached. Check your internet connection.')}if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||'Something went wrong. Try again in a moment.');return r}
async function toggle(button,path){if(current===button&&!sound.paused){sound.pause();return}
 listenTo();sound.pause();mark(current,false);current=button;const mine=++turn;button.classList.add('wait');
 try{const b=button.blobUrl||(button.blobUrl=URL.createObjectURL(await(await load(fetch(path))).blob()));if(mine!==turn)return button.classList.remove('wait');sound.src=b;await sound.play()}catch(x){button.classList.remove('wait');if(mine===turn&&x.name!=='AbortError')toast(x.message)}}
sound.onplay=()=>mark(current,true);sound.onpause=sound.onended=()=>mark(current,false);
const openStudio=(voice,text)=>{if(text)sessionStorage.voxoraText=text;location.href='/studio'+(voice?'?voice='+voice:'')};

function card(c,names){const b=el('button',{type:'button',className:'play',innerHTML:PLAY});b.setAttribute('aria-label','Listen to '+cap(c.name));b.onclick=()=>toggle(b,'/preview/'+c.id+'?v=2');
 return el('article',{className:'card'},el('header',{},el('span',{className:'face',textContent:cap(c.name)[0],style:'background:'+paint(c.id)}),el('div',{},el('h3',{textContent:cap(c.name)}),el('small',{textContent:c.languages.map(l=>names[l]).join(', ')})),b),el('p',{textContent:c.description+'.'}),el('a',{href:'/studio?voice='+c.id,textContent:'Use this voice'}))}
async function data(){const[c,l]=await Promise.all(['/characters','/languages'].map(async u=>(await load(fetch(u))).json()));return{people:c.characters,langs:l.languages,names:Object.fromEntries(l.languages.map(x=>[x.code,x.name]))}}

// ---- home
const TRY=[[1,'en','Hello! Welcome to Voxora. Type anything here, and I will say it for you.'],[2,'en','Good evening. Do sit down, the story is about to begin.'],[77,'ur','السلام علیکم! آپ یہاں کچھ بھی لکھ سکتے ہیں، اور میں اسے بولوں گی۔'],[24,'hi','नमस्ते! यहाँ कुछ भी लिखिए, और मैं उसे बोलूँगी।'],[51,'ar','مرحبا! اكتب أي شيء هنا وسأقوله لك.'],[10,'es','¡Hola! Escribe aquí lo que quieras y yo lo diré.'],[17,'ja','こんにちは。ここに文章を書くと、私が読み上げます。']];
async function home(){const{people,langs,names}=await data(),by=id=>people.find(p=>p.id===id),text=$('#tryText');let pick=TRY[0];
 const cast=()=>$('#cast').replaceChildren(...TRY.map(t=>{const p=by(t[0]),b=el('button',{type:'button'},el('span',{className:'face',textContent:p.name[0],style:'background:'+paint(p.id)}),`${p.name}, ${names[t[1]]}`);b.setAttribute('aria-pressed',t===pick);b.onclick=()=>{const untouched=!text.value.trim()||TRY.some(x=>x[2]===text.value);if(untouched||t[1]!==pick[1])text.value=t[2];text.dir='auto';pick=t;cast()};return b}));cast();
 $('#try').onsubmit=async e=>{e.preventDefault();const go=$('#tryGo');if(!text.value.trim())return $('#tryMsg').textContent='Type something first.';listenTo();go.disabled=true;$('#tryMsg').textContent='Creating speech…';const slow=setTimeout(()=>$('#tryMsg').textContent='This voice is slow to start right now. Still working…',9000);$('#tryGet').hidden=true;sound.pause();mark(current,false);current=null;const mine=++turn;
  try{const f=new FormData;f.append('text',text.value);f.append('language',pick[1]);f.append('character_id',pick[0]);const u=URL.createObjectURL(await(await load(fetch('/speak',{method:'POST',body:f}))).blob());$('#tryGet').href=u;$('#tryGet').download=`${by(pick[0]).name}_voxora.mp3`;$('#tryGet').hidden=false;$('#tryMsg').textContent='';if(mine===turn){sound.src=u;await sound.play()}}
  catch(x){$('#tryMsg').textContent=x.message}finally{clearTimeout(slow);go.disabled=false}};
 $('#tryOpen').onclick=()=>openStudio(pick[0],text.value);
 $('#featured').append(...[7,5,24,77,13,16,18,53].map(i=>card(by(i),names)));
 $('#langs').append(...langs.map(l=>{let own={ka:'ქართული',lo:'ລາວ',km:'ខ្មែរ'}[l.code];if(!own)try{own=new Intl.DisplayNames([l.code],{type:'language'}).of(l.code)}catch{own=l.name}own=own[0].toLocaleUpperCase()+own.slice(1);const b=el('button',{type:'button'},el('span',{textContent:own,lang:l.code}),el('small',{textContent:l.name}));b.onclick=()=>toggle(b,'/hello/'+l.code);return b}));
 document.querySelectorAll('.uses button').forEach(b=>b.onclick=()=>openStudio(b.dataset.voice,b.dataset.text))}
// The bars hang in a V, like the logo, and move with the voice while something plays.
function bars(){const c=$('#bars'),x=c.getContext('2d'),still=matchMedia('(prefers-reduced-motion:reduce)').matches;let seen=true;new IntersectionObserver(e=>seen=e[0].isIntersecting).observe(c);let smooth=[];
 (function draw(t=0){requestAnimationFrame(draw);if(!seen)return;const w=c.clientWidth,h=c.clientHeight,r=devicePixelRatio||1;if(c.width!==Math.round(w*r)||c.height!==Math.round(h*r)){c.width=Math.round(w*r);c.height=Math.round(h*r)}x.setTransform(r,0,0,r,0,0);x.clearRect(0,0,w,h);
  const css=getComputedStyle(document.documentElement),g=x.createLinearGradient(0,0,w,0);g.addColorStop(0,css.getPropertyValue('--accent'));g.addColorStop(1,css.getPropertyValue('--accent2'));x.fillStyle=g;const on=meter&&!sound.paused;if(on)meter.getByteFrequencyData(levels);
  const gap=w<700?12:18,n=Math.ceil(w/gap)|1;for(let i=0;i<n;i++){const d=Math.abs(i-(n-1)/2)/((n-1)/2),idle=still?.3:.3+.12*Math.sin(t/900+i*.55),v=on?.12+levels[Math.floor(d*60)+2]/255*.95:idle;smooth[i]=(smooth[i]??v)+(v-(smooth[i]??v))*.25;const len=Math.max(8,smooth[i]*h*.62),mid=h*(.66-.4*d);x.globalAlpha=.95-.45*d;x.beginPath();x.roundRect(i*gap+(w-n*gap)/2,mid-len/2,gap*.5,len,gap);x.fill()}})()}

// ---- voices
async function gallery(){const{people,langs,names}=await data(),f=$('#filters'),ask=new URLSearchParams(location.search);f.lang.append(...langs.filter(l=>people.some(p=>p.languages.includes(l.code))).map(l=>el('option',{value:l.code,textContent:l.name})));for(const k of['q','lang','gender','age'])if(ask.get(k))f[k].value=ask.get(k);
 const cards=people.map(p=>[p,card(p,names)]);$('#gallery').append(...cards.map(c=>c[1]));const age=p=>/senior|elder/.test(p.age)?'senior':/young/.test(p.age)?'young':'adult';
 const show=()=>{const q=f.q.value.trim().toLowerCase();let n=0;for(const[p,c]of cards){const ok=(!q||`${p.name} ${p.accent} ${p.description}`.replace(/_/g,' ').toLowerCase().includes(q))&&(!f.lang.value||p.languages.includes(f.lang.value))&&(!f.gender.value||p.gender===f.gender.value)&&(!f.age.value||age(p)===f.age.value);c.hidden=!ok;n+=ok}
  $('#found').textContent=n?`${n} ${n===1?'voice':'voices'}`:'No voice matches. Try fewer filters.';const u=new URLSearchParams([...new FormData(f)].filter(x=>x[1]));history.replaceState(null,'',location.pathname+(u.size?'?'+u:''))};f.oninput=show;f.onsubmit=e=>e.preventDefault();show()}

const fail=x=>toast(x.message);if($('#try')){bars();home().catch(fail)}if($('#gallery'))gallery().catch(x=>{$('#found').textContent=x.message});
