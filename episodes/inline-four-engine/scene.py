"""Original SF episode, using engineering-domain native components."""
import math
from scienceframe.renderer import Camera,arrow
from scienceframe import materials as m
from scienceframe.domains.engineering.engine_cycle import SliderCrank,cycle_state,FIRING_ORDER
from scienceframe.domains.engineering.engine_models import InlineFourModel,TimingRatioModel,BORE,PISTON_R,PISTON_BOTTOM,PISTON_TOP,HEAD_Z,VALVE_LIFT,VALVE_THICK,CYL_BOTTOM,PITCH
KIN=SliderCrank()
X=-1.5*PITCH
WIDE=Camera(eye=(2.1,-15,8.2),target=(.20,0,1.92),width=8.7,viewport=(0,.235,1,.55))
SINGLE=Camera(eye=(X+1.6,-11.5,6.0),target=(X,0,1.99),width=3.65,viewport=(0,.24,1,.56))
CRANK=Camera(eye=(X+1.7,-10,4.3),target=(X,0,1.58),width=3.0,viewport=(0,.24,1,.56))
TIMING=Camera(eye=(12,-2.8,5.4),target=(0,0,2.0),width=3.7,viewport=(0,.245,1,.55))
FOUR={"__title__","hook","pair","phase","four_cycle","output","answer"}

def shot_angle(i,p):
    # Angles in crank degrees; slow down each stroke for teaching.
    ranges={"__title__":(15,135),"hook":(0,1440),"parts":(45,45),"crank":(0,720),
            "intake":(360,540),"compression":(540,720),"ignition":(700,735),"power":(0,180),
            "exhaust":(180,360),"two_turns":(360,1080),"pair":(0,720),
            "phase":(15,165),"four_cycle":(0,1440),"timing":(0,1440),
            "output":(0,1440),"answer":(0,720)}
    a,b=ranges[i];return a+(b-a)*p

class Episode:
    def blender_setup(self,studio):
        self.engine=InlineFourModel(studio,KIN)
        self.timing=TimingRatioModel(studio)
    def blender_frame(self,studio,cue,progress,local,n):
        i=cue["id"];a=shot_angle(i,progress)
        is_timing=i=="timing";wide=i in FOUR
        self.engine.update(a,single=not wide,cutaway=i!="crank",show_gas=i not in {"parts","pair","crank"},visible=not is_timing,show_badge=wide)
        self.timing.update(a,is_timing)
        studio.camera(TIMING if is_timing else WIDE if wide else CRANK if i=="crank" else SINGLE)
        if i in {"intake","compression","power","exhaust"}:
            # Isolated direction glyphs outside the cutaway, never masquerading as actual gas particles.
            up=i in {"compression","exhaust"}
            studio.draw(arrow((X-.98,-.40,1.8 if up else 2.65),(0,0,1 if up else -1),.72,m.ACCENT_CYAN if i in {"intake","compression"} else m.GOLD,.70,"piston movement"))
        if i=="intake":
            studio.draw(arrow((X-.28,-.06,4.10),(0,0,-1),.43,m.ACCENT_CYAN,.48,"intake gas entering the port"))
        elif i=="exhaust":
            studio.draw(arrow((X+.28,-.06,3.67),(0,0,1),.43,m.GOLD,.48,"exhaust gas leaving the port"))
        if i=="crank" and progress<.5:
            studio.draw(arrow((X-.83,-.32,1.62),(0,0,1 if math.sin(math.radians(a))<0 else -1),.53,m.CYAN,.6,"piston motion"))
    def validate(self,timeline):
        rod_error=0.;radius_error=0.;min_piston_wall=BORE-(PISTON_R+.008)
        min_head=99.;min_bottom=99.;max_pair=0.;power_errors=0;bad_valves=0
        for row in timeline["rows"]:
            n=row["end_frame"]-row["start_frame"]
            for frame in range(n):
                degree=shot_angle(row["id"],frame/max(1,n-1))
                states=[cycle_state(degree,k) for k in range(1,5)]
                pin=[]
                for s in states:
                    a=math.radians(s.phase);c,p=KIN.points(a);pin.append(p[1])
                    rod_error=max(rod_error,abs(math.dist(c,p)-KIN.rod_length));radius_error=max(radius_error,abs(math.hypot(c[0],c[1]-KIN.axis_z)-KIN.radius))
                    min_head=min(min_head,HEAD_Z-VALVE_THICK-VALVE_LIFT*max(s.inlet,s.exhaust)-p[1]-PISTON_TOP)
                    min_bottom=min(min_bottom,p[1]-PISTON_BOTTOM-CYL_BOTTOM)
                    bad_valves+=int((s.inlet>0 and s.stroke!="intake") or (s.exhaust>0 and s.stroke!="exhaust"))
                max_pair=max(max_pair,abs(pin[0]-pin[3]),abs(pin[1]-pin[2]))
                power_errors+=int(sum(s.stroke=="power" for s in states)!=1)
        firing=[next(k for k in range(1,5) if cycle_state(d,k).stroke=="power") for d in (90,270,450,630)]
        return [{"name":"连杆长度恒定","actual":rod_error,"pass":rod_error<1e-8},
                {"name":"曲柄销半径恒定","actual":radius_error,"pass":radius_error<1e-8},
                {"name":"活塞与缸壁径向净隙","actual":min_piston_wall,"pass":min_piston_wall>0},
                {"name":"气门与活塞冠面最小轴向间隙","actual":min_head,"pass":min_head>0},
                {"name":"活塞裙部不越过缸套下沿","actual":min_bottom,"pass":min_bottom>0},
                {"name":"两组活塞位置误差","actual":max_pair,"pass":max_pair<1e-8},
                {"name":"四缸四冲程相位与气门状态","actual":{"firing":firing,"power_errors":power_errors,"bad_valves":bad_valves},"pass":firing==list(FIRING_ORDER) and power_errors==0 and bad_valves==0}]
