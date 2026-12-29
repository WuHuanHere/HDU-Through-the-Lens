/* Standalone screening room. One master coordinate: integer frame on the saved
   Blender timeline. Local media times never span a cut into a different shot. */
(() => {
  'use strict';
  const $ = id => document.getElementById(id);
  const data = JSON.parse($('data').textContent);
  const {first, last, fps, shots, players, path, previous, marks, preview} = data;
  const video = $('monitor'), range = $('timebar'), frame = $('frame');
  const tabs = [...document.querySelectorAll('#tabs button')];
  const pad = n => String(n).padStart(2, '0');
  const tc = n => pad(Math.floor(n / (fps*60))) + ':' + pad(Math.floor(n / fps) % 60);
  const inRange = (q, n) => n >= q.a && n <= q.b;
  const clamp = (q, n) => Math.min(q.b, Math.max(q.a, n));
  const shotFor = n => shots.find(s => inRange(s, n));
  const track = rows => 'M' + rows.map(r => r[1] + ',' + -r[2]).join(' ');
  const attr = (id, key, text) => $(id).setAttribute(key, text);
  let source = '', media, current, shot, line, scale = 1, ready = false;
  let pending, generation = 0, callback, updatePlanned = false;
  const painting = !!video.requestVideoFrameCallback;
  const enhanced = mode => mode === 'detail' || mode === 'master';
  const print = mode => mode === 'film' || mode === 'shade' || enhanced(mode);
  let fineMode = players.master ? 'master' : 'detail';
  const native = new Map([...document.querySelectorAll('[data-native]')].map(a => [
    a.dataset.native, {src:a.getAttribute('href'), name:a.querySelector('strong').textContent,
      root:a.dataset.root, pins:a.dataset.stills.split(',').map(Number)}
  ]));
  const hold = $('hold');
  // Keep the outgoing still over the player during a same-frame A/B seek.
  // This avoids a black flash between two nearly identical shadow levels.
  function retain() {
    if (!hold.hidden || video.readyState < 2 || video.seeking) return;
    try {
      hold.width = video.videoWidth;
      hold.height = video.videoHeight;
      hold.getContext('2d', {alpha:false}).drawImage(video,0,0);
      hold.hidden = false;
    } catch (_) { hold.hidden = true; }
  }
  function reveal() {
    if (hold.hidden) return;
    const serial = generation;
    requestAnimationFrame(()=>requestAnimationFrame(()=>{
      if (serial === generation && ready && !video.seeking && video.readyState >= 2)
        hold.hidden = true;
    }));
  }

  // The viewBox and label sizes are in scene metres. Fit the entire take,
  // including its destination, once on each cut. Never pan behind a fast pass.
  function fitMap() {
    if (!shot) return;
    const w = $('map').clientWidth, h = $('map').clientHeight;
    if (!(w && h)) return;
    const compact = Math.min(w,h) < 210, pair = source === 'compare';
    const points = line.map(p => [p[1],p[2]]);
    const destinations = {
      D01:['南门'], D02:['南门'], D03:['南门'], D05:['信义楼'],
      D06:['三省问天'], D07:['三省问天'], D08:['守正楼','求新楼'],
      D09:['力行楼','守正楼','求新楼','笃学楼'], D10:['图书馆'],
      D11:['图书馆'], D12:['图书馆'], D13:['图书馆','三省问天'],
      D14:['藤廊'], D15:['藤廊'], D16:['体育馆'], D17:['田径场'],
      D18:['月雅湖','南门'], D19:['图书馆','三省问天'],
      D20:['三省问天'], D21:['南门']
    };
    const anchors = destinations[shot.code] || [];
    points.push(...anchors.map(k => marks[k]));
    if (pair) points.push(...previous.map(p => [p[1],p[2]]));
    const xs = points.map(p => p[0]), ys = points.map(p => p[1]);
    const spanX = Math.max(...xs) - Math.min(...xs);
    const spanY = Math.max(...ys) - Math.min(...ys);
    const cx = Math.min(...xs) + spanX/2, cy = Math.min(...ys) + spanY/2;
    scale = Math.max(Math.max(128, spanX+44, spanX*1.29)/w,
                     Math.max(122, spanY+58, spanY*1.28)/h);
    const x0 = cx - w*scale/2, y0 = -cy - h*scale/2;
    attr('map','viewBox',[x0, y0, w*scale, h*scale].join(' '));
    const meter = [1,2,5,10,20,25,50,100,200].filter(d => d/scale <= w*.28).pop() || 1;
    $('ruler').style.width = (meter/scale) + 'px';
    $('ruler').firstElementChild.textContent = meter + ' m';
    const pixel = compact ? 10.3 : 12;
    const occupied = [[w-32,0,w,53], [0,h-36,Math.max(55,meter/scale+22),h]];
    const intersects = (r,s) => r[0]<s[2] && s[0]<r[2] && r[1]<s[3] && s[1]<r[3];
    const tracks = pair ? [...line,...previous] : line;
    for (const [,x,y] of tracks) {
      const u = (x-x0)/scale, v = (-y-y0)/scale;
      occupied.push([u-10,v-10,u+10,v+10]);
    }
    $('names').replaceChildren();
    for (const name of new Set([...anchors,...Object.keys(marks)])) {
      const [x,y] = marks[name];
      const u = (x-x0)/scale, v = (-y-y0)/scale, half = (name.length*pixel)/2 + 3;
      if (u<2 || u>w-2 || v<2 || v>h-2) continue;
      for (const [dx,dy] of [[0,0],[half+12,0],[-half-12,0],[0,-23],[0,23],
            [half+20,0],[-half-20,0],[half+16,-19],[-half-16,19]]) {
        const a = u+dx, b = v+dy, rect = [a-half,b-10,a+half,b+10];
        if (rect[0]<3 || rect[1]<3 || rect[2]>w-3 || rect[3]>h-3 ||
            occupied.some(s => intersects(s,rect))) continue;
        occupied.push(rect);
        const text = document.createElementNS('http://www.w3.org/2000/svg','text');
        text.setAttribute('x', x0+a*scale);
        text.setAttribute('y', y0+(b+pixel*.34)*scale);
        text.setAttribute('font-size', pixel*scale);
        text.setAttribute('text-anchor','middle');
        text.textContent = name;
        $('names').append(text);
        break;
      }
    }
    cursor();
  }
  function cursor() {
    const [,x,y,,az] = path[current-first];
    attr('ship','transform','translate('+x+' '+(-y)+') rotate('+az+') scale('+scale+')');
    if (source === 'compare') {
      const [,oldX,oldY] = previous[current-media.a];
      attr('past','transform','translate('+oldX+' '+(-oldY)+') scale('+scale+')');
    }
  }
  function setScene(s) {
    shot = s;
    line = path.slice(s.a-first, s.b-first+1);
    $('shotId').textContent = s.code + ' / ' + shots.length;
    $('optics').textContent = s.lens + ' mm　' + s.beats + ' 拍';
    $('name').textContent = s.name;
    $('chapters').value = s.a;
    $('shotLink').href = 'HDU-review-xiasha76.html#'+s.code;
    $('sameFrame').hidden = !native.has(s.code);
    const grade = s.code === 'D08' || s.code === 'D15';
    $('shadeRow').hidden = !print(source) || enhanced(source);
    if (players.detail) {
      if (enhanced(source) && source !== fineMode) {
        fineMode = source;
        setupCues();
      }
      const fine = players[fineMode].cues.some(c => c.code === s.code);
      $('detailRow').hidden = !enhanced(source) && !(source === 'shade' && fine);
      $('swapDetail').disabled = !fine;
      $('swapDetail').textContent = fine ?
        '同帧看' + (enhanced(source) ? '树荫版' : players[fineMode].title) + ' · D' : '本镜与树荫版相同';
      for (const node of $('detailCues').children) {
        node.setAttribute('aria-current', String(node.dataset.shot === s.code));
      }
    }
    $('swapGrade').disabled = !grade;
    $('swapGrade').textContent = grade ?
      '同帧看'+(source === 'shade' ? '正片' : '树荫版')+' · A' : '仅这两镜有变化';
    attr('route', 'd', track(line));
    const half = 36 * 18 / s.lens;
    attr('sight','d','M0 0L'+(-half)+' -36L'+half+' -36Z');
    const zz = line.map(r => r[3]), top = Math.max(...zz), low = Math.min(...zz);
    const dy = Math.max(.5, top-low);
    const rising = 'M'+zz.map((z,i) =>
      (300*i/(zz.length-1)).toFixed(3)+','+(40-35*(z-low)/dy).toFixed(3)).join(' ');
    attr('elevation','d',rising);
    attr('fill','d',rising+'L300 45H0Z');
    attr('plot','aria-label',s.name+'，高度 '+low.toFixed(1)+' 至 '+top.toFixed(1)+' 米，点击定位');
    fitMap();
  }
  // Half-second aggregates from the 76 master. A clip retains the master
  // coordinate and a jump outside it returns to the full film.
  let beatShown = -1;
  const beatRows = data.rhythm;
  function beatJump(index) {
    const row = beatRows[index];
    if (row) go(row.frame);
  }
  function beatReadout(n,reset) {
    if (!beatRows.length) return;
    const i = Math.floor((n-first)/12);
    if (i === beatShown && !reset) return;
    beatShown = i;
    const r = beatRows[i], name = shotFor(n).name;
    const place = '第 '+(i+1)+' / '+beatRows.length+' 拍';
    $('meterPosition').textContent = place;
    $('beatScene').textContent = r.shot+'　'+name;
    $('beatTime').textContent = r.sec.toFixed(1)+' 秒起';
    $('beatPower').textContent = r.dbfs.toFixed(1)+' dBFS';
    $('beatMove').textContent = r.median_speed.map(x=>x.toFixed(1)).join(' / ')+' px';
    $('beatCoverage').textContent = ' 这一拍约有 '+r.coverage.toFixed(1)+'% 的像素通过跟踪检查。';
    $('beatSelect').value = i+1;
    attr('beatSelect','aria-valuetext',place+'，'+name+'，帧 '+r.frame);
    attr('beatCursor','x',i*6);
    attr('beatNeedle','transform','translate('+(i*6+3)+' 0)');
    $('priorBeat').disabled = i === 0;
    $('nextBeat').disabled = i === beatRows.length-1;
  }
  function beatSetup() {
    if (!beatRows.length) return;
    const bars = (base, height) => beatRows.map((r,i) => {
      const z = Math.max(.4,Math.min(56,height(r))).toFixed(2);
      return 'M'+(6*i+.55)+' '+base+'v-'+z+'h4.9v'+z+'Z';
    }).join('');
    attr('mixBars','d',bars(60,r=>(r.dbfs+48)*56/36));
    attr('edgeBars','d',bars(125,r=>r.median_speed[1]*56/24));
    attr('flowBars','d',bars(125,r=>r.median_speed[0]*56/24));
    attr('cutTicks','d',shots.map(s=>'M'+((s.a-first)/2)+' 0v126').join(''));
    $('beatSelect').addEventListener('input',e=>beatJump(e.target.valueAsNumber-1));
    $('priorBeat').addEventListener('click',()=>beatJump(beatShown-1));
    $('nextBeat').addEventListener('click',()=>beatJump(beatShown+1));
    for (const b of document.querySelectorAll('[data-stop]')) {
      b.addEventListener('click',()=>go(Number(b.dataset.stop)));
    }
    $('rhythm').hidden = false;
  }
  function paint(n, force=false) {
    n = clamp(media,n);
    if (!force && n === current) return;
    current = n;
    beatReadout(n,force);
    if (force || !shot || !inRange(shot,n)) setScene(shotFor(n));
    const ix = n-shot.a;
    attr('done','d',track(line.slice(0,ix+1)));
    cursor();
    const left = line[Math.max(ix-1,0)], right = line[Math.min(ix+1,line.length-1)];
    $('speed').textContent = ((right[5]-left[5])*fps/(right[0]-left[0])).toFixed(1);
    $('height').textContent = line[ix][3].toFixed(1);
    attr('cursor','transform','translate('+(300*ix/(shot.b-shot.a))+' 0)');
    $('into').href = 'HDU-walk-xiasha76.html#frame-'+n;
    if (document.activeElement !== frame || force) frame.value = n;
    range.value = n;
    range.style.setProperty('--pos',(100*(n-media.a)/(media.b-media.a))+'%');
    attr('timebar','aria-valuetext', tc(n-media.a)+'，第 '+n+' 帧');
    $('clock').textContent = tc(n-media.a)+'.'+pad((n-media.a)%fps);
    $('back').disabled = n === media.a || preview;
    $('forward').disabled = n === media.b || preview;
  }
  function savePosition() {
    if (preview || !ready) return;
    const link = '#'+source+'-F'+current;
    if (location.hash !== link) history.replaceState(null, '', link);
  }
  function showMessage(text) {
    if (text) hold.hidden = true;
    $('message').textContent = text;
    $('message').hidden = !text;
  }
  function readClock() {
    if (!ready || video.seeking || pending !== undefined) return;
    paint(media.a + Math.floor(video.currentTime*fps+1e-5));
  }
  function follow() {
    if (!painting || callback !== undefined || video.paused) return;
    const version = generation;
    callback = video.requestVideoFrameCallback((_,meta) => {
      if (version !== generation) return;
      callback = undefined;
      if (ready && !video.paused && !video.seeking && pending === undefined)
        paint(media.a + Math.round(meta.mediaTime*fps));
      follow();
    });
  }
  function updatePlay() {
    const live = !video.paused;
    attr('playIcon','href', live ? '#stop':'#start');
    attr('play','aria-label', live ? '暂停':'播放');
    if (live) follow();
  }
  async function start() {
    const token = generation;
    try { await video.play(); }
    catch (e) {
      if (generation === token && e.name !== 'AbortError')
        showMessage('浏览器无法播放当前影片，请使用下方文件链接打开。');
    }
  }
  function toggle() {
    if (!video.paused) { video.pause(); return; }
    if (video.ended || current === media.b) seek(media.a);
    start();
  }
  function seek(n) {
    n = clamp(media,n);
    pending = n;
    paint(n);
    if (!ready) return;
    // Land just inside the requested frame, including on short clips with B frames.
    const t = n === media.a ? 0 : (n-media.a+.16)/fps;
    if (Math.abs(video.currentTime-t) < 1e-6 && !video.seeking) {
      pending = undefined;
      return;
    }
    video.currentTime = t;
  }
  function go(n, remember=true) {
    if (!inRange(media,n)) { load(source === 'span' ? 'master' : 'film',n,remember); return; }
    video.pause();
    seek(n);
    if (remember) savePosition();
  }
  function load(mode, n, remember=true) {
    const next = players[mode];
    if (!inRange(next,n)) n = next.a;
    if (mode === source) { go(n,remember); return; }
    if (print(source) && print(mode) && n === current) retain();
    else hold.hidden = true;
    generation++;
    if (callback !== undefined) video.cancelVideoFrameCallback(callback);
    callback = undefined;
    ready = false;
    video.pause();
    source = mode;
    media = next;
    pending = n;
    updatePlanned = remember;
    showMessage('');
    const pair = mode === 'compare';
    $('screen').classList.toggle('duet',pair);
    $('labels').hidden = !pair;
    attr('previous','d',pair ? track(previous):'');
    $('past').style.display = pair ? '':'none';
    attr('monitor','aria-label',pair ? '同步对照，左侧第 74 版，右侧第 76 版' : '逐光 · '+next.title);
    tabs.forEach(t => t.setAttribute('aria-pressed', String(t.dataset.source === source)));
    range.min = media.a;
    range.max = media.b;
    $('length').textContent = ' / '+tc(media.b-media.a+1);
    $('rail').replaceChildren();
    const ticks = media === players.seasons || pair ?
      Array.from({length:15}, (_,i) => media.a+12*(i+1)) :
      shots.map(s => s.a).filter(a => a>media.a && a<=media.b);
    for (const t of ticks) {
      const tick = document.createElement('i');
      tick.style.left = (100*(t-media.a)/(media.b-media.a))+'%';
      $('rail').append(tick);
    }
    paint(n,true);
    updatePlay();
    if (preview) return;
    if (video.hasAttribute('src') || n !== first) video.removeAttribute('poster');
    video.src = next.src;
    video.load();
  }
  function fromHash() {
    if (scope.open) scope.close();
    const cue = location.hash.slice(1).replace(/^duo-(\d{5})$/, 'film-F$1');
    const m = /^(film|shade|detail|master|span|seasons|context|compare)(?:-(F\d{5}|D\d{2}))?$/.exec(cue);
    if (!m || !players[m[1]]) {
      if (!source) load(players.master ? 'master' : 'film',first,false);
      return;
    }
    const [,target,ref] = m;
    const at = !ref ? players[target].a : ref[0]==='F' ? Number(ref.slice(1)) :
      shots.find(s=>s.code===ref)?.a;
    load(target,at,false);
  }

  // Native inspection is isolated from the film clock. A distributed copy
  // has the selected originals and every video frame. Only the local index
  // opts into reading all of the original 72-sample PNG caches.
  const scope = $('scope'), stage = $('scopeScreen'), scan = $('scan');
  const fullCache = location.protocol === 'file:' &&
    new URLSearchParams(location.search).has('originals');
  let take, block, at, raw = false, pixel = false, drag, timer, serial = 0;
  let player, requested, presented, lastFocus;
  function centerPixel(x=.5,y=.5) {
    stage.style.setProperty('--width', (3840/devicePixelRatio)+'px');
    stage.style.setProperty('--height', (2160/devicePixelRatio)+'px');
    stage.toggleAttribute('data-pixel',pixel);
    attr('scopeZoom','aria-pressed',String(pixel));
    stage.scrollLeft = pixel ? stage.scrollWidth*x - stage.clientWidth/2 : 0;
    stage.scrollTop = pixel ? stage.scrollHeight*y - stage.clientHeight/2 : 0;
  }
  function release() {
    if (player) {
      if (requested !== undefined) player.cancelVideoFrameCallback(requested);
      player.onerror = player.onloadedmetadata = player.onseeked = player.onloadeddata = null;
      player.removeAttribute('src');
      player.load();
      player = requested = presented = undefined;
    }
    stage.replaceChildren();
  }
  function status(message='') {
    $('scopeError').hidden = !message;
    $('scopeError').textContent = message;
  }
  function readNative(n, wantPng) {
    if (!scope.open) return;
    const stamp = ++serial;
    clearTimeout(timer);
    at = clamp(block,n);
    scan.value = at;
    const original = fullCache || take.pins.includes(at);
    raw = wantPng && original;
    const local = at - block.a;
    const url = raw ? take.root+at+'.png' : take.src;
    const kind = raw ? 'PNG 渲染原图' : '4K 视频帧';
    $('scopeFrame').textContent = 'F'+at;
    attr('scan','aria-valuetext','第 '+at+' 帧');
    $('scopeBack').disabled = at===block.a;
    $('scopeNext').disabled = at===block.b;
    $('scopeSwitch').disabled = !original;
    attr('scopeSwitch','aria-pressed',String(raw));
    $('scopeSwitch').textContent = raw ? '改看视频帧' : '看 PNG 原图';
    $('scopeSwitch').title = original ? '切换本帧画面来源' : '此帧可查看 4K 视频。下方帧号附有原图。';
    for (const pin of $('scopePins').querySelectorAll('button'))
      pin.setAttribute('aria-current',String(at===Number(pin.dataset.pin)));
    $('scopeFile').setAttribute('href',raw ? url : url+'#t='+((local+.25)/fps).toFixed(5));
    $('scopeFile').textContent = raw ? '打开 PNG ↗' : '播放单镜 ↗';
    $('scopeNote').textContent = '正在读取'+kind+'…';
    status();
    attr('scopeScreen','aria-busy','true');
    stage.removeAttribute('data-frame');
    const keep = pixel ? [(stage.scrollLeft+stage.clientWidth/2)/stage.scrollWidth,
                         (stage.scrollTop+stage.clientHeight/2)/stage.scrollHeight] : [.5,.5];
    let settled = false;
    function finish(error) {
      if (stamp!==serial || settled || !scope.open) return;
      settled = true;
      clearTimeout(timer);
      if (error) {
        status(error);
        release();
        $('scopeNote').textContent = raw ? '可切换至同帧 4K 视频。' : '可用本地播放器打开单镜。';
      } else {
        attr('scopeScreen','data-frame',at);
        $('scopeNote').textContent = kind+' · 3840 × 2160　'+
          (raw ? '时域处理前，原光比' : '已做时域处理，原光比')+'　← → 逐帧';
        centerPixel(...keep);
      }
      attr('scopeScreen','aria-busy','false');
    }
    timer = setTimeout(()=>finish('读取超时，请检查本地文件。'),12000);
    if (raw) {
      release();
      const still = new Image();
      still.draggable = false;
      still.alt = take.name+'，第 '+at+' 帧，渲染原图';
      still.onload = ()=>finish(still.naturalWidth===3840 && still.naturalHeight===2160 ?
        '' : '这张图的分辨率与原图记录不符。');
      still.onerror = ()=>finish('找不到原图。可切换到视频帧，或选择下方随包附带的原图。');
      stage.append(still);
      still.src = url;
      return;
    }
    const fresh = !player;
    if (fresh) {
      release();
      player = document.createElement('video');
      player.muted = true;
      player.playsInline = true;
      player.preload = 'auto';
      player.setAttribute('aria-label',take.name+'，4K 视频帧');
      stage.append(player);
    }
    const v = player;
    if (requested!==undefined) v.cancelVideoFrameCallback(requested);
    requested = undefined;
    function confirm() {
      if (v.readyState<2 || v.seeking || Math.floor(v.currentTime*fps+1e-5)!==local) return;
      if (!v.requestVideoFrameCallback || presented===local) finish();
    }
    function watch() {
      if (v.requestVideoFrameCallback) requested = v.requestVideoFrameCallback((_,info)=>{
        if (stamp!==serial || !scope.open) return;
        requested = undefined;
        presented = Math.round(info.mediaTime*fps);
        confirm();
        if (!settled) watch();
      });
    }
    function align() {
      if (v.videoWidth!==3840 || v.videoHeight!==2160 ||
          Math.abs(v.duration-(block.b-block.a+1)/fps)>.025) {
        finish('分辨率或时长与本镜头不符。');
        return;
      }
      if (v.seeking || Math.floor(v.currentTime*fps+1e-5)!==local) {
        presented = undefined;
        v.currentTime = (local+.3)/fps;
      }
      confirm();
    }
    v.onerror = ()=>finish('浏览器未能解码这段 4K 影片。');
    v.onloadedmetadata = align;
    v.onseeked = v.onloadeddata = confirm;
    watch();
    if (fresh) v.src = url;
    else if (v.readyState>=1) align();
  }
  function magnify(n, png) {
    block = shotFor(n);
    if (!block || !native.has(block.code) || scope.open) return;
    take = native.get(block.code);
    lastFocus = document.activeElement;
    video.pause();
    $('scopeTitle').textContent = block.code+'　'+take.name;
    scan.min = block.a;
    scan.max = block.b;
    const pins = $('scopePins');
    pins.replaceChildren(document.createTextNode(fullCache ? '原图选帧' : '随包原图'));
    for (const frame of take.pins) {
      const btn = document.createElement('button');
      btn.type = 'button';
      btn.textContent = frame;
      btn.dataset.pin = frame;
      btn.addEventListener('click',()=>readNative(frame,true));
      pins.append(btn);
    }
    scope.showModal();
    pixel = false;
    centerPixel();
    readNative(n,png);
  }
  $('sameFrame').addEventListener('click',()=>magnify(current,fullCache || native.get(shot.code)?.pins.includes(current)));
  for (const b of document.querySelectorAll('[data-original]'))
    b.addEventListener('click',()=>magnify(Number(b.dataset.original),true));
  $('scopeClose').addEventListener('click',()=>scope.close());
  $('scopeLocate').addEventListener('click',()=>{
    scope.close();
    go(at);
    video.scrollIntoView({block:'center'});
    lastFocus = $('sameFrame');
  });
  scope.addEventListener('close',()=>{
    if (scope.open) return;
    serial++;
    clearTimeout(timer);
    release();
    drag = undefined;
    $('scopeFile').removeAttribute('href');
    if (lastFocus && lastFocus.isConnected) lastFocus.focus({preventScroll:true});
  });
  function advance(i) { if (inRange(block,at+i)) readNative(at+i,raw); }
  $('scopeBack').addEventListener('click',()=>advance(-1));
  $('scopeNext').addEventListener('click',()=>advance(1));
  $('scopeSwitch').addEventListener('click',()=>readNative(at,!raw));
  $('scopeZoom').addEventListener('click',()=>{pixel=!pixel;centerPixel();});
  stage.addEventListener('dblclick',e=>{
    if (!stage.hasAttribute('data-frame')) return;
    const r = stage.getBoundingClientRect();
    const scale = Math.min(r.width/3840,r.height/2160);
    const x = .5 + (e.clientX-r.left-r.width/2)/(3840*scale);
    const y = .5 + (e.clientY-r.top-r.height/2)/(2160*scale);
    if (!pixel && (x<0 || x>1 || y<0 || y>1)) return;
    pixel = !pixel;
    centerPixel(x,y);
  });
  scan.addEventListener('input',()=>readNative(scan.valueAsNumber,raw));
  scope.addEventListener('keydown',e=>{
    if (e.altKey || e.ctrlKey || e.metaKey || e.target===scan) return;
    if (e.key==='ArrowLeft' || e.key==='ArrowRight') {
      e.preventDefault();
      advance(e.key==='ArrowLeft' ? -1 : 1);
    }
  });
  stage.addEventListener('pointerdown',e=>{
    if (!pixel || e.pointerType==='touch' || e.button!==0) return;
    drag = [e.clientX+stage.scrollLeft, e.clientY+stage.scrollTop];
    stage.setPointerCapture(e.pointerId);
  });
  stage.addEventListener('pointermove',e=>{
    if (drag && stage.hasPointerCapture(e.pointerId)) {
      stage.scrollLeft = drag[0]-e.clientX;
      stage.scrollTop = drag[1]-e.clientY;
    }
  });
  stage.addEventListener('lostpointercapture',()=>{drag=undefined;});
  video.addEventListener('loadedmetadata',() => {
    if (video.readyState<1 || video.currentSrc !== new URL(media.src,location.href).href) return;
    if (Math.abs(video.duration-(media.b-media.a+1)/fps) > .025) {
      showMessage('影片时长与分镜不符。请检查文件版本。');
      return;
    }
    ready = true;
    video.playbackRate = Number($('rate').value);
    seek(pending ?? current);
    if (updatePlanned) savePosition();
    updatePlanned = false;
  });
  video.addEventListener('error',() => {
    if (video.error) showMessage('无法载入影片。请检查下方文件与网页是否保留了原目录结构。');
  });
  video.addEventListener('seeked',() => {
    if (!ready || video.seeking) return;
    pending = undefined;
    readClock();
    reveal();
  });
  video.addEventListener('canplay',reveal);
  video.addEventListener('timeupdate',() => {
    if (!painting) readClock();
  });
  video.addEventListener('play', updatePlay);
  video.addEventListener('pause',() => {
    updatePlay();
    if (!ready || !video.paused || pending !== undefined || video.seeking) return;
    // A compositor may have submitted one more frame than the audio clock.
    // Pause on the frame shown by the instrument, seek into its presentation
    // interval and let seeked confirm. Keep native end-of-media behaviour.
    if (!video.ended) {
      const at = clamp(media, media.a + Math.floor(video.currentTime*fps + 1e-5));
      seek(painting && Math.abs(current-at) <= 1 ? current : at);
    }
    savePosition();
  });
  video.addEventListener('ended',() => {
    if (ready) { paint(media.b); savePosition(); }
  });
  const step = k => go(clamp(media,current+k));
  function mute() { video.muted = !video.muted; }
  async function full() {
    try {
      if (document.fullscreenElement) await document.exitFullscreen();
      else if (video.requestFullscreen) await video.requestFullscreen();
      else if (video.webkitEnterFullscreen) video.webkitEnterFullscreen();
      else throw new Error('unavailable');
    } catch (_) { showMessage('当前浏览器不支持全屏播放。'); }
  }
  video.controls = false;
  $('controls').hidden = false;
  if ('ResizeObserver' in window) new ResizeObserver(fitMap).observe($('mapArea'));
  else window.addEventListener('resize',fitMap);
  if (preview) {
    load('seasons',players.seasons.a,false);
    for (const elem of document.querySelectorAll('button,select,input')) elem.disabled = true;
    for (const link of document.links) if (!link.getAttribute('href').startsWith('#')) link.removeAttribute('href');
    return;
  }
  beatSetup();
  window.addEventListener('hashchange',fromHash);
  tabs.forEach(t => t.addEventListener('click', () => {
    if (t.dataset.source !== source) load(t.dataset.source,current);
  }));
  function setupCues() {
    $('detailCues').replaceChildren();
    for (const cue of players[fineMode].cues) {
      const element = document.createElement('button');
      element.type = 'button';
      element.dataset.shot = cue.code;
      element.textContent = cue.label;
      element.title = cue.code + ' · F' + cue.frame;
      element.addEventListener('click', () => load(fineMode,cue.frame));
      $('detailCues').append(element);
    }
  }
  if (players.detail) {
    setupCues();
    $('swapDetail').addEventListener('click', () => {
      load(enhanced(source) ? 'shade' : fineMode,current);
    });
  }
  for (const elem of document.querySelectorAll('[data-shade]')) {
    elem.addEventListener('click',() => {
      load('shade',Number(elem.dataset.shade));
      $('tabs').scrollIntoView({block:'start'});
    });
  }
  $('swapGrade').addEventListener('click',() => {
    load(source === 'shade' ? 'film' : 'shade',current);
  });
  for (const elem of document.querySelectorAll('[data-cue]')) {
    elem.addEventListener('click',() => {
      const n = Number(elem.dataset.cue);
      if (print(source)) load('seasons',n);
      else go(n);
      $('tabs').scrollIntoView({block:'start'});
    });
  }
  range.addEventListener('input',() => go(range.valueAsNumber,false));
  range.addEventListener('change',savePosition);
  $('play').addEventListener('click', toggle);
  video.addEventListener('click', toggle);
  $('back').addEventListener('click',() => step(-1));
  $('forward').addEventListener('click',() => step(1));
  $('rate').addEventListener('change',e => {video.playbackRate = Number(e.target.value);});
  $('repeat').addEventListener('click',() => {
    video.loop = !video.loop;
    attr('repeat','aria-pressed',String(video.loop));
  });
  $('mute').addEventListener('click', mute);
  video.addEventListener('volumechange', () => {
    attr('speaker','href',video.muted ? '#off' : '#on');
    attr('mute','aria-label',video.muted ? '打开声音':'静音');
  });
  $('full').addEventListener('click',full);
  $('chapters').addEventListener('change',e => go(Number(e.target.value)));
  $('plot').addEventListener('click',e => {
    const rect = $('plot').getBoundingClientRect();
    go(clamp(shot,shot.a+Math.round((e.clientX-rect.left)/rect.width*(shot.b-shot.a))));
  });
  frame.addEventListener('focus',() => {video.pause(); frame.select();});
  frame.addEventListener('input',() => frame.setCustomValidity(''));
  frame.addEventListener('blur',e => {
    if (!$('frameForm').contains(e.relatedTarget)) {
      frame.value = current;
      frame.setCustomValidity('');
    }
  });
  $('frameForm').addEventListener('submit',e => {
    e.preventDefault();
    const n = Number(frame.value);
    if (n<first || n>last) {
      frame.setCustomValidity('请输入 '+first+' 至 '+last+' 之间的帧号。');
      frame.reportValidity();
      return;
    }
    go(n);
    frame.value = current;
    frame.blur();
  });
  document.addEventListener('keydown',e => {
    if (scope.open || e.altKey || e.ctrlKey || e.metaKey ||
        e.target.closest('input,select,textarea,[contenteditable]')) return;
    const k = e.key.toLowerCase();
    if (k===' ' && e.target.closest('button,a,summary')) return;
    if (k===' ') toggle();
    else if (k==='arrowleft') step(-1);
    else if (k==='arrowright') step(1);
    else if (k==='a' && !$('shadeRow').hidden && !e.repeat) $('swapGrade').click();
    else if (k==='d' && !$('detailRow').hidden && !e.repeat) $('swapDetail').click();
    else if (k==='k' && !$('sameFrame').hidden && !e.repeat) $('sameFrame').click();
    else if (k==='f') full();
    else if (k==='m') mute();
    else return;
    e.preventDefault();
  });
  fromHash();
})();
