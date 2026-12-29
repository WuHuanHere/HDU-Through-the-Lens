from pathlib import Path
import sys
sys.path.insert(0,'scripts')
from flight_edit import edit
p=Path('docs/flight.ass');out=['[Script Info]','Title: HDU Through the Lens · 风起下沙','ScriptType: v4.00+','PlayResX: 1920','PlayResY: 1080','ScaledBorderAndShadow: yes','','[V4+ Styles]','Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding','Style: Caption,Noto Sans CJK SC,43,&H00F2F6FF,&H00FFFFFF,&H80101820,&H90101820,0,0,0,0,100,100,1,0,1,2,1,7,0,0,0,1','Style: Credit,Noto Sans,27,&H00DDE8F2,&H00FFFFFF,&HA0182028,&H90101820,0,0,0,0,100,100,1,0,1,1,1,7,0,0,0,1','','[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
def tm(sec):
 h=int(sec//3600);m=int(sec%3600//60);s=sec%60;return f'{h}:{m:02d}:{s:05.2f}'
for q in edit():
 a=(q['first']-56001)/24;b=(q['last']-56001)/24
 out.append(f'Dialogue: 1,{tm(a+.18)},{tm(b-.15)},Caption,,0,0,0,,{{\\pos(90,900)\\fad(240,220)\\fs43}}{q["section"]}')
out += ['Dialogue: 2,0:00:00.20,0:00:04.80,Caption,,0,0,0,,{\\pos(90,85)\\fad(500,450)\\fs54}风起下沙　·　数字杭电','Dialogue: 2,0:01:28.00,0:01:35.00,Credit,,0,0,0,,{\\pos(90,85)\\fad(450,450)\\fs27}原创配乐《HDU FPV Pulse》　·　Cycles 原生渲染　·　24fps','Dialogue: 2,0:01:28.00,0:01:35.00,Credit,,0,0,0,,{\\pos(90,127)\\fad(450,450)\\fs25}© OpenStreetMap contributors　·　模型高度与植被含推断　·　本地研究']
p.write_text('\n'.join(out)+'\n')
