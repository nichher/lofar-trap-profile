#!/usr/bin/env python3
"""Real LoTSS-DR2 sky as a TraP time series: one DR2 mosaic cutout (lofar-surveys.org cutout API), repeated N times
with independent Gaussian noise added (to emulate shallower snapshot epochs) and a few injected point transients.
The sky (source counts, extended sources, artefacts) is real; only the epoch-to-epoch variability is simulated.
Usage: real_series.py OUTDIR --ra 12:00:00 --dec +45:00:00 --size 120 --n 20 --extra-noise 3.0"""
import argparse, io, os, urllib.parse, urllib.request
import numpy as np
from astropy.io import fits
from astropy.time import Time

ap = argparse.ArgumentParser()
ap.add_argument('out'); ap.add_argument('--ra', default='12:00:00'); ap.add_argument('--dec', default='+45:00:00')
ap.add_argument('--size', type=float, default=120.0, help='arcmin'); ap.add_argument('--n', type=int, default=20)
ap.add_argument('--extra-noise', type=float, default=3.0, help='added noise in units of the cutout rms')
ap.add_argument('--transients', type=int, default=10); ap.add_argument('--seed', type=int, default=3)
a = ap.parse_args()
os.makedirs(a.out, exist_ok=True)
url = 'https://lofar-surveys.org/dr2-cutout.fits?' + urllib.parse.urlencode(dict(pos=f'{a.ra} {a.dec}', size=a.size))
raw = os.path.join(a.out, 'dr2_cutout.fits')
if not os.path.exists(raw):
    with urllib.request.urlopen(url, timeout=600) as r:
        open(raw, 'wb').write(r.read())
with fits.open(raw) as h:
    data = np.squeeze(np.asarray(h[0].data, np.float32)); hdr = h[0].header.copy()
print('cutout', data.shape, 'finite', np.isfinite(data).mean())
fin = data[np.isfinite(data)]
med = np.median(fin); rms = 1.4826 * np.median(np.abs(fin - med))
print('cutout rms %.3g Jy/beam' % rms)
rng = np.random.default_rng(a.seed)
ny, nx = data.shape
pix = abs(hdr.get('CDELT2', hdr.get('CD2_2', 1.5 / 3600))) * 3600
bmaj = hdr.get('BMAJ', 6.0 / 3600); sig = bmaj * 3600 / pix / 2.3548
tx = rng.uniform(0.1 * nx, 0.9 * nx, a.transients); ty = rng.uniform(0.1 * ny, 0.9 * ny, a.transients)
tf = rms * (1 + a.extra_noise) * rng.uniform(15, 60, a.transients); ton = rng.integers(0, a.n, a.transients)
half = int(np.ceil(5 * sig)); g = np.arange(-half, half + 1)
base = fits.Header()
for k in ('CTYPE1', 'CTYPE2', 'CRVAL1', 'CRVAL2', 'CRPIX1', 'CRPIX2', 'CDELT1', 'CDELT2', 'CUNIT1', 'CUNIT2',
          'PC1_1', 'PC1_2', 'PC2_1', 'PC2_2', 'LONPOLE', 'LATPOLE', 'EQUINOX', 'RADESYS'):
    if k in hdr: base[k] = hdr[k]
base['CTYPE3'], base['CRVAL3'], base['CDELT3'], base['CRPIX3'], base['CUNIT3'] = 'FREQ', 1.44e8, 4.8e7, 1, 'Hz'
base['CTYPE4'], base['CRVAL4'], base['CDELT4'], base['CRPIX4'] = 'STOKES', 1, 1, 1
base['BMAJ'] = bmaj; base['BMIN'] = hdr.get('BMIN', bmaj); base['BPA'] = hdr.get('BPA', 0.0)
base['BUNIT'] = 'JY/BEAM'; base['TELESCOP'] = 'LOFAR'; base['EXPTIME'] = 28800.0
for e in range(a.n):
    img = data + rng.normal(0, a.extra_noise * rms, data.shape).astype(np.float32)
    for i in range(a.transients):
        if not (ton[i] <= e < ton[i] + 3):
            continue
        xi, yi = int(tx[i]), int(ty[i])
        img[yi - half:yi + half + 1, xi - half:xi + half + 1] += tf[i] * np.outer(
            np.exp(-((g + yi - ty[i]) ** 2) / (2 * sig * sig)), np.exp(-((g + xi - tx[i]) ** 2) / (2 * sig * sig)))
    h = base.copy(); h['DATE-OBS'] = Time(60000 + e, format='mjd').isot
    fits.PrimaryHDU(img[None, None], h).writeto(os.path.join(a.out, f'img_{e:04d}.fits'), overwrite=True)
print('wrote', a.n, 'epochs; added noise %.3g Jy/beam; %d transients' % (a.extra_noise * rms, a.transients))
