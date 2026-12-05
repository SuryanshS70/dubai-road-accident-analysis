"""Emergency-response view: rank hotspots and suggest ambulance standby points."""
import numpy as np
import pandas as pd
from sklearn.cluster import KMeans

from . import config as C


def rank_hotspots(frame, labels, top=15):
    """Severity-weighted score per hotspot: Minor = 1, Serious = 3."""
    d = frame.assign(hotspot=labels)
    d = d[d.hotspot >= 0]
    d["weight"] = np.where(d.is_serious == 1, 3, 1)
    g = d.groupby("hotspot")
    out = pd.DataFrame({
        "collisions": g.size(),
        "serious": g.is_serious.sum(),
        "serious_rate": g.is_serious.mean(),
        "score": g.weight.sum(),
        "lat": g.lat.mean(),
        "lon": g.lon.mean(),
        "peak_hour": g.hour.agg(lambda s: s.mode().iloc[0]),
        "main_type": g.collision_type.agg(lambda s: s.mode().iloc[0]),
    }).sort_values("score", ascending=False)
    out.insert(0, "rank", np.arange(1, len(out) + 1))
    return out.head(top).reset_index()


def standby_points(frame, k=12, seed=C.SEED):
    """Weighted K-means on Serious collisions: candidate ambulance standby locations.

    Each centre minimises the distance to the serious collisions it serves.
    """
    s = frame[frame.is_serious == 1]
    km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(s[["x_m", "y_m"]])
    s = s.assign(zone=km.labels_)
    g = s.groupby("zone")
    pts = pd.DataFrame({"lat": g.lat.mean(), "lon": g.lon.mean(), "serious_collisions": g.size(),
                        "peak_hour": g.hour.agg(lambda h: h.mode().iloc[0])})
    # mean distance from each serious collision to its standby point
    cx = km.cluster_centers_[km.labels_]
    dist_km = np.hypot(s.x_m - cx[:, 0], s.y_m - cx[:, 1]) / 1000
    pts["mean_distance_km"] = pd.Series(dist_km.to_numpy()).groupby(km.labels_).mean()
    return pts.sort_values("serious_collisions", ascending=False).reset_index(drop=True)


def folium_map(frame, labels, ranked, standby, path):
    """Interactive map for the demo (needs internet in the browser for the base map)."""
    import folium
    from folium.plugins import HeatMap

    m = folium.Map(location=[25.15, 55.25], zoom_start=11, tiles="CartoDB positron")
    serious = frame[frame.is_serious == 1]
    HeatMap(serious[["lat", "lon"]].sample(min(30000, len(serious)), random_state=C.SEED).to_numpy().tolist(),
            name="Serious collisions (heat)", radius=8, blur=10, show=True).add_to(m)

    fg = folium.FeatureGroup(name="Top hotspots (DBSCAN)")
    for r in ranked.itertuples():
        folium.CircleMarker([r.lat, r.lon], radius=6 + 12 * r.score / ranked.score.max(), color="#191919",
                            weight=1, fill=True, fill_color=C.C_SERIOUS, fill_opacity=0.85,
                            tooltip=(f"#{r.rank} hotspot: {r.collisions:,} collisions, {r.serious:,} serious "
                                     f"({r.serious_rate:.0%}); peak {r.peak_hour}:00; mostly {r.main_type}")).add_to(fg)
    fg.add_to(m)

    fs = folium.FeatureGroup(name="Suggested ambulance standby points")
    for i, r in enumerate(standby.itertuples(), 1):
        folium.Marker([r.lat, r.lon], icon=folium.Icon(color="blue", icon="plus"),
                      tooltip=(f"Standby point {i}: serves {r.serious_collisions:,} serious collisions, "
                               f"mean distance {r.mean_distance_km:.1f} km, peak {r.peak_hour}:00")).add_to(fs)
    fs.add_to(m)
    folium.LayerControl(collapsed=False).add_to(m)
    m.save(str(path))
    return m
