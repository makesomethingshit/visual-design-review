// Pixel form measures (u1 density, mirror IoU, u2b offset) against the ground colour.
// Same definitions as measure_render.ground_colour / pixel_form; long side 400px.
// Fill L with {id, url, crop} for images served from the page's own origin, then run in the page.
const L = [];
async function F(A){const img=new Image(); img.src=A.url; await img.decode();
const cr=A.crop||[0,0,img.naturalWidth,img.naturalHeight], s=400/Math.max(cr[2],cr[3]), w=Math.round(cr[2]*s), h=Math.round(cr[3]*s);
const c=document.createElement('canvas'); c.width=w; c.height=h; const x=c.getContext('2d'); x.imageSmoothingQuality='high'; x.drawImage(img,cr[0],cr[1],cr[2],cr[3],0,0,w,h);
const d=x.getImageData(0,0,w,h).data, N=w*h, m=Math.min(w,h), i0=Math.round(0.02*m), i1=Math.round(0.04*m), bins={};
for(let y=0;y<h;y++) for(let q=0;q<w;q++){const e=Math.min(q,y,w-1-q,h-1-y); if(e<i0||e>=i1) continue; const i=(y*w+q)*4, k=((d[i]>>4)<<8)|((d[i+1]>>4)<<4)|(d[i+2]>>4); bins[k]=(bins[k]||0)+1;}
const items=Object.entries(bins).map(([k,v])=>[+k,[((+k>>8)&15)*16+8,((+k>>4)&15)*16+8,(+k&15)*16+8],v]).sort((a,b)=>b[2]-a[2]);
const cl=[]; for(const [k,cc,v] of items){const t=cl.find(q=>Math.max(...q.c.map((y,j)=>Math.abs(y-cc[j])))<=48); if(t){t.n+=v;t.k.push(k);} else cl.push({c:cc,n:v,k:[k]});}
const top=cl.sort((a,b)=>b.n-a.n)[0], ks=new Set(top.k); let r=0,g=0,b=0,n=0;
for(let y=0;y<h;y++) for(let q=0;q<w;q++){const e=Math.min(q,y,w-1-q,h-1-y); if(e<i0||e>=i1) continue; const i=(y*w+q)*4, k=((d[i]>>4)<<8)|((d[i+1]>>4)<<4)|(d[i+2]>>4); if(ks.has(k)){r+=d[i];g+=d[i+1];b+=d[i+2];n++;}}
const G=[r/n,g/n,b/n], ink=new Float32Array(N);
for(let p=0;p<N;p++){const i=p*4, df=Math.max(Math.abs(d[i]-G[0]),Math.abs(d[i+1]-G[1]),Math.abs(d[i+2]-G[2])); ink[p]=df>24?df/255:0;}
let on=0,it=0,un=0,W=0,cx=0,cy=0; for(let y=0;y<h;y++) for(let q=0;q<w;q++){const p=y*w+q, a=ink[p]>0, bb=ink[y*w+w-1-q]>0; on+=a; it+=(a&&bb); un+=(a||bb); W+=ink[p]; cx+=ink[p]*(q+0.5); cy+=ink[p]*(y+0.5);}
const ox=(cx/W-w/2)/(w/2), oy=(cy/W-h/2)/(h/2);
return [A.id, '#'+G.map(v=>Math.round(v).toString(16).padStart(2,'0')).join(''), +(top.n/(cl.reduce((s,q)=>s+q.n,0))).toFixed(2), +(on/N).toFixed(4), +(it/un).toFixed(4), +Math.sqrt((ox*ox+oy*oy)/2).toFixed(4), +ox.toFixed(3), +oy.toFixed(3)];}
const out=[]; for(const A of L) out.push(await F(A)); JSON.stringify(out)
