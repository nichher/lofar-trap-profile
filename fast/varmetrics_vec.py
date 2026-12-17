"""Vectorised drop-in for trap.post_processing.update_varmetrics_iterative (trap 1.4.0).

Same arithmetic, in the same order, for all sources of an image at once: one lookup of each source's row
(src_id -> row label within the image's frequency band) instead of a boolean mask over the whole table per source.
Falls back to the original loop when an image holds the same src_id twice or the table holds a (src_id, band)
twice, where the loop's sequential updates would differ from one vectorised update."""
import numpy as np
import pandas as pd
from trap import post_processing as _pp

_orig = _pp.update_varmetrics_iterative
UPDATE_COLS = ["wm_ra", "wm_dec", "avg_ra_err", "avg_dec_err", "lightcurve_avg", "_avg_f_int_sq",
               "_avg_f_int_weight", "_avg_weighted_f_int", "_avg_weighted_f_int_sq", "_sum_weight_ra",
               "_sum_weighted_ra", "_sum_weight_dec", "_sum_weighted_dec", "v_int", "eta_int", "nr_datapoints"]


def update_varmetrics_vectorised(varmetric, source_list, extracted_sources, im_id, images):
    if im_id == 0 or extracted_sources["src_id"].duplicated().any():
        return _orig(varmetric, source_list, extracted_sources, im_id, images)
    fb = images["freq_band"]
    inband = (varmetric["freq_band"] == fb).to_numpy()
    keys = varmetric["src_id"].to_numpy()[inband]
    if pd.Index(keys).has_duplicates:
        return _orig(varmetric, source_list, extracted_sources, im_id, images)
    label_of = pd.Series(varmetric.index[inband], index=keys)
    es = extracted_sources
    lab = es["src_id"].map(label_of)
    new = lab.isna().to_numpy()

    old = es[~new]
    if len(old):
        idx = lab[~new].to_numpy().astype(varmetric.index.dtype)
        S = varmetric.loc[idx]
        n = S["nr_datapoints"].to_numpy(); n1 = n + 1
        flux = old["int_flux"].to_numpy(); w = 1.0 / (old["int_flux_err"].to_numpy() ** 2)
        avg_f = (n * S["lightcurve_avg"].to_numpy() + flux) / n1
        a2 = S["_avg_f_int_sq"].to_numpy()
        avg_f_int_sq = a2 + (flux ** 2 - a2) / n1
        variance = avg_f_int_sq - (avg_f ** 2)
        with np.errstate(invalid="ignore", divide="ignore"):
            v_int = (np.sqrt((n1 * variance) / (n1 - 1.0))) / avg_f
        avg_w = (n * S["_avg_f_int_weight"].to_numpy() + w) / n1
        avg_wf = (n * S["_avg_weighted_f_int"].to_numpy() + (w * flux)) / (n1)
        avg_wf2 = (n * S["_avg_weighted_f_int_sq"].to_numpy() + (w * flux ** 2)) / n1
        with np.errstate(invalid="ignore", divide="ignore"):
            eta_int = (n1 / (n1 - 1.0) * (avg_w * avg_wf2 - avg_wf ** 2)) / avg_w
        w_ra = 1.0 / (old["ra_fit_err"].to_numpy() ** 2); w_dec = 1.0 / (old["dec_fit_err"].to_numpy() ** 2)
        swra = S["_sum_weight_ra"].to_numpy() + w_ra
        swdra = S["_sum_weighted_ra"].to_numpy() + w_ra * old["ra"].to_numpy()
        swdec = S["_sum_weight_dec"].to_numpy() + w_dec
        swddec = S["_sum_weighted_dec"].to_numpy() + w_dec * old["dec"].to_numpy()
        avg_ra_err = (n * S["avg_ra_err"].to_numpy() + old["ra_fit_err"].to_numpy()) / n1
        avg_dec_err = (n * S["avg_dec_err"].to_numpy() + old["dec_fit_err"].to_numpy()) / n1
        vals = [swdra / swra, swddec / swdec, avg_ra_err, avg_dec_err, avg_f, avg_f_int_sq, avg_w, avg_wf, avg_wf2,
                swra, swdra, swdec, swddec, v_int, eta_int, n1]
        for c, v in zip(UPDATE_COLS, vals):
            varmetric.loc[idx, c] = v
        lm = S["lightcurve_max"].to_numpy()
        varmetric.loc[idx, "lightcurve_max"] = np.where(flux > lm, flux, lm)

    # new (src_id, band) rows, appended in the loop's order with the loop's labels len, len + 1, ...
    for _, row in es[new].iterrows():
        lid = source_list.loc[row["src_id"], "latest_extracted_source_id"]
        f = row["int_flux"]; wf = 1.0 / (row["int_flux_err"] ** 2)
        wr = 1.0 / (row["ra_fit_err"] ** 2); wd = 1.0 / (row["dec_fit_err"] ** 2)
        varmetric.loc[len(varmetric)] = {
            "newsource": lid, "src_id": row["src_id"], "freq_band": fb, "v_int": np.nan, "eta_int": np.nan,
            "lightcurve_max": f, "lightcurve_avg": f, "wm_ra": row["ra"], "wm_dec": row["dec"],
            "avg_ra_err": row["ra_fit_err"], "avg_dec_err": row["dec_fit_err"], "nr_datapoints": 1,
            "first_image": im_id, "first_detection_time": images["taustart_ts"],
            "_avg_f_int": f, "_avg_f_int_sq": f ** 2, "_avg_f_int_weight": wf, "_avg_weighted_f_int": wf * f,
            "_avg_weighted_f_int_sq": wf * f ** 2, "_sum_weight_ra": wr, "_sum_weighted_ra": wr * row["ra"],
            "_sum_weight_dec": wd, "_sum_weighted_dec": wd * row["dec"]}
    return varmetric


def install():
    import trap.run
    _pp.update_varmetrics_iterative = update_varmetrics_vectorised
    trap.run.update_varmetrics_iterative = update_varmetrics_vectorised
