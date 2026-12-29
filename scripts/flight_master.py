"""Resumable native-frame render for 《风起下沙》.

The source manifest prevents mixing xiasha65, xiasha66 and flight caches. The
preview action renders only first/middle/last frames. The film action renders
all 2304 native frames. No temporal interpolation is used.
"""
import argparse,hashlib,json,subprocess,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'scripts'))
from flight_edit import FIRST,LAST,TOTAL,samples

def digest(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
def main():
 p=argparse.ArgumentParser();p.add_argument('revision',default='xiasha67',nargs='?');p.add_argument('action',choices=['proof','film','status']);p.add_argument('--width',type=int,default=1920);p.add_argument('--samples',type=int,default=32);p.add_argument('--out',type=Path);a=p.parse_args();assert a.revision=='xiasha67'
 scene=ROOT/'scenes/xiasha67-explore.blend';out=a.out or ROOT/f'renders/xiasha67-flight-{a.width}-s{a.samples}';out.mkdir(parents=True,exist_ok=True)
 paths=[scene,ROOT/'scripts/flight_edit.py',ROOT/'scripts/flight.py',ROOT/'scripts/render67.py',ROOT/'scripts/weather.py',ROOT/'audio/through-flight/master.wav',ROOT/'docs/flight.ass']
 manifest={str(p):digest(p) for p in paths};manifest.update(width=a.width,samples=a.samples,first=FIRST,last=LAST,total=TOTAL,fps=24)
 rec=out/'source.json'
 if rec.exists():assert json.loads(rec.read_text())==manifest,'Source changed. Choose a new render directory.'
 else:rec.write_text(json.dumps(manifest,ensure_ascii=False,indent=2)+'\n')
 if a.action=='status':
  frames=[p for p in out.glob('*.png') if p.stem.isdigit()];print('FLIGHT STATUS',len(frames),TOTAL,out);return
 ids=list(range(FIRST,LAST+1)) if a.action=='film' else list(samples())
 cmd=['blender','-b','--factory-startup','-t','6',str(scene),'--python-exit-code','1','-P','scripts/render67.py','--','--out',str(out),'--width',str(a.width),'--samples',str(a.samples),'--indices',*map(str,ids)]
 subprocess.run(cmd,cwd=ROOT,check=True);print('FLIGHT MASTER',a.action,len(ids),out,flush=True)
if __name__=='__main__':main()
