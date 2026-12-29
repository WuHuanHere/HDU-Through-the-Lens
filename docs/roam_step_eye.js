// A person's eye rises across a stride. Preserve the hard surface and the
// collision test above. Only ease the vertical eye position at a tread lip.
const g=data.approach;
if(e[0]>=g.x+.25 && e[0]<g.x+g.w/g.res-.25 && e[1]>=g.y+.25 && e[1]<g.y+g.h/g.res-.25){
 let sum=0, count=0;
 const i=Math.floor((e[0]-g.x)*g.res), j=Math.floor((e[1]-g.y)*g.res);
 for(let b=-6;b<=6;b++)for(let a=-6;a<=6;a++){
    const weight=42-a*a-b*b;
    if(weight<=0)continue;
    const k=g.grid[(j+b)*g.w+i+a];
    if(k===255)continue;
    const z=g.levels_mm[k]*.001+1.61;
    if(Math.abs(z-height)>.18)continue;
    sum+=weight*z; count+=weight;
 }
 if(count)e[2]=sum/count;
}
