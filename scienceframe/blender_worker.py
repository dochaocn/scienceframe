"""Executed inside Blender's Python interpreter. Genuine bpy mesh + Cycles rendering.
Uses common parametric descriptors, and supports arbitrary native bpy geometry via studio.native().
"""
import sys,json,os,math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent.parent))
import bpy
import numpy as np
from mathutils import Vector, Matrix
from scienceframe.project import load_scene,find_frame
from scienceframe.renderer import Camera

class BlenderStudio:
    def __init__(self,width,height,cfg,model_only=False):
        self.width,self.height=width,height
        bpy.ops.object.select_all(action='SELECT');bpy.ops.object.delete(use_global=False)
        self.scene=bpy.context.scene
        s=self.scene
        if not model_only:
            requested=cfg['blender_render_engine']
            if requested in ("BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):
                for engine in (requested,"BLENDER_EEVEE","BLENDER_EEVEE_NEXT"):
                    try:s.render.engine=engine;break
                    except (ValueError,TypeError):continue
                else:raise RuntimeError("Blender Eevee renderer unavailable")
                settings=getattr(s,"eevee",None)
                if hasattr(settings,"taa_render_samples"):settings.taa_render_samples=cfg["blender_samples"]
                if hasattr(settings,"use_shadows"):settings.use_shadows=False
            else:
                s.render.engine="CYCLES"
                import _cycles
                s.cycles.samples=cfg["blender_samples"];s.cycles.use_denoising=bool(_cycles.with_openimagedenoise)
                if not s.cycles.use_denoising:print("SF: Blender build has no OIDN; use more samples for formal work.",flush=True)
                device=cfg["blender_device"]
                if device!="CPU":
                    prefs=bpy.context.preferences.addons["cycles"].preferences
                    prefs.compute_device_type=device; prefs.refresh_devices()
                    matches=[d for d in prefs.devices if d.type==device]
                    if not matches:raise RuntimeError(f"No {device} device available")
                    for d in prefs.devices:d.use=d in matches
                    s.cycles.device="GPU"
                else:s.cycles.device="CPU"
                s.cycles.adaptive_threshold=.035;s.cycles.max_bounces=5
        s.render.resolution_x=width;s.render.resolution_y=height;s.render.resolution_percentage=100
        s.render.image_settings.file_format='PNG';s.render.image_settings.color_mode='RGB';s.render.film_transparent=False
        s.render.fps=cfg["fps"]
        s.view_settings.view_transform='AgX'
        s.world=bpy.data.worlds.new("SF neutral studio")
        if s.world.node_tree is None:s.world.use_nodes=True
        nt=s.world.node_tree; bg=nt.nodes.get("Background");bg.inputs[0].default_value=(.28,.35,.48,1);bg.inputs[1].default_value=.28
        path=nt.nodes.new("ShaderNodeLightPath");camera_bg=nt.nodes.new("ShaderNodeBackground");camera_bg.inputs[0].default_value=(.021,.037,.071,1);camera_bg.inputs[1].default_value=.45
        mix=nt.nodes.new("ShaderNodeMixShader");nt.links.new(path.outputs["Is Camera Ray"],mix.inputs[0]);nt.links.new(bg.outputs[0],mix.inputs[1]);nt.links.new(camera_bg.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],nt.nodes.get("World Output").inputs[0])
        cd=bpy.data.cameras.new("SF Camera");self.cam=bpy.data.objects.new("SF Camera",cd);s.collection.objects.link(self.cam);s.camera=self.cam
        for name,power,size,pos,col in [("Key",1450,5.5,(-4,-5,8),(1,.94,.88)),("Fill",950,5,(4,-3,6),(.87,.94,1)),("Rim",1650,4.8,(2,5,7),(.74,.85,1)),("Soft side",550,4,(-6,2,4),(.91,.95,1))]:
            ld=bpy.data.lights.new(name,'AREA');ld.energy=power;ld.shape='DISK';ld.size=size;ld.color=col
            if hasattr(ld,'use_shadow'):ld.use_shadow=False
            lo=bpy.data.objects.new(name,ld);s.collection.objects.link(lo);lo.location=pos;lo.rotation_euler=(Vector((0,0,.5))-lo.location).to_track_quat('-Z','Y').to_euler()
        self.mesh_cache={};self.mat_cache={};self.objects=[];self.cursor=0
    def camera(self,camera):
        x,y,w,h=camera.viewport
        if min(x,y)<0 or x+w>1.000001 or y+h>1.000001 or min(w,h)<=0:raise ValueError("invalid camera viewport")
        self.cam.location=camera.eye;self.cam.rotation_euler=(Vector(camera.target)-self.cam.location).to_track_quat('-Z','Y').to_euler()
        c=self.cam.data;c.type='ORTHO';full_width=camera.width/w
        # Blender orthographic scale measures width for landscape and height for portrait.
        c.sensor_fit='VERTICAL' if self.height>self.width else 'HORIZONTAL'
        c.ortho_scale=full_width*max(1,self.height/self.width)
        scale=max(self.width,self.height)
        c.shift_x=(.5-(x+w/2))*self.width/scale;c.shift_y=((y+h/2)-.5)*self.height/scale
        c.clip_start=.05;c.clip_end=200
    def _material(self,m):
        if m in self.mat_cache:return self.mat_cache[m]
        mat=bpy.data.materials.new("SF material")
        if mat.node_tree is None:mat.use_nodes=True
        bs=mat.node_tree.nodes.get("Principled BSDF");bs.inputs["Base Color"].default_value=(*m.color,1)
        bs.inputs["Metallic"].default_value=m.metallic;bs.inputs["Roughness"].default_value=m.roughness
        bs.inputs["Emission Color"].default_value=(*m.color,1);bs.inputs["Emission Strength"].default_value=m.emission
        mat.diffuse_color=(*m.color,1)
        self.mat_cache[m]=mat;return mat
    def _mesh(self,desc):
        # Progressive path reveal converts only visible faces, preserving 3D path geometry.
        m=desc.mesh; factor=min(1.,max(0.,desc.factor));key=(m,factor)
        if key in self.mesh_cache:return self.mesh_cache[key]
        verts=m.vertices;faces=m.indices.reshape(-1,3)
        if factor<1:faces=faces[np.max(verts[faces,6],axis=1)<=factor+1e-6]
        # Correct mesh face winding to agree with authored analytic vertex normals.
        a,b,c=verts[faces[:,0],:3],verts[faces[:,1],:3],verts[faces[:,2],:3]
        normals=verts[faces,3:6].mean(axis=1);flip=(np.cross(b-a,c-a)*normals).sum(axis=1)<0
        faces=faces.copy();faces[flip]=faces[flip][:,[0,2,1]]
        mesh=bpy.data.meshes.new("SF parametric mesh");mesh.from_pydata(verts[:,:3].tolist(),[],faces.tolist());mesh.update()
        for poly in mesh.polygons:poly.use_smooth=True
        mesh.normals_split_custom_set_from_vertices(verts[:,3:6].tolist())
        if factor==1:self.mesh_cache[key]=mesh
        return mesh
    def draw(self,desc):
        mesh=self._mesh(desc)
        if self.cursor==len(self.objects):
            ob=bpy.data.objects.new(desc.name or "SF object",mesh);self.scene.collection.objects.link(ob);self.objects.append(ob)
        else:
            ob=self.objects[self.cursor];old=ob.data;ob.data=mesh
            if old!=mesh and old.users==0 and old not in self.mesh_cache.values():bpy.data.meshes.remove(old)
        self.cursor+=1;ob.name=desc.name or "SF object";ob.hide_render=False
        ob.matrix_world=Matrix(desc.matrix.tolist());ob.visible_shadow=False
        if not mesh.materials:mesh.materials.append(self._material(desc.material))
        ob.material_slots[0].link="OBJECT";ob.material_slots[0].material=self._material(desc.material)
        return ob
    def draw_all(self,objects):
        for ob in objects:self.draw(ob)
    def material(self,material):
        return self._material(material)
    def native(self,ob):
        """Register a native bpy object; scene author controls its animation, no cast shadows."""
        if hasattr(ob,"visible_shadow"):ob.visible_shadow=False
        return ob
    def prepare_frame(self,episode,cue,local,n):
        self.cursor=0
        if hasattr(episode,"blender_frame"):
            episode.blender_frame(self,cue,local/max(1,n-1),local,n)
        else:
            episode.static(self,cue);episode.dynamic(self,cue,local/max(1,n-1),local,n)
        for ob in self.objects[self.cursor:]:ob.hide_render=True
        bpy.context.view_layer.update()
    def render(self,episode,cue,local,n,output):
        self.prepare_frame(episode,cue,local,n)
        self.scene.render.filepath=str(output);bpy.ops.render.render(write_still=True)

def main():
    req=json.loads(Path(sys.argv[sys.argv.index("--")+1]).read_text());root=Path(req["root"])
    cfg,t=req["cfg"],req["timeline"];scene=load_scene(root)
    studio=BlenderStudio(req["width"],req["height"],cfg)
    if hasattr(scene,"blender_setup"):scene.blender_setup(studio)
    for job in req["jobs"]:
        cue,k,n=find_frame(t,job["frame"]);studio.scene.frame_set(job["frame"]+1)
        studio.render(scene,cue,k,n,job["output"])
if __name__=="__main__":main()
