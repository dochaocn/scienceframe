"""Blender backend launch. No GUI or manual modeling is needed."""
import json, os, shutil, subprocess, tempfile
from pathlib import Path

def executable():
    candidates=[os.getenv("SCIENCEFRAME_BLENDER"),shutil.which("blender"),"/Applications/Blender.app/Contents/MacOS/Blender"]
    for x in candidates:
        if x and Path(x).is_file():return str(x)
    raise RuntimeError("Blender 4.3+ required: install Blender or set SCIENCEFRAME_BLENDER")

def render_jobs(root,cfg,t,jobs,width=None,height=None):
    root=Path(root).resolve()
    with tempfile.TemporaryDirectory(prefix="sf-blender-") as td:
        request=Path(td)/"request.json"
        request.write_text(json.dumps({"root":str(root),"cfg":cfg,"timeline":t,"width":width or cfg["width"],"height":height or cfg["height"],"jobs":[{"frame":int(k),"output":str(Path(f).resolve())} for k,f in jobs]},ensure_ascii=False))
        worker=Path(__file__).resolve().with_name("blender_worker.py")
        subprocess.run([executable(),"-b","--factory-startup","--python-exit-code","1","--python",str(worker),"--",str(request)],check=True)
    for _,f in jobs:
        if not Path(f).is_file():raise RuntimeError("Blender did not render "+str(f))

def doctor():
    return subprocess.check_output([executable(),"-b","--factory-startup","--python-expr","import bpy,numpy; print('Blender '+bpy.app.version_string+'; NumPy '+numpy.__version__)"],text=True).strip()
