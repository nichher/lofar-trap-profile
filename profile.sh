#!/bin/bash
# Profile TraP on a synthetic image series. Usage: ./profile.sh [N_IMAGES] [SIZE] [N_SOURCES] [THREADS]
set -eu
N=${1:-20}; S=${2:-2048}; K=${3:-3000}; T=${4:-2}
OUT=${OUT:-out}; mkdir -p "$OUT"
python3 make_images.py "$OUT/imgs" --n "$N" --size "$S" --sources "$K"
sed "s/^nr_threads = .*/nr_threads = $T/" trap_config.toml > "$OUT/trap_config.toml"
rm -f "$OUT/trap.db"
/usr/bin/time -v py-spy record -r 50 -f raw -o "$OUT/pyspy.raw" -- \
  trap-run --config_file "$OUT/trap_config.toml" --input_images "$OUT/imgs/*.fits" \
  --db_backend sqlite --db_name "$OUT/trap.db" --db_overwrite --log_dir "$OUT/log" > "$OUT/run.log" 2> "$OUT/time.log"
python3 summarize_profile.py "$OUT/pyspy.raw" | tee "$OUT/summary.txt"
