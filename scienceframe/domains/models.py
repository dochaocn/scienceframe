"""Common helpers for native Blender models across science domains."""
import math

def set_wire_points(obj,points):
    pts=list(points)
    spline=obj.data.splines[0]
    if spline.type!="POLY" or len(spline.points)!=len(pts):
        raise ValueError("wire point count/type changed; create a new curve")
    for p,xyz in zip(spline.points,pts):p.co=(*xyz,1.)
    obj.data.update_tag()

def set_rod_between(obj,a,b,original_length):
    from mathutils import Vector
    a,b=Vector(a),Vector(b);d=b-a
    if d.length<1e-9 or original_length<=0:raise ValueError("zero-length rod")
    obj.location=(a+b)/2
    obj.rotation_euler=d.to_track_quat('Z','Y').to_euler()
    obj.scale.z=d.length/original_length

def set_visible(objects,visible):
    for obj in objects:obj.hide_render=not visible
