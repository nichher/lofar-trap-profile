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

First result: ~61% of active time was in `post_processing.update_varmetrics_iterative`. A vectorised drop-in (`fast/`) makes the whole run **6.8× faster** (257.6 s → 38.0 s on 20 × 2048² images, 3,000 sources) with identical output (relative difference ≤ 1.2e-10).

Not affiliated with ASTRON or the LOFAR Transients Key Science Project.
