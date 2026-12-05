# Road Accident Hotspot Analysis in Dubai

A data mining course project. It uses Dubai Police incident records to find where and when road collisions concentrate in Dubai, to predict how serious a collision is likely to be, and to turn those findings into recommendations for emergency response.

**Team:** Ramsha Ansari, Suryansh Sharma and Taha

## Goal

Dubai Police publishes a log of every traffic incident it attends, with a timestamp, coordinates, an incident type and a severity level. This project cleans that log into a collisions-only dataset and then:

- uses DBSCAN to detect collision hotspots and rank them by severity;
- compares five methods for predicting whether a reported collision is Minor or Serious: Decision Tree, K-Nearest Neighbours, Naive Bayes, SVM and the proposed **HASC** (Hotspot-Aware Severity Classifier: DBSCAN hotspot features + cost-sensitive bagged decision trees with a tuned threshold), on Accuracy, Precision, Recall, Specificity and F1;
- uses K-means on serious collisions to suggest ambulance standby points.

The full plan is in [methodology/methodology.md](methodology/methodology.md).

## Repository layout

```
.
├── methodology/
│   └── methodology.md          Overall methodology (CRISP-DM), from data to evaluation
├── src/
│   ├── preprocess.py           Mandatory preprocessing: raw CSV to clean collision table
│   └── category_map.py         Maps Arabic incident categories to English collision groups
├── docs/
│   ├── references_and_data_sources.md   Checked references for the studies, datasets and methods used
│   ├── datasets.md             Survey of candidate datasets
│   └── preprocessing_log.md    Row counts from the preprocessing run
├── analysis/                   Submission 2: experiments and interactive demo dashboard
│   ├── app.py                  Streamlit dashboard (python -m streamlit run app.py)
│   ├── run_all.py              Runs every experiment and saves tables and figures to results/
│   ├── Demo.ipynb              The same analysis as a notebook
│   ├── src/                    Data, DBSCAN hotspots, models, metrics, plots
│   └── results/                Saved result tables and figures
├── data/
│   └── README.md               How to download the raw data and regenerate the clean file
└── requirements.txt
```

## Data

The source is the **Dubai Police Traffic Incidents** dataset from Data.Dubai (formerly Dubai Pulse). The export used covers 13 Aug 2018 to 7 Oct 2026, with 757,305 records. After preprocessing, 442,690 collisions remain.

The CSV files are not in this repository because they exceed GitHub's file size limit. See [data/README.md](data/README.md) for how to download them.

## Reproducing the preprocessing

Requires Python 3.9 or later.

```bash
git clone https://github.com/SuryanshS70/dubai-road-accident-analysis.git
cd dubai-road-accident-analysis
pip install -r requirements.txt

# Put the raw export in data/raw/ (see data/README.md), then:
python src/preprocess.py data/raw/traffic_incidents_2026-10-09_04-37-34_0001.csv data/processed
```

The script removes duplicates, drops non-collision call-outs (breakdowns, parking, congestion and similar), fixes swapped coordinates, validates timestamps, builds the binary severity target, and adds temporal and spatial features. It prints the rows removed at each step and writes `data/processed/dubai_collisions_clean.csv` and `data/processed/preprocessing_log.md`.

| Step | Rows removed | Rows remaining |
|---|---:|---:|
| Loaded raw file | 0 | 757,305 |
| Dropped exact duplicate rows | 869 | 756,436 |
| Kept latest record per incident ID | 3,259 | 753,177 |
| Kept traffic collisions only | 309,443 | 443,734 |
| Dropped missing or out-of-Dubai coordinates | 1,011 | 442,723 |
| Dropped unparseable or future timestamps | 33 | 442,690 |

Full details are in [docs/preprocessing_log.md](docs/preprocessing_log.md).

## Submission 2: models and demo dashboard

After preprocessing, from the `analysis/` folder:

```bash
pip install -r requirements.txt
python run_all.py                    # all experiments, about 2 minutes
python -m streamlit run app.py       # interactive dashboard
```

Train on 2018–2024, test on 2025–2026 (94,280 collisions, Serious = positive class):

| Method | Accuracy | Precision | Recall | Specificity | F1 |
|---|---:|---:|---:|---:|---:|
| Decision Tree | 0.733 | 0.398 | 0.912 | 0.693 | 0.554 |
| K-NN | 0.732 | 0.397 | 0.917 | 0.691 | 0.554 |
| Naive Bayes | 0.732 | 0.398 | 0.926 | 0.689 | 0.557 |
| SVM | 0.729 | 0.396 | 0.932 | 0.684 | 0.556 |
| **HASC (proposed)** | **0.778** | **0.440** | 0.815 | **0.770** | **0.572** |

See [analysis/README.md](analysis/README.md) for the experiments and the dashboard.
