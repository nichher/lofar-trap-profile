"""The vectorised update_varmetrics must give the same variability table as trap 1.4.0's loop, image after image.

Random image sequences: sources that appear, vanish and reappear, two frequency bands, new sources mid-run, a
non-detection-like faint flux, and the two fallback cases (a src_id twice in one image; a duplicated table row)."""
import copy, os, sys
import numpy as np
import pandas as pd
import pytest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'fast'))
from trap.post_processing import update_varmetrics_iterative as original  # noqa: E402
import varmetrics_vec  # noqa: E402

vectorised = varmetrics_vec.update_varmetrics_vectorised


def image_sources(rng, ids):
    n = len(ids)
    return pd.DataFrame(dict(
        src_id=np.asarray(ids), int_flux=rng.lognormal(-6, 1, n), int_flux_err=rng.uniform(1e-4, 5e-4, n),
        ra=180 + rng.normal(0, 1e-4, n), dec=50 + rng.normal(0, 1e-4, n),
        ra_fit_err=rng.uniform(1e-5, 1e-4, n), dec_fit_err=rng.uniform(1e-5, 1e-4, n)))


def run_sequence(fn, seed, n_images=15, n_src=300, bands=(0, 1), dup_in_image=None):
    rng = np.random.default_rng(seed)
    varmetric = pd.DataFrame()
    next_id = n_src
    known = list(range(n_src))
    tables = []
    for im_id in range(n_images):
        band = bands[im_id % len(bands)]
        ids = sorted(rng.choice(known, size=int(0.8 * len(known)), replace=False).tolist())
        if im_id and im_id % 4 == 0:                                   # new sources appear mid-run
            new = list(range(next_id, next_id + 25)); next_id += 25; known += new; ids += new
        if dup_in_image is not None and im_id == dup_in_image:
            ids = ids + ids[:3]                                         # same src_id twice in one image
        es = image_sources(rng, ids)
        source_list = pd.DataFrame(dict(latest_extracted_source_id=np.arange(len(known)) + 1000 * im_id),
                                   index=pd.Index(known, name='src_id'))
        if im_id == 0:
            es = es.drop_duplicates('src_id')
            source_list = source_list.loc[es['src_id']]
        images = dict(freq_band=band, taustart_ts=pd.Timestamp('2026-01-01') + pd.Timedelta(days=im_id))
        varmetric = fn(varmetric, source_list, es, im_id, images)
        tables.append(varmetric.copy())
    return tables


def assert_same(a, b):
    assert list(a.columns) == list(b.columns)
    assert a.shape == b.shape, (a.shape, b.shape)
    assert (a.index == b.index).all()
    for c in a.columns:
        x, y = a[c], b[c]
        if pd.api.types.is_numeric_dtype(x) and pd.api.types.is_numeric_dtype(y):
            np.testing.assert_allclose(x.to_numpy(float), y.to_numpy(float), rtol=1e-9, atol=1e-12, equal_nan=True,
                                       err_msg=c)
        else:
            assert (x.astype(str) == y.astype(str)).all(), c


@pytest.mark.parametrize('seed', range(6))
@pytest.mark.parametrize('bands', [(0,), (0, 1)])
def test_same_table_after_every_image(seed, bands):
    for a, b in zip(run_sequence(original, seed, bands=bands), run_sequence(vectorised, seed, bands=bands)):
        assert_same(a, b)


def test_fallback_when_an_image_has_a_src_id_twice():
    for a, b in zip(run_sequence(original, 11, dup_in_image=5), run_sequence(vectorised, 11, dup_in_image=5)):
        assert_same(a, b)


def test_fallback_when_the_table_has_a_duplicate_row():
    rng = np.random.default_rng(3)
    es0 = image_sources(rng, list(range(50)))
    sl = pd.DataFrame(dict(latest_extracted_source_id=np.arange(50)), index=pd.Index(range(50), name='src_id'))
    images = dict(freq_band=0, taustart_ts=pd.Timestamp('2026-01-01'))
    vm = original(pd.DataFrame(), sl, es0, 0, images)
    vm = pd.concat([vm, vm.iloc[[7]]], ignore_index=True)              # (src_id 7, band 0) twice
    es1 = image_sources(rng, list(range(50)))
    assert_same(original(vm.copy(), sl, es1, 1, images), vectorised(vm.copy(), sl, es1, 1, images))
