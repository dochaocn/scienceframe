"""Episode-only optical bench, architectural reference, detector, and light collection models."""
import math
import numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.domains.models import set_rod_between,set_visible
from scienceframe.geometry import unit
import observatory as o
from observatory import X,Y,Z,O,rx,rz,basis,pose,camera
from astrometry import smooth,phase,PIXELS,P,SIGMA,SCATTER

SLATE=m.hexmat('283F57',.62,.4)
EDGE=m.hexmat('698197',.78,.36)
GILT=m.hexmat('E4A445',.75,.4)
WOOD=m.hexmat('DBA96A',.08,.58)
CYAN=m.hexmat('45D8F2',.25,.35,.38)
WARM=m.hexmat('FFB648',.12,.39,.7)
WHITE=m.hexmat('FFF3C7',.1,.37,1.3)
INK=m.hexmat('102337',.46,.38)
PANE=m.hexmat('1E4F71',.58,.34)
COPPER=m.hexmat('CD6F36',.68,.42)

def box(st,c,d,mat,name='machined panel',r=.02):
    return bc.rounded_box(st,c,d,min(r,min(d)*.46),mat,name)

def link(st,src,p,name):
    import bpy
    ob=bpy.data.objects.new(name,src.data)
    st.scene.collection.objects.link(ob)
    ob.location=p
    return st.native(ob)

def row(st,centres,dims,mat,name,r=.01):
    import bpy
    orig=box(st,centres[0],dims,mat,name,r)
    # Share the evaluated fillet and normals, not the unmodified control cage.
    bpy.context.view_layer.update()
    graph=bpy.context.evaluated_depsgraph_get()
    mesh=bpy.data.meshes.new_from_object(orig.evaluated_get(graph),depsgraph=graph)
    orig.modifiers.clear()
    orig.data=mesh
    return [orig]+[link(st,orig,p,name) for p in centres[1:]]

def cone(st,z0,z1,r0,r1,material,name):
    import bpy
    bpy.ops.mesh.primitive_cone_add(vertices=128,radius1=r0,radius2=r1,depth=z1-z0,location=(0,0,(z0+z1)*.5))
    ob=bpy.context.object
    for p in ob.data.polygons:p.use_smooth=len(p.vertices)<=4
    return bc.finish(st,ob,material,name)

def place_rod(st,p,q,r,mat,name):
    return bc.rod(st,p,q,r,mat,name)

def setbar(ob,a,b):
    set_rod_between(ob,a,b,1.)

def bar(st,r,mat,name):
    return bc.rod(st,O,Z,r,mat,name)

class Courtyard:
    DIST=8.5
    FOCAL=1560.
    EYE=.418
    FRONT=3.85
    BACK=6.48
    def __init__(self,st):
        import bpy
        # Weathered, projecting window bays. The asymmetric trim and planters
        # make the fixed, distant windows easy to recognize after a viewpoint change.
        box(st,(0,8.88,.04),(4.13,.54,5.22),SLATE,'building',.10)
        for z in (-2.53,-.76,.91,2.59):
            box(st,(0,8.58,z),(4.28,.23,.118),EDGE,'cornice',.044)
            box(st,(0,8.47,z+.046),(4.32,.055,.041),m.BRASS,'drip edge')
        for x in (-2.,-1.,0.,1.,2.):
            box(st,(x,8.56,.035),(.115,.20,5.05),EDGE,'pier',.036)
        for z in (-1.60,.09,1.76):
            for x in (-1.5,-.5,.5,1.5):
                box(st,(x,8.57,z),(.854,.098,1.29),m.CERAMIC,'sash frame',.044)
                box(st,(x,8.507,z),(.74,.042,1.16),PANE if abs(x)>1 else m.hexmat('206583',.53,.37),'blue glazing')
                box(st,(x,8.466,z),(.037,.042,1.18),m.STEEL,'mullion')
                box(st,(x,8.466,z+.19),(.752,.042,.046),m.STEEL,'transom')
                box(st,(x,8.41,z-.666),(.92,.32,.075),m.CERAMIC,'sill')
        for x,z in ((-1.5,.09),(1.5,1.76),(-.5,-1.6)):
            box(st,(x,8.27,z-.53),(.79,.23,.19),COPPER,'window planter',.043)
            for i in range(6):
                ob=bc.sphere(st,(x+(i-2.5)*.11,8.255,z-.39+.02*math.cos(i)),.089,
                             m.hexmat('418464' if i%2 else '72AD78',.05,.58),'foliage')
                ob.scale=(.71,.89,1.25+(i%3)*.18)
                ob.rotation_euler.y=(i%3-1)*.6
        self.root=bpy.data.objects.new('fixed upright pencil',None)
        st.scene.collection.objects.link(self.root)
        def part(ob):
            ob.parent=self.root
        def cyl(z0,z1,r,mat):
            part(bc.rod(st,(0,0,z0),(0,0,z1),r,mat,'drawing pencil'))
        cyl(-1.12,-.962,.114,m.hexmat('BD5246',.03,.69))
        cyl(-.962,-.75,.122,m.STEEL)
        for z in [-.937,-.896,-.827,-.785]:cyl(z,z+.016,.127,EDGE)
        cyl(-.75,.74,.116,m.hexmat('F2A214',.10,.36))
        cyl(.74,.775,.116,COPPER)
        part(cone(st,.775,1.077,.116,.035,WOOD,'sharpened cedar'))
        part(cone(st,1.077,1.185,.035,.002,INK,'graphite'))
        for x in (-.066,.066):
            rod=bc.rod(st,(x,-.094,-.74),(x,-.094,.74),.0045,WHITE,'lacquer pinstripe')
            part(rod)

    @classmethod
    def view(cls,key,u):
        if key=='pencil':return -cls.EYE,cls.FRONT
        if key=='swap':
            return cls.EYE*(2*smooth(u,.04,.25)-1-2*smooth(u,.53,.665)+2*smooth(u,.78,.94)),cls.FRONT
        return cls.EYE*(1-2*smooth(u,.31,.47)+2*smooth(u,.57,.76)),cls.FRONT+(cls.BACK-cls.FRONT)*smooth(u,.0,.29)

    def frame(self,st,key,u):
        x,d=self.view(key,u)
        intro=1.-smooth(u,0,.36) if key=='pencil' else 0.
        camera(st,np.array([x+.54*intro,0.,.14*intro]),basis(0,0,.045*intro),self.FOCAL,955.)
        self.root.location=(0,d,-.192)
        # Subtle lacquer rotation while the pencil is being carried away only.
        self.root.rotation_euler.z=.62*smooth(u,0,.29) if key=='reach' else 0.

class Detector:
    pitch=.34
    def __init__(self,st):
        self.housing=[]
        # A real ceramic package, raised die, bond leads, mounting screws and pixel wells.
        box(st,(0,.0,-.265),(5.3,4.75,.42),SLATE,'camera back',.18)
        box(st,(0,0,-.05),(5.02,4.47,.16),EDGE,'socket',.12)
        box(st,(0,0,.055),(4.64,4.15,.13),m.CERAMIC,'ceramic carrier',.078)
        box(st,(0,0,.13),(3.95,3.46,.14),GILT,'bond rail',.048)
        box(st,(0,0,.203),(3.84,3.17,.052),INK,'sensor die',.025)
        for i,col in enumerate((PANE,m.hexmat('1E4264',.35,.38))):
            row(st,[(x*self.pitch,y*self.pitch,.238) for x in range(-5,6) for y in range(-4,5) if (x+y)%2==i],
                (.324,.324,.024),col,'pixel well',.009)
        for sign in (-1,1):
            row(st,[(sign*2.115,y*.203,.159) for y in range(-8,9)],(.31,.077,.067),GILT,'bond leads')
            row(st,[(x*.214,sign*1.868,.159) for x in range(-8,9)],(.085,.26,.067),GILT,'bond leads')
            for x in [-1,1]:
                p=np.array([x*2.16,sign*1.9,.128])
                bc.rod(st,p,p+.065*Z,.118,EDGE,'retainer')
                box(st,p+.067*Z,(.139,.035,.009),INK,'driver slot')
        self.points=[bc.sphere(st,O,.118,WHITE,'exposure core') for j in range(2)]
        self.halos=[o.radiance(st,'charge spread',(.96,.43,.04),2.56,False) for j in range(2)]
        self.marks=row(st,[(self.pitch*x,-.354,.267) for x in np.arange(-1.5,2.,1.)],
                       (.286,.063,.025),CYAN,'one pixel interval')
        self.scatter=[]
        initial=bc.sphere(st,O,.024,m.hexmat('61CFE6',.04,.4,.36),'measurement')
        self.scatter=[initial]+[link(st,initial,O,'measurement') for _ in range(2*len(SCATTER)-1)]
        self.gauge=[]

    def frame(self,st,key,u):
        noisy=key in ('noise','limit')
        if noisy:
            b=basis(.13-.14*u if key=='noise' else -.01-.06*u,1.24,.04)
            amplitude=P if key=='noise' else SIGMA
            separation=2*amplitude*12.
        else:
            b=basis(.42-.38*smooth(u) if key=='sensor' else .04,
                    .89+.535*smooth(u) if key=='sensor' else 1.425,-.07 if key=='sensor' else 0.)
            separation=PIXELS*self.pitch
        width=6.55+.98*(1-smooth(u,.05,.70)) if key=='sensor' else 6.61
        camera(st,10.8*b[:,2],b,1080*10.8/width,958)
        for i,point in enumerate(self.points):
            visible=i==0 or key!='sensor' and (key!='pixels' or u>.09)
            p=np.array([(.5-i)*separation,0.,.307])
            point.location=p
            point.scale=(.44,.44,.39) if noisy else (1.,1.,.45)
            pose(self.halos[i],p,np.eye(3),.062 if noisy else .117)
            set_visible([point,self.halos[i]],visible)
        for i,mark in enumerate(self.marks):
            mark.hide_render=key!='pixels' or u<.235+.064*(3-i)
        for i,ob in enumerate(self.scatter):
            group,j=divmod(i,len(SCATTER))
            ob.hide_render=not noisy or j>len(SCATTER)*phase(u,.02,.57)
            if not ob.hide_render:
                dx,dy=SCATTER[j]*12.
                ob.location=(dx+(.5-group)*separation,dy,.415+.011*(j%4))


class Flux:
    """Local solid angle on two concentric spheres, same angular limits and subdivisions."""
    RADII=(2.94,5.88)
    @classmethod
    def radius(cls,key,u):
        near,far=cls.RADII
        return far if key=='calibrate' else near+(far-near)*smooth(u,.26,.51)

    def __init__(self,st):
        import bpy
        self.light=[]
        self.cells=[]
        self.frames=[]
        self.source=-Z*2.95
        self.targets=[]
        self.radii=self.RADII
        # Split each shell into four equal-area pieces, viewed at a deliberate rake.
        def normal(x,y): return unit(np.array([x,y,1.]))
        self.rays=[bar(st,.009,WARM,'boundary of light bundle') for _ in range(4)]
        for r in self.radii[:1]:
            parts=[]
            for ix in [-1,1]:
                for iy in [-1,1]:
                    vs=[]
                    quads=[]
                    for j,y in enumerate(np.linspace(.003,.315,25)):
                        for i,x in enumerate(np.linspace(.003,.315,25)):
                            vs.append(tuple(self.source+r*normal(ix*x,iy*y)))
                            if i and j:
                                a=j*25+i
                                quads.append((a-26,a-25,a,a-1))
                    data=bpy.data.meshes.new('spherical receiving patch')
                    data.from_pydata(vs,[],quads if ix==iy else [q[::-1] for q in quads])
                    data.update()
                    for f in data.polygons:f.use_smooth=True
                    ob=bpy.data.objects.new('spherical receiving patch',data)
                    st.scene.collection.objects.link(ob)
                    mat=m.hexmat('2984AB' if ix==iy else '286895',.36,.42,.18)
                    parts.append(bc.finish(st,ob,mat,'receiving tile'))
            corners=[]
            for i in (-1,1):
                for j in (-1,1):corners.append(self.source+r*normal(i*.315,j*.315))
                for along in (0,1):
                    arc=[self.source+r*normal(*( (i*.315,q) if along else (q,i*.315))) for q in np.linspace(-.315,.315,48)]
                    parts.append(bc.wire(st,arc,.016,m.GOLD,'edge of patch'))
            for along in (0,1):
                arc=[self.source+r*normal(*((0.,q) if along else (q,0.))) for q in np.linspace(-.315,.315,64)]
                parts.append(bc.wire(st,arc,.008,m.STEEL,'equal area subdivision'))
            self.targets.append(corners)
            self.frames.append(parts)
        for x in np.linspace(-.234,.234,4):
            for y in np.linspace(-.234,.234,4):
                self.cells.append((bc.sphere(st,O,.048,WHITE,'sampled light'),normal(x,y)))

    def frame(self,st,key,u,orb):
        b=basis(.24+.24*u if key=='flux' else .48-.37*u,-.37-.20*math.sin(math.pi*u),.02)
        camera(st,14*b[:,2],b,1080*14/6.12,963)
        pose(orb.gold,self.source,np.eye(3),.46)
        pose(orb.glimmer,self.source,b,.46)
        set_visible([orb.gold,orb.glimmer],True)
        distance=self.radius(key,u)
        scale=distance/self.radii[0]
        for ob in self.frames[0]:
            pose(ob,(1-scale)*self.source,np.eye(3),scale)
        for ray,corner in zip(self.rays,self.targets[0]):
            direction=unit(corner-self.source)
            setbar(ray,self.source+.46*direction,self.source+distance*direction)
        for i,(ob,n) in enumerate(self.cells):
            # Equal radial speed, same 16 directions. A measurement surface is
            # moved out between the two emissions, never chased by a photon.
            elapsed=(u if u<.46 else u-.46) if key=='flux' else u%.5
            radius=.56+10.6*elapsed
            ob.location=self.source+radius*n
            ob.hide_render=radius<.69 or radius>distance-.06
            ob.scale=(min(1.,radius/1.28),)*3

class Triangulation:
    R=2.44
    VENUS_R=.305
    VENUS_ORBIT=o.KeplerOrbit(.723*2.54,0.,.723**1.5)
    RADAR_RADIUS=.086

    @classmethod
    def echo(cls,u):
        """One wave packet. Centre touches each surface at one packet radius."""
        start=-2.09+.875+cls.RADAR_RADIUS
        stop=2.09-cls.VENUS_R*2.45-cls.RADAR_RADIUS
        return start+(stop-start)*(1.-abs(2*phase(u,.025,.665)-1.))

    @staticmethod
    def fold(u):
        return math.pi*smooth(u,.395,.825)

    @staticmethod
    def diameter(key,u):
        # Rotate the two observation dates together, keeping them antipodal.
        return -1.07*(1.-smooth(u,.015,.68)) if key=='define' else 0.

    def __init__(self,st,orb):
        self.twin=link(st,orb.earth,O,'Earth · six months later')
        self.lines=o.ParallaxSightlines(st,.016,(CYAN,WARM))
        self.axes=[bar(st,.017,EDGE,'known baseline') for i in range(2)]
        self.axis=bar(st,.015,m.WHITE,'stellar distance')
        self.short=[bar(st,.019,col,'parallel copy') for col in [CYAN,WARM]]
        self.arc=[]
        self.top=[]
        for sign,col in [(-1,CYAN),(1,WARM)]:
            for group,ysign in [(self.arc,1),(self.top,-1)]:
                self_pts=[(math.sin(q),0.,ysign*math.cos(q)) for q in np.linspace(0,sign*math.atan(self.R/6.25),56)]
                stroke = col if ysign<0 else (WARM if sign<0 else CYAN)
                group.append(bc.wire(st,self_pts,.012,stroke,'half-angle'))
        self.emphasis=bar(st,.026,WHITE,'highlighted measured side')
        self.corner=bc.wire(st,[(0,0,.79),(.79,0,.79),(.79,0,0)],.016,m.WHITE,'right angle')
        self.proof=[bar(st,.031,CYAN,'folded sightline'),bar(st,.031,CYAN,'folded half baseline')]
        self.proof.append(bc.wire(st,[(math.sin(q),0.,-math.cos(q)) for q in
                    np.linspace(0,-math.atan(self.R/6.25),64)],.022,CYAN,'folded half angle'))
        # Each arc leaves space for one illustrated Earth at either end.
        self.orbit_halves=[bc.wire(st,o.TRACK.swept_path(.03,.47,192),.012,
                           m.hexmat('4C839D',.4,.52,.15),'two-epoch orbit') for i in range(2)]
        period=self.VENUS_ORBIT.period
        self.venus_track=bc.wire(st,self.VENUS_ORBIT.swept_path(.031*period,.969*period,360),
                                 .009,EDGE,'Venus orbit')
        self.venus=o.globe(st,'Venus',self.VENUS_R,'venus',resolution=(384,192))
        self.radar=bc.sphere(st,O,self.RADAR_RADIUS,m.hexmat('45E4FF',.08,.33,2.5),'radar echo')
        self.all=[self.twin,*self.lines.lines,*self.axes,self.axis,*self.short,*self.arc,*self.top,
                  self.corner,self.emphasis,self.venus_track,self.venus,self.radar,*self.proof,*self.orbit_halves]

    @staticmethod
    def height(key,u):
        if key=='longer':return 3.42 if u<.46 else 6.7
        if key=='inverse':return 3.075 if u<.47 else 6.15
        return 6.25

    def frame(self,st,key,u,orb):
        set_visible(self.all,False)
        set_visible([orb.earth],True)
        if key in ('baseline','scale'):
            # Inclined high-angle heliocentric shot. Constant orbital speed at each radius.
            b=basis(.125+.21*u,1.02,.21)
            orb.set_camera(st,b[:,2]*17,b,17*1080/7.3,959,0,.55)
            t=(.5*u if key=='baseline' else .42*u)
            e=2.54*o.AnnualParallax.observer(t)
            pose(orb.earth,e,rx(.4)@rz(-2.67),.469)
            pose(orb.sun,O,rz(.55*u),.70)
            pose(orb.sunlight,O,b,.70)
            pose(orb.track,O,rz(math.pi+math.tau*t),2.54/o.R)
            set_visible([orb.sun,orb.sunlight,orb.track],True)
            if key=='scale':
                # Venus is kept well away from projected conjunction for this short arc.
                venus=self.VENUS_ORBIT.position(t+.09)
                pose(self.venus,venus)
                pose(self.venus_track,O,rz(math.atan2(venus[1],venus[0])))
                set_visible([self.venus_track,self.venus],True)
                setbar(self.axes[0],unit(e)*.70,e-.469*unit(e))
                self.axes[0].hide_render=False
            return
        if key=='ruler':
            b=basis(.17+.12*u,.192,.22)
            orb.set_camera(st,b[:,2]*14,b,14*1080/5.33,965,0,.72)
            e=-Z*2.09
            v=2.09*Z
            pose(orb.earth,e,rx(.3)@rz(-2.63),.875)
            pose(self.venus,v,rx(.18)@rz(-.95),2.45)
            self.venus.hide_render=False
            self.radar.hide_render=not .025<u<.665
            self.radar.location=self.echo(u)*Z
            return
        orientation=rz(self.diameter(key,u))
        right=orientation@(self.R*X)
        left=-right
        h=self.height(key,u)
        star=Z*h
        angle=key in ('angle','half','define','tangent','inverse','result')
        solo=key in ('tangent','inverse','result')
        az,el,roll={
            'pair':(.26*(1-u),-.72+.27*u,.03*(1-u)),
            'triangle':(-.32*math.sin(math.pi*u),-.45*(1-u),0.),
            'angle':(0.,0.,0.),'half':(0.,-.39*math.sin(math.pi*phase(u,.28,.9))**2,0.),
            'define':(0.,-.62*(1.-smooth(u,.34,.85)),0.),
            'longer':(.18,-.12,0.),'tangent':(.0,.0,.0),
            'inverse':(0.,0.,0.),'result':(.11*(1-u),-.12*(1-u),0.)
        }[key]
        b=basis(az,el,roll)
        target=3.08*Z+(.98*X if solo else O)
        width=6.53 if solo else 7.41
        orb.set_camera(st,target+22*b[:,2],b,22*1080/width,938,0,.48)
        transit=key=='pair' and u<.31
        for body,location in ((orb.earth,left),(self.twin,right)):
            if transit and body==orb.earth:
                location=rz(math.pi*u/.31)@left
            pose(body,location,rx(.37)@rz(-2.69),.395)
        orb.earth.hide_render=solo
        self.twin.hide_render=transit
        for body,r in ((orb.sun,.55),(orb.sunlight,.55),(orb.gold,.344),(orb.glimmer,.344)):
            solar=body in (orb.sun,orb.sunlight)
            body.hide_render=False
            if body in (orb.sun,orb.gold):orient=rz(.53*u if solar else -.31*u)
            else:orient=b
            pose(body,O if solar else star,orient,r)
        if transit:
            pose(orb.track,O,rz(math.pi*(1+u/.31)))
            orb.track.hide_render=False
            return
        if key=='pair' or (key=='triangle' and u<.24) or (key=='define' and u<.55):
            for i,ob in enumerate(self.orbit_halves):
                pose(ob,O,orientation@rz(math.pi*i))
                ob.hide_render=False
        for i,(ax,planet) in enumerate(zip(self.axes, (left,right))):
            length=smooth(u,.38,.74) if key=='pair' else 1.
            if length>.002 and not (solo and i==0):
                setbar(ax,.55*unit(planet),(.55+length*(self.R-.395-.55))*unit(planet))
                ax.hide_render=False
        if key=='pair':return
        lines=o.ParallaxSightlines.segments((left,right),star,.395,.344)
        for i,(beam,(start,end)) in enumerate(zip(self.lines.lines,lines)):
            frac=smooth(u,.03+.26*i,.42+.26*i) if key=='triangle' else 1.
            if key in ('longer','inverse'):
                frac=smooth(u,0,.34) if u<.46 else smooth(u,.47,.86)
            if frac>.002 and not (solo and i==0):
                setbar(beam,start,start+frac*(end-start))
                beam.hide_render=False
        if key=='angle':
            f=smooth(u,.04,.40)
            for i,planet in enumerate((left,right)):
                direction=unit(star-planet)
                anchor=(1.-f)*planet-Y*.21+Z*.84
                self.short[i].hide_render=u<.025
                setbar(self.short[i],anchor,anchor+direction*2.25)
                pose(self.arc[i],-Y*.21+Z*.84,np.eye(3),1.38)
                self.arc[i].hide_render=u<.38
        if angle and key!='inverse':
            for i,arc in enumerate(self.top):
                arc.hide_render=(solo and i==0) or (key=='angle' and u<.54)
                pose(arc,star,orientation,1.28)
        if key in ('half','define','tangent','result','inverse'):
            factor=smooth(u,.015,.39) if key=='half' else 1.
            if factor>.001:
                self.axis.hide_render=False
                setbar(self.axis,star-.344*Z,star-(.344+(h-.344-.55)*factor)*Z)
            self.corner.hide_render=factor<.995
            pose(self.corner,O,orientation)
        if key=='half' and u>.385:
            # A duplicate of just the left construction pivots about the
            # star-Sun axis; neither observation point is being moved.
            turn=rz(self.fold(u))
            set_visible(self.proof,True)
            setbar(self.proof[0],turn@lines[0][0],turn@lines[0][1])
            setbar(self.proof[1],turn@(-.55*X),turn@(-(self.R-.395)*X))
            pose(self.proof[2],star,turn,1.28)
        if key in ('tangent','define','result'):
            if key=='tangent':
                legs=[(.07,.27,.55*X,(self.R-.395)*X),(.29,.50,.55*Z,star-.344*Z),
                      (.62,.76,.55*X,(self.R-.395)*X),(.79,.95,.55*Z,star-.344*Z)]
            elif key=='define':
                legs=[(.03,.23,orientation@(.55*X),orientation@((self.R-.395)*X)),(.55,.77,lines[0][0],lines[0][1]),
                      (.78,.93,lines[1][0],lines[1][1])]
            else:
                legs=[(.02,.28,lines[1][0],lines[1][1]),(.39,.65,.55*Z,star-.344*Z),
                      (.72,.93,star-.344*Z,.55*Z)]
            for x,y,p,q in legs:
                if x<u<y:
                    fraction=smooth(u,x,y)
                    # A bright travelling reflection follows the side being discussed.
                    length=min(.31,np.linalg.norm(q-p)*.12)
                    start=p+(q-p-length*unit(q-p))*fraction
                    setbar(self.emphasis,start,start+length*unit(q-p))
                    self.emphasis.hide_render=False

class Candle:
    """Two resolved light sources on the same intrinsic pulse cycle."""
    def __init__(self,st,orb):
        self.twin=link(st,orb.gold,O,'second Cepheid')
        self.halo=link(st,orb.glimmer,O,'second luminous rim')
        self.stems=[bar(st,.013,EDGE,'distance to receiver') for _ in range(2)]
        self.probes=[box(st,O,(.54,.50,.116),GILT,'equal aperture',.046) for _ in range(2)]
        self.plates=[box(st,O,(.46,.43,.047),mat,'mean irradiance',.014)
                     for mat in [m.Material((.72,.38,.065),.12,.35,1.3),m.Material((.18,.095,.01625),.12,.35,1.3)]]
        self.all=[self.twin,self.halo,*self.stems,*self.probes,*self.plates]

        # Vary every luminous surface material while keeping the granulation.
        self.materials=[]
        for col in ('D47518','E98915','FB9A1C','FFAD27','FFBA39','FFCD55','FFDB7D','FFF6BC'):
            self.materials.append([st.material(m.hexmat(col,0,.67,.04+j*.17)) for j in range(18)])
        # Unique mesh data isolate variable emission from the constant near star in other shots.
        self.primary=link(st,orb.gold,O,'Cepheid with changing flux')
        self.primary.data=orb.gold.data.copy()
        self.twin.data=self.primary.data
        self.all.append(self.primary)

    def frame(self,st,key,u,orb):
        b=basis(.19-.29*u,.28,-.08)
        orb.set_camera(st,16*b[:,2],b,16*1080/6.33,968,0,.8)
        two=key!='pulse'
        phase_=math.sin(math.tau*u*3.-.65)
        phase_=phase_+.18*math.sin(math.tau*u*6.-.5)
        level=max(0,min(17,round(8+8*phase_)))
        for i,choices in enumerate(self.materials):
            self.primary.data.materials[i]=choices[level]
        set_visible(self.all,False)
        for i,(globe,halo) in enumerate(((self.primary,orb.glimmer),(self.twin,self.halo))):
            if i and not two:continue
            centre=(np.array([-1.24 if not i else 1.24,0.,-.16 if not i else 2.04]) if two else O)
            if key=='cepheids':centre=((-1 if not i else 1)*np.array([1.2,0.,1.18]))
            radius=(.625 if two else 1.48)*(1-.077*phase_)
            set_visible([globe,halo],True)
            pose(globe,centre,rz(.42*u),radius)
            pose(halo,centre,b,radius*(.958+.005*level))
            if key=='far':
                a=centre-Z*(2.2*(i+1))
                pose(self.probes[i],a-Z*.058)
                pose(self.plates[i],a+Z*.0235)
                setbar(self.stems[i],a+.047*Z,centre-Z*radius)
                set_visible([self.stems[i],self.probes[i],self.plates[i]],True)

class Observations:
    def __init__(self,st,orb):
        self.record=[bc.sphere(st,O,1.,m.hexmat('F9CE89',.07,.52,1.26),'epoch') for _ in range(13)]
        self.photons=[bc.sphere(st,O,.049,WHITE,'light packet') for _ in range(7)]
        self.all=self.record+self.photons

    @staticmethod
    def sky_state(key,u):
        import astrometry as a
        # Return epoch and offset in pixels in the fixed polar sky frame, up positive.
        t=phase(u,0,.92)
        if key=='tilt':
            t=3*phase(u,.0,.97)
            beta=90. if t<1 else (28. if t<2 else 0.)
            return t,a.project_sky(t,beta)*1750.
        if key=='motion':
            return 0.,np.array([-205+410*smooth(u,.04,.89),0.])
        t=phase(u,0,.94)*3.
        if key=='anniversary':t=min(2.,phase(u,.04,.82)*2.)
        if key=='fit':
            t=3*phase(u,.40,.96)
            return t,a.project_sky(t)*1450.-[145.,0.]
        return t,a.project_sky(t,drift=a.MU)*1450.-[145.,0.]

    def frame(self,st,key,u,orb):
        import astrometry as a
        set_visible(self.all,False)
        if key in ('arcsec','parsec'):
            # Rear three-quarter view of a telescope, then light travelling to Earth.
            b=basis(.12+.22*u,-.38 if key=='arcsec' else -.19,-.22 if key=='arcsec' else .127)
            orb.set_camera(st,15.*b[:,2],b,15*1080/6.28,951,0,.85)
            star=Z*2.54
            origin=-Z*2.15
            if key=='arcsec':
                orb.scope.show(True)
                orb.scope.root.scale=(1.20,)*3
                orb.scope.pose(origin,Z,(1.,.22,0.))
                star=star+X*.33
            else:
                pose(orb.earth,origin,rx(.29)@rz(-2.71),.746)
                orb.earth.hide_render=False
                for i,p in enumerate(self.photons):
                    f=1.32*u-i*.026
                    p.hide_render=not 0<f<1
                    p.location=star-.60*Z-(star-origin-1.39*Z)*f
            set_visible([orb.gold,orb.glimmer],True)
            pose(orb.gold,star,rz(.6*u),.53)
            pose(orb.glimmer,star,b,.53)
            return
        t,xy=self.sky_state(key,u)
        b=basis(0.,0.)
        eye=-17*Y
        cy=668. if key!='motion' else 709.
        orb.set_camera(st,eye,b,o.F,cy,0.,1.)
        def point(xy,rad):
            return eye+17*Y+17/o.F*(xy[0]*X+xy[1]*Z),17/o.F*rad
        if key=='motion':
            orb.scope.show(True)
            orb.scope.root.scale=(1.16,)*3
            orb.scope.pose(np.array([0.,0.,-4.16]),unit([.06,.31,1.]))
            p,r=point(xy,63.)
            set_visible([orb.gold,orb.glimmer],True)
            pose(orb.gold,p,rz(.68*u),r)
            pose(orb.glimmer,p,b,r)
            return
        if key=='anniversary':
            for i in range(3):
                p,r=point(a.project_sky(i,drift=a.MU)*1450.-[145.,0.],10.)
                pose(self.record[i],p,b,r)
                self.record[i].hide_render=t<i
        if key in ('fit','both','tilt'):
            for j,ob in enumerate(self.record):
                if key=='fit':
                    q=a.MEASURED[j]-a.DRIFT*a.EPOCHS[j]*smooth(u,.0,.40)
                    q=q*[1.,-1.]*1450.-[145.,0.]
                    ob.hide_render=False
                elif key=='tilt':
                    beta=90. if t<1 else (28. if t<2 else 0.)
                    q=a.project_sky(j/12,beta)*1750.
                    ob.hide_render=j/12>t%1. and t<3.
                else:
                    q=a.project_sky(j/4,drift=a.MU)*1450.-[145.,0.]
                    ob.hide_render=j/4>t
                p,r=point(q,8.1 if key!='tilt' else 5.8)
                pose(ob,p,b,r)
        p,r=point(xy,17.)
        for ob in (orb.cores[0],orb.psfs[0]):
            ob.hide_render=key=='fit' and u<.4
            pose(ob,p,b,r)
        local=rx(.48)
        origin=-o.RIG_DOWN*Z
        earth=o.R*o.AnnualParallax.observer(t)
        set_visible([orb.earth,orb.sun,orb.sunlight,orb.track],True)
        pose(orb.earth,origin+local@earth,local@rx(o.SPIN)@rz(-2.48),o.EARTH)
        pose(orb.track,origin,local@rz(math.pi+t*math.tau))
        pose(orb.sun,origin,rz(t*.42),o.SUN)
        pose(orb.sunlight,origin,b,o.SUN)
