# lofar-trap-profile

Profiling and bug-hunting on the [LOFAR Transients Pipeline (TraP)](https://git.astron.nl/RD/trap), `trap` 1.4.0 from
PyPI, using synthetic radio image series so the runs are reproducible and need no proprietary data.

- `make_images.py` — N epochs of an S×S FITS image (SIN projection, 6″ Gaussian beam) with steady point sources, 20
  sinusoidal variables and 10 three-epoch transients, plus Gaussian noise.
- `trap_config.toml` — TraP settings used (SQLite backend).
- `profile.sh` — generate images, run `trap-run` under py-spy (all threads), summarise with `summarize_profile.py`.
- `.github/workflows/profile.yml` — the same run on a free GitHub runner (4 threads), results as an artifact.
- `NOTES.md` — findings so far: where the time goes and the bugs found.
- `profiles/` — raw py-spy output of the first run (20 × 2048², 3,000 sources, 2 threads).

First result: ~61% of active time was in `post_processing.update_varmetrics_iterative`. A vectorised drop-in (`fast/`) makes the whole run **6.8× faster** (257.6 s → 38.0 s on 20 × 2048² synthetic images, 3,000 sources each) with identical output (relative difference ≤ 1.2e-10).

**On real sky the gain is small.** Two 2° LoTSS-DR2 cutouts (HETDEX 11:30 +52:00 and Lockman 10:47 +58:05), 20 epochs each with added noise and 10 injected transients, give about 190–290 extracted sources per image, not 3,000. There the run goes from 52.0 s to 39.7 s and from 38.2 s to 30.8 s (about 1.3×), again with identical images, extracted sources and variability tables (max relative difference 5e-15). The loop only dominates when images hold thousands of sources (`.github/workflows/real.yml`, `real_series.py`).

`tests/test_varmetrics_equivalence.py` checks the vectorised function against TraP 1.4.0's own after every image: random sequences with sources that appear, vanish and come back, one and two frequency bands, new sources mid-run, and both fallback paths (a source twice in one image; a duplicated table row). 14 cases pass at 1e-9.

Not affiliated with ASTRON or the LOFAR Transients Key Science Project.
