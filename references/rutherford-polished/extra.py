for ob in (macro,micro,cam,cam.data):ob.animation_data_clear()
SAMPLE=False
hard_visible(macro,[(0,True),(37,False),(163,True)])
hard_visible(micro,[(0,False),(55,True),(127,False)])
def shot(t,loc,target,scale):
 cam.location=loc;look(cam,target);cam.keyframe_insert('location',frame=f(t));cam.keyframe_insert('rotation_euler',frame=f(t));cam.data.ortho_scale=scale;cam.data.keyframe_insert('ortho_scale',frame=f(t))
probe=empty('Movable scintillation observation microscope');probe.parent=macro
for pos,r,d,ma in [((0,0,0),.21,.72,steel),((.43,0,0),.28,.19,rim),((-.43,0,0),.23,.14,steel)]:cyl('Microscope optical body',pos,r,d,ma,probe)
cube('Microscope pedestal',(0,0,-.925),(.49,.46,1.45),base,.05).parent=probe
keys(probe,'scale',[(0,(.001,)*3),(24,(.001,)*3),(24.4,(1,)*3),(36.8,(1,)*3),(36.95,(.001,)*3)])
# Move along the circular exterior of the detector, not a chord through the screen.
microscope_angles=[(24.4,2),(27.8,2),(31.3,56),(32.4,56),(35.7,164),(36.8,164)]
for (t0,a0),(t1,a1) in zip(microscope_angles,microscope_angles[1:]):
 for t,deg in zip(np.linspace(t0,t1,max(2,math.ceil((t1-t0)*24)+1)),np.linspace(a0,a1,max(2,math.ceil((t1-t0)*24)+1))):
  a=math.radians(deg);key(probe,'location',float(t),(3.96*cos(a),3.96*sin(a),1.65));key(probe,'rotation_euler',float(t),(0,0,a))
lin(probe,'location');lin(probe,'rotation_euler')
diff=empty('Thomson diffuse positive model')
hard_visible(diff,[(0,False),(37,True),(55,False)])
positive=mat('Diffuse positive density',(.82,.28,.055),.32,.36,.12)
meshguide=mat('Spherical atom extent',(.10,.22,.29),.32,.4,.28)
def atom_guide(par,R,z0):
 for i in range(5):
  a=2*pi*i/5
  tube('Atom radius meridian',[(R*sin(q)*cos(a),R*sin(q)*sin(a),z0+R*cos(q)) for q in np.linspace(0,2*pi,180)],.018,meshguide,par)
 for z in [-1.6,-.8,0,.8,1.6]:
  r=math.sqrt(R**2-z*z);tube('Atom latitude',[(r*cos(q),r*sin(q),z0+z) for q in np.linspace(0,2*pi,180)],.012,meshguide,par)
atom_guide(diff,2.3,2.65)
for x in [-1.5,-.75,0,.75,1.5]:
 for y in [-1.5,-.75,0,.75,1.5]:
  for z in [-1.5,0,1.5]:
   if x*x+y*y+z*z<3.65:
    # Visual markers sample a continuous density; offset any point that would
    # overlap a solid alpha glyph. The same three continuous paths remain intact.
    zz=2.65+z
    def gap(q):return min(math.hypot(y-(py+.1*math.tanh(x/1.8)),q-pz) for py,pz in [(-1.25,2.4),(.05,2.65),(1.1,2.9)])
    if gap(zz)<.40:
     zz=max([zz-.45,zz+.45],key=gap)
    assert gap(zz)>=.40
    sphere('Volume positive density sample',(x,y,zz),.13,positive,diff)
for xyz in [(-1.1,-.8,2.8),(.6,.3,3.8),(1.05,-.4,1.9),(-.6,1.3,2.15)]:sphere('Embedded electron',xyz,.17,alpha_n,diff)
for j,y in enumerate([-1.25,.05,1.1]):
 a=43+j*2.6;b=a+3.2;pts=[(x,y+.1*math.tanh(x/1.8),2.65+.25*j-.25) for x in np.linspace(-4.4,4.4,45)]
 reveal_path('Diffuse predicted field line',pts,a,b,cyan,diff,.025)
 o=alpha('Diffuse incoming alpha',pts[0],diff,.85);keys(o,'scale',[(0,(.001,)*3),(a-.05,(.001,)*3),(a,(.85,)*3),(b,(.85,)*3),(b+.16,(.001,)*3)])
 for t,pos in zip(np.linspace(a,b,len(pts)),pts):key(o,'location',float(t),pos)
 lin(o,'location')
# Energy exchange for exactly head-on collisionless trajectory.
energy=empty('Head-on energy conversion');hard_visible(energy,[(0,False),(127,True),(148,False)])
for j,loc in enumerate(nucleons):sphere('Energy nucleus bead '+str(j),(loc[0]+.5,loc[1],loc[2]+1.8),.14,proton if j%2==0 else neutron,energy)
r,v=scatter(0.0);inds=np.linspace(0,len(r)-1,110).astype(int);r=r[inds];v=v[inds]
tseries=np.linspace(129,145.5,len(r));positions=[(float(x)+.5,float(y),1.8) for x,y in r]
ealpha=alpha('Head-on alpha energy',positions[0],energy,1)
fa=arrow('Energy radial force',positions[0],(-1,0,0),force,energy,.027);va=arrow('Energy velocity',positions[0],(1,0,0),cyan,energy,.022)
kinmat=mat('Kinetic energy level',(.04,.58,.92),.25,.3,.9);potmat=mat('Potential energy level',(.95,.42,.10),.25,.3,.9)
for x,ma in [(2.6,kinmat),(3.75,potmat)]:
 cube('Energy scale foot',(x,0,.13),(.84,.8,.2),base,.06).parent=energy
 for z in [.6,1.2,1.8,2.4,3.0]:cube('Energy scale tick',(x+.42,.05,z),(.18,.12,.025),steel,.003).parent=energy
bars=[cube('Kinetic energy bar',(2.6,0,1.62),(.56,.56,2.8),kinmat,.06),cube('Potential energy bar',(3.75,0,1.62),(.56,.56,2.8),potmat,.06)]
for o in bars:o.parent=energy
for t,pos,vxy,radxy in zip(tseries,positions,v,r):
 key(ealpha,'location',float(t),pos);d=float(np.linalg.norm(radxy));speed=float(np.linalg.norm(vxy))
 for o,vec,L in [(fa,(-1,0,0),max(.15,min(1.5,1.1/d**2))),(va,(1 if vxy[0]>=0 else -1,0,0),max(.001,speed/3*.95))]:
  key(o,'location',float(t),pos);key(o,'rotation_quaternion',float(t),Vector(vec).to_track_quat('Z','Y'));key(o,'scale',float(t),(L,)*3)
 for o,vv in zip(bars,[.5*speed**2/E,K/d/E]):
  h=max(.012,2.8*vv);key(o,'scale',float(t),(1,1,h/2.8));key(o,'location',float(t),(o.location.x,0,.23+h/2))
for o in [ealpha,fa,va,*bars]:lin(o,'location');lin(o,'scale')
turn_t=float(tseries[np.argmin(np.linalg.norm(r,axis=1))]);minpos=positions[np.argmin(np.linalg.norm(r,axis=1))]
tube('Head-on approach guide',[(positions[0][0],0,1.78),minpos],.021,near_col,energy)
tube('Head-on closest clearance',[(minpos[0]+.15,0,1.8),(.5-.30,0,1.8)],.023,dat,energy)
rare=empty('Sparse nucleus encounter schematic');hard_visible(rare,[(0,False),(148,True),(163,False)])
atom_guide(rare,2.35,2.8)
sphere('Exaggerated small nucleus',(0,0,2.8),.18,proton,rare)
for j,(y,z) in enumerate([(-1.5,2.2),(-.8,3.2),(.85,3.55),(1.65,2.7),(.4,1.75),(-.45,3.85),(.25,2.1)]):
 pts=[(x,y,z) for x in np.linspace(-4.4,4.4,12)];reveal_path('Distant alpha trajectory field line',pts,150+j*.28,154+j*.28,cyan,rare,.018)
pts=[(x,.03,2.8) for x in np.linspace(-4.3,-.36,35)]+[(x,.03+.10*(x+.36)**2,2.8) for x in np.linspace(-.36,-4.3,50)[1:]]
reveal_path('Rare return trajectory field line',pts,156,160,back_col,rare,.029)
ar=arrow('Rare return direction',pts[-2],Vector(pts[-1])-Vector(pts[-2]),back_col,rare,.026);appear(ar,160,160.1)
for args in [(0,(5.8,-11,8.2),(-.40,.35,1.30),11.9),(24,(4.8,-9.0,11.7),(-.40,.35,1.30),11.9),(37,(.4,-12,9.3),(0,0,2.55),11.1),(55,(0,-8.8,8.5),(-.10,0,1.5),11.0),(68,(0,-6.5,13.2),(0,0,1.35),11.2),(127,(0,-10,8.8),(-.20,0,1.65),10.9),(148,(.25,-12,9.5),(0,0,2.6),11.3),(163,(5.8,-11,8.2),(-.40,.35,1.30),11.9)]:shot(*args)
for ob in (cam,cam.data):
 for fc in ob.animation_data.action.fcurves:
  for k in fc.keyframe_points:k.interpolation='CONSTANT'
Path('energy.json').write_text(json.dumps(dict(turn_t=turn_t,minpos=minpos,positions=positions,time=tseries.tolist())))
for tr in tracks:
 tr['t0']=remap(tr['t0']);tr['t1']=remap(tr['t1']);tr['time']=[remap(x) for x in tr['time']]
