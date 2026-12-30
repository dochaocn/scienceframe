"""ScienceFrame command-line entry point."""
import argparse,json,os,sys,shutil
from pathlib import Path
from . import production as prod
from .project import read_project,read_timeline,fingerprint
from .domains import DOMAINS

def main(argv=None):
    p=argparse.ArgumentParser(prog="scienceframe",description="真实三维科普制作框架 (SF)")
    sp=p.add_subparsers(dest="action",required=True)
    doctor=sp.add_parser("doctor",help="检查FFmpeg/字体/Blender")
    doctor.add_argument("--backend",default="auto");doctor.add_argument("--engine",choices=("hybrid","blender","moderngl"),default="hybrid")
    sp.add_parser("domains",help="列出已支持的学科、技能与示例")
    new=sp.add_parser("new",help="复制空白课题模板");new.add_argument("directory");new.add_argument("--title",default="待填写题目");new.add_argument("--domain",choices=tuple(DOMAINS),default="physics")
    pre=sp.add_parser("prepare",help="统一配音、整数帧时间轴、ASS/SRT");pre.add_argument("directory")
    g=pre.add_mutually_exclusive_group(required=True);g.add_argument("--tts",action="store_true");g.add_argument("--voice-dir");g.add_argument("--silent",action="store_true")
    for name,helptext in [("validate","物理和空间间隙的课题专项检查"),("preview","原生三维带字幕预览关键帧"),("cover","生成真实3D 3:4封面"),("verify","完整解码及关键帧检查")]:
        q=sp.add_parser(name,help=helptext);q.add_argument("directory")
    b=sp.add_parser("build",help="正式分段渲染、配乐字幕和验收");b.add_argument("directory");b.add_argument("--no-bgm",action="store_true");b.add_argument("--preview-reviewed",action="store_true",help="确认已人工检查此版本预览")
    ret=sp.add_parser("retitle",help="改片头和封面的题目（保留配音）");ret.add_argument("directory");ret.add_argument("--title",required=True)
    seg=sp.add_parser("_segment",help=argparse.SUPPRESS);seg.add_argument("directory");seg.add_argument("start",type=int);seg.add_argument("end",type=int);seg.add_argument("output")
    a=p.parse_args(argv)
    if a.action=="doctor":
        import numpy,PIL
        for exe in ("ffmpeg","ffprobe"):
            if not shutil.which(exe):raise SystemExit(f"Missing {exe}")
        filters=prod.run(["ffmpeg","-hide_banner","-filters"],capture_output=True,text=True).stdout
        if not all(s in filters for s in ("gradfun","ass")):raise SystemExit("FFmpeg missing gradfun or libass")
        if a.engine=="blender":
            from .blender_backend import doctor
            print(json.dumps({"python":sys.version.split()[0],"engine":"blender","blender":doctor(),"font":prod.choose_font(),"ffmpeg":shutil.which("ffmpeg")},ensure_ascii=False,indent=2));return
        blender_info=None
        if a.engine=="hybrid":
            from .blender_backend import doctor
            blender_info=doctor()
        import moderngl
        from .renderer import Studio
        s=Studio(320,480,4,a.backend)
        print(json.dumps({"python":sys.version.split()[0],"engine":a.engine,"blender_modeler":blender_info,"numpy":numpy.__version__,"pillow":PIL.__version__,"moderngl":moderngl.__version__,"GL":s.ctx.info["GL_RENDERER"],"GL_version":s.ctx.info["GL_VERSION"],"msaa":s.samples,"font":prod.choose_font(),"ffmpeg":shutil.which("ffmpeg")},ensure_ascii=False,indent=2));return
    if a.action=="domains":
        print(json.dumps(DOMAINS,ensure_ascii=False,indent=2));return
    if a.action=="new":
        root=Path(a.directory)
        if root.exists():raise SystemExit("目标目录已存在，不会覆盖")
        shutil.copytree(Path(__file__).resolve().parent.parent/"examples/template",root)
        d=json.loads((root/"project.json").read_text());d["id"]=root.name;d["title"]=a.title;d["domain"]=a.domain
        d["bgm"]=os.path.relpath((Path(__file__).resolve().parent.parent/"assets/music/periodic.mp3").resolve(), root.resolve())
        (root/"project.json").write_text(json.dumps(d,ensure_ascii=False,indent=2));print(root);return
    root,cfg=read_project(a.directory)
    if a.action=="prepare":
        prod.prepare(root,cfg,"tts" if a.tts else "files" if a.voice_dir else "silent",a.voice_dir);return
    t=read_timeline(root,cfg)
    if a.action=="retitle":
        raw=json.loads((root/"project.json").read_text());raw["title"]=a.title
        t["rows"][0]["title"]=a.title
        (root/"project.json").write_text(json.dumps(raw,ensure_ascii=False,indent=2))
        (root/"timeline.json").write_text(json.dumps(t,ensure_ascii=False,indent=2))
        _,cfg=read_project(root);prod.make_captions(root,cfg,t);print("更新题目；请重新预览，再build。");return
    if a.action=="validate":print(json.dumps(prod.validate(root,cfg,t),ensure_ascii=False,indent=2))
    elif a.action=="preview":
        prod.validate(root,cfg,t);prod.make_captions(root,cfg,t);prod.preview(root,cfg,t)
        (root/".work"/"preview.json").write_text(json.dumps({"revision":fingerprint(root,cfg,t)}))
    elif a.action=="cover":print(prod.cover(root,cfg,t))
    elif a.action=="verify":prod.verify(root,cfg,t)
    elif a.action=="build":
        pm=root/".work"/"preview.json"
        if not a.preview_reviewed or not pm.exists() or json.loads(pm.read_text())["revision"]!=fingerprint(root,cfg,t):
            raise SystemExit("先运行 preview，人工查看该版本预览，再执行 build --preview-reviewed。")
        print(prod.build(root,cfg,t,a.no_bgm))
    elif a.action=="_segment":prod.render_segment(root,cfg,t,a.start,a.end,Path(a.output))
