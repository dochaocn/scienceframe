"""SF engineering episode: a simplified constant-mesh two-ratio manual drivetrain."""
import math
from scienceframe.renderer import Camera,arrow
from scienceframe import materials as m
from scienceframe.domains.engineering.transmission import PAIRS,LOW,HIGH,TransmissionState,steady_state,upshift_state,speed_mismatch,T_SYNC_END
from scienceframe.domains.engineering.transmission_models import ConstantMeshModel,FrictionClutchModel,ReverseIdlerModel,bored_spur_gear,dog_profiles,GEAR_BORE,SHAFT_R,SLEEVE_HALF,HUB_Z,Z_GEARS,GEAR_THICK
WIDE=Camera(eye=(5,-12,9),target=(0,0,2.04),width=6.55,viewport=(0,.24,1,.56))
LOWCAM=Camera(eye=(2.8,-11,9),target=(0,0,1.55),width=5.5,viewport=(0,.24,1,.56))
HIGHCAM=Camera(eye=(2.8,-11,10.4),target=(0,0,3.02),width=5.5,viewport=(0,.24,1,.56))
SYNCAM=Camera(eye=(4,-10,4.6),target=(1.20,0,2.40),width=3.80,viewport=(0,.24,1,.56))
CLUTCHCAM=Camera(eye=(3.6,-10,5.0),target=(0,0,1.12),width=3.3,viewport=(0,.24,1,.56))
REVCAM=Camera(eye=(.8,-8.2,12.0),target=(0,0,1.0),width=5.7,viewport=(0,.24,1,.56))

def shot(i,p):
    if i in ("__title__","hook","overview","low","answer"):return steady_state(2*math.pi*(2*p+.15),1)
    if i=="high":return steady_state(2*math.pi*(2*p+.15),2)
    if i=="neutral":return steady_state(2*math.pi*(2*p+.15),0)
    if i=="select":
        # Stationary selector demonstrator; align the hub when the sleeve is neutral.
        a=0.
        if p<.36:
            slide=-.36*min(1,p/.18) if p<.18 else -.36*max(0,(.36-p)/.18)
            return TransmissionState(a,LOW.phase,slide,1 if abs(slide)>=.359 else 0,0,0)
        if p<.53:
            frac=(p-.36)/.17;return TransmissionState(a,LOW.phase+(HIGH.phase-LOW.phase)*frac,0,0,0,0)
        return TransmissionState(a,HIGH.phase,.36*min(1,(p-.53)/.25),2 if p>=.78 else 0,0,0)
    if i=="synparts":return TransmissionState(0,HIGH.phase,0,0,0,0)
    if i=="sync":return upshift_state(.80*p)
    if i=="lock":return upshift_state(.80+.95*p)
    return steady_state(0,0)

class Episode:
    def blender_setup(self,studio):
        self.trans=ConstantMeshModel(studio)
        self.clutch=FrictionClutchModel(studio)
        self.reverse=ReverseIdlerModel(studio)
    def blender_frame(self,studio,cue,progress,local,n):
        i=cue["id"];p=progress;s=shot(i,p)
        clutch=i in ("clutch","clutchopen");reverse=i=="reverse";focus=i in ("synparts","sync")
        self.trans.update(s,not(clutch or reverse),focus_output=focus,sync=i=="sync" and p>.16 and p<.95)
        a=2*math.pi*2*p
        if i=="clutch":
            release=max(0,min(1,(p-.50)/.42));b=a
        elif i=="clutchopen":release=1;b=2*math.pi*.6*p
        else:release=0;b=a
        self.clutch.update(a,b,release,clutch)
        self.reverse.update(2*math.pi*2*p,reverse)
        cam=CLUTCHCAM if clutch else REVCAM if reverse else SYNCAM if focus else WIDE
        studio.camera(cam)
        if i in ("hook","overview","low","high","lock","answer"):
            studio.draw(arrow((-1.2,-.38,.42),(0,0,1),.54,m.ACCENT_AMBER,.70,"input power arrow"))
            studio.draw(arrow((1.2,-.38,3.48),(0,0,1),.48,m.ACCENT_CYAN,.70,"output power arrow"))
        if i=="select" and (p<.36 or .53<=p<.78):
            direction=-1 if p<.18 else 1
            studio.draw(arrow((2.0,-.45,2.55 if direction<0 else 2.0),(0,0,direction),.55,m.GOLD,.65,"selector movement"))
        if i=="sync" and .14<p<.93:
            studio.draw(arrow((1.98,-.30,2.35),(0,0,1),.52,m.GOLD,.62,"synchronizing sleeve approach"))
    def validate(self,timeline):
        error=0.;sync_error=0.;wrong=0;locked_error=0.;min_gap=99.;checked=0
        for row in timeline["rows"]:
            n=row["end_frame"]-row["start_frame"]
            for k in range(n):
                p=k/max(1,n-1);i=row["id"];s=shot(i,p);checked+=1
                if s.gear:
                    target=PAIRS[s.gear-1].angles(s.input_angle)[1]
                    locked_error=max(locked_error,abs(math.remainder(s.output_angle-target,2*math.pi)))
                    error=max(error,abs(s.output_speed-PAIRS[s.gear-1].velocity_ratio*s.input_speed))
                if i=="sync":
                    t=.8*p
                    if t<T_SYNC_END:
                        # Sleeve upper edge has not yet reached the high-gear dog band.
                        min_gap=min(min_gap,(Z_GEARS[1]-.64)-(HUB_Z+s.sleeve+SLEEVE_HALF))
                        if s.gear:wrong+=1
                    else:sync_error=max(sync_error,abs(speed_mismatch(s)))
                if i=="lock":sync_error=max(sync_error,abs(speed_mismatch(s)))
        collisions=sum(pair.overlaps(2*math.pi*j/(pair.driver.teeth*24)) for pair in PAIRS for j in range(25))
        spline_clearance=min(inner-dog for _,dog,inner in dog_profiles())
        return [{"name":"两档中心距相等且节圆相切","actual":abs(LOW.center_distance-HIGH.center_distance),"pass":abs(LOW.center_distance-HIGH.center_distance)<1e-9},
                {"name":"常啮合齿轮一个齿距周期50个采样无意外重叠","actual":collisions,"pass":collisions==0},
                {"name":"轴及可自由旋转齿轮内孔径向间隙","actual":GEAR_BORE-SHAFT_R,"pass":GEAR_BORE>SHAFT_R},
                {"name":"已接合的齿轮角度与转速匹配","actual":[locked_error,error],"pass":max(locked_error,error)<1e-8},
                {"name":"同步完成前未跨越接合齿边界","actual":{"min_axial_gap":min_gap,"early_engagement":wrong},"pass":min_gap>=-1e-9 and wrong==0},
                {"name":"同步后相对转速差","actual":sync_error,"pass":sync_error<1e-8},
                {"name":"教学花键径向间隙","actual":spline_clearance,"pass":spline_clearance>0},
                {"name":"全时间轴数值检查帧数","actual":checked,"pass":checked==timeline["frames"]}]
