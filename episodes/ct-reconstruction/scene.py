"""ScienceFrame native 3-D CT educational animation, calculated projections."""
import math
import numpy as np
from scienceframe import blender_components as bc, materials as m
from scienceframe.renderer import Camera
from scienceframe.domains.models import set_visible,set_rod_between
from scienceframe.domains.engineering.ct import *
from scienceframe.domains.engineering.ct_models import GantryModel,gray_panel

WIDE=Camera(eye=(4.8,-9,5.8),target=(0,-.52,2),width=5.5,viewport=(0,.23,1,.57))
AXIAL=Camera(eye=(0,-10,2.28),target=(0,0,2.28),width=5.2,viewport=(0,.23,1,.57))
TOP=Camera(eye=(0,-.001,10),target=(0,0,0),width=4.85,viewport=(0,.21,1,.60))
TOP2=Camera(eye=(0,-.001,10),target=(0,0,0),width=4.85,viewport=(0,.19,1,.63))

COUNTS=(1,4,12,45,180)
def angle_for(p):return min(179,int(180*p))*math.pi/180

class Episode:
    def blender_setup(self,studio):
        self.gantry=GantryModel(studio)
        self.theta,self.s,self.proj=scan()
        self.groups={}
        self.groups["scanner"]=[]
        self.flat=[]
        # Independent top-down physical phantom: material map in an axial section.
        self.disk=[]
        for i,e in enumerate(PHANTOM):
            # Embedded regions represented as cut-surface patches; layer offset avoids z-fighting.
            color=[m.hexmat("8F9AA7"),m.hexmat("203C53"),m.hexmat("203C53"),
                   m.hexmat("F1E6CE"),m.ACCENT_AMBER,m.hexmat("AFC8D3")][i]
            ob=bc.rod(studio,(e.x*1.6,e.y*1.6,-.17+.022*i),(e.x*1.6,e.y*1.6,.025+.022*i),1,color,"phantom region")
            ob.scale.x=e.a*1.6;ob.scale.y=e.b*1.6
            self.disk.append(ob)
        self.disk_moves=[o.location.copy() for o in self.disk]
        self.rays=[];self.detectors=[];self.sources=[];self.bars=[]
        for j in range(13):
            self.rays.append(bc.rod(studio,(0,-1.64,.22),(0,1.64,.22),.011,m.GOLD,"parallel ray path"))
            self.detectors.append(bc.rounded_box(studio,(0,1.72,.22),(.16,.16,.15),.025,m.CYAN,"detector bin"))
            self.sources.append(bc.rounded_box(studio,(0,-1.72,.22),(.16,.13,.13),.025,m.BRASS,"collimated emission bin"))
            self.bars.append(bc.rounded_box(studio,(0,0,.22),(.105,.6,.08),.015,m.ACCENT_CYAN,"transmitted strength bar"))
        self.det_mats=[studio.material(m.Material((.015+.13*q,.035+.65*q,.045+.8*q),.12,.5,.15)) for q in np.linspace(0,1,16)]
        # Single-object ambiguity experiment. Blue detector same for same path sum.
        self.amb=[bc.rounded_box(studio,(0,0,-.12),(3.6,3.6,.14),.06,m.STAGE,"measurement plane"),
                  bc.rod(studio,(-.57,-1.55,.2),(-.57,1.55,.2),.026,m.GOLD,"vertical ray"),
                  bc.rounded_box(studio,(-.57,-1.70,.2),(.26,.25,.20),.04,m.BRASS,"source"),
                  bc.rounded_box(studio,(-.57,1.70,.2),(.26,.25,.20),.04,m.CYAN,"detector")]
        self.target=bc.sphere(studio,(-.57,.40,.27),.22,m.WHITE,"isolated target")
        self.crossray=bc.rod(studio,(-1.55,.40,.25),(1.55,.40,.25),.026,m.CYAN,"second ray")
        self.cross_end=[bc.rounded_box(studio,(-1.70,.40,.25),(.25,.26,.20),.04,m.BRASS,"second source"),
                        bc.rounded_box(studio,(1.70,.40,.25),(.25,.26,.20),.04,m.CYAN,"second detector")]
        self.ambiguity=[*self.amb,self.target,self.crossray,*self.cross_end]
        # Actual computed panels; use independent meshes with 16 grayscale materials, no texture or external imagery.
        self.panels={}
        def panel(name,data,y,size=(2.16,2.16),maximum=1):
            self.panels[name]=gray_panel(studio,data,(0,y,.23),size,maximum,name)
        tr=truth(96)
        panel("truth",tr,1.31,maximum=1)
        panel("truth_center",tr,0,size=(3.3,3.3),maximum=1)
        for n in COUNTS:
            ids=np.arange(n)*180//n
            bp=reconstruct(self.theta[ids],self.s,self.proj[ids],res=96,filtered=False)
            fbp=reconstruct(self.theta[ids],self.s,self.proj[ids],res=96,filtered=True)
            panel("bp"+str(n),bp,-1.32,maximum=2.05)
            panel("fbp"+str(n),fbp,-1.32,maximum=1)
        panel("result_center",reconstruct(self.theta,self.s,self.proj,res=96),0,size=(3.3,3.3),maximum=1)
        panel("bp_compare",reconstruct(self.theta,self.s,self.proj,res=96,filtered=False),1.31,maximum=2.05)
        for n in (1,30,60,90,120,150,180):
            data=np.zeros_like(self.proj);data[:n]=self.proj[:n]
            # row 0 at bottom? reverse gives 0 on top, higher theta below.
            panel("sino"+str(n),data[::-1],-1.35,size=(3.14,1.85),maximum=.85)
        # Practical conceptual stack: distinct axial structure maps at adjacent positions,
        # explicitly illustrative rather than an anatomical scan.
        self.stack=[]
        ax=np.linspace(-1,1,48);xx,yy=np.meshgrid(ax,ax)
        for j in range(7):
            scale=.78+.12*math.sin(math.pi*j/6)
            # A genuine independently computed slice for slightly varied synthetic cross sections.
            r=tuple(Ellipse(e.x*scale,e.y*scale,e.a*scale,e.b*scale,e.mu) for e in PHANTOM)
            th,s,pr=scan(r,90,96)
            a=reconstruct(th,s,pr,res=48)
            panelob=gray_panel(studio,a,(0,0,j*.30-.9),(2.6,2.6),1,"reconstructed stack slice "+str(j))
            self.stack.append(panelob)
        self.all_panels=list(self.panels.values())+self.stack
    def blender_frame(self,studio,cue,p,local,n):
        i=cue["id"]
        scanner=i in ("__title__","hook","gantry")
        helix=i=="stack" and p<.35
        hook_image=i=="hook" and p>.42
        scanner=(scanner and not hook_image) or helix
        self.gantry.update(angle=(p*2*math.pi if i=="gantry" else p*2*math.pi/.175 if helix else 0),visible=scanner,cutaway=i=="gantry" or helix,
            table=.12+.37*p if i=="hook" else .1+1.05*p/.35 if helix else .32)
        set_visible(self.disk,False);set_visible(self.rays+self.detectors+self.sources+self.bars,False)
        set_visible(self.ambiguity,False);set_visible(self.all_panels,False)
        if scanner:
            studio.camera(WIDE if i!="gantry" else AXIAL)
            return
        if i in ("ambiguity","cross"):
            studio.camera(TOP)
            set_visible(self.amb+[self.target],True)
            self.target.location=(-.57,(-.86+1.72*p) if i=="ambiguity" else .40,.27)
            if i=="cross":
                set_visible([self.crossray]+self.cross_end,p>.18)
            return
        if i in ("attenuation","projection","sinogram"):
            studio.camera(TOP if i!="sinogram" else TOP2)
            small=i=="sinogram";scale=.60 if small else 1.
            dy=1.32 if small else 0.
            angle=(angle_for(p) if i=="sinogram" else 0 if i=="attenuation" else p*math.pi)
            for ob,xyz in zip(self.disk,self.disk_moves):
                ob.location=(xyz.x*scale,xyz.y*scale+dy,xyz.z)
                # original native cylinder radius1, depth unaffected; ellipse axes scale.
            for ob,e in zip(self.disk,PHANTOM):ob.scale.x=e.a*1.6*scale;ob.scale.y=e.b*1.6*scale
            set_visible(self.disk,True)
            c,s=math.cos(angle),math.sin(angle)
            # detector direction normal, ray direction tangent
            for k,(ray,det,src) in enumerate(zip(self.rays,self.detectors,self.sources)):
                q=(k-6)*.235
                # using only 3 paths for attenuation close-up, full bank later
                on=(i!="attenuation" or k in (4,6,8))
                for ob in (ray,det,src):ob.hide_render=not on
                def xyz(v): return ((q*c-v*s)*scale,(q*s+v*c)*scale+dy,.23)
                a,b=xyz(-1.62),xyz(1.62)
                set_rod_between(ray,a,b,3.28)
                # compensate length axis scale from set_rod_between; native ray x/y fixed
                det.location=xyz(1.77);src.location=xyz(-1.77)
                det.rotation_euler.z=angle;src.rotation_euler.z=angle
                det.scale=(scale,scale,scale);src.scale=(scale,scale,scale)
                val=float(transmission(projection(PHANTOM,angle,q/1.6)))
                # Brighter detector tile means more transmitted signal.
                det.data.materials[0]=self.det_mats[min(15,max(0,round(val*15)))]
                bar=self.bars[k];bar.hide_render=not(i=="attenuation" and on)
                bar.location=xyz(1.91+.28*val)
                bar.scale=(1,val,1)
                bar.rotation_euler.z=angle
            if small:
                stage=max(k for k in (1,30,60,90,120,150,180) if k<=max(1,int(180*p)))
                self.panels["sino"+str(stage)].hide_render=False
            return
        if i in ("backproject","filter","reconstruction"):
            studio.camera(TOP2)
            if i=="filter":
                names=("bp_compare","fbp180")
            else:
                stage=COUNTS[min(4,int(p*5))]
                names=("truth","bp"+str(stage) if i=="backproject" else "fbp"+str(stage))
            for name in names:self.panels[name].hide_render=False
            return
        if i=="stack":
            studio.camera(Camera(eye=(4.1,-7.2,6.0),target=(0,0,0),width=4.2,viewport=(0,.24,1,.57)))
            count=min(7,max(1,int((p-.35)/.65*7)+1))
            for j,ob in enumerate(self.stack):ob.hide_render=j>=count
            return
        studio.camera(TOP)
        self.panels["result_center"].hide_render=False
    def validate(self,timeline):
        t,s,p=scan()
        f=reconstruct(t,s,p);tr=truth()
        u=reconstruct(t,s,p,filtered=False)
        errors=[]
        for n in COUNTS:
            q=np.arange(n)*180//n;errors.append(normalized_rmse(reconstruct(t[q],s,p[q]),tr))
        e=Ellipse(.1,-.2,.4,.4,.75)
        central=float(e.projection(0,.1));expected=2*.4*.75
        # Translation along parallel rays leaves projection unchanged.
        a=Ellipse(-.3,-.5,.12,.12,.6);b=Ellipse(-.3,.5,.12,.12,.6)
        same=float(np.max(abs(a.projection(0,s)-b.projection(0,s))))
        different=float(np.max(abs(a.projection(math.pi/2,s)-b.projection(math.pi/2,s))))
        inverse=float(np.max(abs(-np.log(transmission(p))-p)))
        # Couch corners fit circular bore at occupied scanner plane throughout translation.
        couch_r=math.hypot(1.13/2,2.28-(1.48-.07))
        return [
            {"name":"单能路径积分：圆中心解析弦长","actual":central,"pass":abs(central-expected)<1e-10},
            {"name":"沿射线平移投影不变，正交投影改变","actual":[same,different],"pass":same<1e-10 and different>.1},
            {"name":"衰减图与所有投影非负","actual":[float(tr.min()),float(p.min())],"pass":bool(tr.min()>=0 and p.min()>=-1e-10)},
            {"name":"透过率对数还原路径积分","actual":inverse,"pass":inverse<1e-10},
            {"name":"真实滤波反投影误差随均匀角度密度降低","actual":errors,"pass":all(a>b for a,b in zip(errors,errors[1:])) and errors[-1]<.055},
            {"name":"FBP优于归一化简单反投影","actual":[normalized_rmse(f,tr),normalized_rmse(u/u.max()*tr.max(),tr)],"pass":normalized_rmse(f,tr)<normalized_rmse(u/u.max()*tr.max(),tr)},
            {"name":"检查床穿过机架内孔的教学几何间隙","actual":1.43-couch_r,"pass":couch_r<1.43},
        ]
