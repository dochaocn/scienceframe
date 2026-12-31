"""Blender-only bridge: evaluated bpy geometry -> content-addressed meshes and frame state.

No Blender image rendering occurs here. Geometry stays in object space; matrices,
loop normals, material slots, and evaluated camera projection cross the boundary.
The shared SF ModernGL shader intentionally supports opaque constant PBR inputs.
"""
import hashlib
import json
import sys
from pathlib import Path

sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import bpy
import numpy as np
from scienceframe.blender_worker import BlenderStudio
from scienceframe.project import find_frame, load_scene

GEOMETRY_TYPES={"MESH","CURVE","SURFACE","FONT","META"}

def array_from(collection,prop,n,dtype='f4'):
    a=np.empty(len(collection)*n,dtype=dtype)
    collection.foreach_get(prop,a)
    return a.reshape(-1,n) if n>1 else a

def material_data(mat):
    if mat is None:
        return {"color":[.8,.8,.8],"metallic":0.,"roughness":.5,"emission":0.}
    if mat.node_tree is None or (bpy.app.version<(5,0,0) and not mat.use_nodes):
        color=list(mat.diffuse_color)
        if color[3]<.9999:raise ValueError(f"{mat.name}: translucent material requires native Blender render")
        return {"color":color[:3],"metallic":float(mat.metallic),"roughness":float(mat.roughness),"emission":0.}
    nodes=mat.node_tree.nodes
    outputs=[n for n in nodes if n.type=="OUTPUT_MATERIAL" and n.is_active_output]
    links=outputs[0].inputs["Surface"].links if len(outputs)==1 else []
    if len(links)!=1 or links[0].from_node.type!="BSDF_PRINCIPLED":
        raise ValueError(f"{mat.name}: use a constant Principled BSDF or native Blender render")
    out=outputs[0]
    if out.inputs["Volume"].is_linked or out.inputs["Displacement"].is_linked:
        raise ValueError(f"{mat.name}: volume/displacement requires native Blender render")
    bs=links[0].from_node
    if any(i.is_linked for i in bs.inputs):
        raise ValueError(f"{mat.name}: linked material inputs/textures require native Blender render")
    def val(n):return bs.inputs[n].default_value
    for n in ("Transmission Weight","Subsurface Weight","Coat Weight","Sheen Weight","Anisotropic IOR Level"):
        if n in bs.inputs and abs(float(val(n)))>1e-6:
            raise ValueError(f"{mat.name}: {n} requires native Blender render")
    color=list(val("Base Color"))[:3];emission=float(val("Emission Strength"))
    if float(val("Alpha"))<.9999 or (emission>1e-6 and not np.allclose(list(val("Emission Color"))[:3],color,atol=1e-5)):
        raise ValueError(f"{mat.name}: transparency or independent emission color requires native Blender render")
    return {"color":color,"metallic":float(val("Metallic")),"roughness":float(val("Roughness")),"emission":emission}

def mesh_parts(mesh,folder,geometry_cache):
    """Triangulate evaluated mesh, split by material slot, preserve corner normals."""
    mesh.calc_loop_triangles()
    if not len(mesh.loop_triangles):return []
    positions=array_from(mesh.vertices,"co",3)
    verts_of_loop=array_from(mesh.loops,"vertex_index",1,'i4')
    normals=array_from(mesh.corner_normals,"vector",3)
    loops=array_from(mesh.loop_triangles,"loops",3,'i4')
    material_ids=array_from(mesh.loop_triangles,"material_index",1,'i4')
    # Exact content fingerprint, not a pointer reused across frames.
    # Rigid animation keeps the same geometry; vertex deformation gets a new key.
    signature=hashlib.sha256()
    for a in (positions,verts_of_loop,normals,loops,material_ids):
        signature.update(np.asarray(a.shape,dtype='<u8').tobytes())
        signature.update(memoryview(np.ascontiguousarray(a)).cast("B"))
    raw_key=signature.hexdigest()
    if raw_key in geometry_cache:return geometry_cache[raw_key]
    xyz=positions[verts_of_loop[loops]]
    keep=np.linalg.norm(np.cross(xyz[:,1]-xyz[:,0],xyz[:,2]-xyz[:,0]),axis=1)>1e-12
    loops=loops[keep];material_ids=material_ids[keep]
    parts=[]
    for slot in np.unique(material_ids):
        triangles=loops[material_ids==slot]
        used,reindex=np.unique(triangles.reshape(-1),return_inverse=True)
        n=normals[used];lengths=np.linalg.norm(n,axis=1,keepdims=True)
        if not np.isfinite(n).all() or np.any(lengths<1e-8):
            raise ValueError(f"{mesh.name}: invalid corner normals on rendered triangles")
        vertices=np.ascontiguousarray(np.c_[positions[verts_of_loop[used]],n/lengths,np.zeros(len(used),'f4')],dtype='<f4')
        indices=np.ascontiguousarray(reindex,dtype='<u4')
        hash_=hashlib.sha256()
        hash_.update(np.asarray([len(vertices),len(indices)],dtype='<u8').tobytes())
        hash_.update(vertices.tobytes());hash_.update(indices.tobytes())
        key=hash_.hexdigest();path=folder/(key+".npz")
        if not path.exists():np.savez(path,vertices=vertices,indices=indices)
        parts.append((int(slot),key))
    geometry_cache[raw_key]=parts
    return parts

def render_visible_collections(collection):
    if collection.hide_render:return set()
    result={o.as_pointer() for o in collection.objects}
    for child in collection.children:result.update(render_visible_collections(child))
    return result

def mirror_render_geometry(studio):
    """The background dependency graph uses viewport evaluation. Match native
    render visibility and common render-specific subdivision/curve settings."""
    for ob in studio.scene.objects:
        for mod in ob.modifiers:
            if mod.show_viewport!=mod.show_render:mod.show_viewport=mod.show_render
            if mod.type in ("SUBSURF","MULTIRES") and mod.levels!=mod.render_levels:
                mod.levels=mod.render_levels
        if ob.type in ("CURVE","SURFACE","FONT") and getattr(ob.data,"render_resolution_u",0):
            if ob.data.resolution_u!=ob.data.render_resolution_u:
                ob.data.resolution_u=ob.data.render_resolution_u
    bpy.context.view_layer.update()

def snapshot(studio,folder,frame,geometry_cache):
    depsgraph=bpy.context.evaluated_depsgraph_get()
    visible=render_visible_collections(studio.scene.collection)
    cam=studio.scene.camera.evaluated_get(depsgraph)
    # Pano cameras cannot be represented by the rasterizer's projection matrix.
    if cam.data.type not in ("ORTHO","PERSP"):
        raise ValueError("Hybrid supports orthographic/perspective cameras; use native Blender for panoramic cameras")
    scene=studio.scene
    proj=cam.calc_matrix_camera(depsgraph,x=studio.width,y=studio.height,scale_x=scene.render.pixel_aspect_x,scale_y=scene.render.pixel_aspect_y)
    vp=proj @ cam.matrix_world.normalized().inverted()
    camera={"view_projection":[list(r) for r in vp],"eye":list(cam.matrix_world.translation)}
    objects=[];cache={};materials={}
    for inst in depsgraph.object_instances:
        ob=inst.object
        original=ob.original
        if inst.is_instance:
            parent=inst.parent.original if inst.parent else None
            if parent and (parent.hide_render or parent.as_pointer() not in visible):continue
        elif original.as_pointer() not in visible:continue
        if original.hide_render:continue
        if ob.type in ("CAMERA","LIGHT","EMPTY","ARMATURE","LATTICE","SPEAKER","LIGHT_PROBE"):continue
        if ob.type not in GEOMETRY_TYPES:
            raise ValueError(f"{ob.name}: {ob.type} requires native Blender render")
        if not inst.show_self:continue
        mat_world=[list(row) for row in inst.matrix_world]
        # Evaluated mesh data can be shared by many transformed objects within a frame.
        # Do not cache by pointer across frames: modifiers/shape keys may change geometry.
        if ob.type=="MESH":
            data=ob.data;key=data.as_pointer()
            if key not in cache:
                # Explicit opt-in for a rigid mesh authored once in blender_setup.
                # The original Blender ID is unique through this export batch.
                # Never use a temporary dependency-graph pointer across frames.
                src=original.data
                if (src.get("sf_immutable_geometry",False) and not original.modifiers
                    and src.shape_keys is None and src.animation_data is None
                    and hasattr(src,"session_uid")):
                    rigid=("rigid",src.session_uid)
                    if rigid not in geometry_cache:
                        geometry_cache[rigid]=mesh_parts(data,folder,geometry_cache)
                    cache[key]=geometry_cache[rigid]
                else:
                    cache[key]=mesh_parts(data,folder,geometry_cache)
            parts=cache[key]
        else:
            data=ob.to_mesh()
            try:parts=mesh_parts(data,folder,geometry_cache) if data else []
            finally:ob.to_mesh_clear()
        slots=ob.material_slots
        for slot,mesh_id in parts:
            material=slots[slot].material if slot<len(slots) else None
            mid=material.as_pointer() if material else None
            if mid not in materials:materials[mid]=material_data(material)
            objects.append({"name":original.name,"mesh":mesh_id,"matrix":mat_world,"material":materials[mid]})
    if not objects:raise ValueError(f"frame {frame}: no visible supported Blender geometry")
    return {"frame":frame,"camera":camera,"objects":objects}

def main():
    req=json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text())
    root=Path(req["root"]);out=Path(req["out"]);folder=out/"meshes";folder.mkdir(parents=True,exist_ok=True)
    cfg,t=req["cfg"],req["timeline"]
    episode=load_scene(root)
    studio=BlenderStudio(req["width"],req["height"],cfg,model_only=True)
    episode.blender_setup(studio)
    frames=[];geometry_cache={}
    for frame in req["frames"]:
        cue,k,n=find_frame(t,frame)
        studio.scene.frame_set(frame+1)
        studio.prepare_frame(episode,cue,k,n)
        mirror_render_geometry(studio)
        frames.append(snapshot(studio,folder,frame,geometry_cache))
    (out/"manifest.json").write_text(json.dumps({"schema":1,"blender_version":bpy.app.version_string,"width":studio.width,"height":studio.height,"frames":frames},ensure_ascii=False,separators=(",",":")))
    print(f"SF Blender model export: {len(frames)} frames, {len(list(folder.glob('*.npz')))} unique mesh parts",flush=True)

if __name__=="__main__":main()
