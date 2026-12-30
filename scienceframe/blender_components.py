"""Native Blender bpy component builders. Import safely in ordinary Python; call only inside Blender.
Use in Episode.blender_setup; animate returned objects in Episode.blender_frame.
"""
from . import materials as m

def finish(studio,obj,material,name):
    obj.name=name
    if obj.data is not None and hasattr(obj.data,"materials"):obj.data.materials.append(studio.material(material))
    return studio.native(obj)

def sphere(studio,pos,radius=.18,material=m.ELECTRON,name="electron"):
    import bpy
    bpy.ops.mesh.primitive_uv_sphere_add(segments=64,ring_count=40,radius=radius,location=pos)
    ob=bpy.context.object
    for f in ob.data.polygons:f.use_smooth=True
    return finish(studio,ob,material,name)

def rounded_box(studio,pos,dims,bevel=.08,material=m.STEEL,name="box"):
    import bpy
    bpy.ops.mesh.primitive_cube_add(size=1,location=pos);ob=bpy.context.object
    ob.scale=dims;bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    mod=ob.modifiers.new("Precision bevel",'BEVEL');mod.width=bevel;mod.segments=8
    for f in ob.data.polygons:f.use_smooth=True
    norm=ob.modifiers.new("Weighted normals",'WEIGHTED_NORMAL');norm.keep_sharp=True
    return finish(studio,ob,material,name)

def rod(studio,a,b,radius=.045,material=m.COPPER,name="rod"):
    import bpy
    from mathutils import Vector
    va,vb=Vector(a),Vector(b);d=vb-va
    if d.length<=1e-9:raise ValueError("zero-length rod")
    bpy.ops.mesh.primitive_cylinder_add(vertices=128,radius=radius,depth=d.length,location=(va+vb)/2)
    ob=bpy.context.object;ob.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    for f in ob.data.polygons:f.use_smooth=len(f.vertices)==4
    return finish(studio,ob,material,name)

def wire(studio,points,radius=.045,material=m.COPPER,name="wire",closed=False):
    import bpy
    pts=list(points)
    if len(pts)<2:raise ValueError("wire needs at least two points")
    data=bpy.data.curves.new(name,'CURVE');data.dimensions='3D';data.resolution_u=24
    data.bevel_depth=radius;data.bevel_resolution=8;data.use_fill_caps=True
    sp=data.splines.new('POLY');sp.points.add(len(pts)-1);sp.use_cyclic_u=closed
    for p,co in zip(sp.points,pts):p.co=(*co,1.)
    ob=bpy.data.objects.new(name,data);studio.scene.collection.objects.link(ob)
    return finish(studio,ob,material,name)

def magnet(studio,center=(0,0,0),length=2.,width=.65,height=.65):
    x,y,z=center
    left=rounded_box(studio,(x-length/4,y,z),(length/2,width,height),.04,m.BLUE,"magnet S")
    right=rounded_box(studio,(x+length/4,y,z),(length/2,width,height),.04,m.RED,"magnet N")
    return left,right
