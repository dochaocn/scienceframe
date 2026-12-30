"""Production pipeline: original narration, frame-based timing, titles, audio mix and FFmpeg QC."""
import asyncio,os,math,json,wave,subprocess,re,sys,shutil,time
from pathlib import Path
import numpy as np
from PIL import Image,ImageDraw,ImageFont
from .project import read_project,read_timeline,find_frame,load_scene,fingerprint
RATE=48000
ROOT=Path(__file__).resolve().parent.parent

def run(args,**kw):
    return subprocess.run([str(v) for v in args],check=True,**kw)
def probe(p):
    return json.loads(run(["ffprobe","-v","error","-show_streams","-show_format","-of","json",p],capture_output=True,text=True).stdout)
def frame_count(p):
    try:return int(next(x for x in probe(p)["streams"] if x["codec_type"]=="video")["nb_frames"])
    except (subprocess.CalledProcessError,StopIteration,FileNotFoundError,ValueError,KeyError):return -1

def wav(p,a):
    with wave.open(str(p),"wb") as w:w.setnchannels(1);w.setsampwidth(2);w.setframerate(RATE);w.writeframes(np.asarray(a,dtype='<i2').tobytes())

def decode_mono(path):
    x=run(["ffmpeg","-v","error","-i",path,"-f","s16le","-ac","1","-ar",RATE,"-"],capture_output=True).stdout
    return np.frombuffer(x,dtype='<i2').copy()

async def tts(c,path,cfg):
    # Edge TTS creates its SSL context at import time. Use an explicitly supplied trusted CA bundle.
    if os.getenv("SCIENCEFRAME_CA_FILE"):
        import certifi;certifi.where=lambda:os.environ["SCIENCEFRAME_CA_FILE"]
    import edge_tts
    for attempt in range(3):
        try:
            await edge_tts.Communicate(c.get("tts_text",c["narration"]),cfg["tts_voice"],rate=cfg["tts_rate"]).save(str(path))
            return
        except Exception:
            path.unlink(missing_ok=True)
            if attempt==2:raise
            await asyncio.sleep(1.5*(attempt+1))

def prepare(p,cfg,mode="tts",voice_dir=None):
    fps=cfg["fps"];p=(Path(p));work=p/".work";work.mkdir(exist_ok=True)
    frames0=max(1,round(cfg["title_seconds"]*fps));parts=[np.zeros(round(frames0*RATE/fps),dtype='<i2')]
    first=cfg["cues"][0]
    title_row={**first,"id":"__title__","title":cfg["title"],"narration":"","start_frame":0,"end_frame":frames0,"speech_end_frame":0}
    rows=[title_row];k=frames0
    for i,c in enumerate(cfg["cues"]):
        if mode=="tts":
            src=work/f"cue-{i:03}.mp3";asyncio.run(tts(c,src,cfg));a=decode_mono(src)
        elif mode=="files":
            src=Path(voice_dir)/(c["id"]+".wav")
            a=decode_mono(src)
        elif mode=="silent":
            if "duration" not in c:raise ValueError("silent mode requires duration per cue")
            a=np.zeros(round(float(c["duration"])*RATE),dtype='<i2')
        else:raise ValueError(mode)
        if len(a)==0:raise ValueError(f"empty voice for {c['id']}")
        spoken=len(a)/RATE;pause=cfg["tail_pause"] if i==len(cfg["cues"])-1 else cfg["pause"]
        n=max(1,math.ceil((spoken+pause)*fps));end=k+n
        exact=round(end*RATE/fps)-round(k*RATE/fps)
        parts.append(np.pad(a,(0,exact-len(a))))
        row={**c,"start_frame":k,"end_frame":end,"speech_end_frame":min(end,k+round(spoken*fps)),"speech_duration":spoken}
        rows.append(row);k=end
    wav(p/"voice.wav",np.concatenate(parts))
    tl={"fps":fps,"frames":k,"duration":k/fps,"audio_mode":mode,"voice":cfg["tts_voice"],"rate":cfg["tts_rate"],"rows":rows}
    (p/"timeline.json").write_text(json.dumps(tl,ensure_ascii=False,indent=2))
    make_captions(p,cfg,tl)
    print(f"Prepared {k} frames, {k/fps:.3f}s, {mode}")

def ass_time(t):
    q=round(t*100);return f"{q//360000}:{q%360000//6000:02}:{q%6000//100:02}.{q%100:02}"
def srt_time(t):
    q=round(t*1000);return f"{q//3600000:02}:{q%3600000//60000:02}:{q%60000//1000:02},{q%1000:03}"
def escape_ass(t):return str(t).replace("\\","＼").replace("{","｛").replace("}","｝").replace("\n",r"\N")
def chunks(txt,max_chars=30):
    # Prefer splitting at punctuation, not across phrases; individual cues still share true TTS boundaries.
    parts=re.findall(r'[^，。！？；、]+[，。！？；、]?|[，。！？；、]',txt)
    out=[];cur=""
    for part in parts:
        if len(cur)+len(part)>max_chars and cur:out.append(cur);cur=""
        while len(part)>max_chars:out.append(part[:max_chars]);part=part[max_chars:]
        cur+=part
    if cur:out.append(cur)
    if len(out)>1 and len(out[-1])<5 and len(out[-2])+len(out[-1])<=max_chars+4:out[-2]+=out.pop()
    return out
def wrap(txt,limit=19):
    if len(txt)<=limit:return escape_ass(txt)
    candidates=[i+1 for i,ch in enumerate(txt) if ch in "，。！？；、" and 3<=i<len(txt)-3]
    i=min(candidates,key=lambda x:abs(x-len(txt)/2)) if candidates else round(len(txt)/2)
    if max(i,len(txt)-i)>limit+2:i=round(len(txt)/2)
    return escape_ass(txt[:i])+r"\N"+escape_ass(txt[i:])

def make_captions(p,cfg,t):
    fps=t["fps"];head="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Title,Noto Sans CJK SC,62,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,1.5,0,8,55,55,100,1
Style: Header,Noto Sans CJK SC,43,&H00E7CE9B,&H000000FF,&H00151C25,&H75030B13,1,0,0,0,100,100,0,0,1,1.3,0,7,58,58,89,1
Style: Detail,Noto Sans CJK SC,36,&H00FFFFFF,&H000000FF,&H00131A22,&H75030B13,0,0,0,0,100,100,0,0,1,1.5,0,7,58,58,170,1
Style: Label,Noto Sans CJK SC,32,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,2,0,5,42,42,42,1
Style: Narration,Noto Sans CJK SC,55,&H00FFFFFF,&H000000FF,&H001C1914,&H75030B13,0,0,0,0,100,100,0,0,1,3,0,2,65,65,175,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    events=[];srt=[]
    def add(a,b,style,text):
        if b>a:events.append(f"Dialogue: 0,{ass_time(a)},{ass_time(b)},{style},,0,0,0,,{text}")
    for i,r in enumerate(t["rows"]):
        a,b=r["start_frame"]/fps,r["end_frame"]/fps
        if i==0:add(a,b,"Title",wrap(cfg["title"],16));continue
        add(a,b,"Header",escape_ass(f"{i:02} / {r.get('heading',r['id'])}"))
        for j,lab in enumerate(r.get("details",[])[:4]):
            add(a,b,"Detail",rf"{{\an7\pos(58,{168+54*j})}}"+escape_ass(lab))
        # World labels must be positioned per shot using actual screen-projection checks.
        for lab in r.get("labels",[]):
            x,y=lab["pos"];add(a,b,"Label",rf"{{\an5\pos({x},{y})}}"+escape_ass(lab["text"]))
        end=r["speech_end_frame"]/fps;parts=chunks(r["narration"]);total=sum(map(len,parts));start=a
        for j,part in enumerate(parts):
            en=a+(end-a)*sum(len(s) for s in parts[:j+1])/total
            add(start,en,"Narration",wrap(part));srt.append((start,en,part));start=en
    (p/"captions.ass").write_text(head+"\n".join(events)+"\n")
    (p/"captions.srt").write_text("\n\n".join(f"{i+1}\n{srt_time(a)} --> {srt_time(b)}\n{v}" for i,(a,b,v) in enumerate(srt))+"\n")

def mix(p,cfg,t,no_bgm=False):
    voice=p/"voice.wav";out=p/".work"/"mix.m4a";out.parent.mkdir(exist_ok=True)
    dur=f"{t['duration']:.8f}"
    configured=cfg.get("bgm","../../assets/music/periodic.mp3")
    bgm=(p/configured).resolve() if configured else None
    if no_bgm or not bgm:
        run(["ffmpeg","-v","error","-y","-i",voice,"-af",f"aresample=48000,volume={cfg['voice_gain_db']}dB,pan=stereo|c0=c0|c1=c0,alimiter=limit=0.95:level=0:latency=1","-c:a","aac","-b:a","160k","-t",dur,out]);return out
    if not bgm.exists():raise FileNotFoundError("Authorized BGM missing; supply your local file or use --no-bgm")
    f=f"[0:a]aresample=48000,volume={cfg['voice_gain_db']}dB,pan=stereo|c0=c0|c1=c0[v];[1:a]aresample=48000,aformat=channel_layouts=stereo,atrim=duration={dur},asetpts=PTS-STARTPTS,volume={cfg['bgm_volume']}[m];[v][m]amix=inputs=2:duration=first:normalize=0,alimiter=limit=0.95:level=0:latency=1[a]"
    run(["ffmpeg","-v","error","-y","-i",voice,"-stream_loop","-1","-i",bgm,"-filter_complex",f,"-map","[a]","-c:a","aac","-b:a","160k","-t",dur,out])
    return out

def choose_font():
    e=os.getenv("SCIENCEFRAME_FONT")
    if e and Path(e).is_file():return e
    if shutil.which("fc-match"):
        f=run(["fc-match","-f","%{file}","Noto Sans CJK SC:style=Bold"],capture_output=True,text=True).stdout
        if f and Path(f).exists() and ("cjk" in f.lower() or "noto" in f.lower()):return f
    for f in ["/System/Library/Fonts/PingFang.ttc","/System/Library/Fonts/STHeiti Medium.ttc","/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc"]:
        if Path(f).exists():return f
    raise RuntimeError("Please install Noto Sans CJK SC or set SCIENCEFRAME_FONT")

def cover(p,cfg,t):
    idx=cfg.get("cover_cue",cfg["cues"][0]["id"])
    row=next(r for r in t["rows"] if r["id"]==idx);n=row["end_frame"]-row["start_frame"];k=round((n-1)*cfg.get("cover_progress",.40))
    if cfg["engine"] in ("hybrid","blender"):
        if cfg["engine"]=="hybrid":
            from .hybrid_backend import render_jobs
        else:
            from .blender_backend import render_jobs
        raw=p/".work"/("cover-"+cfg["engine"]+".png");raw.parent.mkdir(exist_ok=True)
        render_jobs(p,cfg,t,[(row["start_frame"]+k,raw)],1200,1600);im=Image.open(raw).convert("RGB")
    else:
        from .renderer import Studio
        scene=load_scene(p);studio=Studio(1200,1600,cfg["msaa"],cfg["backend"]);im=studio.image(scene,row,k,n)
    d=ImageDraw.Draw(im)
    fontpath=choose_font();size=79
    def fit(sz):
        f=ImageFont.truetype(fontpath,sz);lines=[];b=""
        # Prefer the natural question break at its punctuation if both lines fit.
        candidates=[i+1 for i,ch in enumerate(cfg["title"]) if ch in "，；："]
        for i in candidates:
            a,b0=cfg["title"][:i],cfg["title"][i:]
            if b0 and max(d.textlength(a,font=f),d.textlength(b0,font=f))<=1080:
                return f,[a,b0]
        for ch in cfg["title"]:
            if b and d.textlength(b+ch,font=f)>1080:lines.append(b);b=""
            b+=ch
        if b:lines.append(b)
        return f,lines
    font,lines=fit(size)
    while len(lines)>3 and size>45:size-=3;font,lines=fit(size)
    y=64
    for line in lines:d.text((600,y),line,font=font,anchor="mt",fill="#F4F7FF",stroke_width=2,stroke_fill="#0D1725");y+=size+16
    out=p/"output"/"cover-3x4.png";out.parent.mkdir(exist_ok=True);im.save(out)
    return out

def validate(p,cfg,t):
    scene=load_scene(p);checks=scene.validate(t)
    if not checks or not all(isinstance(c,dict) and 'name' in c and 'pass' in c for c in checks):raise ValueError("scene.validate must return nonempty measured checks")
    result={"checks":checks,"pass":all(x["pass"] for x in checks)}
    out=p/".work"/"scene-checks.json";out.parent.mkdir(exist_ok=True);out.write_text(json.dumps(result,ensure_ascii=False,indent=2))
    if not result["pass"]:raise RuntimeError("Episode-specific checks failed; fix before build")
    return result

def preview(p,cfg,t):
    q=p/".work"/"preview";q.mkdir(parents=True,exist_ok=True);ims=[];jobs=[]
    for i,row in enumerate(t["rows"]):
        n=row["end_frame"]-row["start_frame"]
        for j,frac in enumerate([.10,.5,.9] if i else [.5]):
            frame=row["start_frame"]+round((n-1)*frac)
            jobs.append((frame,q/f"{i:02}-{j}-raw.png",q/f"{i:02}-{j}.png"))
    if cfg["engine"] in ("hybrid","blender"):
        if cfg["engine"]=="hybrid":
            from .hybrid_backend import render_jobs
        else:
            from .blender_backend import render_jobs
        render_jobs(p,cfg,t,[(k,f) for k,f,_ in jobs])
    else:
        from .renderer import Studio
        scene=load_scene(p);studio=Studio(cfg["width"],cfg["height"],cfg["msaa"],cfg["backend"])
        for frame,f,_ in jobs:
            row,k,n=find_frame(t,frame);studio.image(scene,row,k,n).save(f)
    for frame,f,cap in jobs:
        env=os.environ.copy();env.setdefault("XDG_CACHE_HOME",str(p/".work"/"cache"))
        run(["ffmpeg","-v","error","-y","-i",f,"-vf",f"setpts=PTS+{frame/cfg['fps']:.8f}/TB,ass=captions.ass","-frames:v","1",cap],cwd=p,env=env)
        ims.append((cap,frame))
    sheet(ims,q/"contact.jpg")
    print(q/"contact.jpg")
    return q/"contact.jpg"

def sheet(ims,path):
    cols=4;w,h=270,480;out=Image.new("RGB",(w*cols,(h+24)*math.ceil(len(ims)/cols)),(14,19,27));d=ImageDraw.Draw(out)
    for i,(f,k) in enumerate(ims):
        im=Image.open(f).convert("RGB");im.thumbnail((w,h),Image.Resampling.LANCZOS)
        x=i%cols*w;y=i//cols*(h+24);out.paste(im,(x+(w-im.width)//2,y));d.text((x+4,y+h+3),f"frame {k}",fill="#FFFFFF")
    out.save(path,quality=92)

def render_segment(p,cfg,t,start,end,out):
    if cfg["engine"]=="blender":
        import tempfile
        from .blender_backend import render_jobs
        with tempfile.TemporaryDirectory(prefix="sf-blender-frames-",dir=out.parent) as tmp:
            folder=Path(tmp);jobs=[(k,folder/f"{k-start:06}.png") for k in range(start,end)]
            render_jobs(p,cfg,t,jobs)
            run(["ffmpeg","-v","error","-y","-framerate",cfg["fps"],"-i",folder/"%06d.png","-frames:v",end-start,"-c:v","libx264","-preset","veryfast","-crf","6","-pix_fmt","yuv420p","-movflags","+faststart",out])
        return
    frames=cfg["fps"]
    if cfg["engine"]=="hybrid":
        from .hybrid_backend import iter_frames
        pixels=iter_frames(p,cfg,t,range(start,end))
    else:
        from .renderer import Studio
        scene=load_scene(p);studio=Studio(cfg["width"],cfg["height"],cfg["msaa"],cfg["backend"])
        def legacy_pixels():
            for k in range(start,end):
                cue,local,n=find_frame(t,k)
                yield studio.render(scene,cue,local,n)
        pixels=legacy_pixels()
    command=["ffmpeg","-v","error","-y","-f","rawvideo","-pix_fmt","rgb24","-s",f"{cfg['width']}x{cfg['height']}","-r",str(frames),"-i","-","-vf","vflip","-c:v","libx264","-threads",str(os.environ.get("SCIENCEFRAME_ENCODE_THREADS","2")),"-preset","veryfast","-crf","6","-pix_fmt","yuv420p","-movflags","+faststart",str(out)]
    pipe=subprocess.Popen(command,stdin=subprocess.PIPE)
    try:
        count=0
        for count,data in enumerate(pixels,1):
            pipe.stdin.write(data)
            if count%120==0:print(f"rendered {start+count}/{end}",flush=True)
        if count!=end-start:raise RuntimeError("renderer frame count mismatch")
        pipe.stdin.close()
        if pipe.wait():raise RuntimeError("segment encoder failed")
    except BaseException:
        pipe.kill();pipe.wait();raise
    finally:
        pixels.close()

def build(p,cfg,t,no_bgm=False):
    validate(p,cfg,t);make_captions(p,cfg,t)
    # The segment revision fingerprint prevents reuse after code, manifest, asset or timeline changes.
    sig=fingerprint(p,cfg,t);folder=p/".work"/"segments"/sig;folder.mkdir(parents=True,exist_ok=True)
    paths=[]
    for a in range(0,t["frames"],cfg["segment_frames"]):
        b=min(a+cfg["segment_frames"],t["frames"]);o=folder/f"{a:07}-{b:07}.mp4";paths.append(o)
        if frame_count(o)==b-a:print("reuse",o.name);continue
        temp=o.with_suffix(".tmp.mp4")
        run([sys.executable,"-m","scienceframe","_segment",p,str(a),str(b),temp])
        if frame_count(temp)!=b-a:raise RuntimeError("segment frame count mismatch")
        temp.replace(o)
    lst=folder/"concat.txt";lst.write_text("".join(f"file '{f.resolve().as_posix().replace(chr(39),chr(39)+chr(92)+chr(39)+chr(39))}'\n" for f in paths))
    raw=folder/"raw.mp4"
    run(["ffmpeg","-v","error","-y","-f","concat","-safe","0","-i",lst,"-c","copy",raw])
    if frame_count(raw)!=t["frames"]:raise RuntimeError("raw frame count mismatch")
    outdir=p/"output";outdir.mkdir(exist_ok=True);out=outdir/(cfg.get("output_name","final")+".mp4")
    audio=mix(p,cfg,t,no_bgm=no_bgm);temp=out.with_suffix(".tmp.mp4")
    env=os.environ.copy();env.setdefault("XDG_CACHE_HOME",str(p/".work"/"cache"))
    # Relative ASS path with cwd avoids shell interpolation or special characters in path.
    run(["ffmpeg","-v","error","-y","-i",raw,"-i",audio,"-map","0:v:0","-map","1:a:0","-vf","setpts=N/("+str(cfg['fps'])+"*TB),gradfun=strength=1.4:radius=32,ass=captions.ass","-filter_threads","3","-r",cfg["fps"],"-frames:v",t["frames"],"-c:v","libx264","-threads",os.environ.get("SCIENCEFRAME_FINAL_THREADS","4"),"-preset","fast","-tune","grain","-crf",cfg["crf"],"-pix_fmt","yuv420p","-color_primaries","bt709","-color_trc","bt709","-colorspace","bt709","-c:a","copy","-movflags","+faststart",temp],cwd=p,env=env)
    temp.replace(out);cover(p,cfg,t);verify(p,cfg,t,out)
    return out

def verify(p,cfg,t,video=None):
    video=Path(video or p/"output"/(cfg.get("output_name","final")+".mp4"));d=probe(video)
    v=next(x for x in d["streams"] if x["codec_type"]=="video");a=next(x for x in d["streams"] if x["codec_type"]=="audio")
    from fractions import Fraction
    checks={"dimensions":(int(v["width"]),int(v["height"]))==(cfg["width"],cfg["height"]),"fps":Fraction(v["avg_frame_rate"])==cfg["fps"],"frames":int(v["nb_frames"])==t["frames"],"duration":abs(float(d["format"]["duration"])-t["duration"])<.05,"h264":v["codec_name"]=="h264","audio":a["codec_name"]=="aac" and a["channels"]==2 and int(a["sample_rate"])==RATE}
    run(["ffmpeg","-v","error","-xerror","-i",video,"-f","null","-"]);checks["full_decode"]=True
    if not all(checks.values()):raise RuntimeError(checks)
    qa=p/".work"/"final-qc";qa.mkdir(parents=True,exist_ok=True);ims=[]
    for row in t["rows"]:
        n=row["end_frame"]-row["start_frame"]
        for frac in ([.1,.5,.9] if row["id"]!="__title__" else [.5]):
            k=row["start_frame"]+round((n-1)*frac);f=qa/f"{k:07}.png"
            run(["ffmpeg","-v","error","-y","-ss",f"{k/cfg['fps']:.8f}","-i",video,"-frames:v","1",f]);ims.append((f,k))
    sheet(ims,qa/"final-contact.jpg")
    out={"file":video.name,"size_bytes":video.stat().st_size,"width":v["width"],"height":v["height"],"fps":cfg["fps"],"frames":t["frames"],"duration":t["duration"],"bitrate":int(v.get("bit_rate",0)),"audio_mode":t["audio_mode"],"engine":cfg["engine"],"checks":checks,"sampled_keyframes":len(ims),"manual_review":"Required: inspect final-contact.jpg, full playback, physics, labels, TTS pronunciation, collisions. Automatic checks alone do not constitute editorial approval."}
    (p/"output"/"verification.json").write_text(json.dumps(out,ensure_ascii=False,indent=2));print(json.dumps(out,ensure_ascii=False,indent=2));return out
