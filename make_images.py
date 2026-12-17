#!/usr/bin/env python3
"""Synthetic radio image time series for profiling TraP: N epochs of an S x S FITS image (SIN projection, Gaussian
beam) with K steady point sources, a few variables and a few transients, plus Gaussian noise.
Usage: make_images.py OUTDIR --n 50 --size 2048 --sources 2000 [--seed 1]"""
import argparse, os
import numpy as np
from astropy.io import fits
from astropy.time import Time

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--n', type=int, default=50); ap.add_argument('--size', type=int, default=2048)
ap.add_argument('--sources', type=int, default=2000); ap.add_argument('--seed', type=int, default=1)
ap.add_argument('--noise', type=float, default=1e-4); ap.add_argument('--pix-arcsec', type=float, default=1.5)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
rng = np.random.default_rng(a.seed)
S = a.size
bmaj_pix = 6.0 / a.pix_arcsec                       # 6 arcsec beam (LoTSS-like)
sig = bmaj_pix / 2.3548
x = rng.uniform(20, S - 20, a.sources); y = rng.uniform(20, S - 20, a.sources)
flux = a.noise * 10 ** rng.uniform(np.log10(8), np.log10(2000), a.sources)
kind = np.zeros(a.sources, int); kind[:20] = 1; kind[20:30] = 2     # 1 variable, 2 transient
t_on = rng.integers(0, a.n, a.sources)
half = int(np.ceil(5 * sig))
g1 = np.arange(-half, half + 1)
for e in range(a.n):
    img = rng.normal(0, a.noise, (S, S)).astype(np.float32)
    for i in range(a.sources):
        f = flux[i]
        if kind[i] == 1: f *= 1 + 0.5 * np.sin(2 * np.pi * e / 7.0 + i)
        if kind[i] == 2 and not (t_on[i] <= e < t_on[i] + 3): continue
        xi, yi = int(x[i]), int(y[i])
        gx = np.exp(-((g1 + xi - x[i]) ** 2) / (2 * sig * sig)); gy = np.exp(-((g1 + yi - y[i]) ** 2) / (2 * sig * sig))
        img[yi - half:yi + half + 1, xi - half:xi + half + 1] += f * np.outer(gy, gx)
    h = fits.Header()
    h['CTYPE1'], h['CTYPE2'] = 'RA---SIN', 'DEC--SIN'
    h['CRVAL1'], h['CRVAL2'] = 180.0, 50.0
    h['CRPIX1'], h['CRPIX2'] = S / 2, S / 2
    h['CDELT1'], h['CDELT2'] = -a.pix_arcsec / 3600, a.pix_arcsec / 3600
    h['CUNIT1'] = h['CUNIT2'] = 'deg'
    h['CTYPE3'], h['CRVAL3'], h['CDELT3'], h['CRPIX3'], h['CUNIT3'] = 'FREQ', 1.44e8, 4.8e7, 1, 'Hz'
    h['CTYPE4'], h['CRVAL4'], h['CDELT4'], h['CRPIX4'] = 'STOKES', 1, 1, 1
    h['BMAJ'] = h['BMIN'] = 6.0 / 3600; h['BPA'] = 0.0
    h['BUNIT'] = 'JY/BEAM'; h['TELESCOP'] = 'LOFAR'; h['EQUINOX'] = 2000.0
    h['DATE-OBS'] = Time(60000 + e, format='mjd').isot
    h['EXPTIME'] = 28800.0
    fits.PrimaryHDU(img[None, None], h).writeto(os.path.join(a.out, f'img_{e:04d}.fits'), overwrite=True)
print('wrote', a.n, 'images', S, 'x', S, 'with', a.sources, 'sources')
