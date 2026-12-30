"""Episode manifest & integer-frame timeline. No assumption that captions = voice durations."""
import json,math,hashlib,importlib.util,sys
from pathlib import Path
from .domains import DOMAINS

DEFAULTS={"domain":"physics","width":1080,"height":1920,"fps":24,"msaa":4,"crf":18,"tts_voice":"zh-CN-YunjianNeural","tts_rate":"+5%","bgm_volume":.7,"voice_gain_db":1,"pause":.30,"tail_pause":.70,"title_seconds":2.2,"segment_frames":240,"backend":"auto","engine":"hybrid","blender_samples":64,"blender_device":"CPU","blender_render_engine":"CYCLES"}
def read_project(directory):
    p=Path(directory).resolve();d=json.loads((p/"project.json").read_text())
    for k in ("title","id","cues"):
        if k not in d:raise ValueError(f"project missing {k}")
    if not d["title"].strip():raise ValueError("title required")
    cfg={**DEFAULTS,**d}
    if cfg["domain"] not in DOMAINS:raise ValueError("unsupported subject domain")
    if not cfg["cues"]:raise ValueError("no cues")
    ids=set()
    for c in cfg["cues"]:
        if not c.get("id") or c["id"] in ids or not c.get("narration"):raise ValueError("each cue requires distinct id & narration")
        ids.add(c["id"])
    for k in ("width","height","fps","msaa","crf","segment_frames"):
        if not isinstance(cfg[k],int):raise ValueError(f"{k} must be integer")
    if cfg["width"]%2 or cfg["height"]%2 or min(cfg["width"],cfg["height"],cfg["fps"],cfg["segment_frames"])<=0:raise ValueError("invalid video specification")
    if cfg["engine"] not in ("hybrid","blender"):raise ValueError("unsupported renderer")
    if cfg["blender_render_engine"] not in ("CYCLES","BLENDER_EEVEE_NEXT","BLENDER_EEVEE"):raise ValueError("unsupported Blender renderer")
    if not isinstance(cfg["blender_samples"],int) or cfg["blender_samples"]<1:raise ValueError("invalid Blender sample count")
    if cfg["bgm_volume"]<0:raise ValueError("invalid bgm volume")
    return p,cfg

def load_scene(p):
    name="_scienceframe_episode_"+hashlib.sha256(str(p).encode()).hexdigest()[:12]
    spec=importlib.util.spec_from_file_location(name,p/"scene.py")
    module=importlib.util.module_from_spec(spec);sys.modules[name]=module
    spec.loader.exec_module(module) # executes the local user-authored episode module, not arbitrary network code
    episode=module.Episode()
    for method in ("blender_setup","blender_frame","validate"):
        if not callable(getattr(episode,method,None)):
            raise ValueError(f"Episode must implement {method}; SF always models in Blender")
    return episode

def read_timeline(p,cfg):
    t=json.loads((p/"timeline.json").read_text())
    if t["fps"]!=cfg["fps"] or len(t["rows"])!=len(cfg["cues"])+1:raise ValueError("timeline stale: prepare again")
    for cue,row in zip(cfg["cues"],t["rows"][1:]):
        if cue["id"]!=row["id"] or cue["narration"]!=row["narration"]:raise ValueError("script changed: prepare again")
    if t["rows"][0]["title"]!=cfg["title"]:raise ValueError("title changed: prepare again or update via retitle")
    pos=0
    for row in t["rows"]:
        if row["start_frame"]!=pos or row["end_frame"]<=pos:raise ValueError("non-contiguous timeline")
        pos=row["end_frame"]
    if pos!=t["frames"]:raise ValueError("frame count mismatch")
    return t

def find_frame(t,k):
    if not 0<=k<t["frames"]:raise ValueError("frame out of range")
    for r in t["rows"]:
        if r["start_frame"]<=k<r["end_frame"]:return r,k-r["start_frame"],r["end_frame"]-r["start_frame"]
    raise ValueError("incomplete timeline")

def fingerprint(p,cfg,t):
    h=hashlib.sha256()
    h.update(json.dumps(cfg,sort_keys=True,ensure_ascii=False).encode())
    h.update(json.dumps(t,sort_keys=True,ensure_ascii=False).encode())
    for f in sorted([p/"scene.py",*Path(__file__).resolve().parent.rglob("*.py")]):
        h.update(f.read_bytes())
    # Each episode may declare extra local scene assets. Changes invalidate cached frames.
    for name in cfg.get("scene_assets",[]):
        f=(p/name).resolve()
        h.update(f.read_bytes())
    return h.hexdigest()[:16]
