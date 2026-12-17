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
