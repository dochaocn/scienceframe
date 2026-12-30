import io,shutil,subprocess,unittest
import numpy as np
from PIL import Image
from scienceframe.publish_layout import portrait_rect,safety_filter,composition_filter,SafeRect

class PublishLayoutTests(unittest.TestCase):
    def test_reference_dimensions(self):
        self.assertEqual(portrait_rect(1080,1920),SafeRect(756,1344,120,228,204,348))
        self.assertEqual(portrait_rect(720,1280),SafeRect(504,896,80,152,136,232))
    def test_other_portrait_even_boundaries(self):
        for w,h in ((1080,1350),(900,2000),(2,4),(214,360)):
            r=portrait_rect(w,h);self.assertEqual(r.width+r.left+r.right,w)
            self.assertEqual(r.height+r.top+r.bottom,h)
            self.assertTrue(all(v>=0 and v%2==0 for v in (r.width,r.height,r.left,r.right,r.top,r.bottom)))
            self.assertGreater(min(r.width,r.height),0)
        with self.assertRaises(ValueError):portrait_rect(1079,1920)
    def test_landscape_and_square_unchanged(self):
        for w,h in ((1920,1080),(1080,1080)):
            self.assertIsNone(portrait_rect(w,h));self.assertEqual(safety_filter(w,h),"")
            cfg={"width":w,"height":h,"fps":24}
            self.assertEqual(composition_filter(cfg),"setpts=N/(24*TB),gradfun=strength=1.4:radius=32,ass=captions.ass")
            self.assertEqual(composition_filter(cfg,preview_frame=24),"setpts=PTS+1.00000000/TB,ass=captions.ass")
    def test_preview_and_build_use_same_post_caption_safety(self):
        cfg={"width":1080,"height":1920,"fps":24}
        expected=safety_filter(1080,1920)
        self.assertIn("scale=756:1344:flags=lanczos,pad=1080:1920:120:228",expected)
        for f in (composition_filter(cfg),composition_filter(cfg,preview_frame=48)):
            self.assertTrue(f.endswith("ass=captions.ass,"+expected))
    @unittest.skipUnless(shutil.which("ffmpeg"),"requires FFmpeg")
    def test_real_filter_keeps_corner_markers_and_dimensions(self):
        w,h=1080,1920;r=portrait_rect(w,h)
        arr=np.zeros((h,w,3),dtype=np.uint8);arr[:]=[10,18,26]
        # Put high-contrast markers near four corners of original content.
        for x,y in ((20,20),(1000,20),(20,1840),(1000,1840)):
            arr[y:y+55,x:x+55]=[245,18,18]
        buf=io.BytesIO();Image.fromarray(arr).save(buf,format="PNG")
        out=subprocess.check_output(["ffmpeg","-v","error","-f","image2pipe","-i","-","-vf",safety_filter(w,h),"-frames:v","1","-f","image2pipe","-c:v","png","-"],input=buf.getvalue())
        img=np.array(Image.open(io.BytesIO(out)).convert("RGB"))
        self.assertEqual(img.shape,(h,w,3))
        for x,y in ((47,47),(1027,47),(47,1867),(1027,1867)):
            px=int(r.left+x*.7);py=int(r.top+y*.7)
            self.assertGreater(img[py,px,0],200)
        # No red content in outer extended safe margin (background only).
        self.assertLess(img[:r.top,:,0].max(),80)
        self.assertLess(img[:,:r.left,0].max(),80)
