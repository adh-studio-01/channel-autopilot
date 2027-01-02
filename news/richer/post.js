const SLX={...SL};const BW=1080,BH=1350;let TOT=9;
const bg=(a,cy=560)=>{c.save();c.translate(-420,cy-540);burst(a);c.restore()};
const foot=(n,d)=>{txt('RICHER EVENTUALLY',60,62,30,P.cream,{al:'left',ls:2});txt(n+' / '+TOT,1020,62,30,P.cream,{al:'right'});if(n<TOT)arrow(930,1295,80,0,YEL,34)};
const money2=(v,y,col,tc,z=230)=>torn(540,y,920,z*1.42,col,9,-.02,()=>txt(v,0,z*.05,fitz(v,z,820,SL),tc,SL));
const fact=(a,b,y=1125)=>torn(540,y,920,200,P.white,12,.006,()=>{txt(a,0,-40,fitz(a,46,840),P.navy);txt(b,0,34,fitz(b,46,840),P.navy)});
const head=(s,k)=>{tg(540,170,1,s,BLK,78,{sl:1,tc:YEL,mw:800});};
const pct=(s,col,x=860,y=905)=>tg(x,y,1,s,col,62,{r:.05});
const you1=()=>txt('YOUR $1,000 BECAME',540,640,44,P.cream,{ls:2});
const obj={
 sp(){[3,5,4,7,8].forEach((n,i)=>stack(260+i*140,560,n*2,62))},
 gold(){const b=(x,y)=>at(x,y,0,1,()=>{paper([[-120,0],[-92,-84],[92,-84],[120,0]],GOLD,{sh:12});paper([[-76,-62],[76,-62],[84,-26],[-84,-26]],GOLD2,{sh:0,step:400});});b(290,570);b(540,570);b(790,570);b(415,482);b(665,482);b(540,394);},
 btc(){at(540,430,-.12,1,()=>{E(0,0,175,175,P.orange,{sh:22});c.strokeStyle='#fffaf0';c.lineWidth=12;c.beginPath();c.arc(0,0,140,0,7);c.stroke();txt('₿',0,10,210,P.white);});c.strokeStyle='#2b2530';c.lineWidth=12;c.lineJoin='round';c.beginPath();[[600,245],[560,330],[615,400],[560,480],[600,560],[575,612]].forEach((p,i)=>i?c.lineTo(...p):c.moveTo(...p));c.stroke()},
 oil(){const b=(x,col)=>at(x,590,0,1,()=>{rr(-105,-290,210,290,26,col,{sh:18});for(const y of[-262,-150,-38])rr(-116,y-12,232,24,10,'#1f2430',{sh:5})});b(300,P.teal);b(780,P.orange);b(540,RED);txt('OIL',540,495,76,P.white);},
 fico(){torn(540,430,640,350,P.white,5,-.02,()=>{const col=['#c8382b','#e07b4f','#f0b92e','#8aa67c','#2f7f86'];for(let i=0;i<5;i++){c.strokeStyle=col[i];c.lineWidth=46;c.beginPath();c.arc(0,110,190,PI+i*PI/5+.02,PI+(i+1)*PI/5-.02);c.stroke()}c.save();c.translate(0,110);c.rotate(-1.25);paper([[-11,0],[11,0],[0,-165]],P.ink,{sh:5,step:400});c.restore();E(0,110,24,24,P.ink,{sh:4})})},
 mrna(){at(540,440,.08,1,()=>{rr(-95,-130,190,290,34,'#dff0f4',{sh:20});rr(-95,10,190,150,30,P.teal,{sh:0});rr(-62,-190,124,66,10,P.grey,{sh:8});rr(-78,-215,156,42,10,P.orange,{sh:6});R(-95,-60,190,110,P.white,{sh:4});txt('mRNA',0,-4,52,P.navy)});for(const[x,y]of[[250,330],[820,300],[280,520],[800,530]])E(x,y,16,16,YEL,{sh:3})}};
const A=[['S&P 500','$1,061','+6%',P.teal,'sp','#31527f','Its weakest year since 2022,','but the fourth up year in a row.'],
['GOLD','$829','−17%',RED2,'gold','#6b3f8c','The “safe” one. It hit a record in','January, then had its worst year since 2013.'],
['BITCOIN','$564','−44%',RED2,'btc','#3b4254','Two losing years in a row.','That had never happened before.'],
['OIL','$1,484','+48%',P.teal,'oil','#c9952c','Its biggest jump since 2021.','You may have met it at the gas pump.'],
['FAIR ISAAC','$354','−65%',RED2,'fico','#8f2432','The company behind the FICO credit score.','Worst S&P 500 stock of 2026.'],
['MODERNA','$8,647','+765%',P.teal,'mrna','#17636b','The vaccine maker.','Best S&P 500 stock of 2026.']];
const SLD=[()=>{bg('#c8382b',820);
  torn(540,215,960,190,P.white,7,-.015,()=>txt('$1,000 IN 2026',0,8,fitz('$1,000 IN 2026',124,860,SL),BLK,SL));
  torn(540,395,900,150,YEL,8,.014,()=>txt('ONE LEFT YOU $354.',0,7,fitz('ONE LEFT YOU $354.',84,800,SL),'#3a2508',SL));
  torn(540,535,900,150,BLK,9,-.01,()=>txt('ONE MADE IT $8,647.',0,7,fitz('ONE MADE IT $8,647.',84,800,SL),YEL,SL));
  const it=[['GOLD',P.navy],['OIL',P.teal],['BITCOIN',P.plum],['STOCKS',P.orange]];
  you(540,1520,1.72,{look:[.1,-.8],brow:1,open:1.25,noblink:1,mouth:'side',aL:[-.35,1.3],aR:[.35,-1.3]});
  [[175,840,-.05],[170,1040,.04],[905,840,.05],[910,1040,-.04]].forEach(([x,y,r],i)=>torn(x,y,270,140,it[i][1],i+3,r,()=>txt(it[i][0],0,5,fitz(it[i][0],56,220),P.white)));
  torn(540,1235,420,120,P.white,5,.02,()=>txt('$1,000',0,6,80,RED2,SL))},
 ...A.map(a=>()=>{bg(a[5],450);head(a[0]);obj[a[4]]();c.globalAlpha=1;txt('YOUR $1,000 BECAME',540,655,46,P.white,{ls:2});money2(a[1],832,YEL,'#3a2508',190);pct(a[2],a[3],850,985);fact(a[6],a[7],1140)}),
 ()=>{bg('#31527f',675);tg(540,165,1,'SAME YEAR. SAME $1,000.',BLK,66,{sl:1,tc:YEL,mw:800});torn(540,700,960,900,P.white,11,.003);
  const r=[...A].sort((a,b)=>+b[1].replace(/\D/g,'')-+a[1].replace(/\D/g,''));
  const x=110+1000/8647*640;r.forEach((a,i)=>{const v=+a[1].replace(/\D/g,''),y=345+i*140;txt(a[0],110,y-36,38,P.navy,{al:'left'});const w=Math.max(18,v/8647*640);R(110,y-8,w,62,v<1000?RED2:a[0]=='MODERNA'?GOLD:P.teal,{sh:5,seed:i+2});txt(a[1],130+Math.max(w,x-110),y+26,48,P.ink,{al:'left',...SL})});
  c.strokeStyle='#22304f';c.setLineDash([9,7]);c.lineWidth=5;for(let i=1;i<6;i++){c.beginPath();c.moveTo(x,331+i*140);c.lineTo(x,405+i*140);c.stroke()}c.setLineDash([]);txt('— — where you started: $1,000',970,1115,28,P.navy,{al:'right'});
  txt('Price change only, Dec 31, 2025 to Dec 31, 2026.',540,1200,30,P.cream)},
 ()=>{bg('#17636b',560);torn(540,265,940,300,P.white,6,-.01,()=>{txt('OWNING ALL 500',0,-58,92,BLK,SL);txt('GOT YOU 6%.',0,56,92,RED2,SL)});
  torn(540,545,880,200,YEL,8,.012,()=>{txt('Picking one got you anywhere',0,-34,46,'#3a2508');txt('from −65% to +765%.',0,36,46,'#3a2508')});
  brad(250,1250,1.15,{look:[.7,-.3],grin:1,aL:[-.3,.3],aR:[1.9,.4]});
  torn(720,835,560,240,BLK,5,.01,()=>{txt('Nobody knew which',0,-50,46,P.white);txt('on January 1.',0,6,46,P.white);txt('Brad says he did.',0,68,46,YEL)});
  txt('Follow @richereventually',720,1035,36,P.white);txt('for a money story every day.',720,1082,36,P.white);
  c.fillStyle='rgba(20,30,36,.92)';c.fillRect(0,1160,1080,190);['Sources: AP, Reuters, Dow Jones Market Data, StockTitan, TokenPost.','S&P 500, gold (Comex), bitcoin (Coinbase), Brent crude. Price only: no dividends,','fees or taxes. Past results don’t predict future ones. Not investment advice.'].forEach((s,i)=>txt(s,540,1205+i*42,fitz(s,25,1000),P.cream,{w:600}))}];
TOT=SLD.length;
window.sl=i=>{T=.9;const k=document.querySelector('canvas');k.width=BW;k.height=BH;c=k.getContext('2d');SLD[i]();if(i<TOT-1)foot(i+1);else{txt('RICHER EVENTUALLY',60,62,30,P.cream,{al:'left',ls:2});txt(TOT+' / '+TOT,1020,62,30,P.cream,{al:'right'})}return k.toDataURL('image/jpeg',.94).slice(23)};
