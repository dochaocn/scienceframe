"""Platform-safe video composition, shared by all SF subjects.

Portrait publishing preserves a complete 70% source canvas in a conservative
safe rectangle. The background is extended from its edges, not cropped.
Landscape and square output are unchanged. This models likely UI occlusion,
not a guarantee for every phone, app version, or playback surface.
"""
from dataclasses import dataclass

@dataclass(frozen=True)
class SafeRect:
    width:int
    height:int
    left:int
    top:int
    right:int
    bottom:int

def _even_floor(x):
    return (int(x)//2)*2

def portrait_rect(width:int,height:int)->SafeRect|None:
    """Return inner canvas and margins in output pixels; YUV420 even alignment.

    Reference 1080×1920 -> 756×1344 at (120,228), margins L120/R204/
    T228/B348. Uniform 70% scale, with at most one chroma sample rounding
    per dimension at other supported even resolutions.
    """
    if type(width) is not int or type(height) is not int or min(width,height)<2 or width%2 or height%2:
        raise ValueError("video dimensions must be positive even integers")
    if width>=height:return None
    w=max(2,_even_floor(width*7/10))
    h=max(2,_even_floor(height*7/10))
    left=min(width-w,_even_floor(width/9))
    top=min(height-h,_even_floor(height*19/160))
    return SafeRect(w,h,left,top,width-left-w,height-top-h)

def safety_filter(width:int,height:int)->str:
    """Append after burned-in titles, world labels and subtitles, before final encode."""
    r=portrait_rect(width,height)
    if r is None:return ""
    return (f"scale={r.width}:{r.height}:flags=lanczos,"
            f"pad={width}:{height}:{r.left}:{r.top}:color=0x101827,"
            f"fillborders=left={r.left}:right={r.right}:top={r.top}:bottom={r.bottom}:mode=smear,"
            "setsar=1")

def composition_filter(cfg,preview_frame=None):
    """One composition path for keyframe preview and final production."""
    fps=cfg["fps"]
    base=(f"setpts=PTS+{preview_frame/fps:.8f}/TB,ass=captions.ass"
          if preview_frame is not None else
          f"setpts=N/({fps}*TB),gradfun=strength=1.4:radius=32,ass=captions.ass")
    safety=safety_filter(cfg["width"],cfg["height"])
    return base+(","+safety if safety else "")
