"""Post-encode acceptance. Run via python episodes/stellar-distance-16x9/audit.py in SF."""
import json
import math
from pathlib import Path
import subprocess
import sys
import wave

import numpy as np

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]))
from scene import o as s, SKY_X, SKY_Y, TELE, GATE_X, orbit_rig, wide_camera
from scienceframe.project import find_frame, read_project, read_timeline, fingerprint
from scienceframe.production import probe
from scienceframe.publish_layout import portrait_rect

_,cfg=read_project(ROOT)
t=read_timeline(ROOT,cfg)
rect=portrait_rect(cfg['width'],cfg['height'])
assert rect is None
video=ROOT/'output'/(cfg['output_name']+'.mp4')

def expected(p):
    return np.array([SKY_X+p[0],SKY_Y-p[1]])

def centroid(f,centre,i):
    x,y=np.rint(centre).astype(int)
    size=30
    crop=f[y-size:y+size,x-size:x+size,:].astype(float)
    r,g,b=crop.transpose(2,0,1)
    # Independently locate saturated cores. Windows only disambiguate star identities.
    valid=((r>222)&(g>185)&(b>107)) if i==0 else ((r>85)&(g>189)&(b>230))
    yy,xx=np.nonzero(valid)
    if len(yy)<145:
        raise RuntimeError(f'empty stellar core {i} {centre}, {len(yy)} samples')
    return np.array([xx.mean()+x+.5-size,yy.mean()+y+.5-size])

def projected_ball(center,radius,eye,axes,f,cy,cx):
    """Sphere-centre projection and conservative off-axis projected radius bound."""
    u,v,d=(center-eye)@axes
    d=-d
    xy=np.array([cx+f*u/d,cy-f*v/d])
    radius_px=f*radius*math.sqrt(1+(u*u+v*v)/(d*d))/(d-radius)
    return xy,radius_px

def display_bounds(cue,k,n,u,e):
    """Locations independent of the image detector; heliocentric and instrument separation."""
    view,a=s.shot(cue,u,k)
    if view=='beauty':
        return None
    if view=='wide':
        eye,b,f,cy,cx=wide_camera()
        origin=s.O
        body=e
    else:
        b=np.column_stack([s.X,s.Z,-s.Y])
        eye=s.rx(-np.pi/2)@e-s.RIG_DEPTH*s.Y
        origin,local=orbit_rig(eye)
        body=origin+local@e
        f=TELE*s.F
        cy,cx=SKY_Y,GATE_X
    a,ra=projected_ball(origin,s.SUN,eye,b,f,cy,cx)
    c,rc=projected_ball(body,s.EARTH,eye,b,f,cy,cx)
    return a,ra,c,rc

def audit():
    assert json.loads((ROOT/'.work/preview.json').read_text())['revision']==fingerprint(ROOT,cfg,t)
    measured=[]
    predicted=[]
    earth_x=[]
    separation=[]
    coverage=[]
    border=[]
    bad=[]
    moves={}
    previous=None
    p=subprocess.Popen(['ffmpeg','-v','error','-xerror','-i',str(video),'-map','0:v:0',
                        '-f','rawvideo','-pix_fmt','rgb24','-'],stdout=subprocess.PIPE)
    try:
        for frame in range(t['frames']):
            buf=p.stdout.read(1080*1920*3)
            a=np.frombuffer(buf,'u1').reshape(1080,1920,3)
            row,k,n=find_frame(t,frame)
            key=row['id']
            u=k/(n-1)
            _,earth=s.phases(key,u)
            border.append(int(max(a[:22,::4].max(),a[1056:,::4].max(),a[::4,:24].max(),a[::4,1896:].max())))
            if border[-1]>=65:bad.append((frame,key,border[-1]))
            model=display_bounds(row,k,n,u,earth) if key in ('replay','return','crossing','instrument') else None
            if model:
                sun,rs,planet,rp=model
                separation.append(np.linalg.norm(sun-planet)-rs-rp)
                # Verify a substantial quantity of Earth-blue pixels in the predicted region.
                px,py=np.rint(planet).astype(int)
                w=round(rp*.82)
                r,g,b=a[py-w:py+w,px-w:px+w].transpose(2,0,1).astype('i2')
                mask=(b-r>29)&(b>87)
                coverage.append(float(mask.mean()))
                if key in ('replay','return'):
                    ix=np.where(mask)[1]
                    earth_x.append(float((ix.max()+ix.min())/2+px-w))
            if key in ('replay','return'):
                centers=np.stack([expected(v) for v in s.FIELD.project(earth,s.STARS)])
                predicted.append(centers)
                measured.append([centroid(a,c,i) for i,c in enumerate(centers)])
            # Ignore captions and title in the frame-difference check.
            sample=a[168:925:4,70:1850:4].astype('i2')
            if k and previous is not None:
                moves.setdefault(key,[]).append(float(np.abs(previous-sample).mean()))
            previous=sample
            if (frame+1)%1200==0:print(f"Decoded {frame+1} frames",flush=True)
        assert not p.stdout.read(1)
        assert p.wait()==0
    finally:
        p.stdout.close()
        if p.poll() is None:
            p.kill()
            p.wait()
    with wave.open(str(ROOT/'voice.wav')) as w:
        assert w.getnframes()*t['fps']==w.getframerate()*t['frames']
    obs=np.asarray(measured)
    errors=np.linalg.norm(obs-np.asarray(predicted),axis=-1)
    half=next(x for x in t['rows'] if x['id']=='return')['start_frame']-next(
        x for x in t['rows'] if x['id']=='replay')['start_frame']
    span=obs[half-1,:,0]-obs[0,:,0]
    closure=np.linalg.norm(obs[-1]-obs[0],axis=-1)
    ex=earth_x[half-1]-earth_x[0]
    ratio=abs(span[0]/span[1])
    details=dict(all_frames=t['frames'],eye_frames=len(obs),revision=fingerprint(ROOT,cfg,t),
                 stellar_pixel_shift_half_year=span.tolist(),ratio=float(ratio),
                 earth_pixel_shift_half_year=ex,year_closure_px=closure.tolist(),
                 max_projected_centroid_error_px=float(errors.max()),max_outer_border_RGB=max(border),
                 sun_earth_conservative_projected_gap_px=float(min(separation)),
                 min_blue_area_fraction=min(coverage),edge_alerts=bad[:50],
                 estimated_active_transitions={key:int((np.array(v)>.22).sum()) for key,v in moves.items()},
                 model_checks=json.loads((ROOT/'.work/scene-checks.json').read_text()))
    details['checks']={'stellar_image_follows_projection':bool(errors.max()<1.8),
                       'half_year_opposite_direction':bool(ex>400 and max(span)<-110),
                       'depth_ratio':bool(abs(ratio-2.5)<.035),
                       'one_year_closure':bool(max(closure)<1.5),
                       'sun_and_earth_separate':bool(min(separation)>0),
                       'earth_visible':min(coverage)>.04,
                       'no_bright_bleed':max(border)<65,
                       'geometry':details['model_checks']['pass']}
    print(json.dumps(details,ensure_ascii=False,indent=2))
    (ROOT/'output/motion-audit.json').write_text(json.dumps(details,ensure_ascii=False,indent=2))
    if not all(details['checks'].values()):raise SystemExit('review failed checks')

if __name__=='__main__':
    audit()
