"""Shared settings: paths, the train/test split and model parameters."""
from pathlib import Path

CODE_DIR = Path(__file__).resolve().parents[1]
PROJECT_DIR = CODE_DIR.parent
_CLEAN = "dubai_collisions_clean.csv"
# The clean table can sit in Data/ (project folder) or data/processed/ (repository layout).
_CANDIDATES = [PROJECT_DIR / "Data" / _CLEAN, PROJECT_DIR / "data" / "processed" / _CLEAN, PROJECT_DIR / "data" / _CLEAN]
DATA_FILE = next((p for p in _CANDIDATES if p.exists()), _CANDIDATES[0])
RESULTS_DIR = CODE_DIR / "results"
FIG_DIR = RESULTS_DIR / "figures"

SEED = 42

# Temporal split: learn from the past, test on the most recent years.
TRAIN_YEARS = range(2018, 2025)      # 2018-2024
TEST_YEARS = range(2025, 2027)       # 2025-2026
VALID_YEAR = 2024                    # held out inside training to tune HASC's threshold

# DBSCAN hotspot parameters (chosen from the sensitivity grid, experiment E4)
DBSCAN_EPS_M = 200          # neighbourhood radius in metres
DBSCAN_MIN_SAMPLES = 150    # collisions needed within eps to form a hotspot core
ROUND_M = 25                # coordinates rounded to 25 m and weighted, to keep DBSCAN fast

# Size of the stratified sample used for cross-validated tuning of the baselines
TUNE_SAMPLE = 60_000
KNN_TRAIN_SAMPLE = 40_000   # K-NN keeps every training point, so it is trained on a balanced sample

# Plot colours (validated categorical palette)
C_MINOR = "#257de0"
C_SERIOUS = "#f47230"
C_PROPOSED = "#f47230"
C_BASELINE = "#9aa5b1"
C_ACCENT = "#00b894"
TEXT = "#191919"
TEXT_2 = "#666666"
