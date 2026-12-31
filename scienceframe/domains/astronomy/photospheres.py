"""Native opaque, multi-material teaching globes. No image textures or volume shaders."""
import math
import struct
from pathlib import Path

import numpy as np

from scienceframe import blender_components as bc, materials as m


def land_mask(shp, width, height):
    """Sample a WGS84 polygon shapefile at cell centres on a lat/lon grid, south first.

    Longitude seams must be split, as in Natural Earth's 110m land layer.
    Rasterizes the even/odd crossings of each scan line including inland holes.
    """
    if min(width, height) < 2:
        raise ValueError("invalid grid")
    data = Path(shp).read_bytes()
    if len(data) < 100 or struct.unpack_from("<i", data, 32)[0] != 5:
        raise ValueError("polygon Shapefile expected")
    start = 100
    edges = []
    while start < len(data):
        length = struct.unpack_from(">i", data, start + 4)[0] * 2
        start += 8
        count, n = struct.unpack_from("<ii", data, start+36)
        ix = np.frombuffer(data, "<i4", count, start+44)
        pts = np.frombuffer(data, "<f8", n*2, start+44+4*count).reshape(n, 2)
        for ring in np.split(pts, ix[1:]):
            edges.append(np.column_stack((ring[:-1], ring[1:])))
        start += length
    a, b, c, d = np.concatenate(edges).T
    mask = np.zeros((height, width), dtype=bool)
    lon = (np.arange(width)+.5) * 360/width - 180
    for j in range(height):
        lat = (j+.5)*180/height - 90
        i = (b > lat) != (d > lat)
        hits = a[i] + (c[i]-a[i])*(lat-b[i])/(d[i]-b[i])
        mask[j] = np.searchsorted(np.sort(hits), lon) % 2
    return mask


def _noise(x, y, z, scale, seed):
    """Continuous three-dimensional value noise without a date-line seam."""
    rng = np.random.default_rng(seed)
    grid = rng.standard_normal((69, 69, 69))
    q = np.stack((x, y, z)) * scale
    ix = np.floor(q).astype(int)
    f = q - ix
    f = f*f*(3-2*f)
    acc = 0.
    for off in np.ndindex(2, 2, 2):
        idx = tuple((k+i) % 69 for k, i in zip(ix, off))
        weight = np.prod([u if i else 1-u for u, i in zip(f, off)], axis=0)
        acc += grid[idx] * weight
    return acc


def surface_tiles(width, height, kind, land=None, seed=27):
    """Return per-face material ids and a linear PBR palette, suitable for a UV sphere.

    Earth: input land is a boolean array. Cloud, biome, ice and ocean tones
    are illustrative, not observations. Venus uses false-colour cloud bands
    and no visible solid surface. Star: granulation only, no activity data.
    """
    if width < 64 or height < 40 or kind not in ('earth', 'sun', 'gold', 'venus'):
        raise ValueError('globe kind and resolution >= 64 by 40 required')
    lat, lon = np.meshgrid((np.arange(height)+.5)*np.pi/height-np.pi/2,
                           (np.arange(width)+.5)*2*np.pi/width-np.pi, indexing='ij')
    x, y, z = np.cos(lat)*np.cos(lon), np.cos(lat)*np.sin(lon), np.sin(lat)
    def noise(k, s):
        return _noise(x, y, z, k, seed+s)
    if kind == 'earth':
        if np.shape(land) != x.shape:
            raise ValueError('one land value per face required')
        land = np.asarray(land, bool)
        relief = noise(8, 1)*.7 + noise(24, 2)*.3
        coastal = ~land & (np.roll(land, 1, 1) | np.roll(land, -1, 1) |
                           np.roll(land, 1, 0) | np.roll(land, -1, 0))
        slots = np.where(land, 4, np.where(relief > .25, 1, 0))
        slots[coastal] = 2
        slots[land & (relief < -.12)] = 3
        dry = np.abs(np.abs(lat)-.42) - .18*relief
        slots[land & (dry < .18)] = 5
        slots[land & (dry < .08)] = 6
        slots[(land & (np.abs(lat) > 1.12+.12*relief)) | (np.abs(lat) > 1.44)] = 9
        # Warp each octave along latitude, so the swirls follow the sphere.
        angle = .8*z + .28*np.sin(6*z) + .11*noise(5, 8)
        u = x*np.cos(angle) - y*np.sin(angle)
        v = x*np.sin(angle) + y*np.cos(angle)
        clouds = sum(weight*_noise(u, v, z*1.55, freq, seed+freq)
                     for freq, weight in [(6,.45), (16,.28), (35,.24), (72,.19)])
        slots[clouds > .29] = 7
        slots[clouds > .43] = 8
        slots[clouds > .56] = 9
        colors = ['0A3373','0F498F','1C769A','256250','52815C','B59056',
                  'CDA66B','588CAB','9CBCD0','E1EDF2']
        palette = [m.hexmat(c,.12 if i <= 2 else .02,.38 if i <= 2 else .64,.08)
                   for i,c in enumerate(colors)]
    elif kind == 'venus':
        # Use a continuous 3D field in a sheared latitude coordinate. The cloud
        # textures are qualitative and do not encode wind direction or altitude.
        vorticity=noise(2.4,5)
        band=z+.09*vorticity+.021*noise(8.,8)+.007*noise(24.,9)
        flow=_noise(x,y,band*5.,4.,seed+10)
        haze=.6*flow+.28*noise(6.,12)+.12*noise(34.,11)
        slots=np.clip(np.floor(4.+haze*3.8),0,7)
        palette=[m.hexmat(c,.01,.72,.045) for c in
                 ('AC682C','BD7333','C88139','D89649','E1A75B','E9B971','EDC786','F8DA9D')]
    else:
        cells = noise(4,1)*.30 + noise(14,2)*.36 + noise(38,3)*.44 + noise(90,4)*.24
        slots = np.clip(np.floor(4+cells*3), 0, 7)
        tones = (['B73809','DB470B','EF530B','FF620C','FF730F','FF8819','FFA729','FFD252']
                 if kind == 'sun' else
                 ['D47518','E98915','FB9A1C','FFAD27','FFBA39','FFCD55','FFDB7D','FFF6BC'])
        palette = [m.hexmat(c,0.,.72,1.18+.105*i) for i,c in enumerate(tones)]
    return slots.astype('i4'), palette


def globe(studio, name, radius, kind, *, land_file=None, resolution=(192, 96), seed=27):
    """Opaque detailed sphere, Z north, +X longitude zero. Set pose on returned bpy object."""
    w, h = resolution
    if not math.isfinite(radius) or radius <= 0 or w < 64 or h < 40:
        raise ValueError('positive finite radius and at least 64 by 40 cells')
    land = land_mask(land_file, w, h) if kind == 'earth' else None
    slots, palette = surface_tiles(w, h, kind, land, seed)
    import bpy
    lat, lon = np.meshgrid(np.arange(1,h)*np.pi/h-np.pi/2,
                           np.arange(w)*2*np.pi/w-np.pi, indexing='ij')
    # Break up latitude-band patterns without displacing the spherical surface.
    rng = np.random.default_rng(seed)
    lon += (rng.random(lon.shape)-.5)*.64*2*np.pi/w
    lat += (rng.random(lat.shape)-.5)*.64*np.pi/h
    p = np.column_stack([(np.cos(lat)*np.cos(lon)).ravel(), (np.cos(lat)*np.sin(lon)).ravel(),
                         np.sin(lat).ravel()])
    p = np.vstack((p, [0.,0.,-1.], [0.,0.,1.]))
    south = (h-1)*w
    faces = [(south,(i+1)%w,i) for i in range(w)]
    a = np.arange(w*(h-2))
    b = a + 1 - w*((a+1)%w==0)
    faces.extend(np.column_stack((a,b,b+w,a+w)).tolist())
    faces.extend([(south+1,south-w+i,south-w+(i+1)%w) for i in range(w)])
    mesh = bpy.data.meshes.new(name)
    mesh.from_pydata((p*radius).tolist(), [], faces)
    mesh.update()
    ob = bpy.data.objects.new(name, mesh)
    studio.scene.collection.objects.link(ob)
    for material in palette:
        mesh.materials.append(studio.material(material))
    mesh.polygons.foreach_set('material_index', slots.ravel())
    mesh.polygons.foreach_set('use_smooth', np.ones(len(faces),dtype=bool))
    return studio.native(ob)
