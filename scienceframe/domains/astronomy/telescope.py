"""Educational near-Earth telescope. Local +Z optical axis, X solar-wing hinges.
The optical coating is opaque in SF hybrid. It does not ray-trace the optical train.
"""
import math
import numpy as np

from scienceframe import blender_components as bc, materials as m
from scienceframe.domains.models import set_visible

ALLOY = m.hexmat('96ADBF',.88,.34)
MIDNIGHT = m.hexmat('162737',.64,.46)
BLACK = m.hexmat('07121F',.21,.62)
IVORY = m.hexmat('E0E7EA',.26,.37)
FOIL = m.hexmat('E49B32',.81,.42)
GOLD = m.hexmat('FFC570',.85,.32)
CELL = m.hexmat('113562',.43,.37)
GRID = m.hexmat('7099AF',.77,.39)
GLASS = m.hexmat('07347C',.78,.34,.11)


def _sleeve(studio, name, z0, z1, inner, outer, finish, bevel):
    """Revolve an annular profile with four circular fillets and continuous normals."""
    import bpy
    b = min(bevel,(z1-z0)*.49,(outer-inner)*.49)
    if b <= 0 or inner <= 0:
        raise ValueError('hollow sleeve needs positive radii, wall, height and fillet')
    count = 128
    angles = 2*np.pi*np.arange(count)/count
    c, s = np.cos(angles),np.sin(angles)
    verts = []
    normals = []
    for n,(r,z) in enumerate(((outer-b,z1-b),(inner+b,z1-b),(inner+b,z0+b),(outer-b,z0+b))):
        for angle in np.linspace(n*math.pi/2,(n+1)*math.pi/2,9):
            dr, dz = math.cos(angle),math.sin(angle)
            verts.extend(np.column_stack(((r+b*dr)*c,(r+b*dr)*s,np.full(count,z+b*dz))))
            normals.extend(np.column_stack((dr*c,dr*s,np.full(count,dz))))
    ix = np.arange(len(verts))
    jx = ix+1-count*((ix+1)%count==0)
    faces = np.column_stack((ix,jx,(jx+count)%len(ix),(ix+count)%len(ix)))
    data = bpy.data.meshes.new(name)
    data.from_pydata(np.asarray(verts).tolist(),[],faces.tolist())
    data.update()
    data.polygons.foreach_set('use_smooth',np.ones(len(faces),bool))
    data.normals_split_custom_set_from_vertices(np.asarray(normals).tolist())
    ob = bpy.data.objects.new(name,data)
    studio.scene.collection.objects.link(ob)
    return bc.finish(studio,ob,finish,name)


class SpaceTelescope:
    """One rigid telescope. Length is from aft cap to lip, in scene units.

    Local centre at z=0. Bounds ±1.0 along axis, ±1.49 along panels and
    ±.42 in depth, scaled by length/2. Optical axis is fixed independently
    of translation. The mounts join at the trunnions; this is not a flight model.
    """
    HALF_EXTENT = np.array([1.49,.42,1.])
    def __init__(self, studio, length=2.):
        if not math.isfinite(length) or length <= 0:
            raise ValueError("positive finite length required")
        import bpy
        self.length = length
        self.root = bpy.data.objects.new("telescope optical frame",None)
        studio.scene.collection.objects.link(self.root)
        self.root.scale = (length/2,)*3
        self.parts = []
        def attach(ob):
            ob.parent = self.root
            self.parts.append(ob)
            return ob
        def cuff(lo,hi,ri,ro,mat,name,bevel=.008):
            return attach(_sleeve(studio,name,lo,hi,ri,ro,mat,bevel))
        def rod(a,b,r,mat,name):
            return attach(bc.rod(studio,a,b,r,mat,name))
        def block(p,d,b,mat,name):
            return attach(bc.rounded_box(studio,p,d,b,mat,name))

        rod((0,0,-1),(0,0,-.94),.239,MIDNIGHT,"detector backplate")
        cuff(-.98,-.90,.225,.314,ALLOY,"aft flange")
        rod((0,0,-.94),(0,0,-.26),.353,FOIL,"gold thermal blanket")
        cuff(-.915,-.885,.353,.366,GOLD,"blanket hem")
        cuff(-.66,-.54,.353,.383,MIDNIGHT,"load-bearing hinge belt")
        cuff(-.59,-.565,.383,.388,ALLOY,"belt highlight",.002)
        cuff(-.34,-.26,.353,.382,ALLOY,"titanium interface")
        rod((0,0,-.26),(0,0,.51),.296,IVORY,"optical bench")
        cuff(-.26,-.195,.296,.351,MIDNIGHT,"barrel shoulder")
        cuff(-.19,-.15,.296,.324,GOLD,"barrel seal")
        cuff(.085,.129,.296,.304,ALLOY,"bonding strap",.003)
        cuff(.365,.412,.296,.318,MIDNIGHT,"front clamp")
        cuff(.412,.44,.296,.313,GOLD,"front seal")
        cuff(.44,.96,.296,.331,IVORY,"stray-light shield")
        cuff(.948,1.,.278,.346,ALLOY,"aperture rim")
        cuff(.51,.948,.279,.296,BLACK,"flocked inner wall")
        for z in (.56,.648,.736,.824,.912):
            cuff(z,z+.012,.262,.279,MIDNIGHT,"internal knife-edge baffle",.003)
        # A gently convex optical surface, with its equator seated at the barrel end.
        glass = attach(bc.sphere(studio,(0,0,.51),.278,GLASS,"blue coated objective"))
        glass.scale.z=.41
        cuff(.52,.542,.276,.279,GOLD,"lens retaining ring",.001)
        for k in range(12):
            a = math.tau*k/12
            x,y = math.cos(a),math.sin(a)
            for z0,z1 in [(-.885,-.66),(-.54,-.34)]:
                rod((.353*x,.353*y,z0),(.353*x,.353*y,z1),.006,GOLD,"foil seam")
            rod((.312*x,.312*y,.999),(.312*x,.312*y,1.),.008,MIDNIGHT,"flush rim fastener")
        for sign in (-1,1):
            # Service rails and umbilical running between the gold bus and optical barrel.
            for q in (-1,1):
                a = math.radians(53)*q
                x,y = math.cos(a)*sign,math.sin(a)
                rod((.324*x,.324*y,-.2),(.312*x,.312*y,.39),.012,ALLOY,"axial strut")
                rod((.31*x,.31*y,.39),(.31*x,.31*y,.41),.018,FOIL,"strut ferrule")
            # Array carrier under the dark cell layer; both faces show real spacing.
            rod((sign*.38,0,-.61),(sign*.505,0,-.61),.049,ALLOY,"wing pivot")
            rod((sign*.43,0,-.61),(sign*.474,0,-.61),.068,GOLD,"wing bearing")
            block((sign*.99,0,-.61),(.986,.042,.632),.018,ALLOY,"panel surround")
            for face in [-1,1]:
                block((sign*.99,face*.025,-.61),(.95,.008,.592),.003,CELL,"photovoltaic array")
                for k in range(1,10):
                    x = (.515+.095*k)*sign
                    block((x,face*.030,-.61),(.009 if k==5 else .003,.002,.59),.00085,
                          GOLD if k==5 else GRID,"cell contact")
                for k in range(1,5):
                    block((.99*sign,face*.030,-.906+.1184*k),(.95,.002,.003),.00085,GRID,"cell contact")
            for z in (-.442,-.78):
                block((.498*sign,0,z),(.04,.057,.09),.007,FOIL,"array anchor")
        block((0,-.364,-.433),(.204,.056,.147),.016,MIDNIGHT,"instrument bay")
        block((0,-.397,-.433),(.163,.018,.089),.008,ALLOY,"connector plate")
        for x in (-.046,0,.046):
            rod((x,-.406,-.433),(x,-.418,-.433),.013,GLASS,"telemetry connector")

    def pose(self, centre, direction, wing=(1.,0.,0.)):
        """Set centre and sight direction. Wing sets the projected positive roll reference."""
        from mathutils import Matrix
        u = np.asarray(direction,float)
        c = np.asarray(centre,float)
        w = np.asarray(wing,float)
        if any(x.shape != (3,) or not np.isfinite(x).all() for x in (u,c,w)):
            raise ValueError('finite 3D pose required')
        y = np.cross(u,w)
        if np.linalg.norm(y) <= 1e-10:
            raise ValueError('axis and wing must be independent')
        u = u/np.linalg.norm(u)
        y /= np.linalg.norm(y)
        self.root.location = c
        self.root.rotation_mode = 'QUATERNION'
        self.root.rotation_quaternion = Matrix(np.column_stack((np.cross(y,u),y,u)).tolist()).to_quaternion()

    def show(self, visible):
        set_visible(self.parts,visible)
