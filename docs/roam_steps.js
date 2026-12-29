// The low floor grid reserves 253–255 for its three obstruction codes.
// None of the tread heights sampled from the Blender model lie in that range.
const g=data.approach, iStep=Math.floor((x-g.x)*g.res), jStep=Math.floor((y-g.y)*g.res);
if(iStep>=0 && iStep<g.w && jStep>=0 && jStep<g.h){
 const code=g.grid[iStep+jStep*g.w];
 return code===255 ? 255 : g.levels_mm[code]/10;
}
