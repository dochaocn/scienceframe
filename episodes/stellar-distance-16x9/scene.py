"""Native 16:9 direction for the same seven sets, models, physics and cues."""
import math
from pathlib import Path
from runpy import run_path

import numpy as np

# Read the original set definitions, including its local land data. There is
# only one model of the instrument, the two epochs, and the optical bench.
SOURCE = Path(__file__).resolve().parents[1] / 'stellar-distance'
original = run_path(str(SOURCE / 'scene.py'))
o, w, WHERE = (original[k] for k in ('o', 'w', 'WHERE'))
X, Y, Z = np.eye(3)
SKY_X, SKY_Y = 1375., 520.
ORBIT_X = 480.
GATE_X, TELE = 960., 2.
DUAL = {'hook','replay','return','both','anniversary','fit','tilt'}
LONG = {'ruler','arcsec','parsec','flux','calibrate','cepheids'}


def orbit_rig(eye):
    """The orbit shares time, but not spatial scale, with the sky at right.
    Face the oblique observer so Earth passes above and below the Sun."""
    slope = (GATE_X - ORBIT_X) / (TELE*o.F)
    center = eye + 36.7 * (Y - slope * X)
    return center, o.rz(math.atan(slope)) @ o.rx(.71)


def wide_camera(azimuth=0.):
    # Lock roll and azimuth throughout the half-year crossing. +X is screen right.
    b = o.basis(azimuth, -.775)
    return 2.80*Z + 21*b[:,2], b, 21*107., 467., 1300.


def star_field(count):
    """A repeatable full-width background with fixed landmarks off the paths."""
    rng = np.random.default_rng(917)
    bright = [(1043,373),(1141,267),(1209,807),(1380,438),(1396,651),
              (1555,795),(1688,684),(1770,617),(1791,264),(1071,668)]
    points = [(x,y,3.5 + i%3*.65) for i,(x,y) in enumerate(bright)]
    while len(points) < count:
        x,y = rng.uniform([65,180],[1855,907])
        if abs(x-937)<16 or (824<y<905 and min(abs(x-480),abs(x-1410))<114):
            continue
        if abs(math.hypot(x-SKY_X,y-SKY_Y)-212)<56:continue
        if abs(math.hypot(x-SKY_X-273,y-SKY_Y+137)-84.8)<54:continue
        points.append((x,y,None))
    return points


class Episode(original['Episode']):
    def blender_setup(self, st):
        super().blender_setup(st)
        self.stars = None

    def frame_camera(self,st,key,eye,b,f,cy,cx=1300.):
        # VERTICAL gate in the source: both shifts are in fractions of gate height.
        o.camera(st,eye,b,f,cy)
        st.cam.data.shift_x = (st.width/2 - cx) / st.height
        if not self.orb or WHERE[key] in ('court','detector','flux'): return
        if self.stars is None:
            self.stars = star_field(len(self.orb.points))
        for (ob,_,_,depth,r), (x,y,rad) in zip(self.orb.points,self.stars):
            if ob.hide_render:continue
            if key not in DUAL|LONG and x<842 and 224<y<770:
                ob.hide_render=True
                continue
            if key in DUAL:depth += 56.
            ob.location = eye + b @ np.array([x-cx,cy-y,-f]) * (depth/f)
            ob.scale = (depth*(rad or r)/f,)*3

    def blender_frame(self,st,cue,progress,local_frame,cue_frames):
        super().blender_frame(st,cue,progress,local_frame,cue_frames)
        if (st.width,st.height)==(1200,1600):return
        key,u=cue['id'],progress
        group=WHERE[key]
        orb=self.orb
        b=np.array(st.cam.rotation_euler.to_matrix())
        eye=np.array(st.cam.location)
        def shot(*args):
            self.frame_camera(st,key,*args)

        if key in DUAL:
            # Use a longer lens to avoid widening Earth at the left edge.
            # For the right field translate each mesh along its depth plane
            # by a fixed angle, then extend both depth and focal length in
            # the same ratio. The projected separation and phase are invariant.
            shot(eye,b,TELE*o.F,SKY_Y,GATE_X)
            images=orb.cores+orb.psfs
            if group=='observations':images=images+self.kits[group].record
            for ob in images:
                if ob.hide_render:continue
                v=np.array(ob.location)-eye
                v[0]+=(SKY_X-GATE_X)*v[1]/o.F
                v[1]*=TELE
                ob.location=eye+v
            center,orient=orbit_rig(eye)
            t=(o.epoch(key,u) if group=='observatory' else w.Observations.sky_state(key,u)[0])
            earth=o.R*o.AnnualParallax.observer(t)
            o.pose(orb.earth,center+orient@earth,orient@o.rx(o.SPIN)@o.rz(-2.48),o.EARTH)
            o.pose(orb.track,center,orient@o.rz(math.pi+t*math.tau))
            o.pose(orb.sun,center,o.rz(.42*t),o.SUN)
            o.pose(orb.sunlight,center,b,o.SUN)
            for arc in orb.arcs:o.pose(arc,center,b,o.SUN)
        elif group=='observatory':
            mode,a=o.shot(cue,u,local_frame)
            if mode=='beauty':
                light=o.rx(-1.06)
                b=light@o.basis(.61-.89*a/5,.54-.30*a/5,1.02)
                target=light@(-1.33*Z)
                shot(target+8.8*b[:,2],b,8.8*196,473,1310)
            else:
                view=wide_camera(.30*w.smooth(u) if key=='question' else 0.)
                shot(*view)
                for ob,r in ((orb.sunlight,o.SUN),(orb.glimmer,o.GOLD)):
                    o.pose(ob,np.array(ob.location),view[1],r)
                for arc in orb.arcs:o.pose(arc,o.O,view[1],o.SUN)
        elif group=='court':
            shot(eye,b,1190.,458.,1280.)
        elif group=='detector':
            # Identical scale at the end of the approach and when comparing noise.
            magnification=150.-32.*(1-w.smooth(u,.0,.84)) if key=='sensor' else 150.
            shot(eye,b,10.8*magnification,468.,1315.)
        elif key in ('baseline','scale'):
            shot(eye,b,17*143.,475.,1300.)
        elif key=='ruler':
            b=o.basis(.23,.192,math.pi/2)
            shot(14*b[:,2],b,14*218.,516.,960.)
        elif group=='tri':
            # Keep the long side vertical as spoken. 'pair' and 'triangle' share
            # the exact join pose. Labelled Euclidean comparisons are front-on.
            if key in ('tangent','result','inverse'):
                b=o.basis(0,0)
                eye=3.08*Z+.98*X+22*b[:,2]
                shot(eye,b,22*106,463.,1330.)
            elif key in ('pair','triangle','define'):
                zoom=w.smooth(u,.28,1.) if key=='triangle' else (w.smooth(u,.42,1.) if key=='define' else 0.)
                shot(eye,b,22*(101.+3*zoom),448.+15*zoom,1300.)
            else:
                shot(eye,b,22*104.,463.,1300.)
        elif key in ('arcsec','parsec'):
            # Looking down nearly the same axis as before, rotate the camera
            # about that axis so the photon path spans the wide gate.
            roll=-.22 if key=='arcsec' else .127
            shot(eye,b@o.rz(math.pi/2-roll),15*(184. if key=='arcsec' else 215.),535.,960.)
        elif key=='motion':
            orb.scope.pose(-2.41*Z,o.unit([.06,.31,1.]))
            shot(eye,b,o.F*1.24,252.,1310.)
        elif group=='flux':
            b=o.basis(.15,-.46,math.pi/2)
            shot(14*b[:,2],b,14*181.,548.,960.)
            o.pose(orb.glimmer,self.kits[group].source,b,.46)
        elif key=='pulse':
            shot(eye,b,16*191.,472.,1305.)
        elif key=='cepheids':
            kit=self.kits[group]
            for sign,objects in ((-1,(kit.primary,orb.glimmer)),(1,(kit.twin,kit.halo))):
                for ob in objects:ob.location=sign*1.65*X
            shot(eye,b,16*242.,525.,960.)
        elif key=='far':
            # Open up the horizontal spacing without changing either receiver distance.
            kit=self.kits[group]
            for i,pair in enumerate(((kit.primary,orb.glimmer),(kit.twin,kit.halo))):
                for ob in (*pair,kit.probes[i],kit.plates[i],kit.stems[i]):
                    ob.location.x=(-1 if not i else 1)*2.12
            b=o.basis(0,.28)
            for halo in (orb.glimmer,kit.halo):
                o.pose(halo,np.array(halo.location),b,halo.scale.x)
            shot(16*b[:,2],b,16*130.,503.,1300.)
        else:
            raise ValueError(key)

    def validate(self,timeline):
        results=super().validate(timeline)
        # Report distances in final pixels for the new perspective.
        court=w.Courtyard
        for check in results:
            if check['name'].startswith('铅笔相对'):
                check['actual']=[v*1190./court.FOCAL for v in check['actual']]
                check['pass']=check['actual'][0]>check['actual'][1]>0
        return results
