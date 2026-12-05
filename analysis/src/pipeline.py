"""The full experiment, as steps the demo notebook and run_all.py both call."""
import time

import numpy as np
import pandas as pd

from . import config as C
from . import data, emergency, hotspots, models, plots
from .metrics import METRICS, confusion, five_metrics

PROPOSED = "HASC (proposed)"


def step_data(log=print):
    df = data.load()
    train, test = data.split(df)
    log(f"Collisions with a severity label: {len(df):,}")
    log(f"Train 2018-2024: {len(train):,} ({train.is_serious.mean():.1%} Serious)   "
        f"Test 2025-2026: {len(test):,} ({test.is_serious.mean():.1%} Serious)")
    return {"df": df, "train": train, "test": test}


def step_hotspots(S, log=print):
    train, test = S["train"], S["test"]
    hot = hotspots.Hotspots().fit(train)
    summ = hot.summary()
    log(f"DBSCAN (eps = {hot.eps} m, min_samples = {hot.min_samples}): {summ['hotspots']} hotspots holding "
        f"{summ['share_in_hotspots']:.0%} of training collisions; silhouette = {summ['silhouette']:.2f}")
    Htr, lab_tr = hotspots.hotspot_features(hot, train, train, is_train=True)
    Hte, lab_te = hotspots.hotspot_features(hot, train, test, is_train=False)
    S.update(hot=hot, H_train=Htr, H_test=Hte, lab_train=lab_tr, lab_test=lab_te, dbscan_summary=summ)
    return S


def step_features(S):
    train, test = S["train"], S["test"]
    S["X_train"] = data.base_features(train, train)
    S["X_test"] = data.base_features(train, test)
    S["Xc_train"] = data.categorical_features(train, train)
    S["Xc_test"] = data.categorical_features(train, test)
    S["y_train"] = train.is_serious.to_numpy()
    S["y_test"] = test.is_serious.to_numpy()
    return S


def step_baselines(S, log=print):
    rows, preds, cms, tuned = {}, {}, {}, {}
    for name, (model, grid) in models.make_baselines().items():
        Xtr, Xte = (S["Xc_train"], S["Xc_test"]) if name == "Naive Bayes" else (S["X_train"], S["X_test"])
        if name == "Naive Bayes":
            model.set_params(min_categories=(pd.concat([Xtr, Xte]).max() + 1).to_numpy())
        best, params, cv = models.tune(name, model, grid, Xtr, S["y_train"], log=log)
        best, pred, t_fit, t_pred = models.fit_predict(name, best, Xtr, S["y_train"], Xte)
        rows[name] = {**five_metrics(S["y_test"], pred), "fit_s": t_fit, "predict_s": t_pred}
        preds[name], cms[name], tuned[name] = pred, confusion(S["y_test"], pred), {"params": params, "cv_f1": cv}
    S.update(base_rows=rows, preds=preds, cms=cms, tuned=tuned)
    return S


def _hasc(S, use_hotspots, log=print):
    Xtr = pd.concat([S["X_train"], S["H_train"]], axis=1) if use_hotspots else S["X_train"]
    Xte = pd.concat([S["X_test"], S["H_test"]], axis=1) if use_hotspots else S["X_test"]
    y = S["y_train"]
    m = models.HASC()
    m.tune_threshold(Xtr, y, (S["train"].year == C.VALID_YEAR).to_numpy())
    t0 = time.perf_counter()
    m.fit(Xtr, y)
    t_fit = time.perf_counter() - t0
    t0 = time.perf_counter()
    pred = m.predict(Xte)
    t_pred = time.perf_counter() - t0
    log(f"  {'with' if use_hotspots else 'without'} hotspot features: threshold = {m.threshold_:.2f}")
    return m, pred, Xtr.columns, t_fit, t_pred


def step_proposed(S, log=print):
    m, pred, cols, t_fit, t_pred = _hasc(S, True, log)
    S["base_rows"][PROPOSED] = {**five_metrics(S["y_test"], pred), "fit_s": t_fit, "predict_s": t_pred}
    S["preds"][PROPOSED], S["cms"][PROPOSED] = pred, confusion(S["y_test"], pred)
    S.update(hasc=m, hasc_cols=cols)
    return S


def results_table(S):
    r = pd.DataFrame(S["base_rows"]).T
    r = r[METRICS + ["TP", "FP", "FN", "TN", "fit_s", "predict_s"]]
    for c in METRICS + ["fit_s", "predict_s"]:
        r[c] = r[c].astype(float)
    return r


def exp_ablation(S, log=print):
    """E3: same ensemble and threshold tuning, without the hotspot features."""
    _, pred, *_ = _hasc(S, False, log)
    ab = pd.DataFrame({"HASC without hotspot features": five_metrics(S["y_test"], pred),
                       "HASC (full)": S["base_rows"][PROPOSED]}).T
    return ab[METRICS].astype(float)


def exp_imbalance(S):
    """E2: Decision Tree with no imbalance handling vs class weights vs random undersampling."""
    from sklearn.tree import DecisionTreeClassifier
    p = S["tuned"]["Decision Tree"]["params"]
    Xtr, ytr, Xte, yte = S["X_train"], S["y_train"], S["X_test"], S["y_test"]
    out = {}
    for name, cw, idx in [("No handling", None, np.arange(len(ytr))),
                          ("Class weights", "balanced", np.arange(len(ytr))),
                          ("Random undersampling", None, models.balanced_sample(ytr, 2 * (ytr == 1).sum()))]:
        m = DecisionTreeClassifier(class_weight=cw, random_state=C.SEED, **p).fit(Xtr.iloc[idx], ytr[idx])
        out[name] = five_metrics(yte, m.predict(Xte))
    return pd.DataFrame(out).T[METRICS].astype(float)


def exp_by_year(S):
    """E5: does performance hold on 2025 and on 2026 separately?"""
    yrs = S["test"].year.to_numpy()
    rows = []
    for name, pred in S["preds"].items():
        for y in sorted(set(yrs)):
            mk = yrs == y
            rows.append({"Method": name, "Year": y, **{k: v for k, v in five_metrics(S["y_test"][mk], pred[mk]).items()
                                                        if k in METRICS}})
    return pd.DataFrame(rows).pivot(index="Method", columns="Year", values=["Recall", "F1"])


def step_emergency(S, k=12):
    recent = S["df"][S["df"].year >= 2023].reset_index(drop=True)
    lab = S["hot"].assign(recent)
    ranked = emergency.rank_hotspots(recent, lab)
    standby = emergency.standby_points(recent, k=k)
    S.update(recent=recent, recent_lab=lab, ranked=ranked, standby=standby)
    return S


def save_tables(S, tables):
    C.RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    for name, t in tables.items():
        t.to_csv(C.RESULTS_DIR / f"{name}.csv")
