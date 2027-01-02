const W=1920,H=1080;let c,T=0;
const cl=(x,a=0,b=1)=>Math.max(a,Math.min(b,x)),mix=(a,b,u)=>a+(b-a)*u,PI=Math.PI,sin=Math.sin,cos=Math.cos;
const seg=(t,a,d)=>cl((t-a)/d),io=u=>u<.5?4*u*u*u:1-Math.pow(-2*u+2,3)/2,out=u=>1-Math.pow(1-u,3),back=u=>{const k=1.7;return u<=0?0:1+(k+1)*Math.pow(u-1,3)+k*Math.pow(u-1,2)},bounce=u=>{const n=7.5625,d=2.75;if(u<1/d)return n*u*u;if(u<2/d)return n*(u-=1.5/d)*u+.75;if(u<2.5/d)return n*(u-=2.25/d)*u+.9375;return n*(u-=2.625/d)*u+.984};
function rnd(seed){let s=(Math.floor(seed*7919)+1)*2654435761>>>0||1;const f=()=>{s^=s<<13;s>>>=0;s^=s>>>17;s^=s<<5;s>>>=0;return s/4294967296};f();f();return f}
const P={navy:'#22304f',navy2:'#31446b',cream:'#f3e7cd',cream2:'#e6d4b0',teal:'#2f7f86',teal2:'#8fc1bd',orange:'#e07b4f',plum:'#6d4c72',sage:'#8aa67c',ink:'#2b2530',sky:'#a9cfd3',peach:'#f2b99a',wood:'#a9714b',wood2:'#8a5939',grey:'#8d93a0',white:'#fffaf0'};
let TEX,LEDG,CRUMP;
function mk(w,h,f){const e=document.createElement('canvas');e.width=w;e.height=h;f(e.getContext('2d'));return e}
function init(){
 const n=mk(420,420,g=>{const r=rnd(3),d=g.createImageData(420,420);for(let i=0;i<d.data.length;i+=4){const v=r();const k=v<.5?0:255;d.data[i]=d.data[i+1]=d.data[i+2]=k;d.data[i+3]=Math.abs(v-.5)*52}g.putImageData(d,0,0);g.lineWidth=1;for(let i=0;i<150;i++){g.strokeStyle=r()<.5?'rgba(60,40,20,.10)':'rgba(255,255,255,.18)';g.beginPath();const x=r()*420,y=r()*420,a=r()*6.3,l=8+r()*22;g.moveTo(x,y);g.quadraticCurveTo(x+cos(a)*l*.5+r()*6,y+sin(a)*l*.5+r()*6,x+cos(a)*l,y+sin(a)*l);g.stroke()}});
 TEX=c.createPattern(n,'repeat');
 LEDG=c.createPattern(mk(160,120,g=>{g.strokeStyle='rgba(47,127,134,.42)';g.lineWidth=2;for(let y=12;y<120;y+=24){g.beginPath();g.moveTo(0,y);g.lineTo(160,y);g.stroke()}g.strokeStyle='rgba(109,76,114,.35)';for(const x of[52,58,128]){g.beginPath();g.moveTo(x,0);g.lineTo(x,120);g.stroke()}g.fillStyle='rgba(43,37,48,.38)';g.font='15px "Courier New",monospace';const r=rnd(8);for(let y=32;y<130;y+=24){g.fillText(String(100+Math.floor(r()*899)),64,y);g.fillText(String(10+Math.floor(r()*89)),132,y);g.fillText('–'.repeat(3),8,y)}}),'repeat');
}
function rough(p,amp=1.5,seed=1,step=30){const r=rnd(seed),o=[],n=p.length;for(let i=0;i<n;i++){const a=p[i],b=p[(i+1)%n],k=Math.max(1,Math.round(Math.hypot(b[0]-a[0],b[1]-a[1])/step));for(let j=0;j<k;j++){const q=j/k,m=j?amp:amp*.4;o.push([mix(a[0],b[0],q)+(r()-.5)*2*m,mix(a[1],b[1],q)+(r()-.5)*2*m])}}return o}
function path(p){c.beginPath();p.forEach((q,i)=>i?c.lineTo(q[0],q[1]):c.moveTo(q[0],q[1]));c.closePath()}
function paper(p,col,o={}){const{sh=14,amp=1.5,seed=p.length+Math.round(Math.abs(p[0][0]*3+p[0][1])),pat,edge=.4,step=30}=o;path(rough(p,amp,seed,step));c.save();if(sh){c.shadowColor='rgba(28,16,12,.42)';c.shadowBlur=sh;c.shadowOffsetX=sh*.3;c.shadowOffsetY=sh*.55}c.fillStyle=col;c.fill();c.restore();if(pat){c.fillStyle=pat;c.fill()}c.fillStyle=TEX;c.fill();if(edge){c.strokeStyle=`rgba(255,255,255,${edge})`;c.lineWidth=1.8;c.stroke()}}
const R=(x,y,w,h,col,o)=>paper([[x,y],[x+w,y],[x+w,y+h],[x,y+h]],col,o);
const el=(x,y,rx,ry=rx,n=36,a0=0,a1=2*PI)=>Array.from({length:n},(_,i)=>{const a=a0+(a1-a0)*i/(a1-a0>6.2?n:n-1);return[x+cos(a)*rx,y+sin(a)*ry]});
const E=(x,y,rx,ry,col,o={})=>paper(el(x,y,rx,ry),col,{amp:.7,step:99,...o});
function rr(x,y,w,h,r,col,o){const p=[];[[x+w-r,y+r,-PI/2],[x+w-r,y+h-r,0],[x+r,y+h-r,PI/2],[x+r,y+r,PI]].forEach(([a,b,s])=>{for(let i=0;i<6;i++){const q=s+PI/2*i/5;p.push([a+cos(q)*r,b+sin(q)*r])}});paper(p,col,o)}
function at(x,y,rot,s,f,sy=s){c.save();c.translate(x,y);c.rotate(rot);c.scale(s,sy);f();c.restore()}
function txt(s,x,y,z,col=P.ink,o={}){c.save();c.font=`${o.w||800} ${z}px ${o.f||SANS}`;c.textAlign=o.al||'center';c.textBaseline='middle';if(o.ls)c.letterSpacing=o.ls+'px';if(o.sh){c.shadowColor='rgba(28,16,12,.45)';c.shadowBlur=o.sh;c.shadowOffsetY=o.sh*.5;c.shadowOffsetX=o.sh*.25}c.fillStyle=col;c.fillText(s,x,y);c.restore()}
let SANS='"Archivo Black","Montserrat","Inter",sans-serif',SERIF='"Playfair Display","Abril Fatface","Libre Baskerville",Georgia,serif';
const cam=(x,y,z,r,f)=>{c.save();c.translate(W/2,H/2);c.rotate(r);c.scale(z,z);c.translate(-x,-y);f();c.restore()};
function strip(x1,y1,x2,y2,w,col,o){const a=Math.atan2(y2-y1,x2-x1),l=Math.hypot(x2-x1,y2-y1);at(x1,y1,a,1,()=>rr(-w/2,-w/2,l+w,w,w/2-1,col,{amp:.6,step:60,sh:9,seed:w,...o}))}
const pin=(x,y)=>{c.fillStyle='#5b5562';c.beginPath();c.arc(x,y,5.5,0,7);c.fill();c.fillStyle='#d8d4dc';c.beginPath();c.arc(x-1.5,y-1.5,2.4,0,7);c.fill()};
function limb(x,y,a,b,l1,l2,w,col,skin,hand=1){const ex=x+sin(a)*l1,ey=y+cos(a)*l1,hx=ex+sin(a+b)*l2,hy=ey+cos(a+b)*l2;if(hand)E(hx+sin(a+b)*14,hy+cos(a+b)*14,21,23,skin,{sh:7});strip(ex,ey,hx,hy,w*.88,col);strip(x,y,ex,ey,w,col);pin(ex,ey);pin(x,y);return[hx,hy]}
// jointed paper person. origin = waist
function face(o){const {skin,hair,hs='short',look=[0,0],open=1,brow=0,bt=0,mouth='flat',tilt=0}=o;const bl=o.noblink?1:(((T+ (o.ph||0))%3.1)<.12?.1:1),op=open*bl,dk='rgba(40,20,20,.16)';
 at(0,-250,tilt,1,()=>{const y=-85;
 if(hs=='bun'){E(0,y-118,46,42,hair);E(0,y-8,104,108,hair)}if(hs=='bob'){rr(-108,y-100,216,215,80,hair,{amp:1})}if(hs=='curly'){for(let i=0;i<9;i++){const a=PI*1.02+i*PI*.96/8;E(cos(a)*88,y-14+sin(a)*88,38,38,hair,{sh:6})}}
 E(-90,y+6,17,23,skin,{sh:5});E(90,y+6,17,23,skin,{sh:5});
 E(0,y,88,100,skin,{sh:10});
 c.fillStyle='rgba(224,105,80,.22)';for(const q of[-1,1]){c.beginPath();c.ellipse(q*54,y+40,19,13,0,0,7);c.fill()}
 for(const q of[-1,1]){const ex=q*35,ey=y+4;c.save();c.beginPath();c.ellipse(ex,ey,24,Math.max(2,29*op),0,0,7);c.fillStyle='#fffdf6';c.shadowColor='rgba(30,10,10,.35)';c.shadowBlur=5;c.shadowOffsetY=2;c.fill();c.shadowColor='transparent';c.clip();c.fillStyle='#2a2028';c.beginPath();c.arc(ex+look[0]*10,ey+look[1]*12,12.5,0,7);c.fill();c.fillStyle='#fff';c.beginPath();c.arc(ex+look[0]*10+4,ey+look[1]*12-5,4.2,0,7);c.fill();c.restore();
  at(ex,y-42-brow*13,q*bt,1,()=>rr(-25,-6,50,12,5,hair=='#e9e2d6'?'#b9b0a2':hair,{sh:3,amp:.4,edge:.15}))}
 c.fillStyle=dk;path([[0,y+10],[13,y+38],[-9,y+38]]);c.fill();
 c.strokeStyle='#5c2a2a';c.fillStyle='#5c2a2a';c.lineWidth=7;c.lineCap='round';c.beginPath();const my=y+62;
 if(mouth=='smile'){c.arc(0,my-14,26,.35,PI-.35);c.stroke()}else if(mouth=='o'){c.ellipse(0,my+2,12,16,0,0,7);c.fill()}else if(mouth=='frown'){c.arc(0,my+24,26,PI+.5,2*PI-.5);c.stroke()}else if(mouth=='side'){c.moveTo(-18,my+4);c.lineTo(20,my-6);c.stroke()}else{c.moveTo(-18,my);c.lineTo(18,my);c.stroke()}
 if(hs=='bun')paper([...el(0,y-6,94,100,16,PI*1.03,PI*1.97),[60,y-52],[10,y-66],[-40,y-50]],hair,{sh:6,amp:.6,step:99});
 if(hs=='bob')paper([...el(0,y-2,98,104,16,PI,2*PI),[88,y-20],[30,y-62],[-60,y-30]],hair,{sh:6,amp:.6,step:99});
 if(hs=='short')paper([...el(0,y-8,95,101,16,PI*.98,PI*2.02),[74,y-44],[20,y-60],[-30,y-48],[-76,y-40]],hair,{sh:6,amp:.6,step:99});
 if(hs=='curly')for(let i=0;i<6;i++)E(-62+i*25,y-80+Math.abs(i-2.5)*7,24,22,hair,{sh:5});
 if(o.glasses){c.strokeStyle='#2b2530';c.lineWidth=6;for(const q of[-1,1]){c.beginPath();c.ellipse(q*35,y+4,32,34,0,0,7);c.stroke()}c.beginPath();c.moveTo(-5,y);c.lineTo(5,y);c.stroke()}
 })}
function person(x,y,s,o){at(x,y,o.lean||0,s,()=>{const{skin,shirt,pants='#34405c',aL=[-.25,.5],aR=[.25,-.5]}=o,bob=sin(T*2.2+(o.ph||0))*2.5;
 if(o.walk!=null){const w=o.walk;for(const q of[1,-1]){const a=sin(w+(q>0?0:PI))*.5,b=-Math.max(0,cos(w+(q>0?0:PI)))*.7;const ex=q*34+sin(a)*120,ey=-6+cos(a)*120,fx=ex+sin(a+b)*115,fy=ey+cos(a+b)*115;rr(fx-20+(o.dir||1)*12,fy+4,60,26,12,'#2b2530',{sh:5,amp:.5});strip(ex,ey,fx,fy,42,pants);strip(q*34,-6,ex,ey,50,pants);pin(ex,ey)}}
 c.translate(0,bob);
 if(o.backArm!==0)limb(-98,-192,aL[0],aL[1],112,108,46,o.sleeve||shirt,skin);
 rr(-24,-262,48,60,14,skin,{sh:5,amp:.5});
 paper([[-88,14],[88,14],[104,-120],[120,-186],[78,-226],[28,-240],[-28,-240],[-78,-226],[-120,-186],[-104,-120]],shirt,{sh:12,amp:1.2,seed:5});
 paper([[-34,-240],[34,-240],[0,-196]],skin,{sh:0,amp:.5,seed:2});
 if(o.lapel){paper([[-34,-242],[-6,-150],[-60,-196]],o.lapel,{sh:4,seed:3});paper([[34,-242],[6,-150],[60,-196]],o.lapel,{sh:4,seed:4})}
 if(o.badge){R(26,-150,44,56,'#fffaf0',{sh:4});R(36,-142,24,22,skin,{sh:0});c.fillStyle='#2f7f86';c.fillRect(33,-112,30,6)}
 face(o);
 limb(98,-192,aR[0],aR[1],112,108,46,o.sleeve||shirt,skin);
 })}
const CH={maya:{skin:'#b9764f',hair:'#2d2027',hs:'bun',shirt:P.orange,badge:1,ph:.4},ben:{skin:'#f0c3a0',hair:'#8a5a36',hs:'short',shirt:P.teal,glasses:1,ph:1.3},lin:{skin:'#e9b98d',hair:'#1f1c24',hs:'bob',shirt:P.plum,ph:2.2},sam:{skin:'#7a4a33',hair:'#1e191c',hs:'curly',shirt:P.sage,ph:.9},boss:{skin:'#eec1a2',hair:'#e9e2d6',hs:'short',shirt:'#3a4664',lapel:'#53618a',ph:1.7}};
function env(x,y,s,rot=0,op=0){at(x,y,rot,s,()=>{if(op>0)paper([[-120,-70],[120,-70],[0,-70-85*op]],P.cream2,{sh:6,seed:4});R(-120,-70,240,150,P.cream,{sh:16,seed:6});paper([[-120,80],[0,-2],[120,80]],P.white,{sh:5,seed:7});if(op<=0){paper([[-120,-70],[120,-70],[0,26]],P.cream2,{sh:8,seed:8});E(0,14,19,19,P.teal,{sh:5})}})}
function laptopBack(x,y,s,col='#c9ccd4'){at(x,y,0,s,()=>{rr(-125,-165,250,165,14,col,{sh:14,amp:.7});E(0,-84,17,17,'#aab0bd',{sh:0});R(-150,-6,300,16,'#9aa0ae',{sh:6})})}
function cal(x,y,s,wd,mo,d,yr,rot=0,ex){at(x,y,rot,s,()=>{R(-168,-196,336,400,P.cream2,{sh:22,seed:3});R(-164,-192,328,388,P.white,{sh:6,seed:9});R(-164,-192,328,92,P.navy,{sh:4,seed:11});txt(mo,0,-144,46,P.white,{ls:3});if(wd)txt(wd,0,-68,34,P.teal,{ls:3});txt(d,0,40,String(d).length>3?100:170,P.ink);txt(yr,0,158,38,P.grey,{ls:4});for(const q of[-90,90]){strip(q,-214,q,-176,13,'#6b7080',{sh:4})}ex&&ex()})}
function win(x,y,w,h,on,seed){R(x,y,w,h,on?'#ffe9b8':'#5d7488',{sh:0,edge:.3,seed});c.fillStyle='rgba(40,30,30,.18)';c.fillRect(x,y,w,7);c.fillRect(x,y,6,h)}
function bld(x,y,w,h,col,o={}){at(x,y,0,o.s||1,()=>{R(-w/2,-h,w,h,col,{sh:22,pat:o.led?LEDG:null,seed:w});if(o.roof=='flat')R(-w/2-14,-h-18,w+28,26,o.rc||P.navy,{sh:8});if(o.roof=='tri')paper([[-w/2-22,-h+4],[w/2+22,-h+4],[0,-h-w*.36]],o.rc||P.plum,{sh:10});if(o.roof=='dome')paper(el(0,-h+4,w*.42,w*.36,20,PI,2*PI),o.rc||P.teal,{sh:10});const nx=o.nx||4,ny=o.ny||5,ww=w/(nx*1.7),wh=(h-(o.top||90)-120)/(ny*1.55),r=rnd(w+h);for(let j=0;j<ny;j++)for(let i=0;i<nx;i++){const X=-w/2+w*(i+.5)/nx-ww/2,Y=-h+(o.top||90)+j*wh*1.55;win(X,Y,ww,wh,r()<(o.lit??.6),i*7+j)}R(-34,-92,68,92,P.wood2,{sh:5});o.ex&&o.ex()})}
function ground(y,col,seed=2){paper([[-300,y],[500,y-6],[1200,y+5],[2220,y-3],[2220,1500],[-300,1500]],col,{sh:20,seed,amp:3})}
function room(wall,floor,y=760){c.fillStyle=wall;c.fillRect(-400,-300,2800,1700);c.fillStyle=TEX;c.fillRect(-400,-300,2800,1700);ground(y,floor)}
function vig(a=.32){const g=c.createRadialGradient(W/2,H/2,H*.45,W/2,H/2,H*1.08);g.addColorStop(0,'rgba(30,15,25,0)');g.addColorStop(1,`rgba(30,15,25,${a})`);c.fillStyle=g;c.fillRect(0,0,W,H)}
function page(x,y,s,rot,f,w=560,h=720,col=P.white){at(x,y,rot,s,()=>{R(-w/2,-h/2,w,h,col,{sh:26,seed:12});f&&f()})}
const bars=(x,y,ws,col='rgba(43,37,48,.22)',g=40,h=16)=>ws.forEach((w,i)=>{if(!w)return;c.fillStyle=col;c.beginPath();c.roundRect(x,y+i*g,w,h,8);c.fill()});
