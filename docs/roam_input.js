'use strict';
const ui=id=>document.getElementById(id);
const data=JSON.parse(ui('survey').textContent);
const campus=ui('campus'), stage=ui('chrome'), fields=ui('places');
const hand=ui('manual'), scrub=ui('scrub');
const active={eye:[0,0,1.71],yaw:0,pitch:0,fov:56,bank:0,native:0};
const clamp=(n,a,b)=>Math.max(a,Math.min(n,b));
const addOption=(s,k,t)=>s.add(new Option(t,k));
const modes=[...stage.querySelectorAll('button[data-mode]')];
const pressed=new Set(), touch=new Map();
let renderer,terrain,timber,tracks=Object.create(null),route=null,playing=false,clock=0,mode='walk';
let direction=1,filmOrigin='';
let blocked='',locationName='',look=[0,0],stick=[0,0],padID=null;
let alertId=0,paintRequest=0,last=0,refine=null,restoreRun=false;
function notify(text,ms=2900){
 const node=ui('notice');
 node.textContent=text;
 node.hidden=false;
 clearTimeout(alertId);
 alertId=setTimeout(()=>{node.hidden=true;},ms);
}
function onDeck(x,y){
 const g=data.deck;
 return x>=g.x+1 && x<g.x+g.w/g.res-1 && y>=g.y+1 && y<g.y+g.h/g.res-1;
}
function floorAt(x,y){
 /*@SOUTH_STEPS@*/const fine=onDeck(x,y);
 const {w,h,x:west,y:south,res}=fine?data.deck:data.floor;
 const i=Math.floor((x-west)*res),j=Math.floor((y-south)*res);
 if(i<0||i>=w||j<0||j>=h)return 253;
 return (fine?timber:terrain)[i+j*w];
}
function getTrack(side){
 const {start,pitch,delta,stops}=data.walks[side];
 const list=new Float32Array(delta.length*5);
 let x=0,y=0,a=0,d=0,tilt=0;
 for(let i=0;i<delta.length;++i){
   const off=delta[i];
   x+=off[0]; y+=off[1]; a+=off[2]; d+=off[3]; tilt+=pitch[i];
   const pos=i*5;
   list[pos]=x*.001;list[pos+1]=y*.001;list[pos+2]=a*.001;list[pos+3]=tilt*.001;list[pos+4]=d*.001;
 }
 const end=delta.length-1;
 ensure(pitch.length===delta.length && d>0 && end>2,'路径记录不完整');
 return {start,end,list,total:d*.001,stops};
}
function unpack(track,time){
 const t=clamp(time,0,track.end);
 const i=Math.min(Math.floor(t),track.end-1);
 const a=5*i,ratio=t-i,l=track.list;
 const part=n=>l[a+n]+(l[a+n+5]-l[a+n])*ratio;
 return [part(0),part(1),part(2),part(3),part(4)];
}
function pause(){
 playing=false;
 ui('play').textContent=route&&clock>=route.end?'返程':'出发';
}
function useRoute(){
 const [x,y,yaw,tilt,distance]=unpack(route,clock);
 active.eye=[x,y,1.71];
 active.yaw=yaw+(direction<0?180:0)+look[0];
 active.pitch=clamp(tilt+look[1],-84,84);
 scrub.value=Math.round(clock);
 const frame=route.start+Math.round(clock);
 const stop=route.stops.filter(([key])=>key<=frame).pop();
 ui('stops').value=String(stop[0]);
 const travelled=direction===1?distance:route.total-distance;
 ui('station').textContent=(direction===1?'':'返程　')+Math.round(travelled)+' / '+Math.round(route.total)+' 米';
 ui('turnBack').disabled=clock<=0||clock>=route.end;
 ui('positionText').textContent='Blender　'+frame;
 scrub.setAttribute('aria-valuetext','场景第 '+frame+' 帧，距南门起点 '+Math.round(distance)+' 米');
}
function jump(t){
 clock=clamp(t,0,route.end);
 if(clock===0)direction=1;
 look=[0,0];useRoute();pause();schedule();
}
function toggle(){
 if(!route)return;
 if(playing){pause();schedule();return;}
 if((clock>=route.end&&direction>0)||(clock<=0&&direction<0)){
   direction=-direction;look=[0,0];useRoute();
 }
 playing=true;
 ui('play').textContent='暂停';
 last=0;schedule();
}
function displayMode(){
 stage.classList.toggle('guided',!!route);
 ui('track').hidden=!route;
 for(const button of modes)button.setAttribute('aria-pressed',String(button.dataset.mode===mode));
}
function resetLocation(){
  if(locationName){locationName=''; fields.value='';}
}
function unlock(){
   if(!active.native)return;
   active.native=0;
   active.bank=0;
   active.fov=clamp(active.fov,31,82);
   document.body.classList.remove('framed');
   resetLocation();
   schedule();
}
function fromFilm(key){
   const match=/^(frame|duo)-([0-9]{5})$/.exec(key);
   if(!match)return false;
   const n=Number(match[2]),pair=match[1]==='duo',film=data.film;
   if(n<film.first||n>film.last||(pair&&(n<57417||n>57512)))return false;
   const [x,y,z,az,tilt,bank,lens]=film.frames[n-film.first];
   resetInput();pause();route=null;clock=0;look=[0,0];blocked='';
   mode='fly';fields.value='';locationName='逐光 · 第 '+n+' 帧';
   active.eye=[x,y,z];active.yaw=az;active.pitch=tilt;active.bank=bank;
   active.fov=360/Math.PI*Math.atan(10.125/lens);
   active.native=n;
   filmOrigin=key;
   ui('cueName').textContent=locationName+'　'+lens+' mm';
   ui('backToFilm').href='HDU-Through-the-Lens.html#'+(pair?'duo-':'film-F')+n;
   ui('backToFilm').textContent=pair?'返回对照':'返回影片';
   ui('fromShot').hidden=false;
   ui('returnToCue').textContent='恢复第 '+n+' 帧的视角';
   ui('continueFilm').href=ui('backToFilm').href;
   ui('continueFilm').textContent=ui('backToFilm').textContent;
   ui('notice').hidden=true;
   document.body.classList.add('framed');
   hideControls(false);displayMode();schedule();
   return true;
}
function choose(key,announce=true){
 if(!tracks[key] && key!=='walk' && key!=='fly')return;
 unlock();
 if(key===mode && !route)return;
 if(key==='walk'){
   const at=floorAt(active.eye[0],active.eye[1]);
   if(at>=253/*@GROUND_RANGE@*/){
     if(announce)notify('这里没有可落脚的地面，请飞到开阔处再步行。');
     return;
   }
   active.eye[2]=at*.01+1.61;
 }
 mode=key;
 route=tracks[key]||null;
 blocked='';pause();resetLocation();
 displayMode();
 if(route){
   const menu=ui('stops');
   menu.replaceChildren();
   for(const [frame,title] of route.stops)addOption(menu,String(frame),title);
   scrub.max=String(route.end);
   active.fov=55;
   jump(0);
   if(announce)notify('已回到南门，选一处沿途机位或点「出发」。');
 }else{
   if(announce)notify(key==='fly'?'已切到自由飞行。按 E 升高，Q 降低。':'已切到步行。前行时会避开水面与建筑。');
   schedule();
 }
}
function place(key){
 const view=data.places.find(v=>v.key===key);
 if(!view)return;
 unlock();
 route=null;pause();clock=0;look=[0,0];blocked='';
 fields.value=view.key;
 locationName=view.label;
 const [x,y,z,yaw,pitch,lens]=view.camera;
 const at=floorAt(x,y);
 mode=z<2.95&&at<253&&Math.abs(z-(1.61+at/100))<.90?'walk':'fly';
 active.eye=[x,y,mode==='walk'?1.61+at/100:z];
 active.yaw=yaw;active.pitch=clamp(pitch,-84,84);
 active.fov=clamp(Math.atan(10.125/lens)*360/Math.PI,49,64);
 displayMode();schedule();
}
function describe(){
 const angle=((active.yaw%360)+360)%360;
 ui('needle').setAttribute('transform','rotate('+(-angle).toFixed(1)+')');
 ui('bearing').textContent=['北','东北','东','东南','南','西南','西','西北'][Math.floor((angle+22.5)/45)%8];
 if(route)return;
 const [x,y,z]=active.eye;
 ui('station').textContent=locationName||(mode==='walk'?'沿地面行走':'自由飞行');
 ui('positionText').textContent='X '+x.toFixed(1)+'　Y '+y.toFixed(1)+'　Z '+z.toFixed(1)+' m';
}
function turn(yaw,pitch){
 unlock();
 if(route){
   look[0]+=yaw;
   look[1]=clamp(look[1]+pitch,-88,88);
   useRoute();
 }else{
   active.yaw+=yaw;
   active.pitch=clamp(active.pitch+pitch,-84,84);
 }
 schedule(true);
}
function zoom(by){
 unlock();
 active.fov=clamp(active.fov*by,31,82);
 schedule(true);
}
function groundStep(e,dx,dy){
 const target=floorAt(e[0]+dx,e[1]+dy);
 if(target>=253/*@STEP_RANGE@*/)return target;
 const height=target*.01+1.61;
 if(Math.abs(height-e[2])>.32)return 255;
 e[0]+=dx;e[1]+=dy;e[2]=height;
 /*@STEP_EYE@*/return 0;
}
function walk(dx,dy){
 const e=active.eye;
 const steps=Math.max(1,Math.ceil(Math.hypot(dx,dy)*data.deck.res*2));
 let lastCode=0;
 for(let i=0;i<steps;++i){
   const x=dx/steps,y=dy/steps;
   lastCode=groundStep(e,x,y);
   if(lastCode && Math.abs(x)>.0001 && Math.abs(y)>.0001){
      if(groundStep(e,x,0)===0||groundStep(e,0,y)===0)lastCode=0;
   }
   if(lastCode)break;
 }
 if(lastCode && lastCode!==blocked){
    notify(lastCode===254?'已到水边。沿岸行走或切换到飞行。':(lastCode===253?'已到步行范围边缘。':'前方有障碍或高差，请绕行。'),1900);
 }
 blocked=lastCode;
}
function motion(dt){
 const key=k=>pressed.has(k)?1:0;
 const x=key('KeyD')-key('KeyA')+stick[0], y=key('KeyW')-key('KeyS')+stick[1],z=key('KeyE')-key('KeyQ');
 const yaw=key('ArrowRight')-key('ArrowLeft'),pitch=key('ArrowUp')-key('ArrowDown');
 if(yaw || pitch)turn(yaw*dt*102,pitch*dt*71);
 if(x || y || z){
    unlock();
    if(z&&mode!=='fly')choose('fly',false);
    if(route)choose('walk',false);
    if(!route){
      resetLocation();
      const fast=key('ShiftLeft')||key('ShiftRight');
      const v=mode==='walk'?(fast?6.8:2.34):(fast?48:12);
      const m=v*dt/Math.max(1,Math.hypot(x,y,z));
      const [r,,d]=basis(active.yaw,mode==='walk'?0:active.pitch);
      const dx=(x*r[0]+y*d[0])*m,dy=(x*r[1]+y*d[1])*m;
      if(mode==='walk')walk(dx,dy);
      else{
         const [px,py,pz]=active.eye;
         const g=data.floor;
         // The first approach begins five metres south of the walking raster.
         active.eye=[clamp(px+dx,g.x+1,g.x+g.w/g.res-1),clamp(py+dy,-120,g.y+g.h/g.res-1),
                     clamp(pz+(z+y*d[2])*m,.68,350)];
      }
    }
 }
 if(playing && route){
    clock=clamp(clock+direction*dt*24*Number(ui('pace').value),0,route.end);
    useRoute();
    if(clock>=route.end||clock<=0)pause();
 }
 return !!(playing||x||y||z||yaw||pitch);
}
let fastPaint=false;
function schedule(fast=false){
 fastPaint=fastPaint||fast;
 if(!paintRequest && renderer && renderer.loaded)paintRequest=requestAnimationFrame(tick);
}
function tick(t){
 paintRequest=0;
 if(!renderer||!renderer.loaded || renderer.gl.isContextLost())return;
 const dt=last?clamp(.001*(t-last),0,.125):1/60;
 const continuous=motion(dt);
 const moving=continuous||fastPaint;
 fastPaint=false;
 last=continuous?t:0;
 describe();
 renderer.render(active,moving);
 clearTimeout(refine);
 if(continuous)schedule(true);
 else if(moving)refine=setTimeout(()=>schedule(),150);
}
function resetInput(){
 pressed.clear();touch.clear();padID=null;
 stick=[0,0];ui('handle').style.transform='';
 last=0;
}
function hideControls(hide){
 stage.hidden=hide;ui('restore').hidden=!hide;
}
function guide(){
 if(hand.open){hand.close();return;}
 resetInput();restoreRun=playing;pause();hand.showModal();
}
function setup(){
 ui('returnToCue').onclick=()=>{
   restoreRun=false;hand.close();fromFilm(filmOrigin);
 };
 ui('unlock').onclick=()=>{
   unlock();
   ui('unlock').blur();
   notify('按 W A S D 或用圆盘飞行。「操作」里可以回到拍摄视角。');
 };
 addOption(fields,'','前往地标…');
 fields.firstChild.disabled=true;
 let section;
 for(const v of data.places){
   if(v.region&&section?.label!==v.region){
     section=document.createElement('optgroup');
     section.label=v.region;
     fields.append(section);
   }
   (section||fields).append(new Option(v.label,v.key));
 }
 fields.onchange=()=>{place(fields.value);fields.blur();};
 for(const button of modes)button.onclick=()=>choose(button.dataset.mode);
 ui('stops').onchange=e=>{jump(Number(e.target.value)-route.start);e.target.blur();};
 ui('pace').onchange=e=>e.target.blur();
 ui('play').onclick=toggle;
 ui('turnBack').onclick=()=>{
   if(!route||clock<=0||clock>=route.end)return;
   direction=-direction;look=[0,0];useRoute();schedule();
 };
 scrub.oninput=()=>jump(+scrub.value);
 ui('quiet').onclick=()=>hideControls(true);ui('restore').onclick=()=>hideControls(false);
 ui('help').onclick=guide;
 ui('close').onclick=()=>hand.close();
 hand.onclose=()=>{if(restoreRun && route && !document.hidden)toggle();restoreRun=false;schedule();};
 ui('quality').value=renderer.mode;
 ui('quality').onchange=e=>{renderer.mode=e.target.value;renderer.last=null;schedule();};
 ui('centre').onclick=()=>{restoreRun=false;hand.close();place(data.places[0].key);};
 ui('zoomIn').onclick=()=>zoom(.84);ui('zoomOut').onclick=()=>zoom(1.19);
 ui('compass').onclick=()=>turn(((540-active.yaw%360)%360)-180,-active.pitch);
 for(const [button,key] of [['rise','KeyE'],['lower','KeyQ']]){
   let start=0;
   ui(button).onpointerdown=e=>{
     e.preventDefault();e.currentTarget.setPointerCapture(e.pointerId);
     pressed.add(key);start=performance.now();schedule(true);
   };
   ui(button).onclick=e=>{
     if(e.detail===0||performance.now()-start<80){
        if(mode!=='fly')choose('fly',false);
        active.eye[2]=clamp(active.eye[2]+(key==='KeyE'?1:-1)*1.4,.68,350);
        resetLocation();schedule();
     }
   };
   ui(button).onlostpointercapture=()=>{pressed.delete(key);schedule();};
 }
 if(!document.fullscreenEnabled)ui('full').hidden=true;
 ui('full').onclick=async()=>{
   try{if(document.fullscreenElement)await document.exitFullscreen();else await document.documentElement.requestFullscreen();}
   catch(e){notify('浏览器未开启全屏。');}
 };
 document.onfullscreenchange=()=>{ui('full').textContent=document.fullscreenElement?'退出全屏':'全屏';schedule();};
 const movement=/^(Key[WASDQE]|Arrow(Up|Left|Down|Right)|Shift(Left|Right))$/;
 window.addEventListener('keydown',e=>{
    if(e.ctrlKey||e.metaKey||e.altKey||hand.open||ui('atlas').open||e.target.matches('select,input'))return;
    if(e.code==='Space'&&e.target.matches('button'))return;
    if(movement.test(e.code)){
        e.preventDefault();pressed.add(e.code);schedule(true);return;
    }
    if(e.repeat)return;
    if(active.native && (e.code==='Escape'||e.code==='Space')){
        e.preventDefault();unlock();hideControls(false);return;
    }
    if(e.code==='Space'&&route){e.preventDefault();toggle();}
    if(e.code==='KeyF')choose(mode==='fly'?'walk':'fly');
    if(e.code==='KeyH')hideControls(!stage.hidden);
    if(e.code==='Escape')hideControls(false);
 });
 window.addEventListener('keyup',e=>{if(pressed.delete(e.code))schedule();});
 canvasInput();
 window.addEventListener('blur',()=>{restoreRun=false;resetInput();pause();schedule();});
 document.addEventListener('visibilitychange',()=>{if(document.hidden){restoreRun=false;resetInput();pause();}else schedule();});
 window.addEventListener('resize',()=>schedule());
}

function canvasInput(){
 const disc=ui('pad');
 function steer(e){
   const r=disc.getBoundingClientRect(),m=r.width*.31;
   const u=(e.clientX-r.left-r.width*.5)/m,v=(r.top+r.height*.5-e.clientY)/m;
   const len=Math.max(1,Math.hypot(u,v));
   stick=[u/len,v/len];
   ui('handle').style.transform='translate('+(m*stick[0])+'px,'+(-m*stick[1])+'px)';
   schedule(true);
 }
 disc.onpointerdown=e=>{
    if(padID!==null)return;
    e.preventDefault();padID=e.pointerId;
    disc.setPointerCapture(padID);steer(e);
 };
 disc.onpointermove=e=>{if(e.pointerId===padID)steer(e);};
 disc.onlostpointercapture=()=>{padID=null;stick=[0,0];ui('handle').style.transform='';schedule();};
 campus.onpointerdown=e=>{
    if(e.button!==0)return;
    if(document.activeElement instanceof HTMLElement) document.activeElement.blur();
    e.preventDefault();
    campus.setPointerCapture(e.pointerId);
    touch.set(e.pointerId,[e.clientX,e.clientY]);
    campus.style.cursor='grabbing';
 };
 campus.onpointermove=e=>{
    const prev=touch.get(e.pointerId);
    if(!prev)return;
    const x=e.clientX,y=e.clientY;
    if(touch.size===1){
      const scale=active.fov/Math.min(campus.clientWidth,campus.clientHeight)*1.47;
      turn((prev[0]-x)*scale,(y-prev[1])*scale);
    }else if(touch.size===2){
      const peer=[...touch.entries()].find(row=>row[0]!==e.pointerId)[1];
      const d2=Math.hypot(x-peer[0],y-peer[1]);
      if(d2>10)zoom(Math.hypot(prev[0]-peer[0],prev[1]-peer[1])/d2);
    }
    touch.set(e.pointerId,[x,y]);
 };
 campus.onlostpointercapture=e=>{
   touch.delete(e.pointerId);
   if(!touch.size)campus.style.cursor='';
   schedule();
 };
 campus.addEventListener('wheel',e=>{e.preventDefault();zoom(Math.exp(clamp(e.deltaY,-160,160)*.0012));},{passive:false});
}
function fail(message){
 ui('splash').hidden=false;
 ui('percent').textContent='';
 ui('progress').hidden=true;
 ui('info').textContent=message+'。可重载页面或从下方进入全景。';
}
async function arrive(){
 try{
    if(!('DecompressionStream' in window))throw Error('浏览器缺少离线解压支持');
    renderer=new Handbook(campus);
    campus.addEventListener('webglcontextlost',e=>{
      e.preventDefault();pause();resetInput();fail('浏览器暂停了三维画面');
    });
    campus.addEventListener('webglcontextrestored',()=>location.reload());
    ui('info').textContent='读取地面和两条漫游路径';
    for(const name of Object.keys(data.walks))tracks[name]=getTrack(name);
    delete data.walks;
    terrain=new Uint8Array(await inflate(ui('relief').textContent,data.floor.w*data.floor.h));
    timber=new Uint8Array(await inflate(ui('deck').textContent,data.deck.w*data.deck.h));
    /*@READ_STEPS@*/ui('deck').remove();
    ui('relief').remove();ui('survey').remove();
    ui('info').textContent='装配建筑、树木与街道';
    const packets=[...document.querySelectorAll('.packet')];
    await renderer.build(data,packets,fraction=>{
       const count=Math.round(fraction*97);
       ui('progress').value=count;
       ui('percent').textContent=count+'%';
    });
    ui('info').textContent='准备近处的光影';
    setup();installPlan();
    function followLocation(){
       if(hand.open){restoreRun=false;hand.close();}
       if(ui('atlas').open)ui('atlas').close();
       resetInput();
       hideControls(false);
       const key=location.hash.slice(1);
       if(fromFilm(key))return;
       filmOrigin='';ui('fromShot').hidden=true;
       if(tracks[key]){choose(key,false);return;}
       place((data.places.find(p=>p.key===key)||data.places[0]).key);
    }
    followLocation();
    window.addEventListener('hashchange',followLocation);
    renderer.render(active,false);
    ensure(renderer.gl.getError()===renderer.gl.NO_ERROR,'显卡无法完成首帧绘制');
    describe();
    ui('splash').hidden=true;stage.hidden=false;
    if(!active.native)notify(matchMedia('(pointer:coarse)').matches?'拖动画面转头，用圆盘前行。也可选择导览。':'拖动转头，W A S D 移动。按 F 切换步行与飞行。',5200);
 }catch(err){console.error(err);fail(err.message);}
}
arrive();
