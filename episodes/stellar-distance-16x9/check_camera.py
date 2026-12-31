"""Post-build matrix inspection of each evaluated Blender frame of the full episode."""
import json,sys,tempfile
import time
from pathlib import Path
from collections import defaultdict
import numpy as np
from audit import ROOT,cfg,find_frame,s,t,fingerprint
from scene import WHERE, SKY_X, SKY_Y, DUAL, LONG
import astrometry as a
import workshop as w

def matrix_check():
    total=0
    margin=[]
    observed=[]
    rads=[]
    beam_err=[]
    sky_err=[]
    light_err=[]
    proof=[]
    samples=[]
    pulse_clearance=[]
    patches=[]
    correction=[]
    epoch_counts=[]
    errors=[]
    chips=[]
    counts=defaultdict(int)
    q=ROOT/'.work/matrices'
    revision=fingerprint(ROOT,cfg,t)
    q=q/revision
    bodies=[]
    split=[]
    detector_edges=[]
    for k in range(0,t['frames'],cfg['segment_frames']):
        src=q/f'{k}.json'
        if not src.exists() and '--export' in sys.argv:
            from scienceframe.hybrid_backend import export_jobs
            q.mkdir(exist_ok=True,parents=True)
            with tempfile.TemporaryDirectory() as tmp:
                m=export_jobs(ROOT,cfg,t,range(k,min(k+cfg['segment_frames'],t['frames'])),tmp)
                src.write_bytes(m.read_bytes())
        if '--follow' in sys.argv:
            timeout=time.monotonic()+360.
            while time.monotonic()<timeout:
                if src.is_file() and src.stat().st_size>0:
                    with src.open('rb') as stream:
                        stream.seek(-1,2)
                        if stream.read()==b'}':break
                time.sleep(2)
        data=json.loads(src.read_text())
        for frame in data['frames']:
            assert frame['frame']==total
            row,j,n=find_frame(t,total)
            key=row['id']
            u=j/(n-1)
            counts[key]+=1
            group=WHERE[key]
            vp=np.array(frame['camera']['view_projection'])
            obj={o['name']:np.asarray(o['matrix']) for o in frame['objects'] if not o['name'].startswith('distant reference')}
            def project(p):
                h=vp@np.r_[p,1.]
                assert h[3]>0
                return (h[:2]/h[3]*[1.,-1.]+1)*[960.,540.]
            def edge(p,r=0.):
                x,y=project(p)
                m=min(x,1920-x,y-32,947-y)-r
                margin.append(m)
                if m<0:errors.append((total,key,float(m)))
            if 'aperture rim' in obj:
                tube=obj['aperture rim']
                if key in ('instrument','crossing','__title__','end','question'):
                    name=next(x for x in obj if x.startswith('Earth'))
                    body=obj[name]
                    axis=s.unit(tube[:3,2])
                    gap=(tube[:3,3]-tube[:3,2]-body[:3,3])@axis-np.linalg.norm(body[:3,0])
                    observed.append(float(gap))
                if 'line of sight' in obj:
                    rod=obj['line of sight']
                    pupil=tube[:3,3]+tube[:3,2]
                    star=obj['near source'][:3,3]
                    beam_err.append(max(np.linalg.norm(pupil-rod[:3,3]+.5*rod[:3,2]),
                                        np.linalg.norm(s.unit(rod[:3,2])-s.unit(star-pupil))))
                for L,D,H in ((1.49,.07,(-.927,-.293)),(.39,.42,(-1.,1.))):
                    for x in (-L,L):
                        for y in (-D,D):
                            for z in H:edge((tube@[x,y,z,1.])[:3])
            if key in ('replay','return','hook'):
                _,earth=s.phases(key,u)
                model=s.FIELD.project(earth,s.STARS)
                for i,name in enumerate(('golden stellar image','blue stellar image')):
                    if key=='hook' and i:continue
                    v=project(obj[name][:3,3])
                    sky_err.append(float(np.linalg.norm(v-[SKY_X+model[i,0],SKY_Y-model[i,1]])))
                    edge(obj[name][:3,3],105 if i==0 else 78)
            if key in ('both','anniversary','tilt','fit') and 'golden stellar image' in obj:
                epoch,offset=w.Observations.sky_state(key,u)
                v=project(obj['golden stellar image'][:3,3])
                sky_err.append(float(np.linalg.norm(v-[SKY_X+offset[0],SKY_Y-offset[1]])))
            if key=='fit':
                xy=np.array([project(obj['epoch'+(f'.{i:03}' if i else '')][:3,3])
                             for i in range(len(a.EPOCHS))])
                expected=a.MEASURED-a.DRIFT*a.EPOCHS[:,None]*a.smooth(u,0.,.4)
                samples.append(float(np.max(abs(xy-[SKY_X-145.,SKY_Y]-1450.*expected))))
                if j==0:original=xy
                if j==n-1:
                    correction=(original[:,0]-xy[:,0]).tolist()
                    epoch_counts=[len(np.unique(np.round(v,2),axis=0)) for v in (original,xy)]
            if key=='half' and 'folded sightline' in obj:
                fold=obj['folded sightline']
                endpoints=fold[:3,3]+np.array([[-.5],[.5]])*fold[:3,2]
                lines=sorted(k for k in obj if k.startswith('stellar sightline'))
                m=obj[lines[0]]
                left=m[:3,3]+np.array([[-.5],[.5]])*m[:3,2]
                proof.append(float(abs(endpoints-left@s.rz(w.Triangulation.fold(u)).T).max()))
                if j==n-1:
                    m=obj[lines[1]]
                    proof.append(float(abs(endpoints-m[:3,3]-np.array([[-.5],[.5]])*m[:3,2]).max()))
            if key=='ruler' and 'radar echo' in obj:
                for name,rad in [('Earth',1.),('Venus',w.Triangulation.VENUS_R)]:
                    planet=next(v for k0,v in obj.items() if k0.startswith(name))
                    distance=np.linalg.norm(planet[:3,3]-obj['radar echo'][:3,3])
                    pulse_clearance.append(float(distance-rad*np.linalg.norm(planet[:3,0])
                                                 -w.Triangulation.RADAR_RADIUS))
            if key=='flux':
                radius=np.linalg.norm(obj['receiving tile'][:3,0])*w.Flux.RADII[0]
                corners=[]
                for name,mat in obj.items():
                    if name.startswith('boundary of light bundle'):
                        p=mat[:3,3]+.5*mat[:3,2]
                        edge(p,10.)
                        corners.append(float(np.linalg.norm(p-obj['near source'][:3,3])))
                assert len(corners)==4 and abs(np.array(corners)-radius).max()<1e-5
                patches.append(float(radius))
            if group=='detector':
                m=obj['camera back']
                for x in (-2.65,2.65):
                    for y in (-2.375,2.375):
                        for z in (-.21,.21):
                            h=vp@m@[x,y,z,1.]
                            chips.append(960*(1-abs(h[0]/h[3])))
                            detector_edges.append(min(540*(1-h[1]/h[3]),947-540*(1-h[1]/h[3])))
                if key=='pixels':
                    cores=[v[:3,3] for k0,v in obj.items() if k0.startswith('exposure core')]
                    if len(cores)==2:rads.append(float(np.linalg.norm(cores[0]-cores[1])/w.Detector.pitch))
            if group=='tri' and key in ('angle','half','define','tangent'):
                for name,mat in obj.items():
                    if name.startswith('stellar sightline'):
                        p=mat[:3,3]+.5*mat[:3,2]
                        star=obj['near source'][:3,3]
                        light_err.append(float(abs(np.linalg.norm(p-star)-.344)))
            # Tangents to the apparent globe give *exact* sphere extents, even
            # in the off-axis dual composition. All listed body meshes are unit spheres.
            for name,mat in obj.items():
                if not name.startswith(('Earth','Sun ·','near source','Cepheid with','second Cepheid','Venus')):continue
                if 'orbit' in name:continue
                radius=np.linalg.norm(mat[:3,0])*(w.Triangulation.VENUS_R if name.startswith('Venus') else 1.)
                h=vp@mat[:,3]
                spans=[]
                for axis in range(2):
                    a1,a2=vp[axis,:3],vp[3,:3]
                    v1,v2=h[axis],h[3]
                    A=v2**2-radius**2*(a2@a2)
                    B=v1*v2-radius**2*(a1@a2)
                    C=v1**2-radius**2*(a1@a1)
                    assert A>0
                    spans.append((B+np.array([-1,1])*np.sqrt(max(0,B*B-A*C)))/A)
                left,right=960*(1+spans[0])
                top,bottom=540*(1-spans[1][::-1])
                bodies.append((float(min(left,1920-right,top,947-bottom)),total,key,name))
                if key in DUAL:
                    split.append((float(min(937-right,top-156,832-bottom,left)),total))
            total+=1
        del data
        print(f"checked {total}/{t['frames']} frames, {len(errors)} boundary alerts",flush=True)
    result={'revision':revision,'frames':total,'chapter_frames':dict(counts),'telescope_earth_clearance':min(observed),
            'max_sightline_error':float(max(beam_err)),'max_sky_error_px':max(sky_err),
            'sensor_four_pixel_spacing':float(np.mean(rads)),'max_stellar_endpoint_error':max(light_err),
            'telescope_images_patch_conservative_inner_px':float(min(margin)),'sensor_unrounded_bounds_px':float(min(chips)),
            'max_fold_error':max(proof),'min_radar_clearance':min(pulse_clearance),
            'shell_area_ratio':(patches[-1]/patches[0])**2,'max_sample_error_px':max(samples),
            'annual_positions_before_after':epoch_counts,'quarterly_corrections_px':correction,
            'bounds_to_review':errors[:4],'body_min_clearance_frame':min(bodies),
            'orbit_min_clearance_frame':min(split),'chip_vertical_clearance':float(min(detector_edges))}
    print(json.dumps(result,ensure_ascii=False,indent=2))
    assert total==t['frames'] and set(counts)==set(WHERE)
    assert min(observed)>.45 and max(beam_err)<1e-5 and max(sky_err)<.01
    assert max(abs(v-4.) for v in rads)<1e-5 and max(light_err)<1e-5
    assert max(proof)<1e-5 and min(pulse_clearance)>-1e-6 and not errors and min(chips)>0
    assert abs(result['shell_area_ratio']-4.)<1e-6 and max(samples)<.001
    assert epoch_counts==[13,4] and np.allclose(correction,a.MU*1450.*a.EPOCHS,atol=.001)
    assert min(split)[0]>0 and min(bodies)[0]>0 and min(detector_edges)>0
    (ROOT/'output').mkdir(exist_ok=True)
    (ROOT/'output/camera-check.json').write_text(json.dumps(result,indent=2))
if __name__=='__main__':matrix_check()
