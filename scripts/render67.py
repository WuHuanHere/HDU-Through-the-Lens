"""Deterministic Cycles renderer for the 96 s FPV cut.

A fixed seed, fixed denoiser settings and a centred shutter make adjacent
frames comparable. Motion blur is computed by Cycles from the native camera
keys and geometry.
"""
import argparse,sys,time
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from flight_edit import FPS,edit
from weather import apply
p=argparse.ArgumentParser();p.add_argument('--indices',nargs='+',type=int);p.add_argument('--frames',nargs=2,type=int);p.add_argument('--cameras',nargs='*');p.add_argument('--width',type=int,default=1920);p.add_argument('--samples',type=int,default=32);p.add_argument('--out',type=Path,required=True);p.add_argument('--device',default='AUTO');p.add_argument('--denoise-gpu',action='store_true');p.add_argument('--check',action='store_true');a=p.parse_args(sys.argv[sys.argv.index('--')+1:]);s=bpy.context.scene
prefs=bpy.context.preferences.addons['cycles'].preferences;s.cycles.device='CPU'
for kind in ['OPTIX','CUDA','HIP','ONEAPI','METAL'] if a.device=='AUTO' else [a.device]:
    try:prefs.compute_device_type=kind;prefs.refresh_devices()
    except (TypeError,RuntimeError):continue
    devices=[d for d in prefs.devices if d.type==kind]
    if devices:
        for d in prefs.devices:d.use=d.type==kind
        s.cycles.device='GPU';print('DEVICE',kind,[d.name for d in devices],flush=True);break
s.render.resolution_x=a.width;s.render.resolution_y=round(a.width*9/16);s.render.resolution_percentage=100;s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.image_settings.compression=18;s.render.use_persistent_data=True;s.render.use_motion_blur=True;s.render.motion_blur_position='CENTER';s.render.motion_blur_shutter=.44;s.cycles.samples=a.samples;s.cycles.use_animated_seed=False;s.cycles.seed=67067;s.cycles.use_denoising=True;s.cycles.denoising_use_gpu=a.denoise_gpu;s.cycles.denoising_input_passes='RGB_ALBEDO_NORMAL';s.cycles.denoising_prefilter='ACCURATE';s.cycles.denoising_quality='HIGH';s.cycles.use_adaptive_sampling=False
for owner in [s.world.node_tree,*bpy.data.lights,s.objects.get('Sun'),*bpy.data.node_groups]:
    if owner and getattr(owner,'animation_data',None) and owner.name!='Rain':owner.animation_data_clear()
for m in bpy.data.materials:
    if m.node_tree and m.name not in ('lamp','lit','luminaire'):
        n=m.node_tree.nodes.get('Wetness')
        if n:n.outputs[0].default_value=n.outputs[0].default_value
cams={o.name:o for o in bpy.data.objects if o.type=='CAMERA' and o.get('flight')};shots=list(edit());by_frame=[(q['first'],q['last'],q['name'],q['weather']) for q in shots]
def camera_for(frame):
    row=max((q for q in by_frame if q[0]<=frame),default=None)
    if row is None or frame>row[1]:raise ValueError(frame)
    s.camera=cams[row[2]];return row[3]
def stable(key):
    apply(s,key)
    if key=='sun' and s.objects.get('Sun'):
        s.objects['Sun'].data.energy=6.64;s.objects['Sun'].data.angle=0.00997;s.view_settings.look='AgX - Medium High Contrast'
    s.render.use_motion_blur=True;s.render.motion_blur_position='CENTER';s.render.motion_blur_shutter=.44;s.cycles.use_animated_seed=False;s.cycles.seed=67067;s.cycles.use_adaptive_sampling=False
def complete(path):return path.is_file() and path.stat().st_size>256 and path.read_bytes()[-8:]==b'IEND\xaeB`\x82'
def render_one(frame):
    key=camera_for(frame);stable(key);path=(a.out/f'{frame:05d}.png').resolve()
    if complete(path):return path
    s.frame_set(frame);camera_for(frame);stable(key);s.render.filepath=str(path);t=time.perf_counter();bpy.ops.render.render(write_still=True)
    if not complete(path):raise RuntimeError(path)
    print('RENDER67',frame,round(time.perf_counter()-t,2),path,flush=True);return path
if a.check:
    print('RENDER67 CHECK',s.render.use_motion_blur,s.render.motion_blur_shutter,s.cycles.seed,s.cycles.use_animated_seed);raise SystemExit(0)
a.out.mkdir(parents=True,exist_ok=True)
work=a.indices or (list(range(a.frames[0],a.frames[1]+1)) if a.frames else [q['first'] for q in shots])
for frame in work:render_one(frame)
