"""Run the whole Submission 2 pipeline and save every table and figure to results/.

Usage:  python run_all.py
"""
import time

from src import config as C
from src import emergency, hotspots, pipeline as P, plots


def main():
    t0 = time.time()
    plots.style()
    print("1. Loading data")
    S = P.step_data()
    print("2. DBSCAN hotspots")
    S = P.step_hotspots(S)
    S = P.step_features(S)
    print("3. Four class methods (5-fold CV tuning)")
    S = P.step_baselines(S)
    print("4. Proposed method (HASC)")
    S = P.step_proposed(S)
    res = P.results_table(S)
    print("\nE1. Main comparison (test 2025-2026):\n", res.round(3).to_string())
    print("\nE2. Imbalance handling (Decision Tree)")
    e2 = P.exp_imbalance(S); print(e2.round(3).to_string())
    print("\nE3. Ablation")
    e3 = P.exp_ablation(S); print(e3.round(3).to_string())
    print("\nE4. DBSCAN sensitivity")
    e4 = hotspots.sensitivity(S["train"]); print(e4.round(3).to_string())
    print("\nE5. By test year")
    e5 = P.exp_by_year(S); print(e5.round(3).to_string())
    print("\n5. Emergency response")
    S = P.step_emergency(S)
    print(S["ranked"].head(10).round(3).to_string())

    import json
    tidy = e5.stack(level=1, future_stack=True).reset_index().rename(columns={"level_1": "Year"})
    tuned = {k: {"params": v["params"], "cv_f1": float(v["cv_f1"])} for k, v in S["tuned"].items()}
    tuned[P.PROPOSED] = {"params": S["hasc"].params, "threshold": S["hasc"].threshold_}
    (C.RESULTS_DIR).mkdir(parents=True, exist_ok=True)
    (C.RESULTS_DIR / "model_settings.json").write_text(json.dumps(tuned, indent=2))
    S["hasc"].threshold_curve_.to_csv(C.RESULTS_DIR / "hasc_threshold_curve.csv", index=False)
    tidy.to_csv(C.RESULTS_DIR / "E5_by_year_tidy.csv", index=False)
    P.save_tables(S, {"E1_main_comparison": res, "E2_imbalance": e2, "E3_ablation": e3, "E4_dbscan_sensitivity": e4,
                      "E5_by_year": e5, "top_hotspots": S["ranked"], "standby_points": S["standby"],
                      "hasc_feature_importance": S["hasc"].feature_importance(S["hasc_cols"]).to_frame("importance")})
    plots.severity_by_type(S["df"]); plots.hour_day_heatmap(S["df"]); plots.serious_trend(S["df"])
    plots.k_distance(S["train"], 10, C.DBSCAN_EPS_M)
    plots.hotspot_map(S["recent"], S["recent_lab"], S["ranked"])
    plots.metric_panels(res); plots.confusion_grid(S["cms"]); plots.ablation(e3)
    plots.importance(S["hasc"].feature_importance(S["hasc_cols"]))
    plots.threshold_curve(S["hasc"].threshold_curve_, S["hasc"].threshold_)
    plots.standby_plot(S["recent"], S["standby"])
    emergency.folium_map(S["recent"], S["recent_lab"], S["ranked"], S["standby"], C.RESULTS_DIR / "interactive_map.html")
    print(f"\nDone in {time.time() - t0:.0f} s. Results in {C.RESULTS_DIR}")


if __name__ == "__main__":
    main()
