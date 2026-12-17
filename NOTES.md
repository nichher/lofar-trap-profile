# TraP (trap 1.4.0, git.astron.nl/RD/trap) — first look, 2026-12-16

## Profile (synthetic: 20 images 2048x2048, 3,000 sources incl. 20 variables and 10 transients; 2 CPU threads, SQLite; py-spy all threads)
- 61% of active time in post_processing.update_varmetrics_iterative: an iterrows loop over every extracted source,
  each doing varmetric.loc[boolean mask over the whole table] reads and writes -> ~O(N_src x N_table) per image,
  dominated by pandas indexing overhead. Vectorise (merge on source id, column arithmetic, one assignment).
- 8.5% export_to_database (pandas.to_sql / executemany on SQLite).
- 7% read_pyse_image; source extraction (PySE) itself small. GPU not the first lever.

## Bugs found
1. read_pyse_image (source_extraction.py ~L250): the function parameters rms_min / rms_max (user image-quality
   thresholds, --rms_min/--rms_max) are overwritten by rmsmap.min()/max() before the rejection check, so the check
   becomes "rmsmap.min < centre rms < rmsmap.max" and the user thresholds are ignored. Reproduced: --rms_max 1e-9 on
   images with rms 1e-4 -> 0 of 6 rejected, config table stores rms_max=1e-9.
2. subregion(): odd-centre branch for x uses offset_y (`center_x + offset_y + 1`); wrong width for non-square images.
   The parity test is on width/2, not on width.
3. trap-run without a config file: max_nr_consecutive_force_fits defaults to None in the CLI and run.main multiplies
   it -> TypeError: 'NoneType' * int. Needs a default or a clear required-argument error.
(Typos in help text: "theads", "consrvative", "accross", "observaion", "Widht".)

## Vectorised update_varmetrics_iterative (fast/varmetrics_vec.py), 2026-12-17
Drop-in replacement installed by fast/trap_run_fast.py. Same arithmetic in the same order, done for all of an image's
sources at once (one src_id -> row lookup instead of a boolean mask over the whole table per source); falls back to
the original loop when an image holds the same src_id twice or the table holds a (src_id, band) twice.
- Same synthetic set (20 x 2048^2, 3,000 sources, 2 threads, SQLite), one run each:
  original 257.6 s, vectorised 38.0 s -> 6.8x faster end to end.
- Output (fast/compare_db.py): images and extracted_sources identical; variability table identical to within a
  relative 1.2e-10 (floating-point rounding).
- The gain is larger than the 61% profile share suggested (Amdahl limit ~2.6x): the per-source pandas loop held the
  GIL and stalled the image-reading and source-finding threads too.
Still to do: repeat runs for timing spread, larger source counts, the multi-band case, and a test that exercises the
fallback; then propose it upstream (git.astron.nl/RD/trap) with these numbers.
