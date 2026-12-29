// Plan of the working model, with guide tracks sampled in the same frame as
// the Blender curves. North points up. The page makes no geolocation request.
function viewpoint(){
    if(active.native)return String(active.native);
    const ratio=Math.max(1,campus.clientWidth/Math.max(1,campus.clientHeight));
    const fov=clamp(360/Math.PI*Math.atan(Math.tan(active.fov*Math.PI/360)*ratio),31,175);
    const angle=Math.round(((active.yaw%360)+360)%360*1e3)%360000/1e3;
    return 'HDU@EDITION@ '+[...active.eye,angle,active.pitch,fov].map(v=>v.toFixed(3)).join(' ');
}
function closest(track,x,y){
    let f=0,d2=Infinity;
    for(let n=0;n<=track.end;n++){
        const a=track.list[5*n]-x,b=track.list[5*n+1]-y;
        const d=a*a+b*b;
        if(d<d2){f=n;d2=d;}
    }
    return {f,d:Math.sqrt(d2)};
}
function installPlan(){
    const dialog=ui('atlas'),plan=ui('plan'),here=ui('me'),markers=ui('markers');
    const tabs=[...document.querySelectorAll('#panes button')];
    const jumpTo=[...document.querySelectorAll('#nearby button')];
    const attribution=ui('copied').textContent;
    const explanation=ui('mapNote').textContent;
    const names=new Map([
        ['ArrivalWalk','南门'],['WinterLibrary','图书馆'],['VineInside','文一苑 · 藤廊'],
        ['Lake','月雅湖'],['Square','问鼎广场'],['TrackBend','田径场'],
        ['Gym','体育馆'],['EastGate','东教学区'],['GReverse','东侧研究生区'],
        ['UnderSouth','信义楼'],['OneShade','信仁楼'],['ThirdSouth','信礼楼'],['StudySeat','林下自习'],
        ['VineGate','藤廊西口'],['Tower','门塔'],['SixEast','信诚楼'],
        ['VineSouth','木步道'],['VineEast','题刻'],['VineNorthEast','树行'],
        ['QuietDoor','图书馆正门'],['Swim','游泳馆'],['ClinicBoard','校医院'],
        ['EastNine','九教'],['EastBack','十一教'],['Xinzhi','信智楼'],
        ['Through','信博楼'],['Xinyuan','信远楼'],['EastNumber','十二教'],
        ['EastTen','十教'],['HillPath','逸凡坡'],['Youth','学活中心'],
        ['EastPost','东田径场'],['Meihua','文一苑 B1'],['WenyiOne','文一苑 B17']
    ]);
    const points=data.places.slice().sort((a,b)=>{
        const k=[...names.keys()];
        return (names.has(a.key)?k.indexOf(a.key):100)-(names.has(b.key)?k.indexOf(b.key):100);
    });
    const near={};
    let zoom='main',resume=false;
    function element(tag,props,parent){
        const el=document.createElementNS('http://www.w3.org/2000/svg',tag);
        for(const [attr,value] of Object.entries(props))el.setAttribute(attr,value);
        parent.append(el);return el;
    }
    for(const key of Object.keys(tracks)){
        const t=tracks[key],xy=[];
        for(let i=0;i<t.end;i+=8)xy.push(t.list[i*5].toFixed(2)+','+(-t.list[i*5+1]).toFixed(2));
        xy.push(t.list[t.end*5]+','+(-t.list[t.end*5+1]));
        ui(key).setAttribute('d','M'+xy.join(' '));
    }
    function closeMove(action){
        resume=false;
        dialog.close();
        action();
        schedule();
    }
    function join(side,f){
        closeMove(()=>{choose(side,false);jump(f);});
    }
    function draw(){
        if(!dialog.open)return;
        const [x,y]=active.eye;
        const w=plan.clientWidth,h=plan.clientHeight;
        const span=onDeck(x,y)?48:102;
        const view=zoom==='main'?[-491,-1001,991,1146]:
            (zoom==='whole'?[-565,-1120,2920,1378]:[x-span,-y-span,2*span,2*span]);
        plan.setAttribute('viewBox',view.join(' '));
        const k=Math.max(view[2]/w,view[3]/h);
        const L=view[0]+(view[2]-w*k)/2,T=view[1]+(view[3]-h*k)/2;
        const cx=(x-L)/k,cy=(-y-T)/k;
        const visible=cx>0&&cx<w&&cy>0&&cy<h;
        here.setAttribute('visibility',visible?'visible':'hidden');
        here.setAttribute('transform','translate('+x+' '+(-y)+') scale('+k*.82+') rotate('+active.yaw+')');
        ui('mapNote').textContent=visible?explanation:'当前位置在图外，可切到「附近」或「全域」查看。';
        const mark=el=>el.setAttribute('aria-pressed',String(el.dataset.zoom===zoom));
        tabs.forEach(mark);
        markers.replaceChildren();
        // Keep captions upright and legible, including when sites coincide.
        const reserved=[[cx-12,cy-17,cx+12,cy+17],[w-48,0,w,63]];
        function free(a,b,c,d){
            return a>3&&b>3&&c<w-3&&d<h-3&&reserved.every(r=>a>r[2]||c<r[0]||b>r[3]||d<r[1]);
        }
        const region=document.createDocumentFragment();
        for(const v of points){
            if(!names.has(v.key)&&zoom!=='here')continue;
            const [u,n]=v.camera;
            const px=(u-L)/k,py=(-n-T)/k;
            if(!free(px-9,py-9,px+9,py+9))continue;
            const label=names.get(v.key)||v.label.split(' · ').pop();
            let span=0;
            for(const c of label)span+=c.charCodeAt(0)<128?6:13;
            const w2=span+4;
            const g=element('g',{'data-place':v.key,transform:'translate('+u+' '+(-n)+') scale('+k+')'},region);
            element('title',{},g).textContent=v.label;
            element('circle',{r:6},g);
            element('circle',{r:12,class:'pad'},g);
            reserved.push([px-12,py-12,px+12,py+12]);
            for(const [dx,dy] of [[10,0],[-w2-10,0],[-w2/2,-20],[-w2/2,20]]){
                const p=px+dx,q=py+dy;
                if(!freeLabel(p,q,w2))continue;
                element('text',{x:dx+2,y:dy+4},g).textContent=label;
                reserved.push([p,q-10,p+w2,q+10]);break;
            }
            function freeLabel(p,q,width){
                // The pin can touch its own caption, but not an earlier one.
                const pin=reserved.pop();
                const valid=free(p,q-10,p+width,q+10);
                reserved.push(pin);
                return valid;
            }
        }
        markers.append(region);
    }
    function open(){
        if(dialog.open||hand.open||!renderer.loaded)return;
        resume=playing;
        pause();resetInput();
        const [x,y]=active.eye;
        ui('localArea').textContent=(locationName||'当前视点')+'　·　'+ui('bearing').textContent;
        ui('point').value=viewpoint();ui('copied').textContent=active.native?
            '在第 @EDITION@ 版漫游工程的 HDU 面板搜索这五位帧号，选择飞行相机或进入自由视角。':attribution;
        ui('sendView').textContent='复制视角';
        for(const el of jumpTo){
            const side=el.dataset.side;
            const t=tracks[side],q=closest(t,x,y);
            el.querySelector('small').textContent='约 '+Math.round(q.d)+' m　·　第 '+(t.start+q.f)+' 帧';
            near[side]=q.f;
        }
        zoom=x>495?'here':'main';
        dialog.showModal();draw();
    }
    ui('atlasOpen').onclick=open;
    ui('cueMap').onclick=open;
    ui('dismiss').onclick=()=>{dialog.close();if(active.native)campus.focus({preventScroll:true});};
    for(const el of tabs)el.onclick=()=>{zoom=el.dataset.zoom;draw();};
    for(const el of jumpTo)el.onclick=()=>join(el.dataset.side,near[el.dataset.side]);
    dialog.onclose=()=>{
       if(active.native)campus.focus({preventScroll:true});
        if(resume&&route&&!document.hidden)toggle();
        resume=false;schedule();
    };
    window.addEventListener('resize',draw);
    window.addEventListener('blur',()=>{resume=false;});
    window.addEventListener('hashchange',()=>{resume=false;});
    document.addEventListener('visibilitychange',()=>{if(document.hidden)resume=false;});
    plan.onclick=e=>{
        const selected=e.target.closest('[data-place]');
        if(selected){closeMove(()=>place(selected.dataset.place));return;}
        const at=new DOMPoint(e.clientX,e.clientY).matrixTransform(plan.getScreenCTM().inverse());
        const nearest=Object.keys(tracks).map(side=>({side,...closest(tracks[side],at.x,-at.y)})).sort((a,b)=>a.d-b.d)[0];
        if(nearest.d*plan.getScreenCTM().a<=15)join(nearest.side,nearest.f);
        else ui('mapNote').textContent='这里没有导览路线。请选择地标或点蓝色、紫色的线。';
    };
    ui('point').onclick=e=>e.target.select();
    ui('sendView').onclick=async()=>{
        const box=ui('point');
        try{
            await navigator.clipboard.writeText(box.value);
            ui('sendView').textContent='已复制';
        }catch(_){
            box.focus();box.select();
            ui('copied').textContent='浏览器未开启剪贴板。请复制选中的整行，再粘贴到 HDU 面板。';
        }
    };
    window.addEventListener('keydown',e=>{
        if(e.ctrlKey||e.metaKey||e.altKey||e.repeat||hand.open||e.code!=='KeyM')return;
        if(e.target.matches('input,textarea,select'))return;
        if(dialog.open)dialog.close();else open();
    });
}
