"""Export native, editable Blender objects at an arbitrary zero-based SF frame.

This is a static inspection copy. The full animation is driven by scene.py,
not by an embedded text block, third-party extension or external mesh file.
"""
import sys
from pathlib import Path
import bpy
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]))
from scienceframe.blender_worker import BlenderStudio
from scienceframe.project import read_project, read_timeline, load_scene, find_frame

def main():
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    frame=int(args[0]) if args else 1214
    dest=ROOT/'output'/f'SF-{frame:04d}.blend'
    dest.parent.mkdir(exist_ok=True)
    _,cfg=read_project(ROOT)
    timeline=read_timeline(ROOT,cfg)
    cue,local,n=find_frame(timeline,frame)
    scene=load_scene(ROOT)
    studio=BlenderStudio(cfg['width'],cfg['height'],cfg,model_only=True)
    scene.blender_setup(studio)
    studio.scene.frame_set(frame+1)
    studio.prepare_frame(scene,cue,local,n)
    for obj in list(studio.scene.objects):
        if obj.hide_render and obj.type=='MESH':
            bpy.data.objects.remove(obj,do_unlink=True)
    studio.scene.name=f"SF {frame} · "+cue['heading']
    studio.scene['source_frame']=frame
    studio.scene['source_cue']=cue['id']
    studio.scene.frame_start=1
    studio.scene.frame_end=timeline['frames']
    bpy.ops.object.select_all(action='DESELECT')
    for area in bpy.context.screen.areas:
        if area.type!='VIEW_3D':continue
        view=area.spaces.active
        view.region_3d.view_perspective='CAMERA'
        view.region_3d.view_camera_zoom=10
        view.overlay.show_overlays=False
        view.shading.type='SOLID'
        view.shading.color_type='MATERIAL'
        view.shading.background_type='VIEWPORT'
        view.shading.background_color=(.007,.013,.024)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,check_existing=False)
    bpy.ops.wm.open_mainfile(filepath=str(dest))
    saved=bpy.context.scene
    assert saved['source_frame']==frame and saved.camera.type=='CAMERA'
    assert any(ob.type=='MESH' and len(ob.data.polygons)>100 for ob in saved.objects)
    print('Verified editable Blender snapshot',cue['id'],len(saved.objects))

if __name__=='__main__':
    main()
