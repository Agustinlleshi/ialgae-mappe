// Crea l'elenco di Paesi e continenti per le mappe offline (nome inglese, continente, riquadro).
const fs=require('fs'), wc=require('world-countries'), topo=require('topojson-client');
const t=require('world-atlas/countries-50m.json');
const geo=topo.feature(t,t.objects.countries).features;
const perId={}; geo.forEach(f=>{ perId[String(f.id).padStart(3,'0')]=f; });
function cont(c){ if(c.region==='Europe') return 'eu'; if(c.region==='Africa') return 'af'; if(c.region==='Asia') return 'as'; if(c.region==='Oceania') return 'oc';
  if(c.region==='Americas') return c.subregion==='South America'?'sa':'na'; return null; }
function area(r){ let s=0; for(let i=0,j=r.length-1;i<r.length;j=i++) s+=(r[j][0]+r[i][0])*(r[j][1]-r[i][1]); return Math.abs(s/2); }
function bbPoly(p){ let xs=p[0].map(q=>q[0]), ys=p[0].map(q=>q[1]); if(Math.max(...xs)-Math.min(...xs)>180) xs=xs.map(x=>x<0?x+360:x); return [Math.min(...xs),Math.min(...ys),Math.max(...xs),Math.max(...ys)]; }
function vicini(a,b,m){ return !(b[0]>a[2]+m||b[2]<a[0]-m||b[1]>a[3]+m||b[3]<a[1]-m); }
function unisci(a,b){ return [Math.min(a[0],b[0]),Math.min(a[1],b[1]),Math.max(a[2],b[2]),Math.max(a[3],b[3])]; }
function riquadri(f){ const g=f.geometry, polys=g.type==='Polygon'?[g.coordinates]:g.coordinates;
  const ps=polys.map(p=>({a:area(p[0]),b:bbPoly(p)})).sort((x,y)=>y.a-x.a); const max=ps[0].a;
  let boxes=[];
  ps.forEach(p=>{ let k=boxes.findIndex(b=>vicini(b,p.b,3)); if(k>=0) boxes[k]=unisci(boxes[k],p.b); else if(p.a>=max*0.0005) boxes.push(p.b); });
  // unisce i riquadri che si toccano (anche passando il cambio di data)
  for(let ch=true;ch;){ ch=false; for(let i=0;i<boxes.length;i++) for(let j=i+1;j<boxes.length;j++){
    let b=boxes[j]; if(!vicini(boxes[i],b,1)){ const s=[b[0]+360,b[1],b[2]+360,b[3]], s2=[b[0]-360,b[1],b[2]-360,b[3]]; b=vicini(boxes[i],s,1)?s:vicini(boxes[i],s2,1)?s2:null; }
    if(b){ boxes[i]=unisci(boxes[i],b); boxes.splice(j,1); ch=true; break; } } if(ch) continue; }
  const r=v=>Math.round(v*10)/10; return boxes.map(b=>{ if(b[0]>=180){ b=[b[0]-360,b[1],b[2]-360,b[3]]; } return [r(b[0]-0.1),r(b[1]-0.1),r(b[2]+0.1),r(b[3]+0.1)]; }); }
function bbox(f){ const xs=[],ys=[]; (function g(a){ if(typeof a[0]==='number'){ xs.push(a[0]); ys.push(a[1]); } else a.forEach(g); })(f.geometry.coordinates);
  let a=Math.min(...xs), b=Math.max(...xs); const xs2=xs.map(x=>x<0?x+360:x), a2=Math.min(...xs2), b2=Math.max(...xs2);
  if(b2-a2 < b-a-1){ a=a2; b=b2; } // passa la linea del cambio di data (es. Russia, Fiji)
  const r=v=>Math.round(v*10)/10; return [r(a-0.1),r(Math.min(...ys)-0.1),r(b+0.1),r(Math.max(...ys)+0.1)]; }
const out=[];
wc.forEach(c=>{ const k=cont(c); const f=perId[c.ccn3]; if(!k||!f||c.cca2==='AQ') return;
  out.push([c.cca2.toLowerCase(), k, c.name.common, riquadri(f)]); });
out.sort((a,b)=>a[2].localeCompare(b[2]));
fs.writeFileSync('paesi.json', JSON.stringify(out));
console.log(out.length,'Paesi', JSON.stringify(out.filter(x=>['it','fr','ru','us','fj','nz','al'].includes(x[0]))));
