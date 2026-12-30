from pathlib import Path
import re
raw=Path('captions-consistent.ass').read_text()
head=r'''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Noto Sans CJK SC,49,&H00FFFFFF,&H000000FF,&H001C1914,&H75030B13,0,0,0,0,100,100,0,0,1,3,0,2,65,65,172,1
Style: Top,Noto Sans CJK SC,43,&H00E7CE9B,&H000000FF,&H00151C25,&H75030B13,1,0,0,0,100,100,0,0,1,1.3,0,7,58,58,89,1
Style: Detail,Noto Sans CJK SC,36,&H00FFFFFF,&H000000FF,&H00131A22,&H75030B13,0,0,0,0,100,100,0,0,1,1.5,0,7,58,58,170,1
Style: Label,Noto Sans CJK SC,31,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,2.0,0,5,42,42,42,1
Style: Title,Noto Sans CJK SC,56,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,1.5,0,8,55,55,88,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def at(s):
 if isinstance(s,str):return s
 q=round(s*100);return f'{q//360000}:{q%360000//6000:02}:{q%6000//100:02}.{q%100:02}'
rows=[]
def add(a,b,style,txt,x=None,y=None,c=None,align=7):
 tag=''
 if x is not None:tag+=rf'\an{align}\pos({x},{y})'
 if c:tag+=r'\c&H'+c+'&'
 if tag:txt='{'+tag+'}'+txt
 rows.append(f'Dialogue: 0,{at(a)},{at(b)},{style},,0,0,0,,{txt}')
def detail(a,b,t,y=202,c=None,x=58):add(a,b,'Detail',t,x,y,c,7)
def label(a,b,t,x,y,c=None):add(a,b,'Label',t,x,y,c,5)
cyan='F8E2A0';gold='7DD8FF';pink='C39BFF';blue='EAC8A9';white='FFFFFF';muted='B9B8B7'
bounds=[0.58,26.76,45.42,66.66,85.61,149.54,175.15,196.36,213.57]
titles=['金箔散射实验','不同角度的闪光','汤姆孙原子模型','核式原子模型','同样的入射能量','动能与电势能','为什么折返如此罕见？','原子核的存在']
add(0,.58,'Title','为什么极少数 α 粒子'+r'\N'+'会被金箔弹回来？')
for i,(a,b) in enumerate(zip(bounds,bounds[1:])):
 add(a,b,'Top',f'{i+1:02} / {titles[i]}')
 detail(a,b,'示意：不按真实尺寸与数量比例',168,muted)
for a,b in [(0.58,45.35),(196.36,213.56)]:
 detail(a,b,'青色：几乎直穿',226,cyan);detail(17.82 if a<1 else a,b,'金色：偏转',226,gold,455);detail(22.12 if a<1 else a,b,'粉色：折返',280,pink)
 label(a,b,'α 粒子源',322,1400,white);label(a,b,'极薄金箔',648,844,gold);label(a,b,'荧光屏',570,488,white)
detail(27.32,45.15,'显微镜改变观察角度',280,white,455)
detail(45.52,66.54,'正电荷分散在原子内部',226,gold)
detail(47.10,66.54,'蓝色小球：嵌入的电子',280,cyan)
label(54.89,66.54,'模型预期：通常只有小角度偏转',540,1500,white)
detail(67.45,85.44,'α 粒子：2质子 + 2中子',226,white)
label(66.69,85.44,'带正电的原子核',565,824,gold)
detail(79.21,85.44,'同种电荷相斥',280,white)
for a,b,t,c in [(85.66,104.88,'远离原子核',cyan),(107.05,122.14,'从核旁近距离经过',gold),(123.69,142.28,'几乎正对原子核',pink),(143.25,149.43,'同样的能量，不同的轨迹',white)]:
 detail(a,b,t,226,c)
detail(85.66,149.43,'粉红箭头：核的斥力 F',280,pink)
detail(93.65,100.31,'距离减半 → 核的斥力变为4倍',334,gold)
label(85.66,149.43,'原子核（正电）',710,950,gold)
label(104.95,149.43,'微小偏转',932,777,cyan)
label(122.19,149.43,'明显偏转',278,681,gold)
label(142.35,149.43,'大角度折返',310,1335,pink)
label(130.99,138.04,'先减速',602,510,pink)
label(135.86,139.16,'没有接触',160,1050,gold)
label(138.24,142.23,'反向加速',605,510,pink)
detail(149.61,175.04,'蓝色：动能',226,cyan);detail(149.61,175.04,'橙色：电势能',226,gold,455)
detail(149.97,174.95,'金核近似固定，两种能量之和不变',280,white)
label(149.61,175.04,'原子核（正电）',629,974,gold)
label(163.13,166.46,'最近点：瞬间速度为零',462,1095,gold)
label(168.94,174.95,'斥力推动粒子反向加速',415,1250,pink)
detail(178.01,186.62,'多数路径远离原子核',226,cyan)
detail(186.87,196.16,'少数路径足够接近核：强散射',226,pink)
detail(175.22,196.16,'红色小球：极小原子核（夸大显示）',280,gold)
detail(205.61,213.24,'大角散射证据：电荷高度集中',334,gold)
# Exact original caption intervals and text, only portrait wrapping.
def wrap(t):
 if len(t)<=20:return t
 opts=[i+1 for i,x in enumerate(t) if x in '，。；、？！' and 3<i<len(t)-3 and i+1<=20 and len(t)-i-1<=20]
 n=min(opts,key=lambda i:abs(i-len(t)/2)) if opts else round(len(t)/2)
 return t[:n]+r'\N'+t[n:]
for row in raw.splitlines():
 if row.startswith('Dialogue: ') and ',Narration,' in row:
  c=row.split(',',9);add(c[1],c[2],'Narration',wrap(c[9]))
Path('portrait.ass').write_text(head+'\n'.join(rows)+'\n')
