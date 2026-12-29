/**
 * Independent readback in JavaScript. Run with Node from the project root.
 * Only load local, reviewed sources. Parse the exported HTML as data.
 * No browser, GPU, service, external module or network access is required.
 */
'use strict';
const fs=require('node:fs');
const {createInterface}=require('node:readline');
const {createHash}=require('node:crypto');
const {inflateSync}=require('node:zlib');
const assert=require('node:assert/strict');
const edition=process.env.HDU_WALK_EDITION||'73';
assert(['73','74','76'].includes(edition));
const file=process.argv[2] || 'output/HDU-walk-xiasha'+edition+'.html';
const report=process.argv[3] || 'data/metadata/xiasha'+edition+'-web.json';
const text=p=>fs.readFileSync(p,'utf8');
const sha=buf=>createHash('sha256').update(buf).digest('hex');
const doc=JSON.parse(text(report));
assert.equal(doc.edition,'xiasha'+edition);

// This evaluates only the two repository files. An HTML file supplied
// as an argument is never evaluated, nor can it specify any source paths.
const source=['docs/roam_shader.js','docs/roam_gl.js'].map(p=>{
    const raw=text(p);
    assert.equal(sha(raw),doc.script_sha256[p],p);
    return raw;
}).join('\n');
const {unpackPlanes,basis,projection,mirrored,nearestWater,receiverPixels}=
    new Function(source+'\nreturn {unpackPlanes,basis,projection,mirrored,nearestWater,receiverPixels}')();
const counts={groups:0,triangles:0,vertices:0,raw_bytes:0};
let small=0,wide=0,blocks=0;

function expand(row,expected){
    assert(expected>0&&expected<=80000000);
    const compressed=Buffer.from(row,'base64');
    const out=inflateSync(compressed,{maxOutputLength:expected});
    assert.equal(out.length,expected);
    if(out.byteOffset===0&&out.byteLength===out.buffer.byteLength)return out.buffer;
    return out.buffer.slice(out.byteOffset,out.byteOffset+out.byteLength);
}

function packet(row,header,slots){
    const [length,groups,signature]=header;
    const bytes=expand(row,length);
    const sum=createHash('sha256');
    let off=0;
    for(const [n,levels,copies,origin,step,centre,radius,layer] of groups){
        const cols=n<65536?Uint16Array:Uint32Array;
        const v=unpackPlanes(bytes,off,n,4,Uint16Array);
        assert(n>0&&step.every(p=>p>0)&&radius>0&&layer>=-1&&layer<9);
        assert.equal(levels.length,5);
        assert(levels.every((q,i)=>q>=0&&(!i||q<=levels[i-1])));
        assert([...origin,...step,...centre,radius].every(Number.isFinite));
        for(let i=3;i<v.length;i+=4)assert(v[i]<slots);
        sum.update(v);off+=v.byteLength;
        const ind=unpackPlanes(bytes,off,levels[0],3,cols);
        for(let j=0;j<ind.length;++j)assert(ind[j]<n);
        sum.update(ind);off+=ind.byteLength;
        if(off%4){
            assert.equal(new DataView(bytes).getUint16(off,true),0);
            off+=2;
        }
        const trans=new Float32Array(bytes,off,12*copies);
        assert(trans.every(Number.isFinite));
        sum.update(trans);off+=trans.byteLength;
        counts.groups++;
        counts.triangles+=levels[0];
        counts.vertices+=n;
        if(n<65536)small++;else wide++;
    }
    assert.equal(sum.digest('hex'),signature);
    assert.equal(off,bytes.byteLength);
    counts.raw_bytes+=off;
}

function testMirror(water){
    const eye=[128,26,1.15],wy=Math.tan(25*Math.PI/180),wx=wy*1920/1080;
    const matrix=q=>projection(q.eye,[q.right,q.up,q.fwd],wx,wy,400,.14);
    function project(p,m){
        const q=Array.from({length:4},(_,j)=>m[12+j]+p.reduce((s,x,i)=>s+x*m[4*i+j],0));
        return q.map(v=>v/q[3]);
    }
    const {height}=water;
    const [right,up,fwd]=basis(-95.98,5.115);
    const view={eye,right,up,fwd,wx,wy,rx:Math.hypot(1,wx),ry:Math.hypot(1,wy),limit:400};
    assert(nearestWater(view,water)<40);
    let samples=0,maxPx=0;
    for(let yaw=0;yaw<360;yaw+=15)for(let pitch=-68;pitch<=48;pitch+=8){
        const [right,up,fwd]=basis(yaw,pitch);
        const v={...view,right,up,fwd};
        const m=mirrored(v,height);
        const a=matrix(v),b=matrix(m);
        for(let x=-40;x<=270;x+=18)for(let y=-32;y<167;y+=5){
            const p=[x,y,height],u=project(p,a),q=project(p,b);
            if(Math.max(...u.slice(0,3).map(Math.abs))>1)continue;
            assert(nearestWater(v,{height,cells:[x,y],step:8})<=400);
            maxPx=Math.max(maxPx,Math.abs(u[0]-q[0])*960,Math.abs(u[1]-q[1])*540);
            samples++;
        }
    }
    assert(samples>22000&&maxPx<.01);
    return {samples,maxPx};
}

function checkApproach(g){
    const {encoded,...receipt}=g;
    assert.deepEqual(receipt,doc.approach);
    const cells=new Uint8Array(expand(encoded,g.w*g.h));
    assert.equal(sha(cells),g.sha256);
    assert.equal(cells.filter(i=>i!==255).length,g.checks.walkable);
    assert.equal(g.levels_mm.length,27);
    for(let i=1;i<=26;i++){
        const rise=g.levels_mm[i]-g.levels_mm[i-1];
        assert(rise>=143&&rise<=187);
        assert(g.levels_mm[i]<2530||g.levels_mm[i]>2550);
    }
    for(const [x,n] of g.checks.sample_lines){
        const col=Math.floor((x-g.x)*g.res);
        const row=Math.floor(((x===g.checks.start[0]?g.checks.start[1]:523.05)-g.y)*g.res);
        const crossed=[];
        for(let j=row;j<row+n;j++){
            const q=cells[j*g.w+col];
            if(q!==crossed.at(-1))crossed.push(q);
        }
        assert.deepEqual(crossed,Array.from({length:27},(_,i)=>i));
        const stop=g.y+(row+n+.5)/g.res;
        const divider=Math.abs(Math.abs(x-3)-3.65)<.001;
        assert(divider ? stop>536.62&&stop<536.76 : stop>537.1&&stop<537.26);
        for(let j=row+n;j<g.h;j++)assert.equal(cells[j*g.w+col],255);
    }
    console.log('STAIRS',g.checks.sample_lines.length,'routes',g.checks.walkable,'cells');
}

function checkFilm({first,last,frames}){
    const film=text('data/metadata/'+(edition==='76'?'xiasha76-explore-flight.json':'xiasha72-positions.json'));
    assert.equal(sha(film),doc.flight.film_source);
    const audit=JSON.parse(film);
    const updated=JSON.parse(text('data/metadata/'+doc.edition+'-positions.json')).flight;
    const old=edition==='76'?updated:audit.flight;
    if(edition==='76'){
        assert.equal(audit.scene_sha256,doc.scene_sha256);
        assert.deepEqual(audit.issues,[]);
        assert.equal(audit.shots.length,21);
        for(const shot of audit.shots){
            for(let j=shot.first;j<=shot.last;j++)assert.equal(frames[j-first][6],shot.lens);
            for(const key of shot.samples){
                const p=frames[key.frame-first];
                assert(Math.hypot(...p.slice(0,3).map((x,i)=>x-key.position[i]))<.0001);
                assert(Math.abs(key.bank_degrees-p[5])<.00001);
            }
        }
        assert(Math.abs(old[57237-first][2]-319.835)<.08);
    }else assert.deepEqual(old,updated);
    assert.equal(old.length,2304);
    assert.deepEqual([first,last,frames.length],[56001,58304,2304]);
    const fixed=frames.map(row=>row.map(v=>Math.round(v*1e6)));
    assert.equal(sha(JSON.stringify(fixed)),doc.flight.view_signature);
    const rad=Math.PI/180;
    let maxPx=0,maxM=0;
    for(let i=0;i<frames.length;i++){
        const [x,y,z,a,b,c,lens]=frames[i],eye=[x,y,z];
        const [n,u,v,w,heading]=old[i];
        assert.equal(first+i,n);
        assert.equal(a,heading%360);
        assert(lens>0&&lens<=100&&Math.abs(b)<85&&Math.abs(c)<45);
        maxM=Math.max(maxM,Math.hypot(x-u,y-v,z-w));
        const tx=18/lens,ty=tx*9/16;
        const m=projection(eye,basis(a,b,c),tx,ty,610,.125);
        // Project a 16:9 sensor in three steps, without calling the app's
        // basis routine for the test targets. Include all four frame corners.
        for(const h of [-1,0,1])for(const k of [-1,0,1]){
            const H=tx*h*Math.cos(c*rad)-ty*k*Math.sin(c*rad);
            const U=tx*h*Math.sin(c*rad)+ty*k*Math.cos(c*rad);
            const D=Math.cos(b*rad)-U*Math.sin(b*rad);
            const target=[x+12*(D*Math.sin(a*rad)+H*Math.cos(a*rad)),
                          y+12*(D*Math.cos(a*rad)-H*Math.sin(a*rad)),
                          z+12*(Math.sin(b*rad)+U*Math.cos(b*rad)),1];
            const r=j=>target.reduce((s,v,n)=>s+v*m[4*n+j],0);
            const depth=r(3);
            assert(depth>11.99&&depth<12.01);
            maxPx=Math.max(maxPx,Math.abs(r(0)/depth-h)*1920,Math.abs(r(1)/depth-k)*1080);
        }
    }
    assert(maxM<.0001&&maxPx<.1);
    return {frames:frames.length,maxM,maxPx};
}

function checkWalk(header,floor,deck){
    const raw=text('data/metadata/'+doc.edition+'-positions.json');
    assert.equal(sha(raw),doc.paths_sha256);
    const checked=JSON.parse(raw);
    const out={};
    for(const side of ['east','west']){
        const {delta,pitch}=header.walks[side];
        assert.deepEqual(delta,checked.walks[side]);
        assert.equal(pitch.length,delta.length);
        let x=0,y=0,tilt=0,z=null,step=0;
        for(let i=0;i<delta.length;++i){
            x+=delta[i][0];y+=delta[i][1];
            tilt+=pitch[i];
            assert(Math.abs(tilt)<80000);
            const east=Math.fround(x*.001),north=Math.fround(y*.001);
            const d=header.deck;
            const fine=(east>=d.x+1&&east<d.x+d.w/d.res-1&&north>=d.y+1&&north<d.y+d.h/d.res-1);
            const site=fine?d:header.floor;
            const u=Math.floor((east-site.x)*site.res),v=Math.floor((north-site.y)*site.res);
            assert(u>=0&&u<site.w&&v>=0&&v<site.h);
            const at=(fine?deck:floor)[u+v*site.w];
            assert(at<253);
            if(z!==null)step=Math.max(step,Math.abs(at-z));
            z=at;
        }
        assert(step<=32);
        out[side]={samples:delta.length,largestStepCM:step};
        assert.equal(out[side].samples,doc.step_samples[side][0]);
    }
    return out;
}

function checkReceivers(bytes,name){
    const g=doc.contact.regions[name];
    const n=g[2]*g[3]*g[4]*g[4];
    const spec=doc.contact.layers[name];
    const raw=expand(bytes,3*n);
    const planes=new Uint8Array(raw);
    assert.equal(sha(planes),spec.sha256);
    const rgb=receiverPixels(raw,n);
    let live=0,sky=0,sun=0;
    for(let k=0,j=0;k<n;k++,j+=3){
        const a=rgb[j],b=rgb[j+1],h=rgb[j+2];
        assert(a===planes[k]&&b===planes[n+k]&&h===planes[2*n+k]);
        if(h!==0){live++;sky+=a;sun+=b;}
        else assert(!(a||b));
    }
    assert.equal(live,spec.covered);
    assert(Math.abs(sky/live/255-spec.mean_sky_blocked)<.00000051);
    assert(Math.abs(sun/live/255-spec.mean_sun_blocked)<.00000051);
    return live;
}

async function run(){
    assert.equal(fs.statSync(file).size,doc.page_bytes);
    const digest=createHash('sha256');
    const stream=fs.createReadStream(file);
    stream.on('data',buf=>digest.update(buf));
    const input=createInterface({input:stream,crlfDelay:Infinity});
    let data,floor,deck,solar,layer=0;
    const ground={};
    const grain='<script type="application/octet-stream" class="grain">';
    const tag='<script type="application/octet-stream" class="packet">';
    for await(const line of input){
        if(!line.startsWith('<script '))continue;
        const lighting=/^<script type="application\/octet-stream" id="lit-(school|east|garden)">/.exec(line);
        if(lighting){
            const key=lighting[1];
            assert(line.endsWith('</script>') && !ground[key]);
            ground[key]=checkReceivers(line.slice(lighting[0].length,-9),key);
            continue;
        }
        if(line.startsWith(grain)){
            assert(line.endsWith('</script>'));
            const {side,layers}=data.surfaces;
            const tex=expand(line.slice(grain.length,-9),side*side*4);
            assert.equal(sha(new Uint8Array(tex)),layers[layer].sha256);
            layer++;
            continue;
        }
        if(line.startsWith(tag)){
            assert(line.endsWith('</script>'));
            packet(line.slice(tag.length,-9),data.bundles[blocks++],data.colors.length/4);
            continue;
        }
        const m=/^<script id="(survey|deck|relief|sunMap)" type="application\/(?:json|octet-stream)">/.exec(line);
        if(!m)continue;
        assert(line.endsWith('</script>'));
        const q=line.slice(m[0].length,-9);
        if(m[1]==='survey'){
            assert(!data);
            data=JSON.parse(q);
            assert.equal(data.sha256,doc.scene_sha256);
            assert.deepEqual(data.places.map(p=>p.key),doc.presets);
            if(edition==='74'||edition==='76')checkApproach(data.approach);
            else assert(!data.approach);
            assert.deepEqual(data.distant,doc.sun);
            assert.deepEqual(data.surfaces,doc.surfaces);
            assert.deepEqual(data.contact,doc.contact);
            assert.deepEqual(data.sun,doc.contact.campus.ray);
            assert.equal(doc.contact.campus.scene_sha256,doc.scene_sha256);
            assert.equal(doc.contact.schema,2);
        }else if(m[1]==='deck'){
            deck=new Uint8Array(expand(q,data.deck.w*data.deck.h));
        }else if(m[1]==='relief'){
            floor=new Uint8Array(expand(q,data.floor.w*data.floor.h));
        }else{
            const [w,h]=doc.sun.layout;
            solar=sha(new Uint8Array(expand(q,w*h*2)));
            assert.equal(solar,doc.sun.sha256);
        }
    }
    assert(solar&&data&&floor&&deck&&wide>0&&small>0);
    assert.deepEqual(Object.keys(ground),['school','east','garden']);
    assert.equal(layer,9);
    assert.equal(digest.digest('hex'),doc.page_sha256);
    assert.equal(blocks,doc.packets);
    for(const [name,value] of Object.entries(counts))assert.equal(value,doc.counts[name]);
    const walk=checkWalk(data,floor,deck);
    const mirror=testMirror(data.water);
    const film=checkFilm(data.film);
    console.log(JSON.stringify({page:doc.page_sha256,blocks,small,wide,counts,layer,walk,mirror,film,solar,ground},null,2));
}
run().catch(e=>{console.error(e);process.exitCode=1;});
