function ggShowCelebration(award='day',name=''){
 const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
 if(reduced&&award!=='trophy')return;
 document.getElementById('ggMealConfetti')?.remove();
 const layer=document.createElement('div');layer.id='ggMealConfetti';layer.setAttribute('aria-hidden','true');
 const colors=award==='trophy'?['#FFB640','#FFD63E','#FFDD80','#58D8A8','#41B9FF','#A485FF','#F274BC','#FF717D']:['#FF717D','#FFB640','#FFD63E','#58D8A8','#41B9FF','#A485FF','#F274BC','#F9A35D'];
 const shapes=award==='trophy'?['★','✦','♥','★','✧','▰','✦','●','★']:['♥','★','✦','♥','●','▰','★','✧','♡'];
 const vw=window.innerWidth,vh=window.innerHeight,perSide=42;
 document.body.appendChild(layer);
 const clamp=(n,min,max)=>Math.max(min,Math.min(max,n));
 if(!reduced)for(let side=0;side<2;side++){
  for(let j=0;j<perSide;j++){
   const piece=document.createElement('span');piece.className='gg-celebration-particle gg-cannon-particle';
   piece.textContent=shapes[(j+side*3)%shapes.length];piece.style.color=colors[(j+side*4+Math.floor(j/9))%colors.length];
   const x0=side===0?-8:vw+8,y0=vh*(.72+Math.random()*.12);
   piece.style.left=x0+'px';piece.style.top=y0+'px';piece.style.fontSize=(10+Math.random()*13)+'px';
   // Stratified landing columns and heights distribute both bursts across the entire screen.
   const column=.025+.95*(j+Math.random())/perSide;
   const targetX=vw*(side===0?column:1-column);
   const apexY=vh*(.09+.46*((j*17+side*11)%perSide+Math.random())/perSide);
   const endY=vh*(.87+Math.random()*.19);
   const drift=vw*(Math.random()-.5)*.12,flutter=vw*(.014+Math.random()*.018);
   const phase=Math.random()*Math.PI*2,spin=(Math.random()-.5)*480;
   const launch=.25+Math.random()*.075,duration=3200+Math.random()*800,delay=Math.random()*210+side*25;
   function frame(t){
    let x,y;
    if(t<=launch){
     const u=t/launch,e=1-Math.pow(1-u,2.4);
     x=x0+(targetX-x0)*e;y=y0+(apexY-y0)*(1-Math.pow(1-u,2.1));
    }else{
     const u=(t-launch)/(1-launch);
     // After the arc, stay near the assigned column and flutter while falling gently.
     x=clamp(targetX+drift*u+Math.sin(u*Math.PI*3+phase)*flutter*Math.sin(u*Math.PI),3,vw-3);
     y=apexY+(endY-apexY)*(.22*u+.78*Math.pow(u,1.35));
    }
    const opacity=t<.055?t/.055:t<=.72?1:Math.max(0,1-(t-.72)/.28);
    const scale=(.45+.55*Math.min(1,t/.12))*(1-.14*Math.max(0,(t-.72)/.28));
    return {offset:t,transform:'translate3d('+((x-x0).toFixed(1))+'px,'+((y-y0).toFixed(1))+'px,0) translate(-50%,-50%) rotate('+((spin*t+11*Math.sin(t*10+phase)).toFixed(1))+'deg) scale('+scale.toFixed(3)+')',opacity};
   }
   layer.appendChild(piece);
   if(typeof piece.animate==='function'){
    const samples=Array.from({length:29},(_,k)=>frame(k/28));samples.push(frame(launch));samples.sort((a,b)=>a.offset-b.offset);
    piece.animate(samples,{duration,delay,fill:'both',easing:'linear'});
   }else{
    for(const [key,t] of [['0',0],['1',launch],['2',.55],['3',.77],['4',1]])piece.style.setProperty('--gg-cf'+key,frame(t).transform);
    piece.style.animation='gg-cannon-flight '+duration+'ms linear '+delay+'ms both';
   }
  }
 }
 if(award==='trophy'){
  const trophy=document.createElement('div');trophy.className='gg-trophy-celebration';
  trophy.innerHTML='<div class="gg-trophy-sign"><strong class="gg-trophy-name"></strong><small>Completaste una semana de constancia.</small></div><div class="gg-trophy-stage"><span class="gg-trophy-cup">🏆</span><div class="gg-trophy-podium"><span>7 estrellas</span></div></div><div class="gg-trophy-stars">★ ★ ★ ★ ★ ★ ★</div>';
  const first=String(name||'').trim().split(/\s+/)[0].slice(0,60);
  trophy.querySelector('.gg-trophy-name').textContent=first?'¡Felicidades, '+first+'!':'¡Felicidades!';
  layer.appendChild(trophy);
 }
 setTimeout(()=>layer.remove(),4350);
}
