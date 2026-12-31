"""Native Blender bodies, ellipse guides and equal-time sampled swept sectors."""
import numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.domains.models import set_rod_between,set_visible

class OrbitModel:
    def __init__(self,studio,orbit,focus=(0,0,0),star_radius=.26,planet_radius=.12):
        if min(star_radius,planet_radius)<=0 or star_radius+planet_radius>=orbit.periapsis:
            raise ValueError("illustrated bodies must clear at periapsis")
        self.orbit=orbit;self.focus=np.array(focus);self.planet_radius=planet_radius
        self.track=bc.wire(studio,orbit.path(320)+self.focus,.020,m.PATH,"elliptic orbit",closed=True)
        self.star=bc.sphere(studio,self.focus,star_radius,m.hexmat("FFC269",.05,.43,.58),"primary star")
        p=orbit.position(0)+self.focus
        self.planet=bc.sphere(studio,p,planet_radius,m.BLUE,"planet")
        self.radial=bc.rod(studio,self.focus,p,.014,m.WHITE,"radius vector")
        self.initial_length=orbit.periapsis
    def update(self,time):
        p=self.orbit.position(time)+self.focus
        self.planet.location=p
        set_rod_between(self.radial,self.focus,p,self.initial_length)
    def show_motion(self,visible):set_visible([self.radial,self.planet],visible)

def sector_model(studio,orbit,start,end,focus=(0,0,0),material=m.CYAN,n=257):
    """A true planar triangulated swept-area patch, not an arbitrary triangle."""
    import bpy
    if not 0<end-start<orbit.period:raise ValueError("display one open interval shorter than a period")
    o=np.array(focus);arc=orbit.swept_path(start,end,n)+o
    # A small depth offset avoids z-fighting with the orbit guide.
    offset=np.array((0,0,-.037))
    vertices=[tuple(o+offset)]+[tuple(p+offset) for p in arc]
    faces=[(0,i,i+1) for i in range(1,len(vertices)-1)]
    mesh=bpy.data.meshes.new("equal-time swept sector");mesh.from_pydata(vertices,[],faces);mesh.update()
    ob=bpy.data.objects.new("swept area",mesh);studio.scene.collection.objects.link(ob);bc.finish(studio,ob,material,"swept area")
    outline=bc.wire(studio,[o,*arc,o],.012,material,"swept area boundary")
    ends=[bc.sphere(studio,p,.073,m.WHITE,"interval endpoint") for p in (arc[0],arc[-1])]
    return [ob,outline,*ends]


class ParallaxSightlines:
    """Two observer-to-star sight lines clipped to the illustrated body radii.

    All centres/radii use the same display units. Sight lines intentionally
    meet the surfaces, and show the directions to the target centre. Call
    update with two observer centres and one common stellar centre each frame.
    """
    def __init__(self, studio, radius=.015, materials=(m.CYAN, m.GOLD)):
        if not np.isfinite(radius) or radius <= 0 or len(materials) != 2:
            raise ValueError("provide a positive radius and two materials")
        self.lines = [bc.rod(studio, (0, 0, 0), (0, 0, 1), radius, mat, "stellar sightline")
                      for mat in materials]

    @staticmethod
    def segments(observers, target, observer_radius, target_radius):
        obs, star = np.asarray(observers, float), np.asarray(target, float)
        if obs.shape != (2, 3) or star.shape != (3,) or not np.isfinite(obs).all() or not np.isfinite(star).all():
            raise ValueError("two 3D observer positions and one 3D target required")
        radii = np.array([observer_radius, target_radius], float)
        if not np.isfinite(radii).all() or np.any(radii < 0):
            raise ValueError("invalid illustrated radius")
        delta = star - obs
        lengths = np.linalg.norm(delta, axis=1)
        if np.any(lengths <= radii.sum()):
            raise ValueError("illustrated bodies overlap")
        direction = delta / lengths[:, None]
        return np.stack((obs + direction * observer_radius,
                         star - direction * target_radius), axis=1)

    def update(self, observers, target, observer_radius=0., target_radius=0.):
        for ob, (a, b) in zip(self.lines, self.segments(observers, target, observer_radius, target_radius)):
            set_rod_between(ob, a, b, 1.)
