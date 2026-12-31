"""Using the production libass, measure every text line in isolation. Test
concurrent text boxes for intersections and confirm all speech matches SRT."""
import json, subprocess
from pathlib import Path
import numpy as np

ROOT=Path(__file__).resolve().parent
def tc(sec):
    return f"{sec//3600}:{sec//60%60:02}:{sec%60:02}.00"

def main():
    text=(ROOT/'captions.ass').read_text()
    header,events=text.split('Dialogue: ',1)
    parts=[x.split(',',9) for x in ('Dialogue: '+events).splitlines()]
    speech=[r[-1].split('}',1)[-1] for r in parts if r[3]=='Narration']
    original=[item.splitlines()[2] for item in (ROOT/'captions.srt').read_text().strip().split('\n\n')]
    assert speech==original
    test=ROOT/'.work/one-line.ass'
    test.write_text(header+'\n'.join(','.join([r[0],tc(i),tc(i+1),*r[3:]]) for i,r in enumerate(parts))+'\n')
    cmd=['ffmpeg','-loglevel','error','-f','lavfi','-i',f'color=black:s=1920x1080:r=1:d={len(parts)}',
         '-vf','ass=one-line.ass,extractplanes=y','-pix_fmt','gray','-f','rawvideo','-']
    proc=subprocess.Popen(cmd,cwd=test.parent,stdout=subprocess.PIPE)
    boxes=[]
    for row in parts:
        lum=np.frombuffer(proc.stdout.read(1920*1080),np.uint8).reshape((1080,1920))
        mask=lum>48
        x=np.flatnonzero(mask.any(0))
        y=np.flatnonzero(mask.any(1))
        assert len(x) and len(y),row
        boxes.append(tuple(int(v) for v in (x[0],y[0],x[-1]+1,y[-1]+1)))
    assert proc.wait()==0
    overlaps=[]
    for i,(x,y,r,b) in enumerate(boxes):
        for j,(x1,y1,r1,b1) in enumerate(boxes[:i]):
            if max(parts[i][1],parts[j][1])>=min(parts[i][2],parts[j][2]):continue
            if max(x,x1)<min(r,r1) and max(y,y1)<min(b,b1):
                overlaps.append([parts[i][-1],parts[j][-1]])
    a=np.array(boxes)
    dialog=a[[e[3]=='Narration' for e in parts]]
    report=dict(events=len(parts),speech_lines=len(speech),speech_matches_srt=True,
                margins_ltrb=[int(a[:,0].min()),int(a[:,1].min()),int(1920-a[:,2].max()),int(1080-a[:,3].max())],
                subtitle_vertical_extent=[int(dialog[:,1].min()),int(dialog[:,3].max())],
                max_subtitle_width=int((dialog[:,2]-dialog[:,0]).max()),overlapping_boxes=overlaps)
    print(json.dumps(report,ensure_ascii=False,indent=2))
    assert not overlaps and min(report['margins_ltrb'])>=35
    (ROOT/'output').mkdir(exist_ok=True)
    (ROOT/'output/text-check.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
if __name__=='__main__':main()
