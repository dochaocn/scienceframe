"""Reusable native Blender ordinary gear demonstration meshes."""
import math
import numpy as np
from scienceframe import blender_components as bc,materials as m
from scienceframe.domains.models import set_visible

def gear_body(studio,gear,thickness=.32,material=m.STEEL):
    import bpy
    if thickness<=0:raise ValueError("positive thickness required")
    p=gear.outline();n=len(p);z=thickness/2
    vertices=[(float(x),float(y),zz) for zz in (-z,z) for x,y in p]
    faces=[tuple(range(n-1,-1,-1)),tuple(range(n,2*n))]
    faces.extend((i,(i+1)%n,n+(i+1)%n,n+i) for i in range(n))
    mesh=bpy.data.meshes.new("involute teaching gear");mesh.from_pydata(vertices,[],faces);mesh.update()
    ob=bpy.data.objects.new("spur gear",mesh);studio.scene.collection.objects.link(ob)
    for face in mesh.polygons:face.use_smooth=len(face.vertices)==4
    bevel=ob.modifiers.new("Soft presentation edge","BEVEL");bevel.width=min(.008,thickness*.05,gear.module*.08);bevel.segments=8
    normal=ob.modifiers.new("Weighted surface normals","WEIGHTED_NORMAL");normal.keep_sharp=True
    return bc.finish(studio,ob,material,"spur gear")

class GearModel:
    def __init__(self,studio,gear,center=(0,0,0),thickness=.32,material=m.STEEL,mark=m.WHITE):
        import bpy
        self.root=bpy.data.objects.new("gear axis",None);studio.scene.collection.objects.link(self.root)
        self.body=gear_body(studio,gear,thickness,material)
        z=thickness/2
        self.hub=bc.rod(studio,(0,0,z-.04),(0,0,z+.14),.18,m.RUBBER,"hub")
        self.marker=bc.rod(studio,(.23,0,z+.045),(gear.pitch_radius*.72,0,z+.045),.026,mark,"angle marker")
        points=[(gear.pitch_radius*math.cos(a),gear.pitch_radius*math.sin(a),z+.043) for a in np.arange(200)*2*math.pi/200]
        self.pitch=bc.wire(studio,points,.022,m.hexmat("258DB0",.1,.42,.12),"pitch circle",closed=True)
        for ob in (self.body,self.hub,self.marker,self.pitch):ob.parent=self.root
        self.root.location=center
    def angle(self,radians):self.root.rotation_euler.z=radians
    def show_pitch(self,visible):set_visible([self.pitch],visible)
