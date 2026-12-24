'use strict';
(async()=>{
const $=id=>document.getElementById(id),q=new URLSearchParams(location.search);
const lang=(q.get('lang')||q.get('read')||'de').startsWith('de')?'de':'en',de=lang==='de',t=(a,b)=>de?a:b,loc=de?'de-CH':'en-GB';
document.documentElement.lang=loc;
document.querySelectorAll('[data-t]').forEach(el=>el.textContent=el.dataset.t.split('|')[de?0:1].replaceAll('&nbsp;',' '));
const fetchJSON=async name=>{const r=await fetch('v2/'+name+'.json');if(!r.ok)throw Error('data');return r.json()};
const [places,bfs]=await Promise.all([fetchJSON('catalog'),fetchJSON('swiss')]);
const names=new Intl.DisplayNames([loc],{type:'region'}),name=c=>names.of(places[c].iso)||places[c].name;
const countries=Object.keys(places).sort((a,b)=>name(a).localeCompare(name(b),loc));
const valid=c=>Object.hasOwn(places,c),years=[2030,2050,2070,2100],hot=['2020–2039','2040–2059','2060–2079','2080–2099'],water=['2021–2040','2041–2060','2061–2080','2081–2100'],stops=[1950,2000,2025,2030,2050,2070,2100];
let c=[q.get('country'),q.get('heatCountry'),q.get('waterCountry'),q.get('foodCountry')].find(valid)||'CHE';
let c2=valid(q.get('compare'))&&q.get('compare')!==c?q.get('compare'):null;
let year=Math.min(2100,Math.max(1950,parseInt(q.get('year'))||2050)),ssp=['126','370','585'].includes(q.get('ssp'))?q.get('ssp'):'370';
let level=q.get('band')==='95'?95:80,detail=Math.max(0,['population','heat','water','food'].indexOf(q.get('module'))),crop=Math.max(0,['wheat','maize','rice','soy'].indexOf(q.get('crop'))),flow=Math.max(0,['annual','low','dry'].indexOf(q.get('flow')));
let refreshKey,swissKey;
let busy=0,globe,playID,swissYear=2050,mode,frameID,noticeID;
const formats=Array.from({length:5},(_,n)=>new Intl.NumberFormat(loc,{minimumFractionDigits:n,maximumFractionDigits:n}));
const db={},fmt=(x,n=2)=>Number.isFinite(x)?formats[n].format(x):'—',signed=(x,n=2)=>(x>0?'+':'')+fmt(x,n),frac=x=>x<1e6?fmt(x,0):x>=1e9?fmt(x/1e9,2)+t(' Mrd.',' bn'):fmt(x/1e6,2)+t(' Mio.',' M');
const esc=s=>String(s).replaceAll('&','&amp;').replaceAll('<','&lt;').replaceAll('>','&gt;').replaceAll('"','&quot;');
const teal='#83f1dc',blue='#92c8f7',gold='#ffc47b',violet='#c0b2ff',grey='#a6becf',tones=[teal,gold,blue,'#b5db9a'];
const data=c=>db[c],pop=(c,y=year)=>data(c).p[y-1950],bounds=(c,y)=>data(c).u?.[y-2025],index=()=>year<2020?-1:year<2040?0:year<2060?1:year<2080?2:3;
const nearest=(v,ls)=>ls.reduce((a,b)=>Math.abs(v-a)<=Math.abs(v-b)?a:b);
const say=v=>{clearTimeout(noticeID);$('toast').textContent=v;noticeID=setTimeout(()=>$('toast').textContent='',3200)};
const title=(el,text)=>{el.title=text;el.setAttribute('aria-label',text)};
function url(){
 const u=new URL(location.href);u.search='';u.hash='';
 if(c!=='CHE')u.searchParams.set('country',c);
 if(year!==2050)u.searchParams.set('year',year);
 if(c2)u.searchParams.set('compare',c2);
 if(ssp!=='370')u.searchParams.set('ssp',ssp);
 if(level===95)u.searchParams.set('band',95);
 if(detail)u.searchParams.set('module',['population','heat','water','food'][detail]);
 if(crop)u.searchParams.set('crop',['wheat','maize','rice','soy'][crop]);
 if(flow)u.searchParams.set('flow',['annual','low','dry'][flow]);
 if(!de)u.searchParams.set('lang','en');return u;
}
function sync(){let u=url();u.hash=location.hash;if(u.href!==location.href)history.replaceState(null,'',u);
 $('lab').href='?classic=1&read='+lang+'&country='+(data(c).u?c:'CHE')+'&year='+year+['heatCountry','waterCountry','foodCountry','compoundCountry','systemsCountry','analysisCountry','concurrenceCountrySelect'].map(k=>'&'+k+'='+c).join('')+(c2?'&waterCompareCountry='+c2+'&foodCompareCountry='+c2:'');
}
const getProfile=async iso=>{if(!db[iso]){let d=await fetchJSON('profiles/'+iso);if(d.p.length!==151||!d.i)throw Error('profile');db[iso]=d}};
async function choose(a,b){
 pause();const r=++busy;
 if(a===b)b=null;
 try{await Promise.all([getProfile(a),b&&getProfile(b)])}catch{if(r===busy)say(t('Profil nicht verfügbar. Bisherige Auswahl bleibt bestehen.','Profile unavailable. Selection retained.'));return}
 if(r!==busy)return;c=a;c2=b;renderAll();
}
const plotLine=(points,col,stroke=2,dash='')=>'<polyline points="'+points.join(' ')+'" fill="none" stroke="'+col+'" stroke-width="'+stroke+'" stroke-linecap="round" stroke-linejoin="round" '+(dash?'stroke-dasharray="'+dash+'"':'')+'/>';
const dot=(x,y,col,r=4)=>'<circle cx="'+x+'" cy="'+y+'" r="'+r+'" fill="'+col+'" stroke="#0a1b29" stroke-width="1.8"/>';
const label=(x,y,s,anchor='start',col=grey,size=12)=>'<text x="'+x+'" y="'+y+'" fill="'+col+'" text-anchor="'+anchor+'" font-size="'+size+'" font-family="Segoe UI,system-ui,sans-serif">'+esc(s)+'</text>';
const segment=(id,choices,chosen,click)=>{const el=$(id);el.innerHTML=choices.map(k=>'<button type="button" aria-pressed="'+(chosen===k)+'">'+k+'</button>').join('');[...el.children].forEach((b,i)=>b.onclick=()=>click(choices[i]))};
let cursorX=0,cursorW=1;
function chart(){
 const plot=$('plot'),W=Math.floor(plot.clientWidth),H=plot.clientHeight;if(!W||!data(c))return;
 const small=W<478,a=data(c),u=a.u||[],values=[...a.p,...(c2?data(c2).p:[]),...u.flat()];
 const lo=Math.min(...values),maxVal=Math.max(...values);
 const tickRaw=(maxVal-lo)/3.5,power=10**Math.floor(Math.log10(tickRaw)),step=([1,1.25,1.5,2,2.5,3,4,5,6,8,10].find(v=>v*power>=tickRaw)||10)*power;
 const base=Math.max(0,Math.floor(lo/step)*step),hi=Math.ceil(maxVal/step)*step,n=Math.round((hi-base)/step);
 const factor=hi>=1e9?1e9:hi>=1e6?1e6:1000;
 const suffix=factor===1e9?t(' Mrd.',' bn'):factor===1e6?t(' Mio.',' M'):t(' Tsd.',' k');
 const pad=small?44:51,top=24,end=H-28,wide=W-pad-10;
 plot.setAttribute('viewBox','0 0 '+W+' '+H);
 cursorX=pad;cursorW=wide;
 const x=y=>pad+(y-1950)/150*wide,Y=v=>end-(v-base)/(hi-base)*(end-top);
 let s='<defs><linearGradient id="area" x1="0" x2="0" y1="0" y2="1"><stop stop-color="#76e8db" stop-opacity=".18"/><stop offset="1" stop-color="#76e8db" stop-opacity="0"/></linearGradient></defs>';
 for(let i=0;i<=n;i++){let v=base+step*i; s+=plotLine([pad+','+Y(v),(W-9)+','+Y(v)],'#304458',1,'3 5')+label(pad-9,Y(v)+4,fmt(v/factor,Number.isInteger(v/factor)?0:step/factor<.1?3:Math.abs(v*10/factor-Math.round(v*10/factor))<.001?1:2),'end',grey,12)}
 s+=label(pad-7,12,suffix.trim(),'end',grey,11);
 for(const k of (small?[1950,2000,2050,2100]:[1950,1975,2000,2025,2050,2075,2100]))s+=label(x(k),H-5,k,k===2100?'end':k===1950?'start':'middle');
 const pts=(a,lo,hi)=>a.p.slice(lo-1950,hi-1949).map((v,i)=>x(i+lo)+','+Y(v));
 const xy=pts(a,1950,2100);
 s+='<polygon fill="url(#area)" points="'+xy.join(' ')+' '+x(2100)+','+end+' '+pad+','+end+'"/>';
 if(u.length){
  for(const [k,opacity] of [[0,.079],[1,.19]]){
   const band=u.map((row,i)=>x(i+2025)+','+Y(row[k])).concat(u.map((row,i)=>x(i+2025)+','+Y(row[3-k])).reverse());
   s+='<polygon fill="'+teal+'" opacity="'+(level==95&&k===0?.19:opacity)+'" points="'+band.join(' ')+'"/>';
  }
 }
 s+=plotLine([x(2024)+','+top,x(2024)+','+end],'#718798',1,'3 4');
 s+=plotLine(pts(a,1950,2024),blue,2.35)+plotLine(pts(a,2024,2100),teal,2.4);
 if(c2)s+=plotLine(pts(data(c2),1950,2100),violet,2,'5 4');
 plot.innerHTML=s+'<g id="cursor"></g>';
 $('legend').innerHTML='<span><i style="--color:'+blue+'"></i>'+t('Schätzung','Estimate')+'</span><span><i style="--color:'+teal+'"></i>'+t('UN-Projektion','UN projection')+'</span>'+(u.length?'<button id="band"><i class="band"></i>'+t(level+'-%-Intervall',level+'% interval')+' ⇄</button>':'')+(c2?'<span><i style="--color:'+violet+'"></i>'+esc(name(c2))+'</span>':'');
 if($('band')){title($('band'),t('Zwischen 80 und 95 Prozent wechseln','Toggle 80% and 95%'));$('band').onclick=()=>{level=level===80?95:80;chart();refresh();$('band').focus({preventScroll:true})}}
 const cursor=()=>{const X=x(year),y=Y(pop(c)),tx=Math.max(pad+22,Math.min(W-28,X));
 $('cursor').innerHTML=plotLine([X+','+top,X+','+end],gold,1.2,'3 3')+'<circle cx="'+X+'" cy="'+y+'" r="10" fill="'+teal+'" opacity=".16"/>'+dot(X,y,year<2024?blue:teal,5.5)+(c2?dot(X,Y(pop(c2)),violet,4):'')+label(tx,12,year,'middle',gold,12);
 plot.setAttribute('aria-label',name(c)+' '+year+' · '+frac(pop(c))+(c2?' / '+name(c2)+' '+frac(pop(c2)):''));
 };
 plot.cursor=cursor;cursor();
}
function display(){
 const v=pop(c),r=bounds(c,year),m=level===80?1:0;
 $('year').value=year;$('yearNum').textContent=$('stamp').textContent=year;
 $('pop').textContent=v>=1e9?fmt(v/1e9):v>=1e6?fmt(v/1e6):fmt(v,0);
 $('tag').querySelector('em').textContent=frac(v);$('tag').querySelector('b').textContent=c+' · '+year;
 $('unit').textContent=v>=1e9?t('Mrd.','bn'):v>=1e6?t('Mio.','M'):'';
 $('popLabel').textContent=t('Bevölkerung am 1. Januar','Population on 1 January')+' · '+(year<2024?t('Schätzung','estimate'):r?t('UN-Median','UN median'):t('UN-Mittelvariante','UN medium'));
 $('interval').textContent=r?(level+t(' %: ','%: ')+frac(r[m])+' – '+frac(r[3-m])):year<2024?t('Historische Schätzung der UNO','Historical UN estimate'):t('Kein Intervall im Datensatz','No interval in dataset');
 const peer=$('peer');peer.hidden=c!=='CHE';peer.textContent=(year<2025||year>2055)?t('BFS 2025–2055','FSO 2025–2055')+' ↓':t('BFS-Referenz','FSO reference')+'  ·  '+frac(bfs.mid[year-2025])+' ↓';
 $('compNum').textContent=c2?frac(pop(c2)):'';
 $('plot').cursor?.();[...$('jumps').children].forEach((b,i)=>b.setAttribute('aria-pressed',String(stops[i]===year)));
}
const icon=(k)=>'<svg viewBox="0 0 24 24" aria-hidden="true">'+[
'<circle cx="10" cy="7" r="3"/><path d="M3 20v-2a7 5 0 0 1 14 0v2M16 4a3 3 0 0 1 0 6m3 4q3 1 3 5"/>',
'<circle cx="12" cy="12" r="5"/><path d="M12 1v3m0 16v3M1 12h3m16 0h3M4 4l2 2m12 12 2 2M20 4l-2 2M6 18l-2 2"/>',
'<path d="M12 2Q5 11 5 14a7 7 0 0 0 14 0q0-3-7-12Zm-3 13q.4 2 3 3"/>',
'<path d="M12 22V8m0 10Q4 18 4 11q8 0 8 7Zm0-5q8 0 8-7-8 0-8 7Zm0-4Q6 4 11 1q5 4 1 8Z"/>'][k]+'</svg>';
const heads=[t('Bevölkerung','Population'),t('Hitze','Heat'),t('Wasser','Water'),t('Ernte','Crops')],plants=t(['Weizen','Mais','Reis','Soja'],['Wheat','Maize','Rice','Soy']),flows=t(['Jahresabfluss','Niedrigwasser','Trockenzeit'],['Annual runoff','Low flow','Dry season']);
const paths={'126':t('Niedrige Emissionen','Low emissions'),'370':t('Hohe Emissionen','High emissions'),'585':t('Sehr hohe Emissionen','Very high emissions')};
const metric=(code,k,i,scenario=ssp)=>data(code).i['ssp'+scenario]?.[i]?.[[0,0,1+flow,4+crop][k]];
const showVal=(k,x)=>x==null?'—':k===0?frac(x):k===1?fmt(x)+t(' Tage',' days'):signed(x)+' %';
const val=(code,k,i)=>k===0?pop(code,years[i]):metric(code,k,i)?.[1];
function spark(k,code){
 const values=years.map((_,i)=>val(code,k,i)),low=Math.min(...values.filter(Number.isFinite)),high=Math.max(...values.filter(Number.isFinite));
 if(!Number.isFinite(high))return '';
 const y=v=>high===low?21:37-(v-low)/(high-low)*29,x=i=>9+i*60;
 let s=plotLine(['9,39','189,39'],'#294057',1);
 values.forEach((v,i)=>{if(!Number.isFinite(v))return;
 if(i&&Number.isFinite(values[i-1]))s+=plotLine([x(i-1)+','+y(values[i-1]),x(i)+','+y(v)],tones[k],1.8);
 s+=dot(x(i),y(v),i===(k===0?years.indexOf(year):index())?gold:tones[k],i===(k===0?years.indexOf(year):index())?5:3.4)});
 return '<svg class="spark" viewBox="0 0 198 46" aria-hidden="true">'+s+'</svg>';
}
function table(head,rows,active=-1){
 const cell=(x,i)=>'<td data-label="'+esc(head[i])+'">'+x+'</td>';return '<table><thead><tr>'+head.map(h=>'<th scope="col">'+h+'</th>').join('')+'</tr></thead><tbody>'+rows.map((r,i)=>'<tr class="'+(i===active?'sel':'')+'">'+r.map(cell).join('')+'</tr>').join('')+'</tbody></table>';
}
const labelOf=k=>[t('1. Januar','1 January')+' '+year,t('Mindestens 35 °C · pro Jahr','At least 35 °C · per year'),flows[flow],plants[crop]+t(' · ohne Bewässerung',' · rainfed')][k];
const cardValue=(code,k)=>k===0?pop(code):index()<0?null:val(code,k,index());
function cards(){
 const idx=index();
 $('question').textContent=name(c)+(c2?' & '+name(c2):'')+' · '+year;
 $('window').textContent=idx<0?t('Historische Bevölkerungsschätzung. Die Klimaszenarien beginnen im Zeitfenster ab 2020.','Historical population estimate. Climate scenarios begin in the window starting in 2020.'):paths[ssp]+t('. Hitze ','. Heat ')+hot[idx]+t(', Abfluss und Ernte ',', runoff and yields ')+water[idx]+t('. Die Bevölkerungsreihe bleibt unabhängig vom Emissionspfad.','. The population series is independent of this emissions pathway.');
 $('cards').innerHTML=heads.map((s,k)=>'<button class="card" style="--tone:'+tones[k]+'" aria-controls="detail" aria-pressed="'+(k===detail)+'"><strong>'+icon(k)+s+'<span data-arrow>↘</span></strong><span class="big">'+showVal(k,cardValue(c,k))+'</span><small>'+labelOf(k)+'</small>'+(c2?'<small class="compare">'+c2+' · '+showVal(k,cardValue(c2,k))+'</small>':'')+spark(k,c)+'</button>').join('');
 [...$('cards').children].forEach((b,i)=>b.onclick=()=>{detail=i;cards();explain();sync();$('cards').children[i].focus({preventScroll:true});$('detail').scrollIntoView({block:'nearest'})});
}
function explain(){
 let k=detail;
 const heading=t(['Wie sich die Bevölkerung entwickelt','Wie oft es mindestens 35 °C heiss wird','Wie sich der Abfluss verändert','Wie sich der Ertrag verändert'],['Population over time','Days reaching 35°C or more','Change in runoff','Change in crop yield'])[k];
 const note=t([
 'Die UNO schätzt die Bevölkerung jeweils für den 1. Januar. Für die Zukunft zeigt die Linie die mittlere Variante. Die beiden Bänder stehen für 80 und 95 % der modellierten Verteilung, soweit verfügbar.',
 'Die Werte zeigen das räumliche Landesmittel. In einer heissen Stadt können deutlich mehr solcher Tage auftreten. Ein Bruchteil eines Tages ergibt sich aus der Mittelung über Orte und Jahre.',
 ['Gemeint ist der gesamte modellierte Wasserabfluss. Er sagt wenig darüber aus, wie viel Trinkwasser vor Ort verfügbar ist.','Das 10. Perzentil der monatlichen Abflüsse beschreibt wasserarme Monate.','Für jede Rasterzelle zählt der trockenste Zeitraum von drei aufeinanderfolgenden Monaten.'][flow]+' Die Prozentwerte beziehen sich auf 1995–2014.',
 'Modellierter Ertrag pro Fläche ohne zusätzliche Bewässerung im Vergleich zu 1995–2014. Die Simulation sagt weder die Anbaufläche noch die Versorgung der Bevölkerung voraus.'],
 ['UN population on 1 January. The central projection follows the medium variant. Shaded bands represent 80% and 95% of the modelled distribution where available.',
 'A national spatial average. Cities may experience many more such days. Fractions arise from averaging over locations and years.',
 ['Modelled total runoff is different from locally available drinking water.','The 10th percentile of monthly runoff describes low-flow months.','The driest three consecutive months are evaluated for each grid cell.'][flow]+' Changes are relative to 1995–2014.',
 'Simulated yield per unit area under rainfed conditions compared with 1995–2014. This does not predict cultivated area or food security.'])[k];
 const opt=k===3?plants:k===2?flows:null;
 const single=(country)=>{
 const rows=years.map((y,j)=>{let a=k?metric(country,k,j):bounds(country,y);const n=k===0?level===80?1:0:0;
 return [k===0?y:k===1?hot[j]:water[j],showVal(k,val(country,k,j)),a?(k===0?frac(a[n])+' – '+frac(a[3-n]):fmt(a[0])+' … '+fmt(a[2])+(k===1?'':' %')):'—',...(k>1?[a?.[3]??'—']:[])]});
 return '<div><h3>'+esc(name(country))+'</h3>'+table([k===0?t('Jahr','Year'):t('Zeitraum','Window'),k===0?'UN':t('Median','Median'),k===0?level+' %':'P10 – P90',...(k>1?['n']:[])],rows,years.indexOf(year)>=0||k!==0?index():-1)+'</div>'};
 $('detail').innerHTML='<div class="titleline"><h3>'+heading+'</h3>'+(opt?'<select id="sub" aria-label="'+heads[k]+'">'+opt.map((s,i)=>'<option value="'+i+'" '+(i===(k===2?flow:crop)?'selected':'')+'>'+s+'</option>').join('')+'</select>':'')+'</div><div class="split">'+single(c)+(c2?single(c2):'<div><p>'+note+'</p></div>')+'</div>'+(c2?'<p>'+note+'</p>':'')+'<p>'+t('Die kleinen Kurven zeigen die vier Vergleichszeiträume von 2030 bis 2100. Jede hat eine eigene Skala. Ein Strich bedeutet, dass kein Wert vorliegt.','Mini charts connect four model horizons. Each has its own scale. A dash means no data.')+(k?t(' P10–P90 zeigt die Modellstreuung. Falls angegeben, zählt n die Modellläufe.',' P10–P90 shows model spread. Where present, n counts model runs.'):'')+'</p>';
 if(opt)$('sub').onchange=e=>{if(k===2)flow=+e.target.value;else crop=+e.target.value;cards();explain();sync();$('sub').focus({preventScroll:true})};
}
function swiss(){
 $('swiss').hidden=c!=='CHE'&&c2!=='CHE';if($('swiss').hidden)return;
 const y=bfs.years.indexOf(swissYear),v=bfs.mid[y],u=pop('CHE',swissYear);
 $('bfsIntro').textContent=t('Das Bundesamt für Statistik (BFS) rechnet im Referenzszenario am 1. Januar '+swissYear+' mit '+frac(v)+' Menschen. Die UNO kommt für denselben Tag auf '+frac(u)+' Menschen.','On 1 January '+swissYear+', the Swiss Federal Statistical Office (FSO) reference scenario gives '+frac(v)+' people. The UN projects '+frac(u)+' for the same date.');
 $('bfsTicks').innerHTML='<label for="swYear">'+t('BFS-Jahr','FSO year')+'</label><select id="swYear">'+bfs.years.map(yr=>'<option '+(yr===swissYear?'selected':'')+'>'+yr+'</option>').join('')+'</select>';
 $('swYear').onchange=ev=>{setYear(ev.target.value);$('swYear').focus({preventScroll:true})};
 const [births,deaths,imm,em]=bfs.drivers[y];
 const drivers=t('Für '+swissYear+' rechnet das BFS im Referenzszenario mit einem Wanderungssaldo von '+signed(imm-em,0)+' Personen. Die Differenz zwischen Geburten und Todesfällen beträgt '+signed(births-deaths,0)+'.','The FSO reference scenario assumes net migration of '+signed(imm-em,0)+' people in '+swissYear+'. Births minus deaths equal '+signed(births-deaths,0)+'.');
 let rows=[[t('Hoch','High'),'high',gold],[t('Referenz','Reference'),'mid',teal],[t('Tief','Low'),'low',blue],['UN','un',violet]];
 $('bfsTable').innerHTML=table([t('1. Januar','1 January')+' '+swissYear,t('Personen','People')],rows.map(([k,s,color])=>['<i class="mark" style="background:'+color+'"></i>'+k,fmt(s==='un'?u:bfs[s][y],0)]));
 const x=j=>44+j*14,Y=count=>207-((count/1e6)-8.75)*60;
 let svg='';
 for(let m=9;m<=11;m++){svg+=plotLine(['44,'+Y(m*1e6),'464,'+Y(m*1e6)],'#354d61',1,'2 4')+label(31,Y(m*1e6)+4,m,'end',grey,14)}
 svg+=label(10,16,t('Mio.','M'),'start',grey,13);
 for(let i=0;i<=30;i+=5)svg+=label(x(i),230,bfs.years[i],'middle',i===y?teal:grey,15);
 svg+=plotLine([x(y)+',23',x(y)+',210'],grey,1,'3 4');
 for(const [,s,color] of rows){
 const counts=s==='un'?bfs.years.map(a=>pop('CHE',a)):bfs[s];
 svg+=plotLine(counts.map((n,i)=>x(i)+','+Y(n)),color,2.4,s==='un'?'6 5':'');
 svg+=counts.map((n,i)=>i===y||i%5===0?dot(x(i),Y(n),color,i===y?6:3.5):'').join('');
 }
 $('swissPlot').innerHTML=svg;title($('swissPlot'),$('bfsIntro').textContent);
 $('basis').textContent=drivers+' '+(year===swissYear?'':t('Nächstes verfügbares BFS-Jahr: ','Nearest FSO reference year: ')+swissYear+'. ')+t('Die drei BFS-Szenarien sind mögliche Entwicklungen ohne zugeordnete Wahrscheinlichkeiten. BFS und UNO definieren die Bevölkerung unterschiedlich und verwenden verschiedene Datenstände.','The three FSO scenarios do not carry probabilities. FSO and UN definitions and base data differ.');
}
function check(){
 const ch=c==='CHE'||c2==='CHE';
 $('checkTitle').textContent=t('Was traf tatsächlich ein?','How did projections hold up?');
 let html='';
 if(ch){
 html='<p>'+t('Ende 2025 lebten in der Schweiz rund 69’000 Menschen mehr, als das BFS fünf Jahre zuvor im Referenzszenario erwartet hatte. Die Ausgabe von 2025 lag noch rund 17’000 Personen unter dem später erfassten Bestand.','By the end of 2025 Switzerland had about 69,000 more permanent residents than the 2020 FSO reference scenario projected. The 2025 scenario was about 17,000 below the subsequent count.')+'</p>';
 html+='<div class="scroll">'+table(t(['BFS-Ausgabe','Jahresende','Szenario','Ergebnis','Abweichung'],['FSO release','Year-end','Scenario','Observed','Difference']),bfs.check.map(([v,y,p,a])=>[v,y,fmt(p,0),fmt(a,0),signed((p/a-1)*100,2)+' %']))+'</div>';
 html+='<p>'+t('Die Abweichung entspricht der Differenz zwischen Szenario und Ergebnis in Prozent des tatsächlichen Bestands. Für Ende 2024 zählt der Anfangsbestand vom 1. Januar 2025. Aus vier Vergleichen lässt sich keine allgemeine Fehlerquote ableiten.','Differences are shown as a percentage of the observed count. End of 2024 corresponds to the opening stock on 1 January 2025. Four checks do not establish an overall error rate.')+'</p>';
 }
 const trend=d=>{
 const rows=data(d).back;
 return '<div><h3>'+esc(name(d))+'</h3>'+(rows?table(t(['Juli','UN 2019','UN 2024','Differenz'],['July','UN 2019','UN 2024','Difference']),rows.map(([y,p,a])=>[y,frac(p),frac(a),signed(100*(p/a-1),2)+' %'])):'<p>'+t('Für dieses Gebiet fehlt ein geografisch vergleichbarer Datensatz von 2019.','No comparable 2019 geography for this territory.')+'</p>')+'</div>';
 };
 const note='<p>'+t('Die UNO veröffentlichte 2019 eine Projektion für die Jahresmitte 2020 bis 2023. Die Ausgabe von 2024 enthält dafür rückblickende Schätzungen. Beide Reihen beziehen sich auf den 1. Juli. Auch Datenrevisionen wirken sich auf die Differenz aus. Dieser Vergleich ersetzt keine Volkszählung.','The 2019 UN edition projected mid-year values for 2020–2023. The 2024 edition gives retrospective estimates for those dates. Both use 1 July. Data revisions can affect differences. This comparison cannot replace a census.')+'</p>';
 const both='<div class="split">'+trend(c)+(c2?trend(c2):note)+'</div>'+(c2?note:'');
 $('history').innerHTML=html+(ch?'<details><summary>'+t('Internationaler Vergleich der UN-Ausgaben 2019 und 2024','Compare UN editions for 2019 and 2024')+'</summary>'+both+'</details>':both);
}
function sources(){
 const asOf=new Intl.DateTimeFormat(loc,{dateStyle:'long',timeZone:'UTC'}).format(new Date(data(c).heatAsOf+'T00:00:00Z'));
 const link=(href,text)=>'<a rel="noopener noreferrer" target="_blank" href="'+href+'">'+text+' ↗</a>';
 const bfsLink=(id,page)=>'https://dam-api.bfs.admin.ch/hub/api/dam/assets/'+id+'/master#page='+page;
 const groups=[
 [t('Bevölkerung · Vereinte Nationen','Population · United Nations'),t('237 Länder und Gebiete. Stichtag ist der 1. Januar. Bis 2023 zeigen wir historische Schätzungen, ab 2024 die mittlere Projektion. Für zwölf Länder enthalten die lokalen Daten ab 2025 auch Prognoseintervalle. Die Schaltfläche in der Legende wechselt zwischen 80 und 95 %.','237 countries and territories. Values refer to 1 January. Estimates run through 2023, followed by the medium projection. For twelve countries the dataset also includes prediction intervals starting in 2025. Use the legend to switch between 80% and 95%.'),link('https://population.un.org/wpp/','World Population Prospects 2024')+' · '+link('https://github.com/PPgp/wpp2024','PPgp/wpp2024')],
 [t('Rückvergleich · UN 2019 und 2024','Historical check · UN 2019 and 2024'),t('Vergleich für 233 Gebiete mit übereinstimmender Gebietskennung. Basis ist die mittlere Variante 2019 aus einer archivierten CSV-Kopie. Stichproben für die Schweiz, Deutschland und die Welt stimmen mit den gerundeten Originaltabellen für 2020 überein.','Comparison across 233 matching territories using the 2019 medium variant from an archived CSV copy. Sample values for Switzerland, Germany and the world match the rounded original tables for 2020.'),link('https://population.un.org/wpp/assets/Files/WPP2019_Volume-I_Comprehensive-Tables.pdf','UN 2019')+' · '+link('https://github.com/Suchisrit/dataviz-for-mental-health/blob/master/WPP2019_TotalPopulationBySex.csv','CSV')],
 [t('Schweiz · BFS und STATPOP','Switzerland · FSO and STATPOP'),t('Ständige Wohnbevölkerung. Die Jahresreihen 2025–2055 beziehen sich auf den 1. Januar. Für den Rückblick vergleichen wir die Jahresendwerte aus der BFS-Tabelle TA1 von 2020 und der Szenarientabelle von 2025 mit der demografischen Bilanz (STATPOP).','Permanent residents. Annual 2025–2055 series use 1 January. The retrospective compares year-end values from FSO table TA1 of 2020 and the 2025 scenarios table with the demographic balance (STATPOP).'),link(bfsLink(34687099,33),'BFS 2025')+' · '+link(bfsLink(14963221,72),'BFS 2020')+' · '+link('https://www.pxweb.bfs.admin.ch/pxweb/de/px-x-0102020000_101/px-x-0102020000_101/px-x-0102020000_101.px/','STATPOP')+' · '+link('https://www.pxweb.bfs.admin.ch/pxweb/de/px-x-0104000000_101/px-x-0104000000_101/px-x-0104000000_101.px/',t('Jahreswerte','Annual data'))],
 [t('Hitze · Weltbank','Heat · World Bank'),t('Tägliches Maximum ab 35 °C, als Landesmittel in Tagen pro Jahr. Die vier Zeitfenster von 2020 bis 2099 umfassen je zwanzig Jahre. Die räumliche Mittelung verdeckt lokale Extreme.','Country mean days per year with maximum temperature at least 35°C. The four 20-year periods cover 2020 to 2099. Spatial averages hide local extremes.'),link('https://climateknowledgeportal.worldbank.org/','World Bank CCKP · CMIP6 · CC BY 4.0')],
 [t('Abfluss und Ernte · ISIMIP3b','Runoff and yields · ISIMIP3b'),t('Relative Änderung zum Mittel von 1995–2014. Klimazeiträume von 2021 bis 2100. Die Auswahl folgt den vier Zeitfenstern der Hitzedaten. Abfluss und Ertrag sind um ein Jahr versetzt. Die zeitliche Zuordnung beruht auf dem nächsten Vergleichszeitraum. Für das Jahr 2100 endet das Hitzefenster bereits 2099. Die Anzahl der Modellläufe kann nach Kultur und Land variieren.','Relative change from 1995–2014. Climate windows run from 2021 to 2100. Selection follows the four heat windows. Runoff and crop periods are offset by one year. For 2100 the heat period ends in 2099. The number of model runs can vary by crop and country.'),link('https://doi.org/10.48364/ISIMIP.230418.10',t('Wasser','Water'))+' · '+link('https://doi.org/10.48364/ISIMIP.723340.2',t('Landwirtschaft','Agriculture'))],
 [t('Globus und Datenstand','Globe and data editions'),t('Die Landesgrenzen sind generalisiert, die Markierungen dienen der Orientierung. Kleine Gebiete lassen sich über die Länderauswahl öffnen. Das Nachtbild dient der Orientierung und zeigt keine simulierte Zukunft. UN und ISIMIP wurden im August 2026 aufbereitet. Die Hitzedaten wurden am '+asOf+' abgerufen.','Boundaries and markers are approximate. Use the country list for small territories. Night lights provide geographical context and do not depict the projected year. UN and ISIMIP were prepared in August 2026. Heat data were retrieved on '+asOf+'.'),link('https://www.naturalearthdata.com/','Natural Earth')+' · '+link('https://science.nasa.gov/earth/earth-observatory/earth-at-night/','NASA Earth Observatory')]];
 $('sourceRows').innerHTML=groups.map(([k,p,l])=>'<details><summary>'+k+'</summary><p>'+p+'</p>'+l+'</details>').join('');
}
function exportCSV(){
 let rows=[['iso3','population_jan1_year','population_persons','UN_WPP2024_series','p80low','p80high','p95low','p95high','ssp_impact_only','heat_period','hd35_days_per_year_p50','isimip_window','runoff_indicator','runoff_percent_p50','rainfed_crop','yield_percent_p50','baseline']];
 for(const k of [c,c2].filter(Boolean))for(let y=1950;y<=2100;y++){
  let a=bounds(k,y),i=years.indexOf(y);
  rows.push([k,y,pop(k,y),y<2024?'estimate':'medium',a?.[1],a?.[2],a?.[0],a?.[3],...(i<0?Array(9).fill(''):['ssp'+ssp,hot[i],val(k,1,i),water[i],['annual','lowflow','dryseason'][flow],val(k,2,i),['wheat','maize','rice','soy'][crop],val(k,3,i),'1995-2014'])]);
 }
 const a=document.createElement('a');a.download='human-futures-'+[c,c2].filter(Boolean).join('-')+'.csv';a.href=URL.createObjectURL(new Blob([rows.map(x=>x.join(',')).join('\r\n')],{type:'text/csv;charset=utf-8'}));a.click();setTimeout(()=>URL.revokeObjectURL(a.href),3000);
}
function refresh(commit=true){
 display();
 const key=[c,c2,level,detail,index(),ssp,crop,flow,years.indexOf(year)].join('-');
 if(key!==refreshKey){
   cards();explain();refreshKey=key;
 }else{
   $('question').textContent=name(c)+(c2?' & '+name(c2):'')+' · '+year;
   const popCard=$('cards').firstElementChild;
   popCard.querySelector('.big').textContent=frac(pop(c));
   popCard.querySelector('small').textContent=labelOf(0);
   if(c2)popCard.querySelector('.compare').textContent=c2+' · '+frac(pop(c2));
 }
 swissYear=nearest(year,bfs.years);
 const keyCH=[c,c2,swissYear,year===swissYear].join('-');
 if(keyCH!==swissKey){swiss();swissKey=keyCH}
 if(commit)sync()
}
function renderAll(){
 $('name').textContent=name(c);$('clear').hidden=!c2;$('add').textContent=c2?t('Vergleich · ','Compare · ')+name(c2)+' ⌄':t('＋ Land vergleichen','＋ Compare countries');
 $('code').textContent=name(c)+' · '+c;
 $('coord').textContent=places[c].xy.map((v,i)=>fmt(Math.abs(v))+'° '+(i?(v<0?'W':t('O','E')):(v<0?'S':'N'))).join('   ');
 $('ssp').value=ssp;
 $('lab').textContent=t('Weitere Analysen öffnen','More analyses')+' ↗';$('lab').hidden=!data(c).u;
 chart();check();refresh();globe?.(c,c2);document.title=name(c)+' · Human Futures 2.0 | Sebastien Spiess'
}
function setYear(y){pause();year=+y;refresh()}
function pause(){
 clearInterval(playID);playID=null;
 $('play').innerHTML='<svg viewBox="0 0 24 24"><path d="M6 4 20 12 6 20Z"/></svg>';title($('play'),t('Zeitreise starten','Play timeline'))
}
$('play').onclick=()=>{
 if(playID){pause();refresh();return}
 if(year===2100)year=1950;
 $('play').innerHTML='<svg viewBox="0 0 24 24"><path d="M6 4h4v16H6ZM14 4h4v16h-4Z"/></svg>';title($('play'),t('Zeitreise anhalten','Pause timeline'));
 refresh(false);playID=setInterval(()=>{year++;if(year>=2100)pause();refresh(!playID)},matchMedia('(prefers-reduced-motion: reduce)').matches?410:180)
};
document.addEventListener('visibilitychange',()=>{if(document.hidden&&playID){pause();sync()}});
segment('jumps',stops,year,setYear);$('year').oninput=e=>setYear(e.target.value);title($('year'),t('Jahr wählen','Choose year'));
$('plot').onpointerdown=e=>{if(e.button!==0)return;$('plot').setPointerCapture(e.pointerId);scrub(e)};
$('plot').onpointermove=e=>{if($('plot').hasPointerCapture(e.pointerId))scrub(e)};
function scrub(e){let next=Math.min(2100,Math.max(1950,Math.round(1950+150*(e.clientX-$('plot').getBoundingClientRect().left-cursorX)/cursorW)));if(year!==next)setYear(next)}
$('ssp').onchange=e=>{ssp=e.target.value;cards();explain();sync()};
const norm=a=>a.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase();
function options(){
 const s=norm($('search').value.trim()),items=countries.filter(k=>!(mode&&k===c)&&norm(name(k)+' '+places[k].name+' '+k+' '+places[k].iso).includes(s));
 const geos=['CHE','DEU','FRA','AUT','ITA','USA','IND'];
 if(!s)items.sort((a,b)=>(geos.includes(a)?geos.indexOf(a):8)-(geos.includes(b)?geos.indexOf(b):8));
 $('list').innerHTML=items.map(k=>'<button data-code="'+k+'">'+esc(name(k))+' <span>'+k+'</span></button>').join('')||'<p>'+t('Kein Treffer','No countries found')+'</p>';
}
function dialog(compare){
 pause();sync();mode=compare;$('ft').textContent=mode?t('Vergleichsland wählen','Compare with'):t('Land oder Gebiet wählen','Country or territory');
 $('search').value='';$('search').placeholder=t('Name oder Ländercode','Name or country code');title($('search'),$('search').placeholder);options();$('finder').showModal();$('search').focus();$('list').scrollTop=0
}
$('search').oninput=options;$('search').onkeydown=e=>{if(e.key==='Enter')$('list').querySelector('button')?.click();if(e.key==='ArrowDown'){e.preventDefault();$('list').querySelector('button')?.focus()}};
$('list').onclick=e=>{let v=e.target.closest('button')?.dataset.code;if(v){$('finder').close();if(mode)choose(c,v);else choose(v,c2)}};
$('pick').onclick=()=>dialog(false);$('add').onclick=()=>dialog(true);$('close').onclick=()=>$('finder').close();$('clear').onclick=()=>choose(c,null);
title($('pick'),t('Land oder Gebiet wählen','Select country or territory'));title($('clear'),t('Vergleich entfernen','Remove comparison'));title($('close'),t('Schliessen','Close'));
$('share').onclick=async()=>{pause();sync();try{await navigator.clipboard.writeText(url().href);say(t('Link kopiert','Link copied'))}catch{window.prompt(t('Link kopieren','Copy link'),url().href)}};
$('lang').textContent=t('EN','DE');title($('lang'),t('English','Deutsch'));$('lang').onclick=()=>{let u=url();if(de)u.searchParams.set('lang','en');else u.searchParams.delete('lang');u.hash=location.hash;location.assign(u)};
title($('share'),t('Link kopieren','Copy link'));$('csv').textContent=t('Auswahl als CSV ↓','Export selection ↓');$('csv').onclick=exportCSV;
$('hint').textContent=t('Ziehen zum Drehen · Land anklicken','Drag to rotate · Select a country');$('home').href=t('/de/','/');
pause();await Promise.all([getProfile(c),c2&&getProfile(c2)]);sources();renderAll();
new ResizeObserver(()=>{cancelAnimationFrame(frameID);frameID=requestAnimationFrame(chart)}).observe($('plot'));
if(location.hash)document.getElementById(location.hash.slice(1))?.scrollIntoView();
try{globe=await earthView({places,select:a=>choose(a,c2),lang});globe(c,c2)}catch(e){console.error(e);$('atlas').hidden=true;$('hint').hidden=true}
})().catch(e=>{console.error(e);const f=document.getElementById('fatal');f.hidden=false;f.textContent=document.documentElement.lang.startsWith('de')?'Daten konnten nicht geladen werden. Bitte neu laden.':'Could not load data. Please reload.'});
