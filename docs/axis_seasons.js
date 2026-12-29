(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const scene = $('scene'), split = $('split');
  const {places,days,edition,width,height} = JSON.parse($('model').textContent);
  const seasons = Object.keys(days);
  let view='pool', left='spring', right='winter', dual=true, ticket=0, dragging=null;

  for(const [code,day] of Object.entries(days)){
    for (const side of ['left','right']) $(side).add(new Option(day.label,code));
    const button = document.createElement('button');
    button.dataset.day=code;
    const pic = new Image();
    pic.alt='';
    const name = document.createElement('b');
    name.textContent=day.label;
    const key = document.createElement('small');
    key.textContent='F'+day.frame;
    button.append(pic,name,key);
    button.onclick=()=>choose('left',code);
    $('tiles').append(button);
  }

  function line(n){
    split.value=String(Math.max(0, Math.min(100, Math.round(n))));
    const ratio=Number(split.value);
    const bounds=scene.getBoundingClientRect();
    const width=Math.min(bounds.width,bounds.height*16/9);
    scene.style.setProperty('--offset',String(width * ratio/100)+'px');
    scene.style.setProperty('--split',String(ratio)+'%');
    split.setAttribute('aria-valuetext','左侧 '+ratio+'%，右侧 '+(100-ratio)+'%');
  }
  const url = (key, day)=>places[key].images[day].src;
  async function photo(key, day){
    const pic=new Image();
    pic.decoding='async';
    pic.src=url(key, day);
    pic.alt=places[key].title+' · '+days[day].label;
    await pic.decode();
    if(pic.naturalWidth!==width || pic.naturalHeight!==height) throw Error('resolution');
    return pic;
  }
  async function refresh(){
    const now=++ticket, pos=places[view], a=days[left], b=days[right];
    const serial=view+'-'+left+(dual ? '-'+right : '');
    if(location.hash !== '#'+serial) history.replaceState(null,'','#'+serial);
    document.querySelectorAll('[data-view]').forEach(button=>{
      button.setAttribute('aria-pressed',String(button.dataset.view===view));
    });
    $('dual').setAttribute('aria-pressed',String(dual));
    $('single').setAttribute('aria-pressed',String(!dual));
    $('left').value=left;
    $('right').value=right;
    for(const id of ['handle','second','other','swap','reset','originalB']) $(id).hidden=!dual;
    $('side').textContent=dual?'左侧':'季节';
    $('place').textContent=pos.title;
    $('caption').textContent=pos.note;
    $('frame').textContent='F'+pos.frame+'　/　相机高度 '+pos.z.toFixed(2)+' m';
    $('first').textContent=a.label;
    $('second').textContent=b.label;
    $('original').textContent=dual?'左图原件 ↗':'打开原件 ↗';
    $('original').href=url(view,left);
    $('originalB').href=url(view,right);
    $('walk').href='HDU-walk-'+edition+'.html#frame-'+pos.frame;
    $('film').href='HDU-axis-'+edition+'.html#seasons-F'+pos.frame;
    for (const tile of document.querySelectorAll('[data-day]')){
      const day=tile.dataset.day;
      const thumb=tile.querySelector('img');
      if(thumb.dataset.place!==view){
        thumb.src=pos.images[day].small;
        thumb.dataset.place=view;
      }
      tile.setAttribute('aria-pressed',String(day===left));
      tile.setAttribute('aria-label',(dual?'左侧显示':'查看')+days[day].label);
    }
    scene.dataset.dual=String(dual);
    scene.setAttribute('aria-busy','true');
    $('status').textContent='正在读取照片…';
    try{
      const [primary,secondary]=await Promise.all([
        photo(view,left), dual?photo(view,right):null
      ]);
      if(now!==ticket) return;
      if(secondary){
        primary.className='upper';
        scene.replaceChildren(secondary,primary);
      } else scene.replaceChildren(primary);
      scene.setAttribute('aria-label',pos.title+'，'+(dual?'左 '+a.label+'，右 '+b.label:a.label));
      scene.dataset.loaded=serial;
      $('status').textContent=width+' × '+height+'　/　'+(dual?'拖动分界线':'单张');
      line(split.value);
    }catch{
      if(now!==ticket)return;
      scene.replaceChildren();
      delete scene.dataset.loaded;
      $('status').textContent='未读到对应原图，请检查照片目录和文件尺寸。';
    }finally{
      if(now===ticket) scene.setAttribute('aria-busy','false');
    }
  }
  function choose(side,code){
    if(side==='left'){
      if(code===right)right=left;
      left=code;
    }else{
      if(code===left)left=right;
      right=code;
    }
    refresh();
  }
  function fromHash(){
    const q=location.hash.slice(1).split('-');
    if([2,3].includes(q.length) && Object.hasOwn(places,q[0]) && seasons.includes(q[1])
       && (q.length===2 || (seasons.includes(q[2]) && q[1]!==q[2]))){
      view=q[0]; left=q[1]; dual=q.length===3;
      right=dual?q[2]:(left==='winter'?'summer':'winter');
    }else{
      view='pool'; left='spring';right='winter'; dual=true;
    }
    refresh();
  }

  for(const btn of document.querySelectorAll('[data-view]')){
    btn.onclick=()=>{view=btn.dataset.view;refresh()};
  }
  $('dual').onclick=()=>{dual=true;refresh()};
  $('single').onclick=()=>{dual=false;refresh()};
  $('swap').onclick=()=>{[left,right]=[right,left];refresh()};
  for(const side of ['left','right']) $(side).onchange=e=>choose(side,e.target.value);
  split.oninput=()=>line(split.value);
  $('reset').onclick=()=>line(50);
  $('full').hidden=!document.fullscreenEnabled;
  $('full').onclick=async()=>{
    try{await scene.requestFullscreen();scene.focus()}
    catch{$('status').textContent='当前浏览器限制全屏，可打开原图查看。'}
  };
  function drag(event){
    const photo=scene.querySelector('img');
    if(!photo || !dual || dragging!==event.pointerId) return;
    const rect=photo.getBoundingClientRect();
    line(100*(event.clientX-rect.left)/rect.width);
  }
  scene.onpointerdown=e=>{
    if(!dual || !e.isPrimary || e.button!==0)return;
    dragging=e.pointerId;scene.setPointerCapture(dragging);drag(e);
  };
  scene.onpointermove=drag;
  scene.onlostpointercapture=scene.onpointercancel=()=>{dragging=null};
  scene.ondblclick=()=>{if(document.fullscreenElement)document.exitFullscreen()};
  scene.onkeydown=e=>{
    if(e.key===' '){e.preventDefault();dual=!dual;refresh()}
    else if(['ArrowLeft','ArrowRight'].includes(e.key)){
      e.preventDefault();
      const dir=e.key==='ArrowLeft'?-1:1;
      if(dual)line(Number(split.value)+dir*(e.shiftKey?1:5));
      else choose('left',seasons[(seasons.indexOf(left)+dir+4)%4]);
    }
  };
  new ResizeObserver(()=>line(split.value)).observe(scene);
  document.addEventListener('fullscreenchange',()=>line(split.value));
  window.addEventListener('hashchange',fromHash);
  fromHash();
})();
