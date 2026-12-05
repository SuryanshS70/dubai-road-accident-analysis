# Road Accident Hotspot Analysis in Dubai: Submission 2 code

Collision severity triage for emergency response. Five methods compared on five metrics:

| # | Method | Type |
|---|---|---|
| 1 | Decision Tree | class method |
| 2 | K-Nearest Neighbours | class method |
| 3 | Naive Bayes (categorical) | class method |
| 4 | SVM (linear) | class method |
| 5 | **HASC: Hotspot-Aware Severity Classifier** | proposed: DBSCAN hotspots + hotspot features + cost-sensitive bagged trees with a tuned threshold |

Metrics (Serious = positive class): Accuracy, Precision, Recall (Sensitivity), Specificity, F1.

## Demo dashboard (for the presentation)

Double-click **Start Demo.bat**, or in this folder run:
```
pip install -r requirements.txt
python -m streamlit run app.py
```
The dashboard opens in the browser at http://localhost:8501. The first launch takes about 30-60 seconds while it loads
the data and trains the live models; after that every page is instant. Keep the window open during the demo.

Pages: Overview · Data explorer · Hotspot discovery (live DBSCAN sliders) · How HASC works · Model comparison ·
Live triage simulator · Ambulance planning (live K-means).

Sidebar settings: **Base map** (switch to *Plain (offline)* if the room has no internet) and **Presenter notes**
(talking points at the top of each page, for rehearsing).

## Folder layout

The code reads the clean table `dubai_collisions_clean.csv` from `../data/processed/` (the repository layout, created by `src/preprocess.py`) or from `../Data/`.

```
analysis/
  app.py            the interactive dashboard (streamlit run app.py)
  app_pages/        one file per dashboard page
  assets/           logo and icon
  Start Demo.bat    double-click to launch the dashboard on Windows
  Demo.ipynb        the same analysis as a notebook, with all results already shown
  Demo.html         the same demo as a web page (backup: opens in any browser, no Python needed)
  run_all.py        runs everything in one go and saves all results
  requirements.txt
  src/
    config.py       paths, split years, DBSCAN parameters, colours
    data.py         load, temporal split, features
    hotspots.py     DBSCAN hotspots and hotspot features (stage 1 and 2 of HASC)
    models.py       the four class methods and HASC (stage 3)
    metrics.py      the five metrics
    emergency.py    hotspot ranking, ambulance standby points, interactive map
    plots.py        all figures
    pipeline.py     the steps used by the notebook and run_all.py
  results/          tables (CSV), figures (PNG) and interactive_map.html
```

## How to run

1. Install Python 3.10 or newer, then in this folder:
   ```
   pip install -r requirements.txt
   ```
2. Either open the demo:
   ```
   jupyter notebook Demo.ipynb
   ```
   and use **Kernel > Restart & Run All** (about 2 minutes), or just present the saved outputs without rerunning.
3. Or run everything from the command line:
   ```
   python run_all.py
   ```

## Setup in brief

- 427,906 labelled collisions (incomplete months removed). Train 2018-2024, test 2025-2026.
- Baselines tuned by 5-fold stratified cross-validation (F1) on a 60,000-row stratified sample, then refit on all training data. K-NN is trained on a balanced 40,000-row sample (its CV score is on balanced data, so it looks higher than the others).
- DBSCAN: eps = 200 m, min_samples = 150, on coordinates rounded to 25 m and weighted by count. Fitted on training years only.
- Hotspot serious rates are out-of-fold on the training set (no target leakage).
- HASC threshold tuned for F1 on 2024 (held out from 2018-2023), then the model is refit on 2018-2024.
- Random seed 42 everywhere.

## Experiments

| ID | What | Output |
|---|---|---|
| E1 | 5 methods on the 5 metrics | results/E1_main_comparison.csv, fig_metric_comparison, fig_confusion_matrices |
| E2 | Imbalance handling for the Decision Tree | results/E2_imbalance.csv |
| E3 | HASC with vs without hotspot features | results/E3_ablation.csv, fig_ablation |
| E4 | DBSCAN eps / min_samples grid | results/E4_dbscan_sensitivity.csv, fig_k_distance |
| E5 | Results per test year | results/E5_by_year.csv |
| E6 | Training and prediction time | fit_s / predict_s columns in E1 |
