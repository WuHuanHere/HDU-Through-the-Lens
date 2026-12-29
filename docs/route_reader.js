// Included by sky_book.py in the same offline page as the shot selector.
{
  const traces=JSON.parse(one("#paths").textContent);
  const sides=["east","west"];
  const trail=one("#onFoot"),bar=one("#walkFrame"),stop=one("#routeStops");
  const stills=all(".recorded img");
  const plan=one("#walkPlan"),walker=one("#walker");
  const label={east:"东线",west:"西线"};
  const buttons={east:one("#chooseEast"),west:one("#chooseWest")};
  // The sums are integers. Each entry is the actual sample for that frame.
  const paths={};
  for(const side of sides){
    let x=0,y=0,heading=0,metres=0;
    paths[side]=traces.walks[side].map(([dx,dy,da,ds],i)=>{
      x+=dx; y+=dy; heading+=da; metres+=ds;
      return [traces.start[side]+i,x/1000,y/1000,1.71,heading/1000,metres/1000];
    });
  }
  function place(marker,row){
    marker.setAttribute("transform","translate("+row[1]+" "+(-row[2])+") rotate("+row[4]+")");
  }
  const compass=row=>"朝向 "+((Math.round(row[4])%360+360)%360)+"°";
  function distance(a,b){
    return (a[1]-b[1])**2+(a[2]-b[2])**2;
  }
  function closest(point,routes){
    let result=null,d=Infinity;
    for(const side of routes){
      for(const row of paths[side]){
        const ds=distance(row,point);
        if(ds<d){
          result={side,row};
          d=ds;
        }
      }
    }
    return result;
  }
  function clipCopy(button,value,before){
    let timer;
    button.onclick=async()=>{
      if(before)before();
      const saved=value.textContent;
      clearTimeout(timer);
      try{
        await navigator.clipboard.writeText(saved);
        button.textContent="已复制 "+saved;
      }catch{
        const range=document.createRange(),selection=window.getSelection();
        range.selectNodeContents(value);
        selection.removeAllRanges();
        selection.addRange(range);
        button.textContent="已选中，手动复制";
      }
      timer=setTimeout(()=>{button.textContent="复制帧号";},2200);
    };
  }
  let current,route,source,photo;
  function walkAt(side,n){
    if(side!==route){
      route=side;
      const points=paths[side];
      trail.classList.toggle("west",side==="west");
      for(const [k,b] of Object.entries(buttons))b.setAttribute("aria-pressed",String(k===side));
      bar.min=String(points[0][0]);
      bar.max=String(points[points.length-1][0]);
      const line=points.filter((p,i)=>i%6===0||i===points.length-1);
      one("#trailLine").setAttribute("d","M"+line.map(p=>p[1]+","+(-p[2])).join(" "));
      stop.replaceChildren(new Option("沿路取景 · 跳到对应帧",""));
      for(const img of stills){
        if(img.dataset.side===side)stop.add(new Option(img.alt+" · "+img.dataset.frame,img.dataset.frame));
      }
      if(!Array.from(stop.options).some(opt=>opt.value===bar.max)){
        stop.add(new Option("走到终点 · "+bar.max,bar.max));
      }
    }
    const path=paths[side];
    bar.value=String(n);
    current=path[bar.valueAsNumber-traces.start[side]];
    place(walker,current);
    one("#walkNumber").textContent=String(current[0]);
    one("#offset").textContent="已走 "+current[5].toFixed(1)+" / "+Math.round(path[path.length-1][5])+" m";
    one("#direction").textContent=compass(current);
    bar.setAttribute("aria-valuetext",label[route]+"第 "+n+" 帧，"+one("#offset").textContent);
    const nearest=stills.filter(img=>img.dataset.side===side).reduce((best,img)=>{
      const gap=img=>Math.abs(current[5]-path[Number(img.dataset.frame)-traces.start[route]][5]);
      return gap(img)<gap(best)?img:best;
    });
    if(nearest!==photo){
      for(const img of stills)img.hidden=img!==nearest;
      photo=nearest;
    }
    const recorded=Number(photo.dataset.frame);
    const delta=path[recorded-traces.start[route]][5]-current[5];
    const where=recorded===n?"此帧取景":(recorded>n?"前方":"身后")+"约 "+Math.abs(delta).toFixed(1)+" m · 跳到";
    one("#snapShot").textContent=where+" "+recorded+" 帧　/　"+photo.alt;
    stop.value=(n===recorded||n===Number(bar.max))?String(n):"";
    if(source){
      const gap=Math.sqrt(distance(source,current)).toFixed(1);
      one("#fromShot").textContent="红点为正片第 "+source[0]+" 帧。与此步行点水平相距 "+gap+" m。";
    }
  }
  trail.hidden=false;
  walkAt("east",traces.start.east);
  for(const [key,btn] of Object.entries(buttons)){
    btn.onclick=()=>walkAt(key,closest(current,[key]).row[0]);
  }
  bar.oninput=()=>walkAt(route,bar.valueAsNumber);
  stop.onchange=()=>{if(stop.value)walkAt(route,Number(stop.value))};
  one("#snapShot").onclick=()=>walkAt(route,Number(photo.dataset.frame));
  clipCopy(one("#copyWalk"),one("#walkNumber"));
  plan.onclick=e=>{
    const p=plan.createSVGPoint();
    p.x=e.clientX; p.y=e.clientY;
    const at=p.matrixTransform(plan.getScreenCTM().inverse());
    const picked=closest([0,at.x,-at.y],[route]);
    walkAt(route,picked.row[0]);
  };
  if(film){
    const box=one("#cameraSide"),toggle=one("#traceToggle"),plane=one("#plane");
    const frames=traces.flight, fps=Number(one("#seek").dataset.fps);
    let live,shotID;
    function follow(i){
      i=Math.min(frames.length-1,Math.max(0,i));
      const at=frames[i];
      if(!at)return;
      if(walkLink)linkView(at[0]);
      if(box.hidden||at===live)return;
      live=at;
      const id=list.find(b=>Number(b.dataset.start)*fps<=i&&i<Number(b.dataset.end)*fps)?.dataset.id;
      if(id&&id!==shotID){
        shotID=id;
        one("#liveLabel").textContent=one("#shot"+id+" h3").textContent;
        one("#liveRoute").setAttribute("d",one("#route"+id+" path").getAttribute("d"));
      }
      place(plane,at);
      one("#liveNumbers").textContent="场景 Z "+at[3].toFixed(1)+" m　"+compass(at);
      one("#liveNumber").textContent=String(at[0]);
    }
    const fromTime=()=>Math.floor(film.currentTime*fps+1e-6);
    function atDisplay(){
      if(!film.seeking&&(walkLink||!box.hidden))follow(fromTime());
    }
    if(typeof film.requestVideoFrameCallback==="function"){
      const frameShown=(_,data)=>{
        if(!film.seeking&&(walkLink||!box.hidden)){
          follow(film.paused?fromTime():Math.round(data.mediaTime*fps));
        }
        film.requestVideoFrameCallback(frameShown);
      };
      film.requestVideoFrameCallback(frameShown);
    }else{
      film.addEventListener("timeupdate",atDisplay);
    }
    film.addEventListener("seeked",atDisplay);
    film.addEventListener("pause",atDisplay);
    toggle.hidden=false;
    toggle.onclick=()=>{
      box.hidden=!box.hidden;
      box.parentElement.classList.toggle("follow",!box.hidden);
      toggle.setAttribute("aria-pressed",String(!box.hidden));
      toggle.textContent=box.hidden?"显示相机方位":"收起相机方位";
      if(!box.hidden){
        if(!one("#playback").classList.contains("open")){
          one("#index").value=String(frames[0][0]+Math.round(Number(chosen.dataset.start)*fps));
          one("#seek").requestSubmit();
        }
        follow(film.readyState>0&&!film.seeking?fromTime():Number(one("#index").value)-frames[0][0]);
      }
    };
    clipCopy(one("#liveCopy"),one("#liveNumber"),()=>film.pause());
    one("#toGround").onclick=()=>{
      film.pause();
      source=live;
      const nearest=closest(source,sides);
      const marker=one("#fromAir");
      marker.setAttribute("cx",source[1]);marker.setAttribute("cy",-source[2]);
      marker.setAttribute("visibility","visible");
      one("#crossing").hidden=false;
      walkAt(nearest.side,nearest.row[0]);
      trail.scrollIntoView({block:"center"});
    };
    one("#returnFilm").onclick=()=>{
      one("#index").value=String(source[0]);
      one("#seek").requestSubmit();
    };
  }
}
