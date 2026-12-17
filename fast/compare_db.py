#!/usr/bin/env python3
"""Compare the TraP output tables of two SQLite databases (row counts, then values with a relative tolerance)."""
import sqlite3, sys
import numpy as np, pandas as pd
a, b = (sqlite3.connect(p) for p in sys.argv[1:3]); ok = True
for t in ("images", "extracted_sources", "variability"):
    A = pd.read_sql(f"select * from {t}", a); B = pd.read_sql(f"select * from {t}", b)
    if A.shape != B.shape:
        print(t, "SHAPE", A.shape, B.shape); ok = False; continue
    sk = [c for c in ("id", "src_id", "im_id", "freq_band") if c in A]
    if sk: A = A.sort_values(sk).reset_index(drop=True); B = B.sort_values(sk).reset_index(drop=True)
    worst = 0.0; bad = []
    for c in A:
        if c in ("url",): continue
        x, y = A[c], B[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            x, y = x.to_numpy(float), y.to_numpy(float)
            both_nan = np.isnan(x) & np.isnan(y)
            r = np.where(both_nan, 0, np.abs(x - y) / np.maximum(np.abs(x), 1e-300))
            r = np.nan_to_num(r, nan=np.inf); m = float(r.max()) if r.size else 0.0
            worst = max(worst, m)
            if m > 1e-9: bad.append((c, m))
        elif not (x.astype(str) == y.astype(str)).all():
            bad.append((c, "differs"))
    print(t, A.shape, "max rel diff %.3g" % worst, "BAD " + str(bad) if bad else "identical within 1e-9")
    ok &= not bad
sys.exit(0 if ok else 1)
