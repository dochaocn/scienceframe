"""Default SF pipeline: Blender models and evaluates, stock ModernGL draws."""
import json
import subprocess
import tempfile
from collections import OrderedDict
from pathlib import Path

import numpy as np
from PIL import Image
from .blender_backend import executable
from .geometry import Mesh
from .materials import Material
from .renderer import Object3D,Studio

def export_jobs(root,cfg,t,frames,directory,width=None,height=None):
    """Create model data (not images) for a batch of arbitrary frame numbers."""
    directory=Path(directory).resolve();directory.mkdir(parents=True,exist_ok=True)
    request=directory/"request.json"
    request.write_text(json.dumps({"root":str(Path(root).resolve()),"cfg":cfg,"timeline":t,"width":width or cfg["width"],"height":height or cfg["height"],"frames":[int(k) for k in frames],"out":str(directory)},ensure_ascii=False))
    worker=Path(__file__).with_name("blender_export.py")
    subprocess.run([executable(),"-b","--factory-startup","--python-exit-code","1","--python",str(worker),"--",str(request)],check=True)
    manifest=directory/"manifest.json"
    if not manifest.is_file():raise RuntimeError("Blender did not export model frames")
    return manifest

class BridgeRenderer:
    def __init__(self,manifest,cfg):
        self.path=Path(manifest)
        self.data=json.loads(self.path.read_text())
        if self.data["schema"]!=1:raise ValueError("Unsupported model bridge schema")
        self.st=Studio(self.data["width"],self.data["height"],cfg["msaa"],cfg["backend"])
        self.cache=OrderedDict()
        self.last_state=None;self.last_pixels=None
    def _mesh(self,key):
        if key in self.cache:
            self.cache.move_to_end(key)
            return self.cache[key]
        with np.load(self.path.parent/"meshes"/(key+".npz"),allow_pickle=False) as data:
            m=Mesh(data["vertices"],data["indices"])
        self.cache[key]=m
        if len(self.cache)>256:self.cache.popitem(last=False)
        return m
    def draw(self,frame):
        state=(frame["camera"],frame["objects"])
        if state==self.last_state:return self.last_pixels
        st=self.st;st.clear(st.fbo)
        cam=frame["camera"]
        st.camera_matrix(cam["view_projection"],cam["eye"])
        for ob in frame["objects"]:
            ma=ob["material"]
            st.draw(Object3D(self._mesh(ob["mesh"]),np.asarray(ob["matrix"],dtype='f4'),Material(tuple(ma["color"]),ma["metallic"],ma["roughness"],ma["emission"]),name=ob["name"]))
        st.ctx.copy_framebuffer(st.resolve,st.fbo)
        self.last_pixels=st.resolve.read(components=3,alignment=1)
        self.last_state=state
        return self.last_pixels

def iter_frames(root,cfg,t,frames,width=None,height=None):
    """Yield bottom-up RGB frames for FFmpeg and the shared GL Studio. Batch cache is temporary."""
    frames=list(frames)
    with tempfile.TemporaryDirectory(prefix="sf-model-bridge-") as td:
        manifest=export_jobs(root,cfg,t,frames,td,width,height)
        renderer=BridgeRenderer(manifest,cfg)
        if [f["frame"] for f in renderer.data["frames"]]!=frames:raise RuntimeError("Blender export frame mismatch")
        for state in renderer.data["frames"]:yield renderer.draw(state)

def render_jobs(root,cfg,t,jobs,width=None,height=None):
    jobs=list(jobs);w,h=width or cfg["width"],height or cfg["height"]
    for (_,dst),rgb in zip(jobs,iter_frames(root,cfg,t,[k for k,_ in jobs],w,h)):
        Image.frombytes("RGB",(w,h),rgb).transpose(Image.Transpose.FLIP_TOP_BOTTOM).save(dst)
