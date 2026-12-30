"""Ideal two-body elliptical planetary orbits for astronomy education.

The primary/numerical focus is at the origin. Units are consistent but chosen
by the lesson; this is not measured ephemeris data or an operational mission model.
"""
from dataclasses import dataclass
import math
import numpy as np

@dataclass(frozen=True)
class KeplerOrbit:
    semi_major:float
    eccentricity:float
    period:float
    def __post_init__(self):
        if not all(math.isfinite(v) for v in (self.semi_major,self.eccentricity,self.period)):
            raise ValueError("finite orbital parameters required")
        if self.semi_major<=0 or self.period<=0 or not 0<=self.eccentricity<1:
            raise ValueError("bound ellipse needs a>0, 0<=e<1, T>0")
    @property
    def semi_minor(self):return self.semi_major*math.sqrt(1-self.eccentricity**2)
    @property
    def mean_motion(self):return 2*math.pi/self.period
    @property
    def mu(self):return self.mean_motion**2*self.semi_major**3
    @property
    def periapsis(self):return self.semi_major*(1-self.eccentricity)
    @property
    def apoapsis(self):return self.semi_major*(1+self.eccentricity)
    def eccentric_anomaly(self,time):
        """Solve E-e sin(E)=nt via monotonic bisection, including high e/negative t."""
        if not math.isfinite(time):raise ValueError("finite time required")
        tau=2*math.pi;M=self.mean_motion*time
        cycles=math.floor(M/tau);m=M-cycles*tau
        lo,hi=0.,tau;e=self.eccentricity
        if m==0:return cycles*tau
        for _ in range(60):
            E=(lo+hi)/2
            if E-e*math.sin(E)<m:lo=E
            else:hi=E
        return (lo+hi)/2+cycles*tau
    def _at_anomaly(self,E):
        return np.array((self.semi_major*(math.cos(E)-self.eccentricity),self.semi_minor*math.sin(E),0.))
    def state(self,time):
        E=self.eccentric_anomaly(time);q=self.mean_motion/(1-self.eccentricity*math.cos(E))
        v=q*np.array((-self.semi_major*math.sin(E),self.semi_minor*math.cos(E),0.))
        return self._at_anomaly(E),v
    def position(self,time):return self.state(time)[0]
    def velocity(self,time):return self.state(time)[1]
    def path(self,n=320):
        if type(n) is not int or n<16:raise ValueError("at least 16 orbit samples")
        E=np.arange(n)*2*math.pi/n
        return np.column_stack((self.semi_major*(np.cos(E)-self.eccentricity),self.semi_minor*np.sin(E),np.zeros(n)))
    def swept_area(self,start,end):
        if not all(math.isfinite(x) for x in (start,end)) or end<start:raise ValueError("ordered finite interval required")
        return .5*self.semi_major*self.semi_minor*self.mean_motion*(end-start)
    def swept_path(self,start,end,n=256):
        self.swept_area(start,end)
        if type(n) is not int or n<2:raise ValueError("at least two path samples")
        return np.array([self.position(float(t)) for t in np.linspace(start,end,n)])
