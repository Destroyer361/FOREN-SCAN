(()=>{const c=document.getElementById("bg"),x=c.getContext("2d");let w,h,P=[],m={x:-999,y:-999};
const rs=()=>{w=c.width=innerWidth;h=c.height=innerHeight;P=Array.from({length:Math.min(80,Math.floor(w*h/15000))},()=>({x:Math.random()*w,y:Math.random()*h,vx:(Math.random()-.5)*.45,vy:(Math.random()-.5)*.45}))};
rs();addEventListener("resize",rs);addEventListener("mousemove",e=>{m.x=e.clientX;m.y=e.clientY});
function d(){x.clearRect(0,0,w,h);const k=getComputedStyle(document.documentElement).getPropertyValue("--c1").trim()||"#1fd6c4";x.fillStyle=k;x.strokeStyle=k;
for(const p of P){p.x+=p.vx;p.y+=p.vy;if(p.x<0||p.x>w)p.vx*=-1;if(p.y<0||p.y>h)p.vy*=-1;x.globalAlpha=.7;x.beginPath();x.arc(p.x,p.y,1.7,0,7);x.fill()}
for(let i=0;i<P.length;i++)for(let j=i+1;j<P.length;j++){const a=P[i],b=P[j],q=Math.hypot(a.x-b.x,a.y-b.y);if(q<140){x.globalAlpha=(1-q/140)*.4;x.beginPath();x.moveTo(a.x,a.y);x.lineTo(b.x,b.y);x.stroke()}}
for(const p of P){const q=Math.hypot(p.x-m.x,p.y-m.y);if(q<180){x.globalAlpha=(1-q/180)*.8;x.beginPath();x.moveTo(p.x,p.y);x.lineTo(m.x,m.y);x.stroke()}}
if(!matchMedia("(prefers-reduced-motion:reduce)").matches)requestAnimationFrame(d)}
d()})();
