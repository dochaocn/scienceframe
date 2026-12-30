"""Restore the entire static laboratory platform edge in a 60-pixel wider viewport.
All dynamic geometry is already inside the original viewport (verified all frame positions).
Render exactly the same static camera and 4x MSAA at same pixel-per-unit and centre; composite only
newly visible static pixels. No scene scaling, stretching or cropping."""
import render as R
import numpy as np
from PIL import Image
from pathlib import Path
def raw_static(scene,extended=False):
 old=R.view
 if extended:
  def wide(j=None,tall=False):
   if j is None:return old(j,tall)
   R.viewport((0,385 if j==0 else 985,1080,665),(1.5,-12.4,11.8),(0,0,.75),8.8)
  R.view=wide
 R.static_fbo.use();R.ctx.viewport=(0,0,R.W,R.H);R.static_fbo.clear(.043,.068,.11,1.,depth=1.)
 R.ctx.disable(R.gl.DEPTH_TEST);R.bg.render(R.gl.TRIANGLE_STRIP);R.ctx.enable(R.gl.DEPTH_TEST)
 R.static_scene(scene)
 R.ctx.copy_framebuffer(R.resolve_fbo,R.static_fbo)
 raw=R.resolve_fbo.read(components=3,alignment=1)
 R.view=old
 return np.array(Image.frombytes('RGB',(R.W,R.H),raw).transpose(Image.Transpose.FLIP_TOP_BOTTOM))
def main():
 d=Path('patches');d.mkdir(exist_ok=True)
 mask_region=np.zeros((R.H,R.W),bool)
 for a,b in [(385,445),(990,1045),(1590,1650)]:mask_region[a:b,:]=True
 shared=None
 for s in sorted(R.DUAL):
  old=raw_static(s);new=raw_static(s,True)
  diff=np.any(new!=old,axis=2)
  mask=diff&mask_region
  # The patch only contains pixels newly revealed by the broader same-scale camera viewport.
  patch=np.dstack([new,np.where(mask,255,0).astype('u1')])
  Image.fromarray(patch,'RGBA').save(d/f'{s}.png')
  visible=patch.copy();visible[~mask,:]=0
  if shared is None:shared=visible
  else:assert np.array_equal(shared,visible)
  Image.fromarray(shared,'RGBA').save(d/'dual.png')
  Image.fromarray(new).save(d/f'{s}-extended.jpg',quality=96)
  ys,xs=np.where(mask)
  print(s,'patches',len(xs),'range',int(ys.min()),int(ys.max()),'upper bottom',int(ys[ys<1045].max()),'lower bottom',int(ys[ys>1500].max()),'inside-diff pixels',np.count_nonzero(diff&~mask_region))
if __name__=='__main__':main()
