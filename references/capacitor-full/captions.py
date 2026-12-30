from pathlib import Path
import json,re,math
T=json.loads(Path('timeline.json').read_text());TL=T['timeline'];F=T['frames'];S=lambda i:TL[i]['start_frame']/24;E=lambda i:TL[i]['end_frame']/24
head=r'''[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Noto Sans CJK SC,57,&H00FFFFFF,&H000000FF,&H001C1914,&H75030B13,0,0,0,0,100,100,0,0,1,3,0,2,65,80,190,1
Style: Top,Noto Sans CJK SC,43,&H00E7CE9B,&H000000FF,&H00151C25,&H75030B13,1,0,0,0,100,100,0,0,1,1.3,0,7,58,58,84,1
Style: Detail,Noto Sans CJK SC,43,&H00FFFFFF,&H000000FF,&H00131A22,&H75030B13,0,0,0,0,100,100,0,0,1,1.5,0,7,58,58,150,1
Style: Label,Noto Sans CJK SC,39,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,2.0,0,5,42,42,42,1
Style: Formula,Noto Sans CJK SC,65,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,2.0,0,8,42,42,42,1
Style: Title,Noto Sans CJK SC,57,&H00FFFFFF,&H000000FF,&H00131A24,&H75030B13,1,0,0,0,100,100,0,0,1,1.6,0,8,55,55,72,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
'''
def stamp(t):
 q=round(t*100);return f'{q//360000}:{q%360000//6000:02}:{q%6000//100:02}.{q%100:02}'
events=[];sr=[]
def ev(a,b,st,txt,x=None,y=None,c=None,align=7):
 if b<=a:return
 tag=''
 if x is not None:tag+=rf'\an{align}\pos({x},{y})'
 if c:tag+=r'\c&H'+c+'&'
 if tag:txt='{'+tag+'}'+txt
 events.append(f'Dialogue: 0,{stamp(a)},{stamp(b)},{st},,0,0,0,,{txt}')
def detail(a,b,t,y=160,c=None):ev(a,b,'Detail',t,58,y,c,7)
def label(a,b,t,x,y,c=None):ev(a,b,'Label',t,x,y,c,5)
def formula(a,b,t,y=252,c=None):ev(a,b,'Formula',t,540,y,c,8)
CY='F6E6A5';GO='6CD6FF';BL='F4CAA4';GR='A6EDB3';PU='F6BCDB';MU='C7C7C7';WH='FFFFFF'
ev(0,S(1)-.25,'Title','电容器的两块极板没有接触，'+r'\N'+'电流从哪儿来？')
sections=[(1,1,'电流真的穿过了空隙吗？'),(2,3,'认识电容器'),(4,7,'电子在哪里运动？'),(8,10,'电场怎样建立'),(11,13,'电流是电荷积累的速率'),(14,17,'位移电流的本质'),(18,21,'为什么电流最终为零？'),(22,23,'电场中储存着能量'),(24,25,'总结：电荷和电场的变化')]
for n,(i,j,title) in enumerate(sections):
 a=S(i)-.25;b=S(j+1)-.25 if j<25 else F/24
 ev(a,b,'Top',f'{n:02} / {title}')
# Device labels within the open middle region, avoiding actual components.
a=S(2)-.25;b=S(4)-.25
detail(a,b,'复位：初始电中性 · 开关断开',168,MU)
label(a,b,'左极板',490,355,GO);label(a,b,'右极板',905,420,BL)
label(a,b,'真空间隙',708,458,WH)
label(a,b,'电阻 R',340,887,WH);label(a,b,'电流表',303,1112,WH);label(a,b,'开关',645,1180,WH);label(a,b,'直流电源',399,1540,WH)
a=S(4)-.25;b=S(8)-.25
detail(a,b,'充电过程慢放；示意不按实际尺寸',166,MU)
detail(S(5),b,'金色箭头：约定电流（与电子方向相反）',225,GO)
label(S(5),S(8)-.25,'电子向电源正极',406,805,PU)
label(S(5),S(8)-.25,'电子向右极板',735,892,PU)
label(S(6),b,'左板缺少电子（＋）',435,350,GO)
label(S(6),b,'右板多出电子（－）',817,410,BL)
detail(S(7),b,'紫点：导线内电子位移标记（非导线外运动）',275,PU)
a=S(8)-.25;b=S(11)-.25
detail(a,b,'充电慢放 · 间距夸大 · 忽略边缘电场',166,MU)
label(a,b,'带正电的左板',315,652,GO);label(a,b,'带负电的右板',775,717,BL)
label(a,b,'真空（没有自由电荷通过）',540,1340,WH)
label(a,b,'青色箭头：电场 E',540,1410,CY)
detail(a,b,'＋／－：净电荷示意，主要分布在相对板面',214,GO)
formula(S(9),S(10)-.25,'E = Q / (ε₀ A)',295,CY)
detail(S(9),S(10)-.25,'A：极板面积    ε₀：真空介电常数',400,MU)
formula(S(10),b,'U_C ≈ E d',295,CY)
detail(S(10),b,'d：极板间距',400,MU)
a=S(11)-.25;b=S(14)-.25
detail(a,b,'理想真空平行板 · 固定面积',167,MU)
formula(S(12),b,'I = dQ/dt',245,GO)
formula(S(13),b,'E = Q / (ε₀ A)',360,CY)
label(a,b,'电荷积累（两板等量异号）',540,1390,WH)
a=S(14)-.25;b=S(18)-.25
detail(a,b,'充电回放 · 青色：电场 E',166,CY)
detail(a,b,'绿色环：变化的电场关联的磁场 B（方向示意）',230,GR)
formula(S(15),S(16)-.25,'I_D = ε₀ A · dE/dt',340,GR)
formula(S(16),S(17)-.25,'I = dQ/dt = ε₀ A · dE/dt',340,GO)
detail(S(17),b,'传导：电荷定向移动；位移：电场变化',350,GO)
label(a,b,'真空间隙内没有电子穿行',540,1405,WH)
detail(S(18)-.25,S(19)-.25,'重复演示：闭合开关，电流先大后小',166,GO)
a=S(19)-.25;b=S(21)-.25
detail(a,b,'理想串联 RC：V 为电源电压',168,MU)
formula(a,b,'I = (V/R) e^(−t/RC)',265,GO)
formula(S(20),b,'U_C = V [1−e^(−t/RC)]',370,CY)
label(a,b,'归一化',179,615,WH)
label(a,b,'1',83,700,WH);label(a,b,'0',83,1202,WH)
label(a,b,'充电时间 t / RC',800,1290,WH)
label(a,b,'青：U_C / V',275,1395,CY);label(a,b,'金：I / (V/R)',780,1395,GO)
a=S(21)-.25;b=S(22)-.25
formula(a,b,'I = 0   |   I_D = 0',246,GO);detail(a,b,'理想直流稳态：U_C = V',355,CY)
label(a,b,'电场仍存在，不再变化',540,1385,CY)
a=S(22)-.25;b=S(23)-.25
formula(a,b,'储能 W = ½ C U_C²',260,CY)
detail(a,b,'电源供能 → 电阻发热 + 电场能',380,GO)
label(a,b,'能量储存在电场中',540,1390,CY)
a=S(23)-.25;b=S(24)-.25
detail(a,b,'理想电介质：束缚电荷极化示意',166,MU)
detail(a,b,'蓝色：负电荷   金色：正电荷',231,WH)
label(a,b,'局部微小位移，不穿越绝缘层',540,1400,WH)
a=S(24)-.25;b=F/24
detail(a,b,'电子在导线中定向移动',166,PU)
detail(a,b,'电场变化对应位移电流',226,CY)
label(S(25)+2,b,'稳态：电流为零',505,870,GO)
label(S(25)+2,b,'板间电场保持',505,930,CY)
def segments(t):
 # Keep semantic clauses whole, then split excessively long ones for portrait readability.
 clauses=re.findall(r'[^，。；：？！]+[，。；：？！]?|[，。；：？！]',t);out=[];buf=''
 for x in clauses:
  if len(buf)+len(x)>30 and buf:out.append(buf);buf=''
  if len(x)>32:
   split=math.ceil(len(x)/2);out+= [x[:split]];x=x[split:]
  buf+=x
 if buf:out.append(buf)
 return out
def wrap(t):
 if len(t)<=17:return t
 opts=[i+1 for i,x in enumerate(t) if x in '，。；、？！：' and 7<=i<=18 and len(t)-i-1<=17]
 n=min(opts,key=lambda i:abs(i-len(t)/2)) if opts else round(len(t)/2)
 return t[:n]+r'\N'+t[n:]
# Relative timings based on syllable count; cue starts/ends exactly match decoded TTS segment.
for x in TL:
 a=x['start_frame']/24;b=x['end_frame']/24
 parts=segments(x['text']);wt=[max(1,len(p)) for p in parts];tot=sum(wt);cur=a
 for p,w in zip(parts,wt):
  end=cur+(b-a)*w/tot;ev(cur,end,'Narration',wrap(p));sr.append((cur,end,p));cur=end
def srt(t):
 q=round(t*1000);return f'{q//3600000:02}:{q%3600000//60000:02}:{q%60000//1000:02},{q%1000:03}'
Path('captions.ass').write_text(head+'\n'.join(events)+'\n')
Path('captions.srt').write_text('\n\n'.join(f'{i+1}\n{srt(a)} --> {srt(b)}\n{p}' for i,(a,b,p) in enumerate(sr))+'\n')
print('narration cues',len(sr), 'frames',F)
