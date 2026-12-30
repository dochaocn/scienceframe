from pathlib import Path
import json,re,math
T=json.loads(Path('timeline.json').read_text());R=T['rows']
header="""[Script Info]
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes
[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Narration,Noto Sans CJK SC,58,&H00FFFFFF,&H000000FF,&H00101923,&H00000000,0,0,0,0,100,100,0,0,1,3.1,0,2,78,120,195,1
Style: Section,Noto Sans CJK SC,47,&H00F6D7A4,&H000000FF,&H80081520,&H00000000,1,0,0,0,100,100,1,0,1,1.6,0,7,60,60,90,1
Style: Title,Noto Sans CJK SC,63,&H00FAF9F4,&H000000FF,&H80081520,&H00000000,1,0,0,0,100,100,0,0,1,2,0,8,58,58,85,1
Style: Label,Noto Sans CJK SC,43,&H00F5F7F8,&H000000FF,&H80081520,&H00000000,0,0,0,0,100,100,0,0,1,1.7,0,7,60,60,164,1
Style: Data,Noto Sans CJK SC,59,&H00F2E0A8,&H000000FF,&H80081520,&H00000000,1,0,0,0,100,100,0,0,1,1.5,0,7,60,60,162,1
Style: Panel,Noto Sans CJK SC,43,&H00FFFFFF,&H000000FF,&H80081520,&H00000000,1,0,0,0,100,100,0,0,1,2,0,7,60,60,0,1
[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
evs=[];srts=[]
def ts(t):
 cs=round(t*100);h,cs=divmod(cs,360000);m,cs=divmod(cs,6000);s,cs=divmod(cs,100);return f'{h}:{m:02}:{s:02}.{cs:02}'
def st(t):
 z=round(t*1000);h,z=divmod(z,3600000);m,z=divmod(z,60000);s,z=divmod(z,1000);return f'{h:02}:{m:02}:{s:02},{z:03}'
def ev(a,b,style,txt,layer=1,margin=0):
 if b>a:evs.append(f'Dialogue: {layer},{ts(a)},{ts(b)},{style},,0,0,{margin},,{txt}')
def cue(a,b,style,txt,y=None):
 start=R[a]['start'];end=R[b]['end']
 if y is not None:txt=r'{\pos(60,'+str(y)+')}'+txt
 ev(start,end,style,txt)
def top(a,b,txt,y=162,data=False):cue(a,b,'Data' if data else 'Label',txt,y)
def panel(a,b,txt,j):cue(a,b,'Panel',txt,392 if j==0 else 1034)
def c(txt,col):return r'{\c&H'+col+'&}'+txt+r'{\c&HFFFFFF&}'
CYAN="F0E56A";GOLD="75D6FF";GREEN="91EAA3";VIOLET="F6A5DF";BLUE="FFC48F";WHITE="FFFFFF";RED="9696FF"
fallback=0
for r in R:
 text=r['text'];tts=text.replace('分量','芬亮');p=0;idxs=[]
 for w in r['words']:
  t=w['t'];q=tts.find(t,p)
  if q<0:continue
  idxs.append((q,q+len(t),w['a'],w['b']));p=q+len(t)
 if not idxs:raise RuntimeError("No word boundaries")
 chunks=[];p=0
 while p<len(text):
  b=min(len(text),p+32)
  if b<len(text):
   cand=[k+1 for k in range(p+11,b) if text[k] in '，。；？！：']
   if cand:b=max(cand)
   else:
    wd=[e for q,e,_,_ in idxs if p+14<=e<=b]
    if wd:b=max(wd)
  chunks.append((p,b));p=b
 for j,(a,b) in enumerate(chunks):
  words=[u for u in idxs if u[1]>a and u[0]<b]
  if not words:
   fallback+=1
   at=r['voice_start']+(r['voice_end']-r['voice_start'])*a/len(text)
   en=r['voice_start']+(r['voice_end']-r['voice_start'])*b/len(text)
  else:
   at=r['voice_start']+words[0][2];en=r['voice_start']+words[-1][3]+.14
   if j+1<len(chunks):
    nxt=[u for u in idxs if u[1]>chunks[j+1][0]]
    if nxt:en=min(en,r['voice_start']+nxt[0][2])
   en=min(en,r['end']-.02)
  s=text[a:b]
  if len(s)>17:
   cand=[k+1 for k,v in enumerate(s) if v in '，；。？！：' and 9<=k+1<=17 and len(s)-k-1<=17]
   cut=min(cand,key=lambda n:abs(n-len(s)/2)) if cand else math.ceil(len(s)/2)
   s=s[:cut]+r'\N'+s[cut:]
  ev(at,en,'Narration',s,0,150 if r['scene'] in {'intro','charge','electric','radius'} else 0);srts.append((at,en,s))
ev(0,4.0,'Title','为什么磁场能让电子转弯，'+r'\N'+'却不能改变它的速率？')
ev(4.0,R[2]['end'],'Section','01  /  同样快，轨迹却不同')
ev(4.0,R[2]['end'],'Label',r'{\pos(60,163)}'+c('青色：速度 v',CYAN)+'   '+c('绿色：磁场 B',GREEN))
ev(4.0,R[2]['end'],'Label',r'{\pos(60,224)}'+'理想模型：E = 0，地面线为轨迹投影')
top(2,2,'相同时间，路程相等：|v| 相同',287,True)
panel(0,2,'无外力：匀速直线运动',0)
panel(0,2,'仅匀强静磁场：轨迹弯曲',1)
cue(3,5,'Section','02  /  洛伦兹力的方向')
top(3,3,c('青色：速度 v',CYAN)+'    '+c('金色：磁力 F',GOLD),162)
top(3,5,c('绿色箭头：磁场 B 向上',GREEN),222)
top(4,5,'F_B = q (v × B)',155,True)
top(4,4,'|F_B| = |q|vB sin θ',282,True)
top(4,4,'×：叉积；θ：速度与磁场的夹角',348)
top(5,5,'右手定则：正电荷；电子反向',285)
panel(3,5,c('正电荷  q = +e',RED),0)
panel(3,5,c('电子  q = −e',VIOLET),1)
cue(6,8,'Section','03  /  转弯是连续发生的')
top(6,8,c('青色：速度 v',CYAN)+'   '+c('金色：磁力 F_B',GOLD),162)
top(6,8,c('绿色：磁场 B 向上',GREEN)+'   底部圆线：轨迹投影',224)
top(7,8,'白色直角标记：F_B ⟂ v',292,True)
top(8,8,'磁力持续指向圆心 → 匀速圆周运动',372)
cue(9,12,'Section','04  /  为什么磁力不改变速率？')
top(9,12,c('青色：速度 v',CYAN)+'   '+c('金色：磁力 F_B',GOLD),162)
top(9,10,'磁力与瞬时速度垂直',224,True)
top(10,10,'dW = F_B · dr = 0',304,True)
top(10,10,'白色短线：极短位移的方向',382)
top(11,11,'P = F_B · v = 0',224,True)
top(11,12,'磁力不做功 → 动能不变',304)
top(12,12,'E_k = ½mv²',224,True)
top(12,12,'|v| 不变，速度方向改变',377,True)
cue(13,15,'Section','05  /  和电场做个对照')
top(13,15,c('青色：速度',CYAN)+'  '+c('金色：力',GOLD),158)
top(13,15,c('绿色：磁场 B',GREEN)+'  '+c('蓝色：电场 E 向左',BLUE),213)
top(14,15,'电子带负电：F_E 与 E 方向相反',270)
panel(13,15,'仅磁场  ·  |v| 不变',0)
panel(13,13,'仅电场  ·  初速率相同',1)
panel(14,15,'仅电场  ·  F_E 与 v 同向，|v| 增大',1)
cue(16,18,'Section','06  /  磁场越强，转弯越紧')
top(16,16,'|F_B| = |q|vB',162,True)
top(17,18,'|q|vB = mv²/r',162,True)
top(17,18,'r = mv/(|q|B)',238,True)
top(18,18,'同一电子、同速率；B 加倍，r 减半',315)
top(16,17,'绿箭头只示 B 的方向，不示强度',315)
panel(16,18,'磁场 B  ·  轨迹半径 r',0)
panel(16,18,'磁场 2B  ·  轨迹半径 r/2',1)
cue(19,19,'Section','07  /  沿磁场方向运动')
top(19,19,'v ∥ B  ⇒  F_B = 0',160,True)
top(19,19,c('绿色：磁场向上',GREEN)+'   '+c('青色：速度向上',CYAN),246)
top(19,19,'匀速直线运动 · 无磁力',312)
cue(20,22,'Section','08  /  斜着进入磁场')
top(20,20,'速度可分解为 v⊥ 与 v∥',162,True)
top(21,22,'v = v⊥ + v∥',162,True)
top(20,21,c('蓝色：垂直于 B 的分量 v⊥',BLUE),242)
top(20,21,c('白色：沿 B 的分量 v∥',WHITE),298)
top(20,21,c('青色：总速度 v',CYAN)+'  '+c('金色：磁力',GOLD),354)
top(21,21,'空间轨迹：螺旋线',413,True)
top(22,22,c('蓝色：垂直于 B 的速度分量',BLUE),241)
top(22,22,c('白色：沿 B 的速度分量',WHITE),296)
top(22,22,c('青色：总速度',CYAN)+'   '+c('金色：磁力',GOLD),352)
cue(23,24,'Section','09  /  回到最初的问题')
top(23,24,'磁力始终垂直瞬时速度',162,True)
top(23,24,'F_B · v = 0',246,True)
top(23,24,'动能、速率不变；速度方向改变',332)
top(24,24,'理想经典条件：静磁场，E = 0',400)
top(24,24,'不考虑辐射损失等效应',465)
Path('captions.ass').write_text(header+'\n'.join(evs)+'\n')
Path('captions.srt').write_text('\n'.join(f'{i+1}\n{st(a)} --> {st(b)}\n{s.replace(chr(92)+"N",chr(10))}\n' for i,(a,b,s) in enumerate(srts)))
print('narration captions',len(srts),'fallback',fallback)
