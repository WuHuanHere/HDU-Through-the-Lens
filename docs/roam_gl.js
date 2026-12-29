// Tileable light and coverage mask. Branches are part of the exported mesh.
// Curved leaflets are generated once, in memory. Both the sun and eye passes
// sample the same world coordinates. There are no camera-facing planes.
function leafPattern(gl){
    const n=768, image=document.createElement('canvas');
    image.width=image.height=n;
    const ctx=image.getContext('2d');
    let seed=91712;
    function rnd(){
        seed=(Math.imul(1664525,seed)+1013904223)>>>0;
        return seed/4294967296;
    }
    for(let i=0;i<872;++i){
        const x=rnd()*n,y=rnd()*n,angle=rnd()*Math.PI*2;
        const w=21+rnd()*29, light=.5+.5*rnd();
        const stamps=[];
        for(let h=1;h<6;h++){
            for(let s=-1;s<=1;s+=2){
                const dir=s*(.75+rnd()*.57)-.34*h/5;
                const reach=w*(.20+rnd()*.36)*(1.-h*.048);
                const tone=Math.round((99+148*rnd())*light);
                stamps.push([h*w*.18,dir,reach,reach*(.115+.18*rnd()),tone]);
            }
        }
        for(let k=-1;k<=1;++k)for(let j=-1;j<=1;++j){
            const a=x+k*n,b=y+j*n;
            if(a< -88||b< -88||a>n+88||b>n+88)continue;
            ctx.setTransform(1,0,0,1,a,b);
            ctx.rotate(angle);
            ctx.beginPath();
            ctx.moveTo(0,0);ctx.lineTo(w,0);
            ctx.strokeStyle='rgb(68,65,55)';ctx.lineWidth=1.14;ctx.stroke();
            for(const [p,d,L,r,c] of stamps){
                ctx.save();
                ctx.translate(p,0);ctx.rotate(d);
                ctx.beginPath();ctx.moveTo(0,0);
                ctx.bezierCurveTo(.15*L,-r,.58*L,-1.3*r,L,.02*r);
                ctx.bezierCurveTo(.4*L,1.15*r,0,1.04*r,0,0);
                ctx.fillStyle='rgb('+c+','+Math.min(c+31,255)+','+(255-c)+')';
                ctx.fill();
                ctx.beginPath();ctx.moveTo(0,0);ctx.lineTo(L*.79,-.012*r);
                ctx.lineWidth=.66;ctx.strokeStyle='rgba(228,248,108,.48)';ctx.stroke();
                ctx.restore();
            }
        }
    }
    const mask=gl.createTexture();
    gl.activeTexture(gl.TEXTURE2);
    gl.bindTexture(gl.TEXTURE_2D,mask);
    gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA,gl.RGBA,gl.UNSIGNED_BYTE,image);
    gl.generateMipmap(gl.TEXTURE_2D);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.activeTexture(gl.TEXTURE0);
}

// A continuous 3D density field for the openings between sprays of leaves.
// The same field is sampled at the same physical point by the eye, the sun
// and the lake. Even at a grazing angle a row of holes cannot collapse
// into one long stripe. The small texture is built only once per session.
function branchVolume(gl){
    const n=96, grid=new Uint8Array(2*n*n*n);
    const sum=new Float32Array(n*n*n);
    let seed=47368;
    function octave(size,weight){
        const random=new Float32Array(size*size*size);
        for(let i=0;i<random.length;++i){
            seed=(Math.imul(1664525,seed)+1013904223)>>>0;
            random[i]=seed/4294967296-.5;
        }
        const lo=new Uint16Array(n),hi=new Uint16Array(n),a=new Float32Array(n);
        for(let j=0;j<n;++j){
            const p=j*size/n,k=Math.floor(p),u=p-k;
            lo[j]=k;hi[j]=(k+1)%size;a[j]=u*u*(3-2*u);
        }
        let t=0;
        for(let z=0;z<n;z++)for(let y=0;y<n;y++){
            const k=lo[z]*size*size,l=hi[z]*size*size;
            const A=k+lo[y]*size,B=k+hi[y]*size,C=l+lo[y]*size,D=l+hi[y]*size;
            const sy=a[y],sz=a[z],j0=(1-sy)*(1-sz),j1=sy*(1-sz),j2=(1-sy)*sz,j3=sy*sz;
            for(let x=0;x<n;++x){
                const i=lo[x],j=hi[x];
                const s=random[A+i]*j0+random[B+i]*j1+random[C+i]*j2+random[D+i]*j3;
                const e=random[A+j]*j0+random[B+j]*j1+random[C+j]*j2+random[D+j]*j3;
                sum[t++]+=weight*(s+(e-s)*a[x]);
            }
        }
    }
    function channel(k,contrast){
        for(let i=0;i<sum.length;i++){
            grid[2*i+k]=Math.min(255,Math.max(0,Math.round(127.5+sum[i]*contrast)));
        }
        sum.fill(0);
    }
    octave(5,.46);octave(11,.34);octave(24,.25);octave(43,.19);channel(0,353);
    octave(16,.55);octave(35,.52);octave(64,.34);channel(1,339);
    gl.activeTexture(gl.TEXTURE4);
    const tex=gl.createTexture();
    gl.bindTexture(gl.TEXTURE_3D,tex);
    gl.texImage3D(gl.TEXTURE_3D,0,gl.RG8,n,n,n,0,gl.RG,gl.UNSIGNED_BYTE,grid);
    gl.generateMipmap(gl.TEXTURE_3D);
    gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
    gl.texParameteri(gl.TEXTURE_3D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
    gl.activeTexture(gl.TEXTURE0);
}
// Z is up. Bearings increase clockwise from north, as in the Blender route checks.
const dot=(a,b)=>a[0]*b[0]+a[1]*b[1]+a[2]*b[2];
const unit=v=>{const m=Math.hypot(...v);return v.map(x=>x/m);};
const cross=(a,b)=>[a[1]*b[2]-b[1]*a[2],a[2]*b[0]-b[2]*a[0],a[0]*b[1]-b[0]*a[1]];
const delta=(a,b)=>a.map((x,i)=>x-b[i]);
const scaled=(v,k)=>v.map(x=>x*k);
const plus=(a,b,k=1)=>a.map((x,i)=>x+(k*b[i]));
let sun=unit(sunVector);
const rad=Math.PI/180;
function basis(heading,pitch,bank=0){
    const a=heading*rad,p=pitch*rad;
    const right=[Math.cos(a),-Math.sin(a),0];
    const forward=[Math.cos(p)*Math.sin(a),Math.cos(p)*Math.cos(a),Math.sin(p)];
    const up=cross(right,forward);
    if(!bank)return [right,up,forward];
    const c=Math.cos(bank*rad),s=Math.sin(bank*rad);
    return [right.map((v,i)=>c*v+s*up[i]),up.map((v,i)=>c*v-s*right[i]),forward];
}
function projection(eye,axes,w,h,far,near=.24,ortho=false){
    const [r,u,d]=axes;
    const x=scaled(r,1/w),y=scaled(u,1/h);
    const z=scaled(d,ortho?2/(far-near):(far+near)/(far-near));
    const b=ortho?-(far+near)/(far-near):-2*far*near/(far-near);
    return new Float32Array([
        x[0],y[0],z[0],ortho?0:d[0], x[1],y[1],z[1],ortho?0:d[1],
        x[2],y[2],z[2],ortho?0:d[2],
        -dot(x,eye),-dot(y,eye),b-dot(z,eye),ortho?1:-dot(d,eye)
    ]);
}
function mirrored(view,height){
    const flip=a=>[a[0],a[1],-a[2]];
    const {eye,right,up,fwd}=view;
    return {...view,eye:[eye[0],eye[1],2*height-eye[2]],
            right:flip(right),up:flip(up),fwd:flip(fwd)};
}
function nearestWater(view,water){
    const {cells,step,height}=water;
    const {eye,wx,wy,rx,ry,right,up,fwd,limit}=view;
    const r=.75*step;
    let best=Infinity;
    for(let i=0;i<cells.length;i+=2){
        const x=cells[i]-eye[0],y=cells[i+1]-eye[1],z=height-eye[2];
        const d=x*fwd[0]+y*fwd[1]+z*fwd[2];
        if(d<-r||d>=limit+r || x*x+y*y>=best)continue;
        if(Math.abs(x*right[0]+y*right[1]+z*right[2])>wx*d+r*rx ||
           Math.abs(x*up[0]+y*up[1]+z*up[2])>wy*d+r*ry)continue;
        best=x*x+y*y;
    }
    return Math.max(0,Math.sqrt(best)-r);
}
function ensure(ok,reason){
    if(!ok) throw Error(reason);
}
async function inflate(text,size){
    const bytes=typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(text):
        Uint8Array.from(atob(text),c=>c.charCodeAt(0));
    const stream=new Blob([bytes]).stream().pipeThrough(new DecompressionStream('deflate'));
    const raw=await new Response(stream).arrayBuffer();
    ensure(raw.byteLength===size,'分块长度与清单不一致');
    return raw;
}
function link(gl,vs,fs){
    const handle=gl.createProgram(),u=Object.create(null);
    for(const [type,source] of [[gl.VERTEX_SHADER,vs],[gl.FRAGMENT_SHADER,fs]]){
        const code=gl.createShader(type);
        gl.shaderSource(code,source);
        gl.compileShader(code);
        ensure(gl.getShaderParameter(code,gl.COMPILE_STATUS),gl.getShaderInfoLog(code));
        gl.attachShader(handle,code);
        gl.deleteShader(code);
    }
    gl.linkProgram(handle);
    ensure(gl.getProgramParameter(handle,gl.LINK_STATUS),gl.getProgramInfoLog(handle));
    for(let i=0;i<gl.getProgramParameter(handle,gl.ACTIVE_UNIFORMS);++i){
        const k=gl.getActiveUniform(handle,i).name;
        u[k]=gl.getUniformLocation(handle,k);
    }
    return {handle,u};
}
function pool(gl,where,data,usage){
    const buffer=gl.createBuffer();
    gl.bindBuffer(where,buffer);
    gl.bufferData(where,data,usage || gl.STATIC_DRAW);
    return buffer;
}

// Reverse the little-endian byte packing for each integer component.
// Typed-array addition is modulo the component width.
function unpackPlanes(buffer,offset,count,cols,Type){
    const raw=new Uint8Array(buffer,offset,count*cols*Type.BYTES_PER_ELEMENT);
    const values=new Type(count*cols);
    const bytes=new Uint8Array(values.buffer);
    const span=cols*Type.BYTES_PER_ELEMENT;
    for(let k=0;k<span;++k){
        for(let p=k,i=k*count,end=i+count;i<end;++i,p+=span)bytes[p]=raw[i];
    }
    for(let j=cols;j<values.length;++j)values[j]+=values[j-cols];
    return values;
}
function receiverPixels(raw,count){
    const texels=new Uint8Array(3*count);
    const src=new Uint8Array(raw);
    ensure(src.length===texels.length,'低处光照数据损坏');
    for(let i=0,j=0;i<count;++i,j+=3){
        texels[j]=src[i];
        texels[j+1]=src[i+count];
        texels[j+2]=src[i+2*count];
    }
    return texels;
}
function upload(gl,meta,buffer,offset){
    const [count,lod,n,start,step,center,r,layer]=meta;
    const max=lod[0];
    const vao=gl.createVertexArray();
    gl.bindVertexArray(vao);
    pool(gl,gl.ARRAY_BUFFER,unpackPlanes(buffer,offset,count,4,Uint16Array));
    gl.enableVertexAttribArray(0);
    gl.vertexAttribIPointer(0,4,gl.UNSIGNED_SHORT,8,0);
    offset+=8*count;
    const small=count<65536;
    const Indices=small?Uint16Array:Uint32Array;
    pool(gl,gl.ELEMENT_ARRAY_BUFFER,unpackPlanes(buffer,offset,max,3,Indices));
    offset+=small?(6*max+(max%2)*2):12*max;
    const type=small?gl.UNSIGNED_SHORT:gl.UNSIGNED_INT;
    const item={vao,lod,n,start,step,center,r,layer,type};
    if(n){
        const trans=new Float32Array(buffer,offset,n*12).slice();
        item.buffer=pool(gl,gl.ARRAY_BUFFER,48*n,gl.DYNAMIC_DRAW);
        for(let j=1;j<=3;++j){
            gl.enableVertexAttribArray(j);
            gl.vertexAttribPointer(j,4,gl.FLOAT,false,48,16*(j-1));
            gl.vertexAttribDivisor(j,1);
        }
        item.trans=trans;
        item.data=new Float32Array(12*n);
        item.bounds=new Float32Array(4*n);
        item.levels=new Uint8Array(n);
        const [x,y,z]=center,vals=item.bounds;
        for(let i=0;i<n;++i){
            const b=i*12,j=4*i;
            let scale=0;
            for(let k=0;k<3;++k){
                const p=b+k*4;
                vals[j+k]=trans[p]*x+trans[p+1]*y+trans[p+2]*z+trans[p+3];
                scale=Math.max(scale,trans[b+k]**2+trans[b+4+k]**2+trans[b+8+k]**2);
            }
            vals[j+3]=Math.sqrt(scale)*r;
        }
        offset+=48*n;
    }
    gl.bindVertexArray(null);
    return [item,offset];
}
// Screen radii for the two vegetation thresholds, distances to each
// architectural band, minimum projected radius, and two radii for
// clustered figures, vines, and stone inscriptions respectively.
function settings(light,moving,shadow=false){
    if(shadow)return light?[4096,315,-1,-1,9,29,6,420,104]:
                            [430,136,5,14,41,106,2.9,252,54];
    if(light)return moving?[2048,434,-1,-1,4,38,5.7,237,72]:
                           [390,132,3,16,53,137,1.74,101,22];
    return moving?[309,94,11,35,90,205,1.46,86,22]:
                  [222,59,20,52,132,274,1.02,67,15];
}
function collect(item,p,shadow){
    const {eye,right,up,fwd,wx,wy,rx,ry,limit,focal,focus,ref}=p;
    const {n,bounds,layer,center,levels}=item;
    let count=0;
    const flat=n===0;
    for(let i=0;i<(n||1);++i){
        const idx=4*i;
        const x=(flat?center[0]:bounds[idx])-eye[0];
        const y=(flat?center[1]:bounds[idx+1])-eye[1];
        const z=(flat?center[2]:bounds[idx+2])-eye[2];
        const r=flat?item.r:bounds[idx+3];
        const depth=fwd[0]*x+fwd[1]*y+fwd[2]*z;
        if(depth>limit+r || depth+(shadow?limit:0)<-r)continue;
        const d=shadow?1.:depth;
        if(Math.abs(x*right[0]+y*right[1]+z*right[2])>d*wx+rx*r ||
           Math.abs(x*up[0]+y*up[1]+z*up[2])>d*wy+ry*r) continue;
        const xd=x+ref[0],yd=y+ref[1],zd=z+ref[2];
        const near=Math.max(.125,Math.sqrt(xd*xd+yd*yd+zd*zd)-r);
        if(!shadow && near>limit)continue;
        const radiusPixels=focal*r/Math.max(near,r*.52);
        if(radiusPixels<focus[6])continue;
        let level;
        if(layer>=0){
            if(layer>=6){
                // The longest steel web spans almost the entire gate. Switch
                // ring counts as a unit so tiny triangles never break the arc.
                level=shadow?2:(+(radiusPixels<(focus[0]>=390?1700:1020))+
                                (radiusPixels<(focus[0]>=390?810:420)));
            }else if(layer>=3){
                level=+(radiusPixels<focus[7])+(radiusPixels<focus[8]);
            }else{
                level=+(radiusPixels<focus[0])+(radiusPixels<focus[1]);
            }
            if(layer%3!==level)continue;
        }else{
            level=+(near>focus[2])+(near>focus[3])+(near>focus[4])+(near>focus[5]);
        }
        if(!item.lod[level])continue;
        if(flat) return item.lod[level];
        levels[i]=level+1;
        ++count;
    }
    return count;
}
function draw(gl,program,items,clip,view,shadow=false){
    const {handle,u}=program;
    gl.useProgram(handle);
    gl.uniformMatrix4fv(u.clip,false,clip);
    gl.uniform1i(u.palette,0);
    if(u.fronds)gl.uniform1i(u.fronds,2);
    if(u.boughs)gl.uniform1i(u.boughs,4);
    let calls=0,triangles=0,instances=0;
    for(const item of items){
        const {vao,lod,n,start,step,buffer,data,trans,levels,layer}=item;
        const visible=collect(item,view,shadow);
        if(!visible)continue;
        gl.bindVertexArray(vao);
        gl.uniform3fv(u.start,start);
        gl.uniform3fv(u.stepv,step);
        if(u.crown){
            const c=item.center;
            gl.uniform4f(u.crown,c[0],c[1],c[2],layer>=0 && layer<3 ? 1/Math.max(.025,item.r) : 0);
        }
        if(!n){
            gl.drawElements(gl.TRIANGLES,3*visible,item.type,0);
            triangles+=visible;
            ++calls;
            continue;
        }
        for(let level=0;level<lod.length;++level){
            if(layer>=0 && level!==layer%3)continue;
            let k=0;
            for(let i=0;i<n;++i){
                if(levels[i]!==level+1)continue;
                levels[i]=0;
                const j=i*12;
                for(let a=0;a<12;++a)data[k++]=trans[j+a];
            }
            if(k===0)continue;
            gl.bindBuffer(gl.ARRAY_BUFFER,buffer);
            gl.bufferSubData(gl.ARRAY_BUFFER,0,data,0,k);
            gl.drawElementsInstanced(gl.TRIANGLES,3*lod[level],item.type,0,k/12);
            triangles+=lod[level]*(k/12);
            instances+=k/12;
            ++calls;
        }
    }
    gl.bindVertexArray(null);
    return {calls,triangles,instances};
}


class Handbook {
    constructor(canvas){
        const gl=this.gl=canvas.getContext('webgl2',{alpha:false,antialias:true,
            preserveDrawingBuffer:false,powerPreference:'high-performance'});
        ensure(gl,'设备未启用 WebGL 2');
        this.coverage=gl.getParameter(gl.SAMPLES)>1;
        this.canvas=canvas;
        this.sky=link(gl,skyVS,skyFS);
        this.paint=link(gl,surfaceVS,shadeFS);
        this.fast=link(gl,surfaceVS,motionFS);
        this.shoreline=link(gl,surfaceVS,mirrorFS);
        this.depth=link(gl,surfaceVS,shadowFS);
        leafPattern(gl);
        branchVolume(gl);
        this.model=[];
        this.last=null;
        gl.vertexAttrib4f(1,1,0,0,0);
        gl.vertexAttrib4f(2,0,1,0,0);
        gl.vertexAttrib4f(3,0,0,1,0);
        this.soft=gl.getParameter(gl.VERSION).includes('SwiftShader');
        const info=gl.getExtension('WEBGL_debug_renderer_info');
        if(info)this.soft=/SwiftShader|llvmpipe|software/i.test(gl.getParameter(info.UNMASKED_RENDERER_WEBGL));
        this.shadow(gl,Math.min(gl.getParameter(gl.MAX_TEXTURE_SIZE),this.soft?1024:2048));
        this.mode=this.soft?'light':'normal';
        gl.enable(gl.DEPTH_TEST);
        gl.depthFunc(gl.LEQUAL);
    }
    shadow(gl,size){
        this.atlas=size;
        this.shadowTex=gl.createTexture();
        gl.activeTexture(gl.TEXTURE1);
        gl.bindTexture(gl.TEXTURE_2D,this.shadowTex);
        gl.texStorage2D(gl.TEXTURE_2D,1,gl.DEPTH_COMPONENT24,size,size);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_MODE,gl.COMPARE_REF_TO_TEXTURE);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_COMPARE_FUNC,gl.LEQUAL);
        this.frame=gl.createFramebuffer();
        gl.bindFramebuffer(gl.FRAMEBUFFER,this.frame);
        gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.TEXTURE_2D,this.shadowTex,0);
        gl.drawBuffers([gl.NONE]);
        gl.readBuffer(gl.NONE);
        ensure(gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE,'无法分配光照缓存');
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        gl.activeTexture(gl.TEXTURE0);
    }
    async sunlight(info){
        const gl=this.gl;
        const layout=info.distant.layout;
        const [width,height,x0,x1,y0,scale,cut]=layout;
        ensure(width>cut&&cut>0&&scale>0&&width*height<16000000,'光照范围异常');
        const large=Math.max(width,height)<=gl.getParameter(gl.MAX_TEXTURE_SIZE);
        const bytes=large?new Uint8Array(await inflate(ui('sunMap').textContent,2*width*height)):new Uint8Array(2);
        ui('sunMap').remove();
        gl.activeTexture(gl.TEXTURE3);
        this.distant=gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D,this.distant);
        gl.texStorage2D(gl.TEXTURE_2D,1,gl.RG8,large?width:1,large?height:1);
        gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,large?width:1,large?height:1,gl.RG,gl.UNSIGNED_BYTE,bytes);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
        gl.activeTexture(gl.TEXTURE0);
        for(const prog of [this.paint,this.fast,this.shoreline]){
            gl.useProgram(prog.handle);
            gl.uniform1i(prog.u.backSun,3);
            gl.uniform4f(prog.u.layoutSun,x0,x1,y0,large?scale:0);
            gl.uniform1f(prog.u.cutSun,cut);
        }
        ensure(gl.getError()===gl.NO_ERROR,'无法读取日照数据');
    }
    async receivers(info){
        // The receiver height is a coordinate, not a colour. Filter only
        // samples from the same surface in the shader, never with colour mips.
        const gl=this.gl,limit=gl.getParameter(gl.MAX_TEXTURE_SIZE);
        const names=['school','east','garden'];
        const contact=info.contact;
        ensure(contact.schema===2 && info.sun.every((x,i)=>x===contact.campus.ray[i]),
               '地面光影与场景不匹配');
        this.receiving=names.every(key=>{
            const [,,w,h,r]=contact.regions[key];
            return Math.max(w,h)*r<=limit;
        });
        for(const [i,name] of names.entries()){
            const tag=ui('lit-'+name);
            const [x,y,s,t,res]=contact.regions[name];
            const w=this.receiving?s*res:1,h=this.receiving?t*res:1;
            ensure(w*h<=16777216 && Math.min(w,h)>0 && tag,'地面光照范围不符');
            const texels=this.receiving?
                receiverPixels(await inflate(tag.textContent,3*w*h),w*h):new Uint8Array(3);
            tag.remove();
            const unit=7+i;
            gl.activeTexture(gl.TEXTURE0+unit);
            gl.bindTexture(gl.TEXTURE_2D,gl.createTexture());
            gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGB8,w,h);
            gl.pixelStorei(gl.UNPACK_ALIGNMENT,1);
            gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,w,h,gl.RGB,gl.UNSIGNED_BYTE,texels);
            gl.pixelStorei(gl.UNPACK_ALIGNMENT,4);
            for(const axis of [gl.TEXTURE_WRAP_S,gl.TEXTURE_WRAP_T])
                gl.texParameteri(gl.TEXTURE_2D,axis,gl.CLAMP_TO_EDGE);
            for(const f of [gl.TEXTURE_MIN_FILTER,gl.TEXTURE_MAG_FILTER])
                gl.texParameteri(gl.TEXTURE_2D,f,gl.NEAREST);
            for(const prog of [this.paint,this.fast,this.shoreline]){
                gl.useProgram(prog.handle);
                gl.uniform1i(prog.u['lit_'+name],unit);
                gl.uniform3f(prog.u['area_'+name],x,y,res);
                gl.uniform1i(prog.u.useReceivers,Number(this.receiving));
            }
        }
        gl.activeTexture(gl.TEXTURE0);
        ensure(gl.getError()===gl.NO_ERROR,'无法读取场地光照');
    }
    async surfaces(data){
        const gl=this.gl;
        const {side,layers}=data;
        const chunks=[...document.querySelectorAll('.grain')];
        ensure(side===512 && layers.length===9 && chunks.length===layers.length,'材质清单不完整');
        gl.activeTexture(gl.TEXTURE6);
        const atlas=this.atlasGrain=gl.createTexture();
        const target=gl.TEXTURE_2D_ARRAY;
        gl.bindTexture(target,atlas);
        gl.texStorage3D(target,1+Math.log2(side),gl.RGBA8,side,side,layers.length);
        const size=side*side,combined=new Uint8Array(size*4);
        for(let j=0;j<chunks.length;j++){
            const block=chunks[j];
            const bytes=new Uint8Array(await inflate(block.textContent,size*4));
            block.remove();chunks[j]=null;
            for(let i=0;i<size;i++){
                combined[4*i]=bytes[i];
                combined[4*i+1]=bytes[i+size];
                combined[4*i+2]=bytes[i+size*2];
                combined[4*i+3]=bytes[i+size*3];
            }
            gl.texSubImage3D(target,0,0,0,j,side,side,1,gl.RGBA,gl.UNSIGNED_BYTE,combined);
        }
        gl.generateMipmap(target);
        gl.texParameteri(target,gl.TEXTURE_MIN_FILTER,gl.LINEAR_MIPMAP_LINEAR);
        gl.texParameteri(target,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
        const ext=gl.getExtension('EXT_texture_filter_anisotropic');
        if(ext&&!this.soft)gl.texParameterf(target,ext.TEXTURE_MAX_ANISOTROPY_EXT,
                                    Math.min(4,gl.getParameter(ext.MAX_TEXTURE_MAX_ANISOTROPY_EXT)));
        for(const program of [this.paint,this.fast]){
            if(!program.u.surfaces)continue;
            gl.useProgram(program.handle);
            gl.uniform1i(program.u.surfaces,6);
        }
        gl.activeTexture(gl.TEXTURE0);
        ensure(gl.getError()===gl.NO_ERROR,'无法读取地表和墙面');
    }
    async build(info,parts,show){
        const gl=this.gl;
        this.water=info.water;
        ensure(this.water.height<0 && this.water.cells.length%2===0,'缺少水面数据');
        this.lake(gl);
        ensure(info.format==='planes-1' && new Uint8Array(new Uint16Array([1]).buffer)[0]===1,'此浏览器的数据格式不兼容');
        if(info.sun){
            ensure(info.sun.length===3 && info.sun.every(Number.isFinite)
                && Math.abs(Math.hypot(...info.sun)-1)<.001 && info.sun[2]>.015,'光源方向不符合当前日景');
            sun=unit(info.sun);
        }
        await this.sunlight(info);
        await this.receivers(info);
        await this.surfaces(info.surfaces);
        ensure(info.bundles.length===parts.length && info.colors.length/4<=gl.getParameter(gl.MAX_TEXTURE_SIZE),'数据长度超过支持范围');
        gl.activeTexture(gl.TEXTURE0);
        const palette=gl.createTexture();
        gl.bindTexture(gl.TEXTURE_2D,palette);
        gl.texStorage2D(gl.TEXTURE_2D,1,gl.RGBA8,info.colors.length/4,1);
        gl.texSubImage2D(gl.TEXTURE_2D,0,0,0,info.colors.length/4,1,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array(info.colors));
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.NEAREST);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.NEAREST);
        for(const [i,[size,rows]] of info.bundles.entries()){
            const node=parts[i];
            let raw=await inflate(typeof node==='string'?node:node.textContent,size);
            if(typeof node!=='string'){node.remove();parts[i]=null;}
            let offset=0;
            for(const row of rows){
                let mesh;
                [mesh,offset]=upload(gl,row,raw,offset);
                this.model.push(mesh);
            }
            raw=null;
            ensure(offset===size && gl.getError()===gl.NO_ERROR,'场景数据读取失败');
            show((i+1)/parts.length);
        }
        this.loaded=true;
    }
    lake(gl){
        const target=this.reflection=gl.createFramebuffer();
        const color=gl.createTexture(),depth=gl.createRenderbuffer();
        gl.activeTexture(gl.TEXTURE5);
        gl.bindTexture(gl.TEXTURE_2D,color);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,gl.LINEAR);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE);
        gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE);
        gl.bindFramebuffer(gl.FRAMEBUFFER,target);
        gl.framebufferTexture2D(gl.FRAMEBUFFER,gl.COLOR_ATTACHMENT0,gl.TEXTURE_2D,color,0);
        gl.bindRenderbuffer(gl.RENDERBUFFER,depth);
        gl.framebufferRenderbuffer(gl.FRAMEBUFFER,gl.DEPTH_ATTACHMENT,gl.RENDERBUFFER,depth);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        this.sizeLake=(w,h)=>{
            if(w===this.wetX&&h===this.wetY)return;
            gl.activeTexture(gl.TEXTURE5);
            gl.bindTexture(gl.TEXTURE_2D,color);
            gl.texImage2D(gl.TEXTURE_2D,0,gl.RGBA8,w,h,0,gl.RGBA,gl.UNSIGNED_BYTE,null);
            gl.bindRenderbuffer(gl.RENDERBUFFER,depth);
            gl.renderbufferStorage(gl.RENDERBUFFER,gl.DEPTH_COMPONENT24,w,h);
            gl.bindRenderbuffer(gl.RENDERBUFFER,null);
            gl.activeTexture(gl.TEXTURE0);
            this.wetX=w;this.wetY=h;
        };
        this.sizeLake(1,1);
    }
    horizon(view){
        const gl=this.gl,{eye,wx,wy,right,up,fwd}=view;
        gl.useProgram(this.sky.handle);
        gl.uniform3fv(this.sky.u.eye,eye);
        gl.uniform3fv(this.sky.u.sun,sun);
        gl.uniformMatrix3fv(this.sky.u.axes,false,[...scaled(right,wx),...scaled(up,wy),...fwd]);
        gl.drawArrays(gl.TRIANGLES,0,3);
    }
    onWater(view,moving){
        const light=this.mode==='light';
        const d=nearestWater(view,this.water);
        this.mirrorStat=null;
        const stop=(light&&moving?68:172)+.65*view.eye[2];
        if(d>=stop)return 0;
        const gl=this.gl,b=this.shoreline;
        const v=mirrored(view,this.water.height);
        v.limit=Math.min(view.limit,(light&&moving?195:393)+1.75*view.eye[2]);
        v.focus=(light&&moving)?[2500,450,-1,-1,4,32,4,184,81]:[480,105,-1,9,36,119,1.6,165,37];
        const edge=light?(moving?236:530):(moving?620:1050);
        const scale=Math.min(1,edge/Math.max(gl.drawingBufferWidth,gl.drawingBufferHeight));
        const w=Math.max(1,Math.round(scale*gl.drawingBufferWidth));
        const h=Math.max(1,Math.round(scale*gl.drawingBufferHeight));
        v.focal=h/(2*v.wy);
        this.sizeLake(w,h);
        gl.bindFramebuffer(gl.FRAMEBUFFER,this.reflection);
        const ok=gl.checkFramebufferStatus(gl.FRAMEBUFFER)===gl.FRAMEBUFFER_COMPLETE;
        if(!ok){gl.bindFramebuffer(gl.FRAMEBUFFER,null);return 0;}
        gl.viewport(0,0,w,h);
        gl.clear(gl.DEPTH_BUFFER_BIT);
        const clip=projection(v.eye,[v.right,v.up,v.fwd],v.wx,v.wy,v.limit,.14);
        gl.useProgram(b.handle);
        gl.uniform3fv(b.u.eye,v.eye);
        gl.uniform3fv(b.u.sun,sun);
        gl.uniform1f(b.u.fogEnd,v.limit);
        gl.uniform1f(b.u.plane,this.water.height);
        this.mirrorStat=draw(gl,b,this.model,clip,v);
        this.horizon(v);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
        return Math.min(1,(stop-d)/36);
    }
    updateShadows(eye,dir,force){
        const c=plus(eye,dir,9);
        c[2]=Math.max(4,eye[2]*.37);
        if(!force && this.last && Math.hypot(...delta(c,this.last))<(this.mode==='light'?15:9))return;
        const gl=this.gl;
        const radius=46,limit=210;
        const fwd=scaled(sun,-1);
        const right=unit(cross(fwd,[0,0,1])),up=cross(right,fwd);
        // Keep the same texel centres as the camera moves.
        const spacing=2*radius/this.atlas;
        let focus=c;
        for(const axis of [right,up]){
            const pos=dot(axis,focus);
            focus=plus(focus,axis,spacing*Math.round(pos/spacing)-pos);
        }
        this.last=focus;
        this.lamp=projection(focus,[right,up,fwd],radius,radius,limit,-limit,true);
        gl.bindFramebuffer(gl.FRAMEBUFFER,this.frame);
        gl.viewport(0,0,this.atlas,this.atlas);
        gl.clear(gl.DEPTH_BUFFER_BIT);
        const setup={eye:focus,right,up,fwd,wx:radius,wy:radius,rx:1,ry:1,
            limit,focal:600,ref:delta(focus,eye),focus:settings(this.mode==='light',false,true)};
        this.shadowStat=draw(gl,this.depth,this.model,this.lamp,setup,true);
        gl.bindFramebuffer(gl.FRAMEBUFFER,null);
    }
    render(state,moving){
        const {eye,yaw,pitch,fov}=state;
        const gl=this.gl;
        const axes=basis(yaw,pitch,state.bank),[right,up,fwd]=axes;
        const light=this.mode==='light';
        const cap=light?(moving?548:1280):(moving?1380:2240);
        const canvas=this.canvas;
        const w=canvas.clientWidth,h=canvas.clientHeight;
        if(!w || !h || gl.isContextLost())return;
        const scale=Math.min(devicePixelRatio,cap/w,cap*.76/h);
        if(canvas.width!==Math.round(w*scale)||canvas.height!==Math.round(h*scale)){
            canvas.width=Math.round(w*scale);
            canvas.height=Math.round(h*scale);
        }
        const wy=Math.tan(fov*Math.PI/360);
        const wx=wy*(state.native?16/9:w/h);
        const limit=Math.max(eye[2]*3,(light&&moving?255:610)+(Math.max(0,eye[2]-20)*1.8));
        const clip=projection(eye,axes,wx,wy,limit,Math.max(.125,eye[2]*.003));
        const focus=settings(light,moving);
        const setup={eye,right,up,fwd,wx,wy,rx:Math.hypot(1,wx),ry:Math.hypot(1,wy),limit,
                    focal:canvas.height/(2*wy),focus,ref:[0,0,0]};
        this.updateShadows(eye,fwd,false);
        const mirror=this.onWater(setup,moving);
        gl.viewport(0,0,canvas.width,canvas.height);
        gl.clear(gl.DEPTH_BUFFER_BIT);
        const paint=light&&moving?this.fast:this.paint;
        const {u}=paint;
        gl.useProgram(paint.handle);
        gl.uniform1i(u.palette,0);
        gl.uniform1i(u.shadows,1);
        gl.uniform1i(u.shore,5);
        gl.uniform1f(u.plane,this.water.height);
        gl.uniform2f(u.screen,gl.drawingBufferWidth,gl.drawingBufferHeight);
        gl.uniform1f(u.mirror,mirror);
        gl.uniform3fv(u.eye,eye);
        gl.uniform3fv(u.sun,sun);
        gl.uniform1f(u.fogEnd,limit);
        if(u.rtex)gl.uniform1f(u.rtex,1/this.atlas);
        gl.uniformMatrix4fv(u.light,false,this.lamp);
        gl.uniform1i(u.alphaCoverage,this.coverage?1:0);
        if(this.coverage)gl.enable(gl.SAMPLE_ALPHA_TO_COVERAGE);
        const start=performance.now();
        const counts=draw(gl,paint,this.model,clip,setup);
        if(this.coverage)gl.disable(gl.SAMPLE_ALPHA_TO_COVERAGE);
        this.horizon(setup);
        this.stat={...counts,submit:Math.round(performance.now()-start),width:canvas.width,height:canvas.height,mirror,
                   reflected:this.mirrorStat?this.mirrorStat.triangles:0};
        return this.stat;
    }
}
