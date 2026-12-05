"""Figures for the demo and the report. One consistent, quiet style."""
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np
import pandas as pd
from matplotlib.colors import LinearSegmentedColormap

from . import config as C
from .metrics import METRICS

BLUES = LinearSegmentedColormap.from_list("blues", ["#f2f7fd", "#a9cbf2", "#257de0", "#0d3f7a"])


def style():
    mpl.rcParams.update({
        "figure.dpi": 110, "savefig.dpi": 200, "savefig.bbox": "tight",
        "font.size": 10, "axes.titlesize": 12, "axes.titleweight": "bold", "axes.titlelocation": "left",
        "axes.edgecolor": "#d0d0d0", "axes.labelcolor": C.TEXT_2, "xtick.color": C.TEXT_2, "ytick.color": C.TEXT_2,
        "text.color": C.TEXT, "axes.spines.top": False, "axes.spines.right": False,
        "axes.grid": True, "grid.color": "#ececec", "grid.linewidth": 0.8, "axes.axisbelow": True,
        "legend.frameon": False,
    })


def _save(fig, name):
    C.FIG_DIR.mkdir(parents=True, exist_ok=True)
    fig.savefig(C.FIG_DIR / f"{name}.png")
    return fig


def severity_by_type(df):
    g = df.groupby("collision_type").is_serious.agg(["mean", "size"]).sort_values("mean")
    fig, ax = plt.subplots(figsize=(8, 4.8))
    ax.barh(g.index, g["mean"] * 100, color=C.C_SERIOUS, height=0.65)
    for i, (m, n) in enumerate(zip(g["mean"], g["size"])):
        ax.text(m * 100 + 0.8, i, f"{m:.0%}  (n={n:,})", va="center", fontsize=8.5, color=C.TEXT_2)
    ax.set_xlabel("Share of collisions that are Serious (%)")
    ax.set_title("Collision type drives severity")
    ax.grid(axis="y", visible=False)
    ax.set_xlim(0, g["mean"].max() * 100 * 1.35)
    return _save(fig, "fig_severity_by_type")


def hour_day_heatmap(df):
    days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"]
    s = df[df.is_serious == 1]
    t = s.pivot_table(index="day_of_week", columns="hour", values="is_serious", aggfunc="size").reindex(days)
    fig, ax = plt.subplots(figsize=(10, 3.4))
    im = ax.imshow(t.to_numpy(), aspect="auto", cmap=BLUES)
    ax.set_yticks(range(7), [d[:3] for d in days])
    ax.set_xticks(range(0, 24, 2), [f"{h:02d}" for h in range(0, 24, 2)])
    ax.set_xlabel("Hour of day")
    ax.grid(False)
    ax.set_title("When serious collisions happen (count, all years)")
    fig.colorbar(im, ax=ax, fraction=0.025, pad=0.01)
    return _save(fig, "fig_hour_day_heatmap")


def serious_trend(df):
    g = df.groupby("year").is_serious.mean() * 100
    fig, ax = plt.subplots(figsize=(7, 3.2))
    ax.plot(g.index, g.values, color=C.C_SERIOUS, lw=2, marker="o", ms=6)
    ax.axvspan(2024.5, g.index.max() + 0.4, color="#f4f4f4", zorder=0)
    ax.text(2024.6, g.max() * 0.98, "test years", color=C.TEXT_2, fontsize=9, va="top")
    for x, y in g.items():
        ax.text(x, y + 0.6, f"{y:.0f}%", ha="center", fontsize=8.5, color=C.TEXT_2)
    ax.set_ylabel("Serious share (%)")
    ax.set_ylim(0, g.max() * 1.25)
    ax.set_title("Share of Serious collisions rises over time")
    return _save(fig, "fig_serious_trend")


def k_distance(train, k, eps, sample=60_000):
    from sklearn.neighbors import NearestNeighbors
    xy = train[["x_m", "y_m"]].sample(min(sample, len(train)), random_state=C.SEED).to_numpy()
    d, _ = NearestNeighbors(n_neighbors=k).fit(xy).kneighbors(xy)
    kd = np.sort(d[:, -1])
    fig, ax = plt.subplots(figsize=(6.5, 3.2))
    ax.plot(kd, color=C.C_MINOR, lw=2)
    ax.axhline(eps, color=C.C_SERIOUS, lw=1.5, ls="--")
    ax.text(len(kd) * 0.02, eps * 1.08, f"eps = {eps} m", color=C.C_SERIOUS)
    ax.set_yscale("log")
    ax.set_xlabel("Points sorted by distance")
    ax.set_ylabel(f"Distance to {k}th neighbour (m)")
    ax.set_title("k-distance plot used to choose eps")
    return _save(fig, "fig_k_distance")


def hotspot_map(train, labels, ranked):
    fig, ax = plt.subplots(figsize=(8, 7.5))
    s = train.assign(h=labels).sample(min(120_000, len(train)), random_state=C.SEED)
    ns = s[s.h < 0]
    hs = s[s.h >= 0]
    ax.scatter(ns.lon, ns.lat, s=0.3, color="#c8ccd2", alpha=0.5, rasterized=True, label="Other collisions")
    ax.scatter(hs.lon, hs.lat, s=0.5, color=C.C_SERIOUS, alpha=0.6, rasterized=True, label="In a DBSCAN hotspot")
    top = ranked.head(10)
    for r in top.itertuples():
        ax.annotate(str(r.rank), (r.lon, r.lat), fontsize=8, fontweight="bold", ha="center", va="center",
                    color="white", bbox=dict(boxstyle="circle,pad=0.25", fc=C.TEXT, ec="white", lw=1))
    ax.set_xlim(54.95, 55.65)
    ax.set_ylim(24.78, 25.38)
    ax.set_aspect(1 / np.cos(np.radians(25.1)))
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    ax.grid(False)
    leg = ax.legend(loc="lower right", markerscale=12)
    for h in leg.legend_handles:
        h.set_alpha(1)
    ax.set_title("Collision hotspots found by DBSCAN (numbers = top 10 by severity score)")
    return _save(fig, "fig_hotspot_map")


def metric_panels(results, proposed="HASC (proposed)"):
    """One small panel per metric; the proposed method in colour, the class methods in grey."""
    fig, axes = plt.subplots(1, 5, figsize=(14, 3.6), sharey=False)
    names = list(results.index)
    for ax, m in zip(axes, METRICS):
        vals = results[m].to_numpy()
        cols = [C.C_PROPOSED if n == proposed else C.C_BASELINE for n in names]
        ax.bar(range(len(names)), vals, color=cols, width=0.7)
        for i, v in enumerate(vals):
            ax.text(i, v + 0.015, f"{v:.2f}", ha="center", fontsize=8.5, color=C.TEXT)
        ax.set_xticks(range(len(names)), [n.replace(" (proposed)", "\n(proposed)") for n in names], rotation=45,
                      ha="right", fontsize=8.5)
        ax.set_ylim(0, 1.08)
        ax.set_title(m)
        ax.grid(axis="x", visible=False)
    fig.suptitle("Five methods on the five metrics (test set 2025-2026, Serious = positive class)",
                 x=0.01, ha="left", fontweight="bold", fontsize=13, y=1.04)
    fig.tight_layout()
    return _save(fig, "fig_metric_comparison")


def confusion_grid(cms):
    n = len(cms)
    fig, axes = plt.subplots(1, n, figsize=(3.1 * n, 3.2))
    for ax, (name, cm) in zip(axes, cms.items()):
        rn = cm / cm.sum(axis=1, keepdims=True)
        ax.imshow(rn, cmap=BLUES, vmin=0, vmax=1)
        for i in range(2):
            for j in range(2):
                ax.text(j, i, f"{cm[i, j]:,}\n{rn[i, j]:.0%}", ha="center", va="center", fontsize=9,
                        color="white" if rn[i, j] > 0.55 else C.TEXT)
        ax.set_xticks([0, 1], ["Minor", "Serious"])
        ax.set_yticks([0, 1], ["Minor", "Serious"])
        ax.set_xlabel("Predicted")
        if ax is axes[0]:
            ax.set_ylabel("Actual")
        ax.grid(False)
        ax.set_title(name, fontsize=10.5)
    fig.suptitle("Confusion matrices (row % = share of each actual class)", x=0.01, ha="left",
                 fontweight="bold", fontsize=13, y=1.05)
    fig.tight_layout()
    return _save(fig, "fig_confusion_matrices")


def ablation(ab):
    fig, ax = plt.subplots(figsize=(7, 3.4))
    w = 0.38
    x = np.arange(len(METRICS))
    for k, (name, col) in enumerate([(ab.index[0], C.C_BASELINE), (ab.index[1], C.C_PROPOSED)]):
        v = ab.loc[name, METRICS].to_numpy()
        ax.bar(x + (k - 0.5) * (w + 0.02), v, width=w, color=col, label=name)
        for i, vi in enumerate(v):
            ax.text(x[i] + (k - 0.5) * (w + 0.02), vi + 0.015, f"{vi:.2f}", ha="center", fontsize=8)
    ax.set_xticks(x, METRICS)
    ax.set_ylim(0, 1.1)
    ax.grid(axis="x", visible=False)
    ax.legend(loc="upper center", ncol=2, bbox_to_anchor=(0.5, 1.02))
    ax.set_title("Ablation: what the hotspot features add", pad=22)
    return _save(fig, "fig_ablation")


def importance(imp, top=12):
    s = imp.head(top)[::-1]
    hot = {"in_hotspot", "hotspot_size", "dist_hotspot_km", "hotspot_serious_rate", "hotspot_type_serious_rate",
           "grid_serious_rate"}
    cols = [C.C_PROPOSED if i in hot else C.C_BASELINE for i in s.index]
    fig, ax = plt.subplots(figsize=(7, 4.2))
    ax.barh(s.index, s.values, color=cols, height=0.65)
    ax.set_xlabel("Mean decrease in impurity")
    ax.grid(axis="y", visible=False)
    ax.set_title("HASC: most important features (orange = hotspot features)")
    return _save(fig, "fig_feature_importance")


def threshold_curve(curve, thr):
    fig, ax = plt.subplots(figsize=(6, 3))
    ax.plot(curve.threshold, curve.F1, color=C.C_MINOR, lw=2)
    ax.axvline(thr, color=C.C_SERIOUS, ls="--")
    ax.text(thr + 0.01, curve.F1.min(), f"chosen = {thr:.2f}", color=C.C_SERIOUS)
    ax.set_xlabel("Decision threshold")
    ax.set_ylabel("F1 on validation year 2024")
    ax.set_title("HASC threshold tuning")
    return _save(fig, "fig_threshold")


def standby_plot(frame, standby):
    s = frame[frame.is_serious == 1]
    fig, ax = plt.subplots(figsize=(8, 7.5))
    ax.scatter(s.lon, s.lat, s=0.6, color=C.C_SERIOUS, alpha=0.25, rasterized=True, label="Serious collision")
    ax.scatter(standby.lon, standby.lat, s=170, marker="P", color=C.C_MINOR, edgecolor="white", lw=1.5,
               label="Suggested standby point", zorder=3)
    for i, r in enumerate(standby.itertuples(), 1):
        ax.annotate(str(i), (r.lon, r.lat), xytext=(7, 7), textcoords="offset points", fontsize=9, fontweight="bold")
    ax.set_xlim(54.95, 55.65)
    ax.set_ylim(24.78, 25.38)
    ax.set_aspect(1 / np.cos(np.radians(25.1)))
    ax.grid(False)
    ax.set_xlabel("Longitude")
    ax.set_ylabel("Latitude")
    leg = ax.legend(loc="lower right", markerscale=1)
    leg.legend_handles[0].set_sizes([30])
    leg.legend_handles[0].set_alpha(1)
    ax.set_title("Ambulance standby points from weighted K-means on serious collisions")
    return _save(fig, "fig_standby_points")
