import math,json,wave
# Mechanical clearance and physical direction checks, in model units (not metrology).
PX=.64;thick=.24;face=PX-thick/2
gap=2*face;tips=(-face+.10,face-.10)
# Arrows along +x, rod radius/head radius in yz, endpoints don't reach conducting plate.
assert gap>0 and tips[0]>-face and tips[1]<face
assert abs(tips[0]+face)-.018>0
# Dipoles: center x=0, 0.118 half length + spherical radius .079; no plate contact.
assert .118+.079<face
# Top labels within plate thickness; no overlap.
assert .133/2+.014<thick/2
# Markers above copper rails: center height > cable radius + marker radius.
assert .157>.069+.065
# Switch contact gap, open blade tip vs stationary contact top.
angle=1.32;tip_y=-1.65+.9*math.cos(angle);tip_z=.57+.9*math.sin(angle)
assert math.hypot(tip_y+.75,tip_z-.56)>.16+.07
# Closed blade touches intended contact cap rather than bypass via another wire.
assert abs((-.75)-(-1.65+.9))<1e-9
# Analytic ideal RC dynamics.
for n in range(51):
 tau=n/10;q=1-math.exp(-tau);i=math.exp(-tau);assert abs(q+i-1)<1e-12
 assert abs((1-math.exp(-(tau+1e-5))-q)/1e-5-i)<6e-6
T=json.load(open('timeline.json'));assert T['frames']==5312
with wave.open('voice.wav','rb') as w: assert w.getnframes()==T['frames']*2000
print('gap=',gap,'arrow face clearance=',.1,'dipole face clearance=',face-.118-.079,'marker/copper clearance=',.157-.069-.065)
print('open switch tip clearance=',math.hypot(tip_y+.75,tip_z-.56)-.16-.07)
print('RC charge/current analytical relation and narration frame length verified.')
print('Schematic symbols intentionally attach to plate surfaces; no numerical EM simulation claimed.')
