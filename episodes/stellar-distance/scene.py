"""Full-length original episode. Scene changes are stateless and can be evaluated out of order."""
from pathlib import Path
import sys,math
import numpy as np
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT))
import observatory as o
import workshop as w
import astrometry as a
from scienceframe.domains.models import set_visible
from scienceframe.domains.astronomy.photospheres import land_mask

GROUPS={
 'observatory':('__title__','hook','question','instrument','crossing','replay','return','end'),
 'court':('pencil','swap','reach'),
 'tri':('baseline','ruler','scale','pair','triangle','angle','half','define','longer','tangent','inverse','result'),
 'observations':('arcsec','parsec','motion','tilt','both','anniversary','fit'),
 'detector':('sensor','pixels','noise','limit'),
 'candle':('pulse','cepheids','far'),
 'flux':('flux','calibrate')
}
WHERE={key:group for group,keys in GROUPS.items() for key in keys}

def freeze(st,objs):
    """Bake static bevels/curves once through Blender, leave transforms and materials live."""
    import bpy
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    for ob in objs:
        if ob.type=='MESH' and ob.modifiers:
            evaluated=ob.evaluated_get(graph)
            data=bpy.data.meshes.new_from_object(evaluated,depsgraph=graph)
            ob.modifiers.clear()
            ob.data=data
        if ob.type=='MESH' and not ob.modifiers:
            ob.data['sf_immutable_geometry']=True
    curves=[ob for ob in objs if ob.type=='CURVE']
    if curves:
        bpy.ops.object.select_all(action='DESELECT')
        for ob in curves: ob.select_set(True)
        bpy.context.view_layer.objects.active=curves[0]
        bpy.ops.object.convert(target='MESH')
        for ob in curves:ob.data['sf_immutable_geometry']=True
        bpy.ops.object.select_all(action='DESELECT')

class Episode:
    def blender_setup(self,st):
        self.kits={}
        self.current=None
        self.orb=None
        self.members={}
        self.dome=[]

    def create(self,st,fn):
        import bpy
        initial=set(st.scene.objects)
        kit=fn()
        objs=[ob for ob in st.scene.objects if ob not in initial and ob.type in ('MESH','CURVE')]
        freeze(st,objs)
        return kit,objs

    def blender_frame(self,st,cue,progress,local_frame,cue_frames):
        key=cue['id']
        group=WHERE[key]
        if self.orb is None and group not in ('court','detector'):
            self.orb,self.dome=self.create(st,lambda:o.Observatory(st))
        if group!='observatory' and group not in self.kits:
            factory={'court':lambda:w.Courtyard(st),'tri':lambda:w.Triangulation(st,self.orb),
                     'observations':lambda:w.Observations(st,self.orb),'detector':lambda:w.Detector(st),
                     'candle':lambda:w.Candle(st,self.orb),'flux':lambda:w.Flux(st)}
            self.kits[group],self.members[group]=self.create(st,factory[group])
        if self.current!=key:
            for name,objs in self.members.items():
                set_visible(objs,name==group)
            set_visible(self.dome,False)
            if self.orb and self.orb.high:self.orb.high.hide_render=True
            self.current=key
        if group=='observatory':
            self.orb.blender_frame(st,cue,progress,local_frame,cue_frames)
        elif group in ('court','detector'):
            self.kits[group].frame(st,key,progress)
        else:
            self.kits[group].frame(st,key,progress,self.orb)

    def validate(self,timeline):
        results=o.Observatory.__new__(o.Observatory).validate(timeline)
        def check(name,actual,passed):
            results.append({'name':name,'actual':actual,'pass':bool(passed)})
        for name,value,passed in a.tests():check(name,value,passed)
        rows=timeline['rows']
        seen={row['id'] for row in rows}
        check('每条旁白都有独立场景状态',len(seen),seen==set(WHERE))
        shift=[]
        for d in (w.Courtyard.FRONT,w.Courtyard.BACK):
            shift.append(2*w.Courtyard.EYE*w.Courtyard.FOCAL*(1/d-1/w.Courtyard.DIST))
        check('铅笔相对窗框的近远视差 px',shift,shift[0]>shift[1]>0)
        tri=w.Triangulation
        echoes=[]
        proof_error=[]
        patch=[]
        width_error=[]
        track=[]
        gap=100.
        maxerror=0.
        for row in rows:
            key=row['id']
            n=row['end_frame']-row['start_frame']
            for k in range(n):
                u=k/(n-1)
                if WHERE[key]=='court':
                    x,d=w.Courtyard.view(key,u)
                    gap=min(gap,8.15-d-.127)
                if key=='scale':
                    t=.42*u
                    p1=2.54*o.AnnualParallax.observer(t)
                    p2=tri.VENUS_ORBIT.position(t+.09)
                    gap=min(gap,np.linalg.norm(p1-p2)-.469-tri.VENUS_R,np.linalg.norm(p2)-tri.VENUS_R-.70)
                if key=='ruler':
                    z=tri.echo(u)
                    echoes.append(min(z+2.09-.875,2.09-z-tri.VENUS_R*2.45)-tri.RADAR_RADIUS)
                if key in ('flux','calibrate'):
                    patch.append(w.Flux.radius(key,u))
                if key=='half':
                    end=o.rz(tri.fold(u))@(-tri.R*o.X)
                    proof_error.append(abs(np.linalg.norm(end)-tri.R))
                    if k==n-1:proof_error.append(np.linalg.norm(end-tri.R*o.X))
                if key in ('half','tangent','define','longer','angle','inverse','result'):
                    h=w.Triangulation.height(key,u)
                    turn=o.rz(tri.diameter(key,u))
                    ends=np.array([turn@(x*o.X) for x in (-tri.R,tri.R)])
                    width_error.append(abs(np.linalg.norm(ends[1]-ends[0])-2*tri.R))
                    rays=np.array([o.unit(x-h*o.Z) for x in ends])
                    maxerror=max(maxerror,abs(2*math.atan(tri.R/h)-math.acos(rays[0]@rays[1])))
                if key in ('tilt','both','anniversary','fit'):
                    t,q=w.Observations.sky_state(key,u)
                    track.append(q)
                if key=='far':
                    gap=min(gap,2.2-.047-.625*1.10)
        check('笔与窗、金星与日地、受光板与星球净距下界',float(gap),gap>0)
        check('双视线顶角与两倍半角最大差，弧度',float(maxerror),maxerror<1e-10)
        check('轮廓翻转、重合与基线长度最大误差',float(max(proof_error+width_error)),
              max(proof_error+width_error)<1.e-9)
        check('雷达信号到两星表面净距下界，允许触面',float(min(echoes)),min(echoes)>-1e-9)
        bound=np.abs(track).max(0)
        check('视场内自行与视差范围 px',bound.tolist(),np.all(bound<[380,218]))
        mask=land_mask(ROOT/'ne_110m_land.shp',360,180)
        check('地貌经纬校验，非洲为陆地，太平洋为水',[bool(mask[90,198]),bool(mask[90,35])],
              mask[90,198] and not mask[90,35])
        area_ratio=(patch[-1]/patch[0])**2
        check('球面等立体角面积比、首末半径与单调扩展',[area_ratio,patch[0],patch[-1]],
              abs(area_ratio-4)<1e-10 and np.min(np.diff(patch))>=0)
        return results
