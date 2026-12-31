/* Grecia García · personalización y lista de compras, sin enviar datos fuera del dispositivo. */
'use strict';
const GG_PLANNER = (() => {
  const drafts = new Map();
  const EPS=1e-6;
  let swap=null, dates=null, periodOffset=0, filter='all', message='', messageTimer, returnScreen=null, dailyDate=null, dailyOpenMeal=null;
  const today=()=>mealLogDay();
  const dateLabel=d=>new Date(d+'T12:00:00').toLocaleDateString('es-MX',{weekday:'short',day:'numeric',month:'long'});
  const groupName=i=>p().diet==='vegan'&&i===4?'Proteínas vegetales':G[i];
  const recipeKey=(r,slot)=>JSON.stringify([plan.patientId,plan.id,meal,slot,r.key,menuSignature(r)]);
  function allowed(id,i){
    if(!F[id]||!foodKeys(i).includes(id))return false;
    if(p().restrictStarches&&/\b(?:papas?|patatas?|camotes?|tapioca|yuca|fécula|almidón)\b/iu.test(F[id].nombre))return false;
    return true;
  }
  function apply(r,slot){
    if(!r)return r;
    const original=r.ggBase||r, key=recipeKey(original,slot), choices=drafts.get(key)||{};
    const ingredients=original.ingredientes.map((a,i)=>{
      const g=G.indexOf(F[a.id].grupo), id=choices[i];
      return id&&allowed(id,g)?{...a,id}:a;
    });
    if(!ingredients.some((a,i)=>a.id!==original.ingredientes[i].id))return original;
    return {...original,ggBase:original,ggCustomized:true,ingredientes:ingredients,pasos:[
      'Mide las cantidades de los ingredientes de tu versión personalizada y respeta la preparación previa de cada uno.',
      'Lava y desinfecta los alimentos que lo requieran. Cocina completamente los ingredientes que necesiten cocción, usando solo las grasas indicadas.',
      'Combina los ingredientes si son adecuados para el platillo o sírvelos por separado, sin añadir otros alimentos fuera de tu plan.'
    ]};
  }
  function title(r){return r.ggCustomized?'Tu versión personalizada':r.nombre}
  function rows(r,slot){
    const original=r.ggBase||r;
    return '<div class="ggx-ing-label">Ingredientes</div><div class="ggx-ingredients">'+r.ingredientes.map((a,i)=>{
      const f=F[a.id],g=G.indexOf(f.grupo),changed=a.id!==original.ingredientes[i].id;
      return '<div class="ggx-ingredient"><span class="ggx-food-icon" aria-hidden="true" style="color:'+gc[g]+'">'+ico(gi[g],20)+'</span><div class="ggx-food-info"><strong>'+esc(f.nombre)+'</strong><small>'+esc(groupName(g))+(changed?' · Intercambiado':'')+'</small>'+portionPrepHTML(a.id)+'</div><div class="ggx-food-right"><b>'+q(a.id,a.equivalentes)+'</b>'+(slot?'<button type="button" class="ggx-change" data-act="ggSwap:'+esc(slot)+':'+i+'" aria-label="Cambiar '+esc(f.nombre)+'">Cambiar '+ico('refresh',14)+'</button>':'')+'</div></div>';
    }).join('')+'</div>';
  }
  function prep(r){
    return '<div class="ggx-preparation"><h3>Preparación</h3>'+(r.ggCustomized?'<p class="ggx-context">Guía adaptada a tus intercambios: la técnica y el tiempo pueden cambiar según el alimento elegido.</p>':'')+'<ol>'+r.pasos.map((t,i)=>'<li><span class="ggx-step">'+(i+1)+'</span><span>'+esc(t)+'</span></li>').join('')+'</ol></div>';
  }
  function getRecipe(slot){return previewRecipes()[slot==='primary'?0:1]||null}
  function showFoodDialog(){
    if(!swap)return;
    const {g,current,eq,type}=swap;
    let dlg=document.getElementById('ggx-swap-dialog');
    if(!dlg){
      dlg=document.createElement('dialog');dlg.id='ggx-swap-dialog';dlg.className='ggx-dialog';document.body.append(dlg);
      dlg.addEventListener('cancel',()=>{swap=null});
      dlg.addEventListener('click',e=>{if(e.target===dlg)closeSwap()});
      dlg.addEventListener('input',e=>{if(e.target.id==='ggx-swap-search')renderOptions(e.target.value)});
    }
    dlg.setAttribute('aria-label',type==='complement'?'Elegir alimento para completar la comida':'Intercambio de alimentos');
    dlg.innerHTML='<div class="ggx-dialog-header"><div><small>'+(type==='complement'?'Completa tu comida':'Intercambio de alimentos')+'</small><h2>Elige '+esc(groupName(g).toLowerCase())+'</h2></div><button type="button" data-act="ggSwapClose" aria-label="Cerrar" class="ggx-close">×</button></div>'+(current&&F[current]?'<div class="ggx-current"><span>Actual</span><strong>'+esc(F[current].nombre)+'</strong><b>'+q(current,eq)+'</b></div>':'')+'<p class="ggx-context">La cantidad se ajusta automáticamente a los equivalentes de tu plan.'+(type==='daily'?' El cambio no modifica tu lista de compras.':'')+'</p><input id="ggx-swap-search" type="search" autocomplete="off" placeholder="Buscar alimento" aria-label="Buscar alimento"><div id="ggx-swap-options" class="ggx-options"></div>';
    renderOptions('');
    if(!dlg.open)dlg.showModal();
  }
  function openSwap(slot,i){
    if(screen!=='menus'||fixedDinnerRecipe())return;
    const r=getRecipe(slot),a=r?.ingredientes[i];if(!a)return;
    const base=r.ggBase||r,g=G.indexOf(F[base.ingredientes[i].id].grupo);
    if(g<0)return;
    swap={type:'ingredient',slot,i,g,key:recipeKey(base,slot),baseId:base.ingredientes[i].id,current:a.id,eq:a.equivalentes};
    showFoodDialog();
  }
  function complementState(g){
    if(screen!=='menus'||fixedDinnerRecipe()||!Number.isInteger(g)||g<0||g>=G.length)return null;
    const recipes=previewRecipes(),eq=recipeBudget(recipes)[g];
    if(!recipes.length||!Number.isFinite(eq)||eq<=EPS)return null;
    return {g,eq,key:JSON.stringify([plan.patientId,plan.id,meal,g,eq,recipes.map(r=>[r.key,menuSignature(r)])])};
  }
  function openComplement(g){
    const state=complementState(g);if(!state)return;
    const current=allowed(complements[g],g)?complements[g]:null;
    swap={...state,type:'complement',current,baseId:null};showFoodDialog();
  }
  function optionKeys(state){
    const {g,eq,current,type}=state;
    const keys=type==='complement'?practicalFoodKeys(g,eq):foodKeys(g);
    return [...new Set([...(current&&allowed(current,g)?[current]:[]),...keys])].filter(k=>allowed(k,g));
  }
  function renderOptions(search){
    if(!swap)return;
    const {eq,current,baseId}=swap;
    const options=optionKeys(swap).filter(k=>norm(F[k].nombre).includes(norm(search))).sort((a,b)=>Number(b===current)-Number(a===current)||F[a].nombre.localeCompare(F[b].nombre,'es'));
    const el=document.getElementById('ggx-swap-options');
    if(el)el.innerHTML=options.length?options.map(k=>'<button type="button" class="ggx-option '+(k===current?'ggx-option-current':'')+'" data-act="ggSwapPick:'+esc(k)+'"><span><strong>'+esc(F[k].nombre)+'</strong>'+(k===baseId?'<small>Ingrediente original</small>':'')+portionPrepHTML(k)+'</span><b>'+q(k,eq)+'</b>'+(k===current?ico('check',18):ico('next',16))+'</button>').join(''):'<p class="muted">No hay coincidencias en este grupo.</p>';
  }
  function closeSwap(){const dlg=document.getElementById('ggx-swap-dialog');if(dlg?.open)dlg.close();swap=null}
  function chooseSwap(id){
    if(!swap)return;
    if(swap.type==='daily'){chooseDailySwap(id);return}
    if(screen!=='menus')return;
    if(swap.type==='complement'){
      const {g,key}=swap,state=complementState(g);
      if(!state||state.key!==key||!optionKeys(swap).includes(id))return;
      complements[g]=id;showComplements=true;closeSwap();render();return;
    }
    const {slot,i,g,key,baseId}=swap,r=getRecipe(slot);
    if(!r||key!==recipeKey(r.ggBase||r,slot)||!allowed(id,g))return;
    const values={...(drafts.get(key)||{})};
    if(id===baseId)delete values[i];else values[i]=id;
    Object.keys(values).length?drafts.set(key,values):drafts.delete(key);
    closeSwap();render();
  }
  function complementRows(groups,budget){
    if(!groups.length)return '';
    const hint=groups.length===1?'Completa tu tiempo de alimentación con un alimento de la siguiente lista.':'Completa tu tiempo de alimentación con un alimento de cada grupo de la siguiente lista.';
    return '<section id="meal-complements" class="panel ggx-complements"><h3>'+hint+'</h3><div class="ggx-ingredients">'+groups.map(g=>{
      const eq=budget[g],id=complements[g],selected=allowed(id,g);
      return '<div class="ggx-ingredient"><span class="ggx-food-icon" aria-hidden="true" style="color:'+gc[g]+'">'+ico(gi[g],20)+'</span><div class="ggx-food-info"><strong>'+esc(selected?F[id].nombre:groupName(g))+'</strong><small>'+esc(selected?groupName(g):'Elige un alimento')+'</small>'+(selected?portionPrepHTML(id):'')+'</div><div class="ggx-food-right">'+(selected?'<b>'+q(id,eq)+'</b>':'')+'<button type="button" class="ggx-change" data-act="ggComplement:'+g+'" aria-label="'+esc((selected?'Cambiar ':'Elegir ')+groupName(g))+'">'+(selected?'Cambiar '+ico('refresh',14):'Elegir '+ico('down',14))+'</button></div></div>';
    }).join('')+'</div></section>';
  }
  function reset(){drafts.clear();closeSwap();dates=null;periodOffset=0;returnScreen=null;dailyDate=null;dailyOpenMeal=null;message='';clearTimeout(messageTimer)}
  function storageKey(){return 'ggMealShoppingV1:'+plan.patientId+':'+plan.id}
  function read(){
    try{const s=JSON.parse(localStorage.getItem(storageKey())||'{}');return {meals:s&&s.meals&&typeof s.meals==='object'&&!Array.isArray(s.meals)?s.meals:{},checked:s&&s.checked&&typeof s.checked==='object'&&!Array.isArray(s.checked)?s.checked:{}};}
    catch(e){return {meals:{},checked:{}}}
  }
  function write(x){try{localStorage.setItem(storageKey(),JSON.stringify(x));return true}catch(e){notice('No se pudo guardar. Revisa el almacenamiento del navegador.');return false}}
  const validDate=d=>typeof d==='string'&&/^\d{4}-\d{2}-\d{2}$/.test(d)&&!isNaN(new Date(d+'T12:00:00'));
  function maxDate(){if(plan.noExpiry===true){let d=new Date();d.setDate(d.getDate()+90);return mealLogDay(d)}return mealLogDay(new Date(plan.issuedAt+planDuration(plan)*DAY-1));}
  function safeDate(d){return validDate(d)&&d>=today()&&d<=maxDate()}
  function selectedDates(){
    if(dates===null)dates=new Set(safeDate(today())?[today()]:[]);
    for(const d of dates)if(!safeDate(d))dates.delete(d);
    return [...dates].sort();
  }
  const PERIOD_DAYS=14;
  function periodDays(offset=periodOffset){
    const start=new Date(today()+'T12:00:00');start.setDate(start.getDate()+PERIOD_DAYS*offset);
    return Array.from({length:PERIOD_DAYS},(_,i)=>{const d=new Date(start);d.setDate(d.getDate()+i);return mealLogDay(d)});
  }
  const miniDate=d=>new Date(d+'T12:00:00').toLocaleDateString('es-MX',{day:'numeric',month:'short'});
  const shortRange=ds=>miniDate(ds[0])+' – '+miniDate(ds[ds.length-1]);
  const weekday=d=>['Dom','Lun','Mar','Mié','Jue','Vie','Sáb'][new Date(d+'T12:00:00').getDay()];
  function toggleDays(ds){
    const available=ds.filter(safeDate);if(!available.length)return;
    const all=available.every(x=>dates.has(x));
    for(const x of available)all?dates.delete(x):dates.add(x);
  }
  function calendarAction(k,d){
    selectedDates();
    if(k==='ggDateToggle'&&safeDate(d)){dates.has(d)?dates.delete(d):dates.add(d)}
    else if(k==='ggWeekPrev'&&periodOffset>0)periodOffset--;
    else if(k==='ggWeekNext'&&periodDays(periodOffset+1)[0]<=maxDate())periodOffset++;
    else if(k==='ggSelectWeek'&&(d===undefined||d==='0'||d==='1')){
      const n=Number(d||0);toggleDays(periodDays().slice(n*7,n*7+7));
    }else if(k==='ggSelectPeriod')toggleDays(periodDays());
    else if(k==='ggClearDates')dates.clear();
    else return;
    message='';clearTimeout(messageTimer);render();
  }
  function notice(t){message=t;clearTimeout(messageTimer);const el=document.getElementById('ggx-status');if(el)el.textContent=t;messageTimer=setTimeout(()=>{message='';const s=document.getElementById('ggx-status');if(s)s.textContent=''},3500)}
  function toolbar(){
    const chosen=selectedDates(),period=periodDays(),available=period.filter(safeDate),data=read();
    const n=chosen.length,saved=chosen.filter(d=>data.meals[d]?.[String(meal)]).length,manual=screen==='portions'&&!fixedDinnerRecipe();
    const allPeriod=available.length>0&&available.every(d=>dates.has(d));
    const planned=d=>!!data.meals[d]?.[String(meal)];
    const weekHTML=(week,i)=>{
      const valid=week.filter(safeDate),all=valid.length>0&&valid.every(d=>dates.has(d));
      return '<div class="ggx-calendar-week"><div class="ggx-week-label"><strong>Semana '+(2*periodOffset+i+1)+'<small>'+esc(shortRange(week))+'</small></strong><button type="button" class="ggx-week-select" data-act="ggSelectWeek:'+i+'" aria-label="'+(all?'Quitar':'Elegir')+' semana '+(2*periodOffset+i+1)+'" '+(!valid.length?'disabled':'')+'>'+(all?'Quitar semana':'Elegir semana')+'</button></div><div class="ggx-week-grid">'+week.map(d=>'<button type="button" class="ggx-calendar-day'+(dates.has(d)?' ggx-calendar-selected':'')+'" data-act="ggDateToggle:'+d+'" aria-label="'+esc(dateLabel(d)+(planned(d)?', menú guardado':''))+'" aria-pressed="'+dates.has(d)+'" '+(!safeDate(d)?'disabled':'')+'><span>'+weekday(d)+'</span><b>'+Number(d.slice(-2))+'</b><i class="ggx-day-marker'+(planned(d)?' ggx-day-planned':'')+'" aria-hidden="true"></i></button>').join('')+'</div></div>';
    };
    const periodLabel=allPeriod?(available.length===14?'Quitar 2 semanas':'Quitar días seleccionados'):(available.length===14?'Elegir 2 semanas':'Elegir días disponibles');
    return '<section class="panel ggx-save"><h3>'+(manual?'Planifica tus porciones':'Planifica tu menú')+'</h3><p class="ggx-calendar-hint">'+(manual?'Elige los días de las próximas dos semanas que quieras consumir estos alimentos.':'Elige los días de las próximas dos semanas que quieras consumir este menú.')+'</p><div class="ggx-calendar"><div class="ggx-week-nav"><button type="button" data-act="ggWeekPrev" aria-label="Dos semanas anteriores" '+(periodOffset===0?'disabled':'')+'>‹</button><strong>'+esc(shortRange(period))+'</strong><button type="button" data-act="ggWeekNext" aria-label="Dos semanas siguientes" '+(periodDays(periodOffset+1)[0]>maxDate()?'disabled':'')+'>›</button></div>'+weekHTML(period.slice(0,7),0)+weekHTML(period.slice(7),1)+(period.some(planned)?'<small class="ggx-calendar-legend"><i aria-hidden="true"></i> Menú ya guardado</small>':'')+'<div class="ggx-calendar-actions"><button type="button" class="ggx-change" data-act="ggSelectPeriod" '+(!available.length?'disabled':'')+'>'+periodLabel+'</button><button type="button" class="ggx-change" data-act="ggClearDates" '+(!n?'disabled':'')+'>Limpiar</button></div>'+(available.length<PERIOD_DAYS?'<small class="ggx-calendar-limit">'+esc((plan.noExpiry===true?'Puedes programar hasta el ':'Tu plan permite programar hasta el ')+miniDate(maxDate())+'.')+'</small>':'')+'<div class="ggx-selection-summary" aria-live="polite"><strong>'+n+' '+(n===1?'día seleccionado':'días seleccionados')+'</strong>'+(n?'<small>'+esc(chosen.length<=7?chosen.map(miniDate).join(' · '):miniDate(chosen[0])+' – '+miniDate(chosen[n-1]))+'</small>':'')+'</div></div><button type="button" class="btn" data-act="ggSaveMeal" '+(!n?'disabled':'')+'>'+(n>1?(manual?'Guardar alimentos en ':'Guardar menú en ')+n+' días':saved?(manual?'Actualizar alimentos en mi lista':'Actualizar menú en mi lista'):(manual?'Agregar alimentos a mi lista':'Agregar menú a mi lista'))+'</button>'+B('Ver mi lista de compras','ggShopping','secondary')+'<small id="ggx-status" role="status" aria-live="polite">'+esc(message)+'</small>'+(saved?'<small class="ggx-calendar-hint">Se actualizará el menú del mismo tiempo de comida en '+saved+' '+(saved===1?'día ya guardado.':'días ya guardados.')+'</small>':'')+'</section>';
  }
  function itemsForMeal(){
    let items=[],names=[];
    const fixed=fixedDinnerRecipe();
    if(fixed&&['menus','builderSummary','portions'].includes(screen)){
      items=fixed.ingredientes.map(a=>({id:a.id,eq:Number(a.equivalentes)}));names=[fixed.nombre];
      if(!m().fixedSalad){const g=G.indexOf('Verduras'),id=complements[g];if(!allowed(id,g))return null;items.push({id,eq:1})}
    }else if(screen==='builderSummary'||screen==='menus'){
      const recipes=screen==='menus'?previewRecipes():chosenRecipes;
      if(!recipes.length)return null;
      items=recipes.flatMap(r=>r.ingredientes.map(a=>({id:a.id,eq:Number(a.equivalentes)})));
      names=recipes.map(r=>r.ggCustomized?'Menú personalizado · '+r.nombre:r.nombre);
      const budget=recipeBudget(recipes);
      for(let i=0;i<budget.length;i++)if(budget[i]>EPS){const id=complements[i];if(!allowed(id,i))return null;items.push({id,eq:budget[i]})}
    }else if(screen==='portions'){
      if(baseRecipe){items=baseRecipe.ingredientes.map(a=>({id:a.id,eq:Number(a.equivalentes)}));names=[baseRecipe.nombre]}
      for(const i of active()){const id=sel[selectionKey(i)];if(!allowed(id,i))return null;items.push({id,eq:portionQty(i)})}
      if(!names.length)names=['Selección de porciones'];
    }else return null;
    if(!items.length)return null;
    const sums=G.map(()=>0);
    for(const a of items){const i=G.indexOf(F[a.id]?.grupo);if(i<0||!allowed(a.id,i)||!Number.isFinite(a.eq)||a.eq<=0)return null;sums[i]+=a.eq}
    if(sums.some((n,i)=>Math.abs(n-(m().eq[i]||0))>EPS))return null;
    return {name:m().name,title:names.join(' + '),items,fixedSalad:m().fixedSalad===true};
  }
  function save(){
    const chosen=selectedDates();
    if(!chosen.length){notice('Elige al menos un día de consumo.');return}
    const entry=itemsForMeal();
    if(!entry){notice('Completa todos los alimentos indicados antes de guardar.');return}
    const data=read();
    for(const d of chosen)data.meals[d]={...(data.meals[d]||{}),[String(meal)]:entry};
    if(write(data)){notice(chosen.length===1?'¡Menú guardado en tu lista de compras!':'¡Menú guardado para '+chosen.length+' días! Cantidades sumadas en tu lista.');render()}
  }
  function entries(data){
    return Object.entries(data.meals).filter(([d,v])=>validDate(d)&&v&&typeof v==='object'&&!Array.isArray(v)).sort(([a],[b])=>a.localeCompare(b)).flatMap(([d,m])=>Object.entries(m).filter(([i,e])=>/^\d+$/.test(i)&&e&&typeof e.name==='string'&&typeof e.title==='string'&&Array.isArray(e.items)).sort(([a],[b])=>+a-+b).map(([i,e])=>({d,i,e})));
  }
  function shoppingCount(){return entries(read()).length}
  function shortcut(){return '<button type="button" class="ggx-shopping-shortcut" data-act="ggShopping"><span>'+ico('list',18)+' Mi lista de compras</span>'+ico('next',16)+'</button>'}
  function planPanel(){return itemsForMeal()?toolbar():''}
  function returnButton(label){return returnScreen?B('Volver a mi comida','ggReturnMeal','secondary'):B(label,'home','secondary')}
  function homeTile(){return '<div class="ggx-recipe-nav ggx-home-plan-nav" role="group" aria-label="Organiza tu alimentación">'+B(ico('calendar',18)+' <span>Mi menú de hoy</span>','ggDaily')+B(ico('list',18)+' <span>Mi lista de compras</span>','ggShopping')+'</div>'}
  function dailyMin(){const issued=mealLogDay(new Date(plan.issuedAt));return issued<today()?issued:today()}
  function dailyValid(d){return validDate(d)&&d>=dailyMin()&&d<=maxDate()}
  function nextDailyDate(d,offset){const x=new Date(d+'T12:00:00');x.setDate(x.getDate()+offset);return mealLogDay(x)}
  function dailyFullDate(d){return new Date(d+'T12:00:00').toLocaleDateString('es-MX',{weekday:'long',day:'numeric',month:'long',year:'numeric'})}
  function dailyMealIcon(name){const n=norm(name);return n.startsWith('des')?'sun':n.startsWith('col')?'apple':n.startsWith('cen')?'moon':'cloche'}
  function dailySupplement(i){const s=p().supp.filter(s=>Number(s.meal)===i);return s.length?'<div class="ggx-daily-supps"><strong>Suplementación</strong>'+s.map(x=>'<div class="line"><span>'+esc(x.name)+(x.notes?'<br><small>'+esc(x.notes)+'</small>':'')+'</span><strong>'+esc(x.dose)+'</strong></div>').join('')+'</div>':''}
  // Day-of substitutions are independent of the shopping plan and other dates.
  function dailyEntry(e){
    return e&&Array.isArray(e.dailyItems)?{...e,items:e.dailyItems,title:typeof e.dailyTitle==='string'?e.dailyTitle:e.title}:e;
  }
  function dailyCanSwap(i,row){
    const x=p().meals[i];
    if(!x||!row?.id||!allowed(row.id,row.g)||!(x.eq[row.g]>EPS))return false;
    // Respect the clinician's fixed quesadilla: only its selectable vegetable may change.
    const fixed=x.name==='Cena'&&R.some(r=>r.id==='cena-quesadilla-panela'&&r.mealIndex===i);
    return !fixed||(!x.fixedSalad&&row.g===G.indexOf('Verduras'));
  }
  function dailySwapState(i,id,data=read()){
    if(screen!=='dailyMenu'||!safeDate(dailyDate)||!Number.isInteger(i))return null;
    const d=dailyDate,saved=data.meals[d]?.[String(i)],e=dailyEntry(saved);
    if(!e||!Array.isArray(e.items))return null;
    const row=aggregate([{e}]).find(r=>r.id===id);
    if(!dailyCanSwap(i,row))return null;
    return {type:'daily',d,i,g:row.g,current:id,baseId:null,eq:row.eq,
      key:JSON.stringify([plan.patientId,plan.id,d,i,saved])};
  }
  function openDailySwap(i,id){
    const state=dailySwapState(i,id);
    if(!state)return;
    swap=state;showFoodDialog();
  }
  function chooseDailySwap(id){
    const {i,d,current,key,g}=swap,data=read(),state=dailySwapState(i,current,data);
    if(!state||state.key!==key||!optionKeys(state).includes(id)||!allowed(id,g)){closeSwap();return}
    if(id===current){closeSwap();return}
    const saved=data.meals[d][String(i)],e=dailyEntry(saved);
    // If the same food appears in multiple ingredients, the displayed row is their sum.
    // Replace every occurrence with the same group and equivalent count, never other meals.
    const items=e.items.map(a=>a.id===current?{...a,id}:a);
    const fixed=p().meals[i].name==='Cena'&&R.some(r=>r.id==='cena-quesadilla-panela'&&r.mealIndex===i);
    const title=fixed||e.title.startsWith('Menú personalizado')||e.title==='Selección de porciones'?e.title:'Menú personalizado · '+e.title;
    // Keep the original items/title intact for aggregation, checks and shopping lists.
    data.meals[d][String(i)]={...saved,dailyItems:items,dailyTitle:title};
    if(write(data)){
      closeSwap();dailyOpenMeal=i;notice('Alimento cambiado en tu menú del día.');render();
    }else{closeSwap();dailyOpenMeal=i;render()}
  }
  function dailyFoodRow(r,i,canPlan){
    const change=canPlan&&dailyCanSwap(i,r);
    return '<div class="line"><span>'+esc(r.label)+(r.id?portionPrepHTML(r.id):'')+'</span>'+
      (change?'<div class="ggx-food-right"><b>'+quantity(r)+'</b><button type="button" class="ggx-change" data-act="ggDailySwap:'+i+':'+esc(r.id)+'" aria-label="Cambiar '+esc(r.label)+'">Cambiar '+ico('refresh',14)+'</button></div>':'<strong>'+quantity(r)+'</strong>')+'</div>';
  }
  function dailyMenu(){
    if(!dailyValid(dailyDate))dailyDate=today();
    const d=dailyDate,data=read(),saved=entries(data).filter(x=>x.d===d),allMeals=p().meals;
    const prev=nextDailyDate(d,-1),next=nextDailyDate(d,1),firstSaved=allMeals.findIndex((x,i)=>saved.some(e=>Number(e.i)===i));
    const cards=allMeals.map((x,i)=>{
      const match=saved.find(e=>Number(e.i)===i),e=dailyEntry(match?.e),hasFood=x.eq.some(n=>n>EPS),supp=dailySupplement(i),canPlan=hasFood&&safeDate(d);
      const rows=e?aggregate([{...match,e}]):[],sub=e?e.title:hasFood?'Sin menú planificado':supp?'Suplementación indicada':'Sin alimentos planificados';
      let body=e?(rows.length?'<div class="ggx-daily-foods">'+rows.map(r=>dailyFoodRow(r,i,canPlan)).join('')+'</div>':'<p class="muted">No hay alimentos disponibles de este menú guardado.</p>'):(hasFood?'<p class="muted">Todavía no has guardado un menú para este tiempo de comida.</p>':'');
      body+=supp;
      if(canPlan)body+=B(e?'Cambiar menú':'Elegir menú','ggDailyChoose:'+i,'secondary ggx-daily-choose');
      return '<details class="panel ggx-daily-meal" '+(i===(dailyOpenMeal??firstSaved)?'open':'')+'><summary><span class="ggx-daily-icon">'+ico(dailyMealIcon(x.name),24)+'</span><span class="ggx-daily-title"><strong>'+esc(x.name)+'</strong><small>'+esc(sub)+'</small></span>'+ico('down',17)+'</summary><div class="ggx-daily-body">'+body+'</div></details>';
    }).join('');
    return '<section class="panel ggx-daily-date"><h2>'+ (d===today()?'Tu menú de hoy':'Tu menú del día')+'</h2><div class="ggx-daily-date-nav"><button type="button" data-act="ggDailyPrev" aria-label="Día anterior" '+(!dailyValid(prev)?'disabled':'')+'>'+ico('back',19)+'</button><strong>'+esc(dailyFullDate(d))+'</strong><button type="button" data-act="ggDailyNext" aria-label="Día siguiente" '+(!dailyValid(next)?'disabled':'')+'>'+ico('next',19)+'</button></div><div class="ggx-daily-date-picker"><label for="ggx-daily-date">Elegir fecha</label><input type="date" id="ggx-daily-date" value="'+esc(d)+'" min="'+esc(dailyMin())+'" max="'+esc(maxDate())+'">'+(d!==today()?'<button type="button" class="ggx-change" data-act="ggDailyToday">Hoy</button>':'')+'</div><small class="ggx-context">'+(saved.length?saved.length+(saved.length===1?' tiempo con menú guardado':' tiempos con menú guardado'):'Aún no tienes menús guardados para esta fecha.')+'</small></section><small id="ggx-status" role="status" aria-live="polite">'+esc(message)+'</small>'+cards+dailySupp();
  }
  function aggregate(all){
    const map=new Map();
    const add=(key,id,eq,extra)=>{const row=map.get(key);if(row)row.eq+=eq;else map.set(key,{key,id,eq,...extra})};
    for(const {e} of all){
      for(const a of e.items){const g=G.indexOf(F[a?.id]?.grupo);if(g>=0&&allowed(a.id,g)&&Number.isFinite(a.eq)&&a.eq>0)add(a.id,a.id,a.eq,{g,label:F[a.id].nombre})}
      if(e.fixedSalad===true){add('_gg_salad',null,2,{g:0,label:'Hojas verdes (lechuga o espinaca)',unit:'taza'});add('_gg_olive',null,1,{g:6,label:'Aceite de oliva',unit:'cucharadita'})}
    }
    return [...map.values()].sort((a,b)=>a.g-b.g||a.label.localeCompare(b.label,'es'));
  }
  function quantity(row){return row.id?q(row.id,row.eq):esc(fmt(row.eq)+' '+unit(row.unit,row.eq))}
  const amountKey=r=>String(Math.round(r.eq*1e8)/1e8);
  const checkedKey=r=>filter+'|'+r.key;
  const checked=(data,r)=>data.checked[checkedKey(r)]===amountKey(r);
  function filtered(data){const all=entries(data);if(filter!=='all'&&!all.some(x=>x.d===filter))filter='all';return all.filter(x=>filter==='all'||x.d===filter)}
  function list(){
    const data=read(),all=entries(data),shown=filtered(data),rows=aggregate(shown);
    const days=[...new Set(all.map(x=>x.d))],done=rows.filter(r=>checked(data,r)).length;
    return '<div class="ggx-list-hero"><div><h2>Mi lista de compras</h2><p>Ingredientes de los menús que seleccionaste, con sus cantidades sumadas.</p></div><span class="symbol">'+ico('list',31)+'</span></div>'+
      (!all.length?'<div class="panel ggx-empty"><h3>Aún no hay menús guardados</h3><p>Elige una receta, completa tu comida y agrégala a la lista para comenzar.</p>'+returnButton('Elegir mis menús')+'</div>':
      '<section class="panel ggx-list-filter"><label for="ggx-shopping-date"><strong>Mostrar compras de</strong></label><select id="ggx-shopping-date"><option value="all">Todos los días guardados</option>'+days.map(d=>'<option value="'+d+'" '+(filter===d?'selected':'')+'>'+esc(dateLabel(d))+'</option>').join('')+'</select><div class="row between"><small>'+shown.length+' menú'+(shown.length!==1?'s':'')+' guardado'+(shown.length!==1?'s':'')+'</small><small>'+done+' de '+rows.length+' comprados</small></div><div class="progress"><span style="width:'+(rows.length?done/rows.length*100:0)+'%"></span></div></section>'+
      (rows.length?'<div class="ggx-shopping-actions">'+B('Copiar lista','ggCopyShopping')+B('Desmarcar compras','ggClearChecks','secondary')+'</div>':'')+
      G.map((g,i)=>{const group=rows.filter(r=>r.g===i);return group.length?'<section class="panel ggx-shop-group"><h3>'+esc(groupName(i))+'</h3>'+group.map(r=>'<label class="ggx-shopping-item '+(checked(data,r)?'ggx-checked':'')+'"><input type="checkbox" data-ggx-check="'+esc(r.key)+'" '+(checked(data,r)?'checked':'')+'><span>'+esc(r.label)+'</span><strong>'+quantity(r)+'</strong></label>').join('')+'</section>':''}).join('')+
      '<section class="panel"><h3>Menús guardados</h3>'+[...new Set(shown.map(x=>x.d))].map(d=>'<h4 class="ggx-day-label">'+esc(dateLabel(d))+'</h4>'+shown.filter(x=>x.d===d).map(({i,e})=>'<div class="ggx-saved"><div><strong>'+esc(e.name)+'</strong><small>'+esc(e.title)+'</small></div><button type="button" class="ggx-change" data-act="ggRemove:'+d+':'+i+'" aria-label="Quitar '+esc(e.name)+' del '+esc(dateLabel(d))+'">Quitar</button></div>').join('')).join('')+'</section>'+returnButton('Elegir más menús'))+'<small class="ggx-context">Tu lista se guarda en este dispositivo y está vinculada a tu plan actual.</small><small id="ggx-status" role="status" aria-live="polite">'+esc(message)+'</small>';
  }
  function setCheck(id,on){
    const data=read(),r=aggregate(filtered(data)).find(a=>a.key===id);if(!r)return;
    if(on)data.checked[checkedKey(r)]=amountKey(r);else delete data.checked[checkedKey(r)];
    if(write(data))render();
  }
  function remove(d,i){const data=read();if(!data.meals[d]?.[i])return;delete data.meals[d][i];if(!Object.keys(data.meals[d]).length)delete data.meals[d];if(write(data)){notice('Menú eliminado de la lista.');render()}}
  async function copyList(){const data=read(),rows=aggregate(filtered(data));if(!rows.length)return;const text=['Mi lista de compras — Grecia García',...(filter==='all'?[]:[dateLabel(filter)]),...G.flatMap((g,i)=>{const r=rows.filter(x=>x.g===i);return r.length?['',groupName(i),...r.map(x=>(checked(data,x)?'✓ ':'☐ ')+x.label+' — '+quantity(x))]:[]})].join('\n');await copy(text)}
  function clearChecks(){const data=read();for(const k of Object.keys(data.checked))if(k.startsWith(filter+'|'))delete data.checked[k];if(write(data))render()}
  async function handle(k,v,w){
    if(k==='ggSwap'){openSwap(v,Number(w));return true}
    if(k==='ggDailySwap'){openDailySwap(Number(v),w);return true}
    if(k==='ggComplement'){openComplement(Number(v));return true}
    if(k==='ggSwapClose'){closeSwap();return true}
    if(k==='ggSwapPick'){chooseSwap(v);return true}
    if(['ggDateToggle','ggWeekPrev','ggWeekNext','ggSelectWeek','ggSelectPeriod','ggClearDates'].includes(k)){calendarAction(k,v);return true}
    if(k==='ggSaveMeal'){save();return true}
    if(k==='ggDaily'){closeSwap();dailyDate=today();dailyOpenMeal=null;message='';screen='dailyMenu';render();return true}
    if(['ggDailyPrev','ggDailyNext','ggDailyToday'].includes(k)){if(screen!=='dailyMenu')return true;const d=k==='ggDailyToday'?today():nextDailyDate(dailyDate,k==='ggDailyPrev'?-1:1);if(dailyValid(d)){closeSwap();dailyDate=d;dailyOpenMeal=null;message='';render()}return true}
    if(k==='ggDailyChoose'){const i=Number(v),d=dailyDate;if(screen==='dailyMenu'&&Number.isInteger(i)&&p().meals[i]?.eq.some(n=>n>EPS)&&safeDate(d)){favoriteMode=false;christmasMode=false;setMeal(i);dates=new Set([d]);periodOffset=Math.max(0,Math.floor((Date.parse(d)-Date.parse(today()))/(86400000*PERIOD_DAYS)));screen='menus';render()}return true}
    if(k==='ggShopping'){closeSwap();returnScreen=['menus','portions','builderSummary'].includes(screen)?screen:null;filter='all';screen='shopping';render();return true}
    if(k==='ggReturnMeal'){screen=returnScreen||'home';returnScreen=null;render();return true}
    if(k==='ggRemove'){remove(v,w);return true}
    if(k==='ggCopyShopping'){await copyList();return true}
    if(k==='ggClearChecks'){clearChecks();return true}
    return false;
  }
  function change(e){
    if(e.target.id==='ggx-daily-date'){if(screen==='dailyMenu'&&dailyValid(e.target.value)){closeSwap();dailyDate=e.target.value;dailyOpenMeal=null;message='';render()}return true}
    if(e.target.id==='ggx-shopping-date'){filter=e.target.value;render();return true}
    if(e.target.matches('[data-ggx-check]')){setCheck(e.target.dataset.ggxCheck,e.target.checked);return true}
    return false;
  }
  function navSnapshot(){return {drafts:[...drafts].map(([key,value])=>[key,{...value}]),dates:dates===null?null:[...dates],periodOffset,filter,returnScreen,dailyDate,dailyOpenMeal}}
  function navRestore(state){
    if(!state)return;
    closeSwap();drafts.clear();for(const [key,value] of state.drafts)drafts.set(key,{...value});
    dates=state.dates===null?null:new Set(state.dates);periodOffset=state.periodOffset;filter=state.filter;returnScreen=state.returnScreen;dailyDate=state.dailyDate;dailyOpenMeal=state.dailyOpenMeal;message='';clearTimeout(messageTimer);
  }
  return {apply,title,rows,prep,reset,toolbar,shortcut,planPanel,homeTile,dailyMenu,list,handle,change,allowed,aggregate,itemsForMeal,save,read,filtered,complementRows,navSnapshot,navRestore};
})();
