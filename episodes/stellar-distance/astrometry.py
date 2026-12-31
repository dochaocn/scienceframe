"""Values shared by scene.py, the original script and the scientific checks."""
import math
import numpy as np
from scienceframe.domains.astronomy.parallax import AnnualParallax,fit_positions
from scienceframe.domains.astronomy.photometry import irradiance,luminosity_distance,luminosity_from_flux

PLATE=.05
PIXELS=4
P=PLATE*PIXELS/2
MU=.06
SIGMA=.01
TRACKED=AnnualParallax(P,90.,(MU,0.))
EPOCHS=np.arange(13)*.25
MEASURED=np.array([TRACKED.position(t) for t in EPOCHS])
ORIGIN,DRIFT,PARALLAX=fit_positions(EPOCHS,MEASURED,90.)
PC_LY=(648000/math.pi)*149597870700/(299792458*365.25*86400)
SCATTER=np.random.default_rng(871).standard_normal((76,2))
SCATTER=(SCATTER-SCATTER.mean(0))/SCATTER.std(0)*SIGMA
def phase(u,a=.0,b=1.):
    return float(np.clip((u-a)/(b-a),0,1))

def smooth(u,a=0.,b=1.):
    x=phase(u,a,b)
    return x*x*(3.-2.*x)

def project_sky(t, beta=90., amplitude=P, drift=0.):
    return AnnualParallax(amplitude,beta,(drift,0.)).position(t)*np.array([1.,-1.])

def tests():
    example=TRACKED.distance_pc
    actual=math.atan(1/(example*648000/math.pi))*648000/math.pi
    a=irradiance(12.,3.)
    b=irradiance(12.,6.)
    measured=luminosity_from_flux(a,3.)
    d=luminosity_distance(measured,b)
    drift=MEASURED[4:]-MEASURED[:-4]
    residual=MEASURED-EPOCHS[:,None]*DRIFT-ORIGIN
    return [
        ('角秒、秒差距、光年及正切核验',[P,example,example*PC_LY,actual],
         abs(actual-P)<1e-12 and example==10 and abs(example*PC_LY-32.6)<.02),
        ('13 次双坐标联合拟合，位置、自行、视差', [*ORIGIN,*DRIFT,PARALLAX],
         np.allclose(ORIGIN,0.) and np.allclose(DRIFT,[MU,0]) and abs(PARALLAX-P)<1e-12),
        ('同相位年差与自行相等',float(np.max(abs(drift-[MU,0]))),np.allclose(drift,[MU,0.])),
        ('扣除漂移后，轨迹半径不变',float(np.max(abs(np.linalg.norm(residual,axis=1)-P))),
         np.allclose(np.linalg.norm(residual,axis=1),P)),
        ('两轴示意噪声标准差与两组信噪比',[*SCATTER.std(0),P/SIGMA,.01/SIGMA],
         np.allclose(SCATTER.std(0),SIGMA) and P/SIGMA==10 and .01/SIGMA==1),
        ('各向同性平方反比和光度标定',[b/a,measured,d],abs(.25-b/a)<1e-10 and abs(d-6)<1e-10)]
