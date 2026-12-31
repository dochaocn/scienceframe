"""Episode CLI. Retain SF timing, SRT, preview gate, Blender, mixer and encode.
Local ASS typography uses the native horizontal canvas for this cut only.
"""
import sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT.parents[1]))
from scienceframe import production as prod, cli
from scienceframe.project import read_project, read_timeline
from scene import DUAL, LONG

default_captions=prod.make_captions
BREAKS={
    'longer':['同一段底边，','顶角越小，距离越远'],
    'motion':['如果一年后，','星像没有回来呢？'],
    'triangle':['两个方向怎样','锁定一颗星？'],
    'angle':['把两个方向','放在一起比较'],
}
GOLD='FFCB73'
TEAL='79D4EA'
WHITE='F1F6FF'
PALE='C4D7E9'
def color(rgb):
    return '&H00'+bytes.fromhex(rgb)[::-1].hex().upper()

def captions(p,cfg,t):
    default_captions(p,cfg,t)
    ass=p/'captions.ass'
    raw=ass.read_text()
    prefix=raw.split('Style: Title,')[0].replace('PlayResX: 1080','PlayResX: 1920').replace('PlayResY: 1920','PlayResY: 1080')
    prefix=prefix.replace('WrapStyle: 0','WrapStyle: 2')
    out=[prefix.rstrip()]
    for name,size,colour,bold,border in [
            ('Title',111,WHITE,1,1),('Number',40,TEAL,1,1),('Heading',68,WHITE,1,1),
            ('Detail',43,PALE,0,1),('Formula',49,GOLD,1,1),('Label',44,WHITE,1,1.8),
            ('Narration',58,WHITE,0,2.8),('Line',10,TEAL,0,0)]:
        out.append(f'Style: {name},PingFang SC,{size},{color(colour)},&H000000FF,&H00130906,&H75030B13,{bold},0,0,0,100,100,0,0,1,{border},0,5,0,0,0,1')
    out+=['[Events]','Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text']
    for i,cue in enumerate(t['rows']):
        a,b=(prod.ass_time(cue[k]/t['fps']) for k in ('start_frame','end_frame'))
        key=cue['id']
        def put(style,x,y,text,anchor=4,extra=''):
            pos=rf'{{\an{anchor}\pos({x},{y}){extra}}}'
            out.append(f'Dialogue: 0,{a},{b},{style},,0,0,0,,{pos}{text}')
        def rule(x,y,width,height,shade):
            put('Line',x,y,f'm 0 0 l {width} 0 {width} {height} 0 {height}',7,
                rf'\1c{color(shade)}&\p1')
        if not i:
            first,second=cfg['title'].split('恒星')
            put('Title',124,448,first)
            put('Title',124,578,'恒星'+second,extra=rf'\1c{color(GOLD)}&')
            continue
        heading=cue['heading']
        lines=cue['details']
        if key in DUAL|LONG:
            put('Number',94,100,f'{i:02}')
            rule(159,80,3,41,TEAL)
            put('Heading',192,98,heading,extra=r'\fs60')
            for j,line in enumerate(lines):
                put('Detail',1826,100+49*j-(len(lines)-1)*24,line,6,r'\fs40')
            if key in DUAL:rule(937,219,2,598,'354D64')
        else:
            title=BREAKS.get(key,[heading])
            y=465-len(lines)*27-(len(title)-1)*40
            put('Number',125,y-91,f'{i:02}')
            rule(191,y-92,82,3,TEAL)
            for j,line in enumerate(title):
                put('Heading',121,y+82*j,line,extra=r'\fs62' if len(line)>10 else '')
            y+=100+(len(title)-1)*82
            for j,line in enumerate(lines):
                accent=(j==len(lines)-1 and key in {'define','tangent','inverse','scale','sensor','pixels','result','far'})
                put('Formula' if accent else 'Detail',126,y+61*j+(12 if accent else 0),line)
        for lab in cue.get('labels',[]):
            put('Label',*lab['pos'],lab['text'],5)
    # The original dialogue events are in sync with the unmodified SRT. Remove
    # their portrait line breaks and center one line below the action.
    for event in raw.splitlines():
        if event.startswith('Dialogue:') and ',Narration,' in event:
            metadata,words=event.split(',,0,0,0,,',1)
            out.append(metadata+r',,0,0,0,,{\an5\pos(960,991)}'+words.replace(r'\N',''))
    ass.write_text('\n'.join(out)+'\n')

if __name__=='__main__':
    prod.make_captions=captions
    action=sys.argv[1]
    extra=sys.argv[2:]
    if action=='prepare' and not extra: extra=['--voice-dir',str(ROOT/'voice_segments')]
    cli.main([action,str(ROOT),*extra])
