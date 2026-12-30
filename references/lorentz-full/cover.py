from PIL import Image,ImageDraw,ImageFont
import subprocess
im=Image.open('cover-model.png').convert('RGB').crop((0,240,1080,1680)).resize((1200,1600),Image.Resampling.LANCZOS)
d=ImageDraw.Draw(im);fontpath=subprocess.check_output(['fc-match','-f','%{file}','Noto Sans CJK SC:style=Bold']).decode();font=ImageFont.truetype(fontpath,76,index=0)
for t,y,fill in [('为什么磁场能让电子转弯，',72,(247,249,253)),('却不能改变它的速率？',163,(233,199,120))]:
 bbox=d.textbbox((0,0),t,font=font,stroke_width=1);x=(1200-(bbox[2]-bbox[0]))/2-bbox[0]
 d.text((x,y),t,font=font,fill=fill,stroke_width=1,stroke_fill=fill)
im.save('洛伦兹力_3比4封面.png')
