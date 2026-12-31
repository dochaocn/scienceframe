"""Isotropic, extinction-corrected luminosity and irradiance in matched units."""
import math

def _check(*numbers):
    if any(not math.isfinite(v) or v <= 0 for v in numbers):
        raise ValueError('finite positive inputs required')

def irradiance(luminosity, distance):
    """Power per unit area on a sphere, for example W/m² given W and m."""
    _check(luminosity,distance)
    return luminosity/(4*math.pi*distance**2)

def luminosity_from_flux(flux, distance):
    _check(flux,distance)
    return 4*math.pi*distance**2*flux

def luminosity_distance(luminosity, flux):
    _check(luminosity,flux)
    return math.sqrt(luminosity/(4*math.pi*flux))
