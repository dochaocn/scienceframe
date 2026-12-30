from PIL import Image,ImageDraw,ImageFont
im=Image.open('cover-native.png').convert('RGB');assert im.size==(1200,1600)
d=ImageDraw.Draw(im);font='/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc';f=ImageFont.truetype(font,67)
for i,line in enumerate(['两块金属板之间','明明是绝缘的，','为什么充电时电路中','仍有电流？']):
 d.text((600,35+i*78),line,font=f,fill=(244,246,244),anchor='mt',stroke_width=1,stroke_fill=(16,25,38))
im.save('电容器_3比4封面.png')
