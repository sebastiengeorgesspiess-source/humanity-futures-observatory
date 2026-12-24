'use strict';
async function earthView({places,select,lang}) {
 const el=id=>document.getElementById(id),dome=el('atlas').querySelector('.dome'),cv=el('earth'),rad=Math.PI/180,cut=.405;
 const motion=matchMedia('(prefers-reduced-motion:reduce)'),tag=el('tag'),pin=el('pointB'),t=(a,b)=>lang==='de'?a:b;
 const land=await fetch('v2/land.json').then(r=>r.json());
 const texture=document.createElement('canvas'),W=2048,H=W/2;texture.width=W;texture.height=H;
 const map=texture.getContext('2d',{willReadFrequently:true}),basin=new Image();
 basin.src='v2/night.webp';await basin.decode().catch(()=>{});
 let lat=0,lon=0,iso,other,touched=false,job,drag,spin=false,visible=true,initial=true,last=0;
 const pathByCode=new Map();
 for(const [c,polys] of land){const path=new Path2D();
   for(const ring of polys){ring.forEach(([x,y],i)=>path[i?'lineTo':'moveTo']((180+x)/360*W,(90-y)/180*H));path.closePath()}
   pathByCode.set(c,path)
 }
 map.fillStyle='#061a30';map.fillRect(0,0,W,H);
 for(const path of pathByCode.values()){map.fillStyle='#144763';map.fill(path)}
 if(basin.naturalWidth){map.globalCompositeOperation='screen';map.globalAlpha=.87;map.drawImage(basin,0,0,W,H);map.globalAlpha=1;map.globalCompositeOperation='source-over'}
 for(const path of pathByCode.values()){map.lineWidth=.92;map.strokeStyle='#9cddf790';map.stroke(path)}
 map.beginPath();
 for(let x=0;x<24;x++){map.moveTo(x*W/24,0);map.lineTo(x*W/24,H)}
 for(let y=0;y<12;y++){map.moveTo(0,y*H/12);map.lineTo(W,y*H/12)}
 map.lineWidth=1;map.strokeStyle='#b3eaff4b';map.stroke();
 const backup=map.getImageData(0,0,W,H);
 const wrap=x=>((x+540)%360+360)%360-180;
 function point(x,y){const z=Math.sqrt(Math.max(0,1-x*x-y*y)),u=lat*rad;
 return [Math.asin(Math.max(-1,Math.min(1,y*Math.cos(u)+z*Math.sin(u))))/rad,wrap(lon+Math.atan2(x,z*Math.cos(u)-y*Math.sin(u))/rad)]}
 function screen(c){const [a,b]=places[c].xy,m=a*rad,n=(b-lon)*rad,w=lat*rad;
 return [Math.sin(n)*Math.cos(m),Math.cos(w)*Math.sin(m)-Math.sin(w)*Math.cos(m)*Math.cos(n),Math.sin(w)*Math.sin(m)+Math.cos(w)*Math.cos(m)*Math.cos(n)]}
 function place(c,node){if(!c){node.hidden=true;return}const [x,y,z]=screen(c);node.hidden=z<.13;node.style.left=(50+100*cut*x)+'%';node.style.top=(50-100*cut*y)+'%';if(node===tag)node.style.transform='translate(-50%,-50%)'+(x>.5?' rotate(180deg)':'');if(node===tag)node.querySelector('b').style.transform=x>.5?'rotate(180deg)':''}
 function renderer(){
 const gl=cv.getContext('webgl2',{antialias:false,alpha:true,preserveDrawingBuffer:true,powerPreference:'low-power'});
 if(!gl)return null;
 const pg=gl.createProgram();
 function attach(k,src){const s=gl.createShader(k);gl.shaderSource(s,src);gl.compileShader(s);if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error('shader');gl.attachShader(pg,s)}
 attach(gl.VERTEX_SHADER,`#version 300 es
 out vec2 pos;
 void main(){vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2)*2.-1.;pos=p/.81;gl_Position=vec4(p,0.,1.);}`);
 attach(gl.FRAGMENT_SHADER,`#version 300 es
 precision highp float;
 in vec2 pos;out vec4 frag;uniform vec2 angles;uniform sampler2D img;
 void main(){
   float r=length(pos);
   if(r>1.31){frag=vec4(0.);return;}
   if(r>1.){float h=exp(-42.*(r-1.));frag=vec4(.16,.59,1.,1.)*(.74*h+.085*pow(max(0.,1.-(r-1.)/.31),2.));return;}
   float z=sqrt(max(0.,1.-r*r)),ca=cos(angles.x),sa=sin(angles.x);
   float lat=asin(clamp(pos.y*ca+z*sa,-1.,1.));
   float lon=angles.y+atan(pos.x,z*ca-pos.y*sa);
   vec2 uv=vec2(.5+lon/6.2831853,.5-lat/3.14159265);
   vec3 col=texture(img,uv).rgb;
   float shine=clamp(.49+dot(vec3(pos,z),vec3(-.49,.57,.26)),.22,1.);
   col*=.46+.78*shine;
   col+=vec3(.05,.19,.34)*pow(r,4.)*shine+vec3(.24,.66,.94)*pow(1.-z,3.5)*(.39+.72*shine);
   col+=vec3(.34,.81,1.)*smoothstep(.994,1.,r)*shine;
   frag=vec4(col,1.);
 }`);
 gl.linkProgram(pg);if(!gl.getProgramParameter(pg,gl.LINK_STATUS))throw Error('pipeline');gl.useProgram(pg);
 const angle=gl.getUniformLocation(pg,'angles'),tex=gl.createTexture();gl.bindTexture(gl.TEXTURE_2D,tex);gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
 return {upload(){gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,texture);gl.generateMipmap(gl.TEXTURE_2D)},paint(){gl.uniform2f(angle,lat*rad,lon*rad);gl.drawArrays(gl.TRIANGLES,0,3)}}
 }
 let render;try{render=renderer()}catch{}
 const cadence=render?31:48;
 if(!render){
   const clone=cv.cloneNode();cv.replaceWith(clone);const n=clone.width=clone.height=504,ctx=clone.getContext('2d'),pic=ctx.createImageData(n,n),pixels=pic.data;
   let data;
   render={upload(){data=map.getImageData(0,0,W,H).data},paint(){
    const u=lat*rad,ca=Math.cos(u),sa=Math.sin(u);
    for(let j=0;j<n;j++){let y=(n/2-j)/(n*cut);
     for(let i=0;i<n;i++){const x=(i-n/2)/(n*cut),r=x*x+y*y;if(r>1)continue;
      const z=Math.sqrt(1-r),a=Math.asin(Math.min(1,Math.max(-1,y*ca+z*sa))),b=lon*rad+Math.atan2(x,z*ca-y*sa);
      const k=4*((Math.min(H-1,Math.floor((.5-a/Math.PI)*H))*W)+((Math.floor((.5+b/(Math.PI*2))*W)+W)%W)),p=4*(j*n+i);
      const g=.81+.31*(y-x)+.2*z,s=(1-z)**3;
      pixels[p]=data[k]*g+62*s;pixels[p+1]=data[k+1]*g+130*s;pixels[p+2]=data[k+2]*g+188*s;pixels[p+3]=255
    }}ctx.putImageData(pic,0,0)
   }}
 }
 let settle;
 function paint(){
  if(spin||drag){
    dome.classList.add('inMotion');
    clearTimeout(settle);
    settle=setTimeout(()=>dome.classList.remove('inMotion'),180);
  }
  render.paint();place(iso,tag);place(other,pin)}
 function play(v){spin=v;el('spin').setAttribute('aria-pressed',String(v));el('spin').setAttribute('aria-label',v?t('Erdrotation anhalten','Stop globe'):t('Erde drehen','Rotate globe'));el('spin').innerHTML=v?'Ⅱ':'↻';el('spin').style.fontSize='22px';cancelAnimationFrame(job);last=0;if(v&&visible&&!document.hidden)job=requestAnimationFrame(rotate)}
 function rotate(ms){if(!spin||!visible||document.hidden)return;if(ms-last>=cadence){lon=wrap(lon+Math.min(ms-last,85)*.0035);last=ms;paint()}job=requestAnimationFrame(rotate)}
 function align(now=false){play(false);const [a,b]=places[iso].xy,l0=lat,m0=lon,span=wrap(b-m0),start=performance.now();function frame(ms){let u=Math.min(1,(ms-start)/780);u=u*u*(3-2*u);lat=l0+(a-l0)*u;lon=wrap(m0+span*u);paint();if(u<1)job=requestAnimationFrame(frame)}
 if(motion.matches||now){lat=a;lon=b;paint()}else job=requestAnimationFrame(frame)}
 function focus(c,d){if(iso===c&&other===d)return;iso=c;other=d;map.putImageData(backup,0,0);
 for(const id of [c,d]){if(!id)continue;let shape=pathByCode.get(id);if(shape){map.fillStyle=id===c?'#72fadb8f':'#bdb1ff77';map.fill(shape);map.strokeStyle=id===c?'#acfce8':'#e1d6ff';map.lineWidth=2;map.stroke(shape)}}
 render.upload();align(initial);initial=false}
 dome.onpointerdown=e=>{if(e.button!==0)return;play(false);drag=[e.clientX,e.clientY,lat,lon];touched=false;dome.setPointerCapture(e.pointerId)};
 dome.onpointermove=e=>{if(!drag)return;const [a,b,y,x]=drag,dx=e.clientX-a,dy=e.clientY-b;touched||=Math.hypot(dx,dy)>5;if(!touched)return;lat=Math.max(-86,Math.min(86,y+dy*155/dome.clientWidth));lon=wrap(x-dx*155/dome.clientWidth);cancelAnimationFrame(job);job=requestAnimationFrame(paint)};
 dome.onpointercancel=()=>{drag=null};
 dome.onpointerup=e=>{if(!drag)return;drag=null;if(touched)return;const box=dome.getBoundingClientRect(),x=((e.clientX-box.left)/box.width-.5)/cut,y=(.5-(e.clientY-box.top)/box.height)/cut;if(x*x+y*y>1)return;
 const [a,b]=point(x,y);let chosen;for(const [c,path] of pathByCode)if(places[c]&&map.isPointInPath(path,(b+180)/360*W,(90-a)/180*H)){chosen=c;break}
 if(!chosen){let dist=.045;for(let c in places){const [m,n,z]=screen(c),d=Math.hypot(m-x,n-y);if(z>0&&d<dist){dist=d;chosen=c}}}
 if(chosen)select(chosen)};
 el('spin').onclick=()=>play(!spin);el('centre').onclick=()=>align();el('centre').setAttribute('aria-label',t('Auswahl zentrieren','Centre selection'));
 document.addEventListener('visibilitychange',()=>play(spin));new IntersectionObserver(([e])=>{visible=e.isIntersecting;if(spin)play(true)}).observe(dome);
 cv.addEventListener('webglcontextrestored',()=>{render=renderer();render.upload();paint()});
 return focus;
}
