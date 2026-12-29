// Light model for the survey viewport. The Cycles material trees stay in Blender.
const sunVector=[.498081,-.637514,.587785];
const surfaceVS=`#version 300 es
precision highp float;
layout(location=0) in uvec4 xyzKey;
layout(location=1) in vec4 rowX;
layout(location=2) in vec4 rowY;
layout(location=3) in vec4 rowZ;
uniform mat4 clip;
uniform vec3 start;
uniform vec3 stepv;
uniform highp sampler2D palette;
out vec3 world;
out vec3 relative;
uniform vec4 crown;
flat out vec4 chip;
void main(){
    vec4 q=vec4(vec3(xyzKey.xyz)*stepv+start,1.);
    world=vec3(dot(q,rowX),dot(q,rowY),dot(q,rowZ));
    vec3 uv=(q.xyz-crown.xyz)*crown.w;
    relative=vec3(dot(uv,rowX.xyz),dot(uv,rowY.xyz),dot(uv,rowZ.xyz));
    gl_Position=clip*vec4(world,1.);
    chip=texelFetch(palette,ivec2(int(xyzKey.w),0),0);
}`;

const greenery=`
uniform sampler2D fronds;
uniform highp sampler3D boughs;
uniform bool alphaCoverage;
in vec3 relative;
vec2 tuft(vec3 p){
    return texture(boughs,p*vec3(.132,.145,.172)).rg;
}
vec4 frond(vec3 position){
    // Shear the projection away from the world axes to keep it continuous
    // across the different faces and instances of one crown.
    vec2 uv=(position.xy+vec2(.739,-1.118)*position.z)*.368;
    vec2 alternate=(position.yz+vec2(-1.177,.641)*position.x)*.277;
    vec4 a=texture(fronds,uv),b=texture(fronds,alternate);
    return mix(a,b,smoothstep(.19,.79,a.a)*.35+.17);
}
float foliation(vec2 field,vec4 leaf,float fade){
    float broad=field.r-.46+.53*(field.g-.5);
    return mix(leaf.a-.435+.72*broad,broad+.085*(leaf.a-.53),fade);
}
float frondCoverage(float cut){
    if(!alphaCoverage)return step(0.,cut);
    float span=clamp(.69*fwidth(cut),.018,.29);
    return smoothstep(-span,span,cut);
}
void bladeLight(inout vec3 tint,inout float diffuse,vec3 n,vec3 key,vec3 dir){
    // Solid geometric blades already carry their own silhouette. Use the
    // same diffuse tint on both sides, with warm transmission into the eye.
    float cosine=dot(n,key);
    float across=max(0.,-cosine);
    float through=pow(max(0.,dot(dir,key)),3.);
    diffuse=.10+.66*max(cosine,0.)+(.34+.31*through)*across;
    tint*=mix(vec3(.82,.97,.89),vec3(1.09,1.05,.78),across*through);
}
`;
const shadowFS=`#version 300 es
precision highp float;
in vec3 world;
flat in vec4 chip;
`+greenery+`
void main(){
    if(abs(chip.w*255.-4.)<.4 && foliation(tuft(world),frond(world),.32)<.079)discard;
}
`;
const atmosphere=`
uniform vec3 sun;
uniform vec3 eye;
float hash2(vec2 p){
    vec3 v=fract(vec3(p.xyx)*vec3(.1031,.1030,.0973));
    v+=dot(v,v.yzx+33.33);
    return fract((v.x+v.y)*v.z);
}
float noise2(vec2 p){
    vec2 i=floor(p),u=fract(p);
    u=u*u*(3.-2.*u);
    return mix(mix(hash2(i),hash2(i+vec2(1,0)),u.x),
               mix(hash2(i+vec2(0,1)),hash2(i+vec2(1,1)),u.x),u.y);
}
vec3 haze(vec3 dir){
    float s=clamp(dot(dir,sun),0.,1.);
    return mix(vec3(.77,.833,.842),vec3(.99,.918,.751),s*s*s);
}
vec3 dome(vec3 dir){
    float s=max(0.,dot(dir,sun));
    vec3 air=haze(dir);
    float t=pow(max(0.,dir.z),.55);
    vec3 clear=mix(air,vec3(.272,.539,.805),min(t*1.28,1.));
    return clear+vec3(1.,.84,.64)*(.34*pow(s,15.)+.48*pow(s,250.));
}
vec3 airAt(vec3 toward,float depth){
    // Match the backdrop at the far plane, including upward-looking rays.
    // A constant horizon colour produces a bright rectangular silhouette.
    return mix(haze(toward),dome(toward),smoothstep(.53,.932,depth));
}
`;
const skyVS=`#version 300 es
precision highp float;
out vec2 uv;
void main(){
    uv=vec2(gl_VertexID==1?3.:-1., gl_VertexID==2?3.:-1.);
    gl_Position=vec4(uv,1.,1.);
}`;
const skyFS=`#version 300 es
precision highp float;
in vec2 uv;
out vec4 color;
uniform mat3 axes;
`+atmosphere+`
void main(){
    vec3 dir=normalize(axes*vec3(uv,1));
    vec3 air=dome(dir);
    if(dir.z>.015){
        vec2 p=(dir.xy/dir.z+eye.xy*.00031)*vec2(2.8,3.62)+vec2(42.,77.);
        vec2 n=vec2(noise2(p*.38),noise2(p*.52+.9));
        p+=n*.73;
        float cloud=.56*noise2(p)+.25*noise2(p*2.65)+.123*noise2(p*5.6)+.067*noise2(p*11.5);
        float vapour=smoothstep(.48,.79,cloud)*smoothstep(.026,.22,dir.z)*.72;
        air=mix(air,vec3(.998,.983,.94),vapour);
    }
    color=vec4(air,1.);
}`;
// Two metre-based tiles share a texture. Adjacent samples represent
// independent rays, so compare the four depths before interpolation.
const distantLight=`
uniform highp sampler2D backSun;
uniform vec4 layoutSun;
uniform float cutSun;
float occlusion(ivec2 uv,float height){
    vec2 pair=texelFetch(backSun,uv,0).rg;
    float top=dot(pair,vec2(255./256.,255.));
    return smoothstep(-.22,.22,height-top);
}
float farLight(vec3 pt,float cosine,bool simple){
    if(layoutSun.w==0.)return 1.;
    vec2 ground=pt.xy-pt.z*sun.xy/sun.z;
    float cell=layoutSun.w;
    bool east=ground.x>=layoutSun.y;
    vec2 uv=(ground-vec2(east?layoutSun.y:layoutSun.x,layoutSun.z))*cell-.5;
    vec2 size=vec2(textureSize(backSun,0));
    float width=east?size.x-cutSun:cutSun;
    float edge=min(min(uv.x,uv.y),min(width-uv.x,size.y-uv.y));
    if(edge<2.)return 1.;
    if(east)uv.x+=cutSun;
    float h=pt.z+.39+.54*(1.-cosine);
    if(simple)return .16+.84*occlusion(ivec2(uv+.5),h);
    ivec2 i=ivec2(uv);
    vec2 ratio=fract(uv);
    float lo=mix(occlusion(i,h),occlusion(i+ivec2(1,0),h),ratio.x);
    float hi=mix(occlusion(i+ivec2(0,1),h),occlusion(i+ivec2(1,1),h),ratio.x);
    return mix(1.,.09+.91*mix(lo,hi,ratio.y),smoothstep(2.,51.,edge));
}
`;
// Ground-level irradiance measured on the evaluated scene, including the
// foliage. Blue describes height in 1/128 metre increments, zero means no
// ground. Compare before interpolation, especially on the pergola steps.
const contactLight=`
uniform highp sampler2D lit_school;
uniform highp sampler2D lit_east;
uniform highp sampler2D lit_garden;
uniform vec3 area_school;
uniform vec3 area_east;
uniform vec3 area_garden;
uniform bool useReceivers;
vec3 groundTap(highp sampler2D tex,ivec2 at,float z){
    vec3 a=texelFetch(tex,at,0).rgb;
    float dz=abs(z+.32-a.b*(255./128.));
    float ok=step(.002,a.b)*(1.-smoothstep(.016,.067,dz));
    return vec3(a.rg,1.)*ok;
}
vec3 groundField(highp sampler2D tex,vec3 area,vec3 p){
    vec2 uv=(p.xy-area.xy)*area.z-.5;
    vec2 m=min(uv,vec2(textureSize(tex,0))-1.-uv);
    float edge=min(m.x,m.y);
    if(edge<=0.)return vec3(0.);
    ivec2 q=ivec2(uv);
    vec2 f=fract(uv);
    vec3 a=mix(groundTap(tex,q,p.z),groundTap(tex,q+ivec2(1,0),p.z),f.x);
    vec3 b=mix(groundTap(tex,q+ivec2(0,1),p.z),groundTap(tex,q+ivec2(1,1),p.z),f.x);
    return mix(a,b,f.y)*smoothstep(0.,area.z*1.5,edge);
}
void underSky(inout vec3 sky,inout float sunAccess,vec3 p,float up,int k,float d){
    if(!useReceivers || p.z>1.54 || p.z<-.25 || up<.54 || k==2 || k==4 || k==15)return;
    vec3 field;
    if(p.x>=area_east.x)field=groundField(lit_east,area_east,p);
    else field=groundField(lit_school,area_school,p);
    vec3 nearField=groundField(lit_garden,area_garden,p);
    field=nearField+field*(1.-nearField.z);
    float w=field.z*smoothstep(.54,.895,up);
    vec2 dark=field.xy/max(.0001,field.z);
    // Reserve diffuse bounce. The broad ground map and the projected
    // shadow map estimate one source: never multiply the two shadows.
    sky*=1.-w*min(.62,dark.x*1.31);
    float blend=mix(.364,.85,smoothstep(12.,63.,d));
    blend=mix(blend,.83,nearField.z);
    sunAccess=mix(sunAccess,1.-dark.y,w*blend);
}
`;
// The reflection uses the same model viewed from below the lake.
// Clip submerged fragments. Do not recurse into other water surfaces.
const mirrorFS=`#version 300 es
precision highp float;
in vec3 world;
flat in vec4 chip;
uniform float plane;
uniform float fogEnd;
out vec4 color;
`+greenery+atmosphere+distantLight+contactLight+`
void main(){
    vec3 normal=cross(dFdx(world),dFdy(world));
    int k=int(chip.a*255.+.5);
    if(world.z<plane+.005||k==2)discard;
    vec3 ray=world-eye;
    float d=max(.0001,length(ray));
    vec3 dir=ray/d;
    // The mirrored basis reverses the sign of the screen derivative.
    vec3 n=-normal*inversesqrt(max(dot(normal,normal),1e-23));
    float ndl=clamp(dot(n,sun),0.,1.);
    float direct=farLight(world,ndl,true);
    vec3 base=chip.rgb;
    vec3 sky=mix(vec3(.263,.244,.21),vec3(.488,.579,.721),n.z*.5+.5);
    underSky(sky,direct,world,n.z,k,d);
    if(k==4){
        vec2 field=tuft(world);
        if(field.r+.29*(field.g-.5)<.415)discard;
        vec3 top=normalize(relative+vec3(.0,.0,.064));
        float w=clamp(.32+.49*top.z+.4*dot(top,sun),0.,1.);
        ndl=.07+.09*ndl+.53*w;
        base=mix(base,vec3(.266,.402,.226),.28)*(.55+.69*field.g);
        base*=mix(vec3(.66,.843,1.03),vec3(1.01,.96,.79),w);
        sky=mix(vec3(.216,.27,.326),vec3(.51,.60,.662),w);
    }else if(k==15)bladeLight(base,ndl,n,sun,dir);
    else if(k==1)base=mix(base,dome(reflect(dir,n)),.28);
    else if(k==8 && world.z<1.18)base=mix(base,vec3(.82,.825,.805),.87);
    vec3 rgb=base*sqrt(sky+vec3(1.11,1.,.83)*ndl*direct);
    float fog=clamp(d/fogEnd,0.,1.);
    fog=mix(.45*fog,1.,smoothstep(.63,.98,fog));
    color=vec4(mix(rgb,airAt(dir,d/fogEnd),fog),1.);
}`;
const waterFS=`
uniform highp sampler2D shore;
uniform vec2 screen;
uniform float plane;
uniform float mirror;
vec3 onLake(vec3 toward,vec2 wave,float dist){
    vec3 sky=dome(toward);
    if(mirror<=0. || abs(plane-world.z)>.015)return sky;
    vec2 uv=gl_FragCoord.xy/screen;
    vec2 border=min(uv,1.-uv);
    float rim=smoothstep(0.,.036,min(border.x,border.y));
    float ripple=1.-smoothstep(16.,125.,dist)*.69;
    uv+=wave*vec2(.018,.078)*ripple*rim;
    vec3 scene=texture(shore,uv).rgb;
    return mix(sky,scene,mirror*(.7+.3*rim));
}
vec2 breeze(vec2 pos,float d){
    vec2 p=pos*vec2(1.71,4.31);
    vec2 a=vec2(noise2(p*.49),noise2(p.yx*.48+.73));
    vec2 b=vec2(noise2(p*2.73+a.y),noise2(p.yx*2.06+a.x));
    vec2 c=vec2(noise2(p*6.8+b.x),noise2(p.yx*6.64+b.y));
    return (a-.5)*.5+(b-.5)*.39+(c-.5)*(.24-.18*smoothstep(16.,78.,d));
}
`;
// Metre-scale surface response. Each layer is independent along the array
// axis so even the coarsest mip cannot leak a brick colour onto a footpath.
const finishes=`
uniform highp sampler2DArray surfaces;
void relief(inout vec3 base,inout vec3 surface,out float rough,
            vec3 p,vec3 dx,vec3 dy,int k,float dist,bool fast){
    float layer=5.,scale=1.815,tone=.35,bump=.47;
    rough=.91;
    if(k==7){layer=0.;scale=1.41;tone=.75;bump=.49;}
    else if(k==11){layer=1.;scale=2.13;tone=.87;bump=1.28;}
    else if(k==5){layer=3.;scale=2.63;tone=.83;bump=.89;}
    else if(k==13){layer=4.;scale=1.802;tone=.35;bump=.34;}
    else if(k==14){layer=6.;scale=1.347;tone=.19;bump=.34;}
    else if(k==3||k==8){layer=7.;scale=1.5;tone=.87;bump=.87;}
    else if(k==12){layer=8.;scale=.486;tone=base.g>.70?.49:1.05;bump=.77;}
    else if(k!=6)return;
    float fade=1.-smoothstep(63.,169.,dist);
    if(k==12)fade*=1.-smoothstep(2.3,15.7,dist);
    if(fade<=.001)return;
    // Select a stable world basis even across an instance boundary.
    // Explicit gradients avoid sampling a neighbouring face at a seam.
    vec3 n=surface;
    vec3 a=abs(n);
    vec3 s,t;
    if(a.z>=max(a.x,a.y)){s=vec3(sign(n.z),0,0);t=vec3(0,1,0);}
    else if(a.x>=a.y){s=vec3(0,sign(n.x),0);t=vec3(0,0,1);}
    else{s=vec3(-sign(n.y),0,0);t=vec3(0,0,1);}
    vec2 uv=vec2(dot(p,s),dot(p,t))/scale;
    vec2 gx=vec2(dot(dx,s),dot(dx,t))/scale;
    vec2 gy=vec2(dot(dy,s),dot(dy,t))/scale;
    vec4 sampleA=textureGrad(surfaces,vec3(uv,layer),gx,gy);
    if(k==11){
        // Weathering and a separate, rougher aggregate are spatially fixed.
        float age=smoothstep(.12,.85,noise2(p.xy*.285)+.22*noise2(p.xy*1.872)-.14);
        vec4 chipB=textureGrad(surfaces,vec3(uv*.77,2.),gx*.77,gy*.77);
        sampleA=mix(sampleA,chipB,.26+.46*age);
        base*=1.+(.18*age-.08)*fade;
    }
    if(k==7){
        float mortar=smoothstep(.60,.83,sampleA.r);
        base=mix(base,vec3(.611,.578,.54),.36*mortar*fade);
    }
    if(k==5){
        float growth=noise2(p.xy*.157)-.5;
        base*=1.+vec3(.38,.25,.18)*growth*fade;
    }
    base*=1.+(sampleA.r-.502)*tone*fade;
    rough=mix(.91,sampleA.a,fade);
    if(fast)return;
    vec2 tilt=(sampleA.gb-.502)*2.;
    vec3 delta=s*tilt.x+t*tilt.y;
    surface=normalize(n+(delta-n*dot(n,delta))*bump*fade);
}
vec3 glassReflection(vec3 ray){
    float ground=smoothstep(-.08,.15,ray.z);
    return mix(vec3(.252,.299,.26),dome(ray),.27+.73*ground);
}
`;
const shadeFS=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 world;
flat in vec4 chip;
out vec4 color;
uniform float fogEnd;
uniform sampler2DShadow shadows;
uniform mat4 light;
uniform float rtex;
`+greenery+atmosphere+distantLight+contactLight+waterFS+finishes+`
float litSide(vec3 n,float ndot){
    if(rtex<=0.) return 1.;
    vec3 p=(light*vec4(world+n*(.018+.048*(1.-ndot)),1.)).xyz*.5+.5;
    float border=max(max(abs(p.x-.5),abs(p.y-.5)),abs(p.z-.5));
    if(border>=.49)return farLight(world,ndot,false);
    p.z-=.000067+.000118*(1.-ndot);
    vec2 k=vec2(.616,.253)*rtex;
    float c=.25*(texture(shadows,p+vec3(k,0.))+texture(shadows,p+vec3(-k,0.))+
                 texture(shadows,p+vec3(-k.y,k.x,0.))+texture(shadows,p+vec3(k.y,-k.x,0.)));
    if(border<=.325)return c;
    return mix(c,farLight(world,ndot,false),smoothstep(.325,.49,border));
}
void main(){
    vec3 ray=world-eye;
    float d=length(ray);
    vec3 dir=ray/max(d,.0001);
    vec3 dpdx=dFdx(world),dpdy=dFdy(world);
    vec3 norm=cross(dpdx,dpdy);
    if(dot(norm,norm)<1e-18)discard;
    vec3 n=normalize(norm);
    vec3 base=chip.rgb;
    int k=int(chip.w*255.+.5);
    float ndl=clamp(dot(n,sun),0.,1.);
    float access=litSide(n,ndl);
    vec3 spec=vec3(0.);
    float ti=.5+.5*n.z;
    float bounce=.82+.18*smoothstep(-.21,1.4,world.z);
    vec3 sky=mix(vec3(.247,.226,.187),vec3(.472,.583,.741),ti)*bounce;
    underSky(sky,access,world,n.z,k,d);
    vec3 direct=vec3(1.16,1.028,.829);
    float detail=1.-smoothstep(22.,79.,d);
    float alpha=1.;
    if(k==15){
        bladeLight(base,ndl,n,sun,dir);
    }else if(k==4){
        vec4 sprig=frond(world);
        vec2 field=tuft(world);
        float farMix=smoothstep(13.,53.,d);
        alpha=frondCoverage(foliation(field,sprig,farMix));
        if(alpha<=0.)discard;
        vec3 crownNormal=normalize(relative+vec3(.0,.0,.064));
        float whorl=clamp(.32+.49*crownNormal.z+.4*dot(crownNormal,sun),.0,1.);
        float grain=mix(sprig.r,.51,farMix);
        float back=pow(max(0.,dot(dir,sun)),4.);
        float clusters=field.g-.5;
        float shading=tuft(world+sun*.42).r;
        float lit=clamp(.57+clusters*.93+field.r*.45-.68*shading,0.,1.);
        ndl=.04+.089*ndl+.52*whorl+.21*back;
        sky=mix(vec3(.216,.27,.326),vec3(.51,.60,.662),whorl);
        base=mix(base,vec3(.266,.402,.226),.28);
        base*=(.57+.76*grain)*(.72+lit*.50+clusters*.29);
        base*=mix(vec3(.66,.843,1.03),vec3(1.01,.96,.79),whorl);
        direct*=vec3(1.,1.09,.77);
    }else if(k==2 && abs(n.z)>.33){
        vec2 rip=breeze(world.xy,d);
        float a=noise2(world.xy*.49);
        vec3 wave=normalize(n+vec3(rip*(.137+.164*detail),0.));
        float fres=pow(1.-abs(dot(wave,dir)),3.);
        vec3 refl=reflect(dir,wave);
        vec3 reflected=onLake(refl,rip,d);
        spec=reflected*reflected*(.23+.585*fres)+vec3(.97,.886,.671)*3.3*pow(max(dot(refl,sun),0.),1400.)*access;
        base=mix(vec3(.115,.277,.25),vec3(.25,.428,.395),a)*(.82-.46*fres);
        ndl*=.62;
    }else if(k==1){
        vec3 refl=reflect(dir,n);
        float fres=pow(1.-abs(dot(n,dir)),3.);
        vec3 reflected=glassReflection(refl);
        float tint=noise2(vec2(dot(world.xy,vec2(.39,.52)),world.z*.26));
        spec=reflected*reflected*(.106+.49*fres)*(.57+.31*access+.21*tint);
        spec+=vec3(.92,.77,.58)*pow(max(dot(refl,sun),0.),130.)*.83*access;
        base*=.55+.29*tint;
    }else if(k==9){
        spec+=vec3(.55,.385,.22);
    }else if(k==10){
        vec2 wood=abs(n.z)>.6?world.xy:vec2(world.x+world.y,world.z);
        base*=1.+detail*(.12*noise2(wood*vec2(34.,1.06))+.063*noise2(wood*vec2(71.,3.1))-.09);
    }else if(k>=3){
        float rough;
        if(k==8 && world.z<1.18)base=mix(base,vec3(.82,.825,.805),.87);
        relief(base,n,rough,world,dpdx,dpdy,k,d,false);
        ndl=max(0.,dot(n,sun));
        float sunlit=pow(clamp(dot(reflect(dir,n),sun),0.,1.),mix(52.,7.,rough));
        spec+=vec3(.039,.035,.031)*sunlit*access*ndl*(1.-.82*rough);
    }
    vec3 rgb=base*base*(sky+direct*ndl*access)+spec;
    rgb=sqrt(max(rgb,vec3(0.)))*.976;
    rgb=mix(rgb,vec3(.89)+.14*(rgb-.89),smoothstep(.89,1.15,rgb));
    float fog=clamp(d/fogEnd,0.,1.);
    fog=mix(1.-exp(-.57*fog),1.,smoothstep(.63,.975,fog));
    color=vec4(mix(rgb,airAt(dir,d/fogEnd),fog),alpha);
}`;

// The software preview uses the same meshes, materials and shadow projection.
// Avoid high-frequency surface noise and the multi-tap filter while moving.
const motionFS=`#version 300 es
precision highp float;
precision highp sampler2DShadow;
in vec3 world;
flat in vec4 chip;
out vec4 color;
uniform float fogEnd;
uniform sampler2DShadow shadows;
uniform mat4 light;
`+greenery+atmosphere+distantLight+contactLight+waterFS+finishes+`
void main(){
    vec3 ray=world-eye;
    float d=max(.0001,length(ray));
    vec3 dir=ray/d;
    vec3 dx=dFdx(world),dy=dFdy(world);
    vec3 norm=cross(dx,dy);
    vec3 n=norm*inversesqrt(max(1e-24,dot(norm,norm)));
    float ndl=clamp(dot(n,sun),0.,1.);
    vec3 p=(light*vec4(world+n*.065,1.)).xyz*.5+.5;
    float shadow=texture(shadows,p-vec3(0.,0.,.000218));
    float access=mix(shadow,farLight(world,ndl,true),smoothstep(.325,.49,max(abs(p.x-.5),abs(p.y-.5))));
    int k=int(255.*chip.a+.5);
    vec3 base=chip.rgb;
    float bounce=.82+.18*smoothstep(-.21,1.4,world.z);
    vec3 sky=mix(vec3(.247,.226,.187),vec3(.472,.583,.741),.5+.5*n.z)*bounce;
    underSky(sky,access,world,n.z,k,d);
    vec3 shine=vec3(0.);
    float alpha=1.;
    if(k==15){
        bladeLight(base,ndl,n,sun,dir);
    }else if(k==4){
        vec4 sprig=frond(world);
        float farMix=smoothstep(13.,53.,d);
        vec2 field=tuft(world);
        alpha=frondCoverage(foliation(field,sprig,farMix));
        if(alpha<=0.)discard;
        vec3 top=normalize(relative+vec3(0.,0.,.064));
        float whorl=clamp(.32+.49*top.z+.4*dot(top,sun),.0,1.);
        ndl=.07+.09*ndl+.53*whorl;
        base=mix(base,vec3(.266,.402,.226),.28)*(.57+.76*mix(sprig.r,.51,farMix));
        base*=mix(vec3(.66,.843,1.03),vec3(1.01,.96,.79),whorl)*(.56+.77*field.g);
        sky=mix(vec3(.216,.27,.326),vec3(.51,.60,.662),whorl);
    }else if(k==2 && abs(n.z)>.33){
        vec2 wave=vec2(noise2(world.xy*vec2(2.,4.)),noise2(world.yx*vec2(5.,2.)))-.5;
        vec3 a=reflect(dir,normalize(n+vec3(wave*.16,0.)));
        float f=1.-abs(dot(dir,n));
        vec3 scene=onLake(a,wave*.62,d);
        shine=scene*scene*(.23+.585*f*f*f);
        base=vec3(.173,.35,.324)*(.82-.46*f*f*f);
        ndl*=.62;
    }else if(k==1){
        vec3 a=reflect(dir,n);
        float f=1.-abs(dot(dir,n));
        vec3 skyRefl=glassReflection(a);
        shine=skyRefl*skyRefl*(.106+f*f*f*.49)*(.66+.31*access);
        base*=.695;
    }else if(k==9)shine=vec3(.55,.385,.22);
    else if(k>=3){
        if(k==8 && world.z<1.18)base=mix(base,vec3(.82,.825,.805),.87);
        float rough;
        relief(base,n,rough,world,dx,dy,k,d,true);
    }
    vec3 rgb=.974*sqrt(base*base*(sky+vec3(1.1,1.,.83)*ndl*access)+shine);
    float fog=clamp(d/fogEnd,0.,1.);
    fog=mix(.445*fog,1.,smoothstep(.63,.975,fog));
    color=vec4(mix(rgb,airAt(dir,d/fogEnd),fog),alpha);
}`;
