"""Conform the completed 1920x1080 native flight frames and verify them."""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIRST=56001;TOTAL=2304;FPS=24;WIDTH=1920;HEIGHT=1080
frames=ROOT/'renders/xiasha67-flight-1920-s24';out=ROOT/'output/HDU Through the Lens - xiasha67 - 1920.mp4';tmp=out.with_suffix('.part.mp4')
if out.exists():raise FileExistsError(out)
assert len(list(frames.glob('*.png')))==TOTAL
cmd=['ffmpeg','-v','warning','-stats','-xerror','-y','-framerate',str(FPS),'-start_number',str(FIRST),'-i',str(frames/'%05d.png'),'-i',str(ROOT/'audio/through-flight/master.wav'),'-vf','ass=docs/flight.ass,scale=1920:1080:flags=lanczos,format=yuv420p','-c:v','libx264','-preset','slow','-crf','16','-threads','8','-color_primaries','bt709','-colorspace','bt709','-color_trc','bt709','-c:a','aac','-b:a','320k','-ar','48000','-movflags','+faststart','-metadata','title=HDU Through the Lens · 风起下沙','-metadata','comment=Xiasha unofficial 3D study · OpenStreetMap contributors · inferred model layers · 24 fps · Cycles native','-t',str(TOTAL/FPS),str(tmp)]
subprocess.run(cmd,cwd=ROOT,check=True)
streams=json.loads(subprocess.check_output(['ffprobe','-v','error','-count_frames','-show_streams','-of','json',str(tmp)]))['streams'];video,audio=streams
assert (video['width'],video['height'],video['avg_frame_rate'],int(video['nb_read_frames']))==(WIDTH,HEIGHT,'24/1',TOTAL)
assert audio['sample_rate']=='48000' and audio['channels']==2 and abs(float(audio['duration'])-TOTAL/FPS)<.04
tmp.rename(out)
meta=dict(video=str(out),sha256=hashlib.sha256(out.read_bytes()).hexdigest(),bytes=out.stat().st_size,frames=TOTAL,fps='24/1',duration_s=TOTAL/FPS,width=WIDTH,height=HEIGHT,seed=67067,samples=24,source=str(frames),audio=hashlib.sha256((ROOT/'audio/through-flight/master.wav').read_bytes()).hexdigest(),titles=hashlib.sha256((ROOT/'docs/flight.ass').read_bytes()).hexdigest())
(ROOT/'data/metadata/xiasha67-conform-1920.json').write_text(json.dumps(meta,ensure_ascii=False,indent=2)+'\n')
print('CONFORM67',json.dumps(meta,ensure_ascii=False),flush=True)
