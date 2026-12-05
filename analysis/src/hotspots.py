"""DBSCAN hotspot discovery and the hotspot features used by the proposed method (HASC)."""
import numpy as np
import pandas as pd
from sklearn.cluster import DBSCAN
from sklearn.metrics import silhouette_score
from sklearn.model_selection import KFold
from sklearn.neighbors import NearestNeighbors

from . import config as C


class Hotspots:
    """Density-based hotspots learned from training collisions only.

    Coordinates are rounded to ROUND_M metres and each rounded point is weighted
    by its number of collisions, so DBSCAN runs in about a second on 330k records.
    """

    def __init__(self, eps=C.DBSCAN_EPS_M, min_samples=C.DBSCAN_MIN_SAMPLES, round_m=C.ROUND_M):
        self.eps, self.min_samples, self.round_m = eps, min_samples, round_m

    def _rounded(self, frame):
        return (frame[["x_m", "y_m"]] / self.round_m).round() * self.round_m

    def fit(self, train):
        pts = self._rounded(train).groupby(["x_m", "y_m"]).size().reset_index(name="w")
        db = DBSCAN(eps=self.eps, min_samples=self.min_samples, n_jobs=-1)
        db.fit(pts[["x_m", "y_m"]].to_numpy(), sample_weight=pts["w"].to_numpy())
        pts["cluster"] = db.labels_
        self.points_ = pts
        core = pts.iloc[db.core_sample_indices_]
        self.core_xy_ = core[["x_m", "y_m"]].to_numpy()
        self.core_label_ = core["cluster"].to_numpy()
        self.nn_ = NearestNeighbors(n_neighbors=1).fit(self.core_xy_)
        self.n_clusters_ = int(pts["cluster"].max() + 1)
        hs = pts[pts.cluster >= 0]
        cent = hs.groupby("cluster").apply(
            lambda g: pd.Series({"x_m": np.average(g.x_m, weights=g.w), "y_m": np.average(g.y_m, weights=g.w)}),
            include_groups=False)
        self.centroids_ = cent
        self.cent_nn_ = NearestNeighbors(n_neighbors=1).fit(cent[["x_m", "y_m"]].to_numpy())
        return self

    def assign(self, frame):
        """Hotspot id for each record (-1 = not in a hotspot). New points join a hotspot if within eps of a core point."""
        dist, idx = self.nn_.kneighbors(frame[["x_m", "y_m"]].to_numpy())
        lab = self.core_label_[idx[:, 0]]
        return np.where(dist[:, 0] <= self.eps, lab, -1)

    def dist_to_centre_km(self, frame):
        dist, _ = self.cent_nn_.kneighbors(frame[["x_m", "y_m"]].to_numpy())
        return dist[:, 0] / 1000

    def summary(self, sample=20_000, seed=C.SEED):
        """Cluster-quality numbers for the report (silhouette on a weighted sample of hotspot points)."""
        p = self.points_
        w = p["w"].to_numpy()
        noise_share = w[p.cluster < 0].sum() / w.sum()
        hs = p[p.cluster >= 0]
        rng = np.random.default_rng(seed)
        idx = rng.choice(len(hs), size=min(sample, len(hs)), replace=False, p=hs.w / hs.w.sum())
        s = hs.iloc[idx]
        sil = silhouette_score(s[["x_m", "y_m"]], s["cluster"]) if s.cluster.nunique() > 1 else np.nan
        return {"eps_m": self.eps, "min_samples": self.min_samples, "hotspots": self.n_clusters_,
                "share_in_hotspots": 1 - noise_share, "noise_share": noise_share, "silhouette": sil}


def _smoothed_rate(keys, y, m=20.0):
    prior = y.mean()
    g = pd.DataFrame({"k": keys, "y": y}).groupby("k")["y"].agg(["sum", "count"])
    return (g["sum"] + m * prior) / (g["count"] + m), prior


def target_rate(train_keys, train_y, apply_keys=None, m=20.0, folds=5, seed=C.SEED):
    """Smoothed historical Serious rate per key.

    For training rows it is computed out-of-fold, so a record never sees its own label
    (this avoids target leakage). For other rows it uses all training data.
    """
    train_keys = np.asarray(train_keys)
    train_y = np.asarray(train_y)
    if apply_keys is not None:
        rate, prior = _smoothed_rate(train_keys, train_y, m)
        return pd.Series(apply_keys).map(rate).fillna(prior).to_numpy()
    out = np.empty(len(train_keys))
    for tr, va in KFold(folds, shuffle=True, random_state=seed).split(train_keys):
        rate, prior = _smoothed_rate(train_keys[tr], train_y[tr], m)
        out[va] = pd.Series(train_keys[va]).map(rate).fillna(prior).to_numpy()
    return out


def hotspot_features(hot, train, frame, is_train):
    """Spatial-context features added by HASC."""
    lab_tr = hot.assign(train)
    lab = lab_tr if is_train else hot.assign(frame)
    size = pd.Series(lab_tr).value_counts()
    n_years = train["year"].nunique()
    # key the rate by hotspot AND collision type: e.g. pedestrian collisions at one junction
    ht_tr = pd.Series(lab_tr).astype(str) + "|" + train["collision_type"].to_numpy()
    ht = pd.Series(lab).astype(str) + "|" + frame["collision_type"].to_numpy()
    y = train["is_serious"].to_numpy()
    F = pd.DataFrame(index=frame.index)
    F["in_hotspot"] = (lab >= 0).astype(int)
    F["hotspot_size"] = np.where(lab >= 0, np.log1p(pd.Series(lab).map(size).to_numpy() / n_years), 0)
    F["dist_hotspot_km"] = np.minimum(hot.dist_to_centre_km(frame), 20)
    if is_train:
        F["hotspot_serious_rate"] = target_rate(lab_tr, y)
        F["hotspot_type_serious_rate"] = target_rate(ht_tr.to_numpy(), y)
        F["grid_serious_rate"] = target_rate(train["grid_500m"].to_numpy(), y)
    else:
        F["hotspot_serious_rate"] = target_rate(lab_tr, y, lab)
        F["hotspot_type_serious_rate"] = target_rate(ht_tr.to_numpy(), y, ht.to_numpy())
        F["grid_serious_rate"] = target_rate(train["grid_500m"].to_numpy(), y, frame["grid_500m"].to_numpy())
    return F, lab


def sensitivity(train, grid=((150, 100), (200, 150), (250, 200), (200, 300), (300, 300))):
    """Experiment E4: how the hotspots change with eps and min_samples."""
    rows = []
    for eps, ms in grid:
        rows.append(Hotspots(eps, ms).fit(train).summary())
    return pd.DataFrame(rows)
