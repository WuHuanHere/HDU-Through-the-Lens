"""Verify native flight frames and its final encode."""
import argparse,hashlib,json,subprocess,struct
from pathlib import Path
from PIL import Image,ImageStat,ImageChops
from flight_edit import edit,TOTAL,FIRST

def complete(p,size):
 with p.open('rb') as f:
  h=f.read(24);f.seek(-8,2);return h[:8]==b'\x89PNG\r\n\x1a\n' and struct.unpack('>II',h[16:])==size and f.read()==b'IEND\xaeB`\x82'
p=argparse.ArgumentParser();p.add_argument('frames',type=Path);p.add_argument('--movie',type=Path);p.add_argument('--width',type=int,default=1920);p.add_argument('--out',type=Path);a=p.parse_args();size=(a.width,round(a.width*9/16));ids=list(range(FIRST,FIRST+TOTAL));bad=[n for n in ids if not complete(a.frames/f'{n:05d}.png',size)];assert not bad,bad[:4]
rows=[]
for n in ids:
 with Image.open(a.frames/f'{n:05d}.png').convert('RGB') as im:rows.append(sum(ImageStat.Stat(im.resize((48,27))).mean)/765)
delta=[abs(b-c) for b,c in zip(rows,rows[1:])];cuts={q['first'] for q in edit()};within=[x for i,x in enumerate(delta,1) if i+FIRST not in cuts];luma_equal=[i+FIRST for i,x in enumerate(delta,1) if x==0 and i+FIRST not in cuts];identical=[]
for n in luma_equal:
 with Image.open(a.frames/f'{n-1:05d}.png') as p1,Image.open(a.frames/f'{n:05d}.png') as p2:
  if ImageChops.difference(p1.convert('RGB'),p2.convert('RGB')).getbbox() is None:identical.append(n)
report=dict(frames=TOTAL,size=size,mean_luma=[min(rows),sum(rows)/len(rows),max(rows)],median_delta=sorted(within)[len(within)//2],max_delta=max(within),identical_pairs=len(identical),luma_equal_pairs=len(luma_equal),duplicate_frames=identical,cuts=len(cuts))
if a.movie:
 streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(a.movie)]))['streams'];v,au=streams;assert (v['width'],v['height'],v['avg_frame_rate'],int(v['nb_read_frames']))==(a.width,round(a.width*9/16),'24/1',TOTAL);assert au['sample_rate']=='48000' and au['channels']==2;report['movie_sha256']=hashlib.sha256(a.movie.read_bytes()).hexdigest()
if a.out:a.out.write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
print(json.dumps(report,ensure_ascii=False,indent=2))
assert report['identical_pairs']==0
