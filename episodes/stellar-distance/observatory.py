"""An orbiting viewpoint. All light sources, optics and reference stars are bpy meshes."""
import math
from pathlib import Path

import numpy as np
from scienceframe import blender_components as bc, materials as m
from scienceframe.domains.astronomy import KeplerOrbit
from scienceframe.domains.astronomy.parallax import AnnualParallax, PolarField
from scienceframe.domains.astronomy.models import ParallaxSightlines
from scienceframe.domains.astronomy.photospheres import globe
from scienceframe.domains.astronomy.telescope import SpaceTelescope
from scienceframe.domains.models import set_visible, set_rod_between
from scienceframe.geometry import unit

ROOT = Path(__file__).resolve().parent
O = np.zeros(3)
X,Y,Z = np.eye(3)
R = 2.44
EARTH = .55
SUN = .70
GOLD = .434
TARGET = 8.16*Z
TRACK = KeplerOrbit(R,0.,1.)
F = 2300.
FIELD = PolarField(F)
# Depth magnification with respect to the compressed side view, same ratio for both stars.
DEPTH = F*R/212.
STARS = np.array([[0.,0.,DEPTH], [273.*2.5*DEPTH/F, -137.*2.5*DEPTH/F, 2.5*DEPTH]])
AXIS_Y = 673.
SPIN = math.radians(23.44)
RIG_DEPTH = 17.
RIG_DOWN = (1232.-AXIS_Y)*RIG_DEPTH/F
SCOPE_LENGTH = 2.16
HERO_HEIGHT = 3.04
HERO_R = 1.055
SMALL = .896
BORE = 1.46
APERTURE = BORE+SMALL/2

def turn(a):
    return math.cos(a),math.sin(a)

def rx(a):
    c,s=turn(a)
    return np.array([[1.,0,0],[0,c,-s],[0,s,c]])

def rz(a):
    c,s=turn(a)
    return np.array([[c,-s,0],[s,c,0],[0,0,1.]])

def pose(ob, p, basis=np.eye(3), scale=1.):
    from mathutils import Matrix
    ob.location = p
    ob.rotation_mode='QUATERNION'
    ob.rotation_quaternion=Matrix(basis.tolist()).to_quaternion()
    ob.scale=(scale,)*3

def basis(azimuth, el, roll=0.):
    c,s=turn(azimuth)
    a,b=turn(el)
    back=np.array([s*a,-c*a,b])
    right=np.array([c,s,0])
    up=np.cross(back,right)
    return np.column_stack((right,up,back)) @ rz(roll)

def camera(st, eye, axes, focal, cy):
    from mathutils import Matrix
    c=st.cam.data
    c.type='PERSP'
    c.sensor_fit='VERTICAL'
    c.sensor_height=24.
    c.lens=24*focal/st.height
    c.shift_x=0
    c.shift_y=cy/st.height-.5
    c.clip_start=.08
    c.clip_end=300.
    st.cam.location=eye
    st.cam.rotation_euler=Matrix(axes.tolist()).to_euler()

def epoch(key, progress):
    if key=='hook': return .5*min(1.,max(0.,(progress-.24)*2.55))
    if key=='question':return .5
    if key=='crossing':
        return .5*min(progress/.68,1.)
    if key=='replay':
        return .5*min(progress/.765,1.)
    if key=='return':
        return .5+.5*min(progress/.755,1.)
    return 0.

def phases(key, u):
    t=epoch(key,u)
    return t,AnnualParallax.observer(t)*R

def shot(cue, u, local):
    key=cue['id']
    if key=='question': return 'wide',.96-.78*u
    if key=='end':return 'beauty',4.8-4.6*u
    if key=='__title__': return 'beauty',u*1.5833
    if key=='instrument' and local<82: return 'beauty',1.58333+local/24
    if key=='instrument': return 'wide',-.32*(1-(local-82)/68)
    if key=='crossing': return 'wide',u
    return 'eyepiece',u


def radiance(st, name, tint, outer=5., spokes=True):
    """Optical falloff of a saturated image. Concentric emissive mesh strips around
    the luminous core, with a smoothly varying diffracted profile. No overlays."""
    import bpy
    n=768
    angles=math.tau*np.arange(n)/n
    profile = (1+.48*np.abs(np.cos(2*angles))**100) if spokes else np.ones(n)
    verts=[]
    faces=[]
    mats=[]
    rings=46
    colors=np.asarray(tint)
    # Narrowing the actual outer mesh facets feathers the optical response into
    # the unmodified SF background without requiring alpha materials.
    index=np.arange(n)
    for i in range(rings):
        q=(i+.5)/rings
        weight=(1.-q)**2.74
        floor=np.array([.014,.027,.050]) if spokes else np.array([.014,.026,.052])
        color=(weight*colors + (1-weight)*floor)*.125
        mats.append(m.Material(tuple(color),1.,.85,9.8))
        for u in (i/rings,(i+1)/rings):
            feather=math.sin(math.pi*.5*np.clip((1-u)/.50,0,1))**2
            radius=(.87+(outer-.87)*u**1.38)*(1+(profile-1)*math.sin(math.pi*u)**2)
            for sign in (-1,1):
                phase=angles+sign*math.pi/n*feather
                # Align neighbouring edges at the same radius in the dense centre.
                other=np.roll(radius,-sign)
                r=radius+(other-radius)*.5*feather
                verts.append(np.stack([np.cos(phase)*r,np.sin(phase)*r,
                                       np.zeros(n)-.025*u],axis=1))
        a=index+n*4*i
        faces.append(np.stack((a,a+2*n,a+3*n,a+n),axis=1))
    verts=np.vstack(verts).tolist()
    faces=np.vstack(faces).tolist()
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    ob=bpy.data.objects.new(name,mesh)
    st.scene.collection.objects.link(ob)
    for mat in mats: mesh.materials.append(st.material(mat))
    mesh.polygons.foreach_set('material_index',np.repeat(np.arange(rings,dtype='i4'),n))
    return st.native(ob)


def sky(st, count=332):
    """Different depths, directions and stellar radiances. Camera translation is
    removed for this far-field limit, without suppressing nearby stellar parallax."""
    import bpy
    rng=np.random.default_rng(308)
    stars=[]
    # Each point is a linked sphere on its own ray, normalized to a pixel diameter.
    colors=[('687E98',.13),('9FBAD4',.46),('CCDBEB',.91),('DFEDFF',1.6),('FFF6E0',1.8)]
    base=[bc.sphere(st,O,1.,m.hexmat(c,0.,.85,glow),"background point source") for c,glow in colors]
    lights=[(105,510,5.0),(165,560,3.3),(255,490,4.3),(200,701,4.7),(285,806,3.7),
            (490,543,4.8),(528,565,3.5),(896,814,4.7),(919,851,3.),(858,911,4.9),
            (595,795,3.6),(646,816,3.2),(494,736,2.6)]
    for k in range(count):
        u,v=rng.uniform([.03,.145],[.97,.817])
        j=rng.choice(4,p=[.53,.29,.15,.03])
        radius=rng.uniform(.64,1.13)+j*.48
        if k<len(lights):
            a,b,radius=lights[k]
            u,v,j=a/1080,b/1920,3+(k%3==0)
        def too_close(cx,cy,r,margin):
            d=math.hypot((u-.5)*.966*1080-cx,v*1920-AXIS_Y-cy)
            return abs(d-r)<margin
        if too_close(0,0,212,88) or too_close(273,-137,84.8,66):
            continue
        ob=bpy.data.objects.new("distant reference",base[j].data)
        st.scene.collection.objects.link(ob)
        stars.append((st.native(ob),u,v,rng.uniform(103.,151.),radius))
    set_visible(base,False)
    return stars


def corona_loops(st):
    """Short photospheric arches; illustrative activity, not a magnetic-field solve."""
    result=[]
    for offset,scale in [(1.06,.165),(1.26,.068),(-1.80,.105),(-.68,.08),(2.55,.096)]:
        for j in range(3):
            pts=[]
            for q in np.linspace(-1.,1.,36):
                a=offset+q*scale*(.62+j*.18)
                r=.996+scale*(1-q*q)*(.63+j*.21)
                pts.append((r*math.cos(a),r*math.sin(a),.035*math.sin(3*q+j)))
            result.append(bc.wire(st,pts,.0056,m.hexmat('FF7418',0.,.6,1.8),"solar prominence"))
    return result

class Observatory:
    def __init__(self,st):
        self.earth=globe(st,'Earth · land and cloud deck',1.,'earth',
                         land_file=ROOT/'ne_110m_land.shp',resolution=(352,176))
        self.high=None
        self.sun=globe(st,'Sun · photosphere',1.,'sun',resolution=(348,174))
        self.gold=globe(st,'near source',1.,'gold',resolution=(144,72),seed=14)
        self.scope=SpaceTelescope(st,SCOPE_LENGTH)
        gap=.43/math.tau
        self.track=bc.wire(st,TRACK.swept_path(gap,1-gap,384),.010,
                           m.hexmat('49728E',.4,.64,.14),'orbit locus')
        self.ray=bc.rod(st,O,Z,.013,m.hexmat('FFCB76',.06,.65,.5),'line of sight')
        self.points=sky(st)
        self.arcs=corona_loops(st)
        self.sunlight=radiance(st,'corona',(.64,.077,.002),1.34,False)
        self.glimmer=radiance(st,'stellar envelope',(.85,.38,.022),1.58,False)
        self.psfs=[radiance(st,'golden diffraction',(.99,.448,.041),5.15),
                   radiance(st,'blue diffraction',(.023,.337,1.),5.3)]
        self.cores=[bc.sphere(st,O,1.,m.hexmat('FFE27A',.02,.75,6.),'golden stellar image'),
                    bc.sphere(st,O,1.,m.hexmat('6FC9FF',.02,.75,4.),'blue stellar image')]
        self.lights=[self.sun,self.sunlight,self.track,*self.arcs]

    def set_camera(self,st,eye,axes,focal,cy,par=0.,density=1.):
        camera(st,eye,axes,focal,cy)
        for i,(ob,u,v,depth,r) in enumerate(self.points):
            ob.hide_render=i>len(self.points)*density
            if ob.hide_render: continue
            # Maintain an empty gutter adjacent to the edges for SF's smear filter.
            x=.5+(u-.5)*.966+par*(.25+25/depth)
            p=eye+axes@np.array([(x-.5)*st.width/focal,(cy-v*st.height)/focal,-1.])*depth
            ob.location=p
            ob.scale=(depth*r/focal,)*3

    def blender_frame(self,st,cue,progress,local_frame,cue_frames):
        key=cue['id']
        kind,a=shot(cue,progress,local_frame)
        t,earth=phases(key,progress)
        hero=kind=='beauty'
        wide=kind=='wide'
        eyepiece=kind=='eyepiece'
        self.scope.show(hero or wide)
        self.earth.hide_render=hero
        if hero and self.high is None:
            self.high=globe(st,'Earth closeup · land and cloud deck',1.,'earth',
                            land_file=ROOT/'ne_110m_land.shp',resolution=(928,464))
            self.high.data['sf_immutable_geometry']=True
        if self.high:self.high.hide_render=not hero
        set_visible(self.lights,not hero)
        set_visible([self.gold,self.glimmer,self.ray],wide)
        set_visible([*self.psfs,*self.cores],eyepiece)
        if hero:
            cover=st.width*4==st.height*3
            f=a/5.
            lighting=rx(-1.06)
            b=lighting@basis(.65-.98*f, .59-.39*f, .41+.11*f)
            target=lighting@(-Z*1.20)
            eye=target+8.8*b[:,2]
            width=4.98 if cover else 4.56
            self.set_camera(st,eye,b,8.8*st.width/width,st.height*(.568 if cover else .482),
                            par=.065*(f-.5),density=.70)
            self.scope.root.scale=(SCOPE_LENGTH/2,)*3
            self.scope.pose(O,lighting@Z)
            pose(self.high,lighting@(-Z*HERO_HEIGHT),lighting@rx(-SPIN)@rz(-2.61),HERO_R)
            return
        if wide:
            b=basis(-.115+.22*a, -.701,0.)
            if key=='question':
                b=basis(.11+.36*progress,-.67,.07)
                earth=R*X
                t=.5
            target=Z*3.33
            eye=target+21*b[:,2]
            self.set_camera(st,eye,b,21*1080/7.08,924,par=.04*(.5-a),density=.72)
            org=O
            local=np.eye(3)
            pose(self.gold,TARGET,rz(.18*t),GOLD)
            pose(self.glimmer,TARGET,b,GOLD)
            self.scope.root.scale=(SMALL/2,)*3
            self.scope.pose(earth+BORE*Z,Z,wing=(.93,-.36,0.))
            segment=ParallaxSightlines.segments([earth+APERTURE*Z,-earth+APERTURE*Z],TARGET,0,GOLD)[0]
            set_rod_between(self.ray,*segment,1.)
        else:
            # Exact pinhole projection of the near and far stars. Map the pole to
            # camera +Y and sky up to world +Z. No animated screen-space sprites.
            b=np.column_stack([X,Z,-Y])
            field=rx(-math.pi/2)
            eye=field@earth-RIG_DEPTH*Y
            self.set_camera(st,eye,b,F,AXIS_Y)
            for i,star in enumerate(STARS):
                if i and key=='hook':
                    set_visible([self.cores[i],self.psfs[i]],False)
                    continue
                center=field@star-RIG_DEPTH*Y
                radius=(19.5,14.5)[i]*star[2]/F
                pose(self.cores[i],center,b,radius)
                pose(self.psfs[i],center,b,radius)
            # The simultaneously visible lower model is a second, rigid camera-relative
            # orbit, independent of the observer's perspective magnification above.
            org=eye+RIG_DEPTH*Y-RIG_DOWN*Z
            local=rx(.480)
        pose(self.earth,org+local@earth,local@rx(SPIN)@rz(-2.48),EARTH)
        if key=='question':
            self.ray.hide_render=True
        pose(self.track,org,local@rz(math.pi+t*math.tau))
        pose(self.sun,org,local@rz(.5*t),SUN)
        pose(self.sunlight,org,b,SUN)
        for loop in self.arcs: pose(loop,org,b,SUN)

    def validate(self,timeline):
        checks=[]
        def check(name,value,ok):
            checks.append(dict(name=name,actual=value,**{'pass':bool(ok)}))
        gap=1e9
        err=0.
        projerr=0.
        closest=1e9
        paths={}
        for row in timeline['rows']:
            if row['id'] not in ('__title__','instrument','crossing','replay','return'):
                continue
            key=row['id']
            path=[]
            n=row['end_frame']-row['start_frame']
            for k in range(n):
                u=k/max(1,n-1)
                _,e=phases(key,u)
                mode,_=shot(row,u,k)
                if mode=='beauty':
                    gap=min(gap,HERO_HEIGHT-SCOPE_LENGTH/2-HERO_R)
                    continue
                gap=min(gap,np.linalg.norm(e)-SUN*1.22-EARTH)
                err=max(err,abs(np.linalg.norm(e)-R))
                if mode=='wide':
                    gap=min(gap,BORE-SMALL/2-EARTH)
                    line=ParallaxSightlines.segments([e+APERTURE*Z,-e+APERTURE*Z],TARGET,0,GOLD)[0]
                    err=max(err,np.linalg.norm(unit(line[1]-line[0])-unit(TARGET-e-APERTURE*Z)))
                    continue
                pos=FIELD.project(e,STARS)
                closest=min(closest,np.linalg.norm(pos[1]-pos[0]))
                delta=pos-FIELD.project(O,STARS)
                projerr=max(projerr,np.max(np.abs(delta[0]-delta[1]*2.5)))
                path.append(pos)
            if path: paths[key]=np.asarray(path)
        check('轨道半径与金色视线方向最大误差',float(err),err<1e-10)
        check('望远镜与地球、日珥包络与地球的最小轴向或径向净距',float(gap),gap>0.)
        check('远近投影移动比 1:2.5 的最大误差 px',float(projerr),projerr<1e-9)
        check('两星像中心最小距离 px',float(closest),closest>80.)
        p=paths['replay']
        span=p[-1,:,0]-p[0,:,0]
        check('向右换位，金蓝两颗星像向左移动 px',span.tolist(),np.allclose(span,[-424.,-169.6]))
        error=max(np.max(np.abs(paths['return'][0]-p[-1])),np.max(np.abs(paths['return'][-1]-p[0])))
        check('半年衔接与全年复位误差 px',float(error),error<1e-10)
        check('连续运动覆盖帧数',int(sum(len(x) for x in paths.values())),len(p)>96)
        check('对称位置测距例（秒差距、光年）',[AnnualParallax(.1).distance_pc,32.6],
              abs(1/(4*.05/2)-AnnualParallax(.1).distance_pc)<1e-10)
        return checks
