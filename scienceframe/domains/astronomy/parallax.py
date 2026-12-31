"""Narrow-field educational astrometry, independent of rendering and catalogues."""
from dataclasses import dataclass
import math
import numpy as np

from . import KeplerOrbit

# Circular heliocentric orbit. Lengths in au, times in Julian years.
_ORBIT = KeplerOrbit(1., 0., 1.)


@dataclass(frozen=True)
class AnnualParallax:
    """Linearized annual parallax plus constant tangent-plane proper motion.

    The star lies in the y-z meridian at latitude beta. Basis vectors on its
    tangent plane are +x and (0, sin beta, -cos beta). Time zero is an
    elongation extremum, with the observer on the negative x axis. No orbital
    perturbations, radial motion, aberration, catalog errors or light-time fit.
    Input is a positive model parallax, not a noisy measured catalogue value.
    """
    arcsec: float
    latitude_deg: float = 90.
    proper_motion: tuple = (0., 0.)  # arcseconds per year

    def __post_init__(self):
        if not math.isfinite(self.arcsec) or self.arcsec <= 0:
            raise ValueError("positive finite parallax required")
        if not -90 <= self.latitude_deg <= 90:
            raise ValueError("ecliptic latitude must be in [-90, 90]")
        mu = np.asarray(self.proper_motion, dtype=float)
        if mu.shape != (2,) or not np.isfinite(mu).all():
            raise ValueError("proper motion requires two finite components")
        object.__setattr__(self, 'proper_motion', tuple(map(float, mu)))

    @property
    def distance_pc(self):
        return 1. / self.arcsec

    @staticmethod
    def observer(years):
        if not math.isfinite(years):
            raise ValueError("finite epoch required")
        return -_ORBIT.position(years)

    def offset(self, years):
        x, y, _ = self.observer(years)
        return -self.arcsec * np.array([x, y * math.sin(math.radians(self.latitude_deg))])

    def position(self, years):
        """Sky displacement from the barycentric reference at epoch zero, in arcseconds."""
        return self.offset(years) + np.asarray(self.proper_motion) * years


@dataclass(frozen=True)
class PolarField:
    """Rectilinear upright view looking along +Z, right +X and up -Y.

    Units of the positions and observer are identical. Focal length is in
    image units. No aberration, image inversion, distortion or light-time.
    This is an exact geometric illustration, distinct from arcsecond fits.
    """
    focal_length: float

    def __post_init__(self):
        if not math.isfinite(self.focal_length) or self.focal_length <= 0:
            raise ValueError("positive finite focal length required")

    def project(self, observer, sources):
        o, s = np.asarray(observer, float), np.asarray(sources, float)
        if o.shape != (3,) or s.shape[-1:] != (3,) or not np.isfinite(o).all() or not np.isfinite(s).all():
            raise ValueError("finite observer and 3D sources required")
        delta = s - o
        if np.any(delta[..., 2] <= 0):
            raise ValueError("source behind focal plane")
        return self.focal_length * delta[..., :2] * [1., -1.] / delta[..., 2:3]


def fit_positions(years, sky, latitude_deg):
    """Unweighted five-parameter fit in the AnnualParallax tangent basis.

    Inputs: epochs in years from the reference, N×2 angles in arcsec and known
    latitude. Returns (initial position, annual motion, signed parallax).
    Full-rank, ideal circular model only. No distance prior or covariance model.
    """
    time=np.asarray(years,float)
    angles=np.asarray(sky,float)
    if (time.ndim!=1 or time.size<3 or angles.shape!=(len(time),2) or
        not np.isfinite(time).all() or not np.isfinite(angles).all()):
        raise ValueError("at least three finite paired epochs and sky positions required")
    factors=AnnualParallax(1.,latitude_deg)
    design=np.zeros((len(time),2,5))
    design[:,:,:2]=np.eye(2)
    design[:,:,2:4]=time[:,None,None]*np.eye(2)
    design[:,:,4]=np.array([factors.offset(t) for t in time])
    sol,_,rank,_=np.linalg.lstsq(design.reshape(-1,5),angles.ravel(),rcond=None)
    if rank!=5:
        raise ValueError("annual parallax is not constrained by these epochs")
    return sol[:2],sol[2:4],float(sol[4])
